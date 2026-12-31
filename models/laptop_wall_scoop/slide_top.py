"""Two-stage sliding top for the laptop wall scoop (user 2026-12-02, refs/sketch_drop_pins.jpg).

Three pieces stacked out from the wall, each riding on the one behind it on a dovetail:
  PLATE   the same 2 x 2 openGrid plate as the scoop (fixed rail).
  BLOCK 1 hangs from the plate's rail by its slot roof and slides up and down it. It sticks out
          from the wall as far as the laptop, so it sits on the laptop's top edge wherever that is
          (the 8" or the 9.5" laptop, either way up the travel).
  BLOCK 2 a slim fin on block 1's front. A dovetail key at its top rides in a slot down block 1's
          front: it hangs on the slot's floor and falls past the laptop's front face (a fence).
          A 4 mm rod (4 x 30.15 on hand) pushed across the top of that slot keeps the key in, so
          pushing block 2 up far enough lifts block 1 too. A toe at block 2's foot is the finger
          rest: one finger lifts block 2 clear of the laptop, then both blocks.
Round 2 (user: "too brutalist ... pleasing shapes where function is not affected", "remove a
laptop with one hand, lifting the whole thing with a finger"): tapered rounded section, arched
top, slim fin, the toe, and the rod stop.

Assembly: key into block 1's front slot from the top, slide down, push the rod in from the left
side; then drop block 1 onto the plate's rail from above.
Both blocks print upright (as installed): overhangs are 45 deg slot/key ends and roofs only.

    python slide_top.py   -> output/slide_top_block1.stl, _block2.stl, _preview.png
"""
import math
import sys

import cadquery as cq
import numpy as np
import trimesh

import model as M

P = M.P
SC = 0.10                     # sliding fit per side: the coupon's 0.10 fell out under its own weight
LAP_SHORT, LAP_TALL = 8.0 * 25.4, 9.5 * 25.4        # the two laptops' heights standing up
RANGE = LAP_TALL - LAP_SHORT + P["pitch_mm"]        # block 1 travel: both laptops, any grid row
ENGAGE = 25.0                 # least plate rail kept inside block 1's slot at the top of the travel
L1 = ENGAGE + RANGE + 5.0     # block 1 length
Z1F = M.Z_IN0 + M.T + 1.5     # block 1's front face: 1.5 mm in front of the 22 mm laptop
W1_BACK, W1_FRONT = 40.0, 34.0
R1_BACK, R1_FRONT = 2.0, 5.0
TOP_R = 10.0                  # block 1's arched top, front edge
FLOOR = 4.0                   # block 1's front slot floor, above its bottom (at the face)
KEY = 20.0                    # block 2's dovetail key length
ROD_D = 4.0                   # stop rod, 4 x 30.15
ROD_DOWN = 8.0                # rod centre below block 1's top
W2, D2 = 24.0, 9.0            # block 2 fin: width, depth
R2 = 4.0
TRAVEL2 = L1 - ROD_DOWN - ROD_D / 2 - FLOOR - KEY  # block 2 travel on block 1
HANG = TRAVEL2 - 4.0          # block 2 hangs this far below block 1 (lifts 4 mm clear of it)
L2 = HANG + FLOOR + KEY
TOE, TOE_H, TOE_R = 12.0, 6.0, 12.0                 # finger rest: reach, thickness, blend


def dove(z0, d, c=0.0, extra=0.0):
    """Dovetail section in (X, Z): base on the face at z0, growing in direction d (+1/-1).
    c > 0 gives the matching slot (flanks moved square out by c, plus `extra` depth)."""
    k = (M.RT - M.RB) / M.RH
    x0 = M.RB + c * math.hypot(1, k)
    h = M.RH + extra
    x1 = x0 + k * h
    if c == 0.0:
        return [(-x0, z0 - 0.01 * d), (x0, z0 - 0.01 * d), (x1, z0 + d * h), (-x1, z0 + d * h)], x1
    return [(-x0, z0 - d), (x0, z0 - d), (x0, z0), (x1, z0 + d * h), (-x1, z0 + d * h), (-x0, z0)], x1


def above_45(y_face, z_face, z_far, y_hi):
    """Region above a 45 deg plane rising from (y_face at z_face) toward z_far (for key/floor ends)."""
    d = 1 if z_far > z_face else -1
    span = abs(z_far - z_face) + 2
    pts = [(y_face - 1, z_face - d), (y_face - 1 + span, z_face - d + d * span),
           (y_hi, z_face - d + d * span), (y_hi, z_face - d)]
    return M.prism_x(pts, -50, 50)


