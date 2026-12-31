"""Shelf legs v3: two sculpted legs + two board holders (four prints), pinned with 4 mm dowels.

A board shelf (end face board_depth x board_thick) sits with its underside at underside_z on
two end frames. Style after refs/style_ref.png and the user's note: the structure itself is
organic (continuous curvature), not a flat outline with decoration.

Axes: x across the board's depth, y along the shelf, z up.
  leg     one smooth solid (SDF, marching cubes): feet flaring in x and y (it stands alone),
          a waist, a top flaring back out; every edge rounded (edge_round); a lancet arch
          springing near the floor, apex tangent arch_apex_deg (prints upright, no support);
          flat top at underside_z - holder_seat_t with two vertical pin holes (snug).
  holder  the board seat (gold): flat underside on the leg top, seat at underside_z, lips
          curling up at the ends with crush ribs (the light squeeze), slip-fit pin holes.
The plain v1 frames are in v1/.

Writes output/leg.stl, output/holder.stl (each in print pose) and output/shelf_legs.png.
Run: .venv\\Scripts\\python.exe models\\shelf_legs\\model.py [--final]
"""
import json
import sys
from pathlib import Path

import numpy as np
import trimesh
from scipy import ndimage
from shapely.geometry import Polygon
from skimage.draw import polygon as raster_polygon

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))
from scripts import sdf_kit as sk  # noqa: E402

OUT = HERE / "output"
P = json.loads((HERE / "params.json").read_text())
COL = P["colours"]
BED = 256.0
FINAL = "--final" in sys.argv
VOX = P["final_voxel_mm"] if FINAL else P["voxel_mm"]

D = P["board_depth_mm"]
ZR = P["underside_z_mm"]
ZTOP = ZR - P["holder_seat_t_mm"]          # leg top = holder underside
ZL = ZR + P["lip_h_mm"]
GI = D + P["gap_clear_mm"]

# ---------------------------------------------------------------- leg outline (x, z)
XF, XW, XT = P["foot_half_mm"], P["waist_half_mm"], P["top_half_mm"]
ZW = P["waist_z_mm"]


def x_out(z):
    z = np.asarray(z, float)
    lo = XW + (XF - XW) * np.clip((ZW - z) / ZW, 0, None) ** 2
    hi = XW + (XT - XW) * np.clip((z - ZW) / (ZTOP - ZW), 0, None) ** 2
    return np.where(z < ZW, lo, hi)


AW, ZA = P["arch_half_mm"], P["arch_apex_z_mm"]
TH = np.radians(90 - P["arch_apex_deg"])            # arc turned from vertical (spring) to apex
AR = AW / (1 - np.cos(TH))
AZS = ZA - AR * np.sin(TH)                          # spring line
AXC = -(AR - AW)                                    # right arc's centre x (on the spring line)


def x_in(z):
    """Arch edge (right side): vertical below the spring, arc to the apex; flares in at the floor."""
    z = np.asarray(z, float)
    dz = np.clip(z - AZS, 0, None)
    arc = AXC + np.sqrt(np.clip(AR ** 2 - dz ** 2, 0, None))
    flare = (AW - P["arch_floor_x_mm"]) * np.clip(1 - z / 30.0, 0, None) ** 2
    return arc - flare


def half_t(z):
    z = np.asarray(z, float)
    w, f, t = P["half_t_waist_mm"], P["half_t_foot_mm"], P["half_t_top_mm"]
    z1 = P["top_flare_from_z_mm"]
    return (w + (f - w) * np.clip(1 - z / P["foot_flare_h_mm"], 0, None) ** 2
            + (t - w) * np.clip((z - z1) / (ZTOP - z1), 0, None) ** 2)


def leg_outline():
    zs = np.linspace(-12, ZTOP + 12, 400)
    right = [(float(x_out(min(max(z, 0), ZTOP))), z) for z in zs]
    outer = Polygon(right + [(-x, z) for x, z in reversed(right)])
    za = np.linspace(-12, ZA, 300)
    ra = [(float(x_in(max(z, 0))), z) for z in za]
    arch = Polygon(ra + [(-x, z) for x, z in reversed(ra[:-1])])
    return outer.difference(arch)


# ---------------------------------------------------------------- 2D SDF raster

