"""Wall scoop for a folded laptop on an openGrid Full board (bottom support only), two parts.

PLATE: 2 x 2 cell back plate with four official openGrid Bare Snaps on its back and a vertical
dovetail rail on its front. Printed flat on its back, like garmin_dock_clip.
SCOOP: a U across X (back wall, rounded floor, upright front wall) with a dovetail slot in its
back, open at the bottom and closed at the top by a 45 deg peak. It drops onto the rail from
above; its weight (and the laptop's) seats the slot's roof on the rail's peaked top. Printed
upright, as installed.

Frame while installed: X across the board, Y up, Z out of the wall (board front face at Z = 0).

    python model.py   -> output/laptop_wall_scoop_plate.stl, _scoop.stl + preview
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import cadquery as cq
import numpy as np
import trimesh

HERE = Path(__file__).resolve().parent
UPSTREAM = HERE.parent / "opengrid_tile" / "upstream"
OUT = HERE / "output"
P = json.loads((HERE / "params.json").read_text(encoding="utf-8"))

TB = P["plate_thickness_mm"]
SIDE = P["cells"] * P["pitch_mm"]
HALF = SIDE / 2
T = P["laptops_thickness_mm"]
G = T + P["pocket_clear_mm"]                 # pocket, back wall to front wall
BW, FL, FW = P["back_wall_mm"], P["floor_mm"], P["front_wall_mm"]
SW = P["scoop_width_mm"] / 2
Y_BOT = -HALF                                # scoop bottom flush with the plate bottom
Y_FLOOR = Y_BOT + FL
Y_FRONT = Y_FLOOR + P["retention_mm"]        # front wall top
Y_TOP = HALF                                 # back wall top flush with the plate top
Z_BACK = TB                                  # scoop back face on the plate front
Z_IN0 = Z_BACK + BW                          # pocket, back side
Z_IN1 = Z_IN0 + G                            # pocket, front side
Z_OUT = Z_IN1 + FW
RB, RT, RH = P["rail_base_w_mm"] / 2, P["rail_top_w_mm"] / 2, P["rail_h_mm"]
C, CD = P["slot_clear_mm"], P["slot_depth_clear_mm"]
RAIL_TOP = P["rail_top_y_mm"]


def prism_x(pts_yz, x0, x1):
    return cq.Workplane("YZ", origin=(x0, 0, 0)).polyline(pts_yz).close().extrude(x1 - x0).val()


def prism_y(pts_xz, y0, y1):
    """Polygon in the (X, Z) plane extruded from Y = y0 to y1."""
    wp = cq.Workplane("XZ", origin=(0, y1, 0)).polyline(pts_xz).close().extrude(y1 - y0)
    return wp.val()


def prism_z(pts_xy, z0, z1):
    return cq.Workplane("XY", origin=(0, 0, z0)).polyline(pts_xy).close().extrude(z1 - z0).val()


def box(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, cq.Vector(x0, y0, z0))


def load_snap():
    path = UPSTREAM / P["snap_file"]
    src = json.loads((UPSTREAM / "SOURCES.json").read_text(encoding="utf-8"))
    if path.name in src and hashlib.sha256(path.read_bytes()).hexdigest() != src[path.name]["sha256"]:
        raise RuntimeError(f"unexpected digest for {path.name}")
    solids = cq.importers.importStep(str(path)).solids().vals()
    snap = solids[0]
    for s in solids[1:]:
        snap = snap.fuse(s)
    snap = snap.clean()
    if abs(snap.BoundingBox().zlen - P["board_thickness_mm"]) > 1e-3:
        raise RuntimeError("snap does not match the Full board thickness")
    return snap.translate(cq.Vector(0, 0, -P["board_thickness_mm"]))


def peak(half_w, y_top, z0, z1):
    """Region under a 45 deg peak of the given half width, top at y_top (a 'roof' cutter)."""
    pts = [(-half_w - 60, y_top - half_w - 60), (-half_w, y_top - half_w), (0, y_top),
           (half_w, y_top - half_w), (half_w + 60, y_top - half_w - 60), (half_w + 60, -200),
           (-half_w - 60, -200)]
    return prism_z(pts, z0, z1)


def build_plate():
    outline = (cq.Workplane("XY").rect(SIDE, SIDE).extrude(TB)
               .edges("|Z").fillet(P["plate_corner_r_mm"]).val())
    rail = prism_y([(-RB, TB - 0.01), (RB, TB - 0.01), (RT, TB + RH), (-RT, TB + RH)], Y_BOT, RAIL_TOP)
    rail = rail.intersect(peak(RT, RAIL_TOP, TB - 1, TB + RH + 1))
    plate = outline.fuse(rail).clean()
    snap = load_snap()
    c = P["pitch_mm"] / 2
    for sx in (-c, c):
        for sy in (-c, c):
            plate = plate.fuse(snap.translate(cq.Vector(sx, sy, 0)))
    return plate.clean()


def slot_profile(c):
    """The rail's dovetail grown by c square to every face, plus CD of extra depth. The flanks
    keep the rail's angle (stretching them to the extra depth instead would eat the clearance at
    the rail's top corners: 0.08 mm left of 0.25, caught by the coupon 2026-12-01)."""
    k = (RT - RB) / RH                       # flank run per mm of height
    x0 = RB + c * math.hypot(1, k)           # flank at the back face, moved square out by c
    x1 = x0 + k * (RH + CD)
    return [(-x0, Z_BACK - 1), (x0, Z_BACK - 1), (x0, Z_BACK), (x1, Z_BACK + RH + CD),
            (-x1, Z_BACK + RH + CD), (-x0, Z_BACK)], x1


