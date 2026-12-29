"""Cheap test prints, written to output/coupons/.

stand: a usable brush rack of thin tubes and webs, brushes where the real organizer holds them (2 ovals on the
left, 4 + 3 small on the right, rear ones higher by rear_row_rise_mm, all 50 deep).  Rear row at the designed 17 mm pitch, front
row at 14 mm, so both spacings can be felt.
Joint test: the joints of the real model at three clearances per side, marked 1, 2, 3 dots.
rose: the rose cut out of the real side panel."""
import math
import sys
from pathlib import Path

import manifold3d as m3
import numpy as np
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import model as m  # noqa: E402  (also puts the repo root on the path)
import panels as pn  # noqa: E402
from model import CUP, G, M, P, PEG, SMALL_R, TAB, cube, dovetail, ell, extrude, solid, to_tri, union  # noqa: E402

OUT = HERE / "output" / "coupons"
WALL, FLOOR = 0.86, 1.0
LIFT, DEPTH = P["brush_lift_mm"], P["receptacle_depth_mm"]
RISE = LIFT + P["rear_row_rise_mm"]         # brush floors above the table: front row LIFT, rear row RISE
FRONT_PITCH = 14.0
CLEAR = (0.05, 0.15, 0.30)                  # per side; results in spec.md


def places():
    """(x, y, half axis a, b, floor height) of every brush, from the real model."""
    small = m.small_holes()
    rear = [(x, y, SMALL_R, SMALL_R, RISE) for x, y, z, *_ in small if z == G.Z_HIGH]
    front = [(x, y) for x, y, z, *_ in small if z == G.Z_LOW]
    mid = sum(x for x, _ in front) / len(front)
    front = [(mid + (k - 1) * FRONT_PITCH, front[0][1], SMALL_R, SMALL_R, LIFT) for k in range(3)]
    (yf, _), (yr, _) = m.cups()
    return rear + front + [(CUP["x"], yf, CUP["a"], CUP["b"], LIFT), (CUP["x"], yr, CUP["a"], CUP["b"], RISE)]


# neighbours joined by a web: rear 0-3, front 4-6, ovals 7 (front) and 8 (rear)
WEBS = [(0, 1), (1, 2), (2, 3), (4, 5), (5, 6), (0, 4), (1, 4), (2, 6), (3, 6), (7, 8), (8, 0), (7, 4)]


def stand():
    c = places()
    top = lambda p: p[4] + FLOOR + DEPTH
    web = lambda i, j, w: LineString([c[i][:2], c[j][:2]]).buffer(w / 2, cap_style="flat")
    solids = [(ell(x, y, a + WALL, b + WALL), 0.0, z + FLOOR + DEPTH) for x, y, a, b, z in c]
    solids += [(web(i, j, WALL), 0.0, min(top(c[i]), top(c[j]))) for i, j in WEBS]
    solids += [(web(i, j, 7.0), 0.0, 1.2) for i, j in WEBS] + [(ell(x, y, a + WALL + 2.5, b + WALL + 2.5), 0.0, 1.2) for x, y, a, b, _ in c]
    holes = [(ell(x, y, a, b), z + FLOOR, 999.0) for x, y, a, b, z in c] + [(ell(x, y, a, b), 0.0, z) for x, y, a, b, z in c if z]
    zs = sorted({round(q, 3) for _, lo, hi in solids + holes for q in (lo, hi) if q < 900})
    out = []                                        # one clean cross-section per height band
    for lo, hi in zip(zs, zs[1:]):
        on = lambda items: unary_union([p for p, u, v in items if u <= lo + 1e-6 and v >= hi - 1e-6])
        out.append(extrude(on(solids).difference(on(holes)).buffer(0.01).buffer(-0.01).simplify(0.004), hi - lo, lo))
    return union(out)


