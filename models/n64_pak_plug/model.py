"""N64 controller pak plug: the part of a Rumble Pak that goes into the controller's
accessory slot, as one solid piece with a flat flange on top to build a holder onto.

The plug comes from the two halves of a Rumble Pak replica shell (refs/, Printables model
203258), which carry the real slot keying and latch bumps. model.py closes the halves
together, keeps only the plug (tip to plug_length_mm), fills it solid slice by slice (a slice
whose shell is open, like the connector mouth at the tip, stays open), and adds a flange that
stops on the slot rim. Output is oriented for printing: flange on the plate, plug pointing up.

    python model.py            -> output/n64_pak_plug.stl + output/n64_pak_plug_preview.png
"""
import json
import sys
from pathlib import Path

import numpy as np
import shapely
import trimesh
from shapely.geometry import Polygon
from shapely.ops import unary_union
from trimesh import transformations as tf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from scripts.mesh_tools import _grid_to_mesh, weld  # noqa: E402

P = json.loads((HERE / "params.json").read_text())


def assembled_pak():
    """Both halves closed together: plug tip at y = 0, body towards +y, centred on x, the
    joint between the halves at z = 0 (back half below, front half above)."""
    front = trimesh.load(HERE / "refs" / "rumble_pack_front.stl")
    back = trimesh.load(HERE / "refs" / "rumble_pack_back.stl")
    # Front half lies rim up (rim = its top), back half rim down (rim = its bottom): the front
    # slides straight down under the back until the rims meet. Plug centres (x) and tips (y)
    # aligned; the plug is the part past the body step, measured near the tip.
    rim_f, rim_b = P["front_rim_z_mm"], P["back_rim_z_mm"]

    def plug_cx(m):
        s = m.section(plane_normal=[0, 1, 0], plane_origin=[0, m.bounds[1][1] - 10, 0]).vertices
        return (s[:, 0].min() + s[:, 0].max()) / 2

    cx_f, cx_b = plug_cx(front), plug_cx(back)
    front.apply_translation([cx_b - cx_f, back.bounds[1][1] - front.bounds[1][1], rim_b - rim_f])
    pak = trimesh.util.concatenate([front, back])
    pak.apply_translation([-cx_b, -pak.bounds[1][1], -rim_b])        # joint at z = 0
    pak.apply_transform(tf.rotation_matrix(np.pi, [0, 0, 1]))        # tip at y = 0, body at +y
    return pak


def solid_outline(pak, y):
    """Cross-section at y, filled solid (shapely geometry, x-z plane). The pak's inner cavity
    is filled with a core so the ring closes even where the walls are slotted (the keying
    grooves open into the cavity near the tip); near the tip the connector mouth is cut back
    out as a pocket."""
    s = pak.section(plane_normal=[0, 1, 0], plane_origin=[0, y, 0])
    if s is None:
        return None
    to_2d = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, -y], [0, 0, 0, 1]], float)
    planar, _ = s.to_2D(to_2D=to_2d)
    c = P["joint_close_mm"]
    core = shapely.box(*P["core_xz_mm"])
    walls = unary_union([*planar.polygons_full, core]).buffer(c).buffer(-c)   # halves meet at z = 0
    parts = getattr(walls, "geoms", [walls])
    solid = unary_union([Polygon(p.exterior) for p in parts if not p.is_empty])
    if y < P["mouth_depth_mm"]:
        solid = solid.difference(shapely.box(*P["mouth_xz_mm"]))
    return solid


