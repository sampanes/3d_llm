"""Shelf legs: two free-standing end frames; a board sits on top, its end between two lips.

Axes: x across the board's depth (front to back of the shelf), y along the shelf, z up.
Each frame (printed upright, as it stands; both fit on one plate):
  posts    two legs under the lips, leg_w x post_d, flaring at 45 deg to feet foot_d long in y
           so a frame stands on its own and the shelf resists tipping along its length.
  web      a web_t plate in the frame's plane: rail plus pointed-arch gussets down to the legs
           (roof steeper than 45 deg, so the opening prints without a bridge).
  flange   the rail's top, flange_d deep in y, with 45 deg chamfers under it to the web; the
           board's underside rests on it at underside_z.
  lips     up from the flange's ends; the board drops in between them. Two vertical crush ribs
           on each lip's inner face give the light squeeze (gap = depth + gap_clear, ribs
           rib_proud each).

Writes output/shelf_leg.stl (one frame), output/shelf_legs_plate.stl (two, as on the plate)
and output/shelf_legs.png. Run: .venv\\Scripts\\python.exe models\\shelf_legs\\model.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import trimesh
from shapely.geometry import Polygon, box as sbox

HERE = Path(__file__).resolve().parent
OUT = HERE / "output"
P = json.loads((HERE / "params.json").read_text())

D = P["board_depth_mm"]
ZR = P["underside_z_mm"]
GI = D + P["gap_clear_mm"]              # lip-to-lip gap before the ribs
XO = GI / 2 + P["lip_t_mm"]             # outer half width
XL = XO - P["leg_w_mm"]                 # leg inner face
APEX = ZR - P["apex_below_top_mm"]
SPRING = APEX - XL * P["roof_slope"]
BED = 256.0


def union(ms):
    return trimesh.boolean.union(ms, engine="manifold")


def diff(a, b):
    return trimesh.boolean.difference([a, b], engine="manifold")


def ext_xz(poly, y0, y1):
    """Polygon in (x, z), extruded over y0..y1."""
    m = trimesh.creation.extrude_polygon(poly, y1 - y0)
    m.apply_transform(np.array([[1, 0, 0, 0], [0, 0, -1, y1], [0, 1, 0, 0], [0, 0, 0, 1.0]]))
    return m


def ext_yz(poly, x0, x1):
    """Polygon in (y, z), extruded over x0..x1."""
    m = trimesh.creation.extrude_polygon(poly, x1 - x0)
    m.apply_transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]]))
    return m


def opening():
    """Between the legs: straight up to SPRING, then a pointed roof to APEX; the spring corners
    rounded (slopes stay between vertical and the roof's)."""
    o = Polygon([(-XL, -20), (XL, -20), (XL, SPRING), (0, APEX), (-XL, SPRING)])
    r = P["spring_fillet_mm"]
    rounded = o.buffer(-r, join_style=1).buffer(r, join_style=1)
    keep = o.intersection(sbox(-XO, SPRING + 2 * r, XO, APEX + 1))   # sharp apex: no flat roof
    bottom = o.intersection(sbox(-XO, -20, XO, SPRING - r))
    return rounded.union(keep).union(bottom)


def web():
    full = Polygon([(-XO, 0), (XO, 0), (XO, ZR), (-XO, ZR)])
    t = P["web_t_mm"] / 2
    w = full.difference(opening()).simplify(0.05)   # drops the near-duplicate seam points
    m = ext_xz(w, -t, t)
    m.merge_vertices()
    return m


def post(sign):
    pd, fd, fh = P["post_d_mm"] / 2, P["foot_d_mm"] / 2, P["foot_h_mm"]
    side = Polygon([(-fd, 0), (fd, 0), (fd, fh), (pd, fh + fd - pd), (pd, ZR),
                    (-pd, ZR), (-pd, fh + fd - pd), (-fd, fh)])
    x0, x1 = sorted((sign * XO, sign * XL))
    return ext_yz(side, x0, x1)


def flange():
    fd, ft, wt = P["flange_d_mm"] / 2, P["flange_t_mm"], P["web_t_mm"] / 2
    ch = fd - wt
    side = Polygon([(-wt, ZR - ft - ch), (wt, ZR - ft - ch), (fd, ZR - ft), (fd, ZR),
                    (-fd, ZR), (-fd, ZR - ft)])
    return ext_yz(side, -XO, XO)


def lip(sign):
    fd, h = P["flange_d_mm"] / 2, P["lip_h_mm"]
    c = 2.0                                   # entry chamfer on the inner top edge
    a, b = GI / 2, XO
    prof = Polygon([(a, ZR - 1), (b, ZR - 1), (b, ZR + h), (a + c, ZR + h), (a, ZR + h - c)])
    if sign < 0:
        prof = Polygon([(-x, z) for x, z in prof.exterior.coords])
    m = ext_xz(prof, -fd, fd)
    ribs = []
    rp = P["rib_proud_mm"]
    for y in (-fd / 2, fd / 2):
        cyl = trimesh.creation.cylinder(radius=1.0, height=h - 4, sections=24)
        cyl.apply_translation([a + 1.0 - rp, y, ZR + (h - 4) / 2])
        top = trimesh.creation.cylinder(radius=1.0, height=0.2, sections=24)
        top.apply_translation([a + 1.0, y, ZR + h - 1.5])   # lead-in: the rib fades into the lip
        rib = trimesh.convex.convex_hull(np.vstack([cyl.vertices, top.vertices]))
        if sign < 0:
            rib.apply_transform(np.diag([-1, 1, 1, 1.0]))   # trimesh re-winds reflections itself
        ribs.append(rib)
    return union([m] + ribs)


def frame():
    return union([web(), post(1), post(-1), flange(), lip(1), lip(-1)])


def checks(f):
    ok = True

    def rep(good, msg):
        nonlocal ok
        ok &= bool(good)
        print(("[OK] " if good else "[X] ") + msg)

    rep(f.is_watertight and f.is_volume, "watertight solid, %.0f cm3" % (f.volume / 1000))
    lo, hi = f.bounds
    rep(abs(lo[2]) < 1e-6, "stands on z 0")
    rep(hi[2] < BED, "height %.1f mm (bed 256)" % hi[2])
    # rail top (board seat) at the requested height
    n, c = f.face_normals, f.triangles_center
    seat = f.area_faces[(n[:, 2] > 0.99) & (np.abs(c[:, 2] - ZR) < 0.01)].sum()
    rep(seat > 0.8 * GI * P["flange_d_mm"], "board seat at z %.1f (9.00 in): %.0f mm2 of flat top" % (ZR, seat))
    down = (n[:, 2] < -np.cos(np.radians(44))) & (c[:, 2] > 0.2)   # flatter than 44 deg from level
    rep(f.area_faces[down].sum() < 1.0, "overhangs flatter than 45 deg off the bed: %.1f mm2" % f.area_faces[down].sum())
    rib_gap = GI - 2 * P["rib_proud_mm"]
    print("[i] lip gap %.1f, %.1f at the ribs, for a %.1f board: %.1f mm squeeze"
          % (GI, rib_gap, D, D - rib_gap))
    print("[i] frame %.1f x %.1f x %.1f; arch spring z %.0f, apex z %.0f"
          % (hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], SPRING, APEX))
    return ok


