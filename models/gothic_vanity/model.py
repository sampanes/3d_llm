"""Gothic vanity: brush + palette organizer, built like furniture.

Every ornamented face is a flat panel printed face up (black, then ONE swap to pink at 3 mm).
The body is one piece with its four corner posts.  Panels slide down into the posts' grooves and over
dovetail rails; toppers and candlesticks twist on over nubs on the panels and lock them.  No glue, no loose fits.  Writes print-oriented STLs to output/ and assembled PLYs to output/asm/.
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
COPIES = {"liner_1_black": ("liner_x2_black", 2), "liner_2_black": ("", 0),
          "trim_front_pink": ("trim_frame_x2_pink", 2), "trim_wall2_pink": ("", 0),
          "rim_oval_1_pink": ("rim_oval_x2_pink", 2), "rim_oval_2_pink": ("", 0),
          "finial_rear_left_pink": ("finial_rear_x2_pink", 2), "finial_rear_right_pink": ("", 0),
          "candle_left_black": ("candle_x2_black", 2), "candle_right_black": ("", 0), "candle_left_pink": ("candle_x2_pink", 2), "candle_right_pink": ("", 0)}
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
SIDE_TABS = [-40.0, -8.0, 28.0]                      # y of the dovetail rails on the sides of the body
END_TABS = [-26.0, 26.0]                             # x of those on its front and back
NECK, TAB = 8.0, 1.8
RAIL = (G.FB + 0.3, G.FT - 2.5)                      # leaves 2.3 of panel above the slot
LEAD = 1.5                                           # the rail's top narrows over this height and steers the panel in


def dovetail(neck, grow, depth):
    return Polygon([(-neck / 2 - grow, 0), (neck / 2 + grow, 0), (neck / 2 + grow + depth * 0.7, depth), (-neck / 2 - grow - depth * 0.7, depth)])


def rail():
    """Vertical dovetail rail, u across, +y out of the body; tapered at the bottom so it prints without support."""
    z0, z1 = RAIL
    pts = [(sx * (NECK / 2 + 0.7 * y), y, z) for sx in (-1, 1) for y in (-0.5, TAB) for z in (z0 + (TAB if y > 0 else -0.3), z1)]
    top = [(x * (0.8 if y > 0 else 1), y * (0.45 if y > 0 else 1), z) for x, y, z in pts if z == z1]
    pts = [(x, y, z if z != z1 else z1 - LEAD) for x, y, z in pts]
    return M.hull_points(np.array(pts + top, np.float32))


def rail_slot(u):
    """Slot for a rail in the back of a panel, open at the panel's lower edge: the panel slides down over it."""
    w, h = TAB + 0.213, NECK / 2 + 0.12          # off the layer grid: coplanar faces leave slivers
    prof = Polygon([(-h + 0.35, -0.5), (h - 0.35, -0.5), (h + 0.7 * w, w), (-h - 0.7 * w, w)])
    s = extrude(prof, RAIL[1] + 0.15 + 5).transform(np.array([[1, 0, 0, u], [0, 0, 1, -5.0], [0, 1, 0, 0]], float))
    return s


FOOT_X = (-P["wall_width_mm"] / 2, G.SIDE_IN - 0.3)     # the foot of the palette wall runs to the right side panel, which shuts it in
FLARE, FOOT_Z = 2.0, G.FT - P["wall_groove_mm"] - 0.8


def foot_top(w):
    """Upper edge of the foot at height w over the bed: the neck up to the panel's face, then a 45 degree flare."""
    return G.FT - 0.1 if w < T else FOOT_Z + 2.8 - (w - T)


def with_foot(flat):
    """Layers of the palette wall plus its foot, all below the floor; it slides sideways into a dovetail channel."""
    layers, out = dict((k, q) for q, k in flat), []
    for k in range(round((T + FLARE) / tr.LAYER)):
        f = box(FOOT_X[0], FOOT_Z, FOOT_X[1], foot_top((k + 0.5) * tr.LAYER))
        out.append((tr._clean(layers[k].union(f)) if k in layers else f, k))
    return out


