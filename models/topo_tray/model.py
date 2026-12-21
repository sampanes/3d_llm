"""Topographic tray from real elevation data: black two-piece shell + gold terraced insert with
brown contour lines and a dashed drainage line.

The tray is wider than the P1S bed, so:
- shell: cut straight at x = shell_cut (picked to stay clear of the insert seam), one
  filament-dowel hole per long wall, glued.
- insert: terraces from a stylized elevation field (histogram-mixed so lines spread evenly),
  cut in two along one contour line that crosses the tray, so the joint sits at the foot of a
  brown riser and reads as a line. Each terrace k >= 1 carries a brown band (line_w wide) on its
  edge, band_depth_steps steps deep. Dashes along the lowest path through a valley sit on the
  local terrace top, the same layers as the bands (no extra colour swaps).

Frames: tray centred on the XY origin, shell bottom at z = 0, north = +y. Insert parts are written
in their own frame with the insert bottom at z = 0.
"""

import json
import math
import sys
from pathlib import Path

MODEL_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = MODEL_DIR.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import manifold3d as mf  # noqa: E402
import numpy as np  # noqa: E402
import trimesh  # noqa: E402
from scipy.ndimage import gaussian_filter, map_coordinates  # noqa: E402
from shapely.geometry import LineString, MultiLineString, MultiPolygon, Point, Polygon, box  # noqa: E402
from shapely.ops import linemerge, split, substring, unary_union  # noqa: E402
from skimage.graph import route_through_array  # noqa: E402
from skimage.measure import find_contours  # noqa: E402

P = json.loads((MODEL_DIR / "params.json").read_text())
OUT = MODEL_DIR / "output"
OUT.mkdir(exist_ok=True)

W, D, R = P["tray_x_mm"], P["tray_y_mm"], P["corner_r_mm"]
WALL, FLOOR, DEPTH = P["wall_mm"], P["floor_mm"], P["depth_mm"]
BASE, STEP, NLEV = P["insert_base_mm"], P["step_mm"], P["levels"]
BDEP = P["band_depth_steps"]
LINE_W = P["line_w_mm"]
H_TOT = FLOOR + BASE + DEPTH          # lowest terrace top + depth = rim top
BIG = 1000.0
TOP_Z = BASE + NLEV * STEP


# ---------------------------------------------------------------- 2D / 3D helpers
def rrect(w, d, r):
    return box(-w / 2 + r, -d / 2 + r, w / 2 - r, d / 2 - r).buffer(r, quad_segs=32)


def polys(g):
    if g is None or g.is_empty:
        return []
    if isinstance(g, Polygon):
        return [g]
    return [p for p in getattr(g, "geoms", []) if isinstance(p, Polygon)]


def clean(g, min_area=0.0):
    g = g.buffer(0)
    return unary_union([p for p in polys(g) if p.area >= min_area])


def cs_of(g):
    contours = []
    for p in polys(g):
        contours.append(np.asarray(p.exterior.coords)[:-1])
        contours += [np.asarray(h.coords)[:-1] for h in p.interiors]
    return mf.CrossSection(contours, mf.FillRule.EvenOdd)


def prism(g, z0, z1):
    if g is None or g.is_empty or z1 <= z0:
        return None
    g = g.buffer(0.01, join_style="mitre").buffer(-0.01, join_style="mitre")   # no point-touching pinches
    if g.is_empty:
        return None
    return cs_of(g).extrude(z1 - z0).translate((0, 0, z0))


def union_all(parts):
    parts = [p for p in parts if p is not None]
    return mf.Manifold.batch_boolean(parts, mf.OpType.Add) if parts else None


