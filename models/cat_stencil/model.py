"""
cat_stencil - drawing stencil traced from a black/white image.

White in the image = cut-out (where the kids draw), black = plastic. The
plate is a uniform border that follows the shapes (not a rectangle). Hole
walls are bevelled: a short vertical land at the paper, then a 45 deg flare
up to the top face, so fat pencils can lean in without fighting the wall.
Two grip "scoops" (quarter-pipe tabs) stick out past the border for small
hands. Prints paper-side down, no supports.

See spec.md. Run:
  .venv\\Scripts\\python -m scripts.build_model models\\cat_stencil
"""

import json
import math
import sys
from pathlib import Path

MODEL_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = MODEL_DIR.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import manifold3d as m3d  # noqa: E402
import numpy as np  # noqa: E402
import trimesh  # noqa: E402
from PIL import Image  # noqa: E402
from scipy import ndimage as ndi  # noqa: E402
from shapely.affinity import scale as sh_scale  # noqa: E402
from shapely.affinity import translate as sh_translate  # noqa: E402
from shapely.geometry import Point, Polygon  # noqa: E402
from shapely.geometry.polygon import orient  # noqa: E402
from shapely.ops import nearest_points, unary_union  # noqa: E402
from skimage import measure  # noqa: E402

P = json.loads((MODEL_DIR / "params.json").read_text())
T = P["thickness_mm"]
LAND = P["edge_land_mm"]
TAN = math.tan(math.radians(P["bevel_angle_deg"]))
BORDER = P["border_mm"]
GAP = P["min_gap_mm"]

# --- Trace the image into one polygon per white shape ----------------------
img = np.array(Image.open(MODEL_DIR / P["image"]).convert("L"))
white = ndi.binary_fill_holes(img > P["threshold"])   # no islands: fill them
labels, n = ndi.label(white)
shapes_px = []
for i in range(1, n + 1):
    comp = labels == i
    if comp.sum() < P["min_shape_area_px"]:
        continue
    padded = np.pad(comp.astype(float), 2)
    contour = max(measure.find_contours(padded, 0.5), key=len)
    xy = np.column_stack([contour[:, 1] - 2, contour[:, 0] - 2])  # (x, y) px
    shapes_px.append(Polygon(xy).buffer(0).simplify(P["simplify_px"]))
shapes_px.sort(key=lambda p: p.area, reverse=True)
cat_px, extras_px = shapes_px[0], shapes_px[1:]
print(f"traced {len(shapes_px)} shapes (cat + {len(extras_px)} extra)")

minx, miny, maxx, maxy = cat_px.bounds
S = P["cat_width_mm"] / (maxx - minx)                 # mm per pixel


def to_mm(geom):
    """Image px (y down) -> mm (y up), scaled so the cat is cat_width_mm."""
    g = sh_scale(geom, xfact=S, yfact=-S, origin=(0, 0))
    return orient(g, 1.0)


def px_to_mm(xy):
    return np.array([xy[0] * S, -xy[1] * S])


cat = to_mm(cat_px)
extras = []
for e in extras_px:
    e = to_mm(e)
    e = sh_scale(e, P["fish_scale"], P["fish_scale"], origin="centroid")
    # Push away from everything already placed until the web is >= min_gap.
    for _ in range(50):
        placed = unary_union([cat] + extras)
        d = placed.distance(e)
        if d >= GAP:
            break
        a, b = nearest_points(placed, e)
        v = np.array([b.x - a.x, b.y - a.y])
        v = v / (np.linalg.norm(v) or 1.0)
        step = GAP - d + 0.02
        e = sh_translate(e, v[0] * step, v[1] * step)
    extras.append(orient(e, 1.0))
holes = [cat] + extras

# --- 2D cross-sections ------------------------------------------------------


def cs_of(polys):
    return m3d.CrossSection(
        [np.asarray(p.exterior.coords)[:-1] for p in polys], m3d.FillRule.Positive
    )


