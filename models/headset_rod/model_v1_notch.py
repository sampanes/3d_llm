"""openGrid one-cell headset rod that also stores the headset's charging cord.

A back plate with one official openGrid Bare Snap and a short rod angled up out of the wall. The
rod is a stadium in section (flat top, so the headset's back band does not roll) and flares at
the tip into a rim. The charging cord wraps round the rod like a spool: its USB-A plug parks in a
pocket in the tip end, the cable comes back into the spool through a V notch in the rim's
underside, and the cable near the magnetic end pinches into a V slot in the plate's bottom edge.
The headset hangs over the wrapped rod and lifts off; the whole cell pulls off the wall with the
cord still on it.

Frame while installed: X across the board, Y up, Z out of the wall (board front face at Z = 0).
Printed lying on its back (snap on the plate); the rod then leans tilt_deg from vertical.

    python model_v1_notch.py                  -> output/headset_rod_v1_notch.stl + preview
    python model_v1_notch.py --rod-length 56  -> output/headset_rod_v1_notch_L56.stl (2x rod, 2026-12-01)
    ... --gusset 5  -> adds a 5 mm fin under the rod, from near the plate's bottom edge to where the
    flare starts (user sketch 2026-12-01). It fills the plate's V slot and the spool's underside.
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
P = json.loads((HERE / "params_v1_notch.json").read_text(encoding="utf-8"))
TAG = ""
if "--rod-length" in sys.argv:          # e.g. --rod-length 56 -> headset_rod_v1_notch_L56.stl
    P["rod_length_mm"] = float(sys.argv[sys.argv.index("--rod-length") + 1])
    TAG = f"_L{P['rod_length_mm']:g}"
GUSSET = 0.0
if "--gusset" in sys.argv:              # e.g. --gusset 5 -> a 5 mm fin under the rod, tag _G5
    GUSSET = float(sys.argv[sys.argv.index("--gusset") + 1])
    TAG += f"_G{GUSSET:g}"

SIDE = P["pitch_mm"]
TB = P["plate_thickness_mm"]
CW, CH = P["core_w_mm"], P["core_h_mm"]
R = P["flange_radial_mm"]
L = P["rod_length_mm"]
FLARE = R / math.tan(math.radians(P["flare_angle_deg"]))   # axial length of the flare
Z_FLARE = L - P["rim_mm"] - FLARE                            # core ends, flare starts (local)
TILT = P["tilt_deg"]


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


def stadium(w, h):
    return cq.Workplane("XY").slot2D(w, h)


def rod_local():
    """The rod along +Z from its root (z = -root_embed) to its tip (z = L)."""
    e = P["root_embed_mm"]
    core = stadium(CW, CH).extrude(Z_FLARE + e).translate((0, 0, -e))
    flare = (cq.Workplane("XY").workplane(offset=Z_FLARE).slot2D(CW, CH)
             .workplane(offset=FLARE).slot2D(CW + 2 * R, CH + 2 * R).loft())
    rim = (cq.Workplane("XY").workplane(offset=L - P["rim_mm"])
           .slot2D(CW + 2 * R, CH + 2 * R).extrude(P["rim_mm"]))
    rod = core.union(flare).union(rim)
    try:
        rod = rod.faces(">Z").edges().chamfer(min(P["chamfer_mm"], P["rim_mm"] - 0.3))
    except Exception:
        print("     tip chamfer refused")
    # USB-A pocket in the tip end
    w, h, d = P["usb_pocket_w_mm"], P["usb_pocket_h_mm"], P["usb_pocket_depth_mm"]
    rod = rod.cut(cq.Workplane("XY").box(w, h, d + 1, centered=(True, True, False))
                  .translate((0, 0, L - d)))
    # V notch through the rim and flare on the underside (-Y): wide at the rim, narrow at the core
    vmax, vmin = P["cable_v_max_mm"], P["cable_v_min_mm"]
    y_out, y_in = -(CH / 2 + R) - 1.0, -CH / 2
    notch = (cq.Workplane("XY").workplane(offset=Z_FLARE - 0.5)
             .polyline([(-vmax / 2 - 0.4, y_out), (vmax / 2 + 0.4, y_out),
                        (vmin / 2, y_in), (-vmin / 2, y_in)]).close()
             .extrude(L - Z_FLARE + 2))
    return rod.cut(notch).val()


def build():
    plate = (cq.Workplane("XY").rect(SIDE, SIDE).extrude(TB)
             .edges("|Z").fillet(P["plate_corner_r_mm"]))
    try:
        plate = plate.faces(">Z").edges().chamfer(P["chamfer_mm"])
    except Exception:
        print("     plate chamfer refused")
    # V slot in the plate's bottom edge for the cable near the magnetic end
    vmax, vmin, vd = P["cable_v_max_mm"], P["cable_v_min_mm"], P["plate_v_depth_mm"]
    y0 = -SIDE / 2
    vslot = (cq.Workplane("XY").polyline([(-vmax / 2 - 0.8, y0 - 1), (vmax / 2 + 0.8, y0 - 1),
                                          (vmax / 2, y0), (vmin / 2, y0 + vd), (-vmin / 2, y0 + vd),
                                          (-vmax / 2, y0)]).close().extrude(TB + 1))
    plate = plate.cut(vslot).val()

    rod = rod_local().rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), -TILT).translate(cq.Vector(0, 0, TB))
    part = plate.fuse(rod).clean()
    if GUSSET > 0:
        part = part.fuse(gusset()).clean()
    part = part.fuse(load_snap()).clean()
    return part


def gusset():
    """Fin under the rod in the YZ plane: lower edge from 1 mm above the plate's bottom edge to the
    rod's underside where the flare starts; upper edge along the rod axis (buried in the rod)."""
    t = math.radians(TILT)
    s_end = Z_FLARE - 1.0

    def on_rod(s, y_local):     # rod-local (0, y_local, s) -> installed (y, z)
        return (y_local * math.cos(t) + s * math.sin(t), -y_local * math.sin(t) + s * math.cos(t) + TB)

    yb, zb = on_rod(s_end, -CH / 2 + 0.3)
    ya, za = on_rod(s_end, 0.0)
    pts = [(-SIDE / 2 + 1.0, 0.0), (-SIDE / 2 + 1.0, TB), (yb, zb), (ya, za), (0.0, 0.0)]  # fills the V slot down to the back
    return (cq.Workplane("YZ").polyline(pts).close().extrude(GUSSET)
            .translate((-GUSSET / 2, 0, 0)).val())


