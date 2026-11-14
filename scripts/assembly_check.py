"""Sweep a moving STL assembly through a full cycle and check interference.

The model-local definition is ordinary Python so motion can be expressed with
the same equations that generated the parts::

    from scripts.assembly_check import PairRule

    PARTS = {"driver": "output/driver.stl", "follower": "output/follower.stl"}
    PAIRS = [PairRule("driver", "follower", min_clearance_mm=0.20)]
    STEPS = 180

    def pose(theta):
        return {"driver": rotation_z(theta), "follower": rotation_z(-theta / 2)}

Relative STL paths are resolved beside ``assembly.py``.  ``pose`` returns a
4x4 transform for each moving part; omitted parts use the identity transform.
Only pairs listed in ``PAIRS`` are checked.  If ``PAIRS`` is absent, every
pair is checked except those in optional ``EXCLUDE_PAIRS``.

This is a sampled check, not a continuous-motion proof.  Increase ``STEPS``
until the worst angle and clearance converge, and keep intentional contact
pairs out of ``PAIRS`` unless zero-clearance contact is what you want to test.

Usage:
    .venv\\Scripts\\python -m scripts.assembly_check models\\foo\\assembly.py
"""

from __future__ import annotations

import importlib.util
import itertools
import json
import math
import sys
from dataclasses import asdict, dataclass, field
from numbers import Integral
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Mapping, Sequence

import click
import numpy as np

TAU = 2.0 * math.pi


@dataclass(frozen=True)
class PairRule:
    """Acceptance limits for a pair of parts that should not interfere."""

    a: str
    b: str
    min_clearance_mm: float = 0.0
    max_intersection_mm3: float = 0.0

    def __post_init__(self) -> None:
        if not self.a or not self.b or self.a == self.b:
            raise ValueError("PairRule requires two different, non-empty part names")
        if not math.isfinite(self.min_clearance_mm) or self.min_clearance_mm < 0:
            raise ValueError("min_clearance_mm must be finite and >= 0")
        if not math.isfinite(self.max_intersection_mm3) or self.max_intersection_mm3 < 0:
            raise ValueError("max_intersection_mm3 must be finite and >= 0")


@dataclass
class PairReport:
    a: str
    b: str
    required_clearance_mm: float
    allowed_intersection_mm3: float
    min_clearance_mm: float = math.inf
    min_clearance_angle_deg: float = 0.0
    max_intersection_mm3: float = 0.0
    max_intersection_angle_deg: float = 0.0
    passed: bool = False
    errors: list[str] = field(default_factory=list)


@dataclass
class AssemblyReport:
    passed: bool
    steps: int
    part_names: list[str]
    pairs: list[PairReport]
    source: str | None = None
    errors: list[str] = field(default_factory=list)
    clearance_method: str = "manifold3d min_gap and Boolean intersection over full surfaces"

    def summary_dict(self) -> dict[str, Any]:
        data = asdict(self)
        for pair in data["pairs"]:
            if math.isinf(pair["min_clearance_mm"]):
                pair["min_clearance_mm"] = None
        return data


def identity() -> np.ndarray:
    """Return a fresh 4x4 identity transform."""

    return np.eye(4, dtype=float)


def rotation_z(angle_rad: float, translation: Sequence[float] = (0.0, 0.0, 0.0)) -> np.ndarray:
    """Return a homogeneous Z-rotation transform with an optional translation."""

    c, s = math.cos(angle_rad), math.sin(angle_rad)
    out = np.array(
        [[c, -s, 0.0, 0.0], [s, c, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0], [0.0, 0.0, 0.0, 1.0]],
        dtype=float,
    )
    xyz = np.asarray(translation, dtype=float)
    if xyz.shape != (3,) or not np.isfinite(xyz).all():
        raise ValueError("translation must be three finite numbers")
    out[:3, 3] = xyz
    return out


