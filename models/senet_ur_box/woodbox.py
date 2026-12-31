"""Wood box for the flip board, Egyptian dress: cut sizes, printed parts, checks, exports.

Change the numbers in the first block and rerun; everything follows. render_box.py draws it.
x = long direction (drawer end is -x), z = up, base moulding stands on z = 0. All mm.

Nothing is placed by eye:
  base      2 long + 1 end piece, mitred: the bottom panel and the walls drop in from above
  cap       4 mitred pieces: channel over the wall tops, and the recess the board lies in
  columns   notched over the box corners, trapped between base and cap
  gold work one openwork plate per side, its border fits between base, cap and columns
  drawer    front framed in one piece that also carries the base moulding across
All saw cuts end up inside printed parts; the machined edges need no cover.
"""
import json
from itertools import combinations
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh
from matplotlib.patches import Rectangle
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon as Shape, box as rect
from shapely.ops import unary_union
from trimesh.transformations import rotation_matrix as rot

PANEL_L, PANEL_W, T = 304.8, 101.6, 6.6     # wood panel: length, width, thickness (measure!)
KERF = 3.0                                  # saw cut
BOARD = (290.0, 120.0, 9.2)                 # printed two-sided board
GAP = 1.0                                   # total play across the board's width
H = 52.0                                    # box side height (wood)
DRAWER_H, DRAWER_L = 41.0, 280.0            # drawer sides
OVER = 7.0                                  # mouldings stand out this far from the wood
# Base moulding
LIP, LIP_IN = 1.2, 5.0                      # floor under the wood, how far it reaches under panel 4
SKIN_UP = 7.0                               # moulding height
PLAY, PLAY_P = 0.15, 0.3                    # play per side: walls in their channel, panel edge
RUN = LIP + T + 0.8                         # top of the base, the drawer slides on it
# Cap
SHELF, LEDGE = 4.0, 4.0                     # shelf under the board: thickness, reach
SKIRT, SKIRT_OUT, SKIRT_IN = 5.0, 1.6, 1.2  # channel depth over the wall, wall thicknesses
SCOOP = 40.0                                # finger notch width (in the cap only, no wood cut)
LINE = 1.8                                  # gold line in the cap
# Printed drawer floor: bins side by side, the wood sides drop into a channel on each
BINS, FLOOR, BWALL = 3, 1.6, 1.6
CH_OUT, CH_UP, CH_PLAY = 1.2, 4.0, 0.3
BIN_UP = 24.0
PIECE_D, RING_UP = 21.5, 4.0                # game piece and the ring that holds it
# Drawer front, columns, gold work, legs
EDGE, FACE = 1.2, 3.0
FRONT_LOW, FRONT_GAP = 0.6, 1.0
COL_R, CAP_R = 5.5, 6.8
GOLD_T, BLUE_T, ANKH_T = 1.4, 0.6, 6.0
LEG_X, LEG_H, FOOT_H = 137.0, 110.0, 18.0

HERE = Path(__file__).parent
OUT = HERE / "output" / "woodbox"
LEGS = HERE.parent / "senet_legs" / "printed_v1"
BED = 250.0
IN_L, IN_W = PANEL_L - 2 * T, BOARD[1] + GAP
X, XI, YI, YO = PANEL_L / 2, PANEL_L / 2 - T, IN_W / 2, IN_W / 2 + T
ZT = LIP + H                                # top of the wood walls
TOP = ZT + SHELF + BOARD[2]
BRIDGE = YI - PANEL_W / 2                   # gap beside panel 4 that the base fills
BOTTOM_L = IN_L - BRIDGE
FRAME_H = ZT - FRONT_GAP - FRONT_LOW
FRONT = (2 * (YI - 0.5) - 2 * EDGE - 0.2, FRAME_H - 2 * EDGE - 0.2)
LEG_Y = (PANEL_W / 2 + PLAY_P + YI - PLAY) / 2
FLIPY = np.diag([1.0, -1.0, 1.0, 1.0])
HALF = rot(np.pi, (0, 0, 1))
PIECE_AT = []


def box(x, y, z):
    lo, hi = np.array([x, y, z], float).T
    return trimesh.creation.box(hi - lo, trimesh.transformations.translation_matrix((lo + hi) / 2))


def join(*m):
    return trimesh.boolean.union(m)


def moved(m, t):
    return m.copy().apply_transform(t)


