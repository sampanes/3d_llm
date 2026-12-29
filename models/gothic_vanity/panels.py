"""Outlines (black) and artwork (pink) of every flat panel, in panel coordinates (u, z)."""
import json
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.affinity import scale as sscale
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import trim as tr  # noqa: E402
from scripts import ornament as o  # noqa: E402
from scripts.ornament import Relief  # noqa: E402

P = json.loads((HERE / "params.json").read_text())


class G:
    """Derived layout, all in assembled coordinates (x right, y back, z up)."""
    R = P["post_radius_mm"]
    T = P["panel_thick_mm"]
    XC = P["overall_width_mm"] / 2 - R - 0.5            # post centres (foot pads reach 0.5 further)
    YC = P["overall_depth_mm"] / 2 - R - 0.5
    FT = P["floor_top_mm"]
    FB = FT - P["floor_thick_mm"]
    SIDE_IN = XC + 1.0                                  # inner face of the side panels (|x|)
    FRONT_IN = -YC + 4.0                                # inner (back) face of the front panel (y)
    BACK_IN = YC + 1.0                                  # inner face of the back panel (y)
    PITCH = P["slot_clear_mm"] + P["slot_comp_mm"]
    RW = P["relief_wall_mm"]
    # slot 1 | wall 2 | slot 2 | block; relief is proud towards the front
    W2_BACK = FRONT_IN + PITCH + RW + T
    BLOCK_Y = W2_BACK + PITCH + RW                      # black front face of the brush block
    REAR_Y = BACK_IN - 0.3
    ROW = (REAR_Y - BLOCK_Y) / 2                        # depth of one brush row
    STEP_Y = BLOCK_Y + ROW
    Y_FRONT_ROW = BLOCK_Y + ROW / 2
    Y_REAR_ROW = STEP_Y + ROW / 2
    Z_LOW = FT + P["brush_lift_mm"] + P["receptacle_depth_mm"] - 2.0         # the opening rings add 2 mm on top
    Z_HIGH = Z_LOW + P["rear_row_rise_mm"]
    WALL_TOP = FT + P["wall_height_mm"]
    SIDE_TOP = Z_HIGH + 5.0
    TONGUE = P["tongue_mm"]
    VIS_X = XC - R                                      # visible half width between posts
    VIS_Y = YC - R
    HX, HY = VIS_X + TONGUE, VIS_Y + TONGUE             # panel half widths with tongues
    BLOCK_X0, BLOCK_X1 = -17.5, SIDE_IN - 0.3


FRONT_CUT, NUB = 22.0, 1.6     # the front posts stop here, a candlestick twists on top; nubs stand this proud of a post


def corner(outline, half, centre, z, sides, notch):
    """Upper end of the tongues: cut off at post height z (`notch`), with a nub that a twist-on cap covers."""
    for s in sides:
        far, near = s * (half + 1), s * (centre - 8.5)
        if notch:
            outline = outline.difference(box(min(far, near), z, max(far, near), G.FT + (0.01 if centre - 8.5 < 44.1 else 1)))
        a, b = centre - 6.2, half
        outline = outline.union(Polygon([(s * a, z - 1), (s * b, z - 1), (s * b, z + NUB - 0.5), (s * (b - 0.5), z + NUB), (s * (a + 0.5), z + NUB), (s * a, z + NUB - 0.5)]))
    return outline.buffer(0)


def skirt(half, vis, z_end, z_arch, z_mid, tip=0.0):
    """Lower edge of an apron: knees at the posts, cusped arch, drop in the middle."""
    c = [(-vis, z_end)]
    left = np.vstack([
        o.bezier((-vis, z_end), (-vis + 4.5, z_end + 0.3), (-vis + 4.5, z_arch - 1.0), (-vis + 11, z_arch), 20),
        o.bezier((-vis + 11, z_arch), (-vis * 0.55, z_arch + 1.6), (-vis * 0.42, z_mid + 1.0), (-vis * 0.24, z_mid + 0.6), 20)[1:],
        o.bezier((-vis * 0.24, z_mid + 0.6), (-vis * 0.12, z_mid + 0.3), (-3, z_mid - tip * 0.4), (0, z_mid - tip), 14)[1:]])
    right = left[::-1].copy(); right[:, 0] *= -1
    return np.vstack([[(-half, 10.5), (-vis, 10.5)], left, right[1:], [(vis, 10.5), (half, 10.5)]])


