"""Checks makerworld/brush_block_maker.scad (the block as a customizer) against blocks.py: the defaults must be the same
solids as print/block_three and block_four, other sizes must obey blocks.problems(), nonsense must give a sign."""
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import trimesh

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import blocks as bl  # noqa: E402
from scripts.openscad_runner import OpenSCADRunner  # noqa: E402

SCAD = HERE / "makerworld" / "brush_block_maker.scad"
BIN = OpenSCADRunner().binary if hasattr(OpenSCADRunner(), "binary") else OpenSCADRunner._detect_binary()
# (first row, second row, does it fit)
CASES = [("10, 10, 10", "", True), ("10, 10, 10, 10", "", True), ("14x10, 10, 8", "", True), ("25x20", "", True), ("20,20", "", True),
         ("10 10 10 10", "10 10 10 10", True), ("6,6,6,6,6,6", "8;8;8;8;8", True), ("7.5, 12.5 X 9, 7.5,", "", True),
         ("", "12, 12", True), ("30x15 , 12", "", True), ("3,3,3,3,3,3,3,3,3,3", "3,3,3,3,3,3,3,3,3,3", True), ("5x9,5x9,5x9,5x9,5x9,5x9", "", True),
         ("16,16,16,16", "", False), ("25x22", "", False), ("14,14", "14,14", False), ("ten, 10", "", False), ("", "", False), ("0", "", False),
         ("10x10x10", "", False), ("-10", "", False), (",".join(["10"] * 30), "", False)]


def render(case, folder, k):
    a, b, _ = case
    out = Path(folder) / f"{k}.stl"
    # the same holes in both blocks; only the front one is measured
    cmd = [str(BIN), "--backend=manifold", "-o", str(out)]
    for name, v in (("front_holes", a), ("front_second_row", b), ("rear_holes", a), ("rear_second_row", b)):
        cmd += ["-D", f'{name}="{v}"']
    r = subprocess.run(cmd + [str(SCAD)], capture_output=True, text=True, timeout=120)
    return r.stdout + r.stderr, out


def same(a, b):
    a, b = a.copy(), b.copy()
    a.apply_translation(b.bounds[0] - a.bounds[0])
    return sum(trimesh.boolean.difference(p, engine="manifold").volume for p in ([a, b], [b, a]))


def main():
    bad = 0
    with tempfile.TemporaryDirectory() as d:
        with ThreadPoolExecutor(4) as ex:
            done = list(ex.map(lambda q: render(q[1], d, q[0]), enumerate(CASES)))
        for k, ((a, b, want), (log, stl)) in enumerate(zip(CASES, done)):
            why, note = [], ""
            if re.search("WARNING|ERROR", log):
                why.append(re.search("(WARNING|ERROR).*", log)[0])
            m = re.search(r'ECHO: "Front block", (\[\[.*\]\])', log)
            if bool(m) != want:
                why.append("fits, but should not" if m else "refused, but should fit")
            if not stl.exists():
                why.append("no mesh")
            elif m:
                holes = eval(m[1], {"__builtins__": {}})
                why += bl.problems(holes)
                pair = sorted(trimesh.load(stl).split(only_watertight=False), key=lambda q: q.bounds[0][1])
                if len(pair) != 2 or not all(q.is_watertight for q in pair):
                    why.append(f"{len(pair)} pieces, watertight {all(q.is_watertight for q in pair)}")
                note = f"{len(holes)} holes, x {min(h[0] for h in holes):.1f} to {max(h[0] for h in holes):.1f}"
                if k < 2 and not why:
                    diff = same(pair[0], trimesh.load(HERE / "output" / "print" / f"block_{('three', 'four')[k]}.stl"))
                    note += f", differs {diff:.1f} mm3 from the model's block"
                    if diff > 25:
                        why.append("not the same block")
            else:
                note = "sign: " + re.search(r"PROBLEM Front block: ([^\"]*)", log)[1]
            bad += bool(why)
            print(f"[{'X' if why else 'OK'}] {a!r} + {b!r}: {note} {'; '.join(why)}")
    print("MAKER OK" if not bad else f"{bad} problems")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
