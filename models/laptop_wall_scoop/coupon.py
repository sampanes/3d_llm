"""Dovetail fit coupon for the laptop wall scoop (same profile and print orientations).

RAIL: a short piece of the plate's rail on a thin base, printed flat on its back (as the plate).
SLOTS: three short blocks with the scoop's slot at three clearances, printed upright (as the
scoop), open at the bottom with the 45 deg peaked roof. Notches on top count the clearance:
1 = tightest. Slide each onto the rail from the rail's peaked end; keep the one that slides on
by hand without wobble, and put its clearance in params.json slot_clear_mm.

    python coupon.py                      -> output/coupon_rail.stl, output/coupon_slots.stl
    python coupon.py 0 0.05 0.10 --tag 2  -> output/coupon_slots2.stl (blocks only, reuse the rail)

Round 1 (0.15/0.25/0.35, 2026-12-01): all three fit and all wobble a little, so the fit is
tighter than 0.15. Round 2 brackets it: 0.00 should not go on, 0.10 should still wobble.
"""
import math
import sys

import cadquery as cq
import numpy as np
import trimesh

import model as M

CLEARS = [0.15, 0.25, 0.35]
TAG = ""
BASE_T = 2.5
RAIL_LEN = 26.0
BLOCK_H = 20.0
WALL = 3.0


def rail_piece():
    base = M.box(-M.RT - 6, M.RT + 6, 0, RAIL_LEN, M.TB - BASE_T, M.TB)
    rail = M.prism_y([(-M.RB, M.TB - 0.01), (M.RB, M.TB - 0.01), (M.RT, M.TB + M.RH), (-M.RT, M.TB + M.RH)],
                     0, RAIL_LEN)
    rail = rail.intersect(M.peak(M.RT, RAIL_LEN, M.TB - 1, M.TB + M.RH + 1))
    return base.fuse(rail).clean()


def slot_block(c, notches):
    prof, x1 = M.slot_profile(c)
    hw = x1 + WALL
    depth = M.RH + M.CD
    blk = M.box(-hw, hw, 0, BLOCK_H, M.TB, M.TB + depth + WALL)
    slot = M.prism_y(prof, -1, BLOCK_H + 20)
    roof = BLOCK_H - 3.0
    slot = slot.intersect(M.peak(x1, roof, M.TB - 2, M.TB + M.RH + 2))
    blk = blk.cut(slot)
    for k in range(notches):                     # clearance marks on the top face
        x = -hw + 3 + 2.5 * k
        blk = blk.cut(M.box(x, x + 1.2, BLOCK_H - 1.0, BLOCK_H + 1, M.TB + depth + WALL - 1.0, M.TB + depth + WALL + 1))
    return blk.clean()


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--tag" in args:
        i = args.index("--tag")
        TAG = args[i + 1]
        del args[i:i + 2]
    if args:
        CLEARS = [float(v) for v in args]
    rail = rail_piece()
    blocks = [slot_block(c, k + 1) for k, c in enumerate(CLEARS)]
    ok = rail.isValid() and all(b.isValid() for b in blocks)
    # each block must slide over the rail (no overlap when seated) and stop on the peak
    for c, b in zip(CLEARS, blocks):
        seat = b.translate(cq.Vector(0, RAIL_LEN - (BLOCK_H - 3.0) + c * math.sqrt(2), 0))
        clash = rail.intersect(seat).Volume()
        if c <= 0:      # the zero block is the deliberate too-tight end of the bracket
            print(f"[--] clearance {c}: seated overlap {clash:.4f} mm3 (line-to-line, meant to bind)")
            continue
        print(f"[{'OK' if clash < 1e-6 else 'X'}] clearance {c}: seated overlap {clash:.4f} mm3")
        ok &= clash < 1e-6
    rm = M.to_mesh(rail)
    rm.apply_translation([0, 0, -rm.bounds[0][2]])
    meshes = []
    for k, b in enumerate(blocks):
        m = M.to_mesh(b)
        m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
        m.apply_translation([-m.bounds[0][0] + k * (m.extents[0] + 4), -m.bounds[0][1], -m.bounds[0][2]])
        meshes.append(m)
    sm = trimesh.util.concatenate(meshes)
    if ok:
        if not TAG:
            rm.export(M.OUT / "coupon_rail.stl")
        sm.export(M.OUT / f"coupon_slots{TAG}.stl")
        print(f"[OK] rail {rm.extents.round(1)}, slots {sm.extents.round(1)}")
    sys.exit(0 if ok else 1)