def unkiss(v, f, eps=0.01):
    """Manifold keeps solids that touch along an edge (terraces meeting on a layer line) as
    separate vertices at the same spot; STL loses that, so loaders merge them into a 4-face
    edge. Pull each such duplicate vertex eps toward the centroid of its own faces."""
    key = np.round(v / 1e-5).astype(np.int64)
    _, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    dup = np.nonzero(cnt[inv.ravel()] > 1)[0]
    if dup.size == 0:
        return v, 0
    fc = v[f].mean(axis=1)
    acc = np.zeros_like(v)
    n = np.zeros(len(v))
    for j in range(3):
        np.add.at(acc, f[:, j], fc)
        np.add.at(n, f[:, j], 1)
    v = v.copy()
    d = acc[dup] / n[dup, None] - v[dup]
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    v[dup] += eps * d
    return v, dup.size


def save(man, name):
    m = man.to_mesh()
    v, f = np.asarray(m.vert_properties)[:, :3].astype(float), np.asarray(m.tri_verts)
    v, nk = unkiss(v, f)
    if nk:
        print(f"  {name}: separated {nk} touching vertices")
    tm = trimesh.Trimesh(v, f, process=True)
    tm.export(OUT / f"{name}.stl")
    return tm


# ---------------------------------------------------------------- elevation field
outer = rrect(W, D, R)
inner = outer.buffer(-WALL, quad_segs=32)
ins = inner.buffer(-P["insert_clearance_mm"], quad_segs=32)
ins_big = ins.buffer(3.0, quad_segs=16)
minx, miny, maxx, maxy = ins.bounds
g = P["grid_mm"]
pad = 8
xs = np.arange(minx - pad, maxx + pad + g, g)
ys = np.arange(miny - pad, maxy + pad + g, g)
X, Y = np.meshgrid(xs, ys)          # rows = y (north up), cols = x

dem = np.load(MODEL_DIR / P["dem_file"])
L0, B0, L1, T1 = P["dem_bbox_lon_lat"]


def merc(lat):
    r = np.radians(lat)
    return np.log(np.tan(r) + 1 / np.cos(r))


cx, cy = P["frame_center_lon_lat"]
wkm = P["frame_width_km"]
hkm = wkm * D / W
lon = cx + X / W * wkm / (111.32 * math.cos(math.radians(cy)))
lat = cy + Y / D * hkm / 110.9
pr = (merc(T1) - merc(lat)) / (merc(T1) - merc(B0)) * dem.shape[0]
pc = (lon - L0) / (L1 - L0) * dem.shape[1]
elev = gaussian_filter(map_coordinates(dem, [pr, pc], order=1, mode="nearest"), P["smooth_mm"] / g)

inside = np.zeros(X.shape, bool)
inside_idx = (np.abs(X) < W / 2 - WALL) & (np.abs(Y) < D / 2 - WALL)
inside[inside_idx] = True
vals = elev[inside]
lin = (elev - vals.min()) / (vals.max() - vals.min())
srt = np.sort(vals)
cdf = np.searchsorted(srt, elev) / srt.size
Hf = ((1 - P["equalize"]) * lin + P["equalize"] * cdf) * (NLEV + 1)   # level k region: Hf >= k
Hf[0, :] = Hf[-1, :] = Hf[:, 0] = Hf[:, -1] = -1e3                   # close every contour


def region(level_value):
    """Polygon of {Hf >= level_value} from closed iso-lines (even-odd)."""
    out = Polygon()
    for c in find_contours(Hf, level_value):
        if len(c) < 4:
            continue
        ring = Polygon(np.column_stack([xs[0] + c[:, 1] * g, ys[0] + c[:, 0] * g])).buffer(0)
        out = out.symmetric_difference(ring)
    return out.buffer(0)


regions = {}
prev = ins_big
op = P["tread_min_mm"]
for k in range(1, NLEV + 1):
    Rk = region(k).intersection(ins_big)
    Rk = Rk.buffer(-1.6).buffer(1.6).buffer(1.2).buffer(-1.2)   # drop thin necks, round saddles
    if k > 1:   # keep a visible tread inside the previous terrace, but not along the outline
        prev_ext = prev.union(box(-BIG, -BIG, BIG, BIG).difference(ins.buffer(-0.5)))
        Rk = Rk.intersection(prev_ext.buffer(-op)).intersection(prev)
    Rk = clean(Rk, P["min_island_mm2"])
    regions[k] = Rk
    prev = Rk

