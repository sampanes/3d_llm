"""N64 controller tree: replacement crown for the printed stand (2026-12-07).

The user wants the top controller tilted forward and the side controllers 2 mm farther out,
without reprinting the gear base or the four connectors. They saw the printed trunk off at
crown.cut_z_mm (bare 30 mm trunk from the gear to z 106, where the old branches start); this
crown slides over the stub:

  sleeve   bore stub + 2 * bore_clear, sleeve_len_mm long, ending in a 45 deg cone that rests
           on the cut end (a cone, not a flat roof, so the bore prints without a bridge); a 45 deg
           foot flare at the bottom (it is the bed face when printed upright).
  locking  two #8 set screws from the back. Each nut sits in a hex pocket that opens into the
           bore (screw reaction pushes the nut outward, against the boss); start the screws from
           outside so they hold the nuts while the crown goes on, then tighten onto the stub.
  branches the stand's slabs, hooks, front web, side U saddle and top web from model.py, built
           at the crown layout (params crown.overrides), so the printed connectors hook on as
           before.

Writes output/crown.stl (print frame: as it stands, sleeve bottom on the bed) and
output/n64_crown.png. Run: .venv\\Scripts\\python.exe models\\n64_tree\\crown.py
"""
import sys
from pathlib import Path

import numpy as np
import trimesh
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arrange as A  # noqa: E402
import model as Mo  # noqa: E402

P = Mo.P
C = P["crown"]
GEAR_STL = P.get("base_gear_stl")
OLD = {k: P.get(k) for k in C["overrides"]}   # the printed stand's values
P.update(C["overrides"])          # the crown layout, for model.py's builders and checks

ZC = C["cut_z_mm"]
ZB = ZC - C["sleeve_len_mm"]
RB = C["stub_d_mm"] / 2 + C["bore_clear_mm"]
RS = C["sleeve_od_mm"] / 2
RT = P["trunk_d_mm"] / 2
GEAR_TOP = P["base_h_mm"]


def revolve(rz):
    """Solid of revolution about z from an (r, z) outline (closed along the axis)."""
    return trimesh.creation.revolve(np.array(rz, float), sections=128)


def radial(a_deg):
    a = np.radians(a_deg)
    return np.array([np.cos(a), np.sin(a), 0.0])


def along(mesh, u, z):
    """Mesh built along +x (x = distance from the axis) turned to point along u at height z."""
    M = trimesh.transformations.rotation_matrix(np.arctan2(u[1], u[0]), (0, 0, 1))
    M[2, 3] = z
    mesh.apply_transform(M)
    return mesh


def x_cyl(r, x0, x1, sections=48):
    c = trimesh.creation.cylinder(radius=r, height=x1 - x0, sections=sections)
    c.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, (0, 1, 0)))
    c.apply_translation([(x0 + x1) / 2, 0, 0])
    return c


def screw_z():
    return ZB + C["screw_up_mm"]


def boss(u):
    """Pad round a set screw: a radial cylinder with a 45 deg underside down into the sleeve."""
    r, ro = C["boss_d_mm"] / 2, C["boss_out_mm"]
    c = x_cyl(r, RT - 3, ro)
    drop = ro - (RT - 3)
    low = c.copy(); low.apply_translation([0, 0, -drop])
    low = trimesh.boolean.intersection([low, Mo.box(RT - 3, RT - 2.9, -50, 50, -50, 50)], engine="manifold")
    h = trimesh.convex.convex_hull(np.vstack([c.vertices, low.vertices]))
    return along(h, u, screw_z())


def nut_and_hole(u):
    """Hex pocket (flats top and bottom: its roof is a short bridge) opening into the bore, and
    the screw hole out through the boss."""
    af, dn = C["nut_af_mm"], C["nut_depth_mm"]
    hx = trimesh.creation.cylinder(radius=af / np.sqrt(3), height=dn + 1.0, sections=6)
    hx.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, (0, 1, 0)))   # axis x, flats top/bottom
    hx.apply_translation([RB - 1.0 + (dn + 1.0) / 2, 0, 0])
    # 45 deg peak over the top flat, so the roof is not a bridge with a free edge at the bore;
    # the four slanted flats that stop the nut turning are unchanged
    s = af / np.sqrt(3) / 2                     # half the top flat
    roof = trimesh.creation.extrude_polygon(trimesh.path.polygons.Polygon(
        [(-s, af / 2 - 0.01), (s, af / 2 - 0.01), (0, af / 2 + s)]), dn + 1.0)   # (tangential, z), along x
    roof.apply_transform(np.array([[0, 0, 1, RB - 1.0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]]))
    hx = Mo.union([hx, roof])
    hole = x_cyl(C["screw_hole_mm"] / 2, 0, C["boss_out_mm"] + 1, sections=32)
    return along(Mo.union([hx, hole]), u, screw_z())


def body(col_top):
    """Foot flare, sleeve, 45 deg neck down to the trunk diameter, column up to col_top."""
    rf = C["foot_d_mm"] / 2
    rn = C["neck_d_mm"] / 2
    rz = [(0, ZB), (rf, ZB), (RS, ZB + rf - RS), (RS, ZC + 2), (rn, ZC + 2 + RS - rn), (rn, col_top), (0, col_top)]
    return revolve(rz)


def bore():
    """Stub bore with a 0.8 mm entry chamfer, ending in a 45 deg cone (bears on the cut rim)."""
    rz = [(0, ZB - 1), (RB + 1.8, ZB - 1), (RB, ZB + 0.8), (RB, ZC), (0, ZC + RB)]
    return revolve(rz)