def fillet_y_edges(body, picks):
    for z, r in picks:
        e = [e for e in body.Edges() if abs(e.tangentAt(0.5).y) > 0.99 and abs(e.positionAt(0.5).z - z) < 1e-6]
        body = body.fillet(r, e)
    return body


def build_block1():
    """Hanging at its lowest: back slot roof on the plate rail's peak. Returns (solid, bottom y, top y)."""
    k = (M.RT - M.RB) / M.RH
    x1b = M.RB + SC * math.hypot(1, k) + k * (M.RH + M.CD)
    apex = M.RAIL_TOP + SC * math.sqrt(2)
    top = apex + 3.0
    yb = top - L1
    hb, hf = W1_BACK / 2, W1_FRONT / 2
    sec = M.prism_y([(-hb, M.Z_BACK), (hb, M.Z_BACK), (hf, Z1F), (-hf, Z1F)], yb, top)
    sec = fillet_y_edges(sec, [(M.Z_BACK, R1_BACK), (Z1F, R1_FRONT)])
    side = M.prism_x([(yb, M.Z_BACK), (yb, Z1F - 1.5), (yb + 1.5, Z1F), (top, Z1F), (top, M.Z_BACK)], -30, 30)
    arch = [e for e in side.Edges() if abs(e.tangentAt(0.5).x) > 0.99 and abs(e.positionAt(0.5).y - top) < 1e-6]
    arch_f = [e for e in arch if abs(e.positionAt(0.5).z - Z1F) < 1e-6]
    side = side.fillet(TOP_R, arch_f)
    arch_b = [e for e in side.Edges() if abs(e.tangentAt(0.5).x) > 0.99 and abs(e.positionAt(0.5).y - top) < 1e-6
              and abs(e.positionAt(0.5).z - M.Z_BACK) < 1e-6]
    side = side.fillet(3.0, arch_b)
    body = sec.intersect(side)
    # back slot: rides the plate rail, open below, 45 deg peaked roof
    prof, _ = dove(M.Z_BACK, +1, SC, M.CD)
    s = M.prism_y(prof, yb - 1, M.RAIL_TOP + 20).intersect(M.peak(x1b, apex, M.Z_BACK - 2, M.Z_BACK + M.RH + 2))
    body = body.cut(s)
    # front slot for block 2's key: open at the top, 45 deg floor rising into the block
    y_floor = yb + FLOOR
    prof, _ = dove(Z1F, -1, SC, M.CD)
    s = M.prism_y(prof, y_floor - 10, top + 1).intersect(above_45(y_floor, Z1F, Z1F - M.RH - M.CD, top + 2))
    body = body.cut(s)
    # stop rod across the front slot near the top, teardrop hole (point up), blind at the right
    yr, zr, r = top - ROD_DOWN, Z1F - (M.RH + M.CD) / 2, ROD_D / 2
    rod = cq.Solid.makeCylinder(r, 40, cq.Vector(-26, yr, zr), cq.Vector(1, 0, 0))
    tear = M.prism_x([(yr, zr - r * 0.7071), (yr + r * 0.7071, zr - r * 0.7071), (yr + r * 1.4142, zr),
                      (yr + r * 0.7071, zr + r * 0.7071), (yr, zr + r * 0.7071)], -26, 14)
    body = body.cut(rod.intersect(M.box(-30, 14, yr - 5, yr + 5, zr - 5, zr + 5)).fuse(tear))
    return body.clean(), yb, top, y_floor, (yr, zr)


