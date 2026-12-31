"""N64 controller tree: printable parts.

Layout (where each controller sits) comes from params.json and arrange.py; see spec.md.
Parts:
  stand.stl      one piece, printed upright as it stands: base, trunk, four mounting slabs with
                 two hooks each, a sloped web under the front and top slabs and a diamond-section
                 beam to each side slab.
  tree_plug.stl  round-4 plug F, bulb trimmed off at plug y 20, with two L-shaped hook pockets
                 in its flange face; print 4, flange down as before. Hung plugs: bulb side (plug
                 +y) up. Hold a plug 3.5 mm high against its slab, push it in, let it drop: its
                 lips settle behind the hook toes (the top plug: lower it 3.5 mm toward the back,
                 slide it forward). Controllers then click on with their own pak latch and pull
                 off sideways, which the hooks resist.

Run: .venv\\Scripts\\python.exe models\\n64_tree\\model.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import trimesh
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arrange as A  # noqa: E402

P = A.P
OUT = HERE / "output"
Z0 = A.ZF          # plug frame: the connector's stand face (back of its spool)
FLANGE_X = P["conn_core_w_mm"] / 2       # stand pad half width (the spool core's)
FLANGE_Y = (A.MOUNT_Y - P["conn_core_h_mm"] / 2 - P["conn_back_out_mm"] + 2,
            A.MOUNT_Y + P["conn_core_h_mm"] / 2 + 1)   # stand pad, plug y (down to near the back plate's bottom)
EXEMPT = []        # [((lo, hi), label)]: boxes whose overhangs check() allows (crown.py: screw holes)
UP_C = 9.25       # hooks and pockets were laid out with plug -y up; mirrored about this y for +y up


def union(ms):
    return trimesh.boolean.union(ms, engine="manifold")


def diff(a, b):
    return trimesh.boolean.difference([a, b], engine="manifold")


def _unused_diamond_prism(cx, cy, diag, z0, z1):
    """Square prism along z, rotated 45 deg: corners at +-diag/2 on x and on y."""
    h = diag / 2
    poly = np.array([[cx + h, cy], [cx, cy + h], [cx - h, cy], [cx, cy - h]])
    m = trimesh.creation.extrude_polygon(trimesh.path.polygons.Polygon(poly), z1 - z0)
    m.apply_translation([0, 0, z0])
    return m


def slab_plug_frame(tip=None):
    """Slab behind the flange face, plug frame. Its -y end (the bottom when hung) is a 45 deg V
    so it prints without a flat ledge. tip=(x, y): also narrow the bottom to a point there with
    45 deg sides (side slabs, which stand on the tip of their beam and nothing else)."""
    t = P["slab_mm"]
    y0, y1 = FLANGE_Y
    if tip is not None:
        y0 = tip[1]
    yz = [(y0 + t / 2, Z0 - t), (y1, Z0 - t), (y1, Z0), (y0 + t / 2, Z0), (y0, Z0 - t / 2)]
    poly = trimesh.path.polygons.Polygon(yz)
    m = trimesh.creation.extrude_polygon(poly, 2 * FLANGE_X)   # extruded along z = plug x
    # extrude_polygon makes (u, v) -> (x, y), extrusion along z; map to plug (y, z, x)
    M = np.array([[0, 0, 1, -FLANGE_X], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]])
    m.apply_transform(M)
    if tip is not None:
        w, xt = FLANGE_X, tip[0]
        pent = [(xt, y0), (w, y0 + w - xt), (w, y1 + 1), (-w, y1 + 1), (-w, y0 + w + xt)]
        m = trimesh.boolean.intersection([m, A.prism(trimesh.path.polygons.Polygon(pent), Z0 - t - 1, Z0 + 1)], engine="manifold")
    return m


def side_tip(k, M):
    """Bottom tip of a side slab, plug frame: side_pad_tip_x_mm toward the back (world +Y), so the
    beam under it stays out of the front connector's path, and side_pad_tip_y_mm (plug y)."""
    dx = P["side_pad_tip_x_mm"]
    back = max((dx, -dx), key=lambda x: (M @ np.array([x, 0, 0, 1.0]))[1])
    return (back, P["side_pad_tip_y_mm"])


def box(x0, x1, y0, y1, z0, z1):
    b = trimesh.creation.box([x1 - x0, y1 - y0, z1 - z0])
    b.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return b