def arc(cx, cy, r, a0, a1, n=10):
    return [(cx + r * np.cos(a), cy + r * np.sin(a)) for a in np.radians(np.linspace(a0, a1, n))]


# --- mouldings -------------------------------------------------------------------------------
# Sections: u = 0 is the outer face of the wood wall, inside is negative; v = up.

def skin_section(u0):
    r = 3.0
    return Shape([(u0, 0), (OVER - 1, 0), (OVER, 1)] + arc(OVER - r, SKIN_UP - r, r, 0, 90) + [(u0, SKIN_UP)])


def base_section():
    web, edge = -T - PLAY, -(T + BRIDGE) + PLAY_P
    inner = Shape([(edge - LIP_IN, 0), (PLAY + 0.5, 0), (PLAY + 0.5, LIP), (web, LIP), (web, RUN), (edge, RUN),
                   (edge, LIP), (edge - LIP_IN, LIP)])
    return unary_union([inner, skin_section(PLAY)])


def cap_section():
    a, b, r = -T - PLAY, -T - PLAY - SKIRT_IN, 3.0
    foot = PLAY + SKIRT_OUT
    hollow = [(OVER - (OVER - foot) * np.cos(t), ZT - 3.5 + 6.5 * np.sin(t)) for t in np.radians(np.linspace(0, 90, 14))]
    # hollow cornice (cavetto), then a straight face, then a rounded top edge
    pts = [(PLAY, ZT - SKIRT), (foot, ZT - SKIRT)] + hollow + arc(OVER - r, TOP - r, r, 0, 90)
    pts += [(-T, TOP), (-T, ZT + SHELF), (-T - LEDGE, ZT + SHELF), (-T - LEDGE, ZT - b - T - LEDGE + 2 * (T + LEDGE + b)),
            (b, ZT), (b, ZT - SKIRT), (a, ZT - SKIRT), (a, ZT), (PLAY, ZT)]
    return Shape(pts)


