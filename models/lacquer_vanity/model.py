"""Lacquer vanity: the gothic_vanity organizer in a Chinese lacquerware style.

Only the ornament is new.  Joints, slots, brush blocks and twist locks come unchanged from ../gothic_vanity, so
blocks, liners and plates fit both.  The overrides sit at import level because the carving workers import this file.
Three filaments, still two swaps: BASE (black), CARVING (gold, on the panels), TRIM (red: edges, rims, toppers)."""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "gothic_vanity"), str(HERE.parents[1])]
import importlib.util  # noqa: E402

import panels as pn  # noqa: E402
from panels import G, P  # noqa: E402
from scripts import ornament as o  # noqa: E402

_s = importlib.util.spec_from_file_location("gothic_model", HERE.parent / "gothic_vanity" / "model.py")
md = importlib.util.module_from_spec(_s)
sys.modules["gothic_model"] = md
_s.loader.exec_module(md)

ART = HERE / "art"
md.OUT = HERE / "output"
md.ASM, md.PRT = md.OUT / "asm", md.OUT / "print"
# how each picture sits on its panel: shrunk about a point so that it clears the edge trim
PLACE = {"front": dict(symmetric="left", scale=0.94, about=(0, pn.GEM_Z)),
         "side": dict(scale=0.95, about=(12, 40)),
         "wall": dict(symmetric="left", scale=0.93, about=(0, 50)),
         "back": dict(symmetric="left", scale=0.95, about=(0, 50))}
_gothic_artwork = pn._artwork


def _artwork(key):
    outline, clip, _, beads, hmax = _gothic_artwork(key)
    return outline, clip, [dict(path=ART / f"{key}.png", **PLACE[key])], beads, hmax


def key_fret(x0, z0, n, p=2.1, w=1.15, h=1.4):
    """n square spirals standing on a common base line, pitch p between the lines."""
    R = o.Relief()
    line = lambda pts: R.add(o.LineString(pts).buffer(w / 2, cap_style="square", join_style="mitre"), h, w * 0.4)
    line([(x0, z0), (x0 + 5 * p * n - p, z0)])
    for k in range(n):
        q = [(0, 0), (0, 4), (4, 4), (4, 1), (1, 1), (1, 3), (3, 3), (3, 2), (2, 2)]
        line([(x0 + 5 * p * k + a * p, z0 + b * p) for a, b in q[:-1]])
    return R


def blossom(c, r, h=1.4):
    """Plum blossom in a ring."""
    R = o.ring_ellipse(c, r - 1.2, r - 1.2, 1.2, h)
    for k in range(5):
        a = math.radians(90 + 72 * k)
        R.add(Point(c[0] + 0.40 * r * math.cos(a), c[1] + 0.40 * r * math.sin(a)).buffer(0.25 * r, 32), h, 0.2 * r, True)
    return R.add(Point(*c).buffer(0.16 * r), h, 0.6, True)


def fascia(low=True):
    x0, x1 = pn.FASCIA_X
    z0, z1 = (G.FT, G.Z_LOW) if low else (G.Z_LOW, G.Z_HIGH)
    outline, uc, zc = box(x0, z0, x1, z1), (x0 + x1) / 2, z1 - 9.6
    H = key_fret(8.6, zc - 4.2, 2)
    R = H.sym().placed(uc, 0)
    R.extend(blossom((uc, zc), 6.4))
    return outline, R, outline.buffer(-0.35)


