"""Gothic vanity: brush + palette organizer, built like furniture.

Every ornamented face is a flat panel printed face up (black, then ONE swap to pink at 3 mm).
Panels hook on the floor, tongues sit in grooved corner posts that push up from below and carry
the weight.  Writes print-oriented STLs to output/ and assembled PLYs to output/asm/.
"""
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import manifold3d as m3
import numpy as np
from shapely.affinity import scale as sscale, translate as stranslate
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import panels as pn             # noqa: E402
import trim as tr               # noqa: E402
import blocks as bl             # noqa: E402
from panels import GEM, GEM_Z, G, P  # noqa: E402
from scripts import ornament as o, trace_relief as trace  # noqa: E402
from scripts.relief_mesh import field_solid, from_mesh, relief_solid, solid, to_tri  # noqa: E402

OUT = HERE / "output"
ASM = OUT / "asm"
PRT = OUT / "print"
COPIES = {"trim_front_pink": ("trim_frame_x3_pink", 3), "trim_wall2_pink": ("", 0), "trim_wall3_pink": ("", 0),
          "rim_oval_1_pink": ("rim_oval_x2_pink", 2), "rim_oval_2_pink": ("", 0),
          "finial_front_left_pink": ("finial_front_x2_pink", 2), "finial_front_right_pink": ("", 0),
          "finial_rear_left_pink": ("finial_rear_x2_pink", 2), "finial_rear_right_pink": ("", 0)}
M = m3.Manifold
T, C = G.T, P["joint_clear_mm"]
OC = P["opening_comp_mm"]
m3.set_circular_segments(96)


# ------------------------------------------------------------------ helpers
def extrude(poly, h, z=0.0):
    polys = [poly] if poly.geom_type == "Polygon" else [g for g in poly.geoms if g.geom_type == "Polygon"]
    rings = []
    for g in polys:
        rings.append(np.asarray(g.exterior.coords)[:-1])
        rings += [np.asarray(i.coords)[:-1] for i in g.interiors]
    return M.extrude(m3.CrossSection(rings, m3.FillRule.EvenOdd), h).translate((0, 0, z))


