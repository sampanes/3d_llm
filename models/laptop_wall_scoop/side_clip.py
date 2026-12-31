"""Sideways clip for the laptop wall scoop plate (user sketch 2026-12-02, refs/sketch_side_clip.jpg).

Same 2 x 2 plate and dovetail rail as the scoop. Instead of a U seen from the side (laptop drops in
from above), this piece is a C seen from ABOVE: back wall on the rail, a side wall, and a front lip.
The folded laptop's vertical side edge slides into it sideways. It drops onto the rail from above
like the scoop (slot open at the bottom, 45 deg peaked roof), with the same fit (slot_clear_mm).

Made in both hands: _R holds the laptop's right-hand edge (side wall on the right, opens to the
left, facing the wall); _L is its mirror. Printed upright like the scoop: every layer is the same C,
so the only overhang is the slot's 45 deg roof.

    python side_clip.py   -> output/laptop_wall_side_clip_L.stl, _R.stl, _preview.png
"""
import math
import sys

import cadquery as cq
import numpy as np
import trimesh

import model as M

P = M.P
FW = P["front_wall_mm"]
# Round 2 (user: "shaped just like our current one ... needs to be MORE boxy and wider"): the front
# lip runs the full width (as wide as the back wall), small square-ish corners instead of the
# scoop's 10 mm rounds, small outer chamfer. A box sleeve open on one side, top and bottom.
INNER_R = 2.5                        # just under the laptop's ~3 mm edge round, so the edge seats
OUTER_CH = 1.5
# Round 3 (user: "roomier pocket"): 28 mm instead of the scoop's 24.3 for the 22 mm laptop.
POCKET = 28.0
Z_IN1 = M.Z_IN0 + POCKET             # front lip's inner face
Z_OUT = Z_IN1 + FW
X_SIDE_IN = M.SW - FW                # inner face of the side wall
X_LIP = -M.SW                        # front lip's free end, flush with the back wall's free end
RET = X_SIDE_IN - X_LIP


def build_right():
    """Side wall at +X, opening toward -X (holds the laptop's right-hand edge, facing the wall)."""
    ch = OUTER_CH
    prof = [(-M.SW, M.Z_BACK), (M.SW, M.Z_BACK), (M.SW, Z_OUT - ch), (M.SW - ch, Z_OUT),
            (X_LIP, Z_OUT), (X_LIP, Z_IN1), (X_SIDE_IN, Z_IN1), (X_SIDE_IN, M.Z_IN0),
            (-M.SW, M.Z_IN0)]
    body = M.prism_y(prof, M.Y_BOT, M.Y_TOP)
    vert = lambda e: abs(e.tangentAt(0.5).y) > 0.99
    at = lambda e, x, z: abs(e.positionAt(0.5).x - x) < 1e-6 and abs(e.positionAt(0.5).z - z) < 1e-6
    inner = [e for e in body.Edges() if vert(e) and (at(e, X_SIDE_IN, M.Z_IN0) or at(e, X_SIDE_IN, Z_IN1))]
    if len(inner) != 2:
        raise RuntimeError(f"expected 2 pocket corner edges, found {len(inner)}")
    body = body.fillet(INNER_R, inner)
    lip = [e for e in body.Edges() if vert(e) and at(e, X_LIP, Z_IN1)]
    body = body.chamfer(P["lip_chamfer_mm"], None, lip)
    free = [e for e in body.Edges() if vert(e) and at(e, -M.SW, M.Z_IN0)]   # back wall's free end
    body = body.fillet(1.5, free)
    outer = [e for e in body.Edges() if vert(e) and (at(e, X_LIP, Z_OUT) or at(e, -M.SW, M.Z_BACK))]
    body = body.chamfer(OUTER_CH, None, outer)
    prof, x1 = M.slot_profile(M.C)
    slot = M.prism_y(prof, M.Y_BOT - 1, M.RAIL_TOP + 20)
    slot = slot.intersect(M.peak(x1, M.RAIL_TOP + M.C * math.sqrt(2), M.Z_BACK - 2, M.Z_BACK + M.RH + 2))
    return body.cut(slot).clean()


def laptop_corner(x_edge):
    """Laptop proxy: rounded right-hand edge at x_edge, back on the back wall's front face."""
    w, r = P["laptop_proxy_width_mm"], P["laptop_edge_r_mm"]
    lap = M.box(x_edge - w, x_edge, M.Y_BOT - 30, M.Y_TOP + 30, M.Z_IN0, M.Z_IN0 + M.T)
    edge = [e for e in lap.Edges() if abs(e.tangentAt(0.5).y) > 0.99 and abs(e.positionAt(0.5).x - x_edge) < 1e-6]
    return lap.fillet(r, edge)


def seat_laptop(clip):
    """Push the laptop edge in until it touches the corner fillets (bisection)."""
    lo, hi = X_LIP + 5, X_SIDE_IN          # lo is clear, hi touches the side wall
    for _ in range(20):
        mid = (lo + hi) / 2
        if laptop_corner(mid).intersect(clip).Volume() < 1e-6:
            lo = mid
        else:
            hi = mid
    return lo


