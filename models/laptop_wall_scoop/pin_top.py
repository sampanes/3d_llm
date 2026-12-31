"""Drop-pin top for the laptop wall scoop (user sketch 2026-12-02, refs/sketch_drop_pins.jpg).

A block on its own 2 x 2 plate ABOVE the laptop, same dovetail rail and drop-on fit as the scoop.
Two loose hex pins slide down through it under their own weight ("like those hexagon fidgets"):
  PIN A (back) lands on the laptop's top edge.
  PIN B (front) misses the laptop and falls past its front face: a fence the laptop cannot tip
  forward through. Its back face is flat, so a forward push jams it sideways instead of lifting it.
Each pin has a tab on top: it stops the pin on the block's top and is the finger lift.
Use: lift both tabs, tilt the laptop back into place, let go. Out: lift B's tab, tip the laptop.

The pins travel far enough to cover one whole openGrid pitch (28 mm) of gap between the block's
bottom and the laptop's top, so any grid row works: mount the plate in the lowest row that clears
the laptop.

Prints: BLOCK upright (as installed: slot open at the bottom, vertical bores, only overhang the
slot roof); PINS lying on their flat back face (hex 30 deg facets, tab flush with the bed).

    python pin_top.py              -> output/pin_top_block.stl, pin_top_pins.stl, _preview.png
    python pin_top.py coupon 0.10 0.20 0.30  -> output/pin_coupon.stl (bores + short pins)
"""
import math
import sys

import cadquery as cq
import numpy as np
import trimesh

import model as M

P = M.P
AF = 10.0                      # pin hex across flats (flats face the wall and the room)
PIN_CLEAR = 0.20               # per side, placeholder until the coupon says otherwise
W = 30.0                       # block width (X)
WALL = 3.0
ZA = M.Z_IN0 + 10.0            # pin A centre: its flat bottom sits on the laptop's top face
B_GAP = 1.0                    # pin B back face to the 22 mm laptop's front face
ZB = M.Z_IN0 + M.T + B_GAP + AF / 2
Z_FRONT = ZB + AF / 2 + PIN_CLEAR + WALL
TRAVEL_A = P["pitch_mm"] + 4.0         # below the block: reaches the laptop across a whole pitch
FENCE = 16.0                           # pin B hangs at least this far past the laptop's top
TRAVEL_B = TRAVEL_A + FENCE
TAB_W, TAB_H = 22.0, 6.0
TIP_CH = 3.0                   # front chamfer on each tip (lead-in), back stays square
OUTER_CH = 1.5


def hex_pts(af, cz=0.0):
    r = af / 2 / math.cos(math.radians(30))
    return [(r * math.cos(math.radians(a)), cz + r * math.sin(math.radians(a))) for a in range(0, 360, 60)]


def bore(cz, c, y0, y1):
    return M.prism_y(hex_pts(AF + 2 * c, cz), y0, y1)


def build_block(c=PIN_CLEAR):
    hw = W / 2
    body = M.box(-hw, hw, M.Y_BOT, M.Y_TOP, M.Z_BACK, Z_FRONT)
    vert = [e for e in body.Edges() if abs(e.tangentAt(0.5).y) > 0.99 and e.positionAt(0.5).z > M.Z_BACK + 1]
    body = body.chamfer(OUTER_CH, None, vert)
    for cz in (ZA, ZB):
        body = body.cut(bore(cz, c, M.Y_BOT - 1, M.Y_TOP + 1))
    prof, x1 = M.slot_profile(M.C)
    slot = M.prism_y(prof, M.Y_BOT - 1, M.RAIL_TOP + 20)
    slot = slot.intersect(M.peak(x1, M.RAIL_TOP + M.C * math.sqrt(2), M.Z_BACK - 2, M.Z_BACK + M.RH + 2))
    return body.cut(slot).clean()


def build_pin(cz, travel, y_top=M.Y_TOP):
    """Pin hanging fully down (tab on the block's top face at y_top), centre at Z = cz."""
    y_tip = M.Y_BOT - travel
    shaft = M.prism_y(hex_pts(AF, cz), y_tip, y_top)
    tab = M.box(-TAB_W / 2, TAB_W / 2, y_top, y_top + TAB_H, cz - AF / 2, cz + AF / 2)
    pin = shaft.fuse(tab).clean()
    tip = [e for e in pin.Edges() if abs(e.tangentAt(0.5).x) > 0.99
           and abs(e.positionAt(0.5).y - y_tip) < 1e-6 and abs(e.positionAt(0.5).z - (cz + AF / 2)) < 1e-6]
    if len(tip) != 1:
        raise RuntimeError(f"expected 1 front tip edge, found {len(tip)}")
    return pin.chamfer(TIP_CH, None, tip)


