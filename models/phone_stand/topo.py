"""
Topographic contour lines for the tactical style: a smooth random terrain, contoured at even
steps, each contour buffered to a strip of the given width.  Writes an OpenSCAD include with
one 2D module per pattern; stand.scad clips the strips to each face itself, so the same 2D
shape makes both the gold inlay and the hole it fills.
"""
import numpy as np
import contourpy
from scipy.ndimage import gaussian_filter
from shapely.geometry import LineString, Polygon, MultiPolygon
from shapely.ops import unary_union


def terrain(x0, x1, y0, y1, seed, res=0.5, smooth_mm=9.0):
    """Smoothed noise plus a few broad hills: nested rings, saddles and ridges."""
    rng = np.random.default_rng(seed)
    xs = np.arange(x0, x1 + res, res)
    ys = np.arange(y0, y1 + res, res)
    X, Y = np.meshgrid(xs, ys)
    z = gaussian_filter(rng.normal(size=X.shape), smooth_mm / res)
    z /= z.std()
    for _ in range(4):
        cx, cy = rng.uniform(x0, x1), rng.uniform(y0, y1)
        sx, sy = rng.uniform(10, 30, 2)
        th = rng.uniform(0, np.pi)
        u = (X - cx) * np.cos(th) + (Y - cy) * np.sin(th)
        v = -(X - cx) * np.sin(th) + (Y - cy) * np.cos(th)
        z += rng.uniform(-1.6, 1.6) * np.exp(-(u / sx) ** 2 - (v / sy) ** 2)
    return xs, ys, z


def contour_strips(x0, x1, y0, y1, seed, spacing, width, index_every=0, index_width=None,
                   label_ok=None, label_size=3.2, max_labels=0):
    """Contours about `spacing` mm apart on average, as strips `width` wide.  Every
    `index_every`-th level is an index contour, `index_width` wide; up to `max_labels` of them get
    an elevation label where label_ok(x, y) allows.  Returns (strips, labels)."""
    xs, ys, z = terrain(x0, x1, y0, y1, seed)
    gy, gx = np.gradient(z, ys[1] - ys[0], xs[1] - xs[0])
    mean_grad = float(np.mean(np.hypot(gx, gy)))
    step = mean_grad * spacing
    gen = contourpy.contour_generator(xs, ys, z)
    lo, hi = np.percentile(z, [1, 99])
    strips, labels, cands = [], [], []
    for k, level in enumerate(np.arange(lo + step / 2, hi, step)):
        index = index_every and k % index_every == 0
        w = index_width if index else width
        elev = 1200 + 40 * k
        for line in gen.lines(level):
            if len(line) < 3:
                continue
            ls = LineString(line).simplify(0.08)
            if ls.length < 3 * w:
                continue
            strips.append(ls.buffer(w / 2, quad_segs=4))
            if index and label_ok is not None and ls.length > 20:
                for f in (0.5, 0.35, 0.65, 0.2, 0.8):
                    p = ls.interpolate(f, normalized=True)
                    q = ls.interpolate(min(ls.length, ls.project(p) + 2.0))
                    r = ls.interpolate(max(0.0, ls.project(p) - 2.0))
                    ang = float(np.degrees(np.arctan2(q.y - r.y, q.x - r.x)))
                    if ang > 90:
                        ang -= 180
                    elif ang < -90:
                        ang += 180
                    if label_ok(p.x, p.y):
                        cands.append((ls.length, p.x, p.y, ang, str(elev)))
                        break
    for c in sorted(cands, reverse=True):          # longest index lines first, spread out
        if len(labels) >= max_labels:
            break
        if all(np.hypot(c[1] - l[0], c[2] - l[1]) > 24 and c[4] != l[3] for l in labels):
            labels.append([round(c[1], 2), round(c[2], 2), round(c[3], 1), c[4]])
    # strips that nearly touch leave pinch points (non-manifold once extruded): close them
    return unary_union(strips).buffer(0.08, quad_segs=4).buffer(-0.07, quad_segs=4), labels


def polygons_scad(name, geom):
    polys = list(geom.geoms) if isinstance(geom, MultiPolygon) else [geom]
    out = [f"module {name}() {{"]
    for p in polys:
        if not isinstance(p, Polygon) or p.area < 1.0:
            continue
        rings = [p.exterior] + list(p.interiors)
        pts, paths, k = [], [], 0
        for r in rings:
            c = list(r.coords)[:-1]
            pts += c
            paths.append(list(range(k, k + len(c))))
            k += len(c)
        ps = ",".join(f"[{x:.3f},{y:.3f}]" for x, y in pts)
        pa = ",".join("[" + ",".join(map(str, q)) + "]" for q in paths)
        out.append(f"  polygon(points=[{ps}],paths=[{pa}]);")
    out.append("}")
    return "\n".join(out)


def write(P, path):
    """Deck pattern in the base's XY plane, back pattern in the cradle's XZ plane."""
    w2 = P["T_BASE_W"] / 2
    y0, y1, c = P["T_BASE_Y0"], P["T_BASE_Y1"], P["T_BASE_C"]
    inset = P["T_BASE_PROF"][-1][1] + P["T_DECK_BORDER"][1] + P["T_INLAY_MARGIN"] + 6.0
    arm_y = (P["T_ARM_PTS"][0][0] - 6.0, P["T_ARM_PTS"][1][0] + 6.0)
    studs = [(sx * P["T_BASE_STUD"][0], yy) for sx in (-1, 1) for yy in P["T_BASE_STUD"][1:]]

    def label_ok(x, y):
        if abs(x) > w2 - inset or not (y0 + inset < y < y1 - inset):
            return False
        if abs(x) + (y1 - y) < c + inset * 1.42 or abs(x) + (y - y0) < c + inset * 1.42:
            return False
        if -30.0 < x < 12.0 and y > arm_y[0] - 8:     # under / beside the arm root
            return False
        return all(np.hypot(x - sx, y - sy) > 11 for sx, sy in studs)

    deck, labels = contour_strips(-w2, w2, y0, y1, P["T_TOPO_SEED"], P["T_TOPO_SPACING"],
                                  P["T_INLAY_W"], 4, P["T_INDEX_W"], label_ok,
                                  P["T_LABEL_SIZE"], P["T_LABELS"])
    cw = P["T_CW"]
    zb = P["AZ"] - P["S_AX"] - P["FLOOR_T"]
    back, _ = contour_strips(-cw, cw, zb, zb + P["FLOOR_T"] + P["PLATE_H"], P["T_TOPO_SEED"] + 1,
                             P["T_TOPO_SPACING"] * 0.85, P["T_RELIEF_W"], 4, P["T_RELIEF_W"] * 1.6)
    lab = ", ".join(f'[{x}, {y}, {a}, "{t}"]' for x, y, a, t in labels)
    text = ("// generated by topo.py -- do not edit\n"
            + polygons_scad("topo_deck_raw2d", deck) + "\n"
            + polygons_scad("topo_back_raw2d", back) + "\n"
            + f"TOPO_DECK_LABELS = [{lab}];\n")
    path.write_text(text, encoding="ascii")