# ------------------------------------------------------------------ front panel (apron + wall 1)
def front():
    ww = P["wall_width_mm"] / 2
    low = skirt(G.HX, G.VIS_X, 10.0, 16.5, 11.5, 3.5)
    outline = Polygon(np.vstack([low, [(G.HX, G.FT), (-G.HX, G.FT)]])).buffer(0)
    wall = Polygon([(-ww, G.FT), (ww, G.FT), (ww, G.WALL_TOP), (-ww, G.WALL_TOP)])
    wall = wall.intersection(box(-ww, G.FT - 1, ww, G.WALL_TOP - 6)).union(
        box(-ww, G.WALL_TOP - 20, ww, G.WALL_TOP).buffer(-6).buffer(6, 24))
    outline = corner(outline, G.HX, G.XC, FRONT_CUT, (-1, 1), True).union(wall)
    R = Relief()
    z0 = G.FT
    # rail bead + wall border
    R.extend(o.bead([(-G.VIS_X, z0 - 1.6), (G.VIS_X, z0 - 1.6)], 1.7, 1.5))
    border = [(-ww + 2.2, z0), (-ww + 2.2, G.WALL_TOP - 6)] + [
        tuple(q) for q in np.column_stack([-ww + 6.2 - 4 * np.cos(np.linspace(0, math.pi / 2, 14)),
                                           G.WALL_TOP - 6.2 + 4 * np.sin(np.linspace(0, math.pi / 2, 14))])]
    border += [(-u, v) for u, v in border[::-1]]
    R.extend(o.bead(border, 1.7, 1.5))
    H = Relief()                                           # right half, mirrored below
    # --- wall field: long rinceau running out and down from the crest
    st = o.spline([(6.5, 44.5), (11.5, 49.5), (18.5, 49.0), (25, 42.5), (31.0, 37.2)])
    H.extend(o.scroll(st[-1], -26, 4.3, 1, 420, 1.2, (2.3, 2.7, 2.4, 1.2), 1.35, 1.9, st))
    H.extend(o.branch(st, 0.34, 1, 4.9, 400, (2.0, 1.15)))
    H.extend(o.branch(st, 0.40, -1, 4.0, 390, (1.9, 1.1)))
    H.extend(o.frond_at(st, 0.66, 1, 9.5, 100, 2.5, 1.8))
    H.extend(o.frond_at(st, 0.80, -1, 5.0, 80, 2.0, 1.6))
    H.extend(o.frond_at(st, 0.52, 1, 7.5, 80, 2.2, 1.7))
    H.extend(o.frond((33.5, 36.2), -8, 7.0, 95, 2.2, 1.7))
    H.extend(o.frond_at(st, 0.10, 1, 6.0, -60, 2.0, 1.7))
    # --- apron: S scrolls, and the knee sprig that climbs out of the foot
    ap = o.spline([(7.5, 22.0), (12, 25.4), (17.5, 24.4), (22.5, 20.6)])
    H.extend(o.scroll(ap[-1], -34, 2.9, 1, 400, 1.05, (2.0, 2.2, 1.1), 1.15, 1.8, ap))
    H.extend(o.branch(ap, 0.30, -1, 2.7, 380, (1.6, 1.05), ball=1.1))
    H.extend(o.frond_at(ap, 0.72, -1, 5.0, 70, 1.9, 1.6))
    H.extend(o.frond((23.8, 20.0), -10, 6.6, 85, 2.0, 1.7))
    kn = o.spline([(42.8, 11.4), (40.2, 14.6), (38.0, 20.0), (34.6, 24.6)])
    H.extend(o.scroll(kn[-1], 146, 2.5, 1, 330, 1.05, (2.3, 2.4, 1.1), 1.1, 1.8, kn))
    H.extend(o.frond_at(kn, 0.40, -1, 7.0, 60, 2.1, 1.7))
    H.extend(o.frond_at(kn, 0.66, -1, 5.0, 75, 1.9, 1.7))
    R.extend(H.sym())
    # --- cartouche: palmette crest, gem ring, drop
    C = Relief()
    C.extend(o.frond((6.0, 43.0), 28, 9.0, 105, 2.6, 2.0))
    C.extend(o.frond((4.2, 44.0), 74, 11.5, -100, 2.9, 2.1))
    C.extend(o.frond((2.6, 44.5), 84, 15.5, -78, 3.1, 2.2))
    C.extend(o.frond((1.2, 45.0), 89, 18.8, -48, 2.9, 2.2))
    C.extend(o.frond((7.6, 38.0), 5, 5.5, 90, 2.1, 2.0))
    C.extend(o.frond((8.0, 31.0), 0, 5.0, -80, 2.0, 2.0))
    C.extend(o.frond((5.2, 24.4), -70, 7.0, 85, 2.3, 2.0))
    C.extend(o.frond((2.6, 23.0), -80, 9.0, 60, 2.3, 2.0))
    R.extend(C.sym())
    R.extend(o.leaf((0, 44), 90, 22.0, 4.4, 0, 2.4))
    R.extend(o.leaf((0, 23), -90, 13.6, 3.8, 0, 2.3))
    gem = sscale(Point(0, 34).buffer(1, 64), GEM[0] + 1.3, GEM[1] + 1.3, origin=(0, 34))
    ring = gem.buffer(2.1)
    R.add(ring, 2.4, 1.05, True)
    # the opening for the stone is cut afterwards so that a black moat stays round it
    out = Relief(); out.items = [(q.difference(gem), h, r, ov) for q, h, r, ov in R.items]
    clip = outline.buffer(-0.7).intersection(box(-G.VIS_X + 0.5, 0, G.VIS_X - 0.5, 200))
    return outline, out, clip