def plate(f):
    dy = P["foot_d_mm"] + P["plate_gap_mm"]
    a, b = f.copy(), f.copy()
    a.apply_translation([0, -dy / 2, 0])
    b.apply_translation([0, dy / 2, 0])
    pl = union([a, b])
    lo, hi = pl.bounds
    span = hi - lo
    print(("[OK] " if span[0] < BED - 4 and span[1] < BED - 4 else "[X] ")
          + "two on one plate: %.0f x %.0f mm of 256 x 256" % (span[0], span[1]))
    return pl


def render(f, path):
    import pyvista as pv
    pv.OFF_SCREEN = True
    span = 500.0
    L, R = f.copy(), f.copy()
    L.apply_translation([0, -span / 2, 0])
    R.apply_translation([0, span / 2, 0])
    board = trimesh.creation.box(extents=[D, span + 40, P["board_thick_mm"]])
    board.apply_translation([0, 0, ZR + P["board_thick_mm"] / 2])
    pl = pv.Plotter(shape=(1, 3), window_size=(2400, 800), off_screen=True)
    col = P["colour"]
    views = [("one frame", [f], (0.9, -1.4, 0.6), 620),
             ("front (across the shelf)", [f], (0, -1, 0.02), 600),
             ("shelf on two frames (board 500 mm, ghost)", [L, R], (1.3, -1, 0.7), 1150)]
    for i, (title, ms, d, dist) in enumerate(views):
        pl.subplot(0, i)
        pl.set_background("white")
        for m in ms:
            pl.add_mesh(pv.wrap(m), color=col)
        if i == 2:
            pl.add_mesh(pv.wrap(board), color="#a07850", opacity=0.45)
        cen = np.array([0, 0, 120.0])
        d = np.array(d, float); d /= np.linalg.norm(d)
        pl.camera_position = [tuple(cen + d * dist), tuple(cen), (0, 0, 1)]
        pl.add_text(title, font_size=12, color="black")
    pl.screenshot(str(path))


def main():
    f = frame()
    ok = checks(f)
    pl = plate(f)
    f.export(OUT / "shelf_leg.stl")
    pl.export(OUT / "shelf_legs_plate.stl")
    render(f, OUT / "shelf_legs.png")
    print("[OK] wrote shelf_leg.stl, shelf_legs_plate.stl, shelf_legs.png" if ok else "[!] wrote files, checks failed")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
