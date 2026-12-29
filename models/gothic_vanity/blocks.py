"""Drop-in brush blocks: each black step is an open box, and a block with the holes in it drops in.

Every block has the same outside, so any layout fits either step.  Layouts live in params.json
("layouts": name -> [x, y, width, depth] per hole, mm from the middle of the block; +y = back).
Pure 2D: functions return [(polygon, first layer, last layer)] stacks, LAYER high each.
Printed upright: black, then ONE swap to pink for the rims."""
import shapely
from shapely.affinity import scale as sscale
from shapely.geometry import Point, box
from shapely.ops import unary_union

from panels import G, P

LAYER = 0.2
BASE = 1.2                                       # floor under the brushes
LIP, LID = 1.6, 1.6                              # the lid overhangs the plug this much, 45 degrees under it
CX = 17.9                                        # middle of both blocks
HX, HY = 34.0, 13.55                             # half size of the lid
CY = {"front": G.BLOCK_Y + G.T + 0.15 + HY, "rear": G.STEP_Y + G.T + 0.15 + HY}
TOP = {"front": G.Z_LOW, "rear": G.Z_HIGH}
POST = (G.XC - CX, G.YC - CY["rear"], 9.3)       # corner notch that clears the rear post and its finial
N = round((P["receptacle_depth_mm"] - 2.0 + BASE) / LAYER)      # layers of black; the rims add 2 mm
RIM_N, RIM = 10, [2.2, 2.35, 2.5, 2.5, 2.45, 2.4, 2.25, 2.05, 1.8, 1.3]     # flare of the rim per layer
ARC = (-28.97, 28.93)                             # width of that nose
WALL = 1.0                                       # least plastic round a hole


REACH = G.T + 0.15                               # the lid runs this far over the arcade in front of it and holds it down


def reach(k, grow=0.0):
    """How far layer k reaches over the arcade: flush at the lid, 45 degrees back underneath."""
    return REACH - LAYER * max(0, N - round(LID / LAYER) - 1 - k) + grow


def over(k, grow=0.0):
    """Layer k of the nose, or None below it."""
    r = reach(k)
    return box(ARC[0] - grow, -HY - r - grow, ARC[1] + grow, 0) if r > 0.05 - LIP else None


def nosed(a, b, grow=0.0):
    """Split layers a..b into runs with the same nose: [(nose or None, from, to)]."""
    first = next((k for k in range(a, b) if over(k) is not None), b)
    flat = N - round(LID / LAYER) - 1
    cuts = sorted({a, b} | set(range(first, min(b, flat + 1))) | ({first} if a <= first <= b else set()))
    return [(over(c, grow), c, d) for c, d in zip(cuts, cuts[1:])]


def _snap(q):
    return shapely.set_precision(q, 0.001).simplify(0.002)


def lid(inset=0.0):
    """Outside of the block at the lid, or `inset` smaller all round."""
    s = box(-HX, -HY, HX, HY).difference(Point(POST[:2]).buffer(POST[2], 48))
    s = s.buffer(-1.2, 16).buffer(1.2, 16)
    return s.buffer(-inset, 16) if inset else s


def hole(h, grow=0.0):
    x, y, w, d = h
    c = P["opening_comp_mm"] / 2 + grow
    return sscale(Point(x, y).buffer(1, 32), w / 2 + c, d / 2 + c, origin=(x, y))


def flare(k, holes):
    """How wide the rim of hole k may be: full, or half the way to its neighbours and the lid's edge."""
    h = hole(holes[k])
    gaps = [h.distance(hole(q)) / 2 - 0.2 for i, q in enumerate(holes) if i != k] + [h.distance(lid().exterior) - 0.1]
    return min([RIM[2]] + gaps)


def problems(holes):
    """Reasons why a layout cannot be printed (empty = fine)."""
    out, plug = [], lid(LIP)
    for k, h in enumerate(holes):
        if not plug.contains(hole(h, WALL - 0.01)):
            out.append(f"hole {k + 1} is too close to the outside")
        out += [f"holes {k + 1} and {i + 1} are too close" for i in range(k) if hole(h).distance(hole(holes[i])) < WALL - 0.01]
    return out


def _outside():
    """(inset, first, last) from the bottom up: plug, 45 degree lip, lid."""
    a, b = N - round((LID + LIP) / LAYER), N - round(LID / LAYER)
    return [(LIP, 0, a)] + [(LIP - LAYER * (k - a + 1), k, k + 1) for k in range(a, b - 1)] + [(0.0, b - 1, N)]


def black(holes):
    cut, floor = unary_union([hole(h) for h in holes]), round(BASE / LAYER)
    out = [(lid(LIP), 0, floor)]
    for i, a, b in _outside():
        out += [(_snap(lid(i).union(n) if n else lid(i)).difference(cut), c, d) for n, c, d in nosed(max(a, floor), b)]
    return out


def pink(holes):
    out = []
    for k in range(RIM_N):
        rings = [hole(h, RIM[k] * flare(i, holes) / RIM[2]).difference(hole(h, 0.3 if k == RIM_N - 1 else 0.0)) for i, h in enumerate(holes)]
        out.append((unary_union(rings), N + k, N + k + 1))
    return out


def pocket(step):
    """What the body loses, in block coordinates: loose all round and under the lip, so the block stands on its floor."""
    out = []
    for i, a, b in _outside():
        s = lid(i).buffer(0.2 if i else 0.15, 16)
        if i < 0.7:                              # no paper-thin wall next to the side panel or the post
            s = s.union(box(HX - 3, -HY - 0.15, HX + 2, HY - 7 if step == "rear" else HY + 0.15).difference(Point(POST[:2]).buffer(POST[2] - 0.15, 48)))
            if step == "rear":
                s = s.union(Point(POST[:2]).buffer(POST[2], 48).difference(box(-99, HY + 0.15, 99, 99)))
        for n, c, d in nosed(max(0, a - 1) if a else 0, b, 0.15):
            out.append((s.union(n) if n else s, c, d if d < N else N + 60))
    return out