def build():
    tree_plug, plug0, sockets, own, pegs, parts, _ = Mo.build_parts()
    # column up to the highest point where a web meets the trunk axis
    col_top = max(own["T"][0].bounds[0][2], own["F"][-1].bounds[0][2],
                  own["S"][0].bounds[0][2] if "S" in own else 0) + 6
    us = [radial(a) for a in C["screw_angles_deg"]]
    crown = Mo.union([body(col_top)] + [boss(u) for u in us] + parts)
    crown = Mo.diff(crown, Mo.union([bore()] + [nut_and_hole(u) for u in us]))
    crown = trimesh.boolean.intersection([crown, Mo.box(-300, 300, -300, 300, ZB, 600)], engine="manifold")
    return crown, tree_plug, plug0, sockets, own, pegs, us


def stub():
    s = trimesh.creation.cylinder(radius=C["stub_d_mm"] / 2, height=ZC - GEAR_TOP, sections=96)
    s.apply_translation([0, 0, (ZC + GEAR_TOP) / 2])
    return s


def crown_checks(crown, ctrls, us):
    ok = True

    def rep(good, msg):
        nonlocal ok
        ok &= bool(good)
        print(("[OK] " if good else "[X] ") + msg)

    inter = trimesh.boolean.intersection([crown, stub()], engine="manifold")
    v = 0.0 if inter.is_empty else inter.volume
    rep(v < 0.01, f"sleeve clear of the {C['stub_d_mm']:.0f} mm stub ({v:.2f} mm3), {C['bore_clear_mm']} mm per side")
    wall = C["boss_out_mm"] - RB - C["nut_depth_mm"]
    rep(wall >= 3.0, "wall behind each nut (pocket floor to the boss face): %.1f mm" % wall)
    low = min(c.vertices[:, 2].min() for c in ctrls.values())
    rep(low - GEAR_TOP > 5, f"lowest controller point z {low:.1f}, {low - GEAR_TOP:.1f} mm above the gear top "
        f"(a cut that much lower would still clear)")
    top = max(c.vertices[:, 2].max() for c in ctrls.values())
    print("[i] cut the trunk %.0f mm above the gear's top face (%.0f above the shelf); the crown sits on the cut, "
          "so a cut a few mm off moves everything by that much" % (ZC - GEAR_TOP, ZC))
    print("[i] top of the top controller z %.0f (was 273); crown %.0f mm tall as printed" % (top, crown.bounds[1][2] - ZB))
    return ok


def render(crown, ctrls, path):
    import pyvista as pv
    pv.OFF_SCREEN = True
    colours = {"T": "#8a8d91", "F": "#7a5aa8", "L": "#e8742a", "R": "#2f8f4e"}
    base = [stub()]
    if GEAR_STL:
        P["base_gear_stl"] = GEAR_STL
        base.append(Mo.base_gear())
        P["base_gear_stl"] = ""
    pl = pv.Plotter(shape=(1, 4), window_size=(2400, 760), off_screen=True)
    c = crown.bounds.mean(0)
    views = [("crown as printed", (-0.6, -1, 0.35), False, 420), ("on the cut stub, with controllers", (-0.6, -1, 0.4), True, 950),
             ("left side", (-1, 0, 0.08), True, 950)]
    for i, (title, d, withc, dist) in enumerate(views):
        pl.subplot(0, i)
        pl.set_background("white")
        pl.add_mesh(pv.wrap(crown), color=C["colour"], smooth_shading=False)
        if withc:
            for b in base:
                pl.add_mesh(pv.wrap(b), color="#96D8AF")
            for k, cc in ctrls.items():
                pl.add_mesh(pv.wrap(cc), color=colours[k], smooth_shading=True)
        cen = c if not withc else np.array([0, -10, 150.0])
        d = np.array(d, float); d /= np.linalg.norm(d)
        pl.camera_position = [tuple(cen + d * dist), tuple(cen), (0, 0, 1)]
        pl.add_text(title, font_size=12, color="black")
    # section through the sleeve and one set screw: keep the half behind the plane through the
    # axis and that screw, look at its cut face
    pl.subplot(0, 3)
    pl.set_background("white")
    u = radial(C["screw_angles_deg"][0])
    n = np.cross(u, (0, 0, 1.0))
    for m, col in ((crown, C["colour"]), (stub(), "#96D8AF")):
        half = m.slice_plane([0, 0, 0], n, cap=True)
        pl.add_mesh(pv.wrap(half), color=col)
    cen = np.array([0, 0, ZC - 12]) + u * 8
    pl.camera_position = [tuple(cen - n * 200), tuple(cen), (0, 0, 1)]
    pl.add_text("cut through the sleeve and a set screw\n(green = stub of the old trunk)", font_size=12, color="black")
    pl.screenshot(str(path))


def main():
    crown, tree_plug, plug0, sockets, own, pegs, us = build()
    # set-screw holes are round and horizontal, the nut roofs short bridges: allowed overhangs
    for u in us:
        p = np.array([0, 0, screw_z()]) + u * (C["boss_out_mm"] + RT) / 2
        h = (C["boss_out_mm"] - RT) / 2 + 6
        Mo.EXEMPT.append(((p - h, p + h), "set-screw hole and nut roof at %.0f deg" % np.degrees(np.arctan2(u[1], u[0]))))
    Mo.EXEMPT.append(((np.array([-99, -99, ZB - 0.1]), np.array([99, 99, ZB + 0.3])), "bed face (sleeve bottom)"))
    ok, ctrls = Mo.check(crown, tree_plug, plug0, sockets, own, pegs)
    ok &= crown_checks(crown, ctrls, us)
    out = crown.copy()
    out.apply_translation([0, 0, -ZB])
    out.export(Mo.OUT / "crown.stl")
    render(crown, ctrls, Mo.OUT / "n64_crown.png")
    print("[OK] wrote crown.stl, n64_crown.png" if ok else "[!] wrote files, but checks failed")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