hole_cs = cs_of(holes)
plate_cs = hole_cs.offset(BORDER, m3d.JoinType.Round, circular_segments=96)
plate_poly = unary_union([Polygon(c) for c in plate_cs.to_polygons()])

# --- Grip scoops: quarter-pipe tabs outside the border ----------------------
# Each scoop = a flat foot merged into the plate outline in 2D (filleted, so
# the outlines never just graze) + a raised quarter-pipe sitting on the foot.
max_rise = max(s["rise_mm"] for s in P["scoops"]) if P["scoops"] else 0.0
top_holes = unary_union(holes).buffer((T - LAND) * TAN)   # hole outline on top
CLEAR = P["scoop_min_clear_mm"]
feet, raised, walls = [], [], []
for s in P["scoops"]:
    W, REACH, RISE = s["width_mm"], s["reach_mm"], s["rise_mm"]
    LIP, OV = P["scoop_lip_mm"], P["scoop_overlap_mm"]
    anchor = Point(*px_to_mm(s["anchor_px"]))
    edge = nearest_points(plate_poly.exterior, anchor)[0]
    nrm = np.array([edge.x - anchor.x, edge.y - anchor.y])
    nrm /= np.linalg.norm(nrm)
    ang = math.degrees(math.atan2(nrm[1], nrm[0]))
    # Slide the scoop in from the border edge by scoop_shift_in_mm, then back
    # out as far as needed to keep its wall CLEAR mm from the top-face holes
    # (a straight wall on a concave stretch of border can hit a hole at one
    # end).
    tang = np.array([-nrm[1], nrm[0]])
    shift = P["scoop_shift_in_mm"]
    for _ in range(100):
        o = np.array([edge.x, edge.y]) - nrm * shift
        a, b = tang * W / 2, nrm * (REACH + LIP)
        wall = Polygon([o - a, o + a, o + a + b, o - a + b])
        gap = top_holes.distance(wall)
        if gap >= CLEAR - 1e-6:
            break
        shift -= CLEAR - gap + 0.05
    edge = Point(*o)
    # Local frame: u = outward from the border edge, v = along it.
    # Round the footprint corners so there's nothing pointy for small hands.
    r = min(3.0, W / 4)
    foot = (m3d.CrossSection.square((REACH + LIP + OV, W))
            .translate((-OV, -W / 2)).offset(-r).offset(r))
    # Side profile in (u, z) above the plate top: a flat lip on the inner
    # (cat) side, then a concave quarter-circle sweeping down and OUT to the
    # plate, so fingers on the outside pinch inward against it. Solid below
    # (no overhangs). Viewed across the stencil the pair reads as ")(".
    if REACH < RISE:
        sys.exit(f"ERROR: scoop {s['name']}: reach_mm must be >= rise_mm")
    cx, cz = LIP + RISE, T + RISE
    arc = [(cx + RISE * math.cos(a), cz + RISE * math.sin(a))
           for a in np.linspace(-math.pi / 2, -math.pi, 24)]
    # It sinks into the plate and is inset from the foot outline so no faces
    # coincide (shared walls turn into slivers after float round-off).
    sink, inset = 0.5, P["scoop_inset_mm"]
    end = [(REACH + LIP, T)] if REACH > RISE else []
    prof = ([(0.0, T - sink), (REACH + LIP, T - sink)] + end
            + arc + [(0.0, T + RISE)])
    body = m3d.Manifold.extrude(m3d.CrossSection([np.array(prof)]), W)
    body = body.translate((0, 0, -W / 2)).rotate((90, 0, 0))   # -> (u, v, z)
    body = body ^ m3d.Manifold.extrude(foot.offset(-inset), T + RISE + 1)
    feet.append(foot.rotate(ang).translate((edge.x, edge.y)))
    walls.append(m3d.CrossSection.square((REACH + LIP, W)).translate((0, -W / 2))
                 .rotate(ang).translate((edge.x, edge.y)))
    raised.append(body.rotate((0, 0, ang)).translate((edge.x, edge.y, 0)))
    print(f"scoop {s['name']}: at ({edge.x:.1f}, {edge.y:.1f}) mm, "
          f"facing {ang:.0f} deg")