def rose():
    """The rose of the real side panel on a thin 1.2 mm base."""
    import trimesh
    t = trimesh.load(HERE / "output" / "print" / "side_right.stl")
    yb = G.BLOCK_Y + 1.0
    v0 = m.pn.side()[2].bounds[1]            # the picture is stretched to the panel height, so is the cut
    vz = lambda v: v0 + (v - v0) * (G.SIDE_TOP - v0) / (101.0 - v0)
    for k in range(8):                       # nudge the cut until it misses the relief's own mesh edges
        e = 0.037 * k
        win = extrude(box(yb + 3.513 + e, vz(41.017) + e, yb + 38.021 + e, vz(78.031) + e).buffer(-3).buffer(3), 9.0, G.T - 1.2)
        r = max((m.from_mesh(t.vertices, t.faces) ^ win).decompose(), key=lambda c: c.volume()).translate((0, 0, 1.2 - G.T))
        try:
            return solid(r)
        except RuntimeError:
            continue
    raise RuntimeError("rose cut")


def dots(n, x, y, z):
    return union([M.cylinder(2, 0.7, circular_segments=24).translate((x + 2.2 * (k - (n - 1) / 2), y, z - 0.6)) for k in range(n)])


def handle_gauge():
    sizes, x, g, cuts = (8, 9, 10, 11, 12), 0.0, [], []
    for d in sizes:
        x += d / 2 + 2
        cuts.append(M.cylinder(5, d / 2 + 0.1).translate((x, 0, -1)))
        x += d / 2
    bar = extrude(box(0, -8, x + 2, 8).buffer(-2).buffer(2), 2.0)
    return bar - union(cuts)


def rim_ring():
    """The loose rim of the first test (the rims are printed onto the drop-in blocks now)."""
    prof = [(SMALL_R, -4.0), (SMALL_R + 1.2, -4.0), (SMALL_R + 1.2, 0.0), (7.3, 0.0), (7.6, 0.5), (7.45, 1.1),
            (6.9, 1.7), (6.2, 2.0), (SMALL_R + 0.45, 2.0), (SMALL_R, 1.55)]
    rim = M.revolve(m3.CrossSection([np.array(prof)]), 96)
    # twelve scallops round the edge, like a turned rosette
    rim = rim - union([M.cylinder(3, 0.75, 1.0, 24).translate((8.05 * math.cos(t), 8.05 * math.sin(t), -0.2))
                       for t in np.linspace(0, 2 * math.pi, 16, endpoint=False)])
    return rim.rotate((180, 0, 0))


def click():
    """All in pink: two real U frames, legs toed in by 1.5 and 3.0 (told apart by the gap between the feet), the real
    back strip, and the top of the back panel twice, sockets 0 and 0.10 wider than the tabs (1 and 2 holes)."""
    from shapely.affinity import translate
    out = {f"click_frame_toe{int(t * 10)}": m.slabs(m.trim_shapes("wall", t)[1]) for t in (1.5, 3.0)}
    out["click_strip"] = m.slabs(m.trim_shapes("back")[1])
    outline, (body, window, _) = pn.back()[0].simplify(0.01), pn.trimmed("back")
    piece = box(-31, 91, 31, 199)
    for n, c in ((1, 0.0), (2, 0.10)):
        s = m.tr.with_sockets(m.tr.panel_slabs(outline, body, window, G.T, (), m.C), pn.trim_tabs("back"), c)
        marks = unary_union([Point(-2.5 + 5 * k if n > 1 else 0, 97).buffer(1) for k in range(n)])
        out[f"click_top_{n}"] = m.slabs([(m.tr._clean(q.intersection(piece).difference(marks)), k) for q, k in s])
    return out