def cube(x0, y0, z0, x1, y1, z1):
    return M.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def ell(cx, cy, a, b, n=128):
    return sscale(Point(0, 0).buffer(1, n // 4), a, b).__class__(
        [(cx + a * math.cos(t), cy + b * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)])


def union(parts):
    return M.batch_boolean(list(parts), m3.OpType.Add)


def loft(zs, radius, centre=lambda z: (0, 0), n=144):
    """Closed solid from polar sections: radius(theta array, z) -> r array."""
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    v = []
    for z in zs:
        r = radius(th, z)
        c = centre(z)
        v.append(np.column_stack([c[0] + r * np.cos(th), c[1] + r * np.sin(th), np.full(n, z)]))
    v = np.vstack(v)
    f = []
    for k in range(len(zs) - 1):
        for i in range(n):
            j = (i + 1) % n
            a, b, c_, d = k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i
            f += [(a, b, c_), (a, c_, d)]
    lo, hi = len(v), len(v) + 1
    v = np.vstack([v, [[*centre(zs[0]), zs[0]], [*centre(zs[-1]), zs[-1]]]])
    top = (len(zs) - 1) * n
    for i in range(n):
        j = (i + 1) % n
        f += [(lo, j, i), (hi, top + i, top + j)]
    return from_mesh(v, f)


FRAMES = {   # panel (u, v, w) -> assembled xyz, rows of a 3x4 matrix; w points out of the face
    "front": lambda y: np.array([[1, 0, 0, 0], [0, 0, -1, y], [0, 1, 0, 0]], float),
    "back": lambda y: np.array([[-1, 0, 0, 0], [0, 0, 1, y], [0, 1, 0, 0]], float),
    "right": lambda x: np.array([[0, 0, 1, x], [1, 0, 0, 0], [0, 1, 0, 0]], float),
    "left": lambda x: np.array([[0, 0, -1, -x], [-1, 0, 0, 0], [0, 1, 0, 0]], float),
}

parts = {}      # name -> dict(col, asm manifold, print manifold)


def put(name, col, man, frame):
    """Register a part modelled in its print frame; `frame` takes it into the assembly."""
    parts[name] = dict(col=col, asm=man.transform(frame), pr=man)


# ------------------------------------------------------------------ joints
SIDE_TABS = [(-46.0, 12.0), (-14.0, 12.0), (30.0, 12.0)]     # (y centre, neck width)
END_TABS = [-26.0, 26.0]
TAB = 1.8


def dovetail(neck, grow, depth):
    return Polygon([(-neck / 2 - grow, 0), (neck / 2 + grow, 0), (neck / 2 + grow + depth * 0.7, depth), (-neck / 2 - grow - depth * 0.7, depth)])


def side_pocket(yc, neck, mirror):
    """Hook pocket in the back of a side panel: undercut at the floor, plain window above it."""
    zc = 0.12
    w = TAB + 0.2
    h = neck / 2 + 0.15                                  # one straight-sided section, started 0.5 behind the face
    prof = Polygon([(-h + 0.35, -0.5), (h - 0.35, -0.5), (h + 0.7 * w, w), (-h - 0.7 * w, w)])
    low = extrude(prof, 6.0 + 2 * zc)                    # along +z -> v; the (u, w, z) -> (u, v, w) swap mirrors
    low = low.transform(np.array([[1, 0, 0, 0], [0, 0, 1, G.FB - zc], [0, 1, 0, 0]], float))
    half = h + 0.7 * w + 0.2
    win = cube(-half, G.FT - 0.4, -0.6, half, G.FT + 6.7, w + 0.013)
    return (low + win).translate((-yc if mirror else yc, 0, 0))


# ------------------------------------------------------------------ flat panels
def carve(key):
    """Worker: carve one relief (traced picture, or drawn arcade), return its triangle arrays."""
    if key.startswith("arcade"):
        _, rel, clip = pn.fascia(key == "arcade_low")
        b = clip.bounds
        man = relief_solid(rel, clip, (b[0] - 1, b[1] - 1, b[2] + 1, b[3] + 1), P["relief_step_mm"], hmax=P["relief_wall_mm"])
    else:
        _, clip, layers, beads, hmax = pn.artwork(key)
        b = clip.bounds
        st = P["relief_step_mm"]
        bf = beads.field((b[0] - 1, b[1] - 1, b[2] + 1, b[3] + 1), st, clip, hmax)
        inner = clip.difference(pn.STONE) if key == "front" else clip
        D, H, cover = trace.field(layers, clip, bf[0], bf[1], st, hmax, bf, pit=3.5 if key == "side" else 0.8)
        if key == "front":                       # black moat round the stone
            U, V = np.meshgrid(bf[0], bf[1], indexing="ij")
            D = np.minimum(D, 5.0 * (np.hypot(U / (GEM[0] + 1.3), (V - GEM_Z) / (GEM[1] + 1.3)) - 1))
        man = field_solid(bf[0], bf[1], D, H, st)
        print(f"  {key}: picture covers {100 * cover:.0f} %, with trim {100 * man.project().area() / inner.area:.0f} %", flush=True)
    k = man.to_mesh()
    return key, np.asarray(k.vert_properties)[:, :3], np.asarray(k.tri_verts)


CARVED = {}


def slabs(items):
    """Stack of print layers.  Built at whole-number heights: k * 0.2 rounds and would leave hairline gaps."""
    return union([extrude(q, 1, k) for q, k in items if not q.is_empty]).scale((1, 1, tr.LAYER))


def trim_shapes(key):
    """Slabs of a trim: (as it sits on the panel, as printed: crush ribs on the tabs of the strips)."""
    body, window, keys = pn.trimmed(key)
    s = tr.trim_slabs(body, window, T, P["trim_proud_mm"], keys, pn.leg_zone() if keys else pn.Polygon(), C)
    tabs = pn.trim_tabs(key)
    return tr.with_tabs(s, body, tabs, 0.0), tr.with_tabs(s, body, tabs)


def make_panel(name, design, frame, pockets=(), mirror=False):
    outline, rel, clip = design
    key = "side" if name.startswith("side") else "wall" if name.startswith("wall") else name
    flip = (lambda m: m.mirror((1, 0, 0))) if mirror else (lambda m: m)
    edge = pn.trimmed(key)
    if edge:
        tabs = pn.trim_tabs(key)
        black = flip(slabs(tr.with_sockets(tr.panel_slabs(outline.simplify(0.01), *edge[:2], T, edge[2], pn.leg_zone() if edge[2] else pn.Polygon(), C), tabs, P["trim_tab_clear_mm"])))
        fitted, printed = trim_shapes(key)
        put(f"trim_{name}_pink", "pink", flip(slabs(fitted)), frame)
        parts[f"trim_{name}_pink"]["pr"] = flip(slabs(printed))
    else:
        black = extrude(outline.simplify(0.01), T)
    for q in pockets:
        black = black - q
    pink = flip(CARVED[key].translate((0, 0, T)))
    put(f"{name}_black", "black", black, frame)
    put(f"{name}_pink", "pink", pink, frame)


def build_panels():
    with ProcessPoolExecutor(4) as ex:
        for key, v, f in ex.map(carve, ("back", "side", "front", "wall", "arcade_low", "arcade_high")):
            CARVED[key] = from_mesh(v, f)

    def end_pockets():
        return [cube(u - 7.2, G.FB - 0.12, -1, u + 7.2, G.FT + 0.15, TAB + 0.2) for u in END_TABS]
    stone = extrude(ell(0, GEM_Z, GEM[0], GEM[1]), 5, T - 1.2)
    make_panel("front", pn.front(), FRAMES["front"](G.FRONT_IN), end_pockets() + [stone])
    make_panel("back", pn.back(), FRAMES["back"](G.BACK_IN), end_pockets())
    make_panel("wall2", pn.wall(0), FRAMES["front"](G.W2_BACK))
    make_panel("wall3", pn.wall(1), FRAMES["front"](G.W3_BACK))
    make_panel("side_right", pn.side(), FRAMES["right"](G.SIDE_IN), [side_pocket(y, n, False) for y, n in SIDE_TABS])
    make_panel("side_left", pn.side(), FRAMES["left"](G.SIDE_IN), [side_pocket(y, n, True) for y, n in SIDE_TABS], True)
    make_panel("arcade_low", pn.fascia(True), FRAMES["front"](G.BLOCK_Y + T))
    make_panel("arcade_high", pn.fascia(False), FRAMES["front"](G.STEP_Y + T))
    # stone: cut facets by hulling staggered rings
    n = 14
    a, b = GEM[0] - 0.12, GEM[1] - 0.12
    ring = lambda s, z, off: [(a * s * math.cos(2 * math.pi * (k + off) / n), b * s * math.sin(2 * math.pi * (k + off) / n), z) for k in range(n)]
    pts = ring(1, 0, 0) + ring(1, 1.7, 0) + ring(0.80, 3.5, 0.5) + ring(0.50, 4.7, 0)
    gem = M.hull_points(np.array(pts, np.float32))
    f = FRAMES["front"](G.FRONT_IN)
    f = f @ np.vstack([np.array([[1, 0, 0, 0], [0, 1, 0, GEM_Z], [0, 0, 1, T - 1.2]]), [0, 0, 0, 1]])
    put("stone", "stone", gem, f)


# ------------------------------------------------------------------ brush block + floor
CUP = dict(x=-35.3, a=P["large_opening_x_mm"] / 2 + OC / 2, b=P["large_opening_y_mm"] / 2 + OC / 2, wall=3.4, sleeve=1.2, sink=4.0)
FLANGE = 4.1
SMALL_R = P["small_opening_d_mm"] / 2 + OC / 2


def small_holes():
    """(x, y, top, width, depth) of every hole in the two installed blocks, rear one first."""
    return [(bl.CX + x, bl.CY[s] + y, bl.TOP[s], w, d) for s in ("rear", "front") for x, y, w, d in P["layouts"][P["blocks"][s]]]


def stack(items):
    """[(polygon, first layer, last layer)] -> solid; whole-number heights first, see slabs()."""
    return union([extrude(q, b - a, a) for q, a, b in items if b > a]).scale((1, 1, bl.LAYER))


def build_blocks():
    for step, layout in P["blocks"].items():
        holes = P["layouts"][layout]
        f = np.array([[1, 0, 0, bl.CX], [0, 1, 0, bl.CY[step]], [0, 0, 1, bl.TOP[step] - bl.N * bl.LAYER]], float)
        put(f"block_{step}_black", "black", stack(bl.black(holes)), f)
        put(f"block_{step}_pink", "pink", stack(bl.pink(holes)), f)


def cups():
    return [(G.Y_FRONT_ROW - 1.5, G.Z_LOW), (G.Y_REAR_ROW - 3.2, G.Z_HIGH)]


def rounded_prism(poly, z0, z1, r=1.3, n=7, flare=None):
    """Extrusion with a quarter-round top edge."""
    out = [extrude(poly, z1 - r - z0, z0)]
    for k in range(n):                       # equal-inset steps so that no two walls coincide
        ins0 = r * (k + 1) / n
        h0 = r * math.sqrt(max(0.0, 1 - (1 - k / n) ** 2 * 0 - ((k) / n) ** 2)) if k else r
        top = z1 - r + r * math.sqrt(max(0.0, 1 - (1 - ins0 / r) ** 2))
        out.append(extrude(poly.buffer(-ins0), top - (z1 - r) + 0.5, z1 - r - 0.5))
    return union(out)


def build_core():
    x1 = G.BLOCK_X1
    e = [ell(CUP["x"], y, CUP["a"] + CUP["wall"], CUP["b"] + CUP["wall"]) for y, _ in cups()]
    block = box(G.BLOCK_X0, G.BLOCK_Y, x1, G.REAR_Y)
    fill = box(CUP["x"] - 12, G.Y_FRONT_ROW + 3, G.BLOCK_X0 + 5, G.REAR_Y)
    soft = lambda s: s.buffer(-1.6, 24).buffer(3.6, 24).buffer(-2.0, 24)
    low = soft(unary_union([block, fill] + e))
    hi = soft(unary_union([box(G.BLOCK_X0, G.STEP_Y, x1, G.REAR_Y),
                           box(CUP["x"] - 12, G.Y_REAR_ROW, G.BLOCK_X0 + 5, G.REAR_Y), e[1]]))
    fx = G.SIDE_IN - 0.15
    floor = box(-fx, G.FRONT_IN + 0.15, fx, G.REAR_Y + 0.15)
    core = union([extrude(floor, 6.0, G.FB), rounded_prism(low, G.FT - 1, G.Z_LOW), rounded_prism(hi, G.FT - 1, G.Z_HIGH)])
    # moulded foot under the two cups
    foot = unary_union(e)
    core = core + union([extrude(foot.buffer(2.0 * (1 - math.sin(math.pi / 2 * k / 8))).intersection(floor.buffer(-0.2)), 0.3 * (k + 1), G.FT - 0.05)
                         for k in range(8)])
    # hooks and tabs
    add = []
    for sx in (-1, 1):
        for yc, nk in SIDE_TABS:
            d = extrude(dovetail(nk, 0, TAB), 6.0, G.FB)            # u across, depth along +y
            ang = -90 if sx > 0 else 90
            add.append(d.rotate((0, 0, ang)).translate((sx * fx, yc, 0)))
            add.append(cube(min(sx * fx, sx * (fx - 1)), yc - nk / 2, G.FB, max(sx * fx, sx * (fx - 1)), yc + nk / 2, G.FT))
    for u in END_TABS:
        add.append(cube(u - 7, G.FRONT_IN - TAB, G.FB, u + 7, G.FRONT_IN + 1, G.FT))
        add.append(cube(u - 7, G.BACK_IN - 1, G.FB, u + 7, G.BACK_IN + TAB, G.FT))
    core = core + union(add)
    cut = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            cut.append(extrude(Point(sx * G.XC, sy * G.YC).buffer(8.75, 48), 200, G.FB - 1))
    for yb in (G.W2_BACK, G.W3_BACK):
        w = P["wall_width_mm"] / 2 + 0.2
        cut.append(cube(-w, yb - T - 0.1, G.FT - P["wall_groove_mm"], w, yb + 0.1, G.FT + 1))
    a0, a1 = pn.FASCIA_X
    cut.append(cube(a0 - C, G.BLOCK_Y - 5, G.FT, a1 + C, G.BLOCK_Y + T + 0.08, G.Z_LOW + 5))
    cut.append(cube(a0 - C, G.STEP_Y - 1.5, G.Z_LOW, a1 + C, G.STEP_Y + T + 0.08, G.Z_HIGH + 5))
    dep = P["receptacle_depth_mm"] - 2.0
    for y, z in cups():
        cut.append(extrude(ell(CUP["x"], y, CUP["a"], CUP["b"]), dep + 5, z - dep))
        g = CUP["sleeve"] + P["oval_rim_clear_mm"]
        cut.append(extrude(ell(CUP["x"], y, CUP["a"] + g, CUP["b"] + g), 10, z - CUP["sink"] - 0.2))
    for step in ("front", "rear"):
        cut.append(stack(bl.pocket(step)).translate((bl.CX, bl.CY[step], bl.TOP[step] - bl.N * bl.LAYER)))
    core = core - union(cut)
    core = max(core.decompose(), key=lambda c: c.volume())
    parts["core_black"] = dict(col="black", asm=core, pr=core)


# ------------------------------------------------------------------ rims
def tie_up(rel, step=0.2, w=1.2):
    """The rims print upside down: give every tip that would start in mid-air a stalk to the material above."""
    for _ in range(12):
        shape = rel.outline().intersection(box(-16, -30, 16, 0.45))
        x0, y0, x1, y1 = shape.bounds
        above, fixed = None, False
        for v in np.arange(y1 - step / 2, y0, -step):
            row = shape.intersection(box(x0 - 1, v - 0.01, x1 + 1, v + 0.01))
            for g in (getattr(row, "geoms", [row]) if above is not None else []):
                if g.is_empty or g.buffer(0.15).intersects(above):
                    continue
                u = g.centroid.x                              # new island: climb to whatever is above it
                col = shape.intersection(box(u - 0.05, v + 0.3, u + 0.05, y1))
                top = col.bounds[1] if not col.is_empty else y1
                rel.add(o.stroke([(u, v - 0.5), (u, top + 0.5)], w), 1.1, 0.6)
                fixed = True
                break
            if fixed:
                break
            above = stranslate(row, 0, -step)
        if not fixed:
            return rel
    raise RuntimeError("valance still has floating tips")


def build_rims():
    a, b = CUP["a"], CUP["b"]
    base = ell(0, 0, a, b)
    hole = extrude(base, 30, -20)
    lay = [extrude(ell(0, 0, a + CUP["sleeve"], b + CUP["sleeve"]), CUP["sink"] + 0.5, -CUP["sink"])]
    for k in range(9):                                      # rolled rim built from equal layers
        z = 0.25 * k
        q = max(0.0, (z - 0.5) / 1.75)
        off = FLANGE - 0.3 * max(0, 1 - z / 0.5) - 1.5 * (1 - math.sqrt(max(0.0, 1 - q * q)))
        lay.append(extrude(ell(0, 0, a + off, b + off), 2.25 - z if k < 8 else 0.25, 0.0 + z if k else 0.0) if k == 0
                   else extrude(ell(0, 0, a + off, b + off), 0.27, z - 0.01))
    body = union([lay[0], extrude(ell(0, 0, a + FLANGE - 0.3, b + FLANGE - 0.3), 0.26, 0)] + lay[2:]) - hole
    body = body - union([extrude(ell(0, 0, a + 0.12 * k, b + 0.12 * k), 0.3, 2.0 - 0.13 * (4 - k)) for k in range(1, 5)])
    # valance: relief wrapped on the front of the cup
    A, B = a + CUP["wall"] + 0.2, b + CUP["wall"] + 0.2
    t = np.linspace(-math.pi, 0, 4001)
    ex, ey = A * np.cos(t), B * np.sin(t)
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(ex), np.diff(ey)))]); s -= s[2000]

    def wrap(v):
        tt = np.interp(v[:, 0], s, t)
        nx, ny = np.cos(tt) / A, np.sin(tt) / B
        L = np.hypot(nx, ny)
        return np.column_stack([A * np.cos(tt) + nx / L * v[:, 2], B * np.sin(tt) + ny / L * v[:, 2], v[:, 1]])
    val = tie_up(pn.valance().placed(0, 0, 0, 0.84))
    for it in range(len(val.items)):                       # 1.1 mm of carrier under the relief
        q, h, r, ov = val.items[it]
        val.items[it] = (q, h + 0.7, r, ov)
    val = relief_solid(val, box(-16, -30, 16, 0.45), (-17.4, -18, 17.4, 1.6), P["relief_step_mm"], wrap)
    cup = body + val
    cup = max(cup.decompose(), key=lambda c: c.volume())
    for i, (y, z) in enumerate(cups()):
        parts[f"rim_oval_{i + 1}_pink"] = dict(col="pink", asm=cup.translate((CUP["x"], y, z)), pr=cup.rotate((180, 0, 0)))