def _coerce_rule(value: PairRule | Mapping[str, Any] | Sequence[Any]) -> PairRule:
    if isinstance(value, PairRule):
        return value
    if isinstance(value, Mapping):
        return PairRule(**value)
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
        if len(value) == 2:
            return PairRule(str(value[0]), str(value[1]))
        if len(value) == 3:
            return PairRule(str(value[0]), str(value[1]), float(value[2]))
        if len(value) == 4:
            return PairRule(str(value[0]), str(value[1]), float(value[2]), float(value[3]))
    raise TypeError(f"Invalid pair rule: {value!r}")


def _normalise_rules(
    names: Sequence[str],
    rules: Sequence[PairRule | Mapping[str, Any] | Sequence[Any]] | None,
    exclude_pairs: Sequence[Sequence[str]] | None,
) -> list[PairRule]:
    known = set(names)
    excluded = {frozenset((str(p[0]), str(p[1]))) for p in (exclude_pairs or [])}
    if rules is None:
        result = [
            PairRule(a, b)
            for a, b in itertools.combinations(names, 2)
            if frozenset((a, b)) not in excluded
        ]
    else:
        result = [_coerce_rule(rule) for rule in rules]
        result = [r for r in result if frozenset((r.a, r.b)) not in excluded]

    seen: set[frozenset[str]] = set()
    for rule in result:
        missing = {rule.a, rule.b} - known
        if missing:
            raise ValueError(f"Pair {rule.a}/{rule.b} references unknown parts: {sorted(missing)}")
        key = frozenset((rule.a, rule.b))
        if key in seen:
            raise ValueError(f"Duplicate pair rule for {rule.a}/{rule.b}")
        seen.add(key)
    if not result:
        raise ValueError("No assembly pairs remain to check")
    return result


def _load_parts(parts: Mapping[str, Any], base_dir: Path | None) -> dict[str, Any]:
    import trimesh

    if len(parts) < 2:
        raise ValueError("Assembly needs at least two named parts")
    loaded: dict[str, trimesh.Trimesh] = {}
    for raw_name, source in parts.items():
        name = str(raw_name)
        if not name:
            raise ValueError("Part names cannot be empty")
        if isinstance(source, trimesh.Trimesh):
            mesh = source.copy()
        else:
            path = Path(source)
            if not path.is_absolute() and base_dir is not None:
                path = base_dir / path
            path = path.resolve()
            if not path.is_file():
                raise FileNotFoundError(f"Part {name!r} not found: {path}")
            mesh = trimesh.load_mesh(path, force="mesh")
        if mesh.is_empty:
            raise ValueError(f"Part {name!r} contains no geometry")
        if not mesh.is_watertight or not mesh.is_volume:
            raise ValueError(f"Part {name!r} must be a watertight volume for interference checks")
        components = trimesh.graph.connected_components(
            mesh.face_adjacency,
            nodes=np.arange(len(mesh.faces)),
        )
        if len(components) != 1:
            raise ValueError(
                f"Part {name!r} must be one face-connected solid; found {len(components)} components"
            )
        loaded[name] = mesh
    return loaded


def _coerce_transform(value: Any, part_name: str) -> np.ndarray:
    if value is None:
        return identity()
    matrix = np.asarray(value, dtype=float)
    if matrix.shape != (4, 4) or not np.isfinite(matrix).all():
        raise ValueError(f"Pose for {part_name!r} must be a finite 4x4 transform")
    if not np.allclose(matrix[3], (0.0, 0.0, 0.0, 1.0), atol=1e-9):
        raise ValueError(f"Pose for {part_name!r} has an invalid homogeneous last row")
    rotation = matrix[:3, :3]
    if not np.allclose(rotation.T @ rotation, np.eye(3), atol=1e-8) or not math.isclose(
        float(np.linalg.det(rotation)), 1.0, abs_tol=1e-8
    ):
        raise ValueError(f"Pose for {part_name!r} must contain a rigid, right-handed rotation")
    return matrix