GEM = (6.0, 8.0)          # stone half axes
GEM_Z = 34.0


# ------------------------------------------------------------------ palette walls 2 and 3
def wall(variant=0):
    ww = P["wall_width_mm"] / 2
    zb = G.FT - P["wall_groove_mm"] + 0.2
    outline = box(-ww, zb, ww, G.WALL_TOP - 10).union(box(-ww, G.FT, ww, G.WALL_TOP).buffer(-6).buffer(6, 24))
    R = Relief()
    border = [(-ww + 2.2, G.FT + 1.6), (-ww + 2.2, G.WALL_TOP - 6)] + [
        tuple(q) for q in np.column_stack([-ww + 6.2 - 4 * np.cos(np.linspace(0, math.pi / 2, 14)),
                                           G.WALL_TOP - 6.2 + 4 * np.sin(np.linspace(0, math.pi / 2, 14))])]
    border += [(-u, v) for u, v in border[::-1]]
    R.extend(o.bead(border + [border[0]], 1.7, 1.4))
    zc = G.WALL_TOP - 14.5
    H = Relief()
    if variant == 0:
        st = o.spline([(2.0, zc - 2.0), (7.5, zc + 3.0), (14, zc + 3.4), (20, zc - 1.2), (26, zc - 4.2)])
        H.extend(o.scroll(st[-1], -14, 3.6, 1, 420, 1.15, (1.9, 2.3, 2.1, 1.1), 1.25, 1.4, st))
        H.extend(o.branch(st, 0.36, -1, 3.4, 390, (1.6, 1.1), 1.4))
        H.extend(o.frond_at(st, 0.52, 1, 8.0, 95, 2.2, 1.4))
        H.extend(o.frond_at(st, 0.70, 1, 6.0, 95, 2.0, 1.4))
        H.extend(o.frond_at(st, 0.76, -1, 5.0, 70, 1.9, 1.4))
        H.extend(o.frond((28.2, zc - 4.4), -4, 6.0, 90, 2.0, 1.4))
    else:
        st = o.spline([(2.0, zc - 1.0), (8, zc - 4.6), (15, zc - 3.6), (21, zc + 1.0), (27, zc + 3.4)])
        H.extend(o.scroll(st[-1], 10, 3.6, -1, 420, 1.15, (1.9, 2.3, 2.1, 1.1), 1.25, 1.4, st))
        H.extend(o.branch(st, 0.36, 1, 3.5, 390, (1.6, 1.1), 1.4))
        H.extend(o.frond_at(st, 0.50, -1, 8.0, 95, 2.2, 1.4))
        H.extend(o.frond_at(st, 0.68, -1, 6.0, 95, 2.0, 1.4))
        H.extend(o.frond((29.5, zc + 3.4), 0, 5.5, -90, 2.0, 1.4))
    R.extend(H.sym())
    R.extend(o.fleur((0, zc - 1.0), 17.0, 1.4))
    return outline, R, outline.buffer(-0.7)


