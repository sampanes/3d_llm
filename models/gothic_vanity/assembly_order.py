"""Can it be put together?  Slides every part along its assembly path and looks for collisions.

Order: arcades + walls into the block, side panels hook on from below, front and back press on,
the four posts push up from underneath, then rims, finials and the stone."""
import sys
from pathlib import Path

import manifold3d as m3
import numpy as np
import trimesh

ASM = Path(__file__).resolve().parent / "output" / "asm"


def load(*names):
    out = []
    for f in sorted(ASM.glob("*.ply")):
        if any(f.stem.split("__")[1].startswith(n) for n in names):
            t = trimesh.load(f, process=False)
            out.append(m3.Manifold(m3.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32))).simplify(0.02))
    assert out, names
    return m3.Manifold.batch_boolean(out, m3.OpType.Add)


CLICK = 1.5     # mm3 the trim frames may bite on their way in: two bumps riding over the ridge
STEPS = [   # name, path of offsets from far away to home
    ("arcade_low", [(0, -20, 0), (0, 0, 0)]), ("arcade_high", [(0, -20, 0), (0, 0, 0)]),
    ("wall3", [(0, 0, 60), (0, 0, 0)]), ("wall2", [(0, 0, 60), (0, 0, 0)]),
    ("trim_wall3", [(0, 0, 60), (0, 0, 0)]), ("trim_wall2", [(0, 0, 60), (0, 0, 0)]),
    ("side_left", [(-12, 0, -6.35), (0, 0, -6.35), (0, 0, 0)]), ("side_right", [(12, 0, -6.35), (0, 0, -6.35), (0, 0, 0)]),
    ("front", [(0, -12, 0), (0, 0, 0)]), ("back", [(0, 12, 0), (0, 0, 0)]),
    ("trim_front", [(0, 0, 60), (0, 0, 0)]), ("trim_back", [(0, 0, 20), (0, 0, 0)]),
    ("trim_side_left", [(0, -16, 12), (0, 0, 0)]), ("trim_side_right", [(0, -16, 12), (0, 0, 0)]),
    *[(f"post_{a}_{b}", [(0, 0, None), (0, 0, 0)]) for a in ("front", "rear") for b in ("left", "right")],
    *[(f"rim_oval_{i}", [(0, 0, 30), (0, 0, 0)]) for i in (1, 2)],
    *[(f"finial_{a}_{b}", [(0, 0, 20), (0, 0, 0)]) for a in ("front", "rear") for b in ("left", "right")],
    ("stone", [(0, -10, 0), (0, 0, 0)]),
    ("block_front", [(0, 0, 70), (0, 0, 0)]), ("block_rear", [(0, 0, 70), (0, 0, 0)]),       # last: they swap with everything in place
]


def main():
    built, bad = load("core"), 0
    for name, path in STEPS:
        part = load(name)
        drop = -(part.bounding_box()[5] + 8.0)              # None = start right below everything
        path = [tuple(drop if q is None else q for q in p) for p in path]
        worst = 0.0
        for a, b in zip(path, path[1:]):
            a, b = np.array(a, float), np.array(b, float)
            n = min(24, max(2, int(np.abs(b - a).max() / 1.5)))
            for t in np.linspace(0, 1, n + 1):
                worst = max(worst, (built ^ part.translate(tuple(a + t * (b - a)))).volume())
        home = (built ^ part).volume()
        limit = CLICK if name in ("trim_front", "trim_wall2", "trim_wall3") else 0.05
        good = worst < limit and home < 0.05
        print(f"  [{'OK' if good else 'X'}] {name}: worst overlap on the way in {worst:.3f} mm3")
        bad += not good
        built = built + part
    print("ASSEMBLY ORDER OK" if not bad else f"{bad} parts cannot be fitted")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
