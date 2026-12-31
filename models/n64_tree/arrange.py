"""N64 controller tree: layout study (not a printable model yet).

Four N64 controllers hang on one stand by their Controller Pak slots, each on an
arm ending in the round-4 plug F (gear3d/export/n64_solid_45_trim4/N64_trim4_F.stl).
  T  on top, face up (stick points up), prongs toward the front.
  F  in front, face forward, prongs down.
  L, R  facing left and right, raised above F and set back so they clear F.

Controller: BitBuilt OEM controller scan (front + back halves, mm, already in one
frame), decimated to 80k faces each in refs/. Scan frame: +X = top edge (cable),
-X = prong tips, Y = across, +Z = face (buttons), -Z = back. The pak slot opens
toward -Z near the top edge.

Run: .venv\\Scripts\\python.exe models\\n64_tree\\arrange.py
Writes output/n64_tree_layout.png and output/n64_tree_layout.glb.
"""
import json
from pathlib import Path

import numpy as np
import trimesh
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
REFS = HERE / "refs"
OUT = HERE / "output"
PLUG = HERE.parents[2] / "gear3d" / "export" / "n64_solid_45_trim4" / "N64_trim4_F.stl"      # sibling repo
P = json.loads((HERE / "params.json").read_text())

# ---- plug F seated in the scanned controller (found by fitting, see spec.md) ----
# plug frame: X across the slot, Y away from the release button, Z insertion,
# flange outer face at z 5.2, flange top 8.6, shaft to 47.4.
# 2026-12-02: the bulb (plug +y) points toward the cable edge (scan +X). The first fit had it
# toward the handles, where it runs through the controller's shell (3995 scan points inside it,
# output/bulb_direction_check.png); turned 180 deg about the shaft it sits in open space.
R_PLUG = np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1.0]])   # plug -> scan: scan = (43.3 + y, 1 - x, z - 36.8)
T_PLUG = np.array([43.3, 1.0, -28.2 - 8.6])                # flange top on the slot rim
TRIM_Y = P["plug_trim_y_mm"]                               # bulb cut off beyond this plug y
MOUNT_Y = (-1.6 + TRIM_Y) / 2                              # middle of the trimmed flange face
Z0 = 5.2                                                   # plug F's flange outer face (plug frame)

# ---- connector = plug F + cable spool behind its flange (2026-12-02) ----
# Plug frame, z = insertion. From the stand outward: back plate (the face the hooks hold),
# spool core, a 45 deg chamfer up to the controller-side rim, plug F's flange, its shaft.
CORE_W, CORE_H = P["conn_core_w_mm"], P["conn_core_h_mm"]
ZF = Z0 - P["conn_rim_t_mm"] - P["conn_rim_c_mm"] - P["conn_spool_mm"] - P["conn_back_t_mm"]   # stand face
MOUNT = R_PLUG @ np.array([0.0, MOUNT_Y, ZF]) + T_PLUG     # centre of the connector's stand face, scan


def stadium(off=0.0):
    """Spool core outline (rounded slot along x, centred on MOUNT_Y), grown by off."""
    from shapely.geometry import LineString
    r = CORE_H / 2
    return LineString([(-CORE_W / 2 + r, MOUNT_Y), (CORE_W / 2 - r, MOUNT_Y)]).buffer(r + off, quad_segs=16)


def prism(poly, z0, z1):
    m = trimesh.creation.extrude_polygon(poly, z1 - z0)
    m.apply_translation([0, 0, z0])
    return m


def load_plug():
    """Plug F with its bulb trimmed at plug y = TRIM_Y (plug frame)."""
    p = trimesh.load(PLUG)
    keep = trimesh.creation.box([100, 100, 100])
    keep.apply_translation([0, TRIM_Y - 50, 50])
    return trimesh.boolean.intersection([p, keep], engine="manifold")


