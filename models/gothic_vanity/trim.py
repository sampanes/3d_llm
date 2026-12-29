"""Separate edge trim for flat panels: a V ridge on the panel's edge sits in a V groove of the trim.

Both parts print flat, back down, without supports: the V is stepped at the layer height.  Everything
is pure 2D: each function returns [(polygon, layer number)], each to be extruded one LAYER.
`body` = full outer shape (its outer edge stays where it is), `window` = where the edge is trimmed."""
import math

import numpy as np
import shapely
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

LAYER = 0.2
BAND, DEPTH = 2.4, 1.2          # width of the trim seen from the front; depth of the V
BUMP_R, BITE = 1.2, 0.3         # click bumps: radius, how far they bite into the ridge
TAB_W, TAB_L, TAB_H = 4.0, 3.5, 8   # push-in tabs: width, length past the band, height in layers (from the back face)
RIB_R, RIB = 0.6, 0.15          # crush ribs on the tab's flanks: radius, how far they stand proud


def _v(w, t):
    return DEPTH * max(0.0, 1 - abs(w - t / 2) / (t / 2))


def _in(body, d):
    return body.buffer(-d, 24) if d > 1e-9 else body


def _clean(q):
    """No slivers or hair-short edges, so the stacked slabs export watertight."""
    q = q.buffer(-0.01, join_style="mitre").buffer(0.01, join_style="mitre").simplify(0.01)
    return shapely.set_precision(q, 0.001)


def _bump(p, n, grow=0.0):
    """Disc whose crown stands BITE proud of the ridge tip at p; n = inward unit normal."""
    k = BITE - BUMP_R
    return Point(p[0] + n[0] * k, p[1] + n[1] * k).buffer(BUMP_R + grow, 32)


def panel_slabs(outline, body, window, t, bumps=(), clear=0.1):
    """The panel with its trimmed edge cut back to the ridge, and notches for the bumps."""
    out = []
    for k in range(round(t / LAYER)):
        w = (k + 0.5) * LAYER
        q = outline.difference(body.difference(_in(body, BAND - _v(w, t))).intersection(window))
        if bumps and abs(w - t / 2) < 0.55:
            q = q.difference(unary_union([_bump(p, n, clear) for p, n in bumps]))
        out.append((_clean(q), k))
    return out


def trim_slabs(body, window, t, h, bumps=(), clear=0.1, r=0.8, ease=0.4):
    """The trim: outer edge eased at the back, rounded over at the front, h proud of the panel."""
    out, top = [], t + h
    win = window.buffer(-clear, join_style="mitre")
    for k in range(round(top / LAYER)):
        w = (k + 0.5) * LAYER
        ins = max(0.0, ease - w) if w < t else r - math.sqrt(max(0.0, r * r - max(0.0, w - (top - r)) ** 2))
        groove = _v(t / 2 + max(0.0, abs(w - t / 2) - clear), t) + clear if w < t else ins
        q = _in(body, ins).difference(_in(body, BAND - groove)).intersection(win)
        if bumps and abs(w - t / 2) < 0.35:
            q = q.union(unary_union([_bump(p, n) for p, n in bumps]).intersection(_in(body, 0.6)))
        out.append((_clean(q), k))
    return out


def tab(p, d, grow=0.0, ribs=0.0):
    """Tab from edge point p along the push direction d (unit), `grow` wider all round, with crush ribs."""
    s, e = (-d[1], d[0]), BAND + TAB_L
    at = lambda a, b: (p[0] + d[0] * a + s[0] * b, p[1] + d[1] * a + s[1] * b)
    w = TAB_W / 2 + grow
    q = Polygon([at(-2, -w), at(e + grow - 0.6, -w), at(e + grow, -w + 0.6), at(e + grow, w - 0.6), at(e + grow - 0.6, w), at(-2, w)])
    if ribs:
        k = TAB_W / 2 + ribs - RIB_R
        q = q.union(unary_union([Point(at(a, b)).buffer(RIB_R, 24) for a in (e - 2.4, e - 1.1) for b in (-k, k)]))
    return q


def with_tabs(slabs, body, tabs, ribs=RIB):
    """Trim slabs plus their push-in tabs, which lie on the bed: no overhang."""
    add = unary_union([tab(p, d, 0, ribs) for p, d in tabs]).intersection(_in(body, 0.6)) if tabs else None
    return [(_clean(q.union(add)) if tabs and k < TAB_H else q, k) for q, k in slabs]


def with_sockets(slabs, tabs, clear):
    """Panel slabs with the sockets for the tabs: open at the back, one layer of air above the tab."""
    cut = unary_union([tab(p, d, clear) for p, d in tabs]) if tabs else None
    return [(_clean(q.difference(cut)) if tabs and k <= TAB_H else q, k) for q, k in slabs]


def toed_in(slabs, toe, y_top, y_tip):
    """A U frame as printed: legs bent inwards by `toe` at the bumps, following the bending line of a
    cantilever, so they lie straight and press on the panel once the frame is on."""
    def move(xy):
        u = np.clip((y_top - xy[:, 1]) / (y_top - y_tip), 0, None)
        f = np.where(u < 1, (3 * u ** 2 - u ** 3) / 2, 1.5 * u - 0.5)
        return np.column_stack([xy[:, 0] - np.sign(xy[:, 0]) * toe * f, xy[:, 1]])
    return [(_clean(shapely.transform(shapely.segmentize(q, 1.0), move)), k) for q, k in slabs]


def ridge_tip(edge_point, n):
    """Point on the tip of the ridge, from a point on the outer edge."""
    return edge_point[0] + n[0] * (BAND - DEPTH), edge_point[1] + n[1] * (BAND - DEPTH)
