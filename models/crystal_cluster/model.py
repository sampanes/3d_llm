"""
Crystal cluster lamp: quartz-like crystals that slide into a rock base, lit from below.

Each crystal is a printable part of its own (one colour per print, no purge):
a straight hexagonal root that slides into a matching socket in the rock, a
slightly tapered six-sided prism, and a six-faced quartz termination (big and
small faces alternate, as on real quartz).  The root's hexagon is irregular,
so each crystal fits its own socket one way only.

The base is a cleaved, lumpy rock with a cavity underneath for a light (LED
tea light or puck) and a cable notch.  Each socket ends in a lip (the stop)
with a smaller window through to the cavity, so light reaches the crystal's
root.  The cavity roof is a 45 deg cone with a small flat top, so the base
prints without supports.

Layout rules, checked while placing crystals (greedy, seeded):
* every crystal pulls straight out along its own axis without touching any
  other crystal: crystal j must not enter crystal i's socket prism, which runs
  from i's floor out to infinity (plus wall_min_mm);
* every socket keeps rock around it and a lip under it, and its light window
  reaches the cavity within light_reach_mm.

Outputs (output/):
  base.stl                rock base, flat bottom down
  crystal_1.stl ...       crystals in print orientation (root end on the bed)
  fit_coupon.stl          block with 3 tilted sockets at coupon_clears_mm (1, 2, 3 dimples)
  fit_crystal.stl         the test crystal for the coupon
  gen/assembled.stl       everything in place, for looking at
  assembled_preview.png   coloured render of the assembly
  layout.json             where each crystal sits

Run:  .venv\\Scripts\\python -m scripts.build_model models\\crystal_cluster
"""

import json
import sys
from dataclasses import dataclass
from pathlib import Path

MODEL_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = MODEL_DIR.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import numpy as np  # noqa: E402
import trimesh  # noqa: E402
from scipy.spatial import HalfspaceIntersection  # noqa: E402

from scripts import sdf_kit as sk  # noqa: E402

P = json.loads((MODEL_DIR / "params.json").read_text())
OUT = MODEL_DIR / "output"
GEN = OUT / "gen"
OUT.mkdir(exist_ok=True)
GEN.mkdir(exist_ok=True)

R_FACE_DEG = 38.2      # quartz: angle between a prism face normal and the rhombohedral face above it
FAR = 250.0            # "to infinity" for socket prisms and rays
CLEAR = P["socket_clear_mm"]