def build_scoop():
    prof = [(Y_BOT, Z_BACK), (Y_TOP, Z_BACK), (Y_TOP, Z_IN0), (Y_FLOOR, Z_IN0), (Y_FLOOR, Z_IN1),
            (Y_FRONT, Z_IN1), (Y_FRONT, Z_OUT), (Y_BOT + P["outer_chamfer_mm"], Z_OUT),
            (Y_BOT, Z_OUT - P["outer_chamfer_mm"])]
    body = prism_x(prof, -SW, SW)
    # the scoop: big fillets in the pocket's two bottom corners
    inner = [e for e in body.Edges()
             if abs(e.tangentAt(0.5).x) > 0.99 and abs(e.positionAt(0.5).y - Y_FLOOR) < 1e-6
             and min(abs(e.positionAt(0.5).z - Z_IN0), abs(e.positionAt(0.5).z - Z_IN1)) < 1e-6]
    if len(inner) != 2:
        raise RuntimeError(f"expected 2 pocket corner edges, found {len(inner)}")
    body = body.fillet(P["inner_r_mm"], inner)
    # lead-in chamfer on the front lip's inner edge, round on the back wall's top inner edge
    lip = [e for e in body.Edges()
           if abs(e.tangentAt(0.5).x) > 0.99 and abs(e.positionAt(0.5).y - Y_FRONT) < 1e-6
           and abs(e.positionAt(0.5).z - Z_IN1) < 1e-6]
    body = body.chamfer(P["lip_chamfer_mm"], None, lip)
    # dovetail slot: the rail grown by the clearance, open at the bottom, 45 deg peaked roof
    prof, x1 = slot_profile(C)
    slot = prism_y(prof, Y_BOT - 1, RAIL_TOP + 20)
    slot = slot.intersect(peak(x1, RAIL_TOP + C * math.sqrt(2), Z_BACK - 2, Z_BACK + RH + 2))
    return body.cut(slot).clean()


def to_mesh(shape):
    verts, tris = shape.tessellate(0.02, 0.2)
    return trimesh.Trimesh([(v.x, v.y, v.z) for v in verts], tris, process=True)


def laptop_proxy(y0):
    """The folded laptop, back on the scoop's back wall, rounded bottom edges, bottom at y0."""
    w, h, r = P["laptop_proxy_width_mm"] / 2, P["laptop_proxy_height_mm"], P["laptop_edge_r_mm"]
    lap = box(-w, w, y0, y0 + h, Z_IN0, Z_IN0 + T)
    bottom = [e for e in lap.Edges() if abs(e.tangentAt(0.5).x) > 0.99 and abs(e.positionAt(0.5).y - y0) < 1e-6]
    return lap.fillet(r, bottom)