def build():
    pak = assembled_pak()
    L, v = P["plug_length_mm"], P["voxel_mm"]
    t, margin = P["flange_thickness_mm"], P["flange_margin_mm"]
    top = solid_outline(pak, L - v / 2)
    flange = top.buffer(margin, join_style="round")
    xmin, zmin, xmax, zmax = flange.bounds
    pad = 3 * v
    xs = np.arange(xmin - pad, xmax + pad, v) + v / 2
    zs = np.arange(zmin - pad, zmax + pad, v) + v / 2
    ys = np.arange(-pad, L + t + pad, v) + v / 2
    X, Z = np.meshgrid(xs, zs, indexing="ij")
    occ = np.zeros((len(xs), len(ys), len(zs)), bool)
    for j, y in enumerate(ys):
        if 0 < y < L:
            g = solid_outline(pak, y)
        elif L <= y < L + t:
            g = flange
        else:
            continue
        if g is not None and not g.is_empty:
            occ[:, j, :] = shapely.contains_xy(g, X, Z)
    # surface half way between filled and empty voxel centres (no distance transform: too slow)
    origin = np.array([xs[0], ys[0], zs[0]])
    m = weld(_grid_to_mesh(occ.astype(np.float32), origin, v, level=0.5))
    # print orientation: flange on the plate, plug tip up (-y -> +z)
    m.apply_transform(tf.rotation_matrix(-np.pi / 2, [1, 0, 0]))
    m.apply_translation([0, 0, -m.bounds[0][2]])
    return m, top, flange


def check(m, top, flange):
    ok = True

    def req(cond, msg):
        nonlocal ok
        print(("[OK] " if cond else "[X]  ") + msg)
        ok &= bool(cond)

    L, t = P["plug_length_mm"], P["flange_thickness_mm"]
    slot = P["slot_mm"]
    tx0, tz0, tx1, tz1 = top.bounds
    fx0, fz0, fx1, fz1 = flange.bounds
    req(m.is_watertight and m.is_volume, f"watertight solid, volume {m.volume / 1000:.2f} cm3")
    req(len(m.split(only_watertight=False)) == 1, "one piece")
    req(abs(m.extents[2] - (L + t)) < 0.3, f"height {m.extents[2]:.2f} mm (plug {L} + flange {t})")
    thin = solid_outline(assembled_pak(), P["thin_until_mm"])
    hx0, hz0, hx1, hz1 = thin.bounds
    req(thin.area > 0.85 * (hx1 - hx0) * (hz1 - hz0),
        f"plug filled solid: section {thin.area:.0f} mm2 of a {(hx1 - hx0) * (hz1 - hz0):.0f} mm2 box")
    req(hx1 - hx0 < slot[0] and hz1 - hz0 < slot[1],
        f"plug below the bulge {hx1 - hx0:.2f} x {hz1 - hz0:.2f} mm fits the {slot[0]} x {slot[1]} mm slot")
    req(tx1 - tx0 < slot[0], f"plug at the shoulder {tx1 - tx0:.2f} x {tz1 - tz0:.2f} mm (bulge in the lip scoop)")
    req(fx1 - fx0 > slot[0] and fz1 - fz0 > slot[1],
        f"flange {fx1 - fx0:.2f} x {fz1 - fz0:.2f} mm stops on the slot rim")
    req(L < slot[2], f"plug {L} mm shorter than the {slot[2]} mm slot")
    return ok


def preview(m, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(15, 5))
    for i, (e, a) in enumerate([(25, -60), (25, 120), (-30, -60)]):
        ax = fig.add_subplot(1, 3, i + 1, projection="3d")
        light = np.array([0.4, -0.6, 0.7]) / np.linalg.norm([0.4, -0.6, 0.7])
        sh = 0.3 + 0.7 * np.abs(m.face_normals @ light)
        ax.add_collection3d(Poly3DCollection(m.triangles, facecolors=np.c_[sh, sh * 0.85, sh * 0.3],
                                             edgecolor="none"))
        lo, hi = m.bounds
        c, r = (lo + hi) / 2, (hi - lo).max() / 2
        ax.set_xlim(c[0] - r, c[0] + r); ax.set_ylim(c[1] - r, c[1] + r); ax.set_zlim(c[2] - r, c[2] + r)
        ax.view_init(e, a)
        ax.set_title(f"n64_pak_plug  elev {e} azim {a}")
    plt.tight_layout()
    plt.savefig(path, dpi=90)


if __name__ == "__main__":
    mesh, top_outline, flange_outline = build()
    good = check(mesh, top_outline, flange_outline)
    out = HERE / "output"
    out.mkdir(exist_ok=True)
    if good:
        mesh.export(out / "n64_pak_plug.stl")
        preview(mesh, out / "n64_pak_plug_preview.png")
        print("[OK] wrote", out / "n64_pak_plug.stl")
    sys.exit(0 if good else 1)