def spool_parts():
    """Back plate, core, chamfer and controller-side rim (plug frame), without plug F."""
    bt, rc, rt = P["conn_back_t_mm"], P["conn_rim_c_mm"], P["conn_rim_t_mm"]
    zc = Z0 - rt - rc                     # chamfer starts here
    back = prism(stadium(P["conn_back_out_mm"]), ZF, ZF + bt)
    core = prism(stadium(), ZF + 0.5, Z0 + 1.0)
    cham = trimesh.convex.convex_hull(np.vstack([prism(stadium(), zc - 0.01, zc).vertices,
                                                 prism(stadium(rc), Z0 - rt, Z0 - rt + 0.01).vertices]))
    rim = prism(stadium(rc), Z0 - rt, Z0)
    return [back, core, cham, rim]


def _usb_dims():
    """USB-A parking tab on the back plate's top edge (plug frame). Returns (x0, y0, z0) of the
    tab corner and the pocket box: the plug's metal shell goes in along +x -> -x, flat side down
    on the back plate's edge (thickness along y, width along z)."""
    w, t, W, L = P["usb_tab_wall_mm"], P["usb_shell_t_mm"], P["usb_shell_w_mm"], P["usb_shell_len_mm"]
    x0 = P["usb_tab_x0_mm"]
    ye = MOUNT_Y + CORE_H / 2 + P["conn_back_out_mm"]          # back plate's straight top edge
    zp = ZF + P["conn_back_t_mm"]                               # pocket floor: top of the back plate
    tab = (x0, x0 + w + L, ye - 1.0, ye + 2 * w + t, ZF, zp + W + w)
    pocket = (x0 + w, x0 + w + L + 1.0, ye + w, ye + w + t, zp, zp + W)
    return tab, pocket


def _box(b):
    x0, x1, y0, y1, z0, z1 = b
    m = trimesh.creation.box([x1 - x0, y1 - y0, z1 - z0])
    m.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return m


def usb_tab():
    return _box(_usb_dims()[0])


def usb_pocket():
    return _box(_usb_dims()[1])


def load_connector():
    """Plug F + spool + the USB tab, solid (model.py cuts the hook pockets and the USB pocket)."""
    return trimesh.boolean.union([load_plug()] + spool_parts() + [usb_tab()], engine="manifold")


def cable_envelope():
    """Space the wound cable can fill: back plate outline from the back plate to the rim."""
    return prism(stadium(P["conn_back_out_mm"]), ZF, Z0)


def frame(z_s, x_s):
    """Rotation scan -> world given where the scan's +Z (face) and +X (top edge) go."""
    z_s, x_s = np.array(z_s, float), np.array(x_s, float)
    y_s = np.cross(z_s, x_s)
    return np.column_stack([x_s, y_s, z_s])


def tf(R, mount_world):
    M = np.eye(4)
    M[:3, :3] = R
    M[:3, 3] = np.array(mount_world) - R @ MOUNT
    return M