def foot_channel(c=0.12):
    """The room for the foot, in the panel's frame, open to the right."""
    x0, x1 = FOOT_X[0] - 0.2, FOOT_X[1] + 5
    prof = Polygon([(FOOT_Z - c, -c), (G.FT + 1, -c), (G.FT + 1, T + c), (foot_top(T) + 1.4 * c, T + c), (foot_top(T + FLARE) + 1.4 * c, T + FLARE + c), (FOOT_Z - c, T + FLARE + c)])
    return extrude(prof, x1 - x0).transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]], float))


BEVEL = 1.4


def bevelled(outline, grow=0.0, up=0.0):
    """Arcade panel in its print frame: side edges flare to the back (dovetail, slides down into the body), top edge
    slopes back under the nose of the brush block's lid.  grow/up: the space it takes in the body."""
    x0, z0, x1, z1 = outline.bounds
    out, n = [], round((T + (0.0 if not grow else 0.2)) / tr.LAYER)
    for k in range(n):
        w = (k + 0.5) * tr.LAYER
        e = BEVEL * min(1.0, max(0.0, (2.4 - w) / BEVEL)) + grow
        top = z1 - 2.0 - max(0.0, T - w) if not up else z1 + up
        out.append((box(x0 - e, z0 - (0 if not grow else 0.0), x1 + e, top), k))
    return slabs(out)


# twist lock: a stud with two lugs on a post, the matching hole in the cap; angles in the assembled position
STUD = dict(neck=2.6, lug=3.9, lift=2.6, top=6.0, half=30.3, at=45.0)


def sector(r0, r1, a0, a1):
    a = np.radians(np.linspace(a0, a1, max(3, int(abs(a1 - a0) / 3))))
    return Polygon(np.vstack([np.column_stack([r1 * np.cos(a), r1 * np.sin(a)]), np.column_stack([r0 * np.cos(a), r0 * np.sin(a)])[::-1]]))


def ring_solid(pts, n=96):
    """Body of revolution from (r, z) pairs."""
    return M.revolve(m3.CrossSection([np.array(pts, float)], m3.FillRule.NonZero), n)


def stud():
    s = STUD
    rise = s["lug"] - s["neck"]
    core = ring_solid([(0, -0.5), (s["neck"], -0.5), (s["neck"], s["top"] - 0.4), (s["neck"] - 0.4, s["top"]), (0, s["top"])])
    lug = ring_solid([(0, s["lift"] - 0.1), (s["neck"] - 0.1, s["lift"] - 0.1), (s["lug"], s["lift"] + rise), (s["lug"], s["top"] - 0.55), (s["lug"] - 0.5, s["top"] - 0.05), (0, s["top"] - 0.05)])
    keep = union([extrude(sector(0, 9, s["at"] + d - s["half"], s["at"] + d + s["half"]), 20, -2) for d in (0, 180)])
    return core + (lug ^ keep)


