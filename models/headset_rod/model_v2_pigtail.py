"""openGrid one-cell pigtail hook for a headset and its charging cord (v2).

A back plate with one official openGrid Bare Snap and an open corkscrew (pigtail) angled up out of
the wall. The short thin charging cord is twisted in between the coils, where it stays when the
headset lifts off; the headset hangs by its back band over the top of the coils. Pull the cell off
the wall and the cord comes with it. v1 (a spool rod with V notches) is model_v1_notch.py.

Frame while installed: X across the board, Y up, Z out of the wall (board front face at Z = 0).
Printed lying on its back (snap on the plate); the coil axis then leans tilt_deg from vertical.

    python model.py   -> output/headset_rod.stl + preview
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
P = json.loads((HERE / "params_v2_pigtail.json").read_text(encoding="utf-8"))

SIDE = P["pitch_mm"]
TB = P["plate_thickness_mm"]
TILT = P["tilt_deg"]
R = P["coil_r_mm"]
A = P["wire_w_mm"] / 2                       # radial half-width of the wire
F = P["wire_flat_mm"] / 2                    # half of the inner/outer flats
H = F + A / math.tan(math.radians(P["wire_flank_deg"]))   # axial half-height of the wire
PITCH = 2 * H + P["coil_gap_mm"]
L = P["length_mm"]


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


def coil_local():
    """Collar plus coil along +Z from the plate front (z = 0) to the top of the last turn (z = L)."""
    e, c = P["root_embed_mm"], P["collar_mm"]
    collar = cq.Workplane("XY").workplane(offset=-e).circle(R + A).extrude(e + c)
    z0 = c - H + 0.6                          # first turn starts inside the collar
    z1 = L - H
    helix = cq.Wire.makeHelix(pitch=PITCH, height=z1 - z0, radius=R, center=cq.Vector(0, 0, z0))
    pts = [(R + A, -F), (R + A, F), (R, H), (R - A, F), (R - A, -F), (R, -H)]
    prof = cq.Workplane("XZ", origin=(0, 0, z0)).polyline(pts).close()
    coil = prof.sweep(cq.Workplane(obj=helix), isFrenet=True)
    return collar.union(coil).val(), (z1 - z0) / PITCH


def build():
    plate = (cq.Workplane("XY").rect(SIDE, SIDE).extrude(TB)
             .edges("|Z").fillet(P["plate_corner_r_mm"]))
    try:
        plate = plate.faces(">Z").edges().chamfer(P["chamfer_mm"])
    except Exception:
        print("     plate chamfer refused")
    plate = plate.val()
    coil, turns = coil_local()
    coil = coil.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), -TILT).translate(cq.Vector(0, 0, TB))
    keep = cq.Solid.makeBox(SIDE * 3, SIDE * 3, 200, cq.Vector(-SIDE * 1.5, -SIDE * 1.5, 0.5))
    coil = coil.intersect(keep)               # the buried collar must not poke out of the back
    part = plate.fuse(coil).clean()
    part = part.fuse(load_snap()).clean()
    return part, turns


def to_mesh(shape):
    verts, tris = shape.tessellate(0.02, 0.2)
    return trimesh.Trimesh([(v.x, v.y, v.z) for v in verts], tris, process=True)


def check(part, m, turns):
    ok = True

    def req(cond, msg):
        nonlocal ok
        print(("[OK] " if cond else "[X]  ") + msg)
        ok &= bool(cond)

    req(len(part.Solids()) == 1 and part.isValid(), "one valid solid")
    req(m.is_watertight and m.is_volume, f"watertight mesh, volume {m.volume / 1000:.2f} cm3")
    bb = part.BoundingBox()
    req(m.extents[0] <= SIDE + 0.02, f"no wider than one cell: {m.extents[0]:.2f} mm (cell {SIDE:.0f})")
    req(abs(bb.zmin + P["board_thickness_mm"]) < 1e-3, "snap reaches 6.8 mm into the board")
    req(m.bounds[0][2] >= -P["board_thickness_mm"] - 1e-3, "nothing behind the snap")
    out = TB + L * math.cos(math.radians(TILT))
    print(f"     coil: {2 * (R + A):.0f} mm across, {turns:.1f} turns, pitch {PITCH:.1f} mm, "
          f"{P['coil_gap_mm']} mm gap between turns; tip {out:.1f} mm out from the wall; "
          f"top {m.bounds[1][1] - SIDE / 2:+.1f} mm vs the cell's top edge")
    req(turns >= 2.0, f"at least two turns ({turns:.2f})")

    pm = m.copy()
    pm.apply_translation([0, 0, -pm.bounds[0][2]])
    n, zc = pm.face_normals, pm.triangles_center[:, 2]
    steep = n[:, 2] < -np.sin(np.radians(P["max_overhang_deg"])) - 1e-3
    t = P["board_thickness_mm"]
    high = steep & (zc > t + 0.05)
    worst = np.degrees(np.arcsin(np.clip(-n[zc > t + 0.05][:, 2], -1, 1))).max()
    req(pm.area_faces[high].sum() < 1.0,
        f"prints without support: {pm.area_faces[high].sum():.2f} mm2 steeper than "
        f"{P['max_overhang_deg']} deg above the plate back (worst face {worst:.0f} deg)")
    return ok


def preview(m, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(15, 5))
    light = np.array([0.4, 0.7, 0.6]) / np.linalg.norm([0.4, 0.7, 0.6])
    views = [(25, -60, "front"), (0, 0, "side: angled up"), (60, -90, "from above")]
    for i, (e, az, title) in enumerate(views):
        ax = fig.add_subplot(1, 3, i + 1, projection="3d")
        tri = m.triangles[:, :, [0, 2, 1]] * np.array([1, -1, 1])
        sh = 0.35 + 0.65 * np.abs((m.face_normals[:, [0, 2, 1]] * np.array([1, -1, 1])) @ light)
        col = (0.85, 0.55, 0.15)
        ax.add_collection3d(Poly3DCollection(tri, facecolors=np.c_[sh * col[0], sh * col[1], sh * col[2]],
                                             edgecolor="none"))
        lo = m.bounds[0][[0, 2, 1]] * np.array([1, -1, 1])
        hi = m.bounds[1][[0, 2, 1]] * np.array([1, -1, 1])
        lo, hi = np.minimum(lo, hi), np.maximum(lo, hi)
        cc, rr = (lo + hi) / 2, (hi - lo).max() / 2
        ax.set_xlim(cc[0] - rr, cc[0] + rr); ax.set_ylim(cc[1] - rr, cc[1] + rr); ax.set_zlim(cc[2] - rr, cc[2] + rr)
        ax.set_xlabel("X"); ax.set_ylabel("into the wall"); ax.set_zlabel("Y up")
        ax.view_init(e, az)
        ax.set_title(title)
    plt.tight_layout()
    plt.savefig(path, dpi=90)


if __name__ == "__main__":
    part, turns = build()
    mesh = to_mesh(part)
    good = check(part, mesh, turns)
    OUT.mkdir(exist_ok=True)
    if good:
        printed = mesh.copy()
        printed.apply_translation([0, 0, -printed.bounds[0][2]])
        printed.export(OUT / "headset_rod_v2_pigtail.stl")
        preview(mesh, OUT / "headset_rod_v2_pigtail_preview.png")
        print("[OK] wrote", OUT / "headset_rod_v2_pigtail.stl")
    sys.exit(0 if good else 1)