# ------------------------------------------------------------------ sides (u = y, front is -)
def side_top():
    """Pew-end profile: shoulder, sweep, scroll nose, then down to the open slot rail."""
    yb = G.BLOCK_Y + 1.0                       # everything in front of this stays at floor level
    zt = G.SIDE_TOP
    y1 = G.VIS_Y - 3.5
    a = o.bezier((y1, zt), (y1 - 15, zt - 0.5), (yb + 27, zt - 25), (yb + 16, zt - 25.5), 40)
    b = o.bezier(a[-1], (yb + 5, zt - 26), (yb + 0.2, zt - 31), (yb + 0.4, zt - 41), 26)[1:]
    c = o.bezier(b[-1], (yb + 0.6, zt - 50), (yb + 6.0, G.FT + 16), (yb + 4.5, G.FT + 7), 26)[1:]
    d = o.bezier(c[-1], (yb + 3.8, G.FT + 3), (yb + 2.5, G.FT + 0.5), (yb, G.FT), 12)[1:]
    return np.vstack([a, b, c, d])


def side():
    prof = side_top()
    low = skirt(G.HY, G.VIS_Y, 10.0, 17.0, 11.5, 1.5)
    outline = Polygon(np.vstack([low, [(G.HY, G.SIDE_TOP)], prof, [(-G.HY, G.FT)]])).buffer(0)
    outline = corner(corner(outline, G.HY, G.YC, FRONT_CUT, (-1,), True), G.HY, G.YC, G.SIDE_TOP + 0.4, (1,), False)
    vis = box(-G.VIS_Y + 0.5, 0, G.VIS_Y - 0.5, 200)
    R = Relief()
    # moulding that follows the sweep, runs down the nose and on along the rail
    edge = Polygon(np.vstack([[(-G.VIS_Y - 30, G.FT - 40), (G.VIS_Y + 30, G.FT - 40), (G.VIS_Y + 30, G.SIDE_TOP)],
                              prof, [(-G.VIS_Y - 30, G.FT)]])).buffer(0)
    band = edge.buffer(-0.7).difference(edge.buffer(-2.9))
    top_band = band.intersection(box(-80, G.FT - 4, 80, 200))
    R.extend(o.bead([(prof[-1][0] - 1, G.FT - 1.9), (G.VIS_Y, G.FT - 1.9)], 1.7, 1.5))
    yb = G.BLOCK_Y + 1.0
    # tracery bay at the back: one big arch holding two lancets and an oculus
    uc, W = G.VIS_Y - 13.4, 23.0
    zb = G.FT
    R.extend(o.arch(uc, W, zb, 70, 1.0, 1.9, 1.8, False))
    for sd in (-1, 1):
        R.extend(o.arch(uc + sd * W * 0.245, W * 0.45, zb, 60, 1.0, 1.4, 1.4, True))
    R.extend(o.foil((uc, 75.6), 4.6, 4, 1.15, 1.5))
    # rose with a climbing vine in the front bay
    rc = (yb + 13.2, 59.5)
    vine = o.spline([(yb + 6.6, G.FT + 0.5), (yb + 8.4, 36.0), (yb + 14.5, 41.0), (yb + 15.0, 47.5), (rc[0], rc[1])])
    R.add(o.stroke(vine, [2.8, 2.5, 2.2, 2.0]), 1.8, 1.2)
    R.extend(o.branch(vine, 0.10, -1, 5.0, 410, (2.1, 1.15), 1.8, 10))
    R.extend(o.branch(vine, 0.40, 1, 2.9, 370, (1.7, 1.1), 1.7, 6, ball=1.15))
    R.extend(o.frond_at(vine, 0.34, -1, 7.5, 70, 2.3, 1.8))
    R.extend(o.frond_at(vine, 0.50, -1, 7.0, 80, 2.3, 1.8))
    for a, L, b in ((14, 14.0, 26), (-24, 13.6, -20), (-52, 13.0, 20), (208, 12.6, 20), (168, 12.0, 20), (236, 13.0, -20), (52, 14.5, -20)):
        R.extend(o.leaf(rc, a, L, 5.4, b, 1.8))
    td = o.spline([(rc[0] + 5, rc[1] + 6), (rc[0] + 8.6, rc[1] + 11.0), (rc[0] + 13.0, rc[1] + 12.4)])
    R.extend(o.rose(rc, 17.0, 2.4))
    # fleurs in the lancets
    for sd in (-1, 1):
        R.extend(o.fleur((uc + sd * W * 0.245, 42.0), 10.0, 1.7))
    # apron rinceau
    H = Relief()
    s1 = o.spline([(1.0, 21.0), (6.5, 25.0), (12.5, 24.6), (18.0, 20.8)])
    H.extend(o.scroll(s1[-1], -34, 3.0, 1, 400, 1.05, (2.0, 2.2, 1.1), 1.15, 1.8, s1))
    H.extend(o.branch(s1, 0.34, -1, 2.8, 380, (1.6, 1.05), ball=1.1))
    H.extend(o.frond_at(s1, 0.72, -1, 5.0, 70, 1.9, 1.6))
    s2 = o.spline([(19.6, 19.9), (25.0, 20.2), (31, 23.6), (36.5, 25.0)])
    H.extend(o.scroll(s2[-1], 2, 2.6, -1, 390, 1.05, (1.5, 2.2, 2.0, 1.1), 1.1, 1.7, s2))
    H.extend(o.frond_at(s2, 0.30, 1, 6.0, 80, 2.0, 1.7))
    H.extend(o.frond_at(s2, 0.52, -1, 5.0, 60, 1.8, 1.6))
    H.extend(o.frond((38.5, 24.9), 0, 5.5, -50, 1.9, 1.7))
    vx = G.VIS_Y
    kn = o.spline([(vx - 0.7, 11.4), (vx - 3.3, 14.6), (vx - 5.5, 20.0), (vx - 8.6, 24.4)])
    H.extend(o.scroll(kn[-1], 146, 2.4, 1, 330, 1.05, (2.3, 2.4, 1.1), 1.1, 1.8, kn))
    H.extend(o.frond_at(kn, 0.40, -1, 7.0, 60, 2.1, 1.7))
    H.extend(o.frond_at(kn, 0.66, -1, 5.0, 75, 1.9, 1.7))
    R.extend(H.sym())
    R.extend(o.fleur((0, 19.4), 12.0, 2.0))
    R.items.append((top_band, 1.9, 1.0, True))
    return outline, R, outline.buffer(-0.7).intersection(vis)


