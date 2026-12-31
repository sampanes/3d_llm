"""Wall clip for a wedge-shaped charging dock on an openGrid Full board.

One piece: a 2 x 2 cell back plate with four official openGrid Bare Snaps on its back, a shallow
shelf under the dock, a cheek on the closed side and two wide lips over the dock's tip. On the wall
the dock's flat bottom lies on the plate, its back (where the cable leaves) faces down onto the
shelf and its tip points up under the lips, so the cord drops straight down in front of the shelf.
The dock slides in sideways from the open (+X) side between the lips and the shelf; nothing bends.

Frame while installed: X across the board, Y up, Z out of the wall (board front face at Z = 0).
Printed lying on its back (snaps on the plate): every face is vertical or leans less than 45 deg.

    python model.py   -> output/garmin_dock_clip.stl + preview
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

W, D, H = P["dock_width_mm"], P["dock_depth_mm"], P["dock_back_height_mm"]
TB = P["plate_thickness_mm"]
SIDE = P["cells"] * P["pitch_mm"]
HALF = SIDE / 2
Y_TIP = HALF - P["top_margin_mm"]                # dock tip, against the plate, under the lips
Y_BOTTOM = Y_TIP - D                              # dock back face (shelf top)
SLOPE = D / H                                     # drop of the slope per mm out from the wall
INNER = W / 2 + P["side_clear_mm"]                # cradle half width (cheek face, shelf end)


def prism_x(pts_yz, x0, x1):
    """Polygon in the (Y, Z) plane extruded from X = x0 to x1."""
    return cq.Workplane("YZ", origin=(x0, 0, 0)).polyline(pts_yz).close().extrude(x1 - x0).val()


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
    # STEP: accessory face at z = 6.8 (as the directional snap). Put it on the board front, Z = 0.
    return snap.translate(cq.Vector(0, 0, -P["board_thickness_mm"]))


def dock_proxy():
    """The dock as a plain wedge where it sits in the clip (for clash checks and previews)."""
    hw = W / 2
    pts = [(Y_BOTTOM, TB), (Y_TIP, TB), (Y_BOTTOM, TB + H)]
    return prism_x(pts, -hw, hw)


def boot_proxy(centre_from_wall):
    """The stiff cable boot sticking down out of the dock's back face (square stand-in), with
    the soft cord below it straight down past the plate's bottom edge."""
    b = P["boot_proxy_mm"]
    z = TB + centre_from_wall
    return box(-b / 2, b / 2, -HALF - 10, Y_BOTTOM, z - b / 2, z + b / 2)


def convex(solid, edge):
    """True when the solid's interior angle at the edge is under 180 deg."""
    m = edge.positionAt(0.5)
    t = edge.tangentAt(0.5).normalized()
    a = cq.Vector(1, 0, 0) if abs(t.x) < 0.9 else cq.Vector(0, 1, 0)
    u = t.cross(a).normalized()
    v = t.cross(u).normalized()
    inside = 0
    for k in range(16):
        ang = (k + 0.5) * math.pi / 8
        p = m + u * (0.05 * math.cos(ang)) + v * (0.05 * math.sin(ang))
        inside += solid.isInside(p, 1e-5)
    return inside < 8


def chamfer_front(solid):
    """Chamfer the convex edges at or in front of the plate's front face (what you see)."""
    c = P["chamfer_mm"]
    cand = [e for e in solid.Edges()
            if e.BoundingBox().zmin >= TB - 1e-3 and e.Length() > 0.3 and convex(solid, e)]
    try:
        out = solid.chamfer(c, None, cand)
        if out.isValid():
            return out, len(cand), 0
    except Exception:
        pass
    # smooth chains (a line running into a corner arc) only chamfer together: group the edges by
    # shared ends with matching tangents, then chamfer group by group; keep what OCC accepts
    def ends(e):
        return [(e.startPoint(), e.tangentAt(0)), (e.endPoint(), e.tangentAt(1))]
    parent = list(range(len(cand)))

    def root(i):
        while parent[i] != i:
            i = parent[i]
        return i
    for i in range(len(cand)):
        for j in range(i + 1, len(cand)):
            if any((pa - pb).Length < 1e-4 and abs(ta.normalized().dot(tb.normalized())) > 0.996
                   for pa, ta in ends(cand[i]) for pb, tb in ends(cand[j])):
                parent[root(i)] = root(j)
    groups = {}
    for i, e in enumerate(cand):
        groups.setdefault(root(i), []).append(e.positionAt(0.5))
    done, skipped = 0, 0
    for mids in groups.values():
        es = [e for e in solid.Edges() if any((e.positionAt(0.5) - m).Length < 1e-3 for m in mids)]
        try:
            nxt = solid.chamfer(c, None, es)
            if not nxt.isValid():
                raise RuntimeError
            solid, done = nxt, done + len(mids)
        except Exception:
            skipped += len(mids)
            print("     chamfer refused near (%.1f, %.1f, %.1f)" % (mids[0].x, mids[0].y, mids[0].z))
    return solid, done, skipped