# ------------------------------------------------------------------ posts and finials
def smooth_profile(pts):
    from scipy.interpolate import PchipInterpolator
    z, r = np.array(pts, float).T
    return PchipInterpolator(z, r)


FRONT_POST_TOP = 66.0
PEG = 1.9          # printed peg of the joint coupon; the model itself uses steel dowels
DOWEL_L, DOWEL_IN = P["dowel_length_mm"], 6.0       # length; how far it goes into the topper
DZ = G.SIDE_TOP - 101.0          # the rear posts grow with the brush rows (drawn for a side top at 101)


def build_posts():
    foot = [(0, 6.0), (0.8, 6.7), (2.4, 6.7), (3.4, 5.7), (4.6, 5.1), (7.0, 5.1), (10.5, 6.1), (16, 7.8), (20.5, 8.35), (24.5, 8.2), (26.6, 7.5), (28, 8.35), (29.2, 8.35), (30, 7.9)]
    rear = smooth_profile(foot + [(31, 7.6), (33, 7.4), (62, 7.3), (63.2, 8.2), (64.8, 8.2), (66, 7.3), (90 + DZ, 7.3), (93 + DZ, 7.5), (96 + DZ, 8.35), (98.5 + DZ, 8.35), (99.5 + DZ, 7.8),
                                 (100.4 + DZ, 8.2), (101.4 + DZ, 8.2)])
    fr_low = smooth_profile(foot)
    fr_up = smooth_profile([(29, 4.35), (31.2, 4.35), (32.4, 4.0), (34, 3.85), (57, 3.8), (60, 3.95), (62.5, 4.35), (64.2, 4.35), (65, 4.0), (66, 4.3)])
    reed = lambda th, z: -0.85 * (1 - np.abs(np.cos(6 * th))) * np.clip((z - 8) / 4, 0, 1) * np.clip((26 - z) / 2.5, 0, 1)
    flute = lambda th, amt: amt * (np.abs(np.cos(4 * th)) - 0.62)
    for sx in (-1, 1):
        for sy in (-1, 1):
            nm = ("front" if sy < 0 else "rear") + ("_left" if sx < 0 else "_right")
            lean = lambda z: 1.55 * (1 - np.clip(z / 15, 0, 1)) ** 2 * (1 + 1.2 * np.clip(z / 15, 0, 1))
            cen = lambda z: (sx * lean(z), sy * lean(z))
            if sy > 0:
                zs = np.unique(np.concatenate([np.arange(0, 101.4 + DZ, 0.4), [101.4 + DZ]]))

                def rad(th, z):
                    k = np.clip((z - 31) / 3, 0, 1) * np.clip((94 + DZ - z) / 3, 0, 1) * np.clip(abs(z - 64) / 2 - 0.8, 0, 1)
                    return np.minimum(rear(z) + flute(th, 1.1) * k + reed(th, z), 8.35)
                post = loft(zs, rad, cen)
                top = 101.4 + DZ
            else:
                post = loft(np.arange(0, 30.01, 0.4), lambda th, z: fr_low(z) + reed(th, z), cen)
                zs = np.arange(29, 66.01, 0.4)

                def rad2(th, z):
                    k = np.clip((z - 33) / 2, 0, 1) * np.clip((60 - z) / 2, 0, 1)
                    return np.minimum(fr_up(z) + flute(th, 0.8) * k, 4.35)
                post = post + loft(zs, rad2, lambda z: (0, -1.0))
                top = float(zs[-1])
            # grooves, open at the top, closed at the tongue foot
            g0, g1 = 10.5 - 0.13, 140.0        # off the 0.4 loft grid: coplanar rings leak
            gx = sorted((sx * (1.0 - C), sx * (4.0 + C)))         # side panel
            r_in = G.R - G.TONGUE - 0.25                          # groove bottom, from the centre
            yy = sorted((-sy * r_in, -sy * 14))
            zcap = g1 if sy > 0 else 30.5
            post = post - cube(gx[0], yy[0], g0, gx[1], yy[1], zcap)
            # front/back panel lies between offsets 1..4 towards the back in both cases
            gy = (1.0 - C, 4.0 + C)
            xx = sorted((-sx * r_in, -sx * 14))
            post = post - cube(xx[0], gy[0], g0, xx[1], gy[1], zcap)
            oy = -1.0 if sy < 0 else 0.0
            deep = DOWEL_L - DOWEL_IN + 0.5             # steel dowel: long end in the post, short end in the topper
            post = post - M.cylinder(deep + 1, P["dowel_hole_post_mm"] / 2, -1, 48).translate((0, oy, top - deep))
            post = max(post.decompose(), key=lambda c: c.volume())
            parts[f"post_{nm}_black"] = dict(col="black", asm=post.translate((sx * G.XC, sy * G.YC, 0)), pr=post)
            fin = finial(8.3, 27.0) if sy > 0 else finial(4.8, 23.0)
            parts[f"finial_{nm}_pink"] = dict(col="pink", asm=fin.translate((sx * G.XC, sy * G.YC + oy, top)), pr=fin)


