"""Carved-relief ornament kit: Gothic tracery, scrollwork, acanthus, roses.

Everything is drawn in 2D (mm, u right, v up) as an ordered list of elements.  Each element is a
shapely polygon with a crown height and an edge-rounding radius, so a stroke gets lower where it
gets thinner, the way carved wood does.  `over=True` cuts a small valley round the element first,
which makes it read as lying on top of what is already there (petals, leaves over stems).
"""
from __future__ import annotations

import math

import numpy as np
from scipy import ndimage as ndi
from shapely import contains_xy
from shapely.affinity import affine_transform
from shapely.geometry import LineString, MultiPoint, Point, Polygon, box
from shapely.ops import unary_union

EDGE_H = 0.5   # height of the relief right at its outline (at least 2 layers of colour)


class Relief:
    def __init__(self):
        self.items = []          # (polygon, crown height, edge radius, over)
        self.scale_h = 1.0

    def add(self, poly, h=1.4, r=0.9, over=False):
        if not poly.is_empty:
            self.items.append((poly, h, r, over))
        return self

    def extend(self, other):
        self.items += other.items
        return self

    def affine(self, a, b, d, e, x, y):
        out = Relief()
        out.items = [(affine_transform(p, [a, b, d, e, x, y]), h, r, o) for p, h, r, o in self.items]
        return out

    def mirrored(self, u0=0.0):
        return self.affine(-1, 0, 0, 1, 2 * u0, 0)

    def placed(self, u, v, deg=0.0, s=1.0):
        c, n = math.cos(math.radians(deg)) * s, math.sin(math.radians(deg)) * s
        return self.affine(c, -n, n, c, u, v)

    def sym(self, u0=0.0):
        """This plus its mirror image."""
        m = self.mirrored(u0)
        self.items += m.items
        return self

    def outline(self):
        return unary_union([i[0] for i in self.items])

    def field(self, bounds, step, clip=None, hmax=None, ss=3):
        """Return u, v, signed inside distance, height; arrays indexed [iu, iv]."""
        u0, v0, u1, v1 = bounds
        nu, nv = int(math.ceil((u1 - u0) / step)) + 1, int(math.ceil((v1 - v0) / step)) + 1
        fs = step / ss
        Nu, Nv = (nu - 1) * ss + 1, (nv - 1) * ss + 1
        fu, fv = u0 + np.arange(Nu) * fs, v0 + np.arange(Nv) * fs
        D = np.full((Nu, Nv), -2.0, np.float32)
        Hh = np.zeros((Nu, Nv), np.float32)
        for poly, h, r, over in self.items:
            if clip is not None:
                poly = poly.intersection(clip)
            if poly.is_empty:
                continue
            a = poly.bounds
            pad = 2.0
            i0 = max(0, int((a[0] - pad - u0) / fs)); i1 = min(Nu, int((a[2] + pad - u0) / fs) + 2)
            j0 = max(0, int((a[1] - pad - v0) / fs)); j1 = min(Nv, int((a[3] + pad - v0) / fs) + 2)
            if i1 - i0 < 2 or j1 - j0 < 2:
                continue
            U, V = np.meshgrid(fu[i0:i1], fv[j0:j1], indexing="ij")
            m = contains_xy(poly, U, V)
            if not m.any():
                continue
            d = np.where(m, ndi.distance_transform_edt(m) - 0.5,
                         0.5 - ndi.distance_transform_edt(~m)) * fs
            if hmax:
                h = min(h, hmax)
            t = np.clip(d / r, 0, 1)
            z = EDGE_H + (h - EDGE_H) * np.sqrt(1 - (1 - t) ** 2)
            sl = (slice(i0, i1), slice(j0, j1))
            cur = Hh[sl]
            if over:
                near = d > -0.45
                cur = np.where(near, np.minimum(cur, EDGE_H), cur)
                Hh[sl] = np.where(m, z, cur)
            else:
                Hh[sl] = np.where(m, np.maximum(z, cur), cur)
            D[sl] = np.maximum(D[sl], np.clip(d, -2, 2))
        D = ndi.gaussian_filter(D, ss * 0.6)
        Hh = np.where(Hh > 0, Hh, EDGE_H)
        Hh = ndi.gaussian_filter(Hh, ss * 0.6)
        return fu[::ss], fv[::ss], D[::ss, ::ss], Hh[::ss, ::ss]