def _posed_meshes(meshes: Mapping[str, Any], pose: Callable[[float], Mapping[str, Any]], angle: float) -> dict[str, Any]:
    transforms = pose(float(angle))
    if transforms is None:
        transforms = {}
    if not isinstance(transforms, Mapping):
        raise TypeError("pose(theta) must return a mapping of part names to 4x4 transforms")
    unknown = set(transforms) - set(meshes)
    if unknown:
        raise ValueError(f"pose(theta) returned unknown parts: {sorted(unknown)}")
    out = {}
    for name, mesh in meshes.items():
        moved = mesh.copy()
        moved.apply_transform(_coerce_transform(transforms.get(name), name))
        out[name] = moved
    return out


def _aabb_distance(a: Any, b: Any) -> float:
    gap = np.maximum(np.maximum(a.bounds[0] - b.bounds[1], b.bounds[0] - a.bounds[1]), 0.0)
    return float(np.linalg.norm(gap))


def _aabb_has_volume_overlap(a: Any, b: Any) -> bool:
    overlap = np.minimum(a.bounds[1], b.bounds[1]) - np.maximum(a.bounds[0], b.bounds[0])
    return bool(np.all(overlap > 1e-12))


def _mesh_to_manifold(mesh: Any) -> Any:
    """Convert a validated trimesh mesh to Manifold without reloading it."""

    import manifold3d

    manifold_mesh = manifold3d.Mesh(
        vert_properties=np.ascontiguousarray(mesh.vertices, dtype=np.float32),
        tri_verts=np.ascontiguousarray(mesh.faces, dtype=np.uint32),
    )
    result = manifold3d.Manifold(manifold_mesh)
    if result.status() != manifold3d.Error.NoError:
        raise RuntimeError(f"manifold3d rejected posed mesh: {result.status().name}")
    if result.is_empty():
        raise RuntimeError("manifold3d produced an empty posed mesh")
    return result


def _surface_clearance(a: Any, b: Any, manifold_a: Any, manifold_b: Any) -> float:
    """Return the full-surface minimum gap using manifold3d's triangle search."""

    combined_min = np.minimum(a.bounds[0], b.bounds[0])
    combined_max = np.maximum(a.bounds[1], b.bounds[1])
    diagonal = float(np.linalg.norm(combined_max - combined_min))
    if not math.isfinite(diagonal):
        raise RuntimeError("Could not compute a finite clearance search bound")
    # The combined AABB diagonal bounds every point-to-point distance between
    # the two meshes, and the small pad avoids equality at the API limit.
    search_length = max(1e-6, diagonal * (1.0 + 1e-6) + 1e-6)
    clearance = float(manifold_a.min_gap(manifold_b, search_length))
    if not math.isfinite(clearance):
        raise RuntimeError("manifold3d returned a non-finite clearance")
    return max(0.0, clearance)


def _intersection_volume(a: Any, b: Any, manifold_a: Any, manifold_b: Any) -> float:
    if not _aabb_has_volume_overlap(a, b):
        return 0.0
    intersection = manifold_a ^ manifold_b
    status = intersection.status()
    if status.name != "NoError":
        raise RuntimeError(f"manifold3d intersection failed: {status.name}")
    volume = float(intersection.volume())
    if not math.isfinite(volume):
        raise RuntimeError("manifold3d returned a non-finite intersection volume")
    return max(0.0, volume)


def _require_integral(name: str, value: Any, minimum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, Integral):
        raise ValueError(f"{name} must be an integer >= {minimum}")
    result = int(value)
    if result < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    return result


def _require_nonnegative_finite(name: str, value: Any) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be finite and >= 0") from exc
    if not math.isfinite(result) or result < 0:
        raise ValueError(f"{name} must be finite and >= 0")
    return result