def up_is_plus_y(ms):
    """The hook layout below is written with plug -y up; the plug hangs bulb (+y) up, so mirror."""
    M = np.diag([1.0, -1.0, 1.0, 1.0])
    M[1, 3] = 2 * UP_C
    for m in ms:
        m.apply_transform(M)
        if m.volume < 0:
            m.invert()
    return ms


def hooks_plug_frame():
    """Stand-side hooks, plug frame (locked position). Plug +z = out of the slab, plug -y = up
    for the hanging plugs. Each hook: a stem out of the slab with a 45 deg V underneath, and a
    toe at its end rising hook_toe_mm above the stem. The plug's lip sits over the stem,
    between the slab and the toe."""
    w, hs, ht = P["hook_w_mm"], P["hook_stem_h_mm"], P["hook_toe_mm"]
    ls, tt, yh = P["hook_stem_len_mm"], P["hook_toe_t_mm"], P["hook_y_mm"]
    out = []
    for xc in (-P["hook_x_mm"], P["hook_x_mm"]):
        poly = [(xc, yh), (xc + w / 2, yh - w / 2), (xc + w / 2, yh - hs), (xc - w / 2, yh - hs), (xc - w / 2, yh - w / 2)]
        z0 = Z0 - P["slab_mm"] / 2
        stem = trimesh.creation.extrude_polygon(trimesh.path.polygons.Polygon(poly), Z0 + ls + tt - z0)
        stem.apply_translation([0, 0, z0])
        toe = box(xc - w / 2, xc + w / 2, yh - hs - ht, yh - hs + 0.5, Z0 + ls, Z0 + ls + tt)
        out += [stem, toe]
    return up_is_plus_y(out)


def cavities_plug_frame():
    """Plug-side pockets: room for each hook while the plug is held hook_drop_mm higher (plug -y)
    and pushed in, and after it drops onto the stems."""
    w, hs, ht = P["hook_w_mm"], P["hook_stem_h_mm"], P["hook_toe_mm"]
    ls, tt, yh = P["hook_stem_len_mm"], P["hook_toe_t_mm"], P["hook_y_mm"]
    c, d = P["hook_clear_mm"], P["hook_drop_mm"]
    out = []
    for xc in (-P["hook_x_mm"], P["hook_x_mm"]):
        x0, x1 = xc - w / 2 - c, xc + w / 2 + c
        out.append(box(x0, x1, yh - hs - c, yh + d + c, Z0 - 2.0, Z0 + ls + tt + c))          # stem channel
        out.append(box(x0, x1, yh - hs - ht - c, yh + d + c, Z0 + ls - c, Z0 + ls + tt + c))  # toe chamber
    return up_is_plus_y(out)


def beam(p0, p1, diag):
    """Diamond-section beam (one diagonal vertical) from p0 to p1."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = p1 - p0
    L = np.linalg.norm(d)
    ax = d / L
    side = np.cross((0, 0, 1.0), ax)
    side /= np.linalg.norm(side)
    up = np.cross(ax, side)
    s = diag / np.sqrt(2)
    b = trimesh.creation.box([L, s, s])
    b.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 4, (1, 0, 0)))
    M = np.eye(4)
    M[:3, :3] = np.column_stack([ax, side, up])
    M[:3, 3] = (p0 + p1) / 2
    b.apply_transform(M)
    return b


def disc(r, z, h=1.0):
    c = trimesh.creation.cylinder(radius=r, height=h, sections=96)
    c.apply_translation([0, 0, z - h / 2])
    return c


def base_ring():
    """Ring on the table, spokes to a hub under the trunk: the old solid disc was over half the stand."""
    R, w, h = P["base_d_mm"] / 2, P["base_ring_w_mm"], P["base_h_mm"]
    ring = diff(trimesh.creation.cylinder(radius=R, height=h, sections=160),
                trimesh.creation.cylinder(radius=R - w, height=h + 2, sections=160))
    parts = [ring, trimesh.creation.cylinder(radius=P["trunk_d_mm"] / 2 + 10, height=h, sections=96)]
    n = int(P["base_spokes"])
    for i in range(n):
        a = 2 * np.pi * (i + 0.5) / n - np.pi / 2
        b = trimesh.creation.box([R - w / 2, w, h])
        b.apply_translation([(R - w / 2) / 2, 0, 0])
        b.apply_transform(trimesh.transformations.rotation_matrix(a, (0, 0, 1)))
        parts.append(b)
    m = union(parts)
    m.apply_translation([0, 0, h / 2])
    return m


def base_gear():
    """The user's 96T SATOR gear (straight x8 barbed spokes, stepped, inner rim teeth) as the base,
    flat on the table; its 21.9 bore is filled by the trunk."""
    g = trimesh.load(HERE.parents[1] / P["base_gear_stl"])     # path from the repo root
    # the export is closed but some faces are wound the wrong way (is_volume False), which the
    # manifold boolean refuses; re-wind them
    g.merge_vertices()
    trimesh.repair.fix_normals(g)
    assert g.is_volume, "base gear is not a clean solid"
    g.apply_translation([-g.bounds.mean(0)[0], -g.bounds.mean(0)[1], -g.bounds[0][2]])
    g.apply_transform(trimesh.transformations.rotation_matrix(np.radians(P.get("base_gear_turn_deg", 0.0)), (0, 0, 1)))
    if P.get("base_gear_d_mm"):
        # shrink across only (2026-12-02, shelf ~195 deep): it stays 8 mm thick
        s = P["base_gear_d_mm"] / g.extents[0]
        g.apply_transform(np.diag([s, s, 1.0, 1.0]))
    return g


def nut_xy():
    """Hold-down nut: on the back spoke (world +Y), base_nut_from_back_mm in from the gear's edge."""
    return np.array([0.0, P["base_gear_d_mm"] / 2 - P["base_nut_from_back_mm"]])