# ------------------------------------------------------------------ back panel: a cathedral front
def back(nubs=True):
    low = skirt(G.HX, G.VIS_X, 10.0, 16.5, 12.0, 1.0)
    zt = G.SIDE_TOP
    gable = o.bezier((G.HX, zt), (G.HX - 14, zt), (14, zt), (0, zt + 9), 40)
    left = gable[::-1].copy(); left[:, 0] *= -1
    outline = Polygon(np.vstack([low, gable, left[1:]])).buffer(0)
    if nubs:
        outline = corner(outline, G.HX, G.XC, zt + 0.4, (-1, 1), False)
    vis = box(-G.VIS_X + 0.5, 0, G.VIS_X - 0.5, 200)
    R = Relief()
    big = Polygon(np.vstack([[(G.HX + 30, 0), (G.HX + 30, zt)], gable, left[1:], [(-G.HX - 30, zt), (-G.HX - 30, 0)]])).buffer(0)
    R.add(big.buffer(-0.7).difference(big.buffer(-2.8)).intersection(box(-60, 60, 60, 200)), 1.8, 1.0)
    R.extend(o.bead([(-G.VIS_X, G.FT - 1.9), (G.VIS_X, G.FT - 1.9)], 1.7, 1.5))
    R.extend(o.arch(0, 40, G.FT, 64, 0.92, 2.0, 1.9, False))
    for u in (-10.2, 10.2):
        R.extend(o.arch(u, 17.6, G.FT, 53.5, 1.0, 1.6, 1.6, False))
        for sd in (-1, 1):
            R.extend(o.arch(u + sd * 4.05, 7.2, G.FT, 48, 1.0, 1.2, 1.4, False))
        R.extend(o.foil((u, 60.6), 3.4, 4, 1.05, 1.5))
    R.extend(o.ring_ellipse((0, 78.5), 8.2, 8.2, 1.5, 1.8))
    R.extend(o.foil((0, 78.5), 7.6, 6, 1.2, 1.6, 90))
    R.extend(o.rose((0, 78.5), 6.6, 1.9))
    for sd in (-1, 1):
        R.extend(o.arch(sd * 32.3, 17.5, G.FT, 66, 1.05, 1.7, 1.7, True))
        R.extend(o.fleur((sd * 32.3, 45), 17, 1.7))
        R.extend(o.foil((sd * 32.3, 90.5), 4.0, 4, 1.1, 1.5))
    H = Relief()
    s1 = o.spline([(1.0, 21.0), (7.5, 25.2), (15, 24.6), (21.5, 20.8)])
    H.extend(o.scroll(s1[-1], -34, 3.0, 1, 400, 1.05, (2.0, 2.2, 1.1), 1.15, 1.8, s1))
    H.extend(o.branch(s1, 0.34, -1, 2.9, 380, (1.6, 1.05), ball=1.1))
    H.extend(o.frond_at(s1, 0.72, -1, 5.0, 70, 1.9, 1.6))
    H.extend(o.frond((22.8, 20.1), -10, 6.6, 85, 2.0, 1.7))
    vx = G.VIS_X
    kn = o.spline([(vx - 0.7, 11.4), (vx - 3.3, 14.6), (vx - 5.5, 20.0), (vx - 8.9, 24.6)])
    H.extend(o.scroll(kn[-1], 146, 2.5, 1, 330, 1.05, (2.3, 2.4, 1.1), 1.1, 1.8, kn))
    H.extend(o.frond_at(kn, 0.40, -1, 7.0, 60, 2.1, 1.7))
    R.extend(H.sym())
    R.extend(o.fleur((0, 20.2), 11.0, 1.9))
    return outline, R, outline.buffer(-0.7).intersection(vis)