def to_mesh(shape):
    verts, tris = shape.tessellate(0.02, 0.2)
    return trimesh.Trimesh([(v.x, v.y, v.z) for v in verts], tris, process=True)


def check(part, m):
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
    rise = L * math.sin(math.radians(TILT))
    out = TB + L * math.cos(math.radians(TILT))
    print(f"     rod: {L:.0f} mm along the axis, tip {out:.1f} mm out from the wall and {rise:.1f} mm "
          f"higher than the root; top of the rim {bb.ymax - SIDE / 2:+.1f} mm vs the cell's top edge")

    # spool: straight core between the plate and the flare, cable laid in layers
    c = P["cable_guess_mm"]
    span = Z_FLARE - TB * math.tan(math.radians(TILT)) - 0.5
    turns = max(0, int(span // c))
    per = [2 * (CW - CH) + math.pi * (CH + (2 * k + 1) * c) for k in range(int(R // c))]
    cap = sum(turns * p for p in per)
    req(turns >= 4, f"spool: {span:.1f} mm of straight core, {turns} turns of a {c} mm cable per layer, "
        f"{len(per)} layers under the rim, about {cap / 10:.0f} cm of cable")

    w, h, d = P["usb_pocket_w_mm"], P["usb_pocket_h_mm"], P["usb_pocket_depth_mm"]
    req(CW - w >= 3.0 and CH - h >= 3.0,
        f"USB-A pocket {w} x {h} x {d} mm in the tip, walls {(CW - w) / 2:.1f} / {(CH - h) / 2:.1f} mm")

    pm = m.copy()
    pm.apply_translation([0, 0, -pm.bounds[0][2]])
    n, zc = pm.face_normals, pm.triangles_center[:, 2]
    steep = n[:, 2] < -np.sin(np.radians(P["max_overhang_deg"])) - 1e-3
    t = P["board_thickness_mm"]
    high = pm.area_faces[steep & (zc > t + 0.05)].sum()
    worst = P["flare_angle_deg"] + TILT
    req(high < 0.5, f"prints without support: {high:.2f} mm2 steeper than {P['max_overhang_deg']} deg "
        f"above the plate back (flare underside leans {worst:.0f} deg at worst)")
    return ok


def preview(m, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(15, 5))
    light = np.array([0.4, 0.7, 0.6]) / np.linalg.norm([0.4, 0.7, 0.6])
    views = [(25, -60, "front"), (0, 0, "side: rod angled up"), (-30, -80, "from below: V slots")]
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
    part = build()
    mesh = to_mesh(part)
    good = check(part, mesh)
    OUT.mkdir(exist_ok=True)
    if good:
        printed = mesh.copy()
        printed.apply_translation([0, 0, -printed.bounds[0][2]])
        printed.export(OUT / f"headset_rod_v1_notch{TAG}.stl")
        preview(mesh, OUT / f"headset_rod_v1_notch{TAG}_preview.png")
        print("[OK] wrote", OUT / f"headset_rod_v1_notch{TAG}.stl")
    sys.exit(0 if good else 1)