def nut_boss():
    """Round pad round the nut, full base height, so the hex has walls on the narrow spoke."""
    h = P["base_h_mm"]
    b = trimesh.creation.cylinder(radius=P["base_nut_boss_d_mm"] / 2, height=h, sections=64)
    b.apply_translation([*nut_xy(), h / 2])
    return b


def nut_top_z():
    """Top of the sealed nut cavity: the print pauses before the layer above it (nut goes in)."""
    return P["base_nut_floor_mm"] + P["base_nut_depth_mm"]


def nut_cut():
    """Sealed hex cavity (like the knight's captured nut, 2026-11-16): floor base_nut_floor_mm,
    roof above, a bolt hole right through. The print pauses at the layer that closes the cavity;
    drop an M4 nut in. A bolt up through the shelf pulls the nut down onto the floor."""
    h, af, dn, fl = P["base_h_mm"], P["base_nut_af_mm"], P["base_nut_depth_mm"], P["base_nut_floor_mm"]
    hexr = af / np.sqrt(3)                                  # corner radius of a hex with these flats
    hx = trimesh.creation.cylinder(radius=hexr, height=dn, sections=6)
    hx.apply_translation([*nut_xy(), fl + dn / 2])
    rb = P["base_bolt_hole_mm"] / 2
    hole = trimesh.creation.cylinder(radius=rb, height=h + 2, sections=32)
    hole.apply_translation([*nut_xy(), h / 2])
    # 0.8 mm 45 deg entry chamfer at the bottom, as on the knight (eases the bolt in, hides elephant foot)
    ch = trimesh.creation.cone(radius=rb + 1.8, height=rb + 1.8, sections=32)   # 45 deg, base z 0, tip up
    ch.apply_translation([*nut_xy(), -1.0])        # radius rb + 0.8 at the table, rb at z 0.8
    return union([hx, hole, ch])


def poses():
    hF, hS, hT = P["front_mount_z_mm"], P["side_mount_z_mm"], P["top_mount_z_mm"]
    dF, dS, yS = P["front_reach_mm"], P["side_reach_mm"], P["side_setback_mm"]
    # top_tilt_deg (crown, 2026-12-07): the top controller's face tilted forward about world x
    tilt = trimesh.transformations.rotation_matrix(np.radians(P.get("top_tilt_deg", 0.0)), (1, 0, 0))[:3, :3]
    return {
        "T": (tilt @ A.frame((0, 0, 1), (0, 1, 0)), (0, P["top_mount_y_mm"], hT)),
        "F": (A.frame((0, -1, 0), (0, 0, 1)), (0, -dF, hF)),
        "L": (A.frame((-1, 0, 0), (0, 0, 1)), (-dS, yS, hS)),
        "R": (A.frame((1, 0, 0), (0, 0, 1)), (dS, yS, hS)),
    }


def plug_to_world(R, mount):
    Mp = np.eye(4)
    Mp[:3, :3] = A.R_PLUG
    Mp[:3, 3] = A.T_PLUG
    return A.tf(R, mount) @ Mp


