"""Separate edge trim for flat panels: a V ridge on the panel's edge sits in a V groove of the trim.

Both parts print flat, back down, without supports: the V is stepped at the layer height.  Everything
is pure 2D: each function returns [(polygon, layer number)], each to be extruded one LAYER.
`body` = full outer shape (its outer edge stays where it is), `window` = where the edge is trimmed."""
import math

import shapely
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

LAYER = 0.2
BAND, DEPTH = 2.4, 1.2          # width of the trim seen from the front; depth of the V
KEY_NECK, KEY_WIDE, KEY_L = 4.0, 6.4, 3.0   # dovetail key on a frame's foot: neck, widest, length past the band
KEY_H = 6                       # its height in layers from the back face; the pocket is one layer higher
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


def key(p, n, grow=0.0):
    """Dovetail key from outer edge point p along the inward normal n."""
    e = (-n[1], n[0])
    at = lambda a, b: (p[0] + n[0] * a + e[0] * b, p[1] + n[1] * a + e[1] * b)
    a0, a1, w0, w1 = BAND, BAND + KEY_L, KEY_NECK / 2, KEY_WIDE / 2
    q = Polygon([at(a0 - 1, -w0), at(a0, -w0), at(a1, -w1), at(a1, w1), at(a0, w0), at(a0 - 1, w0)])
    return q.buffer(grow, join_style="mitre") if grow else q


def panel_slabs(outline, body, window, t, keys=(), plain=Polygon(), clear=0.1):
    """The panel with its trimmed edge cut back to the ridge.  Inside `plain` the edge is flat, so a frame's
    legs can pass and swing backwards there; the back face has pockets for the keys on its feet."""
    out = []
    for k in range(round(t / LAYER)):
        w = (k + 0.5) * LAYER
        ridge = body.difference(_in(body, BAND - _v(w, t))).union(body.difference(_in(body, BAND)).intersection(plain))
        q = outline.difference(ridge.intersection(window))
        if keys and k <= KEY_H:
            q = q.difference(unary_union([key(p, n, clear) for p, n in keys]))
        out.append((_clean(q), k))
    return out


def trim_slabs(body, window, t, h, keys=(), plain=Polygon(), clear=0.1, r=0.8, ease=0.4):
    """The trim: outer edge eased at the back, rounded over at the front, h proud of the panel."""
    out, top = [], t + h
    win = window.buffer(-clear, join_style="mitre")
    for k in range(round(top / LAYER)):
        w = (k + 0.5) * LAYER
        ins = max(0.0, ease - w) if w < t else r - math.sqrt(max(0.0, r * r - max(0.0, w - (top - r)) ** 2))
        groove = _v(t / 2 + max(0.0, abs(w - t / 2) - clear), t) + clear if w < t else ins
        q = _in(body, ins).difference(_in(body, BAND - groove))
        if w < t:
            leg = _in(body, ins).difference(_in(body, BAND - clear)).intersection(plain)
            q = q.difference(plain).union(leg)
        q = q.intersection(win)
        if keys and k < KEY_H:
            q = q.union(unary_union([key(p, n) for p, n in keys]))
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