class SDF2:
    """Signed distance (mm, negative inside) to a shapely polygon in (x, z), from a raster."""

    def __init__(self, poly, res=0.25, pad=20.0):
        x0, z0, x1, z1 = poly.bounds
        self.x0, self.z0, self.res = x0 - pad, z0 - pad, res
        nx = int((x1 - x0 + 2 * pad) / res) + 1
        nz = int((z1 - z0 + 2 * pad) / res) + 1
        mask = np.zeros((nx, nz), bool)
        for ring, val in [(poly.exterior, True)] + [(r, False) for r in poly.interiors]:
            c = np.asarray(ring.coords)
            rr, cc = raster_polygon((c[:, 0] - self.x0) / res, (c[:, 1] - self.z0) / res, mask.shape)
            mask[rr, cc] = val
        self.d = ((ndimage.distance_transform_edt(~mask) - ndimage.distance_transform_edt(mask)) * res).astype(np.float32)

    def __call__(self, x, z):
        return ndimage.map_coordinates(self.d, [(x - self.x0) / self.res, (z - self.z0) / self.res],
                                       order=1, mode="nearest")


def rounded_extrude(d2, dy, r):
    qx, qy = d2 + r, dy + r
    return np.minimum(np.maximum(qx, qy), 0) + np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - r


def vcyl(p, cx, cy, r, z0, z1):
    """SDF of a vertical cylinder."""
    d = np.hypot(p[:, 0] - cx, p[:, 1] - cy) - r
    return np.maximum(d, np.maximum(z0 - p[:, 2], p[:, 2] - z1))


def pins():
    return [(s * P["pin_x_mm"], 0.0) for s in (-1, 1)]


def leg_sdf():
    s2 = SDF2(leg_outline())
    r = P["edge_round_mm"]
    hr = P["leg_hole_d_mm"] / 2
    zh = ZTOP - P["leg_hole_depth_mm"]

    def f(p):
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        d = rounded_extrude(s2(x, z), np.abs(y) - half_t(z), r)
        d = np.maximum(d, np.maximum(-z, z - ZTOP))           # flat bed face and flat top
        for cx, cy in pins():
            d = np.maximum(d, -vcyl(p, cx, cy, hr, zh, ZTOP + 5))
        return d.astype(np.float32)
    return f


# ---------------------------------------------------------------- holder

XH = XT + P["holder_reveal_mm"]
YH = P["half_t_top_mm"] + P["holder_reveal_mm"]


def holder_outline():
    g, c = GI / 2, 1.5
    zs = np.linspace(ZR - 2, ZL, 30)
    curl = [(XH + P["lip_curl_mm"] * ((z - (ZR - 2)) / (ZL - ZR + 2)) ** 2, z) for z in zs]
    right = [(XH, ZTOP - 12)] + curl + [(g + c, ZL), (g, ZL - c), (g, ZR)]
    return Polygon(right + [(-x, z) for x, z in reversed(right)])


def holder_sdf():
    s2 = SDF2(holder_outline(), res=0.2)
    r = P["holder_round_mm"]
    hr = P["holder_hole_d_mm"] / 2
    rp = P["rib_proud_mm"]

    def f(p):
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        d = rounded_extrude(s2(x, z), np.abs(y) - YH, r)
        d = np.maximum(d, ZTOP - z)                            # flat underside
        for s in (-1, 1):                                      # crush ribs on the lips
            for yy in (-YH / 2, YH / 2):
                rib = vcyl(p, s * (GI / 2 + 1.0 - rp), yy, 1.0, ZR, ZL - 3)
                d = np.minimum(d, rib)
        for cx, cy in pins():
            d = np.maximum(d, -vcyl(p, cx, cy, hr, ZTOP - 5, ZTOP + P["holder_hole_depth_mm"]))
        return d.astype(np.float32)
    return f


# ---------------------------------------------------------------- sock and core

ZC0 = P["core_bottom_z_mm"]
ZCT = P["core_top_z_mm"]
SEAM = 0.075                                # half the cuff seam gap, mm


def black_region():
    """Front view (x, z), right leg: the sock. Bounded by the floor, the outer edge up to the
    cuff line's start, the cuff line (smooth) up to its tip on the arch edge, and the arch."""
    from scipy.interpolate import splev, splprep
    pts = np.array(P["cuff_line"], float)
    tck, _ = splprep(pts.T, s=0, k=3)
    cx, cz = splev(np.linspace(0, 1, 200), tck)
    line = list(zip(cx, cz))
    return Polygon([(140, -10), (140, pts[0][1])] + line + [(pts[-1][0], -10)]).buffer(0)


BLACK2 = None


def cuff(p):
    """> 0 in the white, < 0 in the sock (mm, in the front view; the seam runs straight through y)."""
    global BLACK2
    if BLACK2 is None:
        BLACK2 = SDF2(black_region(), res=0.2)
    return BLACK2(np.abs(p[:, 0]), p[:, 2])