def laptop_top(y_top, t=M.T):
    """Top of the folded laptop: back on Z_IN0, rounded top edges, top face at y_top."""
    lap = M.box(-60, 60, y_top - 80, y_top, M.Z_IN0, M.Z_IN0 + t)
    top = [e for e in lap.Edges() if abs(e.tangentAt(0.5).x) > 0.99 and abs(e.positionAt(0.5).y - y_top) < 1e-6]
    return lap.fillet(P["laptop_edge_r_mm"], top)


def pin_rest(pin, lap):
    """Raise the pin until it clears the laptop (bisection): how far it stops above full drop."""
    if pin.intersect(lap).Volume() < 1e-6:
        return 0.0
    lo, hi = 0.0, 80.0
    for _ in range(25):
        mid = (lo + hi) / 2
        if pin.translate(cq.Vector(0, mid, 0)).intersect(lap).Volume() < 1e-6:
            hi = mid
        else:
            lo = mid
    return hi


def to_bed(m):
    """Pins: lying on the back flat (installed -Z already faces down). Block: rotate Y up -> Z up."""
    pm = m.copy()
    pm.apply_translation(-pm.bounds[0])
    return pm


def preview(scene_sets, titles, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(16, 6))
    light = np.array([0.4, 0.7, 0.6]) / np.linalg.norm([0.4, 0.7, 0.6])
    for i, (scene, (title, el, az)) in enumerate(zip(scene_sets, titles)):
        ax = fig.add_subplot(1, len(scene_sets), i + 1, projection="3d")
        for m, col, a in scene:
            tri = m.triangles[:, :, [0, 2, 1]] * np.array([1, -1, 1])
            sh = 0.35 + 0.65 * np.abs((m.face_normals[:, [0, 2, 1]] * np.array([1, -1, 1])) @ light)
            ax.add_collection3d(Poly3DCollection(
                tri, facecolors=np.c_[sh * col[0], sh * col[1], sh * col[2], np.full(len(sh), a)], edgecolor="none"))
        ax.set_xlim(-45, 45); ax.set_ylim(-75, 15); ax.set_zlim(-75, 40)
        ax.set_xlabel("X"); ax.set_ylabel("into the wall"); ax.set_zlabel("Y up")
        ax.view_init(el, az)
        ax.set_title(title)
    plt.tight_layout()
    plt.savefig(path, dpi=90)