def build():
    tree_plug, plug0, sockets, own, pegs, parts, trunk = build_parts()
    if P.get("base_gear_stl"):
        stand = diff(union([base_gear(), nut_boss(), trunk] + parts), nut_cut())
    else:
        stand = union([base_ring(), trunk] + parts)
    return stand, tree_plug, plug0, sockets, own, pegs


def build_parts():
    """Everything above the base: the connector, and the stand's slabs, hooks, webs/spine and trunk
    as separate meshes (crown.py puts the same branches on a sleeve instead of the trunk)."""
    OUT.mkdir(exist_ok=True)
    plug0 = A.load_connector()

    # ---- plug with hook pockets (plug frame = print frame, flange down) ----
    sockets = cavities_plug_frame()
    tree_plug = diff(plug0, union(sockets + [A.usb_pocket()]))

    # ---- stand (world frame = print frame) ----
    rt = P["trunk_d_mm"] / 2
    hT = P["top_mount_z_mm"]
    parts, slabs, pegs, own = [], {}, {}, {}
    for k, (R, mount) in poses().items():
        M = plug_to_world(R, mount)
        spine = P.get("side_support", "beam") == "spine"
        tip = side_tip(k, M) if (k in "LR" and not spine) else None
        sl = slab_plug_frame(tip); sl.apply_transform(M)
        pg = hooks_plug_frame()
        for p in pg:
            p.apply_transform(M)
        slabs[k], pegs[k] = sl, pg
        own[k] = [sl]
        if k == "T" and P.get("top_tilt_deg", 0.0):
            # tilted top (crown): web from the slab's lowest point down to the trunk; the flat-top
            # keep-out and bevel below were written for the level slab
            web = trimesh.convex.convex_hull(np.vstack([sl.vertices, disc(rt, sl.bounds[0][2] - P["top_web_drop_mm"]).vertices]))
            # tilted, the trunk disc lies in front of the slab's face: keep the web behind it
            behind = box(-300, 300, -300, 300, -300, Z0)
            behind.apply_transform(M)
            web = trimesh.boolean.intersection([web, behind], engine="manifold")
            own[k] = [union([web, sl])]
        elif k == "T":
            web = trimesh.convex.convex_hull(np.vstack([sl.vertices, disc(rt, hT - P["slab_mm"] - P["top_web_drop_mm"]).vertices]))
            # keep the web behind the front plug's path (world Y >= keep_y below the slab), and
            # bevel the slab's front underside at 45 deg so that ledge prints
            ky, zb = P["top_web_keep_y_mm"], hT - P["slab_mm"]
            web = trimesh.boolean.intersection([web, box(-200, 200, ky, 200, -10, zb + 0.01)], engine="manifold")
            web = union([web, sl])
            yz = [(ky, zb - 0.01), (ky - 30, zb + 30 - 0.01), (ky - 60, zb + 30), (ky - 60, zb - 40), (ky, zb - 40)]
            cut = trimesh.creation.extrude_polygon(trimesh.path.polygons.Polygon(yz), 400)
            cut.apply_transform(np.array([[0, 0, 1, -200], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]]))
            web = diff(web, cut)
            own[k] = [web]
        elif k == "F":
            zb = sl.bounds[0][2]
            web = trimesh.convex.convex_hull(np.vstack([sl.vertices, disc(rt, zb - P["front_web_drop_mm"]).vertices]))
            own[k].append(web)
        elif spine:
            pass    # full-width slab; the spine below joins both side slabs to the trunk
        else:
            # beam from the trunk axis to the slab's bottom tip: the beam carries the tip, the
            # slab's 45 deg sides grow out of it
            a = M @ np.array([tip[0], tip[1] + P["beam_tip_up_mm"], Z0 - P["slab_mm"] / 2, 1.0])
            b0 = np.array([0, 0, mount[2] - P["beam_drop_mm"]])
            bm = beam(b0, a[:3], P["beam_diag_mm"])
            # trim the beam just short of the slab's front face so it does not poke into the connector
            Mi = np.linalg.inv(M)
            bm.apply_transform(Mi)
            bm = trimesh.boolean.intersection([bm, box(-300, 300, -300, 300, -300, Z0 - 0.5)], engine="manifold")
            bm.apply_transform(M)
            own[k].append(bm)
        parts += own[k] + pg

    trunk = trimesh.creation.cylinder(radius=rt, height=hT - P["slab_mm"] + 1, sections=96)
    if P.get("side_support", "beam") == "spine":
        # 2026-12-03: the side slabs stood on the corners of two diamond beams and nothing else
        # (the trunk stops below them), which the user found weak once printed. Now one solid
        # spine fills the space between the two side slabs, bonded across their whole inner
        # faces, and flares down into the trunk: convex hull of both slabs and a trunk disc
        # side_spine_drop_mm below their bottoms (keeps its underside under max_overhang_deg).
        zb = min(slabs[k].bounds[0][2] for k in "LR")
        sp = trimesh.convex.convex_hull(np.vstack([slabs["L"].vertices, slabs["R"].vertices,
                                                   disc(rt, zb - P["side_spine_drop_mm"]).vertices]))
        # stay out of the front connector (its plug, wound cable and parked USB end reach z 178.5
        # in front of its stand face at y -17): solid behind y side_spine_front_y_mm, and in front
        # of it only above a 45 deg line rising forward from side_spine_front_z_mm
        fy, fz = P["side_spine_front_y_mm"], P["side_spine_front_z_mm"]
        yz = [(fy, -10), (200, -10), (200, 600), (fy - 300, 600), (fy - 300, fz + 300), (fy, fz)]
        keep = trimesh.creation.extrude_polygon(trimesh.path.polygons.Polygon(yz), 400)
        keep.apply_transform(np.array([[0, 0, 1, -200], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]]))
        sp = trimesh.boolean.intersection([sp, keep], engine="manifold")
        # the full-width slabs' front-lower corners would start in mid air over the front
        # connector (the slicer's "floating cantilever"): trim them to the same 45 deg line (the
        # hooks sit above it, the front hook's V underside parallel to it 1.8 mm higher)
        for k in "LR":
            parts = [x for x in parts if x is not slabs[k]]
            slabs[k] = trimesh.boolean.intersection([slabs[k], keep], engine="manifold")
            own[k] = [slabs[k]]
            parts.append(slabs[k])
        # hollow it into a U (the user's sketch, 2026-12-03): round channel along y between the
        # slabs, arms side_spine_wall_mm thick on each slab's inner face, bottom at side_spine_u_z_mm
        xin = min(abs(slabs[k].bounds[:, 0]).min() for k in "LR")      # slab inner face, 14
        r = xin - P["side_spine_wall_mm"]
        zc = P["side_spine_u_z_mm"] + r
        ch = trimesh.creation.cylinder(radius=r, height=400, sections=96)
        ch.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, (1, 0, 0)))
        ch.apply_translation([0, 0, zc])
        sp = diff(sp, union([ch, box(-r, r, -200, 200, zc, 400)]))
        own["S"] = [sp]
        parts.append(sp)
    trunk.apply_translation([0, 0, (hT - P["slab_mm"] + 1) / 2])
    return tree_plug, plug0, sockets, own, pegs, parts, trunk