def check_cycle(
    parts: Mapping[str, Any],
    pose: Callable[[float], Mapping[str, Any]],
    pairs: Sequence[PairRule | Mapping[str, Any] | Sequence[Any]] | None = None,
    *,
    exclude_pairs: Sequence[Sequence[str]] | None = None,
    steps: int = 180,
    max_clearance_samples: int = 2_000,
    intersection_tolerance_mm3: float = 1e-6,
    clearance_tolerance_mm: float = 1e-4,
    base_dir: str | Path | None = None,
    source: str | None = None,
) -> AssemblyReport:
    """Sample ``pose`` over one revolution and return worst pair metrics.

    ``intersection_tolerance_mm3`` and ``clearance_tolerance_mm`` are numeric
    comparison tolerances, not design clearance.  Put the required design gap
    on each :class:`PairRule`.
    """

    steps = _require_integral("steps", steps, 3)
    # Retained for API compatibility with early assembly definitions. Exact
    # manifold3d gap checks no longer sample vertices, but rejecting malformed
    # legacy settings prevents silent truncation or configuration mistakes.
    _require_integral("max_clearance_samples", max_clearance_samples, 8)
    intersection_tolerance_mm3 = _require_nonnegative_finite(
        "intersection_tolerance_mm3", intersection_tolerance_mm3
    )
    clearance_tolerance_mm = _require_nonnegative_finite(
        "clearance_tolerance_mm", clearance_tolerance_mm
    )

    base = Path(base_dir).resolve() if base_dir is not None else None
    meshes = _load_parts(parts, base)
    rules = _normalise_rules(list(meshes), pairs, exclude_pairs)
    reports = [
        PairReport(
            a=r.a,
            b=r.b,
            required_clearance_mm=r.min_clearance_mm,
            allowed_intersection_mm3=r.max_intersection_mm3,
        )
        for r in rules
    ]

    global_errors: list[str] = []
    for angle in np.linspace(0.0, TAU, steps, endpoint=False):
        try:
            moved = _posed_meshes(meshes, pose, float(angle))
        except Exception as exc:
            global_errors.append(f"Pose failed at {math.degrees(angle):.6g} deg: {exc}")
            break

        angle_deg = float(math.degrees(angle))
        try:
            moved_manifolds = {name: _mesh_to_manifold(mesh) for name, mesh in moved.items()}
        except Exception as exc:
            global_errors.append(f"Mesh conversion failed at {angle_deg:.6g} deg: {exc}")
            break
        for rule, result in zip(rules, reports):
            a, b = moved[rule.a], moved[rule.b]
            manifold_a, manifold_b = moved_manifolds[rule.a], moved_manifolds[rule.b]
            try:
                volume = _intersection_volume(a, b, manifold_a, manifold_b)
            except Exception as exc:
                message = f"Intersection failed at {angle_deg:.6g} deg: {exc}"
                if len(result.errors) < 5 and message not in result.errors:
                    result.errors.append(message)
                continue

            if volume > result.max_intersection_mm3:
                result.max_intersection_mm3 = volume
                result.max_intersection_angle_deg = angle_deg

            if volume > intersection_tolerance_mm3:
                clearance = 0.0
            else:
                lower_bound = _aabb_distance(a, b)
                if lower_bound >= result.min_clearance_mm:
                    continue
                try:
                    clearance = _surface_clearance(a, b, manifold_a, manifold_b)
                except Exception as exc:
                    message = f"Clearance failed at {angle_deg:.6g} deg: {exc}"
                    if len(result.errors) < 5 and message not in result.errors:
                        result.errors.append(message)
                    continue
            if clearance < result.min_clearance_mm:
                result.min_clearance_mm = clearance
                result.min_clearance_angle_deg = angle_deg

    for rule, result in zip(rules, reports):
        result.passed = (
            not result.errors
            and not math.isinf(result.min_clearance_mm)
            and result.max_intersection_mm3
            <= rule.max_intersection_mm3 + intersection_tolerance_mm3
            and result.min_clearance_mm + clearance_tolerance_mm >= rule.min_clearance_mm
        )

    return AssemblyReport(
        passed=not global_errors and all(result.passed for result in reports),
        steps=steps,
        part_names=list(meshes),
        pairs=reports,
        source=source,
        errors=global_errors,
    )


def _load_module(path: Path) -> ModuleType:
    name = f"_assembly_definition_{abs(hash(path))}"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load assembly definition: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    try:
        spec.loader.exec_module(module)
    finally:
        try:
            sys.path.remove(str(path.parent))
        except ValueError:
            pass
    return module