# ------------------------------------------------------------------ arcade fascias on the brush block
FASCIA_X = (G.BLOCK_X0 + 3.0, G.BLOCK_X1 - 3.0)


def fascia(low=True):
    x0, x1 = FASCIA_X
    z0, z1 = (G.FT, G.Z_LOW) if low else (G.Z_LOW, G.Z_HIGH)
    outline = box(x0, z0, x1, z1)
    R = Relief()
    n = 5 if low else 6
    w = (x1 - x0 - 2.6) / n
    rise = w * math.sqrt(1.0 - 0.25)
    spring = z1 - (7.0 if low else 5.0) - rise
    for k in range(n):
        uc = x0 + 1.3 + w * (k + 0.5)
        R.extend(o.arch(uc, w, z0 + 0.6, spring, 1.0, 1.5, 1.4, low))
    if low:
        for k in range(1, n):
            R.extend(o.foil((x0 + 1.3 + w * k, z1 - 6.0), 2.6, 4, 9, 1.4, solid=True, deg=0))
        R.extend(o.bead([(x0 + 0.9, z0 + 1.2), (x1 - 0.9, z0 + 1.2)], 1.5, 1.4))
    else:
        for k in range(1, n):
            R.extend(o.foil((x0 + 1.3 + w * k, z1 - 4.6), 1.75, 4, 9, 1.4, solid=True, deg=0))
    return outline, R, outline.buffer(-0.35)