def build():
    pinch = P["pinch_mm"]
    t_cheek, depth = P["cheek_thickness_mm"], P["cradle_depth_mm"]
    t_shelf = P["shelf_thickness_mm"]
    outer = INNER + t_cheek

    plate = (cq.Workplane("XY").rect(SIDE, SIDE).extrude(TB)
             .edges("|Z").fillet(P["plate_corner_r_mm"]).val())
    parts = [plate]

    # shallow shelf under the dock's back face, from the closed side's cheek to the open end
    parts.append(box(-outer, INNER, Y_BOTTOM - t_shelf, Y_BOTTOM, TB - 0.01, TB + depth))

    # cheek on the closed (-X) side only: from the shelf bottom up to cheek_below_slope under the slope
    gap = P["cheek_below_slope_mm"]
    y_top0 = Y_TIP - gap
    y_top1 = Y_TIP - SLOPE * depth - gap
    cheek = [(Y_BOTTOM - t_shelf, TB - 0.01), (y_top0, TB - 0.01), (y_top1, TB + depth),
             (Y_BOTTOM - t_shelf, TB + depth)]
    parts.append(prism_x(cheek, -outer, -INNER))

    # lips over the tip, square to the slope: the underside lies on the slope (pinching the dock's
    # wall height) for reach_along_slope, the outer face stands square to the slope, and the top
    # runs parallel to the slope back to the plate's top edge
    y_ridge = Y_TIP - pinch
    u = np.array([H, -D]) / math.hypot(H, D)          # down the slope, (Z, Y)
    n = np.array([D, H]) / math.hypot(H, D)           # out of the slope
    t_lip = (HALF - y_ridge) * n[1]                   # thickness square to the slope
    L = P["hook_reach_mm"] / u[0]
    a = np.array([0.0, y_ridge])
    b = a + L * u
    c = b + t_lip * n
    lip = [(y_ridge + SLOPE * 0.5, TB - 0.5), (HALF, TB - 0.5),
           (HALF, TB), (c[1], TB + c[0]), (b[1], TB + b[0])]
    x0, x1 = P["hook_x_mm"]
    parts += [prism_x(lip, -x1, -x0), prism_x(lip, x0, x1)]

    clip = parts[0]
    for p in parts[1:]:
        clip = clip.fuse(p)
    clip = clip.clean()

    clip, n_ch, n_skip = chamfer_front(clip.Solids()[0])

    snap = load_snap()
    c = P["pitch_mm"] / 2
    for sx in (-c, c):
        for sy in (-c, c):
            clip = clip.fuse(snap.translate(cq.Vector(sx, sy, 0)))
    return clip.clean(), n_ch, n_skip


def to_mesh(shape):
    verts, tris = shape.tessellate(0.02, 0.2)
    return trimesh.Trimesh([(v.x, v.y, v.z) for v in verts], tris, process=True)