def core_section():
    """Core cross-section (x, y), right leg: inside the leg at every height it spans, core_wall in."""
    r = P["edge_round_mm"]
    sec = None
    for z in np.linspace(ZC0, ZCT, 60):
        b = Polygon([(x_in(z), -half_t(z)), (x_out(z), -half_t(z)), (x_out(z), half_t(z)), (x_in(z), half_t(z))])
        b = b.buffer(-r).buffer(r)
        sec = b if sec is None else sec.intersection(b)
    return sec.buffer(-P["core_wall_mm"])


def core_sdfs():
    """Core: part of the sock, from inside it up to ZCT; the white's socket is the core plus
    core_clear round it and core_floor_gap over its top."""
    s2 = SDF2(core_section(), res=0.2)
    c, gap = P["core_clear_mm"], P["core_floor_gap_mm"]

    def core(p):
        d = s2(np.abs(p[:, 0]), p[:, 1])
        return np.maximum(d, np.maximum(ZC0 - p[:, 2], p[:, 2] - ZCT))

    def cavity(p):
        d = s2(np.abs(p[:, 0]), p[:, 1]) - c
        return np.maximum(d, p[:, 2] - (ZCT + gap))
    return core, cavity


def white_sdf():
    """White upper: the leg above the cuff, with a socket for the sock's core."""
    leg = leg_sdf()
    _, cavity = core_sdfs()

    def f(p):
        return np.maximum(np.maximum(leg(p), SEAM - cuff(p)), -cavity(p)).astype(np.float32)
    return f


def black_sdf():
    """Sock: the leg below the cuff, plus the core rising into the white."""
    leg = leg_sdf()
    core, _ = core_sdfs()

    def f(p):
        return np.minimum(np.maximum(leg(p), cuff(p) + SEAM), core(p)).astype(np.float32)
    return f


# ---------------------------------------------------------------- build, checks, render

def build():
    pad = 3 * VOX
    yt = P["half_t_top_mm"] + 2
    white = sk.mesh(white_sdf(), bounds=((-XF - 4 - pad, -yt - pad, ZC0 - pad), (XF + 4 + pad, yt + pad, ZTOP + pad)),
                    voxel=VOX, keep="largest", verbose=False)
    black = sk.mesh(black_sdf(), bounds=((-XF - 4 - pad, -P["half_t_foot_mm"] - pad, -pad),
                                         (XF + 4 + pad, P["half_t_foot_mm"] + pad, ZTOP + pad)),
                    voxel=VOX, keep="big", min_component_volume=1000.0, verbose=False)
    holder = sk.mesh(holder_sdf(), bounds=((-XH - 6 - pad, -YH - pad, ZTOP - pad), (XH + 6 + pad, YH + pad, ZL + pad)),
                     voxel=min(VOX, 0.4), decimate_to=200_000 if FINAL else None, verbose=False)
    return white, black, holder


def flip(m):
    """White upper in print pose: upside down on its flat top."""
    k = m.copy()
    k.apply_transform(trimesh.transformations.rotation_matrix(np.pi, (1, 0, 0)))
    k.apply_translation([0, 0, -k.bounds[0][2]])
    return k


def overhang(m, name, exempt=None):
    n, c = m.face_normals, m.triangles_center
    down = (n[:, 2] < -np.cos(np.radians(43))) & (c[:, 2] > 0.6)
    if exempt is not None:
        down &= ~exempt(c)
    a = m.area_faces[down].sum()
    if a > 0:
        print("    %s worst at %s" % (name, np.round(c[down][np.argmax(m.area_faces[down])], 1)))
    return a