# ------------------------------------------------------------------ valance hanging from the oval rims
def valance():
    """u = arc length from the front centre, v = 0 at the rim, negative downwards."""
    R = Relief()
    u = np.linspace(-20, 20, 61)                       # band that thins out into the rim at both ends
    low = -2.1 * np.clip(1 - (np.abs(u) / 20) ** 2.5, 0, 1) + 0.25
    R.add(Polygon(np.vstack([[(-20, 0.8), (20, 0.8)], np.column_stack([u, low])[::-1]])), 1.0, 0.8)
    H = Relief()
    st = o.spline([(2.5, -8.2), (6.5, -4.4), (10.5, -3.6), (14, -5.4)])
    H.extend(o.scroll(st[-1], -40, 2.7, 1, 380, 1.1, (1.7, 1.8, 1.2), 1.2, 1.2, st))
    H.extend(o.frond_at(st, 0.45, -1, 5.0, 80, 1.9, 1.2))
    H.extend(o.frond((15.2, -6.0), -5, 5.5, 85, 1.9, 1.2))
    H.add(o.stroke([(9.5, -0.5), (9.2, -4)], 1.8), 1.0, 0.8)
    H.add(o.stroke([(16.0, -0.5), (16.4, -3.2)], 1.6), 1.0, 0.8)
    R.extend(H.sym())
    R.extend(o.fleur((0, -8.6), 14.0, 1.2))
    return R


# ------------------------------------------------------------------ traced artwork (pictures in art/)
ART = HERE / "art"
CREST = [(377, 8), (241, 8), (236, 58), (220, 60), (210, 86), (198, 89), (198, 161), (254, 162), (252, 188), (296, 193),
         (314, 200), (338, 196), (377, 212)]                                       # left half, pixels of front_full
PALM = [(248, 82), (238, 86), (238, 113), (231, 116), (213, 134), (212, 160), (200, 162), (178, 166), (178, 196), (188, 208), (192, 214), (194, 234),
        (200, 240), (200, 252), (190, 258), (188, 290), (190, 302), (164, 320), (156, 344), (162, 370), (178, 368), (213, 366),
        (228, 377), (240, 386), (248, 386)]                                        # left half, pixels of back_full
CREST = CREST + [(420, 212), (420, 8)]
PALM = PALM + [(290, 386), (290, 82)]
STONE = sscale(Point(0, GEM_Z).buffer(1, 64), GEM[0] + 1.3, GEM[1] + 1.3, origin=(0, GEM_Z))


def edge_bead(solid, window, inset=0.8, width=1.5, h=1.5):
    """Trim that follows an outline at a constant inset, kept inside `window`."""
    return Relief().add(solid.buffer(-inset).difference(solid.buffer(-inset - width)).intersection(window), h, width * 0.5)


def trimmed(key):
    """(body, window, foot keys) of the edge that gets a separate pink trim; None for the arcades."""
    if key in ("front", "wall"):                    # U frame, slides down over the wall; its feet key into the back
        ww, v = P["wall_width_mm"] / 2, G.FT + 6.0
        body = box(-ww, -40, ww, G.WALL_TOP).buffer(-6).buffer(6, 24)
        return body, box(-99, G.FT, 99, 199), [((s * ww, v), (-s, 0)) for s in (-1, 1)]
    if key == "side":                               # strip down the sweep, from the rear post to the rail
        body = Polygon(np.vstack([[(-200, -200), (200, -200), (200, G.SIDE_TOP)], side_top(), [(-200, G.FT)]])).buffer(0)
        return body, box(-99, G.FT + 0.8, G.HY + 1, 199), []
    if key == "back":                               # strip over the gable, between the rear posts
        body = back(False)[0].union(box(-80, 0, 80, G.SIDE_TOP))
        return body, box(-G.HX - 1, 80, G.HX + 1, 199), []
    return None


def leg_zone():
    """Where a U frame has no ridge: its legs slide past here and swing backwards.  The ridge stays on the top bar."""
    x = P["wall_width_mm"] / 2 - 3.2
    return unary_union([box(-99, -99, -x, 199), box(x, -99, 99, 199)])


def strip_ends(key):
    """(nubs, limit) of a trim strip whose ends run into the rear posts: the pink nubs the toppers cover, and where the
    strip may stand proud of the panel."""
    if key == "back":
        ends = [(s, G.XC, G.HX) for s in (-1, 1)]
        limit = box(-G.VIS_X + 0.5, 0, G.VIS_X - 0.5, 199)
    elif key == "side":
        ends, limit = [(1, G.YC, G.HY)], box(-99, 0, G.VIS_Y - 0.5, 199)
    else:
        return None, None
    z, nub = G.SIDE_TOP, []
    for s, centre, half in ends:
        a, b, t = centre - 6.2, half, z + 0.4 + NUB
        nub.append(Polygon([(s * a, z - 1), (s * b, z - 1), (s * b, t - 0.5), (s * (b - 0.5), t), (s * (a + 0.5), t), (s * a, t - 0.5)]))
    return unary_union(nub), limit


