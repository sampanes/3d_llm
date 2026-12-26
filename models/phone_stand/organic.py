"""
Organic (sculpted) bodies for the phone stand.

The SDF toolkit sculpts the base and the cradle as smooth, blended forms with a fine
contour-line ("topo") texture; then the exact mechanical features rendered by stand.scad
are applied with mesh booleans, so they stay exact:
  base   = sculpt - base_cut            (disc pocket, bolt bore, hex head tunnel)
  cradle = (sculpt & cradle_keep) - cradle_cut
           (keep: floor plane, rail-top slope under the buttons, arched plate top, hub slab;
            cut: phone channel + lips, speaker slot, disc pocket, bore, knob seat, fin sweep)
The flat tooth faces come from sharp-ish half-space intersections in the sculpt itself.
"""
import math

import numpy as np
import trimesh

from scripts import sdf_kit as sk


def _bez(p0, p1, p2, t):
    return (1 - t) ** 2 * np.asarray(p0) + 2 * (1 - t) * t * np.asarray(p1) + t * t * np.asarray(p2)


def _squash_x(f, xc, sx):
    """Evaluate f with X compressed about xc by sx (< 1 makes the shape thinner in X).
    Distance is scaled by sx so it stays a lower bound (fine for meshing)."""
    def g(p):
        q = p.copy()
        q[:, 0] = (p[:, 0] - xc) / sx + xc
        return f(q) * np.float32(sx)
    return g


def _slab_x(x0, x1):
    return sk.intersect(sk.half_space((1, 0, 0), x1), sk.half_space((-1, 0, 0), -x0))


def _topo(P):
    amp, pitch = P["TOPO_AMP"], P["TOPO_PITCH"]

    def g(p):
        u = p[:, 2] / pitch
        w = 1.0 - np.abs(2.0 * (u - np.floor(u)) - 1.0)     # 0 at the bands, 1 between
        return (np.float32(amp) * (1.0 - w) ** 4).astype(np.float32)  # narrow grooves
    return g


def derived(P):
    d = {}
    d["FIN_T"] = P["HEAD_DEPTH"] + P["FIN_FLOOR"] + P["DISC_POCKET"]
    d["FIN_X1"] = P["JX"] - P["DISC_PROUD"]
    d["FIN_X0"] = d["FIN_X1"] - d["FIN_T"]
    d["HUB_X0"] = P["JX"] + P["DISC_PROUD"]
    d["HUB_X1"] = d["HUB_X0"] + P["DISC_POCKET"] + P["HUB_FLOOR"]
    d["CW2"] = P["PH_W"] / 2 + P["CH_CLR"] + P["WALL"]
    d["YC"] = P["AY"] - P["D_AX"]
    d["ZL"] = P["AZ"] - P["S_AX"]
    return d


def base_sdf(P):
    D = derived(P)
    AY, AZ = P["AY"], P["AZ"]
    ym = (P["FOOT_Y0"] + P["FOOT_Y1"]) / 2
    foot = sk.rounded_box((P["FOOT_W"], P["FOOT_Y1"] - P["FOOT_Y0"], 2 * P["FOOT_T"] + 4),
                          radius=P["FOOT_T"], center=(0, ym, 0))
    foot = sk.warp(foot, amplitude=P["ORG_WARP"], frequency=0.025, seed=P["ORG_SEED"])
    # neck: chin under the head, then a swept taper down and back to the foot
    xc = D["FIN_X0"] + 5.5
    segs = [sk.cone_capsule((xc, AY, AZ), (xc, AY + 14, AZ - 30), P["FIN_HEAD_R"] - 2, 11)]
    p0, p1, p2 = (AY + 6, AZ - 20), (AY + P["NECK_DY"] + 14, AZ * 0.45), (AY + P["NECK_DY"], 3)
    n = 10
    pts = [_bez(p0, p1, p2, i / n) for i in range(n + 1)]
    for i in range(n):
        r0 = 12 + 9 * i / n
        r1 = 12 + 9 * (i + 1) / n
        segs.append(sk.cone_capsule((xc, *pts[i]), (xc, *pts[i + 1]), r0, r1))
    neck = _squash_x(sk.union(*segs), xc, P["ORG_NECK_SX"])
    head = sk.ellipsoid((6.8, P["ORG_HEAD_R"], P["ORG_HEAD_R"]), center=(D["FIN_X0"] + 6.3, AY, AZ))
    upper = sk.smooth_union(5.0, neck, head)
    upper = sk.smooth_intersect(1.0, upper, sk.half_space((1, 0, 0), D["FIN_X1"]))  # flat tooth face
    body = sk.smooth_union(12.0, foot, upper)
    body = sk.displace(body, _topo(P))
    body = sk.intersect(body, sk.half_space((0, 0, -1), 0.0))                     # flat bottom
    lo = (-P["FOOT_W"] / 2 - 8, P["FOOT_Y0"] - 8, -1.0)
    hi = (P["FOOT_W"] / 2 + 8, P["FOOT_Y1"] + 8, AZ + P["ORG_HEAD_R"] + 4)
    return body, (lo, hi)