def run(section, side, half):
    """Section extruded along one side of the box, centred, long enough to mitre."""
    m = trimesh.creation.extrude_polygon(section, 2 * half)
    m.apply_transform(np.array([[0, 0, 1, -half], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float))
    if side == "y":
        return m.apply_translation((0, YO, 0))
    m.apply_transform(rot(-np.pi / 2, (0, 0, 1))).apply_translation((X, 0, 0))
    return m if side == "+x" else m.apply_transform(HALF)


def wedge(side):
    """The part of the plan that belongs to one side: planes at 45 deg through the wood's corners."""
    s = 400
    if side == "y":
        q = [(X, YO), (X + s, YO + s), (-X - s, YO + s), (-X, YO), (-X + YO, 0), (X - YO, 0)]
    else:
        q = [(X, YO), (X + s, YO + s), (X + s, -YO - s), (X, -YO), (X - YO, 0)]
    m = trimesh.creation.extrude_polygon(Shape(q), 200).apply_translation((0, 0, -50))
    return m if side != "-x" else m.apply_transform(HALF)


def base_long():
    clear = YI - PLAY
    m = run(base_section(), "y", X + 40).intersection(wedge("y"))
    m = m.difference(box((-X - 90, -X - PLAY), (0, 200), (-1, 50)))
    m = m.difference(box((-X - 90, -XI + 0.2), (0, clear), (-1, 50)))
    skin = run(skin_section(PLAY), "-x", 200)
    straight = skin.intersection(box((-X - 90, 0), (clear, YO + PLAY), (-1, 50)))
    corner = skin.intersection(run(skin_section(PLAY), "y", 200))
    corner = corner.intersection(box((-X - 90, 0), (0, 200), (-1, 50)))
    floor = box((-X - PLAY - 0.5, -XI + 1), (clear, YO + PLAY + 0.5), (0, LIP))
    m = join(m, straight, corner, floor)
    for x in (-LEG_X, LEG_X):                 # screw down into the leg, head under the drawer
        cone = trimesh.creation.revolve([(0, -1), (2.2, -1), (2.2, RUN - 3.2), (4.2, RUN - 1), (4.2, RUN + 1), (0, RUN + 1)], sections=48)
        m = m.difference(cone.apply_translation((x, LEG_Y, 0)))
    return m


def base_end():
    return run(base_section(), "+x", YO + 40).intersection(wedge("+x"))


def cap(side):
    """Returns (black piece, gold line)."""
    m = run(cap_section(), side, (X if side == "y" else YO) + 40).intersection(wedge(side))
    g = run(rect(0.6, TOP - 0.6, 0.6 + LINE, TOP), side, (X if side == "y" else YO) + 40).intersection(wedge(side))
    if side == "-x":                          # no wall here: beam over the drawer
        m = m.difference(box((-X - 90, -100), (-YI + PLAY, YI - PLAY), (0, ZT)))
    if side == "+x":                          # finger notch, down to 1 mm above the wood
        c = trimesh.creation.cylinder(1, 1, sections=96)
        c.apply_scale((TOP - ZT - 1, SCOOP / 2, 60)).apply_transform(rot(np.pi / 2, (0, 1, 0)))
        c.apply_translation((X, 0, TOP))
        m, g = m.difference(c), g.difference(c)
    return m.difference(g), g


# --- columns -----------------------------------------------------------------------------------

def column():
    """Column on the (+x, +y) corner as (black shaft, gold base + capital)."""
    z0, z1 = SKIN_UP, ZT - SKIRT
    zr, zc = z0 + 4.5, z1 - 13
    shaft = trimesh.creation.cylinder(COL_R, zc - zr, sections=96).apply_translation((0, 0, (zc + zr) / 2))
    ring = trimesh.creation.revolve([(0, z0)] + [(6.0 + 0.6 * abs(np.sin(np.pi * (z - z0) / 1.5)), z)
                                                 for z in np.linspace(z0, zr, 28)] + [(0, zr)], sections=96)
    a, h = np.linspace(0, 2 * np.pi, 145)[:-1], np.linspace(0, 1, 40)
    rows = []
    for t in h:
        neck = 0.7 * np.exp(-((t - 0.06) / 0.05) ** 2)
        r = COL_R - 0.4 + (CAP_R - COL_R + 0.2) * t ** 1.8 + neck
        petal = 0.55 * np.abs(np.cos(4 * a)) ** 0.7 * np.clip((t - 0.15) * 3, 0, 1) - 0.3 * np.clip((t - 0.15) * 3, 0, 1)
        rr = np.minimum(r + petal, CAP_R)
        rows.append(np.c_[rr * np.cos(a), rr * np.sin(a), np.full(len(a), zc + t * (z1 - zc))])
    v, n = np.vstack(rows), len(a)
    f = []
    for i in range(len(h) - 1):
        for j in range(n):
            p, q = i * n + j, i * n + (j + 1) % n
            f += [(p, q, p + n), (q, q + n, p + n)]
    v = np.vstack([v, [0, 0, zc], [0, 0, z1]])
    e = (len(h) - 1) * n
    for j in range(n):
        f += [(len(v) - 2, (j + 1) % n, j), (len(v) - 1, e + j, e + (j + 1) % n)]
    lotus = trimesh.Trimesh(v, f)
    lotus.fix_normals()
    keep = box((-90, 90), (-90, 90), (0, 90)).difference(box((-90, PLAY), (-90, PLAY), (-1, 91)))
    keep = keep.intersection(box((-90, 90), (YI - 0.1 - YO, 90), (0, 90)))          # clear of the drawer
    at = (X, YO, 0)
    out = [shaft.intersection(keep), join(ring, lotus).intersection(keep)]
    return [m.apply_translation(at) for m in out]


# --- gold work, drawn flat: x along the face, y up -------------------------------------------------

def curve(*p, n=40):
    t = np.linspace(0, 1, n)[:, None]
    p = [np.array(q, float) for q in p]
    if len(p) == 3:
        return (1 - t) ** 2 * p[0] + 2 * t * (1 - t) * p[1] + t ** 2 * p[2]
    return (1 - t) ** 3 * p[0] + 3 * t * (1 - t) ** 2 * p[1] + 3 * t ** 2 * (1 - t) * p[2] + t ** 3 * p[3]


def border(w, h, line=1.5, r=6):
    outer = rect(-w / 2, 0, w / 2, h)
    return outer.difference(outer.buffer(-line - r).buffer(r))


def bell(w, h, ribs, line=0.55):
    """Open lotus / papyrus head growing up from (0, 0): (gold, blue)."""
    right = curve((1.4, 0), (2.2, h * 0.55), (w / 2, h * 0.93))
    top = curve((w / 2, h * 0.93), (0, h * 1.14), (-w / 2, h * 0.93))
    shape = Shape(np.vstack([right, top, right[::-1] * (-1, 1)])).buffer(0)
    lines = [shape.exterior.buffer(line)]
    for k in np.linspace(-1, 1, ribs + 2)[1:-1]:
        lines.append(LineString(curve((k * 1.2, 0), (k * 2.4, h * 0.5), (k * w / 2, h * 1.05))).buffer(line))
    gold = unary_union(lines).intersection(shape.buffer(line))
    foot = Shape(curve((-w * 0.16, h * 0.42), (0, -h * 0.25), (w * 0.16, h * 0.42))).buffer(0.5)
    gold = unary_union([gold, foot.intersection(shape.buffer(1.0))])
    return gold, shape.difference(gold)


def put(pair, at, deg):
    return [affinity.translate(affinity.rotate(g, deg, origin=(0, 0)), *at) for g in pair]


def lotus_side(w, h, wide=True):
    """Border with a papyrus head in the middle and, on the long sides, lotus sprays."""
    fan = put(bell(34, h * 0.6, 7, 0.6), (0, h * 0.3), 0)
    gold, blue = [border(w, h), fan[0]], [fan[1]]
    for x in (-1.6, 0, 1.6):
        gold.append(LineString([(x, 0.5), (x * 0.7, h * 0.33)]).buffer(0.6))
    gold.append(LineString([(-2.4, h * 0.3), (2.4, h * 0.3)]).buffer(0.8))
    if wide:
        for s in (1, -1):
            stem = curve((3, 0.8), (48, 1.5), (62, h * 0.52), (112, h * 0.6))
            twig = curve(stem[14], (46, h * 0.28), (60, h * 0.60))
            for line, size in ((stem, (13, 13, 3)), (twig, (9, 11, 2))):
                d = line[-1] - line[-2]
                head = put(bell(*size, 0.5), line[-1] - d / np.hypot(*d) * 0.6, np.degrees(np.arctan2(d[1], d[0])) - 90)
                part = [LineString(line).buffer(0.75), Point(line[-1]).buffer(1.5), head[0]]
                gold += [affinity.scale(g, s, 1, origin=(0, 0)) for g in part]
                blue.append(affinity.scale(head[1], s, 1, origin=(0, 0)))
    gold = unary_union(gold)
    return gold, unary_union(blue).difference(gold)


def winged_ankh(w, h):
    """(gold, blue, ankh): the ankh stands proud and is the drawer pull."""
    c = h * 0.60
    loop = Shape(curve((0, c), (-10, c + h * 0.29), (0, c + h * 0.29)).tolist()
                 + (curve((0, c), (-10, c + h * 0.29), (0, c + h * 0.29))[::-1] * (-1, 1)).tolist()).buffer(0.6)
    ankh = unary_union([loop.buffer(1.3).difference(loop.buffer(-1.1)),
                        Shape([(-1.4, c + 1), (1.4, c + 1), (2.4, 0.6), (-2.4, 0.6)]),
                        Shape([(-7, c - 2.3), (-7, c + 2.1), (0, c + 1.1), (7, c + 2.1), (7, c - 2.3), (0, c - 1.4)])])
    top = curve((4, c - 1), (18, c - 5), (32, c + 4), (w / 2 - 0.8, h - 5), n=60)
    gold, blue = [border(w, h), ankh, LineString(top).buffer(1.1)], []
    n = 13
    for i in range(n):
        t = (i + 0.4) / n
        p = top[int(t * 59)]
        a = np.radians(-80 + 48 * t)
        size = 9 + 11 * np.sin(np.pi * (0.12 + 0.62 * t))
        q = p + size * np.array([np.cos(a), np.sin(a)])
        gold.append(LineString([p, q]).buffer(1.9))
        blue.append(LineString([p, q]).buffer(1.15))
    row = LineString([top[k] + np.array([0.5, -6.0]) for k in range(3, 50)]).buffer(0.5)     # line between feather rows
    keep = rect(0, 0, w / 2, h)
    g, b = unary_union(gold[2:]).intersection(keep), unary_union(blue)
    b = unary_union([b.difference(LineString(top).buffer(1.1)).difference(row)]).intersection(keep.buffer(-1.4))
    g, b = (unary_union([k, affinity.scale(k, -1, 1, origin=(0, 0))]) for k in (g, b))
    gold = unary_union([gold[0], ankh, g])
    b = b.difference(ankh.buffer(0.5)).difference(border(w, h))
    return gold.difference(b), b, ankh


def plate(gold, blue, ankh=None):
    """Flat drawing to solids: x right, y up, z out of the face."""
    def solid(g, t):
        g = g.buffer(0.01).simplify(0.02)
        gs = getattr(g, "geoms", [g])
        return join(*[trimesh.creation.extrude_polygon(k, t) for k in gs if k.area > 0.05])
    b = solid(blue, BLUE_T).apply_translation((0, 0, GOLD_T - BLUE_T - 0.2))
    g = join(solid(unary_union([gold, blue.buffer(0.05)]), GOLD_T - BLUE_T - 0.2), solid(gold, GOLD_T))
    if ankh is not None:
        g = join(g, solid(ankh, ANKH_T))
    return g.difference(b), b


def on_face(m, side, z):
    """Stand a flat plate against one face of the box."""
    if side in ("+y", "-y"):
        t = np.array([[1, 0, 0, 0], [0, 0, -1, -YO], [0, 1, 0, z], [0, 0, 0, 1]], float)
    else:
        t = np.array([[0, 0, 1, X], [1, 0, 0, 0], [0, 1, 0, z], [0, 0, 0, 1]], float)
    return moved(m, (HALF if side in ("+y", "-x") else np.eye(4)) @ t)


def bin_part(i):
    """One crossways drawer floor panel with its dividers; bins 0 and 1 hold 7 pieces each."""
    lip = CH_OUT + CH_PLAY                    # the last bin runs past the drawer back and holds it too
    n, dy = (DRAWER_L + lip) / BINS, YI - 0.5
    x0, x1 = -XI + i * n, -XI + (i + 1) * n
    z0, z1 = RUN, RUN + FLOOR
    yi = dy - CH_OUT - T - CH_PLAY
    last = i == BINS - 1
    back = x1 - lip - T - CH_PLAY / 2 if last else x1
    m = [box((x0, x1), (-dy, dy), (z0, z1))]
    if last:
        m.append(box((x1 - CH_OUT, x1), (-dy, dy), (z0, z1 + CH_UP)))
    for s in (1, -1):
        for a, b in ((dy - CH_OUT, dy), (yi - BWALL, yi)):
            m.append(box((x0, back if b == yi else x1), sorted((s * a, s * b)), (z0, z1 + CH_UP)))
    for a in (x0, back - BWALL):
        m.append(box((a, a + BWALL), (-yi, yi), (z0, z1 + BIN_UP)))
    if i < 2:
        for y, k in ((-29, 2), (0, 3), (29, 2)):
            for j in range(k):
                c = ((x0 + x1) / 2 + (j - (k - 1) / 2) * 29, y)
                t = trimesh.creation.annulus(PIECE_D / 2 + 0.5, PIECE_D / 2 + 1.7, FLOOR + RING_UP, sections=64)
                m.append(t.apply_translation((*c, z0 + (FLOOR + RING_UP) / 2)))
                PIECE_AT.append((i, *c, z1))
    return join(*m)


def front_frame():
    dy, z = YI - 0.5, (FRONT_LOW, FRONT_LOW + FRAME_H)
    m = box((-X - EDGE, -XI), (-dy, dy), z)
    m = m.difference(box((-X, -XI + 1), (-dy + EDGE, dy - EDGE), (z[0] + EDGE, z[1] - EDGE)))
    m = m.difference(box((-X - 9, 0), (-dy + EDGE + FACE, dy - EDGE - FACE), (SKIN_UP, z[1] - EDGE - FACE)))
    skin = run(skin_section(0), "-x", 100).intersection(box((-X - 90, 0), (-dy, dy), (FRONT_LOW, 50)))
    return join(m, skin)


def foot():
    """Stand-in for the bought lion foot (not measured): toes towards -y, top at z = 0."""
    def ball(c, r):
        return trimesh.creation.icosphere(4).apply_scale(r).apply_translation(c)
    m = [trimesh.creation.cylinder(6.2, 9, sections=48).apply_translation((0, 0, -4.5)),
         ball((0, -2, -11), (8.2, 9.5, 7)), ball((0, 4, -13), (6.5, 6, 5))]
    m += [ball((x, -11 + abs(x) * 0.25, -14), (2.5, 5.2, 4)) for x in (-6.2, -2.1, 2.1, 6.2)]
    return join(*m)


def parts():
    PIECE_AT.clear()
    dy, wall = YI - 0.5, (LIP, ZT)
    xb, so = -XI + DRAWER_L, dy - CH_OUT - CH_PLAY / 2
    zd = (RUN + FLOOR, RUN + FLOOR + DRAWER_H)
    zf = FRONT_LOW + EDGE + 0.1
    b, (cy, gy), (cd, gd), (cs, gs) = base_long(), cap("y"), cap("-x"), cap("+x")
    p = {
        "side_1": (box((-X, X), (YI, YO), wall), "wood"),
        "side_2": (box((-X, X), (-YO, -YI), wall), "wood"),
        "end": (box((XI, X), (-YI, YI), wall), "wood"),
        "bottom": (box((-XI, -XI + BOTTOM_L), (-PANEL_W / 2, PANEL_W / 2), (LIP, LIP + T)), "wood"),
        "base_1": (b, "black"), "base_2": (moved(b, FLIPY), "black"), "base_end": (base_end(), "black"),
        "cap_1": (cy, "black"), "cap_2": (moved(cy, HALF), "black"),
        "cap_drawer": (cd, "black"), "cap_scoop": (cs, "black"),
        "line_1": (gy, "gold"), "line_2": (moved(gy, HALF), "gold"),
        "line_drawer": (gd, "gold"), "line_scoop": (gs, "gold"),
        "drawer_front": (box((-X, -XI), (-FRONT[0] / 2, FRONT[0] / 2), (zf, zf + FRONT[1])), "wood"),
        "drawer_frame": (front_frame(), "black"),
        "drawer_side_1": (box((-XI, xb), (so - T, so), zd), "wood"),
        "drawer_side_2": (box((-XI, xb), (-so, -so + T), zd), "wood"),
        "drawer_back": (box((xb - T, xb), (-so + T, so - T), zd), "wood"),
    }
    shaft, lotus = column()
    fx = np.diag([-1.0, 1.0, 1.0, 1.0])
    for i, t in enumerate((np.eye(4), fx, FLIPY, HALF), 1):
        p[f"column_{i}"], p[f"capital_{i}"] = (moved(shaft, t), "black"), (moved(lotus, t), "gold")
    z0, h = SKIN_UP + 0.1, ZT - SKIRT - SKIN_UP - 0.2
    g, u = plate(*lotus_side(2 * (X - CAP_R - 0.3), h))
    for k, side in ((1, "+y"), (2, "-y")):
        p[f"lotus_{k}"], p[f"lotus_blue_{k}"] = (on_face(g, side, z0), "gold"), (on_face(u, side, z0), "blue")
    g, u = plate(*lotus_side(2 * (YO - CAP_R - 0.3), h, wide=False))
    p["lotus_end"], p["lotus_blue_end"] = (on_face(g, "+x", z0), "gold"), (on_face(u, "+x", z0), "blue")
    top = FRONT_LOW + FRAME_H - EDGE - FACE
    g, u = plate(*winged_ankh(2 * (dy - EDGE - FACE - 0.15), top - SKIN_UP - 0.3))
    p["drawer_ankh"], p["drawer_ankh_blue"] = (on_face(g, "-x", SKIN_UP + 0.15), "gold"), (on_face(u, "-x", SKIN_UP + 0.15), "blue")
    for i in range(BINS):
        p[f"drawer_bin_{i + 1}"] = (bin_part(i), "blue")
    return p


def leg_parts():
    """The printed v1 legs and stand-in feet: front pair at the drawer end, toes towards -x."""
    bands = json.loads((LEGS / "bands.json").read_text())
    out = {}
    for name, x in (("front", -LEG_X), ("back", LEG_X)):
        m, info, paw = trimesh.load(LEGS / f"leg_{name}.stl"), bands[name], foot()
        cut = info["band_top_mm"]
        low = m.slice_plane((0, 0, cut), (0, 0, -1))
        high = m.slice_plane((0, 0, cut), (0, 0, 1))
        for k, y in ((1, LEG_Y), (2, -LEG_Y)):
            t = np.eye(4)
            t[:3, 3] = (0, -info["slab_center_y_mm"], -LEG_H)
            t = rot(-np.pi / 2, (0, 0, 1)) @ t
            t[:3, 3] += (x, y, 0)
            out[f"leg_{name}_{k}"] = (moved(high, t), "black")
            out[f"leg_ring_{name}_{k}"] = (moved(low, t), "gold")
            out[f"foot_{name}_{k}"] = (moved(paw, t), "gold")
    return out


def bed_need(m):
    """Smallest square bed side for the part lying as modelled, turned in 1 deg steps."""
    q = m.convex_hull.vertices[:, :2]
    best = 1e9
    for a in np.radians(np.arange(0, 90)):
        r = q @ np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        best = min(best, np.ptp(r, 0).max())
    return best


def check(p):
    ok = True
    def say(good, text):
        nonlocal ok
        ok &= bool(good)
        print(("[OK] " if good else "[X] ") + text)
    s = {k: v[0] for k, v in p.items()}
    s["board"] = box((-BOARD[0] / 2, BOARD[0] / 2), (-BOARD[1] / 2, BOARD[1] / 2), (TOP - BOARD[2], TOP))
    def vol(a, b):
        if (a.bounds[0] > b.bounds[1]).any() or (b.bounds[0] > a.bounds[1]).any():
            return 0.0
        return abs(a.intersection(b).volume)
    clash = {(a, b): round(float(v), 2) for a, b in combinations(s, 2) if (v := vol(s[a], s[b])) > 0.05}
    say(not clash, f"nothing overlaps {clash or ''}")
    def path(text, names, others, d):
        worst, who = 0, ""
        for a in names:
            for f in np.linspace(0.02, 1, 20):
                m = s[a].copy().apply_translation(np.array(d, float) * f)
                for b in others:
                    if (v := vol(m, s[b])) > worst:
                        worst, who = v, f"{a} hits {b} {v:.2f}"
        say(worst < 0.05, f"{text} {who if worst >= 0.05 else ''}")
    def named(*start):
        return [k for k in s if k.startswith(start)]
    drawer = named("drawer")
    path("drawer slides all the way out", drawer, [k for k in s if k not in drawer], (-330, 0, 0))
    base, walls, caps = named("base"), ["side_1", "side_2", "end"], named("cap_")
    path("bottom panel drops into the base", ["bottom"], base, (0, 0, 60))
    path("walls drop into the base", walls, base + ["bottom"], (0, 0, 70))
    path("cap drops onto the walls", caps, walls + base, (0, 0, 40))
    path("board drops into the cap", ["board"], caps + walls, (0, 0, 40))
    for i, d in enumerate(((1, 1), (-1, 1), (1, -1), (-1, -1)), 1):
        path(f"column {i} slides on from its corner", [f"column_{i}", f"capital_{i}"], walls + base + caps + drawer, (15 * d[0], 15 * d[1], 0))
    rest = walls + base + caps + named("column", "capital")
    path("gold work goes straight on", ["lotus_1"], rest, (0, 20, 0))
    path("gold work goes straight on (end)", ["lotus_end"], rest, (20, 0, 0))
    path("drawer front drops into its frame", ["drawer_front"], ["drawer_frame"], (30, 0, 0))
    path("ankh plate goes into the frame", ["drawer_ankh"], ["drawer_frame", "drawer_front"], (-20, 0, 0))
    grams = {}
    for k in ("base_1", "base_end", "cap_1", "cap_drawer", "cap_scoop", "column_1", "capital_1", "lotus_1", "lotus_end",
              "drawer_ankh", "drawer_frame", "drawer_bin_1", "drawer_bin_2", "drawer_bin_3"):
        m = s[k]
        flat = m.copy()
        if k == "lotus_1":
            flat.apply_transform(rot(np.pi / 2, (1, 0, 0)))
        want = 2 if k == "capital_1" else 1   # its base ring and its lotus, printed with the shaft between
        say(m.is_watertight and m.body_count == want and bed_need(flat) <= BED,
            f"{k}: closed, {m.body_count} body, needs {bed_need(flat):.0f} mm of bed")
    for k, (m, c) in p.items():
        if c != "wood":
            grams[c] = grams.get(c, 0) + m.volume * 1.24e-3
    print("printed parts, grams if solid:", {k: round(float(v)) for k, v in grams.items()})
    say(PANEL_W - H - KERF >= DRAWER_H, f"narrow strip after ripping {PANEL_W - H - KERF:.1f}, need {DRAWER_H:.0f}")
    print(f"outside {2 * (X + OVER):.1f} x {2 * (YO + OVER):.1f} x {TOP:.1f}, on legs and feet about {TOP + LEG_H + FOOT_H:.0f} tall")
    print(f"wood: sides {PANEL_L:.1f} x {H:.0f}, end {IN_W:.1f} x {H:.0f}, drawer front {FRONT[0]:.1f} x {FRONT[1]:.1f}, "
          f"bottom {BOTTOM_L:.1f}, drawer sides {DRAWER_L:.0f} x {DRAWER_H:.0f}, back {s['drawer_back'].extents[1]:.1f}")
    return ok


def board_parts():
    col = dict(base_a="grey", base_b="grey", tiles="cream", art="red", bars="blue", rim="black", panels="black",
               ticks="gold")
    src = HERE / "output" / "slotin"
    rx, rz = rot(np.pi, (1, 0, 0)), rot(np.pi, (0, 0, 1))
    names = [(f"{s}_{n}", rx if s == "ur" else None, n) for s in ("senet", "ur")
             for n in ("base_a", "base_b", "tiles", "art", "bars", "panels") if (s, n) != ("senet", "panels")]
    names += [("rim_long", None, "rim"), ("rim_long2", None, "rim"), ("rim_short", None, "rim"),
              ("rim_short", rz, "rim"), ("ticks", None, "ticks"), ("ticks", rx, "ticks")]
    out = []
    for f, turn, c in names:
        m = trimesh.load(src / f"full_{f}.stl")
        if turn is not None:
            m.apply_transform(turn)
        out.append((m.apply_translation((0, 0, TOP - BOARD[2] / 2)), col[c]))
    return out


def cut_list(p):
    fig, axes = plt.subplots(3, 1, figsize=(11, 13.5), dpi=130)
    dark, light = "#cfa56f", "#e6c79a"
    def piece(ax, x, y, w, h, text, c):
        ax.add_patch(Rectangle((x, y), w, h, fc=c, ec="black", lw=1.6))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=15)
    for ax, title in zip(axes, ("Panels 1 and 2 (cut both the same)", "Panel 3", "Panel 4")):
        ax.set_title(title, fontsize=19, weight="bold", loc="left")
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_xlim(-4, PANEL_L + 4)
        ax.set_ylim(-4, PANEL_W + 4)
        ax.add_patch(Rectangle((0, 0), PANEL_L, PANEL_W, fc="#dddddd", ec="black", lw=1))
    a, b, e = axes
    up, back = PANEL_W - H, p["drawer_back"][0].extents[1]
    piece(a, 0, up, PANEL_L, H, f"BOX SIDE\nfull length x {H:.0f}", dark)
    piece(a, 0, 0, DRAWER_L, DRAWER_H, f"DRAWER SIDE\n{DRAWER_L:.0f} x {DRAWER_H:.0f}", light)
    piece(b, 0, up, IN_W, H, f"BOX END\n{IN_W:.0f} x {H:.0f}", dark)
    piece(b, IN_W + KERF, PANEL_W - FRONT[1], FRONT[0], FRONT[1], f"DRAWER FRONT\n{FRONT[0]:.1f} x {FRONT[1]:.1f}", dark)
    piece(b, 0, 0, back, DRAWER_H, f"DRAWER BACK\n{back:.0f} x {DRAWER_H:.0f}", light)
    piece(e, 0, 0, BOTTOM_L, PANEL_W, f"BOX BOTTOM\n{BOTTOM_L:.0f} x full width", dark)
    fig.tight_layout()
    fig.savefig(OUT / "cut_list.png", facecolor="white")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("*.stl"):
        f.unlink()
    P = parts()
    good = check(P)
    scene = {}
    piece = trimesh.load(HERE / "output" / "fliptop" / "piece.stl")
    men = {f"drawer_man_{n}": (piece.copy().apply_translation((x, y, z)), ("cream", "red")[i])
           for n, (i, x, y, z) in enumerate(PIECE_AT)}
    tiles = {f"board_{n}": v for n, v in enumerate(board_parts())}
    for k, (m, c) in {**P, **men, **tiles, **leg_parts()}.items():
        m.export(OUT / f"{k}.stl")
        scene[k] = c
    (OUT / "scene.json").write_text(json.dumps(scene, indent=1))
    cut_list(P)
    raise SystemExit(0 if good else 1)
