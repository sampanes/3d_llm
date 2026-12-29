"""One STL with all the panels that share the black -> pink swap, laid out for a 256 mm bed.

The slicer's own arranging pushed a panel over the front edge and the priming line, so the places are fixed here.
Left column: the two sides, the two arcades side by side.  Right column: back, front, palette wall."""
from pathlib import Path

import trimesh

PRINT = Path(__file__).resolve().parent / "output" / "print"
GAP, BED, FRONT = 3.0, 256.0, 4.0       # FRONT: free strip at the front edge (priming line)
COLUMNS = [[["arcade_high", "arcade_low"], ["side_left"], ["side_right"]], [["wall3"], ["front"], ["back"]]]


def main():
    parts, x0 = [], 0.0
    for column in COLUMNS:
        y, wide = 0.0, 0.0
        for row in column:
            x, tall = x0, 0.0
            for name in row:
                t = trimesh.load(PRINT / f"{name}.stl")
                t.apply_translation([x - t.bounds[0][0], y - t.bounds[0][1], -t.bounds[0][2]])
                parts.append(t)
                x, tall = t.bounds[1][0] + GAP, max(tall, t.extents[1])
            y, wide = y + tall + GAP, max(wide, x - x0)
        x0 += wide
    plate = trimesh.util.concatenate(parts)
    w, d, _ = plate.extents
    print(f"plate {w:.1f} x {d:.1f}, {len(parts)} panels, margin {(BED - w) / 2:.1f} / {(BED - d) / 2:.1f}")
    if min(BED - w, BED - d) / 2 < FRONT:
        raise SystemExit("[X] does not fit the bed")
    out = PRINT.parent / "plates"
    out.mkdir(exist_ok=True)
    plate.export(out / "panels.stl")


if __name__ == "__main__":
    main()