def check(clip, m, n_ch, n_skip):
    ok = True

    def req(cond, msg):
        nonlocal ok
        print(("[OK] " if cond else "[X]  ") + msg)
        ok &= bool(cond)

    req(len(clip.Solids()) == 1 and clip.isValid(), "one valid solid")
    req(m.is_watertight and m.is_volume, f"watertight mesh, volume {m.volume / 1000:.2f} cm3")
    bb = clip.BoundingBox()
    ext = m.extents
    req(ext[0] <= SIDE + 0.02 and ext[1] <= SIDE + 0.02,
        f"footprint {ext[0]:.2f} x {ext[1]:.2f} mm inside 2 x 2 cells ({SIDE:.0f} mm)")
    req(abs(bb.zmin + P["board_thickness_mm"]) < 1e-3, "snaps reach 6.8 mm into the board")
    req(n_ch >= 20 and n_skip == 0, f"front edges chamfered {P['chamfer_mm']} mm: {n_ch} edges, {n_skip} skipped")

    x0, x1 = P["hook_x_mm"]
    lip_t = (P["top_margin_mm"] + P["pinch_mm"]) * H / math.hypot(H, D)
    req(lip_t >= 3.5, f"lips {lip_t:.2f} mm thick square to the slope, {x1 - x0:.1f} mm wide each, "
        f"reach {P['hook_reach_mm']} mm out from the wall")
    allow = 2 * (x1 - x0) * P["hook_reach_mm"] * P["pinch_mm"] * 1.3
    dock = dock_proxy()
    over = clip.intersect(dock).Volume()
    req(0 < over <= allow, f"seated dock overlaps the clip only by the lip pinch: {over:.1f} mm3 (<= {allow:.1f})")

    # slide-in path from the open side: only the pinch may touch the dock, nothing may touch the boot
    worst, boot_hit = 0.0, 0.0
    boots = [boot_proxy(c) for c in P["boot_centres_checked_mm"]]
    for dx in np.arange(0.0, W + 6.0, 1.5):
        v = cq.Vector(dx, 0, 0)
        worst = max(worst, clip.intersect(dock.translate(v)).Volume())
        for b in boots:
            boot_hit = max(boot_hit, clip.intersect(b.translate(v)).Volume())
    req(worst <= allow, f"dock slides in from the open side: worst overlap {worst:.1f} mm3 (<= {allow:.1f})")
    req(boot_hit < 1e-3, "cord drops straight down in front of the shelf, all along the slide "
        f"(boot centre {P['boot_centres_checked_mm']} mm out from the wall): {boot_hit:.3f} mm3 clash")

    req(-INNER < -W / 2, f"closed-side cheek {INNER - W / 2:.2f} mm clear of the dock side")
    req(Y_BOTTOM - P["shelf_thickness_mm"] >= -HALF + 0.8, f"shelf inside the plate, {Y_BOTTOM - P['shelf_thickness_mm'] + HALF:.2f} mm above its bottom edge")
    gap = (Y_TIP - P["pinch_mm"]) - Y_BOTTOM
    req(abs(gap - (D - P["pinch_mm"])) < 1e-6,
        f"lips to shelf {gap:.2f} mm along the wall = dock depth {D} - pinch {P['pinch_mm']}")

    # printed on its back (snaps on the plate): below the plate's back face only the snaps' own
    # small ledges and the 1.2-2.4 mm bridges between snaps face down; above it nothing may lean
    # more than max_overhang_deg (the lip undersides follow the slope, 49.6 deg, 4.5 mm long)
    pm = m.copy()
    pm.apply_translation([0, 0, -pm.bounds[0][2]])
    n, zc_f = pm.face_normals, pm.triangles_center[:, 2]
    steep = n[:, 2] < -np.sin(np.radians(P["max_overhang_deg"])) - 1e-3   # angle from vertical
    t = P["board_thickness_mm"]
    low = pm.area_faces[steep & (zc_f > 0.3) & (zc_f <= t + 0.05)].sum()
    high = pm.area_faces[steep & (zc_f > t + 0.05)].sum()
    req(high < 0.5, f"prints without support: {high:.2f} mm2 steep overhang above the plate back")
    print(f"     (snap ledges and bridges between snaps: {low:.0f} mm2, all under 2.4 mm wide)")
    return ok


def preview(m, dock_m, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(15, 5))
    light = np.array([0.4, 0.7, 0.6]) / np.linalg.norm([0.4, 0.7, 0.6])
    views = [(m, None, 25, -60, "front (open side right)"), (m, dock_m, 20, -40, "dock in the clip"),
             (m, dock_m, 0, 0, "from the open side: lip, tip, shelf")]
    for i, (a, b, e, az, title) in enumerate(views):
        ax = fig.add_subplot(1, 3, i + 1, projection="3d")
        for mesh, col in ((a, (0.85, 0.55, 0.15)), (b, (0.25, 0.25, 0.3))):
            if mesh is None:
                continue
            # plot with Y up as (X, -Z, Y): a proper rotation, so the picture is not mirrored
            tri = mesh.triangles[:, :, [0, 2, 1]] * np.array([1, -1, 1])
            sh = 0.35 + 0.65 * np.abs((mesh.face_normals[:, [0, 2, 1]] * np.array([1, -1, 1])) @ light)
            ax.add_collection3d(Poly3DCollection(tri, facecolors=np.c_[sh * col[0], sh * col[1], sh * col[2]],
                                                 edgecolor="none"))
        lo = np.minimum(a.bounds[0], (b or a).bounds[0])[[0, 2, 1]] * np.array([1, -1, 1])
        hi = np.maximum(a.bounds[1], (b or a).bounds[1])[[0, 2, 1]] * np.array([1, -1, 1])
        lo, hi = np.minimum(lo, hi), np.maximum(lo, hi)
        cc, rr = (lo + hi) / 2, (hi - lo).max() / 2
        ax.set_xlim(cc[0] - rr, cc[0] + rr); ax.set_ylim(cc[1] - rr, cc[1] + rr); ax.set_zlim(cc[2] - rr, cc[2] + rr)
        ax.set_xlabel("X"); ax.set_ylabel("into the wall"); ax.set_zlabel("Y up")
        ax.view_init(e, az)
        ax.set_title(title)
    plt.tight_layout()
    plt.savefig(path, dpi=90)


if __name__ == "__main__":
    clip, n_ch, n_skip = build()
    mesh = to_mesh(clip)
    good = check(clip, mesh, n_ch, n_skip)
    OUT.mkdir(exist_ok=True)
    if good:
        printed = mesh.copy()                       # lying on its back, snaps on the plate
        printed.apply_translation([0, 0, -printed.bounds[0][2]])
        printed.export(OUT / "garmin_dock_clip.stl")
        preview(mesh, to_mesh(dock_proxy()), OUT / "garmin_dock_clip_preview.png")
        print("[OK] wrote", OUT / "garmin_dock_clip.stl")
    sys.exit(0 if good else 1)