def check(stand, tree_plug, plug0, sockets, own, pegs):
    ok = True

    def rep(good, msg):
        nonlocal ok
        ok &= bool(good)
        print(("[OK] " if good else "[X] ") + msg)

    rep(stand.is_watertight and stand.body_count == 1, f"stand: one watertight solid ({stand.body_count} bodies), {stand.volume / 1000:.1f} cm3")
    rep(tree_plug.is_watertight and tree_plug.body_count == 1, f"plug: one watertight solid, {tree_plug.volume / 1000:.1f} cm3 (trimmed plug F {plug0.volume / 1000:.1f})")
    ext = stand.extents
    rep(max(ext[:2]) <= 250 and ext[2] <= 250, "stand %.0f x %.0f x %.0f mm fits the P1S" % tuple(ext))

    # pocket walls: distance from each pocket's surface (above the flange face) to plug F's surface
    # (the flange face the pockets open through is left out: that is a mouth, not a wall)
    keep = plug0.triangles_center[:, 2] > Z0 + 0.05
    sides = trimesh.Trimesh(plug0.vertices, plug0.faces[keep], process=False)
    np.random.seed(0)
    pts = union(sockets).sample(12000)
    pts = pts[pts[:, 2] > Z0 + 0.3]
    _, d, _ = trimesh.proximity.closest_point(sides, pts)
    j = int(np.argmin(d))
    rep(d.min() >= P["min_wall_mm"], f"hook pockets: thinnest plug wall {d.min():.2f} mm at plug {np.round(pts[j], 1).tolist()} (min {P['min_wall_mm']})")

    # assembly path: the plug must not touch the stand when locked, when held high, or when pulled out
    ls, tt, dr = P["hook_stem_len_mm"], P["hook_toe_t_mm"], P["hook_drop_mm"]
    for k, (R, mount) in poses().items():
        M = plug_to_world(R, mount)
        worst = 0.0
        for name, off in (("locked", (0, 0, 0)), ("held high", (0, dr, 0)), ("held high, pushed in 3 mm", (0, dr, ls + tt - 3)),
                          ("held high, off the hooks", (0, dr, ls + tt + 1))):
            q = tree_plug.copy()
            q.apply_translation(off)
            q.apply_transform(M)
            inter = trimesh.boolean.intersection([q, stand], engine="manifold")
            v = 0.0 if inter.is_empty else inter.volume
            worst = max(worst, v)
            if v > 1.0:
                rep(False, f"plug {k} {name}: overlaps the stand by {v:.1f} mm3")
        rep(worst <= 1.0, f"plug {k}: clear of the stand locked, held high, and on the way in (worst {worst:.2f} mm3)")

    # overhang: downward faces steeper than max_overhang_deg from vertical, above the bed
    n = stand.face_normals
    c = stand.triangles_center
    lim = np.sin(np.radians(P["max_overhang_deg"]))
    bad = (-n[:, 2] > lim) & (c[:, 2] > 0.3)
    for (lo, hi), label in EXEMPT:
        inb = np.all((c >= lo) & (c <= hi), axis=1)
        print("[i] %s: %.1f mm2 of overhang, allowed" % (label, stand.area_faces[bad & inb].sum()))
        bad &= ~inb
    if P.get("base_gear_stl"):
        # the gear base's tooth tips have a shallow chamfer underneath (z < 1.5, r > 100: tips and roots): it is
        # the SATOR 96T's own bottom edge, printed as is there
        gear_edge = (c[:, 2] < 1.5) & (np.hypot(c[:, 0], c[:, 1]) > 0.9 * P.get("base_gear_d_mm", 220.5) / 2)
        print("[i] gear base tooth-tip chamfer: %.0f mm2 below 1.5 mm, allowed" % stand.area_faces[bad & gear_edge].sum())
        bad &= ~gear_edge
        # the sealed nut cavity's roof is a short bridge (7.4 mm across flats), laid on the nut after the pause
        roof = (np.abs(c[:, 2] - nut_top_z()) < 0.05) & (np.hypot(*(c[:, :2] - nut_xy()).T) < P["base_nut_af_mm"] / np.sqrt(3) + 0.1)
        print("[i] nut cavity roof: %.0f mm2 bridge at z %.1f, allowed" % (stand.area_faces[bad & roof].sum(), nut_top_z()))
        bad &= ~roof
    # the top plug's hook toes stick out sideways 3 mm: a short overhang, allowed
    toe_t = np.zeros(len(c), bool)
    for t in pegs["T"][1::2]:
        b = t.bounds
        toe_t |= np.all((c >= b[0] - 0.05) & (c <= b[1] + 0.05), axis=1)
    print("[i] top hook toes: %.1f mm2 of short sideways overhang (3 mm), allowed" % stand.area_faces[bad & toe_t].sum())
    bad &= ~toe_t
    area = stand.area_faces[bad].sum()
    where = "" if not bad.any() else " at z " + ", ".join(sorted({"%.0f" % z for z in c[bad][:, 2]})[:8])
    rep(area < 2.0, f"stand overhang steeper than {P['max_overhang_deg']:.0f} deg: {area:.1f} mm2{where}")

    # clearances against the scanned controllers
    ctrl = trimesh.util.concatenate([trimesh.load(A.REFS / "n64_controller_front_80k.stl"),
                                     trimesh.load(A.REFS / "n64_controller_back_80k.stl")])
    ctrls = {}
    for k, (R, mount) in poses().items():
        cc = ctrl.copy(); cc.apply_transform(A.tf(R, mount)); ctrls[k] = cc
    keys = list(ctrls)
    kd = {k: cKDTree(c.vertices) for k, c in ctrls.items()}
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            d = kd[b].query(ctrls[a].vertices[::2])[0].min()
            rep(d >= 5.0, f"controllers {a}-{b}: {d:.1f} mm apart")
    sv = stand.sample(150000)

    def inside_convex(m, pts, grow=0.6):
        h = m.convex_hull
        inside = np.ones(len(pts), bool)
        for nrm, v in zip(h.face_normals, h.triangles[:, 0]):
            inside &= (pts - v) @ nrm <= grow
        return inside

    for k in keys:
        # this controller's own hooks sit inside its plug: leave them out
        far = sv
        for p in pegs[k]:
            far = far[~inside_convex(p, far)]
        d, _ = kd[k].query(far)
        rep(d.min() >= 2.0, f"stand (not counting {k}'s own hooks) to controller {k}: closest {d.min():.1f} mm")

    # wound cable: the space round each spool (back plate outline, back plate to rim) must stay
    # clear of the stand (its own pad and hooks sit at the back plate, outside it) and of the
    # other controllers
    for k, (R, mount) in poses().items():
        env = A.cable_envelope()
        env = diff(env, box(-60, 60, -60, 60, Z0 - 1, Z0 + P["conn_back_t_mm"]))   # skip the back plate itself
        env = diff(env, A.prism(A.stadium(), Z0 - 1, A.Z0 + 1))                     # and the core (hooks inside)
        env.apply_transform(plug_to_world(R, mount))
        ep = env.sample(20000)
        ds = cKDTree(sv).query(ep)[0].min()
        dc = min(kd[j].query(ep)[0].min() for j in keys if j != k)
        rep(ds >= 3.0 and dc >= 5.0, f"cable space round {k}'s spool: {ds:.1f} mm from the stand, {dc:.1f} mm from other controllers")

    # USB-A end parked in its tab: shell in the pocket, a 16 x 9 x 35 mm overmold lying along the
    # back plate's top edge from the pocket mouth; it must clear everything but its own connector
    _, pk = A._usb_dims()
    yc, zc = (pk[2] + pk[3]) / 2, (pk[4] + pk[5]) / 2
    body = A._box((pk[0], pk[1] - 1.0 + 35.0, yc - 4.5, yc + 4.5, zc - 8.0, zc + 8.0))
    placed = {}
    for k, (R, mount) in poses().items():
        q = tree_plug.copy(); q.apply_transform(plug_to_world(R, mount)); placed[k] = q.sample(20000)
    for k, (R, mount) in poses().items():
        bp = body.copy(); bp.apply_transform(plug_to_world(R, mount))
        bs = bp.sample(5000)
        d_st = cKDTree(sv).query(bs)[0].min()
        d_ct = min(kd[j].query(bs)[0].min() for j in keys)
        d_pl = min(cKDTree(placed[j]).query(bs)[0].min() for j in keys if j != k)
        rep(min(d_st, d_ct, d_pl) >= 2.0, f"USB plug parked on {k}: {d_st:.1f} mm from the stand, {d_ct:.1f} from controllers, {d_pl:.1f} from other connectors")

    # shelf: the gear (only) has to sit on it; the controllers may hang past the front edge
    gd = stand.bounds[1][1] - stand.bounds[0][1] if not P.get("base_gear_d_mm") else P["base_gear_d_mm"]
    front = min(c.vertices[:, 1].min() for c in ctrls.values())
    back = max(stand.bounds[1][1], P.get("base_gear_d_mm", 0) / 2)   # the gear is the back edge on the shelf
    rep(gd <= P["shelf_depth_mm"] - 5, f"gear base {gd:.0f} mm on a {P['shelf_depth_mm']:.0f} mm shelf; "
        f"with the gear against the wall the front controller sticks out {back - front - P['shelf_depth_mm']:.0f} mm past the edge; "
        f"bolt hole {P['base_nut_from_back_mm']:.0f} mm from the wall, on the tree's centre line")
    return ok, ctrls