def overhang(m, up_axis, deg, skip_below=0.3):
    pm = m.copy()
    up = np.zeros(3)
    up[up_axis] = 1.0
    h0 = pm.vertices[:, up_axis].min()
    n = pm.face_normals @ up
    zc = pm.triangles_center[:, up_axis] - h0
    steep = (n < -np.sin(np.radians(deg)) - 1e-3) & (zc > skip_below)
    return pm.area_faces[steep].sum(), zc, steep, pm


def check(plate, scoop, mp, ms):
    ok = True

    def req(cond, msg):
        nonlocal ok
        print(("[OK] " if cond else "[X]  ") + msg)
        ok &= bool(cond)

    for name, s, m in (("plate", plate, mp), ("scoop", scoop, ms)):
        req(len(s.Solids()) == 1 and s.isValid() and m.is_watertight,
            f"{name}: one valid watertight solid, {m.volume / 1000:.2f} cm3")
    ext = mp.extents
    req(ext[0] <= SIDE + 0.02 and ext[1] <= SIDE + 0.02, f"plate {ext[0]:.1f} x {ext[1]:.1f} inside 2 x 2 cells")
    req(abs(plate.BoundingBox().zmin + P["board_thickness_mm"]) < 1e-3, "snaps reach 6.8 mm into the board")

    # assembly: seated, the scoop clears the plate everywhere, and the slot roof sits on the rail
    clash = plate.intersect(scoop).Volume()
    req(clash < 1e-6, f"scoop seated on the plate: {clash:.4f} mm3 overlap")
    # the roof is the rail's peak grown by C square to its 45 deg faces: C * sqrt(2) above it
    gap = C * math.sqrt(2)
    near = plate.intersect(scoop.translate(cq.Vector(0, -(gap - 0.05), 0))).Volume()
    rest = plate.intersect(scoop.translate(cq.Vector(0, -(gap + 0.05), 0))).Volume()
    req(near < 1e-6 and rest > 0, f"scoop drops {gap:.2f} mm until the slot roof rests on the rail peak; "
        f"slot clearance {C} mm per side, {CD} mm deep")
    # the gap is C all round: shifted sideways by 0.9 C (less than the flank gap, 1.17 C
    # measured across) the scoop still clears the rail
    side = plate.intersect(scoop.translate(cq.Vector(0.9 * C, 0, 0))).Volume()
    req(side < 1e-6, f"rail clear by at least {C} mm at every flank point: {side:.4f} mm3 at 0.9 C sideways")
    # pull-off: the scoop cannot come straight off the wall (dovetail holds it)
    pulled = scoop.translate(cq.Vector(0, 0, 0.5))
    req(plate.intersect(pulled).Volume() > 0, "dovetail holds the scoop to the wall (pulled 0.5 mm out it hits the rail)")
    # lift-off: lifted above the rail it is free (it goes on and comes off from above)
    lifted = scoop.translate(cq.Vector(0, RAIL_TOP - Y_BOT + 1, 0))
    req(plate.intersect(lifted).Volume() < 1e-6, "slides on/off from above, nothing else in the way")

    # laptop: drop it in until it touches, report where it sits
    lo, hi = Y_FLOOR - 1, Y_FLOOR + 20
    for _ in range(30):
        mid = (lo + hi) / 2
        if scoop.intersect(laptop_proxy(mid)).Volume() > 1e-6:
            lo = mid
        else:
            hi = mid
    seat = hi
    req(seat - Y_FLOOR < P["inner_r_mm"], f"laptop ({T} mm) sits {seat - Y_FLOOR:.1f} mm above the floor, "
        f"cradled by the {P['inner_r_mm']} mm corners")
    req(Y_FRONT - seat >= 15, f"front wall {Y_FRONT - seat:.1f} mm above the laptop's bottom edge "
        f"(lift that much to take it out); pocket {G:.1f} mm for {T} mm")
    req(Y_FRONT < Y_TOP, f"front wall top {Y_FRONT - Y_BOT:.1f} mm, back wall {Y_TOP - Y_BOT:.1f} mm tall")

    # printing: plate on its back (Z up), scoop upright (Y up)
    a, zc, steep, pm = overhang(mp, 2, P["max_overhang_deg"])
    t = P["board_thickness_mm"]
    high = pm.area_faces[steep & (zc > t + 0.05)].sum()
    req(high < 0.5, f"plate prints on its back: {high:.2f} mm2 steep overhang above the snaps "
        f"(rail flanks lean {math.degrees(math.atan((RT - RB) / RH)):.0f} deg)")
    a, zc, steep, pm = overhang(ms, 1, P["max_overhang_deg"])
    req(a < 0.5, f"scoop prints upright: {a:.2f} mm2 steeper than {P['max_overhang_deg']} deg "
        f"(slot roof 45 deg, outer chamfer 45 deg)")
    return ok, seat