def build_block2(y_floor):
    """Hanging at its lowest: the key's 45 deg underside on block 1's front slot floor."""
    top = y_floor + KEY
    yb = top - L2
    zf = Z1F + D2
    fin = M.prism_y([(-W2 / 2, Z1F), (W2 / 2, Z1F), (W2 / 2, zf), (-W2 / 2, zf)], yb, top)
    fin = fillet_y_edges(fin, [(zf, R2)])
    # side silhouette: rounded top front, toe at the foot with a concave blend up into the fin
    zt = zf + TOE
    ay, az_ = yb + TOE_H, zt - 2            # concave blend: toe top -> fin front, radius TOE_R
    by, bz = yb + TOE_H + TOE_R, zf
    ch = math.hypot(by - ay, bz - az_)
    sag = TOE_R - math.sqrt(TOE_R ** 2 - (ch / 2) ** 2)
    ny, nz = (bz - az_) / ch, (ay - by) / ch  # chord normal toward the inside corner: a cove
    mid = ((ay + by) / 2 + sag * ny, (az_ + bz) / 2 + sag * nz)
    side = (cq.Workplane("YZ").moveTo(yb, Z1F).lineTo(yb, zt).lineTo(yb + TOE_H - 2, zt)
            .threePointArc((yb + TOE_H - 2 + 2 * 0.7071, zt - 2 + 2 * 0.7071), (ay, az_))
            .threePointArc(mid, (by, bz))
            .lineTo(top - R2, zf).threePointArc((top - R2 + R2 * 0.7071, zf - R2 + R2 * 0.7071), (top, zf - R2))
            .lineTo(top, Z1F).close()
            .extrude(30, both=True).val())
    # plan 0.5 past the silhouette: a face shared by both left an open seam at the toe tip
    toe_plan = M.prism_y([(-W2 / 2, Z1F), (W2 / 2, Z1F), (W2 / 2, zt + 0.5), (-W2 / 2, zt + 0.5)], yb, yb + TOE_H + TOE_R + 1)
    toe_plan = fillet_y_edges(toe_plan, [(zt + 0.5, 8.0)])
    body = fin.fuse(toe_plan).clean().intersect(side)
    prof, _ = dove(Z1F, -1)
    key = M.prism_y(prof, y_floor - 10, top).intersect(above_45(y_floor, Z1F, Z1F - M.RH, top + 2))
    return body.fuse(key).clean(), yb, top


def laptop_top(y_top, t=M.T):
    lap = M.box(-70, 70, y_top - 120, y_top, M.Z_IN0, M.Z_IN0 + t)
    top = [e for e in lap.Edges() if abs(e.tangentAt(0.5).x) > 0.99 and abs(e.positionAt(0.5).y - y_top) < 1e-6]
    return lap.fillet(P["laptop_edge_r_mm"], top)


def up(s, dy):
    return s.translate(cq.Vector(0, dy, 0))


def hits(a, b):
    return a.intersect(b).Volume() > 1e-6


