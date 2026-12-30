"""One STL with all seven panels that share the black -> pink swap, laid out for a 256 mm bed.

The slicer's own arranging hung a panel over the front edge and the priming line, so the places are fixed here and
checked (slice with print-lan `--as-placed`): spacing, bed edge, priming line (front, and a little up the right side), cutter corner (front left 18 x 28)."""
from pathlib import Path

import numpy as np
import trimesh
from shapely.affinity import translate
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

PANELS = ["arcade_low", "arcade_high", "wall2", "front", "back", "side_left", "side_right"]
PRINT = Path(__file__).resolve().parent / "output" / "print"
BED, GAP, SPACE = 256.0, 2.5, 2.3
# the P1S nozzle offset is 0 x 2: the priming line at G-code y 1 to 11 lies at y 3 to 13 on the bed
KEEP_OUT = unary_union([box(0, 0, 18, 28), box(0, 0, BED, 5.4), box(238.0, 0, BED, 15.0)])


def outline(mesh):
    """Footprint of a panel: its section just under the front face."""
    s = mesh.section(plane_origin=(0, 0, 2.7), plane_normal=(0, 0, 1))
    flat = s.to_2D(to_2D=np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, -2.7], [0, 0, 0, 1.0]]))[0]
    return unary_union([Polygon(q.exterior) for q in flat.polygons_full]).simplify(0.05)


def tuck(piece, host, area):
    """Shift that puts `piece` into the hollow of `host`, with the most air around it."""
    best = None
    for x in np.arange(area[0], area[2] - piece.bounds[2] + 0.1, 1.0):
        for y in np.arange(area[1], area[3] - piece.bounds[3] + 0.1, 1.0):
            d = translate(piece, x, y).distance(host)
            if d >= SPACE and (best is None or d > best[0]):
                best = (d, x, y)
    if best is None:
        raise SystemExit("[X] no room in the hollow")
    return best[1:]


def main():
    mesh = {n: trimesh.load(PRINT / f"{n}.stl") for n in PANELS}
    for m in mesh.values():
        m.apply_translation(-m.bounds[0])
    shape = {n: outline(m) for n, m in mesh.items()}
    place = {}

    def stack(column, x):
        """Each panel as low as its real outline allows on top of the ones below it."""
        below, y = None, 0.0
        for n, dx, turn in column:
            if turn:
                mesh[n].apply_transform(trimesh.transformations.rotation_matrix(np.pi, (0, 0, 1)))
                mesh[n].apply_translation(-mesh[n].bounds[0])
                shape[n] = outline(mesh[n])
            while below is not None and below.distance(translate(shape[n], x + dx, y)) < SPACE:
                y += 0.25
            place[n] = (x + dx, y)
            here = translate(shape[n], x + dx, y)
            below = here if below is None else unary_union([below, here])
            y = here.bounds[1]
    stack([("arcade_low", 6, False), ("side_left", 0, False), ("side_right", 0, False)], 0.0)
    stack([("wall2", 0, True), ("front", 0, False), ("back", 0, False)], mesh["side_left"].extents[0] + GAP)
    host = unary_union([translate(shape[n], *place[n]) for n in place])
    place["arcade_high"] = tuck(shape["arcade_high"], host, translate(shape["side_left"], *place["side_left"]).bounds)
    size = np.max([np.array(place[n]) + mesh[n].extents[:2] for n in mesh], axis=0)
    shift = (BED - size) / 2 + np.array([0.0, 2.2])         # a bit back, away from the priming line
    put = {n: translate(shape[n], *(np.array(place[n]) + shift)) for n in mesh}
    names = sorted(put)
    near = min((put[a].distance(put[b]), a, b) for i, a in enumerate(names) for b in names[i + 1:])
    clash = [n for n in names if put[n].intersects(KEEP_OUT)]
    print(f"plate {size[0]:.1f} x {size[1]:.1f}, {len(put)} panels, margins {shift.round(1)}, closest {near[0]:.1f} ({near[1]}, {near[2]})")
    if near[0] < SPACE or min(BED - shift - size) < 1.2 or clash:
        raise SystemExit(f"[X] bad layout {clash}")
    for n, m in mesh.items():
        m.apply_translation([*(np.array(place[n]) + shift), 0])
    out = PRINT.parent / "plates"
    out.mkdir(exist_ok=True)
    trimesh.util.concatenate(list(mesh.values())).export(out / "panels.stl")


if __name__ == "__main__":
    main()
