"""Arm-only deploy/fold/deploy motion check.

The cups are deliberately absent: spec.md requires them to move to a
noninterfering slot position or be removed before folding.  This check uses
the freshly generated printable arm and spine meshes, reverses their print
transforms, and sweeps all four arms.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import trimesh

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(HERE))

import layout as L
from scripts.assembly_check import (  # noqa: E402
    AssemblyReport,
    PairReport,
    PairRule,
    _coerce_transform,
    _load_parts,
    _mesh_to_manifold,
)

OUT = HERE / "output"
STEPS = int(L.P["ARM_FOLD_STEPS"])
SLIDER_STEPS = int(L.P["ARM_SLIDER_STEPS"])
SEARCH_MM = 5.0

PARTS = {"spine": OUT / "spine.stl"}
PARTS.update({f"arm_{corner}": OUT / "arm.stl" for corner in ("fr", "fl", "br", "bl")})

PAIRS = [
    # the hinge lands bear flat on flat by design: allow float32 round-off at that contact
    PairRule("spine", f"arm_{corner}", min_clearance_mm=L.P["ARM_FOLD_SPINE_CLEARANCE"],
             max_intersection_mm3=0.01)
    for corner in ("fr", "fl", "br", "bl")
]
# Only the front/rear pair on each side can approach.  Left/right arms remain
# in disjoint half-planes throughout the shortest-path fold, so checking those
# four cross-side combinations would repeat expensive exact surface searches.
PAIRS.extend([
    PairRule("arm_fr", "arm_br", min_clearance_mm=L.P["ARM_FOLD_PAIR_CLEARANCE"]),
    PairRule("arm_fl", "arm_bl", min_clearance_mm=L.P["ARM_FOLD_PAIR_CLEARANCE"]),
])

_ROD = trimesh.creation.cylinder(
    radius=L.P["ARM_ROD_MEASURED"] / 2,
    height=L.P["SPINE_H"] + 2,
    sections=64,
)
SLIDER_PARTS = {"arm": OUT / "arm.stl", "rod": _ROD}
SLIDER_PAIRS = [PairRule("arm", "rod", min_clearance_mm=L.P["ARM_ROD_CLEARANCE_MIN"])]


def _shortest_delta(start_deg, target_deg):
    """Signed rotation in [-180, 180) from start to an equivalent target."""
    return (target_deg - start_deg + 180.0) % 360.0 - 180.0


def _print_inverse():
    transforms = json.loads((OUT / "print_transforms.json").read_text(encoding="ascii"))
    return {name: np.linalg.inv(np.asarray(matrix, dtype=float)) for name, matrix in transforms.items()}


def _ease(local):
    return (1.0 - math.cos(math.pi * local)) / 2.0


def _motion_fractions(phase):
    """Return (rear, front) fold fractions for a collision-free full cycle."""
    if phase < 0.25:
        return _ease(phase * 4.0), 0.0
    if phase < 0.50:
        return 1.0, _ease((phase - 0.25) * 4.0)
    if phase < 0.75:
        return 1.0, 1.0 - _ease((phase - 0.50) * 4.0)
    return 1.0 - _ease((phase - 0.75) * 4.0), 0.0


def pose(angle_rad):
    inv = _print_inverse()
    phase = (angle_rad / (2.0 * math.pi)) % 1.0
    # Fold both rear/inner arms first, then both front/outer arms.  Reverse
    # that order to unfold.  Cross-side arms stay in disjoint half-planes.
    rear_fold, front_fold = _motion_fractions(phase)
    fractions = {"br": rear_fold, "bl": rear_fold, "fr": front_fold, "fl": front_fold}
    deployed = L.arm_geometry()
    pivots = L.pivots()
    targets = {"fr": 90.0, "fl": 90.0, "br": -90.0, "bl": -90.0}
    out = {"spine": inv["spine"]}
    for corner in ("fr", "fl", "br", "bl"):
        start = deployed[corner][0]
        # the toothed hinge only locks on whole teeth: fold by the nearest whole-tooth turn
        turn = round(_shortest_delta(start, targets[corner]) / L.HZ_STEP) * L.HZ_STEP
        arm_angle = start + fractions[corner] * turn
        px, py = pivots[corner]
        # while it turns, the arm hangs HZ_LIFT lower (knob backed off) so the teeth pass
        moving = 0.0 < fractions[corner] < 1.0
        z0 = L.ARM_Z0 - (L.HZ_LIFT if moving else 0.0)
        out[f"arm_{corner}"] = L.T(px, py, z0) @ L.Rz(arm_angle) @ inv["arm"]
    return out


def slider_pose(angle_rad):
    inv = _print_inverse()
    travel = (1.0 - math.cos(angle_rad)) / 2.0
    x = L.P["ARM_SLOT_R0"] + travel * (L.P["ARM_SLOT_R1"] - L.P["ARM_SLOT_R0"])
    return {
        "arm": inv["arm"],
        "rod": L.T(x, 0, L.P["SPINE_H"] / 2),
    }


def _exact_cycle(parts, pose_fn, pairs, steps, source):
    """Exact mesh intersections and exact gaps below SEARCH_MM.

    Manifold transforms are lazy, so building each solid once makes this
    model-local check hundreds of times faster than reconstructing a manifold
    at every pose.  Every required clearance is below SEARCH_MM; a returned
    cap is therefore a rigorous passing lower bound.
    """
    meshes = _load_parts(parts, HERE)
    base = {name: _mesh_to_manifold(mesh) for name, mesh in meshes.items()}
    reports = [
        PairReport(
            a=rule.a,
            b=rule.b,
            required_clearance_mm=rule.min_clearance_mm,
            allowed_intersection_mm3=rule.max_intersection_mm3,
        )
        for rule in pairs
    ]
    errors = []
    for angle in np.linspace(0.0, 2.0 * math.pi, steps, endpoint=False):
        angle_deg = math.degrees(float(angle))
        try:
            matrices = pose_fn(float(angle))
            posed = {
                name: solid.transform(_coerce_transform(matrices[name], name)[:3, :].tolist())
                for name, solid in base.items()
            }
        except Exception as exc:
            errors.append(f"Pose failed at {angle_deg:.6g} deg: {exc}")
            break
        for rule, result in zip(pairs, reports):
            a, b = posed[rule.a], posed[rule.b]
            try:
                ba, bb = a.bounding_box(), b.bounding_box()
                overlap = [min(ba[i + 3], bb[i + 3]) - max(ba[i], bb[i]) for i in range(3)]
                volume = 0.0
                if all(axis > 1e-12 for axis in overlap):
                    intersection = a ^ b
                    status = intersection.status()
                    if status.name != "NoError":
                        raise RuntimeError(f"intersection failed: {status.name}")
                    volume = max(0.0, float(intersection.volume()))
                clearance = 0.0 if volume > 1e-6 else max(0.0, float(a.min_gap(b, SEARCH_MM)))
            except Exception as exc:
                message = f"Check failed at {angle_deg:.6g} deg: {exc}"
                if len(result.errors) < 5 and message not in result.errors:
                    result.errors.append(message)
                continue
            if volume > result.max_intersection_mm3:
                result.max_intersection_mm3 = volume
                result.max_intersection_angle_deg = angle_deg
            if clearance < result.min_clearance_mm:
                result.min_clearance_mm = clearance
                result.min_clearance_angle_deg = angle_deg

    for rule, result in zip(pairs, reports):
        result.passed = (
            not result.errors
            and not math.isinf(result.min_clearance_mm)
            and result.max_intersection_mm3 <= rule.max_intersection_mm3 + 1e-6
            and result.min_clearance_mm + 1e-4 >= rule.min_clearance_mm
        )
    return AssemblyReport(
        passed=not errors and all(result.passed for result in reports),
        steps=steps,
        part_names=list(meshes),
        pairs=reports,
        source=source,
        errors=errors,
        clearance_method=f"manifold3d exact Boolean intersection and min_gap capped at {SEARCH_MM:g} mm",
    )


def run():
    return _exact_cycle(PARTS, pose, PAIRS, STEPS, f"{Path(__file__).resolve()}#fold")


def run_slider():
    return _exact_cycle(
        SLIDER_PARTS,
        slider_pose,
        SLIDER_PAIRS,
        SLIDER_STEPS,
        f"{Path(__file__).resolve()}#slider",
    )


if __name__ == "__main__":
    reports = (run(), run_slider())
    for report in reports:
        for pair in report.pairs:
            status = "PASS" if pair.passed else "FAIL"
            print(
                f"{status} {pair.a}/{pair.b}: clearance {pair.min_clearance_mm:.3f} mm; "
                f"intersection {pair.max_intersection_mm3:.6g} mm^3"
            )
    raise SystemExit(0 if all(report.passed for report in reports) else 1)