# ---------------------------------------------------------------- strokes
def _w(widths, t):
    if callable(widths):
        return widths(t)
    if np.isscalar(widths):
        return widths
    return float(np.interp(t, np.linspace(0, 1, len(widths)), widths))


def stroke(pts, widths):
    """Variable-width round-ended stroke along a polyline."""
    pts = np.asarray(pts, float)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
    n = max(8, int(s[-1] / 0.45))
    q = np.linspace(0, s[-1], n)
    x, y = np.interp(q, s, pts[:, 0]), np.interp(q, s, pts[:, 1])
    discs = [Point(a, b).buffer(max(_w(widths, t), 0.2) / 2, 16) for a, b, t in zip(x, y, q / s[-1])]
    return unary_union([MultiPoint(list(a.exterior.coords) + list(b.exterior.coords)).convex_hull
                        for a, b in zip(discs, discs[1:])])


def spline(ctrl, n=24):
    """Centripetal-ish Catmull-Rom through the control points."""
    p = np.asarray(ctrl, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2
                              + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(p[-2])
    return np.array(out)


def bezier(a, b, c, d, n=40):
    t = np.linspace(0, 1, n)[:, None]
    a, b, c, d = (np.asarray(k, float) for k in (a, b, c, d))
    return (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t ** 2 * c + t ** 3 * d


def coil(p, heading, r0, turn=1, sweep=400, r1=1.2):
    """Log spiral from p; turn +1 = counter-clockwise."""
    n = 90
    th = np.linspace(0, math.radians(sweep), n)
    r = r0 * (r1 / r0) ** (th / th[-1])
    pts = [np.array(p, float)]
    h = math.radians(heading)
    for i in range(1, n):
        ds = r[i] * (th[i] - th[i - 1])
        a = h + turn * (th[i] + th[i - 1]) / 2
        pts.append(pts[-1] + ds * np.array([math.cos(a), math.sin(a)]))
    return np.array(pts)


def at(path, t):
    """Point and heading (deg) at fraction t of a polyline."""
    path = np.asarray(path)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(path, axis=0).T))])
    q = t * s[-1]
    i = min(int(np.searchsorted(s, q, side="right")) - 1, len(path) - 2)
    f = (q - s[i]) / max(s[i + 1] - s[i], 1e-9)
    d = path[i + 1] - path[i]
    return path[i] + f * d, math.degrees(math.atan2(d[1], d[0]))


def scroll(p, heading, r0, turn=1, sweep=400, r1=1.2, w=(2.0, 1.1), ball=1.15, h=1.6, lead=None):
    """A volute with a ball in its eye; lead = path points drawn before the coil."""
    R = Relief()
    c = coil(p, heading, r0, turn, sweep, r1)
    path = c if lead is None else np.vstack([np.asarray(lead)[:-1], c])
    R.add(stroke(path, list(w)), h, w[0] * 0.5)
    R.add(Point(*path[-1]).buffer(ball), h + 0.2, ball)
    return R


# ---------------------------------------------------------------- leaves
def leaf_poly(p, heading, length, width, bend=0.0, peak=0.42):
    """Pointed leaf; bend = total turning in degrees (+ = left)."""
    n = 26
    t = np.linspace(0, 1, n)
    a = np.radians(heading + bend * t)
    ds = length / (n - 1)
    x = p[0] + np.concatenate([[0], np.cumsum(np.cos(a[:-1]) * ds)])
    y = p[1] + np.concatenate([[0], np.cumsum(np.sin(a[:-1]) * ds)])
    k = math.log(0.5) / math.log(peak)
    wd = 0.28 * width * (1 - t) ** 0.7 + 0.86 * width * np.sin(np.pi * t ** k) ** 1.1
    wd = np.minimum(wd, width) / 2
    nx, ny = -np.sin(a), np.cos(a)
    L = np.column_stack([x + nx * wd, y + ny * wd])
    Rr = np.column_stack([x - nx * wd, y - ny * wd])[::-1]
    return Polygon(np.vstack([L, Rr])).buffer(0).buffer(0.25).buffer(-0.05)


def leaf(p, heading, length, width, bend=0.0, h=1.5, over=True):
    return Relief().add(leaf_poly(p, heading, length, width, bend), h, max(width * 0.42, 0.6), over)