def stud_hole(nub_depth=pn.NUB + 0.15):
    """What a cap loses: way in for the lugs a quarter turn before home, room to turn, a stop, a click, a ring for the nubs."""
    s, c = STUD, 0.15
    rise, r = s["lug"] - s["neck"], s["lug"] + c
    bore = ring_solid([(0, -1), (s["neck"] + c, -1), (s["neck"] + c, s["top"] - 1), (0, s["top"] - 1)])
    way = union([extrude(sector(0, 4.2, s["at"] + 90 + d - s["half"] - 4, s["at"] + 90 + d + s["half"] + 4), s["top"] + 0.7, -1) for d in (0, 180)])
    way = way ^ M.cylinder(30, r - 0.03, -1, 96).translate((0, 0, -5))
    low = s["lift"] - 0.08
    room = ring_solid([(0, low), (s["neck"] + 0.05, low), (r, low + r - s["neck"] - 0.05), (r, s["top"] + c), (0, s["top"] + c + r)])
    stop = union([extrude(sector(s["neck"] + c, 9, s["at"] + d - s["half"] - 17, s["at"] + d - s["half"] - 4), 20, -2) for d in (0, 180)])
    click = union([M.cylinder(12, 0.6, -1, 24).translate(((s["lug"] + 0.42) * math.cos(math.radians(q)), (s["lug"] + 0.42) * math.sin(math.radians(q)), 0))
                   for q in (s["at"] + s["half"] + 9, s["at"] + s["half"] + 189)])
    room = room - stop - click
    nubs = extrude(Point(0, 0).buffer(7.5, 48).difference(Point(0, 0).buffer(4.15, 48)), nub_depth + 1, -1)
    return bore + way + room + nubs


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
    nubs, limit = pn.strip_ends(key)
    if nubs:                                             # nubs under the toppers; inside the posts' grooves the strip is as thin as the panel
        ext = pn.box(-G.HX if key == "back" else -99, 0, G.HX if key == "back" else G.HY, 199)
        s = [(tr._clean((q.union(nubs)).intersection(ext) if k < round(T / tr.LAYER) else q.intersection(limit)), k) for q, k in s]
    tabs = pn.trim_tabs(key)
    return tr.with_tabs(s, body, tabs, 0.0), tr.with_tabs(s, body, tabs)


def make_panel(name, design, frame, pockets=(), mirror=False):
    outline, rel, clip = design
    key = "side" if name.startswith("side") else "wall" if name.startswith("wall") else name
    flip = (lambda m: m.mirror((1, 0, 0))) if mirror else (lambda m: m)
    edge = pn.trimmed(key)
    if edge:
        tabs = pn.trim_tabs(key)
        flat = tr.with_sockets(tr.panel_slabs(outline.simplify(0.01), *edge[:2], T, edge[2], pn.leg_zone() if edge[2] else pn.Polygon(), C), tabs, P["trim_tab_clear_mm"])
        nubs = pn.strip_ends(key)[0]
        if nubs:                                             # there the nubs belong to the pink strip
            top = nubs.buffer(1).intersection(pn.box(-99, G.SIDE_TOP - 0.3, 99, 199))
            flat = [(tr._clean(q.difference(top)), k) for q, k in flat]
        black = flip(slabs(with_foot(flat) if key == "wall" else flat))
        fitted, printed = trim_shapes(key)
        put(f"trim_{name}_pink", "pink", flip(slabs(fitted)), frame)
        parts[f"trim_{name}_pink"]["pr"] = flip(slabs(printed))
    else:
        black = extrude(outline.simplify(0.01), T)
    if key.startswith("arcade"):
        black = bevelled(outline)
    for q in pockets:
        black = black - q
    for q in tongue_pads(key):
        black = black + flip(extrude(q, PAD + 0.5, T - 0.5))
    pink = flip(CARVED[key].translate((0, 0, T)))
    put(f"{name}_black", "black", black, frame)
    put(f"{name}_pink", "pink", pink, frame)