def joints():
    parts = {}
    # post groove (upright, floor at the bottom) + rim socket + finial peg socket, each x3
    h, d, step = 12.0, G.TONGUE + 0.25, 17.0
    blk = cube(0, 0, 0, 3 * step, 23.0, 4.5) + cube(0, 0, 0, 3 * step, d + 1.6, h)
    cut = []
    for k, c in enumerate(CLEAR):
        x = step * (k + 0.5)
        cut += [cube(x - 1.5 - c, -1, 2, x + 1.5 + c, d, h + 1),
                M.cylinder(9, SMALL_R + 1.2 + c).translate((x - 1.5, 15.0, 1.8)), M.cylinder(20, SMALL_R).translate((x - 1.5, 15.0, -1)),
                dots(k + 1, x + 5.2, 3.0, h)]
    blk = blk - union(cut) - cube(-1, d + 1.6, 4.5, 99, 99, 99)
    parts["joint_block"] = blk
    # sockets printed like the finials: hole opening on the bed
    cap = cube(0, 0, 0, 3 * 10, 10, 8)
    parts["peg_sockets"] = cap - union([M.cylinder(5.9, PEG + c, max(PEG + c - 0.08, PEG)).translate((5 + 10 * k, 5, -0.01)) for k, c in enumerate((0.05, 0.13, 0.25))]
                                       + [dots(k + 1, 5 + 10 * k, 5, 8) for k in range(3)])
    # floor edge with one hook tab, a post peg standing on it
    tab = extrude(dovetail(12.0, 0, TAB), 6.0) + cube(-10, -12, 0, 10, 0.01, 6.0) + cube(-6, -1, 0, 6, 0.3, 6.0)
    parts["floor_hook"] = tab + M.cylinder(5.5, PEG, PEG - 0.15, 48).translate((0, -6, 5.9))
    # panel piece: 3 mm thick, edges are the tongues, three hook pockets in its back
    w, wide = TAB + 0.2, 19.0
    pan = cube(0, 0, 0, 3 * wide, 17.0, G.T)
    cut = []
    for k, c in enumerate(CLEAR):
        hh = 6.0 + c
        prof = m.Polygon([(-hh + 0.35, -0.5), (hh - 0.35, -0.5), (hh + 0.7 * w, w), (-hh - 0.7 * w, w)])
        low = extrude(prof, 6.4).transform(np.array([[1, 0, 0, 0], [0, 0, 1, 2.5], [0, 1, 0, 0]], float))
        half = hh + 0.7 * w + 0.2
        cut += [(low + cube(-half, 8.6, -0.6, half, 20, w + 0.013)).translate((wide * (k + 0.5), 0, 0)), dots(k + 1, wide * (k + 0.5), 5, G.T)]
    parts["panel_hooks"] = pan - union(cut)
    parts["panel_tongue"] = cube(0, 0, 0, 16, 26, G.T)
    parts["rim"] = rim_ring()
    return parts


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.stl"):
        old.unlink()
    items = {"stand": stand(), "rose": rose(), "handle_gauge": handle_gauge()}
    J = joints()
    bad = 0
    c = places()
    ga, gb = P["large_opening_x_mm"] / 2, P["large_opening_y_mm"] / 2
    g = union([extrude(ell(x, y, *((ga, gb) if a > 8 else (5.0, 5.0))), 150, z + FLOOR + 0.01) for x, y, a, _, z in c])
    block = (items["stand"] ^ g).volume()
    print(f"stand: {len(c)} brushes, gauges blocked {block:.3f}, floor-high feet {items['stand'].slice(0.5).area():.0f} mm2")
    bad += block > 0.02
    # as-designed hook: pocket 2 slid home over the tab
    hook = J["floor_hook"].transform(np.array([[1, 0, 0, 28.5], [0, 0, 1, 2.62], [0, 1, 0, -0.15]], float))
    if hook.volume() < 0:
        raise RuntimeError("mirrored hook")
    v = (hook ^ J["panel_hooks"]).volume()
    lift = (hook.translate((0, 0, -1.0)) ^ J["panel_hooks"]).volume()
    print(f"hook in pocket 2: overlap {v:.3f}, pulled off 1 mm: {lift:.2f} (must catch)")
    bad += v > 0.02 or lift < 0.5
    total = 0
    for k, q in {**items, **{f"j_{k}": v for k, v in J.items()}, **click()}.items():
        b = q.bounding_box()
        q = solid(q.translate((0, 0, -b[2])) if abs(b[2]) > 1e-6 else q)
        bad += len(q.decompose()) != 1
        t = to_tri(q); t.export(OUT / f"{k}.stl")
        total += q.volume() / 1000 * 1
        print(f"  {k}: {[round(b[i + 3] - b[i], 1) for i in range(3)]}, {q.volume() / 1000:.2f} cm3, watertight {t.is_watertight}")
    print(f"total {total:.1f} cm3", "COUPONS OK" if not bad else "[X] PROBLEM")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
