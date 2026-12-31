"""openGrid one-cell headset rod that also stores the headset's charging cord (v3).

A back plate with one official openGrid Bare Snap and a short rod angled up out of the wall. The
rod is a stadium in section (flat top, so the headset's back band does not roll) and flares at
the tip into a rim. The charging cord's USB-A plug plugs into a pocket in the rod's tip; the cable
comes back over the rim and wraps round the rod toward the wall; the last bit of cable before the
magnetic plug snaps into a two-prong clip on the plate under the rod (mouth narrower than the
cable, prongs flex). The headset hangs over the wrapped rod and lifts off; the whole cell pulls
off the wall with the cord still on it.

v1 (V notches) is model_v1_notch.py, v2 (pigtail, rejected) is model_v2_pigtail.py.

Frame while installed: X across the board, Y up, Z out of the wall (board front face at Z = 0).
Printed lying on its back (snap on the plate); the rod then leans tilt_deg from vertical.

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
P = json.loads((HERE / "params.json").read_text(encoding="utf-8"))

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
    return rod.val()


def clip_section():
    """(prongs outline, channel outline) in the X / Z plane, Z measured from the plate front."""
    seat, mouth, lead = P["clip_seat_mm"], P["clip_mouth_mm"], P["clip_leadin_mm"]
    reach, prong = P["clip_reach_mm"], P["clip_prong_mm"]
    half = seat / 2 + prong
    zc = seat / 2 - 0.2                               # seat centre; the seat dips 0.2 into the plate
    lead_len = (lead - mouth) / 2                     # 45 deg lead-in at the tips
    channel = [(-mouth / 2, zc), (-mouth / 2, reach - lead_len), (-lead / 2, reach + 0.01),
               (lead / 2, reach + 0.01), (mouth / 2, reach - lead_len), (mouth / 2, zc)]
    return half, zc, channel


def clip():
    half, zc, channel = clip_section()
    reach, h = P["clip_reach_mm"], P["clip_height_mm"]
    y_top = -SIDE / 2 + h
    def xz(pts):
        return [(x, TB + z) for x, z in pts]
    body = (cq.Workplane("XZ", origin=(0, y_top, 0))
            .polyline(xz([(-half, -1.0), (half, -1.0), (half, reach - 0.6), (half - 0.6, reach),
                          (-half + 0.6, reach), (-half, reach - 0.6)])).close().extrude(h))
    cut = (cq.Workplane("XZ", origin=(0, y_top + 1, 0)).polyline(xz(channel)).close().extrude(h + 2))
    return body.cut(cut).cut(seat_cut()).val()


def seat_cut():
    """Round seat with a 45 deg teardrop top up to the mouth (printed on its back the channel
    runs sideways, so a plain circle would leave overhanging shoulders)."""
    half, zc, _ = clip_section()
    r, m = P["clip_seat_mm"] / 2, P["clip_mouth_mm"] / 2
    k = r / math.sqrt(2)
    y0, h = -SIDE / 2 + P["clip_height_mm"] + 1, P["clip_height_mm"] + 2
    circ = cq.Workplane("XZ", origin=(0, y0, 0)).center(0, TB + zc).circle(r).extrude(h)
    top = zc + r * math.sqrt(2) - m
    tri = (cq.Workplane("XZ", origin=(0, y0, 0))
           .polyline([(-k, TB + zc + k), (-m, TB + top), (m, TB + top), (k, TB + zc + k), (0, TB + zc)])
           .close().extrude(h))
    return circ.union(tri).val()


def build():
    plate = (cq.Workplane("XY").rect(SIDE, SIDE).extrude(TB)
             .edges("|Z").fillet(P["plate_corner_r_mm"]))
    try:
        plate = plate.faces(">Z").edges().chamfer(P["chamfer_mm"])
    except Exception:
        print("     plate chamfer refused")
    plate = plate.val()
    rod = rod_local().rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), -TILT).translate(cq.Vector(0, 0, TB))
    part = plate.fuse(rod).fuse(clip()).cut(seat_cut()).clean()
    part = part.fuse(load_snap()).clean()
    return part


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
        f"USB-A pocket {w} x {h} x {d} mm in the tip, walls {(CW - w) / 2:.2f} / {(CH - h) / 2:.1f} mm")

    # clip: measure the printed channel by casting rays across it at mid height
    y_mid = -SIDE / 2 + P["clip_height_mm"] / 2
    half, zc, _ = clip_section()
    def gap_at(z):
        o = np.array([[0.0, y_mid, TB + z]])
        hits = []
        for d in ([1.0, 0, 0], [-1.0, 0, 0]):
            loc, _, _ = m.ray.intersects_location(o, np.array([d]))
            hits.append(np.abs(loc[:, 0]).min() if len(loc) else np.inf)
        return sum(hits)
    seat_w, mouth_w = gap_at(zc), gap_at(P["clip_reach_mm"] - (P["clip_leadin_mm"] - P["clip_mouth_mm"]) / 2 - 0.3)
    c_lo, c_hi = 1.8, 3.0
    req(mouth_w < c_lo and seat_w >= c - 0.1,
        f"clip: seat {seat_w:.2f} mm, mouth {mouth_w:.2f} mm, so a {c_lo}..{c_hi} mm cable has to snap past "
        f"the mouth; prongs {P['clip_prong_mm']} mm thick, {P['clip_reach_mm']} mm out, "
        f"{P['clip_height_mm']} mm tall")
    root_bottom = -CH / 2                         # rod underside where it leaves the plate
    clear = root_bottom - (-SIDE / 2 + P["clip_height_mm"])
    req(clear >= c + 1.0, f"clip top is {clear:.1f} mm below the rod's root (room for the wrap)")

    pm = m.copy()
    pm.apply_translation([0, 0, -pm.bounds[0][2]])
    n, zc2 = pm.face_normals, pm.triangles_center[:, 2]
    steep = n[:, 2] < -np.sin(np.radians(P["max_overhang_deg"])) - 1e-3
    t = P["board_thickness_mm"]
    high = pm.area_faces[steep & (zc2 > t + 0.05)].sum()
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
    views = [(25, -60, "front"), (0, 0, "side: rod angled up"), (-30, -80, "from below: cable clip")]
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
        printed.export(OUT / "headset_rod.stl")
        preview(mesh, OUT / "headset_rod_preview.png")
        print("[OK] wrote", OUT / "headset_rod.stl")
    sys.exit(0 if good else 1)