def fail(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def boolean(op, meshes):
    return getattr(trimesh.boolean, op)(meshes, engine="manifold")


def overlap(a, b):
    m = boolean("intersection", [a, b])
    return 0.0 if m.is_empty else float(m.volume)


# --- crystal geometry (local frame: axis +Z, root end at z=0) -----------------

@dataclass
class Crystal:
    d: np.ndarray          # 6 prism face distances at the root (half the across-flats)
    psi: float             # hexagon rotation (rad)
    length: float          # prism length above the root, up to where the tip starts
    tip_off: np.ndarray    # termination face offsets (mm, + = face starts higher, smaller)
    depth: float = P["root_depth_mm"]
    taper: float = P["taper_deg"]
    chamfer: float = P["root_chamfer_mm"]

    @property
    def af(self):
        return float(2 * self.d.mean())


def hexagon(d, psi):
    """Vertices of the hexagon whose 6 edges sit at distances d from the origin."""
    th = psi + np.arange(6) * np.pi / 3
    n = np.c_[np.cos(th), np.sin(th)]
    return np.array([np.linalg.solve(n[[k, (k + 1) % 6]], [d[k], d[(k + 1) % 6]]) for k in range(6)])


def prism(d, psi, z0, z1):
    v = hexagon(d, psi)
    return trimesh.convex.convex_hull(np.vstack([np.c_[v, np.full(6, z0)], np.c_[v, np.full(6, z1)]]))


def crystal_local(c: Crystal) -> trimesh.Trimesh:
    th = c.psi + np.arange(6) * np.pi / 3
    tau, phi = np.radians(c.taper), np.radians(R_FACE_DEG)
    z0, zt = c.depth, c.depth + c.length
    hs = []
    for k in range(6):          # prism faces, leaning in by the taper
        n = [np.cos(th[k]) * np.cos(tau), np.sin(th[k]) * np.cos(tau), np.sin(tau)]
        hs.append(n + [-(c.d[k] * np.cos(tau) + z0 * np.sin(tau))])
    for k in range(6):          # termination faces, each above its prism face
        dk = c.d[k] - (zt - z0) * np.tan(tau)
        n = [np.cos(th[k]) * np.cos(phi), np.sin(th[k]) * np.cos(phi), np.sin(phi)]
        hs.append(n + [-(np.cos(phi) * dk + np.sin(phi) * zt + c.tip_off[k])])
    hs.append([0, 0, -1, z0])
    body = HalfspaceIntersection(np.array(hs), np.array([0, 0, z0 + c.length / 2])).intersections
    root = [np.c_[hexagon(c.d - c.chamfer, c.psi), np.zeros(6)],      # chamfer against elephant foot
            np.c_[hexagon(c.d, c.psi), np.full(6, c.chamfer)],
            np.c_[hexagon(c.d, c.psi), np.full(6, z0)]]
    return trimesh.convex.convex_hull(np.vstack([body] + root))


def frame(a, origin):
    T = trimesh.geometry.align_vectors([0, 0, 1], a)
    T[:3, 3] = origin
    return T


def placed(mesh, T):
    m = mesh.copy()
    m.apply_transform(T)
    return m


def to_world(T, pts):
    pts = np.atleast_2d(pts)
    return pts @ T[:3, :3].T + T[:3, 3]


def random_crystal(rng, main):
    if main:
        af, length = P["main_af_mm"], P["main_length_mm"]
    else:
        lo, hi = P["af_range_mm"]
        af = lo + (hi - lo) * rng.uniform() ** 2          # mostly small, a few big
        length = af * rng.uniform(*P["aspect_range"])
    d = af / 2 * (1 + rng.uniform(-P["face_jitter"], P["face_jitter"], 6))
    d *= af / 2 / d.mean()
    tip = np.where(np.arange(6) % 2 == 1, P["tip_small_face_mm"], 0.0)
    tip = tip + rng.uniform(0, P["tip_jitter_mm"], 6)
    return Crystal(d, rng.uniform(0, np.pi / 3), length, tip)


# --- rock and light cavity ----------------------------------------------------

def rock_mesh(rng):
    rx, ry, rz = P["rock_radii_mm"]
    f = sk.ellipsoid((rx, ry, rz))
    cuts = []
    for _ in range(P["rock_facets"]):           # cleaved faces
        az = rng.uniform(0, 2 * np.pi)
        el = rng.uniform(0.1, 1.1)
        n = np.array([np.cos(az) * np.cos(el), np.sin(az) * np.cos(el), np.sin(el)])
        support = float(np.sqrt(((np.array([rx, ry, rz]) * n) ** 2).sum()))
        cuts.append(sk.half_space(n, support - rng.uniform(*P["rock_facet_cut_mm"])))
    tt = np.radians(P["rock_top_tilt_deg"])
    taz = rng.uniform(0, 2 * np.pi)
    top_n = (np.sin(tt) * np.cos(taz), np.sin(tt) * np.sin(taz), np.cos(tt))
    cuts.append(sk.half_space(top_n, P["rock_top_z_mm"] * np.cos(tt)))
    f = sk.intersect(f, *cuts)
    f = sk.warp(f, P["rock_warp_mm"], P["rock_warp_freq"], seed=P["seed"])
    f = sk.displace(f, sk.fbm_noise(P["rock_noise_mm"], P["rock_noise_freq"], 3, seed=P["seed"] + 5))
    f = sk.intersect(f, sk.half_space((0, 0, -1), 0.0))
    pad = 8 + P["rock_warp_mm"]
    v = P["voxel_mm"]
    m = sk.mesh(f, bounds=((-rx - pad, -ry - pad, -2 * v), (rx + pad, ry + pad, rz + pad)), voxel=v, verbose=False)
    return m


LR = P["light_d_mm"] / 2
LH = P["light_h_mm"]
LF = P["light_flat_top_d_mm"] / 2
LTOP = LH + (LR - LF)


def in_cavity(p):
    p = np.atleast_2d(p)
    r = np.hypot(p[:, 0], p[:, 1])
    lim = np.where(p[:, 2] <= LH, LR, LR - (p[:, 2] - LH))
    return (p[:, 2] < LTOP) & (r < lim)


def cavity_mesh(rock):
    prof = [[0, -1], [LR, -1], [LR, LH], [LF, LTOP], [0, LTOP]]
    cav = trimesh.creation.revolve(prof, sections=96)
    w, h = P["cable_notch_w_mm"], P["cable_notch_h_mm"]
    if w > 0:
        reach = float(np.abs(rock.bounds).max()) + 10
        notch = trimesh.creation.box(extents=[w, reach, h + 1])
        notch.apply_translation([0, -LR + 2 - reach / 2, (h + 1) / 2 - 1])
        cav = boolean("union", [cav, notch])
    return cav


# --- sockets ------------------------------------------------------------------

def floor_frame(solid, c, a, top_point):
    """Frame at the socket floor for a crystal on axis a through top_point.

    The floor sits root_depth below the LOWEST point where the socket rim leaves
    the solid, so the whole root is in rock.  None if a rim ray misses.
    """
    T0 = frame(a, top_point)
    rim = np.vstack([[0, 0, 0], np.c_[hexagon(c.d + CLEAR, c.psi), np.zeros(6)]])
    origins = to_world(T0, rim) + a * FAR
    locs, idx, _ = solid.ray.intersects_location(origins, np.tile(-a, (len(origins), 1)), multiple_hits=False)
    if len(set(idx.tolist())) < len(origins):
        return None
    t = FAR - np.linalg.norm(locs - origins[idx], axis=1)
    return frame(a, top_point + a * (t.min() - c.depth))


def light_reach(T, c):
    """Distance down the axis from the floor to the cavity, or None."""
    a, B = T[:3, 2], T[:3, 3]
    ts = np.arange(0, P["light_reach_mm"], 0.5)
    hit = in_cavity(B - np.outer(ts, a))
    return float(ts[hit.argmax()]) if hit.any() else None


def socket_cutter(c, T, extra=0.0):
    return placed(prism(c.d + CLEAR + extra, c.psi, 0.0, FAR), T)


def window_cutter(c, T, reach):
    return placed(prism(c.d - P["lip_mm"], c.psi, -(reach + 3.0), 0.01), T)


def socket_ok(rock, c, T):
    """Rock all round the socket and under its lip, and the lip clear of the cavity."""
    wall = np.c_[hexagon(c.d + CLEAR + P["wall_min_mm"], c.psi), np.zeros(6)]
    pts = [wall + [0, 0, 0.5], wall + [0, 0, c.depth * 0.5]]
    lip = np.c_[hexagon(c.d - P["lip_mm"] / 2, c.psi), np.full(6, -0.8)]
    pts.append(lip)
    w = to_world(T, np.vstack(pts))
    return bool(rock.contains(w).all() and not in_cavity(to_world(T, lip)).any() and T[2, 3] > 3)


@dataclass
class Placement:
    c: Crystal
    T: np.ndarray
    mesh: trimesh.Trimesh       # crystal in place
    sweep: trimesh.Trimesh      # socket prism + wall_min, floor to infinity
    window: trimesh.Trimesh
    reach: float
    tilt: float


def place_all(rock, rng):
    rcl = P["cluster_radius_mm"]
    done = []
    for i in range(P["count"]):
        c = random_crystal(rng, main=(i == 0))
        local = crystal_local(c)
        why = {"surface": 0, "socket": 0, "light": 0, "collision": 0, "window": 0, "tilt": 0}
        for attempt in range(P["tries_per_crystal"]):
            if i > 0 and attempt and attempt % 100 == 0:     # no room: try a new (often smaller) crystal
                c = random_crystal(rng, main=False)
                local = crystal_local(c)
            pos_az = rng.uniform(0, 2 * np.pi)
            r = rng.uniform(0, 3) if i == 0 else rcl * np.sqrt(rng.uniform(0.05, 1.0))
            xy = np.array([r * np.cos(pos_az), r * np.sin(pos_az)])
            loc, _, _ = rock.ray.intersects_location([[xy[0], xy[1], FAR]], [[0, 0, -1]], multiple_hits=False)
            if len(loc) == 0:
                why["surface"] += 1
                continue
            if i == 0:
                t, az = np.radians(rng.uniform(0, P["main_tilt_max_deg"])), rng.uniform(0, 2 * np.pi)
                a = np.array([np.sin(t) * np.cos(az), np.sin(t) * np.sin(az), np.cos(t)])
            else:                       # radiate from a point below the rock, then jitter
                a = loc[0] - [0, 0, P["focus_z_mm"]]
                a = a / np.linalg.norm(a) + rng.normal(0, np.radians(P["dir_jitter_deg"]), 3)
                a /= np.linalg.norm(a)
            tilt = float(np.degrees(np.arccos(a[2])))
            if tilt > P["tilt_max_deg"]:
                why["tilt"] += 1
                continue
            T = floor_frame(rock, c, a, loc[0])
            if T is None or not socket_ok(rock, c, T):
                why["socket"] += 1
                continue
            reach = light_reach(T, c)
            if reach is None:
                why["light"] += 1
                continue
            mesh = placed(local, T)
            sweep = socket_cutter(c, T, P["wall_min_mm"] + CLEAR)    # socket-to-socket wall >= wall_min
            window = window_cutter(c, T, reach)
            if any(overlap(mesh, o.sweep) > 0.01 or overlap(o.mesh, sweep) > 0.01 for o in done):
                why["collision"] += 1
                continue
            if any(overlap(window, o.sweep) > 0.01 or overlap(o.window, sweep) > 0.01 for o in done):
                why["window"] += 1
                continue
            done.append(Placement(c, T, mesh, sweep, window, reach, tilt))
            break
        else:
            fail(f"could not place crystal {i + 1} in {P['tries_per_crystal']} tries (rejected: {why}); "
                 "lower count, widen cluster_radius_mm, or change seed")
    return done


# --- fit coupon ---------------------------------------------------------------

def coupon():
    W, D, H = 52.0, 28.0, 18.0
    block = trimesh.creation.box(extents=[W, D, H])
    block.apply_translation([0, 0, H / 2])
    af = P["coupon_af_mm"]
    test = Crystal(np.full(6, af / 2), 0.0, 8.0, np.where(np.arange(6) % 2 == 1, P["tip_small_face_mm"], 0.0))
    t = np.radians(P["coupon_tilt_deg"])
    a = np.array([0.0, np.sin(t), np.cos(t)])
    cutters = []
    for k, clr in enumerate(P["coupon_clears_mm"]):
        x = (k - 1) * 17.0
        T = floor_frame(block, test, a, np.array([x, 0.0, H]))
        if T is None:
            fail("coupon socket misses the block")
        cutters.append(placed(prism(test.d + clr, 0.0, 0.0, FAR), T))
        cutters.append(placed(prism(test.d - P["lip_mm"], 0.0, -40.0, 0.01), T))
        for j in range(k + 1):              # 1, 2, 3 dimples = loosest last
            s = trimesh.creation.icosphere(subdivisions=2, radius=1.3)
            s.apply_translation([x + (j - k / 2) * 3.5, -D / 2 + 3.5, H])
            cutters.append(s)
    out = boolean("difference", [block, boolean("union", cutters)])
    return out, crystal_local(test)


# --- render -------------------------------------------------------------------

COLOURS = ["#c9a7ff", "#8fe3c9", "#ffd38a", "#9fd0ff", "#ff9fc4", "#c8f08f", "#ffb38a", "#a0f0f0"]


def render(base, crystals, path):
    import pyvista as pv

    def pvm(m):
        return pv.PolyData(m.vertices, np.hstack([np.full((len(m.faces), 1), 3), m.faces]).ravel())

    p = pv.Plotter(off_screen=True, window_size=(1600, 800), shape=(1, 2))
    allm = trimesh.util.concatenate([base] + crystals)
    lo, hi = allm.bounds
    ctr = (lo + hi) / 2
    ext = float((hi - lo).max())
    for col, (d, up) in enumerate([((1, -1, 0.6), (0, 0, 1)), ((0, -1, 0.0), (0, 0, 1))]):
        p.subplot(0, col)
        p.set_background("white")
        p.add_mesh(pvm(base), color="#6e655c", smooth_shading=True)
        for k, m in enumerate(crystals):
            p.add_mesh(pvm(m), color=COLOURS[k % len(COLOURS)], opacity=0.85, specular=0.5)
        d = np.array(d, float) / np.linalg.norm(d)
        p.camera_position = [tuple(ctr + d * ext * 3), tuple(ctr), up]
        p.camera.parallel_projection = True
        p.camera.parallel_scale = ext * 0.58
    p.screenshot(str(path))
    p.close()


# --- main ---------------------------------------------------------------------

def main():
    rng = np.random.default_rng(P["seed"])
    rock = rock_mesh(rng)
    print(f"rock {rock.extents[0]:.1f} x {rock.extents[1]:.1f} x {rock.extents[2]:.1f} mm")
    cav = cavity_mesh(rock)
    if not rock.contains([[0, 0, LTOP + 3]])[0]:
        fail("rock is too low over the light cavity")
    pl = place_all(rock, rng)

    cutters = [cav]
    for o in pl:
        cutters += [socket_cutter(o.c, o.T), o.window]
    base = boolean("difference", [rock, boolean("union", cutters)])

    # self-checks
    if not base.is_watertight:
        fail("base is not watertight")
    if abs(base.bounds[0, 2]) > 1e-3:
        fail(f"base bottom at z={base.bounds[0, 2]:.3f}, expected 0")
    for k, o in enumerate(pl):
        v = overlap(o.mesh, base)
        if v > 0.05:
            fail(f"crystal {k + 1} overlaps the base by {v:.2f} mm3")
        lip = to_world(o.T, np.c_[hexagon(o.c.d - P["lip_mm"] / 2, o.c.psi), np.full(6, -0.5)])
        if not base.contains(lip).all():
            fail(f"crystal {k + 1}: socket lip is broken")
    for i in range(len(pl)):
        for j in range(i + 1, len(pl)):
            if overlap(pl[i].mesh, pl[j].mesh) > 0.01:
                fail(f"crystals {i + 1} and {j + 1} intersect")

    base.export(OUT / "base.stl")
    layout = []
    for k, o in enumerate(pl):
        local = crystal_local(o.c)
        local.export(OUT / f"crystal_{k + 1}.stl")
        a = o.T[:3, 2]
        layout.append({
            "crystal": k + 1, "af_mm": round(o.c.af, 2), "print_height_mm": round(float(local.extents[2]), 1),
            "tilt_deg": round(o.tilt, 1), "floor": [round(float(v), 2) for v in o.T[:3, 3]],
            "axis": [round(float(v), 4) for v in a], "light_window_mm": round(o.reach, 1),
            "volume_mm3": round(float(local.volume), 0),
        })
        print(f"crystal_{k + 1}: AF {o.c.af:.1f}, prints {local.extents[2]:.1f} tall, tilt {o.tilt:.0f} deg, "
              f"light window {o.reach:.1f} mm")
    (OUT / "layout.json").write_text(json.dumps(layout, indent=2))

    cp, fit = coupon()
    if not cp.is_watertight:
        fail("coupon is not watertight")
    cp.export(OUT / "fit_coupon.stl")
    fit.export(OUT / "fit_crystal.stl")

    crystals = [o.mesh for o in pl]
    trimesh.util.concatenate([base] + crystals).export(GEN / "assembled.stl")
    render(base, crystals, OUT / "assembled_preview.png")
    top = max(float(m.bounds[1, 2]) for m in crystals)
    print(f"base {base.extents[0]:.1f} x {base.extents[1]:.1f} x {base.extents[2]:.1f} mm, "
          f"assembled height {top:.1f} mm, {len(pl)} crystals")


if __name__ == "__main__":
    main()