def frond(p, heading, length, bend, w=2.3, h=1.6):
    """Rococo leaflet: leaves the stem as a thin tail, swells, and curls over to a round tip."""
    n = 30
    t = np.linspace(0, 1, n)
    a = np.radians(heading + bend * t ** 1.5)
    ds = length / (n - 1)
    pts = np.column_stack([p[0] + np.concatenate([[0], np.cumsum(np.cos(a[:-1]) * ds)]),
                           p[1] + np.concatenate([[0], np.cumsum(np.sin(a[:-1]) * ds)])])
    return Relief().add(stroke(pts, [1.0, 1.25, 0.8 * w, w, 0.95 * w, 0.62 * w]), h, w * 0.5)


def frond_at(path, t, side, length, bend=95, w=2.2, h=1.6, off=22):
    """Frond growing from a stem; side +1 = left of travel, curling away from the stem."""
    p, a = at(path, t)
    return frond(p, a + side * off, length, side * bend, w, h)


def branch(path, t, side, r0, sweep=390, w=(1.7, 1.1), h=1.6, off=14, r1=1.15, ball=1.2):
    """Side volute growing from a stem and coiling away from it."""
    p, a = at(path, t)
    return scroll(p, a + side * off, r0, side, sweep, r1, w, ball, h)


def acanthus(p, heading, size, bend=0.0, lobes=2, h=1.7, spread=52):
    """Lobed leaf: side lobes first, the middle one lying on top."""
    R = Relief()
    for i in range(lobes):
        f = (lobes - i) / lobes
        L = size * (0.50 + 0.18 * (1 - f))
        base = np.array(p) + size * 0.17 * (i) * np.array([math.cos(math.radians(heading)),
                                                         math.sin(math.radians(heading))])
        for sd in (1, -1):
            R.add(leaf_poly(base, heading + sd * spread * (0.6 + 0.45 * f), L, size * 0.24,
                            sd * -20 + sd * 62 * f), h * 0.78, size * 0.1, True)
    R.add(leaf_poly(p, heading, size, size * 0.30, bend), h, size * 0.13, True)
    return R


def fleur(p, size, h=1.6, deg=0.0, tail=True):
    """Fleur-de-lis, `size` tall, centred on its band."""
    R = Relief()
    s = size
    side = spline([(0.03, -0.02), (0.13, 0.17), (0.27, 0.28), (0.40, 0.20), (0.36, 0.06), (0.27, 0.08)])
    arm = Relief().add(stroke(side * s, [0.12 * s, 0.17 * s, 0.17 * s, 0.13 * s, 0.10 * s]), h * 0.9, 0.08 * s)
    R.extend(arm.sym())
    if tail:
        for sd in (1, -1):
            R.add(leaf_poly((0, -0.05 * s), -90 + sd * 32, 0.30 * s, 0.13 * s, sd * 50), h * 0.75, 0.06 * s)
        R.add(leaf_poly((0, -0.03 * s), -90, 0.42 * s, 0.16 * s), h * 0.85, 0.07 * s, True)
    R.add(leaf_poly((0, -0.02 * s), 90, 0.66 * s, 0.25 * s, 0, 0.36), h, 0.11 * s, True)
    R.add(stroke([(-0.17 * s, 0), (0.17 * s, 0)], max(0.12 * s, 1.0)), h * 1.05, 0.05 * s, True)
    return R.placed(p[0], p[1], deg)


def rose(p, size, h=2.4, deg=0.0, seed_twist=17):
    """Open garden rose, `size` across, petals painted from the outside in."""
    R = Relief()
    r = size / 2
    rings = [(5, 0.62, 0.42, 0.50, 0), (5, 0.42, 0.36, 0.68, 36), (4, 0.25, 0.27, 0.84, 20)]
    for n, dist, pr, hh, off in rings:
        for k in range(n):
            a = math.radians(deg + off + seed_twist + 360 * k / n)
            c = Point(0, 0).buffer(pr * r, 32)
            c = affine_transform(c, [0.86, 0, 0, 1.12, 0, 0])
            ca, sa = math.cos(a), math.sin(a)
            c = affine_transform(c, [ca, -sa, sa, ca, p[0] + dist * r * ca, p[1] + dist * r * sa])
            R.add(c, h * hh, 0.9, True)
    R.add(Point(*p).buffer(0.25 * r), h * 0.94, 0.8, True)
    sp = coil((p[0] + 0.12 * r, p[1]), 90 + deg, 0.13 * r, 1, 250, 0.10 * r)
    R.add(stroke(sp, 0.9), h * 1.08, 0.45, True)
    return R