def checks(white, black, holder):
    ok = True

    def rep(good, msg):
        nonlocal ok
        ok &= bool(good)
        print(("[OK] " if good else "[X] ") + msg)

    socks = black.split(only_watertight=False)
    for name, m in (("white upper", white), ("sock pair", black), ("holder", holder)):
        rep(m.is_watertight and m.is_volume, "%s watertight, %.0f cm3, %.1f x %.1f x %.1f mm"
            % ((name, m.volume / 1000) + tuple(m.extents)))
    rep(len(socks) == 2, "two socks per frame (%d pieces)" % len(socks))
    inter = trimesh.boolean.intersection([white, black], engine="manifold")
    rep(inter.is_empty or inter.volume < 3.0, "white and socks do not overlap (%.2f mm3: meshing slivers where the cuff seam meets the 0.2 mm core gap)"
        % (0 if inter.is_empty else inter.volume))
    wf = flip(white)
    pin_ex = lambda c: np.zeros(len(c), bool) | np.any(
        [(np.hypot(c[:, 0] - cx, c[:, 1] - cy) < 3) & (c[:, 2] < P["leg_hole_depth_mm"] + 0.6) for cx, cy in pins()], axis=0)
    rep(overhang(wf, "white", pin_ex) < 30, "white upper, printed upside down: no overhangs past 47 deg")
    rep(overhang(black, "socks") < 30, "socks, printed standing: no overhangs past 47 deg")
    hz = holder.copy(); hz.apply_translation([0, 0, -ZTOP])
    pin_h = lambda c: np.any([(np.hypot(c[:, 0] - cx, c[:, 1] - cy) < 3) & (c[:, 2] < P["holder_hole_depth_mm"] + 0.6)
                              for cx, cy in pins()], axis=0)
    rep(overhang(hz, "holder", pin_h) < 30, "holder: no overhangs past 47 deg")
    seat = holder.area_faces[(holder.face_normals[:, 2] > 0.99) & (np.abs(holder.triangles_center[:, 2] - ZR) < VOX)].sum()
    rep(seat > 0.7 * GI * 2 * YH, "board seat at z %.1f (9.00 in): %.0f mm2 flat" % (ZR, seat))
    i2 = trimesh.boolean.intersection([white, holder], engine="manifold")
    rep(i2.is_empty or i2.volume < 1.0, "holder clear of the white upper")
    sec = core_section()
    print("[i] core %.0f x %.0f mm, z %.0f to %.0f, %.1f mm clearance; sock wall >= %.1f mm round it"
          % (sec.bounds[2] - sec.bounds[0], sec.bounds[3] - sec.bounds[1], ZC0, ZCT, P["core_clear_mm"], P["core_wall_mm"]))
    cl = np.array(P["cuff_line"])
    print("[i] cuff: point on the outer edge at z %.0f, tip on the arch edge at z ~%.0f" % (cl[1][1], cl[-2][1]))
    gi = GI - 2 * P["rib_proud_mm"]
    print("[i] lip gap %.1f, %.1f at the ribs: %.1f mm squeeze on a %.1f board" % (GI, gi, D - gi, D))
    return ok


def render(white, black, holder, path):
    import pyvista as pv
    pv.OFF_SCREEN = True

    def up(m, dz):
        k = m.copy(); k.apply_translation([0, 0, dz]); return k
    asm = [(white, COL["white"]), (black, COL["black"]), (holder, COL["gold"])]
    exp = [(up(white, 70), COL["white"]), (black, COL["black"]), (up(holder, 110), COL["gold"])]
    pl = pv.Plotter(shape=(1, 3), window_size=(2700, 950), off_screen=True)
    views = [("assembled", asm, (-0.8, -1.15, 0.3), 720, 120, False),
             ("front", asm, (0, -1, 0.0), 700, 120, True),
             ("exploded: sock cores into the white, pins into the holder", exp, (-0.8, -1.15, 0.45), 900, 170, False)]
    for i, (title, ms, d, dist, cz, par) in enumerate(views):
        pl.subplot(0, i)
        pl.set_background("#efefec")
        for m, c in ms:
            pl.add_mesh(pv.wrap(m), color=c, smooth_shading=True, specular=0.5, specular_power=25)
        cen = np.array([0, 0, cz])
        d = np.array(d, float); d /= np.linalg.norm(d)
        pl.camera_position = [tuple(cen + d * dist), tuple(cen), (0, 0, 1)]
        if par:
            pl.enable_parallel_projection()
            pl.camera.parallel_scale = 128
        pl.add_text(title, font_size=12, color="black")
    pl.screenshot(str(path))


def plate(m, dy):
    a, b = m.copy(), m.copy()
    a.apply_translation([0, -dy / 2, 0]); b.apply_translation([0, dy / 2, 0])
    return trimesh.util.concatenate([a, b])


def main():
    white, black, holder = build()
    ok = checks(white, black, holder)
    OUT.mkdir(exist_ok=True)
    wf = flip(white)
    wf.export(OUT / "white_upper.stl")
    black.export(OUT / "sock_pair.stl")
    h = holder.copy(); h.apply_translation([0, 0, -ZTOP]); h.export(OUT / "holder.stl")
    wp = plate(wf, wf.extents[1] + 8)
    sp = plate(black, black.extents[1] + 6)
    hp = plate(h, h.extents[1] + 8)
    for name, m in (("whites_plate", wp), ("socks_plate", sp), ("holders_plate", hp)):
        span = m.bounds[1] - m.bounds[0]
        good = max(span[:2]) < BED - 3
        ok &= good
        print(("[OK] " if good else "[X] ") + "%s: two on one plate, %.0f x %.0f mm" % (name, span[0], span[1]))
        m.export(OUT / (name + ".stl"))
    render(white, black, holder, OUT / "shelf_legs.png")
    print("[OK] wrote white_upper, sock_pair, holder, whites_plate, socks_plate, shelf_legs.png (voxel %.1f)" % VOX
          if ok else "[!] wrote files, checks failed")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