def preview(scenes, titles, path):
    """All meshes of a view in ONE collection, so matplotlib depth-sorts them together
    (separate collections are drawn in list order: round 1 showed block 1 over the plate)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(14, 15))
    light = np.array([0.4, 0.7, 0.6]) / np.linalg.norm([0.4, 0.7, 0.6])
    for i, (scene, (title, el, az)) in enumerate(zip(scenes, titles)):
        ax = fig.add_subplot(2, 2, i + 1, projection="3d")
        tris, cols = [], []
        for m, col, a in scene:
            tri = m.triangles[:, :, [0, 2, 1]] * np.array([1, -1, 1])
            sh = 0.35 + 0.65 * np.abs((m.face_normals[:, [0, 2, 1]] * np.array([1, -1, 1])) @ light)
            tris.append(tri)
            cols.append(np.c_[sh * col[0], sh * col[1], sh * col[2], np.full(len(sh), a)])
        ax.add_collection3d(Poly3DCollection(np.concatenate(tris), facecolors=np.concatenate(cols), edgecolor="none"))
        ax.set_xlim(-45, 45); ax.set_ylim(-75, 15); ax.set_zlim(-125, 30)
        ax.set_box_aspect((90, 90, 155), zoom=1.25)
        ax.set_axis_off()
        ax.view_init(el, az)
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
    b1, y1b, y1t, y_floor, (yr, zr) = build_block1()
    b2, y2b, y2t = build_block2(y_floor)
    rod = cq.Solid.makeCylinder(ROD_D / 2 - 0.05, 30.15, cq.Vector(14 - 30.15, yr, zr), cq.Vector(1, 0, 0))
    req(all(s.isValid() and len(s.Solids()) == 1 for s in (b1, b2)), "blocks: one valid solid each")
    req(not hits(plate, b1) and not hits(b1, b2) and not hits(b1, rod) and not hits(b2, rod), "all hanging: no overlaps")
    req(hits(plate, up(b1, -0.2)) and hits(b1, up(b2, -0.2)), "each block hangs (cannot drop further)")
    req(hits(plate, b1.translate(cq.Vector(0, 0, 0.5))) and hits(b1, b2.translate(cq.Vector(0, 0, 0.5))),
        "dovetails hold each block on")
    eng = M.RAIL_TOP - max(M.Y_BOT, y1b + RANGE)
    req(eng >= ENGAGE - 1e-6, f"block 1 travels {RANGE:.0f} mm (8\" to 9.5\" = {LAP_TALL - LAP_SHORT:.0f} plus one "
        f"grid pitch); at the top {eng:.0f} mm of the plate rail is still in its slot")
    # block 2: free up to the rod, then the rod carries block 1
    req(not hits(up(b2, TRAVEL2 - 0.3), rod) and hits(up(b2, TRAVEL2 + 0.3), rod),
        f"block 2 slides {TRAVEL2:.0f} mm up block 1, then its key meets the rod (lifts block 1 too)")
    req(abs((y1b - y2b) - HANG) < 1e-6 and y2b + TRAVEL2 > y1b + 1,
        f"block 2 hangs {HANG:.0f} mm below block 1; lifted it clears block 1's bottom by {y2b + TRAVEL2 - y1b:.0f}")
    for t in (M.T, 41.69 - M.T):
        for lift in (0.0, RANGE):
            lap = laptop_top(y1b + lift, t)
            b1s, b2s = up(b1, lift), up(b2, lift)
            fence = hits(b2s.translate(cq.Vector(0, 0, -(Z1F - (M.Z_IN0 + t)) - 0.2)), lap)
            req(not hits(b1s, lap) and not hits(b2s, lap) and hits(up(b1s, -0.2), lap) and fence,
                f"laptop {t:.1f} thick, block 1 up {lift:.0f}: block 1 sits on it, block 2 {Z1F - (M.Z_IN0 + t):.1f} mm "
                f"off its face, {HANG:.0f} mm down")
    m1, m2, mp = M.to_mesh(b1), M.to_mesh(b2), M.to_mesh(plate)
    req(m1.is_watertight and m2.is_watertight, f"watertight: block 1 {m1.volume / 1000:.1f} cm3, block 2 {m2.volume / 1000:.1f} cm3")
    bb1, bb2 = b1.BoundingBox(), b2.BoundingBox()
    print(f"     block 1 {bb1.xlen:.0f} x {bb1.ylen:.0f} tall x {bb1.zlen:.1f}; block 2 {bb2.xlen:.0f} x {bb2.ylen:.0f} "
          f"x {bb2.zlen:.1f} (toe); toe front {bb2.zmax:.1f} mm off the board")
    for nm, m in (("block 1", m1), ("block 2", m2)):
        a = M.overhang(m, 1, P["max_overhang_deg"])[0]
        req(a < 0.5, f"{nm} prints upright: {a:.2f} mm2 steeper than {P['max_overhang_deg']} deg")
    if ok:
        for nm, m in (("block1", m1), ("block2", m2)):
            pm = m.copy()
            pm.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
            pm.apply_translation(-pm.bounds[0])
            pm.export(M.OUT / f"slide_top_{nm}.stl")
        grey, c1, c2, lc = (0.25, 0.25, 0.28), (0.85, 0.55, 0.15), (0.2, 0.6, 0.85), (0.6, 0.6, 0.65)
        mr = M.to_mesh(rod)
        lift = 30.0
        lap = M.to_mesh(laptop_top(y1b + lift))
        m1u, m2u, mru = (M.to_mesh(up(s, lift)) for s in (b1, b2, rod))
        m2l = M.to_mesh(up(b2, TRAVEL2))
        preview([[(mp, grey, 1), (m1, c1, 1), (m2, c2, 1)],
                 [(mp, grey, 1), (m1u, c1, 1), (m2u, c2, 1), (lap, lc, 0.5)],
                 [(mp, grey, 1), (m1u, c1, 1), (m2u, c2, 1), (lap, lc, 0.5)],
                 [(mp, grey, 1), (m1, c1, 1), (m2l, c2, 1)]],
                [("empty: both hang", 15, -50), ("on a laptop", 15, -50), ("on a laptop, side", 0, 0),
                 ("block 2 pushed up to the rod", 15, -50)],
                M.OUT / "slide_top_preview.png")
        print("[OK] wrote slide_top_block1.stl, slide_top_block2.stl, slide_top_preview.png")
    sys.exit(0 if ok else 1)