def bar(p0, p1, w, h, up=(0, 0, 1)):
    """Rectangular bar from p0 to p1, width w (horizontal), height h."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = p1 - p0
    L = np.linalg.norm(d)
    ax = d / L
    up = np.array(up, float)
    if abs(ax @ up) > 0.9:
        up = np.array([0, 1.0, 0])
    side = np.cross(up, ax)
    side /= np.linalg.norm(side)
    up2 = np.cross(ax, side)
    b = trimesh.creation.box([L, w, h])
    M = np.eye(4)
    M[:3, :3] = np.column_stack([ax, side, up2])
    M[:3, 3] = (p0 + p1) / 2
    b.apply_transform(M)
    return b


def main():
    OUT.mkdir(exist_ok=True)
    ctrl = trimesh.util.concatenate([trimesh.load(REFS / "n64_controller_front_80k.stl"),
                                     trimesh.load(REFS / "n64_controller_back_80k.stl")])
    plug = load_plug()
    Mp = np.eye(4); Mp[:3, :3] = R_PLUG; Mp[:3, 3] = T_PLUG
    plug.apply_transform(Mp)

    rt = P["trunk_d_mm"] / 2
    hF, hS, hT = P["front_mount_z_mm"], P["side_mount_z_mm"], P["top_mount_z_mm"]
    dF, dS, yS = P["front_reach_mm"], P["side_reach_mm"], P["side_setback_mm"]
    pose = {
        # name: (face direction, top-edge direction, mount point (world), arm start on trunk)
        "T": (frame((0, 0, 1), (0, 1, 0)), (0, P["top_mount_y_mm"], hT), None),
        "F": (frame((0, -1, 0), (0, 0, 1)), (0, -dF, hF), (0, 0, hF)),
        "L": (frame((-1, 0, 0), (0, 0, 1)), (-dS, yS, hS), (0, 0, hS)),
        "R": (frame((1, 0, 0), (0, 0, 1)), (dS, yS, hS), (0, 0, hS)),
    }
    colours = {"T": "#8a8d91", "F": "#7a5aa8", "L": "#e8742a", "R": "#2f8f4e"}

    ctrls, plugs, tree, own = {}, [], [], {}
    for k, (R, mount, arm0) in pose.items():
        M = tf(R, mount)
        c = ctrl.copy(); c.apply_transform(M); ctrls[k] = c
        q = plug.copy(); q.apply_transform(M); plugs.append(q)
        normal = -R[:, 2]                      # out of the controller's back, toward the stand
        pad = P["pad_mm"]
        # backing pad behind the flange, then the arm to the trunk
        # side pads cover only the lower part of the flange: the upper part sits beside the top's back
        ph = P["side_pad_h_mm"] if k in "LR" else P["pad_h_mm"]
        pc = np.array(mount) - R[:, 0] * (P["pad_h_mm"] - ph) / 2
        parts = [bar(pc, pc + normal * pad, P["pad_w_mm"], ph, up=R[:, 0])]
        if arm0 is not None:
            # side arms leave the trunk lower and climb to the pad's bottom, under the top's plug
            low = P["side_arm_drop_mm"] if k in "LR" else 0.0
            end = np.array(mount) + normal * pad
            if low:
                end = end - R[:, 0] * (P["pad_h_mm"] - P["arm_h_mm"]) / 2 + normal * 0.0
            parts.append(bar(np.array(arm0) - np.array([0, 0, low]), end, P["arm_w_mm"], P["arm_h_mm"]))
        tree += parts
        own[k] = parts + [q]

    trunk = trimesh.creation.cylinder(radius=rt, height=hT - P["pad_mm"], sections=64)
    trunk.apply_translation([0, 0, (hT - P["pad_mm"]) / 2])
    base = trimesh.creation.cylinder(radius=P["base_d_mm"] / 2, height=P["base_h_mm"], sections=128)
    base.apply_translation([P["base_dx_mm"], P["base_dy_mm"], P["base_h_mm"] / 2])
    tree += [trunk, base]

    # ---- checks ----
    print("[i] mount point on the controller (scan):", np.round(MOUNT, 1).tolist())
    kd = {k: cKDTree(c.vertices) for k, c in ctrls.items()}
    keys = list(ctrls)
    worst = 1e9
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            d, _ = kd[b].query(ctrls[a].vertices, k=1)
            worst = min(worst, d.min())
            print(f"[{'OK' if d.min() >= P['clear_mm'] else 'X'}] {a}-{b} closest {d.min():.1f} mm")
    treem = trimesh.util.concatenate(tree)
    for k in keys:
        # everything of the stand except this controller's own pad, arm and plug
        others = [("trunk", trunk), ("base", base)] + [
            (f"{j} {n}", m) for j in keys if j != k for n, m in zip(("pad", "arm", "plug")[-len(own[j]):] if len(own[j]) == 3 else ("pad", "plug"), own[j])]
        dist = {n: kd[k].query(m.sample(20000), k=1)[0].min() for n, m in others}
        n = min(dist, key=dist.get)
        print(f"[{'OK' if dist[n] >= 2.0 else 'X'}] stand (minus {k}'s own mount) to {k}: closest {dist[n]:.1f} mm ({n})")
        mine = trimesh.util.concatenate(own[k][:-1]).sample(30000)
        d, _ = kd[k].query(mine, k=1)
        print(f"[{'OK' if d.min() >= 2.0 else 'X'}] {k}'s own pad/arm to {k}: closest {d.min():.1f} mm")
    allc = trimesh.util.concatenate(list(ctrls.values()))
    lo = min(allc.bounds[0][2], treem.bounds[0][2])
    print("[i] controller lowest point z %.1f, base top %.1f" % (allc.bounds[0][2], P["base_h_mm"]))
    every = trimesh.util.concatenate([allc, treem] + plugs)
    ext = every.bounds
    print("[i] overall X %.0f..%.0f  Y %.0f..%.0f  Z %.0f..%.0f" % (ext[0][0], ext[1][0], ext[0][1], ext[1][1], ext[0][2], ext[1][2]))
    # balance: controllers ~ equal weight, centroid of their vertices vs base disc
    cm = np.mean([c.centroid for c in ctrls.values()], axis=0)
    off = np.hypot(cm[0] - P["base_dx_mm"], cm[1] - P["base_dy_mm"])
    print("[%s] controllers' centre of mass %.0f mm from base centre (base radius %.0f)"
          % ("OK" if off < P["base_d_mm"] / 4 else "!", off, P["base_d_mm"] / 2))

    # ---- export scene ----
    scene = trimesh.Scene()
    for k, c in ctrls.items():
        cc = c.copy(); cc.visual.face_colors = trimesh.visual.color.hex_to_rgba(colours[k]); scene.add_geometry(cc, node_name="ctrl_" + k)
    st = trimesh.util.concatenate(tree + plugs)
    st.visual.face_colors = trimesh.visual.color.hex_to_rgba(P["stand_colour"])
    scene.add_geometry(st, node_name="stand")
    scene.export(OUT / "n64_tree_layout.glb")

    render(ctrls, colours, tree + plugs, OUT / "n64_tree_layout.png")


def render(ctrls, colours, stand, path):
    import pyvista as pv
    pv.OFF_SCREEN = True
    views = [("front 3/4", (-0.55, -1, 0.45)), ("front", (0, -1, 0.12)),
             ("left side", (-1, 0, 0.12)), ("top", (0.001, -0.001, 1))]
    pl = pv.Plotter(shape=(1, 4), window_size=(2400, 760), off_screen=True)
    st = trimesh.util.concatenate(stand)
    allpts = np.vstack([c.vertices for c in ctrls.values()] + [st.vertices])
    ctr = (allpts.min(0) + allpts.max(0)) / 2
    for i, (title, d) in enumerate(views):
        pl.subplot(0, i)
        pl.set_background("white")
        for k, c in ctrls.items():
            pl.add_mesh(pv.wrap(c), color=colours[k], smooth_shading=True, specular=0.3)
        pl.add_mesh(pv.wrap(st), color=P["stand_colour"], smooth_shading=False)
        floor = pv.Plane(center=(ctr[0], ctr[1], 0), direction=(0, 0, 1), i_size=420, j_size=420)
        pl.add_mesh(floor, color="#d8d8d8")
        d = np.array(d, float); d /= np.linalg.norm(d)
        up = (0, 1, 0) if title == "top" else (0, 0, 1)
        pl.camera_position = [tuple(ctr + d * 900), tuple(ctr), up]
        pl.camera.view_angle = 30
        pl.add_text(title, font_size=12, color="black")
    pl.screenshot(str(path))
    print("[OK] wrote", path)


if __name__ == "__main__":
    main()