# ---------------------------------------------------------------- seam: a contour that crosses
outline = ins.exterior


def crossing_lines(k):
    b = regions[k].intersection(ins).boundary.difference(outline.buffer(0.3))
    lines = b if isinstance(b, MultiLineString) else MultiLineString([b]) if isinstance(b, LineString) else None
    if lines is None or lines.is_empty:
        return []
    merged = linemerge(lines)
    merged = list(merged.geoms) if hasattr(merged, "geoms") else [merged]
    return [m for m in merged if m.length > 50]


best = None
for k in range(1, NLEV + 1):
    for ln in crossing_lines(k):
        ys_ = np.asarray(ln.coords)[:, 1]
        xs_ = np.asarray(ln.coords)[:, 0]
        a, b = ln.coords[0], ln.coords[-1]
        if not ({a[1] > maxy - 2, b[1] > maxy - 2} == {True} or True):
            pass
        top = max(a[1], b[1]) > maxy - 2
        bot = min(a[1], b[1]) < miny + 2
        if not (top and bot):
            continue
        if abs(a[0]) > maxx - R or abs(b[0]) > maxx - R:   # must end on the straight long edges
            continue
        left_w, right_w = xs_.max() - minx, maxx - xs_.min()
        if max(left_w, right_w) > P["max_piece_mm"]:
            continue
        score = abs(xs_.mean()) + 0.2 * ln.length / (maxy - miny)
        if best is None or score < best[0]:
            best = (score, k, ln)
if best is None:
    sys.exit("ERROR: no contour crosses the tray top to bottom within the bed limits")
_, KS, seam = best
seam = seam.simplify(0.05)
# extend the seam ends past the outline, then split the insert
c = np.asarray(seam.coords)
if c[0][1] < c[-1][1]:
    c = c[::-1]
ext = np.vstack([[c[0][0], c[0][1] + 60], c, [c[-1][0], c[-1][1] - 60]])
seam_ext = LineString(ext)
halves = [p for p in split(box(-BIG, -BIG, BIG, BIG).intersection(ins_big.buffer(30)), seam_ext).geoms]
halves.sort(key=lambda p: -p.intersection(regions[KS]).area / max(p.area, 1e-9))
side_A, side_B = halves[0], unary_union(halves[1:])   # A = the side above the seam level

seam_zone = seam_ext.buffer(3.0)
regions[KS] = clean(unary_union([regions[KS].difference(side_B.intersection(seam_zone)),
                                 side_A.buffer(0.05).intersection(ins_big).intersection(seam_zone)]
                                ).intersection(regions[KS - 1] if KS > 1 else ins_big), P["min_island_mm2"])
for k in range(1, KS):
    regions[k] = clean(unary_union([regions[k], regions[KS]]))
for k in range(KS + 1, NLEV + 1):
    regions[k] = clean(regions[k].intersection(regions[KS].buffer(-op)), P["min_island_mm2"])

# shell cut: the x in range that stays farthest from the seam
sx = np.asarray(seam_ext.coords)[:, 0]
lim = P["max_piece_mm"] - W / 2                 # each shell half must fit the bed
cands = np.arange(-math.floor(lim), math.floor(lim) + 1, 1.0)
dist = [min(abs(x - sx.min()), abs(x - sx.max())) if not (sx.min() <= x <= sx.max()) else -1 for x in cands]
ok_c = [x for x, d_ in zip(cands, dist) if d_ >= P["seam_clear_mm"]]
SHELL_CUT = float(min(ok_c, key=abs)) if ok_c else float(cands[int(np.argmax(dist))])

# ---------------------------------------------------------------- dashed valley line
def to_rc(x, y):
    return int(round((y - ys[0]) / g)), int(round((x - xs[0]) / g))