def preview(stand, tree_plug, ctrls, path):
    import pyvista as pv
    pv.OFF_SCREEN = True
    colours = {"T": "#8a8d91", "F": "#7a5aa8", "L": "#e8742a", "R": "#2f8f4e"}
    pl = pv.Plotter(shape=(1, 4), window_size=(2400, 760), off_screen=True)
    c = stand.bounds.mean(0)
    views = [("stand as printed", (-0.6, -1, 0.5), False), ("with controllers", (-0.6, -1, 0.45), True),
             ("from behind", (0.5, 1, 0.35), True)]
    for i, (title, d, withc) in enumerate(views):
        pl.subplot(0, i)
        pl.set_background("white")
        pl.add_mesh(pv.wrap(stand), color="#96D8AF", smooth_shading=False)
        if withc:
            for k, cc in ctrls.items():
                pl.add_mesh(pv.wrap(cc), color=colours[k], smooth_shading=True, opacity=1.0)
        d = np.array(d, float); d /= np.linalg.norm(d)
        pl.camera_position = [tuple(c + d * (650 if not withc else 900)), tuple(c), (0, 0, 1)]
        pl.add_text(title, font_size=12, color="black")
    pl.subplot(0, 3)
    pl.set_background("white")
    m = tree_plug.copy()
    pl.add_mesh(pv.wrap(m), color="#E4BD68")
    pc = m.bounds.mean(0)
    pl.camera_position = [tuple(pc + np.array([0.45, 0.35, -1.0]) * 230), tuple(pc), (0, 1, 0)]
    pl.add_text("connector, stand side, as hung\n(bulb side up)", font_size=12, color="black")
    pl.screenshot(str(path))