def valance():
    """A ruyi cloud head and two small lappets hanging from the oval rims (v = 0 at the rim)."""
    R = o.Relief()
    u = np.linspace(-20, 20, 61)
    low = -2.1 * np.clip(1 - (np.abs(u) / 20) ** 2.5, 0, 1) + 0.25
    R.add(Polygon(np.vstack([[(-20, 0.8), (20, 0.8)], np.column_stack([u, low])[::-1]])), 1.0, 0.8)
    head = unary_union([Point(0, -9.6).buffer(3.7, 32), Point(-4.3, -6.6).buffer(3.2, 32), Point(4.3, -6.6).buffer(3.2, 32),
                        Polygon([(-7, -0.5), (7, -0.5), (5, -7), (-5, -7)])])
    R.add(head, 0.7, 0.6)
    R.add(head.difference(head.buffer(-1.3)).intersection(box(-9, -14, 9, -2.4)), 1.2, 0.6)      # raised rim
    R.add(Point(0, -6.9).buffer(1.5, 32), 1.2, 1.2)
    H = o.Relief()
    H.add(Point(11.8, -3.6).buffer(2.7, 32).union(box(9.4, -3.6, 14.2, 0)), 1.2, 1.0)
    R.extend(H.sym())
    return R


def pagoda():
    """Rear topper: round collar with the twist lock, then two square roofs with lifted corners.  Undersides reach
    about 55 degrees in small spots, so it prints standing up without support."""
    r = md.smooth_profile([(0, 8.3), (2.4, 8.3), (3.2, 7.3), (3.8, 5.8), (6.4, 5.6), (9.3, 8.35), (9.8, 8.35), (10.5, 7.3), (12.2, 5.2),
                           (14.2, 3.7), (16.6, 3.5), (18.9, 5.6), (19.3, 5.6), (19.9, 4.8), (21.2, 3.0), (22.8, 1.5), (23.6, 1.2),
                           (24.8, 2.0), (25.4, 2.0), (26.6, 1.1), (29.0, 0.5)])

    def rad(th, z):
        k = np.clip((z - 3.2) / 0.6, 0, 1) * np.clip((23.4 - z) / 0.8, 0, 1)
        square = 1 / np.maximum(np.abs(np.cos(th)), np.abs(np.sin(th)))
        return float(r(z)) * (1 - k + k * np.minimum(square, 1.36))
    s = md.loft(np.linspace(0, 29, 146), rad)

    def lift(v):
        x, y, z = v
        e, up = (8.35, 1.9) if z < 14.6 else (5.6, 1.3)
        return x, y, z + (up * (abs(x * y) / e ** 2) ** 2 if z > 3.8 else 0)
    return s.warp(lift)


def lotus(h):
    """Tip of a front post: a closed lotus bud."""
    f = h / 17.8
    r = md.smooth_profile([(z * f, q) for z, q in [(0, 4.7), (1.0, 4.7), (2.0, 3.6), (3.0, 3.1), (5.6, 4.6), (7.2, 4.9), (9.4, 4.3), (12.0, 2.5),
                                                   (13.6, 1.3), (14.3, 1.2), (15.3, 1.8), (16.2, 1.5), (17.8, 0.5)]])

    def rad(th, z):
        k = np.clip((z / f - 3) / 1.5, 0, 1) * np.clip((13 - z / f) / 3, 0, 1)
        return float(r(z)) * (1 - 0.14 * k * (1 - np.abs(np.cos(4 * th))))
    return md.loft(np.linspace(0, h, 110), rad)


def finial(rb, h, hole=True):
    return pagoda() - md.stud_hole() if hole else lotus(h)


pn._artwork, pn.fascia, pn.valance = _artwork, fascia, valance
md.finial = finial
md.flute = lambda th, amt: 0 * th            # smooth lacquered posts
md.reed = lambda th, z: 0 * th


def crop():
    """Cut the generated sheet (refs/relief_sheet.png) into one picture per panel."""
    from PIL import Image
    im = Image.open(HERE / "refs" / "relief_sheet.png").convert("L")
    for k, b in {"front": (0, 0, 724, 514), "side": (741, 0, 1432, 514), "wall": (0, 529, 724, 1042), "back": (741, 529, 1186, 1042)}.items():
        im.crop(b).save(ART / f"{k}.png")


if __name__ == "__main__":
    if "--crop" in sys.argv:
        crop()
    else:
        md.main()
