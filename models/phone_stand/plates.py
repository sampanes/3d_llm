"""
Print plates for the tactical style, from the output/ STLs (run after a build).  Each plate is a
set of STLs in ONE frame, one per colour, for print-lan's slice_multi.py (parts kept in register):
  base    t_base (black) + t_base_inlay (gold)
  arm     t_arm + 2 x t_pad (black) + t_arm_inlay (gold)
  knob    t_knob + 8 x t_stud (gold) + t_knob_inlay (black); nut pause
  cradle  t_cradle + 2 x disc (brown): single colour, plain printer.py slice
Writes output/plates/*.stl.
"""
from pathlib import Path

import numpy as np
import trimesh

OUT = Path(__file__).resolve().parent / "output"
PL = OUT / "plates"


def load(n):
    return trimesh.load(OUT / f"{n}.stl", force="mesh")


def at(m, x, y):
    m = m.copy()
    lo = m.bounds[0]
    c = (m.bounds[0] + m.bounds[1]) / 2
    m.apply_translation([x - c[0], y - c[1], -lo[2]])
    return m


def main():
    PL.mkdir(exist_ok=True)
    load("t_base").export(PL / "base_black.stl")
    load("t_base_inlay").export(PL / "base_gold.stl")

    arm = load("t_arm")
    x1 = arm.bounds[1][0]
    pad = load("t_pad")
    pads = [at(pad, x1 + 10 + 13 * i, 0) for i in range(2)]
    trimesh.util.concatenate([arm] + pads).export(PL / "arm_black.stl")
    # the gold sits in the first and last 2 layers: one object with 15 mm of empty layers fails
    # to slice, so it goes in as two parts
    g = load("t_arm_inlay")
    zm = (g.bounds[0][2] + g.bounds[1][2]) / 2
    parts = g.split(only_watertight=False)
    for tag, keep in (("bot", lambda m: m.bounds[1][2] < zm), ("top", lambda m: m.bounds[0][2] > zm)):
        trimesh.util.concatenate([m for m in parts if keep(m)]).export(PL / f"arm_gold_{tag}.stl")
    (PL / "arm_gold.stl").unlink(missing_ok=True)

    knob = load("t_knob")
    stud = load("t_stud")
    ring = [at(stud, 28 * np.cos(a), 28 * np.sin(a)) for a in np.radians(np.arange(0, 360, 45))]
    trimesh.util.concatenate([knob] + ring).export(PL / "knob_gold.stl")
    load("t_knob_inlay").export(PL / "knob_black.stl")
    for f in sorted(PL.glob("*.stl")):
        e = trimesh.load(f, force="mesh").extents
        print(f"  {f.name:16s} {e[0]:6.1f} x {e[1]:6.1f} x {e[2]:5.1f}")


if __name__ == "__main__":
    main()