def build_panels():
    with ProcessPoolExecutor(4) as ex:
        for key, v, f in ex.map(carve, ("back", "side", "front", "wall", "arcade_low", "arcade_high")):
            CARVED[key] = from_mesh(v, f)

    def end_pockets():
        return [rail_slot(u) for u in END_TABS]
    make_panel("front", pn.front(), FRAMES["front"](G.FRONT_IN), end_pockets())
    make_panel("back", pn.back(), FRAMES["back"](G.BACK_IN), end_pockets())
    make_panel("wall2", pn.wall(0), FRAMES["front"](G.W2_BACK))
    make_panel("side_right", pn.side(), FRAMES["right"](G.SIDE_IN), [rail_slot(y) for y in SIDE_TABS])
    make_panel("side_left", pn.side(), FRAMES["left"](G.SIDE_IN), [rail_slot(-y) for y in SIDE_TABS], True)
    make_panel("arcade_low", pn.fascia(True), FRAMES["front"](G.BLOCK_Y + T))
    make_panel("arcade_high", pn.fascia(False), FRAMES["front"](G.STEP_Y + T))
    # the stone on the front: cut facets, printed with the pink so that nothing can fall out
    n = 14
    a, b = GEM[0] - 0.12, GEM[1] - 0.12
    ring = lambda s, z, off: [(a * s * math.cos(2 * math.pi * (k + off) / n), b * s * math.sin(2 * math.pi * (k + off) / n) + GEM_Z, T + z) for k in range(n)]
    gem = M.hull_points(np.array(ring(1, 0, 0) + ring(1, 0.8, 0) + ring(0.80, 2.4, 0.5) + ring(0.50, 3.4, 0), np.float32))
    p = parts["front_pink"]
    p["pr"] = p["pr"] + gem
    p["asm"] = p["asm"] + gem.transform(FRAMES["front"](G.FRONT_IN))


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
    # 45 degree brackets tie the feet to the raised floor
    knees = union([M.cylinder(G.FB - 7 + 0.5, 7.0, G.FB - 7 + 7.5, 96).translate((sx * G.XC, sy * G.YC, 7.0)) for sx in (-1, 1) for sy in (-1, 1)])
    core = union([extrude(floor, G.FT - G.FB, G.FB), knees ^ extrude(floor, G.FT), rounded_prism(low, G.FT - 1, G.Z_LOW), rounded_prism(hi, G.FT - 1, G.Z_HIGH)])
    # moulded foot under the two cups
    foot = unary_union(e)
    core = core + union([extrude(foot.buffer(2.0 * (1 - math.sin(math.pi / 2 * k / 8))).intersection(floor.buffer(-0.2)), 0.3 * (k + 1), G.FT - 0.05)
                         for k in range(8)])
    # dovetail rails for the panels, corner posts
    add = [rail().rotate((0, 0, -90 if sx > 0 else 90)).translate((sx * fx, y, 0)) for sx in (-1, 1) for y in SIDE_TABS]
    add += [rail().rotate((0, 0, 180)).translate((u, G.FRONT_IN + 0.15, 0)) for u in END_TABS]
    add += [rail().translate((u, G.REAR_Y + 0.15, 0)) for u in END_TABS]
    cut = [extrude(Point(sx * G.XC, -G.YC).buffer(8.6, 48), 200, pn.FRONT_CUT - 0.05) for sx in (-1, 1)]
    core = core + union(add) - union(cut)
    cut = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            solid_post, grooves = post(sx, sy)
            core = core + solid_post
            cut.append(grooves)
    cut.append(foot_channel().transform(FRAMES["front"](G.W2_BACK)))
    for low, y in ((True, G.BLOCK_Y), (False, G.STEP_Y)):
        cut.append(bevelled(pn.fascia(low)[0], 0.22, 20.0 if not low else 4.0).transform(FRAMES["front"](y + T + 0.08)))
    dep = P["receptacle_depth_mm"] - 2.0
    for y, z in cups():
        g, low = CUP["sleeve"] + P["oval_rim_clear_mm"], z - dep - LINER_FLOOR - 0.05
        cut.append(extrude(ell(CUP["x"], y, CUP["a"] + g, CUP["b"] + g), dep + 20, low))       # socket for a drop-in tube ...
        cut.append(extrude(ell(CUP["x"], y, CUP["a"], CUP["b"]), low - G.FB + 2, G.FB - 1))     # ... on a ledge, open to the ground
        for s in (-1, 1):                                   # the rim's spring clips and the notch they click into
            cut.append(clip(s, 0.12).translate((CUP["x"], y, z)))
    for step in ("front", "rear"):
        low = bl.TOP[step] - bl.N * bl.LAYER                # open below too: a ledge carries the block, a finger pushes it out
        cut.append(extrude(bl.lid(bl.LIP).buffer(-3.0), low - G.FB + 2, G.FB - 1).translate((bl.CX, bl.CY[step], 0)))
        cut.append(stack(bl.pocket(step)).translate((bl.CX, bl.CY[step], bl.TOP[step] - bl.N * bl.LAYER)))
    core = core - union(cut)
    core = max(core.decompose(), key=lambda c: c.volume())
    parts["core_black"] = dict(col="black", asm=core, pr=core)