def finial(rb, h):
    """Eight-sided spire: moulded collar, bud, neck, crocket ring, spike."""
    waist = max(rb * 0.56, P["dowel_hole_topper_mm"] / 2 + 1.35)       # stays thick enough round the dowel
    r = smooth_profile([(0, rb * 0.93), (0.05 * h, rb), (0.10 * h, rb * 0.97), (0.17 * h, max(rb * 0.60, waist)), (0.22 * h, waist),
                        (0.34 * h, rb * 0.90), (0.40 * h, rb * 0.93), (0.52 * h, rb * 0.62), (0.57 * h, rb * 0.42), (0.60 * h, rb * 0.42),
                        (0.655 * h, rb * 0.60), (0.69 * h, rb * 0.58), (0.75 * h, rb * 0.34), (0.90 * h, rb * 0.16), (h, 0.5)])

    def rad(th, z):
        rr = float(r(z))
        octo = math.cos(math.pi / 8) / np.cos((th % (math.pi / 4)) - math.pi / 8)
        k = np.clip((z / h - 0.12) / 0.05, 0, 1)
        return rr * (1 - k + k * octo)
    s = loft(np.linspace(0, h, 110), rad, n=96)
    return s - M.cylinder(DOWEL_IN + 0.1, P["dowel_hole_topper_mm"] / 2, -1, 48).translate((0, 0, -0.1))