def _validate_allowed_part_paths(
    parts: Mapping[str, Any],
    base_dir: Path,
    allowed_part_paths: Sequence[str | Path],
) -> None:
    """Ensure every file-backed part belongs to the caller's fresh-output set."""

    import trimesh

    allowed = {Path(path).resolve() for path in allowed_part_paths}
    for raw_name, source in parts.items():
        name = str(raw_name)
        if isinstance(source, trimesh.Trimesh):
            raise ValueError(
                f"Part {name!r} is an in-memory mesh; cannot verify it was refreshed by this build"
            )
        try:
            part_path = Path(source)
        except TypeError as exc:
            raise TypeError(f"Part {name!r} must be an STL path when allowed_part_paths is used") from exc
        if not part_path.is_absolute():
            part_path = base_dir / part_path
        part_path = part_path.resolve()
        if part_path not in allowed:
            raise ValueError(
                f"Part {name!r} ({part_path}) was not one of the outputs refreshed by this build"
            )


def check_definition_file(
    path: str | Path,
    *,
    steps: int | None = None,
    allowed_part_paths: Sequence[str | Path] | None = None,
) -> AssemblyReport:
    """Load a model-local ``assembly.py`` and run its declared cycle check."""

    definition = Path(path).resolve()
    if not definition.is_file():
        raise FileNotFoundError(f"Assembly definition not found: {definition}")
    module = _load_module(definition)
    if not hasattr(module, "PARTS") or not isinstance(module.PARTS, Mapping):
        raise ValueError("assembly.py must define a PARTS mapping")
    if not hasattr(module, "pose") or not callable(module.pose):
        raise ValueError("assembly.py must define pose(theta_rad)")
    if allowed_part_paths is not None:
        _validate_allowed_part_paths(module.PARTS, definition.parent, allowed_part_paths)

    chosen_steps = steps if steps is not None else getattr(module, "STEPS", 180)
    return check_cycle(
        module.PARTS,
        module.pose,
        getattr(module, "PAIRS", None),
        exclude_pairs=getattr(module, "EXCLUDE_PAIRS", None),
        steps=chosen_steps,
        max_clearance_samples=getattr(module, "MAX_CLEARANCE_SAMPLES", 2_000),
        intersection_tolerance_mm3=getattr(module, "INTERSECTION_TOLERANCE_MM3", 1e-6),
        clearance_tolerance_mm=getattr(module, "CLEARANCE_TOLERANCE_MM", 1e-4),
        base_dir=definition.parent,
        source=str(definition),
    )


@click.command("assembly-check")
@click.argument("definition_file", type=click.Path(exists=True, dir_okay=False))
@click.option("--steps", type=click.IntRange(min=3), default=None, help="Override assembly.py STEPS")
@click.option("-o", "--output", type=click.Path(dir_okay=False), default=None, help="Write JSON report")
def cli(definition_file: str, steps: int | None, output: str | None) -> None:
    """Sweep the moving assembly declared by DEFINITION_FILE."""

    try:
        report = check_definition_file(definition_file, steps=steps)
    except Exception as exc:
        raise click.ClickException(str(exc)) from exc

    for pair in report.pairs:
        status = "PASS" if pair.passed else "FAIL"
        click.echo(
            f"{status} {pair.a}/{pair.b}: clearance {pair.min_clearance_mm:.4f} mm "
            f"at {pair.min_clearance_angle_deg:.2f} deg; intersection "
            f"{pair.max_intersection_mm3:.6g} mm^3 at {pair.max_intersection_angle_deg:.2f} deg"
        )
        for error in pair.errors:
            click.echo(f"  ERROR: {error}")
    for error in report.errors:
        click.echo(f"ERROR: {error}")

    if output:
        output_path = Path(output).resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report.summary_dict(), indent=2), encoding="utf-8")
        click.echo(f"report -> {output_path}")

    if not report.passed:
        raise click.ClickException("Assembly motion check failed")
    click.echo("ALL ASSEMBLY CHECKS PASSED")


if __name__ == "__main__":
    cli()