# ------------------------------------------------------------------ rims
CLIP = 10.5                     # length of the spring clips under an oval rim


LINER_FLOOR = 1.2


def liner(through=False):
    """Drop-in tube for a big socket, z = 0 at the top of the cup: stands on the ledge, the rim's clips keep it down.
    Its bore lines up with the rim's.  `through`: no floor, a very tall brush stands on the table."""
    dep, a, b, t = P["receptacle_depth_mm"] - 2.0, CUP["a"], CUP["b"], CUP["sleeve"]
    top = -CLIP - 0.3
    s = extrude(ell(0, 0, a + t, b + t), top + dep + LINER_FLOOR, -dep - LINER_FLOOR)
    return s - extrude(ell(0, 0, a, b), 99, -dep - (5 if through else 0))


def clip(s, grow=0.0):
    """Spring clip at one end of the oval rim (s = -1/1): the sleeve runs on down there and carries a 0.5 mm bead."""
    a, b, t, g = CUP["a"], CUP["b"], CUP["sleeve"], grow
    zone = lambda h: box(min(s * 5, s * 40), -h - 2 * g, max(s * 5, s * 40), h + 2 * g)
    inner = -0.5 if g else 0.02
    ring = lambda off, h=3.4: ell(0, 0, a + off, b + off).difference(ell(0, 0, a + inner, b + inner)).intersection(zone(h))
    out = [extrude(ring(t + g, 3.5), CLIP + 2 * g + (0.1 if not g else 1), -CLIP - 2 * g)]
    for k in range(10):
        out.append(extrude(ring(t + g + 0.5 * (1 - abs(k - 4.5) / 5)), 0.2 + (0.12 if g else 0), -CLIP + 0.3 + 0.2 * k - g / 2))
    return union(out)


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
    cup = body + val + clip(-1) + clip(1)
    cup = max(cup.decompose(), key=lambda c: c.volume())
    for i, (y, z) in enumerate(cups()):
        parts[f"liner_{i + 1}_black"] = dict(col="black", asm=liner().translate((CUP["x"], y, z)), pr=liner())
        parts[f"rim_oval_{i + 1}_pink"] = dict(col="pink", asm=cup.translate((CUP["x"], y, z)), pr=cup.rotate((180, 0, 0)))


# ------------------------------------------------------------------ posts and finials
def smooth_profile(pts):
    from scipy.interpolate import PchipInterpolator
    z, r = np.array(pts, float).T
    return PchipInterpolator(z, r)


FRONT_POST_TOP = 71.2          # black part of a candlestick is 49.2 long: same colour change as the brush blocks, one plate
DZ = G.SIDE_TOP - 101.0          # the rear posts grow with the brush rows (drawn for a side top at 101)


FOOT = [(0, 6.0), (0.8, 6.7), (2.4, 6.7), (3.4, 5.7), (4.6, 5.1), (7.0, 5.1), (10.5, 6.1), (16, 7.8), (20.5, 8.35), (24.5, 8.2), (26.6, 7.6), (28, 8.35), (29.2, 8.35), (30, 7.9)]
POST_TOP = G.SIDE_TOP + 0.4


def reed(th, z):
    return -0.85 * (1 - np.abs(np.cos(6 * th))) * np.clip((z - 8) / 4, 0, 1) * np.clip((20 - z) / 2.5, 0, 1)


def flute(th, amt):
    return amt * (np.abs(np.cos(4 * th)) - 0.62)


PAD = tr.LAYER                                       # one print layer on the front of a panel's tongue, near its top