# ------------------------------------------------------------------ checks
def check():
    ok, rows = True, []

    def row(name, val, good):
        nonlocal ok
        ok &= bool(good)
        rows.append(dict(check=name, value=val, ok=bool(good)))
        print(f"  [{'OK' if good else 'X'}] {name}: {val}")
    whole = union([p["asm"] for p in parts.values()])
    bb = whole.bounding_box()
    size = [round(bb[i + 3] - bb[i], 2) for i in range(3)]
    row("overall W x D x H", size, size[0] <= P["overall_width_mm"] + 0.01 and size[1] <= P["overall_depth_mm"] + 0.01)
    names = list(parts)
    worst = []
    boxes = {k: p["asm"].bounding_box() for k, p in parts.items()}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            p, q = boxes[a], boxes[b]
            if any(p[k] > q[k + 3] or q[k] > p[k + 3] for k in range(3)):
                continue
            v = (parts[a]["asm"] ^ parts[b]["asm"]).volume()
            if v > 0.02:
                worst.append((a, b, round(v, 2)))
    row("part collisions", worst or "none", not worst)
    hit = lambda s: round((whole ^ s).volume(), 3)
    a, b = P["large_opening_x_mm"] / 2, P["large_opening_y_mm"] / 2
    d = P["receptacle_depth_mm"]
    for i, (y, z) in enumerate(cups()):
        g = extrude(ell(CUP["x"], y, a, b), d + 40, z + 2 - d + 0.02)
        row(f"oval {i + 1}: {2 * a:g} x {2 * b:g} gauge, {d:g} deep", hit(g), hit(g) < 0.02)
    for name, holes in P["layouts"].items():
        bad = bl.problems(holes)
        row(f"layout {name}: {len(holes)} holes", "; ".join(bad) or "fits either step", not bad)
    for i, (x, y, z, w, h) in enumerate(small_holes()):
        g = extrude(ell(x, y, w / 2, h / 2), d + 40, z + 2 - d + 0.02)
        row(f"hole {i + 1}: {w:g} x {h:g} gauge, {d:g} deep", hit(g), hit(g) < 0.02)
    s = P["slot_clear_mm"]
    for i, y0 in enumerate((G.FRONT_IN, G.W2_BACK, G.W3_BACK)):
        g = cube(-150, y0 + 0.05, G.FT + 0.02, 150, y0 + 0.05 + s, G.FT + 200)
        row(f"slot {i + 1}: {s:g} mm slab, 300 wide, open top and both ends", hit(g), hit(g) < 0.02)
    row("wall height / width", [G.WALL_TOP - G.FT, P["wall_width_mm"]], G.WALL_TOP - G.FT == P["wall_height_mm"])
    row("brush lift", P["brush_lift_mm"], 0 <= P["brush_lift_mm"] <= 20)          # tested range
    row("rear row rise", G.Z_HIGH - G.Z_LOW, 15 <= G.Z_HIGH - G.Z_LOW <= 30)      # tested range
    (OUT / "checks.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    return ok


def main():
    ASM.mkdir(parents=True, exist_ok=True)
    for f in list(OUT.glob("*.stl")) + list(ASM.glob("*.ply")):
        f.unlink()
    for fn in (build_panels, build_core, build_blocks, build_rims, build_posts):
        fn()
        print("built", fn.__name__, flush=True)
    vol = {}
    for k, p in parts.items():
        t = to_tri(p["asm"]); t.export(ASM / f"{p['col']}__{k}.ply")
        q = p["pr"]
        bb = q.bounding_box()
        q = q.translate((0, 0, -bb[2]) if not k.endswith("_pink") or "rim" in k or "finial" in k else (0, 0, 0))
        stem, qty = COPIES.get(k, (k, 1))
        if qty:
            to_tri(solid(q)).export(OUT / f"{stem}.stl")
        vol[p["col"]] = vol.get(p["col"], 0) + p["asm"].volume() / 1000
    # one-swap panels: black and pink fused, change filament at z = panel thickness
    PRT.mkdir(exist_ok=True)
    for f in PRT.glob("*.stl"):
        f.unlink()
    for k in [k[:-6] for k in parts if k.endswith("_black") and f"{k[:-6]}_pink" in parts and not k.startswith("block")]:
        to_tri(solid(parts[f"{k}_black"]["pr"] + parts[f"{k}_pink"]["pr"])).export(PRT / f"{k}.stl")
    for name, holes in P["layouts"].items():               # every layout, also the ones not installed
        to_tri(solid(stack(bl.black(holes) + bl.pink(holes)))).export(PRT / f"block_{name}.stl")
    print("solid volume cm3:", {k: round(v, 1) for k, v in vol.items()}, "parts:", len(parts))
    if not check():
        print("[X] dimension check failed")
        sys.exit(1)


if __name__ == "__main__":
    main()
