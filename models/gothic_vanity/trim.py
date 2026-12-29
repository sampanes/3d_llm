"""Separate edge trim for flat panels: a V ridge on the panel's edge sits in a V groove of the trim.

Both parts print flat, back down, without supports: the V is stepped at the layer height.  Everything
is pure 2D: each function returns [(polygon, layer number)], each to be extruded one LAYER.
`body` = full outer shape (its outer edge stays where it is), `window` = where the edge is trimmed."""
import math

from shapely.geometry import Point
from shapely.ops import unary_union

LAYER = 0.2
BAND, DEPTH = 2.4, 1.2          # width of the trim seen from the front; depth of the V
BUMP_R, BITE = 1.2, 0.3         # click bumps: radius, how far they bite into the ridge


def _v(w, t):
    return DEPTH * max(0.0, 1 - abs(w - t / 2) / (t / 2))


def _in(body, d):
    return body.buffer(-d, 24) if d > 1e-9 else body


def _clean(q):
    """No slivers or hair-short edges, so the stacked slabs export watertight."""
    return q.buffer(-0.01, join_style="mitre").buffer(0.01, join_style="mitre").simplify(0.004)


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


def ridge_tip(edge_point, n):
    """Point on the tip of the ridge, from a point on the outer edge."""
    return edge_point[0] + n[0] * (BAND - DEPTH), edge_point[1] + n[1] * (BAND - DEPTH)