def coupon(clears):
    """One block with a bore per clearance (notches on the front count them, 1 = tightest) and a
    short pin per bore (same notches on its tab). Block printed upright, pins flat, like the real parts."""
    h, pitch = 14.0, AF + 8.0
    n = len(clears)
    hw = AF / 2 / math.cos(math.radians(30)) + 4.0
    blk = M.box(-hw, hw, 0, h, 0, n * pitch)
    for k, c in enumerate(clears):
        cz = pitch / 2 + k * pitch
        blk = blk.cut(M.prism_y(hex_pts(AF + 2 * c, cz), -1, h + 1))
        for j in range(k + 1):
            x = -hw + 0.0
            z = cz - 4 + 2.2 * j
            blk = blk.cut(M.box(x - 1, x + 1.0, h - 4, h + 1, z, z + 1.2))
    pb = M.to_mesh(blk)
    pb.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
    pb.apply_translation(-pb.bounds[0])
    out = [pb]
    for k, c in enumerate(clears):
        pin = M.prism_y(hex_pts(AF, 0.0), 0, 30)
        pin = pin.fuse(M.box(-TAB_W / 2, TAB_W / 2, 30, 30 + TAB_H, -AF / 2, AF / 2)).clean()
        for j in range(k + 1):
            x = -TAB_W / 2 + 2 + 2.2 * j
            pin = pin.cut(M.box(x, x + 1.2, 30 + TAB_H - 1.0, 30 + TAB_H + 1, -AF / 2 - 1, AF / 2 + 1))
        pm = M.to_mesh(pin)
        pm.apply_translation(-pm.bounds[0] + [pb.bounds[1][0] + 6 + k * (TAB_W + 4), 0, 0])
        out.append(pm)
    return trimesh.util.concatenate(out)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "coupon":
        clears = [float(v) for v in sys.argv[2:]] or [0.10, 0.20, 0.30]
        m = coupon(clears)
        print(f"[OK] coupon {clears}: watertight {m.is_watertight}, {m.volume / 1000:.1f} cm3")
        m.export(M.OUT / "pin_coupon.stl")
        print("[OK] wrote output/pin_coupon.stl")
        sys.exit(0)

    ok = True

    def req(cond, msg):
        global ok
        print(("[OK] " if cond else "[X]  ") + msg)
        ok &= bool(cond)

    plate = M.build_plate()
    block = build_block()
    pa, pb = build_pin(ZA, TRAVEL_A), build_pin(ZB, TRAVEL_B)
    req(block.isValid() and len(block.Solids()) == 1, "block: one valid solid")
    req(plate.intersect(block).Volume() < 1e-6, "block seated on the plate: no overlap")
    drop = M.C * math.sqrt(2)
    req(plate.intersect(block.translate(cq.Vector(0, -(drop + 0.05), 0))).Volume() > 1e-6,
        f"block rests on the rail peak (drops {drop:.2f} mm)")
    req(plate.intersect(block.translate(cq.Vector(0, 0, 0.5))).Volume() > 1e-6, "dovetail holds it to the wall")
    for nm, pin in (("A", pa), ("B", pb)):
        req(pin.intersect(block).Volume() < 1e-6, f"pin {nm} hangs in its bore without touching ({PIN_CLEAR} per side)")
    bb = block.BoundingBox()
    req(bb.ymin >= -M.HALF - 1e-6 and bb.ymax <= M.HALF + 1e-6,
        f"block {bb.xlen:.0f} wide x {bb.ylen:.0f} tall, {bb.zlen:.1f} mm off the plate (front at {Z_FRONT:.1f})")

    # the laptop's top anywhere from just under the block to one pitch lower; both laptops
    for t in (M.T, 41.69 - M.T):
        for gap in (1.0, P["pitch_mm"] + 1.0):
            lap = laptop_top(M.Y_BOT - gap, t)
            ra, rb = pin_rest(pa, lap), pin_rest(pb, lap)
            hang = (M.Y_BOT - TRAVEL_B) - (M.Y_BOT - gap)
            req(ra > 0.5 and rb == 0.0 and hang < -10,
                f"laptop {t:.1f} mm, top {gap:.0f} mm under the block: A rests on it ({ra:.1f} up), "
                f"B passes in front, {-hang:.0f} mm past its top, {ZB - AF / 2 - (M.Z_IN0 + t):.1f} mm off its face")

    mb, ma, mpb = (M.to_mesh(s) for s in (block, pa, pb))
    req(mb.is_watertight and ma.is_watertight and mpb.is_watertight,
        f"watertight: block {mb.volume / 1000:.1f} cm3, pins {ma.volume / 1000:.1f} + {mpb.volume / 1000:.1f} cm3")
    req(M.overhang(mb, 1, P["max_overhang_deg"])[0] < 0.5, "block prints upright: only the 45 deg slot roof")
    req(M.overhang(ma, 2, P["max_overhang_deg"])[0] < 0.5 and M.overhang(mpb, 2, P["max_overhang_deg"])[0] < 0.5,
        "pins print lying on their back flat: no overhang")
    if ok:
        pm = mb.copy()
        pm.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
        pm.apply_translation(-pm.bounds[0])
        pm.export(M.OUT / "pin_top_block.stl")
        a, b = to_bed(ma), to_bed(mpb)
        b.apply_translation([a.bounds[1][0] + 5, 0, 0])
        trimesh.util.concatenate([a, b]).export(M.OUT / "pin_top_pins.stl")
        mp = M.to_mesh(plate)
        lap = M.to_mesh(laptop_top(M.Y_BOT - 10.0))
        ra = pin_rest(pa, laptop_top(M.Y_BOT - 10.0))
        ma_up = ma.copy(); ma_up.apply_translation([0, ra, 0])
        ma_lift, mb_lift = ma.copy(), mpb.copy()
        ma_lift.apply_translation([0, TRAVEL_A + 2, 0]); mb_lift.apply_translation([0, TRAVEL_B + 2, 0])
        grey, blk, pin, lapc = (0.5, 0.5, 0.55), (0.85, 0.55, 0.15), (0.2, 0.6, 0.85), (0.55, 0.55, 0.6)
        preview([[(mp, grey, 1), (mb, blk, 1), (ma_lift, pin, 1), (mb_lift, pin, 1)],
                 [(mp, grey, 1), (mb, blk, 0.35), (ma_up, pin, 1), (mpb, pin, 1), (lap, lapc, 0.5)],
                 [(mp, grey, 1), (mb, blk, 0.35), (ma_up, pin, 1), (mpb, pin, 1), (lap, lapc, 0.5)]],
                [("pins lifted (putting the laptop in)", 20, -60),
                 ("pins down: A on the laptop, B in front", 20, -60),
                 ("from the side", 0, 0)],
                M.OUT / "pin_top_preview.png")
        print("[OK] wrote pin_top_block.stl, pin_top_pins.stl, pin_top_preview.png")
    sys.exit(0 if ok else 1)