def roomy(sx, r_in, z0, top):
    """The rear posts' grooves are about 90 long, and drag adds up over the length: above the snug bottom they are
    wide, with a small round relief in both deep corners.  The PAD on the panel fills the wide part at the top, so
    the panel runs free and both ends get snug together over the last bit."""
    w, out = P["long_groove_clear_mm"], []
    lo, hi = 1.0 - w, 4.0 + C + PAD                          # behind the panel; in front of it, pad included
    for turn in (False, True):                               # side panel's groove; back panel's groove
        def bar(a, b, za, zb):
            c = cube(-8.5, a, za, -r_in, b, zb)              # runs along -x; mirrored into place below
            return c.transform(np.array([[0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 1, 0]], float)) if turn else c
        g = M.hull(bar(1.0 - C, 4.0 + C, z0, z0 + 0.01) + bar(lo, hi, z0 + 2, z0 + 2.01)) + bar(lo, hi, z0 + 2, top + 0.01)
        for v, r in ((1.0 - C, 0.4), (4.0 + C, 0.2)):        # the snug part too; the reeds leave little wall in front
            p = (v, -r_in) if turn else (-r_in, v)
            g = g + M.cylinder(z0 + 3 - 10.5, r, r, 24).translate((*p, 10.5))
        for v in (lo, hi):
            p = (v, -r_in) if turn else (-r_in, v)
            g = g + M.cylinder(top + 0.01 - z0 - 2, 0.4, 0.4, 24).translate((*p, z0 + 2))
        out.append(g)
    g = out[0] + out[1]
    return g if sx > 0 else g.mirror((1, 0, 0))


def tongue_pads(key):
    """Where the tongues in the rear posts are one layer thicker (hidden inside the post, below the pink strip)."""
    ends = [(s, G.HX) for s in (-1, 1)] if key == "back" else [(1, G.HY)] if key == "side" else []
    z1 = G.SIDE_TOP - 3.0 if key == "back" else G.Z_HIGH - 4.0      # the right post is cut away for the block's lid above that
    z0 = z1 - P["groove_snug_mm"] + 1
    return [Polygon([(s * (h - 0.1), z0), (s * (h - 0.1), z1), (s * (h - 1.8), z1), (s * (h - 1.8), z0 + 1.7)]) for s, h in ends]


def post(sx, sy):
    """(corner post with its stud, grooves for the two panels): part of the body.  The front ones end under the floor's
    level, there a candlestick twists on; the rear ones run up to the toppers."""
    lean = lambda z: 1.55 * (1 - np.clip(z / 15, 0, 1)) ** 2 * (1 + 1.2 * np.clip(z / 15, 0, 1))
    top = POST_TOP if sy > 0 else pn.FRONT_CUT
    prof = smooth_profile(FOOT + [(31, 7.6), (33, 7.4), (62, 7.3), (63.2, 8.2), (64.8, 8.2), (66, 7.3), (90 + DZ, 7.3), (93 + DZ, 7.5), (96 + DZ, 8.35), (98.5 + DZ, 8.35),
                                  (99.5 + DZ, 7.8), (100.4 + DZ, 8.2), (101.4 + DZ, 8.2)])

    def rad(th, z):
        k = np.clip((z - 31) / 3, 0, 1) * np.clip((94 + DZ - z) / 3, 0, 1) * np.clip(abs(z - 64) / 2 - 0.8, 0, 1)
        return np.minimum(prof(z) + flute(th, 1.1) * k + reed(th, z), 8.35)
    s = loft(np.unique(np.concatenate([[0.0], np.arange(0.17, top - 0.05, 0.4), [top]])), rad, lambda z: (sx * lean(z), sy * lean(z)))
    r_in, g0 = G.R - G.TONGUE - 0.25, 10.5 - 0.13                          # groove bottom, from the centre; closed at the foot
    gx, gy = sorted((sx * (1.0 - C), sx * (4.0 + C))), (1.0 - C, 4.0 + C)  # side panel; front/back panel
    yy, xx = sorted((-sy * r_in, -sy * 14)), sorted((-sx * r_in, -sx * 14))
    cuts = cube(gx[0], yy[0], g0, gx[1], yy[1], top + 40) + cube(xx[0], gy[0], g0, xx[1], gy[1], top + 40)
    cuts = cuts + cube(gx[0] - 0.4, yy[0], top - 0.8, gx[1] + 0.4, yy[1], top + 1) + cube(xx[0], gy[0] - 0.4, top - 0.8, xx[1], gy[1] + 0.4, top + 1)   # lead-in
    if sy > 0:
        cuts = cuts + roomy(sx, r_in, g0 + P["groove_snug_mm"], top)
    at = (sx * G.XC, sy * G.YC, 0)
    return (s + stud().translate((0, 0, top))).translate(at), cuts.translate(at)


