"""Roll sweep for the laptop flip holder: everything above the roll axis turns
+-ROLL_MAX about Y while the mount, rear cheek and axle bolt stay put.
Input angle a in [0, 2 pi) maps to roll = ROLL_MAX * sin(a)."""
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import layout as L  # noqa: E402

from scripts.assembly_check import PairRule  # noqa: E402

_INST = L.instances()
PARTS = {name: HERE / "output" / f"{part}.stl" for name, (part, _, _) in _INST.items()}
STEPS = 24
ARMHEAD_CLR = 2.0

_FIXED = [n for n, (_, _, mv) in _INST.items() if not mv]
_MOVING = [n for n, (_, _, mv) in _INST.items() if mv]

# designed contacts / gaps smaller than the default (see spec.md "Clearance rules")
_SPECIAL = {
    frozenset(("rear_cheek", "lug_rear")): 0.1,     # lock face, 0.2 by design
    frozenset(("rear_cheek", "lock_bolt")): 0.1,    # passes the arc slot, head 0.2 off
    frozenset(("mount", "lug_front")): 0.3,         # stub inside the seat, 0.8 face gap
}


def _print_inverse():
    tr = json.loads((HERE / "output" / "print_transforms.json").read_text(encoding="ascii"))
    return {k: np.linalg.inv(np.array(v)) for k, v in tr.items()}


def _boxes():
    """World AABB of every instance over the roll range (-max, 0, +max)."""
    import trimesh
    inv = _print_inverse()
    meshes, out = {}, {}
    for name, (part, place, moving) in _INST.items():
        if part not in meshes:
            meshes[part] = trimesh.load(HERE / "output" / f"{part}.stl", force="mesh").vertices
        rolls = (-L.P["ROLL_MAX"], 0.0, L.P["ROLL_MAX"]) if moving else (0.0,)
        pts = []
        for r in rolls:
            M = L.roll_matrix(r) @ place @ inv[part] if moving else place @ inv[part]
            pts.append(trimesh.transform_points(meshes[part], M))
        pts = np.vstack(pts)
        out[name] = (pts.min(0), pts.max(0))
    return out


def _near(a, b, margin=5.0):
    (alo, ahi), (blo, bhi) = _BOX[a], _BOX[b]
    return bool(np.all(alo - margin <= bhi) and np.all(blo - margin <= ahi))


try:
    _BOX = _boxes()
except (OSError, ValueError):      # outputs not built yet: check every pair
    _BOX = None

PAIRS = []
for f in _FIXED:
    for m in _MOVING:
        if _BOX is not None and not _near(f, m):
            continue   # boxes never within 5 mm over the whole roll range
        if f == "axle_bolt" and m in ("lug_rear",):
            PAIRS.append(PairRule(f, m, min_clearance_mm=0.3))
            continue
        default = ARMHEAD_CLR if f == "armhead" else 0.5
        PAIRS.append(PairRule(f, m, min_clearance_mm=_SPECIAL.get(frozenset((f, m)), default)))
# the arm head is fixed with the mount; its tongue, pipe and hub are photo-measured, so keep 2 mm
for f in _FIXED:
    if f != "armhead":
        PAIRS.append(PairRule("armhead", f, min_clearance_mm=ARMHEAD_CLR))
# laptop against the holder parts that ride with it (constant, but checks the fit)
for m in _MOVING:
    if m == "laptop":
        continue
    touching = m.startswith(("cup_", "slider_head_", "thumbscrew_"))
    PAIRS.append(PairRule("laptop", m, min_clearance_mm=0.0 if touching else 1.0))


def pose(angle_rad):
    inv = _print_inverse()
    roll = L.P["ROLL_MAX"] * math.sin(angle_rad)
    R = L.roll_matrix(roll)
    out = {}
    for name, (part, place, moving) in _INST.items():
        world = place @ inv[part]
        out[name] = (R @ world) if moving else world
    return out