# --- Solid: plate + scoops - bevelled hole cutter ---------------------------
FIL = P["scoop_fillet_mm"]
base_cs = m3d.CrossSection.batch_boolean([plate_cs] + feet, m3d.OpType.Add)
# Shrink back 0.05 mm short of the grow so the outline can't pinch to a
# single touching vertex (a non-manifold edge once extruded); simplify drops
# the ~0.01 mm vertex clusters the round joins leave.
base_cs = base_cs.offset(FIL).offset(-(FIL - 0.05)).simplify(0.02)
solid = m3d.Manifold.batch_boolean(
    [m3d.Manifold.extrude(base_cs, T)] + raised, m3d.OpType.Add
)

# Vertical land up to LAND, then an exact 45 deg flare: a thin slab of the
# hole at z=LAND Minkowski-summed with an upright cone. (Stacked offset
# steps leave knife-edge contacts where the flare eats through narrow
# plastic teeth; the cone gives clean ridges instead.) The flare stops just
# above the plate top so it can't nick the scoops.
flare_h = T + 0.5 - LAND
land = m3d.Manifold.extrude(hole_cs, LAND + 1.0).translate((0, 0, -1.0))
slab = m3d.Manifold.extrude(hole_cs, 0.01).translate((0, 0, LAND - 0.01))
cone = m3d.Manifold.cylinder(flare_h, 0.0, flare_h * TAN, P["cone_segments"])
cutter = land + slab.minkowski_sum(cone)
solid = solid - cutter

mesh = solid.to_mesh()
tm = trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3],
                     faces=np.asarray(mesh.tri_verts), process=True)
lo, hi = tm.bounds
tm.apply_translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))

# --- Self-check -------------------------------------------------------------
errors = []
cat_w = cat.bounds[2] - cat.bounds[0]
if abs(cat_w - P["cat_width_mm"]) > 0.05:
    errors.append(f"cat hole width {cat_w:.2f} != {P['cat_width_mm']}")
webs = [holes[i].distance(holes[j]) for i in range(len(holes))
        for j in range(i + 1, len(holes))]
if webs and min(webs) < GAP - 0.01:
    errors.append(f"web between holes {min(webs):.2f} < {GAP}")
z_top = tm.bounds[1][2]
if abs(z_top - (T + max_rise)) > 0.05:
    errors.append(f"top z {z_top:.2f} != {T + max_rise}")
for s, w in zip(P["scoops"], walls):
    wall = unary_union([Polygon(c) for c in w.to_polygons()])
    clear = top_holes.distance(wall)
    print(f"scoop {s['name']}: wall {clear:.1f} mm from the top-face hole edge")
    if clear < CLEAR - 0.05:
        errors.append(f"scoop {s['name']} is {clear:.2f} mm from a hole (< {CLEAR})")
ext = tm.extents
for e in extras:
    b = e.bounds
    print(f"extra shape (paper side): {b[2] - b[0]:.1f} x {b[3] - b[1]:.1f} mm")
print(f"cat hole (paper side): {cat_w:.2f} x {cat.bounds[3] - cat.bounds[1]:.2f} mm")
print(f"min web between holes: {min(webs) if webs else float('nan'):.2f} mm "
      f"(top face: {(min(webs) if webs else 0) - 2 * (T - LAND) * TAN:.2f} mm)")
print(f"overall {ext[0]:.1f} x {ext[1]:.1f} x {ext[2]:.1f} mm, {len(tm.faces)} tris")
if errors:
    for e in errors:
        print("ERROR: " + e, file=sys.stderr)
    sys.exit(1)

out = MODEL_DIR / "output" / f"{MODEL_DIR.name}.stl"
out.parent.mkdir(parents=True, exist_ok=True)
tm.export(str(out))
print(f"wrote {out}")