def build_caps():
    """Rear toppers, and the front candlesticks (black, pink tip after one swap): all twist on and lock the panels."""
    z0, t = pn.FRONT_CUT, FRONT_POST_TOP
    base = smooth_profile([(z - z0, r) for z, r in [(z0, 8.3)] + FOOT[-5:]])
    up = smooth_profile([(29, 4.35), (31.2, 4.35), (32.4, 4.0), (34, 3.85), (t - 9, 3.8), (t - 6, 3.95), (t - 3.5, 4.35), (t - 1.8, 4.35), (t - 1, 4.0), (t, 4.3)])

    def rad2(th, z):
        k = np.clip((z - 33) / 2, 0, 1) * np.clip((t - 6 - z) / 2, 0, 1)
        return np.minimum(up(z) + flute(th, 0.8) * k, 4.35)
    low = loft(np.linspace(0, 8.0, 41), lambda th, z: np.minimum(base(z) + 0 * th, 8.35))
    stick = low + loft(np.linspace(29, t, 107), rad2, lambda z: (0, -1.0)).translate((0, 0, -z0))
    stick = stick - stud_hole()
    tip = finial(4.8, 17.8, False).translate((0, -1.0, t - z0))      # total height stays 67
    cap = finial(8.3, 27.0)
    for sx in (-1, 1):
        nm, at = "left" if sx < 0 else "right", (sx * G.XC, -G.YC, z0)
        parts[f"candle_{nm}_black"] = dict(col="black", asm=stick.translate(at), pr=stick)
        parts[f"candle_{nm}_pink"] = dict(col="pink", asm=tip.translate(at), pr=tip)
        parts[f"finial_rear_{nm}_pink"] = dict(col="pink", asm=cap.translate((sx * G.XC, G.YC, POST_TOP)), pr=cap)


def finial(rb, h, hole=True):
    """Eight-sided spire: moulded collar, bud, neck, crocket ring, spike."""
    r = smooth_profile([(0, rb), (0.05 * h, rb), (0.10 * h, rb * 0.97), (0.17 * h, rb * 0.84), (0.22 * h, rb * 0.78),
                        (0.34 * h, rb * 0.90), (0.40 * h, rb * 0.93), (0.52 * h, rb * 0.62), (0.57 * h, rb * 0.42), (0.60 * h, rb * 0.42),
                        (0.655 * h, rb * 0.60), (0.69 * h, rb * 0.58), (0.75 * h, rb * 0.34), (0.90 * h, rb * 0.16), (h, 0.5)])

    def rad(th, z):
        rr = float(r(z))
        octo = math.cos(math.pi / 8) / np.cos((th % (math.pi / 4)) - math.pi / 8)
        k = np.clip((z / h - 0.12) / 0.05, 0, 1)
        return rr * (1 - k + k * octo)
    s = loft(np.linspace(0, h, 110), rad, n=96)
    return s - stud_hole() if hole else s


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
    for i, y0 in enumerate((G.FRONT_IN, G.W2_BACK)):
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
    for fn in (build_panels, build_core, build_blocks, build_rims, build_caps):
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
    to_tri(solid(liner(True).translate((0, 0, P["receptacle_depth_mm"] - 2.0 + LINER_FLOOR)))).export(PRT / "liner_through.stl")
    for name, holes in P["layouts"].items():               # every layout, also the ones not installed
        to_tri(solid(stack(bl.black(holes) + bl.pink(holes)))).export(PRT / f"block_{name}.stl")
    print("solid volume cm3:", {k: round(v, 1) for k, v in vol.items()}, "parts:", len(parts))
    if not check():
        print("[X] dimension check failed")
        sys.exit(1)


if __name__ == "__main__":
    main()