def preview(mp, ms, lap, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(15, 5))
    light = np.array([0.4, 0.7, 0.6]) / np.linalg.norm([0.4, 0.7, 0.6])
    views = [([mp], 25, -60, "plate (rail) and scoop apart"), ([mp, ms, lap], 20, -40, "scoop on the plate, laptop in"),
             ([mp, ms, lap], 0, 0, "side")]
    cols = [(0.6, 0.6, 0.65), (0.85, 0.55, 0.15), (0.25, 0.25, 0.3)]
    for i, (meshes, e, az, title) in enumerate(views):
        ax = fig.add_subplot(1, 3, i + 1, projection="3d")
        if i == 0:
            meshes = [mp, ms.copy()]
            meshes[1].apply_translation([0, 0, 45])
        for k, mesh in enumerate(meshes):
            tri = mesh.triangles[:, :, [0, 2, 1]] * np.array([1, -1, 1])
            sh = 0.35 + 0.65 * np.abs((mesh.face_normals[:, [0, 2, 1]] * np.array([1, -1, 1])) @ light)
            col = cols[k]
            ax.add_collection3d(Poly3DCollection(tri, facecolors=np.c_[sh * col[0], sh * col[1], sh * col[2]],
                                                 edgecolor="none", alpha=0.35 if k == 2 else 1.0))
        allv = np.vstack([m.vertices for m in meshes[:2]])[:, [0, 2, 1]] * np.array([1, -1, 1])
        lo, hi = allv.min(0), allv.max(0)
        cc, rr = (lo + hi) / 2, (hi - lo).max() / 2 + 4
        ax.set_xlim(cc[0] - rr, cc[0] + rr); ax.set_ylim(cc[1] - rr, cc[1] + rr); ax.set_zlim(cc[2] - rr, cc[2] + rr)
        ax.set_xlabel("X"); ax.set_ylabel("into the wall"); ax.set_zlabel("Y up")
        ax.view_init(e, az)
        ax.set_title(title)
    plt.tight_layout()
    plt.savefig(path, dpi=90)


if __name__ == "__main__":
    plate, scoop = build_plate(), build_scoop()
    mp, ms = to_mesh(plate), to_mesh(scoop)
    good, seat = check(plate, scoop, mp, ms)
    OUT.mkdir(exist_ok=True)
    if good:
        pp = mp.copy()                                    # plate on its back, snaps down
        pp.apply_translation([0, 0, -pp.bounds[0][2]])
        pp.export(OUT / "laptop_wall_scoop_plate.stl")
        sp = ms.copy()                                    # scoop upright: installed Y -> print Z
        sp.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
        sp.apply_translation(-sp.bounds[0] * [0, 0, 1])
        sp.export(OUT / "laptop_wall_scoop_scoop.stl")
        lap = to_mesh(laptop_proxy(seat).intersect(box(-SW - 10, SW + 10, -HALF, HALF + 30, 0, 80)))
        preview(mp, ms, lap, OUT / "laptop_wall_scoop_preview.png")
        print("[OK] wrote plate + scoop STLs and preview")
    sys.exit(0 if good else 1)