def preview(mp, mr, ml, lap, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(16, 5.5))
    light = np.array([0.4, 0.7, 0.6]) / np.linalg.norm([0.4, 0.7, 0.6])

    def draw(ax, m, col, alpha=1.0):
        tri = m.triangles[:, :, [0, 2, 1]] * np.array([1, -1, 1])
        sh = 0.35 + 0.65 * np.abs((m.face_normals[:, [0, 2, 1]] * np.array([1, -1, 1])) @ light)
        ax.add_collection3d(Poly3DCollection(tri, facecolors=np.c_[sh * col[0], sh * col[1], sh * col[2], np.full(len(sh), alpha)],
                                             edgecolor="none"))

    views = [(25, -60, "R clip lifted off the rail"),
             (25, -60, "R clip on the plate, laptop edge in"),
             (89, -90, "from above: the C")]
    mr_apart = mr.copy()
    mr_apart.apply_translation([0, 25, 0])
    scenes = [[(mp, (0.5, 0.5, 0.55), 1.0), (mr_apart, (0.85, 0.55, 0.15), 1.0)],
              [(mp, (0.5, 0.5, 0.55), 1.0), (mr, (0.85, 0.55, 0.15), 1.0), (lap, (0.55, 0.55, 0.6), 0.35)],
              [(mp, (0.5, 0.5, 0.55), 1.0), (mr, (0.85, 0.55, 0.15), 1.0), (lap, (0.55, 0.55, 0.6), 0.35)]]
    for i, ((e, az, title), scene) in enumerate(zip(views, scenes)):
        ax = fig.add_subplot(1, 3, i + 1, projection="3d")
        for m, col, a in scene:
            draw(ax, m, col, a)
        lo, hi = np.array([-45, -45, -45]), np.array([45, 45, 45])
        ax.set_xlim(lo[0], hi[0]); ax.set_ylim(lo[1] - 30, hi[1] - 30); ax.set_zlim(lo[2], hi[2])
        ax.set_xlabel("X"); ax.set_ylabel("into the wall"); ax.set_zlabel("Y up")
        ax.view_init(e, az)
        ax.set_title(title)
    plt.tight_layout()
    plt.savefig(path, dpi=90)


if __name__ == "__main__":
    ok = True

    def req(cond, msg):
        global ok
        print(("[OK] " if cond else "[X]  ") + msg)
        ok &= bool(cond)

    plate = M.build_plate()
    right = build_right()
    left = right.mirror("YZ")
    req(right.isValid() and len(right.Solids()) == 1, "R clip: one valid solid")
    req(left.isValid() and len(left.Solids()) == 1, "L clip: one valid solid")
    req(plate.intersect(right).Volume() < 1e-6, "R clip seated on the plate: no overlap")
    req(plate.intersect(left).Volume() < 1e-6, "L clip seated on the plate: no overlap")
    drop = M.C * math.sqrt(2)
    req(plate.intersect(right.translate(cq.Vector(0, -(drop + 0.05), 0))).Volume() > 1e-6,
        f"R clip rests on the rail peak (drops {drop:.2f} mm)")
    req(plate.intersect(right.translate(cq.Vector(0, 0, 0.5))).Volume() > 1e-6,
        "dovetail holds it to the wall (pulled 0.5 mm out it hits the rail)")
    bb = right.BoundingBox()
    req(bb.xmin >= -M.HALF - 1e-6 and bb.xmax <= M.HALF + 1e-6 and bb.ymin >= -M.HALF - 1e-6 and bb.ymax <= M.HALF + 1e-6,
        f"inside the 2 x 2 area: {bb.xlen:.1f} x {bb.ylen:.1f} mm, {bb.zlen:.1f} mm off the wall")
    xe = seat_laptop(right)
    lap = laptop_corner(xe)
    cover = xe - X_LIP
    req(cover >= 40, f"laptop ({M.T:.0f} mm, pocket {POCKET:.1f}) goes in until its edge is {X_SIDE_IN - xe:.1f} mm "
        f"from the side wall (corners r {INNER_R}); the lip covers {cover:.1f} mm of its face")

    mp, mr, ml, mlap = (M.to_mesh(s) for s in (plate, right, left, lap))
    req(mr.is_watertight and ml.is_watertight, f"watertight, {mr.volume / 1000:.1f} cm3 each")
    area = M.overhang(mr, 1, P["max_overhang_deg"])[0]
    req(area < 0.5, f"prints upright: {area:.2f} mm2 steeper than {P['max_overhang_deg']} deg (slot roof 45 deg)")
    if ok:
        for tag, m in (("R", mr), ("L", ml)):
            pm = m.copy()
            pm.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
            pm.apply_translation(-pm.bounds[0])
            pm.export(M.OUT / f"laptop_wall_side_clip_{tag}.stl")
        preview(mp, mr, ml, mlap, M.OUT / "laptop_wall_side_clip_preview.png")
        print("[OK] wrote side clip STLs and preview")
    sys.exit(0 if ok else 1)