def lowest_on(segment_pts):
    vals_ = [elev[to_rc(x, y)] for x, y in segment_pts]
    return segment_pts[int(np.argmin(vals_))]


dash_geom = Polygon()
if P["dash"]["enabled"]:
    dp = P["dash"]
    s0 = lowest_on([(x, maxy - 3) for x in np.arange(*dp["start_top_x_range"], 1.0)])
    s1 = lowest_on([(x, miny + 3) for x in np.arange(*dp["end_bottom_x_range"], 1.0)])
    # cheap where the ground is low compared with its surroundings (valley floors), not just low
    rel = elev - gaussian_filter(elev, dp["valley_sigma_mm"] / g)
    cost = np.exp(rel / dp["cost_scale_m"]) + 0.05
    cost[~inside] = 1e6
    path, _ = route_through_array(cost, to_rc(*s0), to_rc(*s1), fully_connected=True, geometric=True)
    pts = np.array([(xs[c_], ys[r_]) for r_, c_ in path], float)
    k_ = max(3, int(dp["path_smooth_mm"] / g))
    ker = np.ones(k_) / k_
    padded = np.vstack([np.repeat(pts[:1], k_, 0), pts, np.repeat(pts[-1:], k_, 0)])
    pts = np.column_stack([np.convolve(padded[:, i], ker, mode="same") for i in range(2)])[k_:-k_]
    path_line = LineString(pts).simplify(0.6).buffer(4).buffer(-4).exterior if False else \
        LineString(pts).simplify(0.6)
    path_line = LineString(np.asarray(path_line.coords))
    dashes = []
    pos = 0.0
    while pos < path_line.length:
        seg = substring(path_line, pos, min(pos + dp["dash_mm"], path_line.length))
        if seg.length > 0.5:
            dashes.append(seg.buffer(dp["width_mm"] / 2, cap_style="round"))
        pos += dp["dash_mm"] + dp["gap_mm"]
    dash_geom = unary_union(dashes).intersection(ins.buffer(-1.5))


# ---------------------------------------------------------------- insert pieces
edge_zone = ins_big.difference(ins.buffer(-(LINE_W + 0.05)))
cut_zone = seam_ext.buffer(LINE_W + 0.05)


def level_region(k, sideP, is_A):
    if k <= 0:
        return sideP
    if k > NLEV:
        return Polygon()
    Rk = regions[k].intersection(sideP)
    if not is_A and k >= KS:
        Rk = Rk.difference(side_A.buffer(-0.05))   # overshoot the seam a hair so the 3D clip cuts cleanly
    return clean(Rk, 1.0)


def piece(side, is_A):
    exact = side.intersection(ins)
    sideP = side.buffer(1.0).intersection(ins_big)
    Rs = {k: level_region(k, sideP, is_A) for k in range(-BDEP, NLEV + 2)}
    feats = {}
    for k in range(0, NLEV + 1):
        f = []
        if k >= 1 and not Rs[k].is_empty:
            band = Rs[k].difference(Rs[k].buffer(-LINE_W)).difference(edge_zone)
            if not (is_A and k == KS):
                band = band.difference(cut_zone)
            f.append(band)
        if not dash_geom.is_empty:
            f.append(dash_geom.intersection(Rs[k]).difference(Rs[k + 1]))
        feats[k] = clean(unary_union(f), 0.3) if f else Polygon()
    gold = [prism(sideP, 0, BASE - BDEP * STEP)]
    brown = []
    for j in range(1 - BDEP, NLEV + 1):
        z0, z1 = BASE + (j - 1) * STEP, BASE + j * STEP
        Rj = Rs[j]
        if Rj.is_empty:
            continue
        br = unary_union([feats[k] for k in range(max(0, j), min(NLEV, j + BDEP - 1) + 1)]).intersection(Rj)
        br = clean(br, 0.2)
        gold.append(prism(clean(Rj.difference(br), 0.2), z0, z1))
        brown.append(prism(br, z0, z1))
    clip = prism(exact, -1, TOP_Z + 1)
    return union_all(gold) ^ clip, union_all(brown) ^ clip