def edge_point(body, p, d):
    """Where the line through p along d enters the body."""
    hit = body.intersection(LineString([(p[0] - 200 * d[0], p[1] - 200 * d[1]), (p[0] + 5 * d[0], p[1] + 5 * d[1])]))
    return min(shapely.get_coordinates(hit).tolist(), key=lambda q: q[0] * d[0] + q[1] * d[1])


def trim_tabs(key):
    """[(edge point, push direction)] of the push-in tabs that hold a trim strip; the U frames have none."""
    if key == "side":
        d, inside = (0.8, -0.6), [(G.VIS_Y - 48.0, 48)]
    else:
        return []
    body = trimmed(key)[0]
    return [(edge_point(body, p, d), d) for p in inside]


def artwork(key):
    """Traced artwork of a panel, kept clear of its trim but placed as if the whole panel were free."""
    outline, clip, layers, beads, hmax = _artwork(key)
    body, window, _ = trimmed(key)
    free = clip.difference(body.difference(body.buffer(-tr.BAND - 0.2, 24)).intersection(window))
    return outline, free, [dict(k, bounds=clip.bounds) for k in layers], beads, hmax


def _artwork(key):
    """(outline, clip, picture layers, drawn beads, crown height) of one traced panel."""
    a = lambda n, **k: dict(path=ART / f"{n}.png", **k)
    if key == "front":
        outline, _, clip = front()
        ww = P["wall_width_mm"] / 2
        B = edge_bead(box(-ww, -40, ww, 99), box(-99, 13.0, 99, G.FT), 0.1, 2.2, 1.4)      # carries the trim on down the apron
        B.add(STONE.buffer(1.7).difference(STONE), 2.2, 0.85)
        return (outline, clip, [a("front_calm", symmetric="left", scale=0.97, about=(0, 14)),
                                a("front_full", symmetric="left", cut=CREST, scale=0.88, about=(0, 43.0), shift=(0, -0.5))],
                B, P["relief_front_mm"])
    if key == "side":
        outline, _, clip = side()
        solid = trimmed(key)[0]
        return outline, clip, [a("side_calm", scale=0.975, about=(0, 13))], edge_bead(solid, box(-99, 24, 99, G.FT + 0.8), 0.1, 2.2, 1.4), P["relief_side_mm"]
    if key == "wall":
        outline, _, clip = wall()
        clip = clip.intersection(box(-99, G.FT + 0.7, 99, 999))
        return outline, clip, [a("wall_calm", symmetric="left", scale=0.955, about=(0, 50))], Relief(), P["relief_wall_mm"]
    outline, _, clip = back()
    return (outline, clip, [a("back_calm", symmetric="left", scale=0.96, about=(0, 50)),
                            a("back_full", symmetric="left", cut=PALM, scale=0.84, about=(0, 30), shift=(0, -4.0))],
            Relief(), P["relief_side_mm"])


if __name__ == "__main__":
    from PIL import Image
    out = HERE / "output" / "art"
    out.mkdir(parents=True, exist_ok=True)
    for name, (ol, rel, clip) in {"front": front(), "wall2": wall(0), "side": side(),
                                  "back": back(), "fascia_low": fascia(True), "fascia_high": fascia(False)}.items():
        b = ol.bounds
        Image.fromarray(o.shade(rel, ol, (b[0] - 2, b[1] - 2, b[2] + 2, b[3] + 2), clip)).save(out / f"{name}.png")
    v = valance()
    Image.fromarray(o.shade(v, box(-25, -18, 25, 2), (-25, -18, 25, 2), None)).save(out / "valance.png")
    print({k: round(getattr(G, k), 2) for k in ("XC", "YC", "FRONT_IN", "BLOCK_Y", "STEP_Y", "REAR_Y", "ROW", "Z_LOW", "Z_HIGH", "SIDE_TOP")})
