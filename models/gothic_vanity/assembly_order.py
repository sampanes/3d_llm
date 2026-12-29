"""Can it be put together, and does it STAY together?

1. Every part slides along its assembly path without touching anything (twist-on caps: down, then a quarter turn).
2. With everything home, every part is pushed 1 mm in six directions: something has to stop it, or it is listed in
   FREE with the reason.  Friction does not count.  Uses the PLYs that model.py writes."""
import math
import sys
from pathlib import Path

import manifold3d as m3
import numpy as np
import trimesh

import panels as pn

G = pn.G
ASM = Path(__file__).resolve().parent / "output" / "asm"
SWING = 1.3     # mm the feet of a U frame are held behind the panel while it slides down
FRAMES = {"trim_front": "front", "trim_wall2": "wall2"}
DIRS = {"left": (-1, 0, 0), "right": (1, 0, 0), "front": (0, -1, 0), "back": (0, 1, 0), "up": (0, 0, 1), "down": (0, 0, -1)}
CAPS = {f"candle_{s}": (x * G.XC, -G.YC) for s, x in (("left", -1), ("right", 1))}
CAPS.update({f"finial_rear_{s}": (x * G.XC, G.YC) for s, x in (("left", -1), ("right", 1))})
UP, DOWN = [(0, 0, 90), (0, 0, 0)], [(0, 0, 45), (0, 0, 0)]
STEPS = [("arcade_low", UP), ("arcade_high", DOWN), ("wall2", [(130, 0, 0), (0, 0, 0)]), ("trim_wall2", UP),
         ("trim_side_left", None), ("trim_side_right", None), ("trim_back", None), ("trim_front", UP),
         ("side_left", UP), ("side_right", UP), ("front", UP), ("back", UP),
         ("liner_1", UP), ("liner_2", UP), ("rim_oval_1", None), ("rim_oval_2", None), ("block_front", UP), ("block_rear", UP)]
WITH = {"side_left": ["trim_side_left"], "side_right": ["trim_side_right"], "back": ["trim_back"], "front": ["trim_front"]}   # go in as one
FREE = {("block_front", "up"): "lifts out on purpose", ("block_rear", "up"): "lifts out on purpose",
        ("rim_oval_1", "up"): "spring clips", ("rim_oval_2", "up"): "spring clips"}
PLAY = 1.0


def load(name):
    out = []
    for f in sorted(ASM.glob("*.ply")):
        if f.stem.split("__")[1] in (name, f"{name}_black", f"{name}_pink"):
            t = trimesh.load(f, process=False)
            out.append(m3.Manifold(m3.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32))).simplify(0.02))
    assert out, name
    return m3.Manifold.batch_boolean(out, m3.OpType.Add)


def spin(part, at, deg):
    return part.translate((-at[0], -at[1], 0)).rotate((0, 0, deg)).translate((at[0], at[1], 0))


def main():
    names = ["core"] + [n for n, _ in STEPS] + list(CAPS)
    P, bad, built = {n: load(n) for n in names}, 0, None
    built = P["core"]

    def report(good, text):
        nonlocal bad
        bad += not good
        print(f"  [{'OK' if good else 'X'}] {text}")
    print("goes together:")
    for name, path in STEPS:
        if path is None:                                    # pressed or hooked on to its panel beforehand, or springs in
            built = built + P[name] if name.startswith("rim") else built
            continue
        part = P[name]
        for q in WITH.get(name, []):
            part = part + P[q]
        if name in FRAMES:
            panel, low = P[FRAMES[name]], part.trim_by_plane((0, 0, -1), -(G.WALL_TOP - 11.0))
            high = part.trim_by_plane((0, 0, 1), G.WALL_TOP - 11.0)
            worst = max((q.translate((0, y, z)) ^ panel).volume() for z in np.linspace(0, 60, 31) for q, y in ((low, SWING), (high, 0.0)))
            worst = max([worst] + [(low.translate((0, y, 0)) ^ panel).volume() for y in np.linspace(0, SWING, 6)])
        else:
            worst = 0.0
            for a, b in zip(path, path[1:]):
                a, b = np.array(a, float), np.array(b, float)
                for t in np.linspace(0, 1, 41):
                    worst = max(worst, (built ^ part.translate(tuple(a + t * (b - a)))).volume())
        report(worst < 0.05, f"{name}: overlap on the way in {worst:.3f} mm3")
        if name != "trim_front":                            # that one goes in with its panel
            built = built + part
    for name, at in CAPS.items():
        drop = max((built ^ spin(P[name], at, -90).translate((0, 0, z))).volume() for z in np.linspace(0.05, 12, 25))
        turn = max((built ^ spin(P[name], at, -90 + d)).volume() for d in range(0, 91, 5))
        past = (built ^ spin(P[name], at, 10)).volume()
        report(drop < 0.05 and turn < 2.0 and past > 0.5, f"{name}: drops on {drop:.3f}, click while turning {turn:.2f}, stop after a quarter turn {past:.2f} mm3")
        built = built + P[name]
    print("stays together:")
    for n in names[1:]:
        rest = [(k, P[k]) for k in names if k != n]
        loose = []
        for d, v in DIRS.items():
            moved = P[n].translate(tuple(PLAY * q for q in v))
            if d == "down" and n != "core" and moved.bounding_box()[2] < 0:
                continue
            if not any((moved ^ o).volume() > 0.3 for _, o in rest):
                loose.append(d)
        wrong = [d for d in loose if (n, d) not in FREE]
        note = "; ".join(f"{d}: {FREE[n, d]}" for d in loose if (n, d) in FREE)
        report(not wrong, f"{n}: " + (f"FREE to move {', '.join(wrong)}" if wrong else "held all round") + (f" ({note})" if note else ""))
    print("ASSEMBLY OK" if not bad else f"{bad} problems")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