def cradle_sdf(P):
    D = derived(P)
    AY, AZ, YC, ZL, CW2 = P["AY"], P["AZ"], D["YC"], D["ZL"], D["CW2"]
    y_front = YC - P["PH_T"] - P["CH_CLR"] - P["WALL"]
    y_back = YC + P["BACK_T"]
    z0 = ZL - P["FLOOR_T"]
    shell = sk.rounded_box((2 * CW2, y_back - y_front, P["RAIL_H"] + P["FLOOR_T"] + 6), radius=4.0,
                           center=(0, (y_front + y_back) / 2, z0 + (P["RAIL_H"] + P["FLOOR_T"] + 6) / 2))
    ph = P["PLATE_H"] + P["FLOOR_T"] + 4
    plate = sk.rounded_box((2 * CW2 - 2, 7.0, ph), radius=2.5, center=(0, y_back - 3.5, z0 + ph / 2))
    body = sk.smooth_union(9.0, shell, plate)
    # hub + stalk, sculpted in the YZ profile and kept between the two flat hub faces
    xh = (D["HUB_X0"] + D["HUB_X1"]) / 2
    hub = sk.rotate(sk.cylinder(P["HUB_R"] - 1, 30.0, center=(0, 0, 0)), (0, 1, 0), 90)
    hub = sk.translate(hub, (xh, AY, AZ))
    up = sk.capsule((xh, AY, AZ), (xh, y_back - 2, AZ + 8), 8.0)
    low = sk.capsule((xh, AY, AZ), (xh, y_back - 2, AZ - 26), 7.0)
    tail = sk.capsule((xh, AY, AZ), (xh, AY + 7, AZ - 19), 6.0)       # 45 deg under the hub's back
    tip = sk.capsule((xh, AY, AZ), (xh, AY, AZ + 20.5), 4.0)          # over the key tip
    hubg = sk.smooth_union(5.0, hub, up, low, tail, tip)
    hubg = sk.smooth_intersect(0.8, hubg, _slab_x(D["HUB_X0"], D["HUB_X1"]))
    body = sk.smooth_union(7.0, body, hubg)
    # organic windows in the back plate (tall ovals print without support)
    holes = [sk.ellipsoid((r[0], 12.0, r[1]), center=(x, y_back - 3, ZL + z)) for x, z, r in P["ORG_WINDOWS"]]
    body = sk.smooth_subtract(2.5, body, sk.union(*holes))
    body = sk.displace(body, _topo(P))
    lo = (-CW2 - 6, y_front - 6, z0 - 1)
    hi = (CW2 + 6, AY + 30, ZL + P["PLATE_H"] + 8)
    return body, (lo, hi)


def _boolean(op, a, b):
    out = trimesh.boolean.boolean_manifold([a, b], operation=op)
    return out


def build(P, gen_dir):
    """Write gen/base_org.stl and gen/cradle_org.stl. Needs gen/base_cut.stl,
    gen/cradle_cut.stl and gen/cradle_keep.stl (rendered from stand.scad first)."""
    vox = P["ORG_VOXEL"]
    load = lambda n: trimesh.load(gen_dir / f"{n}.stl", force="mesh")
    f, (lo, hi) = base_sdf(P)
    b = sk.mesh(f, bounds=(lo, hi), voxel=vox, decimate_to=P["ORG_DECIMATE"], verbose=False)
    b = _boolean("difference", b, load("base_cut"))
    b.export(gen_dir / "base_org.stl")
    f, (lo, hi) = cradle_sdf(P)
    c = sk.mesh(f, bounds=(lo, hi), voxel=vox, decimate_to=P["ORG_DECIMATE"], verbose=False)
    c = _boolean("intersection", c, load("cradle_keep"))
    c = _boolean("difference", c, load("cradle_cut"))
    c.export(gen_dir / "cradle_org.stl")
    print(f"  organic: base {len(b.faces)} tris, cradle {len(c.faces)} tris "
          f"(watertight {b.is_watertight}/{c.is_watertight})")