gA, bA = piece(side_A, True)
gB, bB = piece(side_B, False)

# ---------------------------------------------------------------- shell
layers = []
fc = P["foot_chamfer_mm"]
layers.append(prism(outer.buffer(-fc, quad_segs=32), 0, 0.2))
layers.append(prism(outer.buffer(-fc / 2, quad_segs=32), 0.2, 0.4))
tr = P["top_round_mm"]
z_round = H_TOT - tr
layers.append(prism(outer, 0.4, z_round))
nsl = 8
for i in range(nsl):
    za, zb = z_round + i * tr / nsl, z_round + (i + 1) * tr / nsl
    t = (i + 0.5) / nsl
    inset = tr * (1 - math.sqrt(max(0.0, 1 - t * t)))
    layers.append(prism(outer.buffer(-inset, quad_segs=32).difference(inner.buffer(inset, quad_segs=32)), za, zb))
shell = union_all(layers) - prism(inner, FLOOR, H_TOT + 1)
dz = (FLOOR + H_TOT) / 2
dowels = []
for sy in (-1, 1):
    cyl = mf.Manifold.cylinder(2 * P["dowel_depth_mm"], P["dowel_d_mm"] / 2, P["dowel_d_mm"] / 2, 32, True)
    dowels.append(cyl.rotate((0, 90, 0)).translate((SHELL_CUT, sy * (D / 2 - WALL / 2), dz)))
shell = shell - union_all(dowels)
shell_left = shell ^ prism(box(-BIG, -BIG, SHELL_CUT, BIG), -1, H_TOT + 1)
shell_right = shell ^ prism(box(SHELL_CUT, -BIG, BIG, BIG), -1, H_TOT + 1)

# ---------------------------------------------------------------- export + checks
meshes = {
    "shell_left": save(shell_left, "shell_left"),
    "shell_right": save(shell_right, "shell_right"),
    "insert_A_gold": save(gA, "insert_A_gold"),
    "insert_A_brown": save(bA, "insert_A_brown"),
    "insert_B_gold": save(gB, "insert_B_gold"),
    "insert_B_brown": save(bB, "insert_B_brown"),
}
(OUT / "layout.json").write_text(json.dumps({"seam_level": KS, "shell_cut_x": SHELL_CUT,
                                              "seam_x_range": [float(sx.min()), float(sx.max())]}, indent=1))

ok = True
full = np.vstack([meshes["shell_left"].bounds, meshes["shell_right"].bounds])
ext_ = full.max(axis=0) - full.min(axis=0)
print(f"tray {ext_[0]:.2f} x {ext_[1]:.2f} x {ext_[2]:.2f} mm (target {W} x {D} x {H_TOT:.2f})")
if abs(ext_[0] - W) > 0.1 or abs(ext_[1] - D) > 0.1 or abs(ext_[2] - H_TOT) > 0.1:
    print("ERROR: tray dims off", file=sys.stderr)
    ok = False
for name, tm in meshes.items():
    e = tm.extents
    fits = max(e[0], e[1]) <= 250
    print(f"{name:15s} {e[0]:6.1f} x {e[1]:6.1f} x {e[2]:5.2f}  vol {tm.volume / 1000:6.1f} cm3"
          f"  watertight {tm.is_watertight}  fits_bed {fits}")
    if not tm.is_watertight or not fits:
        ok = False
gap = dist[list(cands).index(SHELL_CUT)]
print(f"seam on level {KS}, x {sx.min():.1f}..{sx.max():.1f}; shell cut at x {SHELL_CUT:.0f}, {gap:.1f} mm clear")
if gap < P["seam_clear_mm"]:
    print("ERROR: shell cut too close to the insert seam", file=sys.stderr)
    ok = False
print("levels present:", [k for k in range(1, NLEV + 1) if not regions[k].is_empty], f"top z {TOP_Z:.1f}")
if not ok:
    sys.exit(1)