# ---------------------------------------------------------------- tracery
def arch_path(uc, w, v0, vs, k=1.0, n=26):
    """Pointed arch: legs from v0 to the springing vs, arcs of radius k*w."""
    r = k * w
    top = math.acos((r - w / 2) / r)
    a = np.linspace(0, top, n)
    right = np.column_stack([uc + w / 2 - r + r * np.cos(a), vs + r * np.sin(a)])
    left = right[::-1].copy()
    left[:, 0] = 2 * uc - left[:, 0]
    return np.vstack([[(uc + w / 2, v0)], right, left[1:], [(uc - w / 2, v0)]])


def arch(uc, w, v0, vs, k=1.0, width=1.4, h=1.4, cusps=True):
    R = Relief().add(LineString(arch_path(uc, w, v0, vs, k)).buffer(width / 2, cap_style="flat", join_style="mitre"),
                     h, width * 0.5)
    if cusps:   # solid cusp plates: the arch head minus a three-lobed opening
        r = k * w
        rise = math.sqrt(r ** 2 - (r - w / 2) ** 2)
        inner = Polygon(arch_path(uc, w, v0, vs, k))
        rl = 0.27 * w
        op = unary_union([Point(uc, vs + 0.52 * rise).buffer(rl, 32),
                          Point(uc - 0.235 * w, vs + 0.06 * rise).buffer(rl, 32),
                          Point(uc + 0.235 * w, vs + 0.06 * rise).buffer(rl, 32),
                          Polygon([(uc - 0.17 * w, vs + 0.5 * rise), (uc + 0.17 * w, vs + 0.5 * rise), (uc, vs + 0.93 * rise)]),
                          box(uc - w, v0 - 1, uc + w, vs + 0.03 * rise)])
        R.add(inner.difference(op).buffer(-0.12).buffer(0.32), h * 0.72, 0.45)
    return R


def foil(p, r, n=4, width=1.1, h=1.3, deg=45, solid=False):
    lob = unary_union([Point(p[0] + 0.55 * r * math.cos(math.radians(deg + 360 * k / n)),
                             p[1] + 0.55 * r * math.sin(math.radians(deg + 360 * k / n))).buffer(0.47 * r, 24)
                       for k in range(n)]).union(Point(*p).buffer(0.35 * r))
    if solid:
        return Relief().add(lob, h, 0.3 * r)
    return Relief().add(lob.difference(lob.buffer(-width)), h, width * 0.5)


def bead(path, width=1.6, h=1.4, closed=False):
    g = Polygon(path).exterior if closed else LineString(path)
    return Relief().add(g.buffer(width / 2, join_style="round"), h, width * 0.5)


def ring_ellipse(p, a, b, width, h):
    c = affine_transform(Point(0, 0).buffer(1, 64), [a, 0, 0, b, p[0], p[1]])
    return Relief().add(c.buffer(width).difference(c), h, width * 0.5)


# ---------------------------------------------------------------- 2D look
def shade(relief, panel, bounds, clip=None, hmax=None, step=0.12):
    """Hill-shaded picture of a relief on its black panel, for tuning the artwork."""
    u, v, D, H = relief.field(bounds, step, clip, hmax, ss=2)
    U, V = np.meshgrid(u, v, indexing="ij")
    on = D > 0
    z = np.where(on, H, 0)
    gx, gy = np.gradient(z, step)
    n = 1 / np.sqrt(1 + gx ** 2 + gy ** 2)
    lum = np.clip((0.45 * gx - 0.55 * gy + 0.75) * n, 0.12, 1.3)
    img = np.zeros(z.shape + (3,))
    img[...] = 0.80
    img[contains_xy(panel, U, V)] = (0.13, 0.13, 0.14)
    pk = np.array([1.0, 0.12, 0.55])
    img[on] = np.clip(pk * lum[on][:, None] + 0.25 * np.clip(lum[on][:, None] - 0.85, 0, 1), 0, 1)
    return (np.clip(img, 0, 1).transpose(1, 0, 2)[::-1] * 255).astype(np.uint8)