def joint_section(stand, tree_plug, path):
    """Side cut through one hook of the front plug, plug frame, bulb side (+y) up: locked, held
    high before the drop, and pulled out by the controller (the toe stops it)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    R, mount = poses()["F"]
    Mi = np.linalg.inv(plug_to_world(R, mount))
    st = stand.copy(); st.apply_transform(Mi)
    ctrl = trimesh.util.concatenate([trimesh.load(A.REFS / "n64_controller_front_80k.stl"),
                                     trimesh.load(A.REFS / "n64_controller_back_80k.stl")])
    Mc = np.eye(4); Mc[:3, :3] = A.R_PLUG; Mc[:3, 3] = A.T_PLUG
    ctrl.apply_transform(np.linalg.inv(Mc))
    x = P["hook_x_mm"]
    dr = P["hook_drop_mm"]
    fig, axs = plt.subplots(1, 3, figsize=(18, 7.2))
    out = P["hook_stem_len_mm"] + P["hook_toe_t_mm"] + 1
    cases = (("1. hold the plug %.1f mm high, line it up" % dr, (dr, out)),
             ("2. push it onto the stand", (dr, 0)),
             ("3. let it drop: the lip sits on the hook, behind the toe", (0, 0)))
    for ax, (title, (dy, dz)) in zip(axs, cases):
        for mesh, col, fill in ((st, "#2e8b6e", True), (tree_plug, "#c9971f", True), (ctrl, "#7a5aa8", False)):
            m = mesh.copy()
            if mesh is not st:
                m.apply_translation([0, dy, dz])
            sec = m.section(plane_origin=[x, 0, 0], plane_normal=[1, 0, 0])
            if sec is None:
                continue
            # the scan is not closed, so its cut is open curves: draw every entity, not just loops
            loops = sec.discrete if fill else [sec.vertices[e.points] for e in sec.entities]
            for e in loops:
                if fill:
                    ax.fill(e[:, 2], e[:, 1], color=col, alpha=0.55, lw=0)
                ax.plot(e[:, 2], e[:, 1], color=col, lw=1.2)
        ax.set_xlim(Z0 - 8, Z0 + 90); ax.set_ylim(-22, 40); ax.set_aspect("equal"); ax.grid(alpha=0.25)
        ax.set_title(title, fontsize=10)
        ax.set_xlabel("mm out from the stand  ->  toward the controller's face")
        ax.annotate("UP", (Z0 - 6, 34), fontsize=13, weight="bold")
        ax.annotate("", (Z0 - 5, 37), (Z0 - 5, 28), arrowprops=dict(arrowstyle="->", lw=2))
    axs[2].text(Z0 - 7.5, -20, "stand", color="#1d5c48", fontsize=10)
    axs[2].text(Z0 + 12, 34, "connector: spool + plug", color="#8a6510", fontsize=10)
    axs[2].text(Z0 + 52, -19, "controller", color="#5a3a88", fontsize=10)
    fig.suptitle("Front plug, cut through one hook (side view, stand on the left)", fontsize=13)
    plt.tight_layout()
    plt.savefig(path, dpi=105)
    plt.close(fig)


def main():
    stand, tree_plug, plug0, sockets, own, pegs = build()
    ok, ctrls = check(stand, tree_plug, plug0, sockets, own, pegs)
    stand.export(OUT / "stand.stl")
    tree_plug.export(OUT / "tree_plug.stl")
    preview(stand, tree_plug, ctrls, OUT / "n64_tree_parts.png")
    joint_section(stand, tree_plug, OUT / "n64_tree_joint.png")
    print("[OK] wrote stand.stl, tree_plug.stl, n64_tree_parts.png, n64_tree_joint.png" if ok else "[!] wrote files, but checks failed")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
