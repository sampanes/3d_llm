"""
voronoi_laptop_riser - open-cell Voronoi laptop riser, a triangular prism.

A riser for an OPEN laptop: the laptop's back edge rests on the top pencil
ridge (front edge stays on the desk) and the laptop's rear feet tuck behind
that ridge so it can't slide off. Two slanted faces are an open Voronoi
lattice; the precise parts (ridge bar, base frame, end rails, center split
rib) are unioned on afterwards.

Too long for the P1S bed (355 mm) -> printed in 2 halves split at X=0.
See spec.md. Run:
  .venv\\Scripts\\python -m scripts.build_model models\\voronoi_laptop_riser
"""

import json
import math
import sys
from pathlib import Path

MODEL_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = MODEL_DIR.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import numpy as np  # noqa: E402

from scripts import organic as og  # noqa: E402
from scripts import sdf_kit as sk  # noqa: E402

P = json.loads((MODEL_DIR / "params.json").read_text())
L = P["length_mm"]
W = P["base_depth_mm"]
H = P["height_mm"]
R = P["ridge_radius_mm"]
STRUT_R = P["strut_radius_mm"]
CELL = P["cell_size_mm"]
RELAX = P["relax_iters"]
WARP_A = P["warp_amplitude_mm"]
WARP_F = P["warp_frequency"]
RW = P["rail_width_mm"]
BH = P["base_height_mm"]
ER = P["end_rail_radius_mm"]
RIB_T = P["center_rib_thickness_mm"]
BLEND = P["blend_mm"]
SEED = P["seed"]
VOXEL = P["voxel_mm"]

# --- Triangular-prism envelope geometry (cross-section in the y-z plane) -----
# Ridge = horizontal cylinder along X, radius R, top exactly at z=H. The two
# slant faces are tangent lines from the base corners (y=+/-W/2, z=0) to the
# ridge circle, so the base stays exactly W wide and the faces blend into the
# rounding seamlessly.
zc = H - R
Pc = np.array([W / 2, 0.0])              # right base corner (y, z)
C = np.array([0.0, zc])                  # ridge circle centre (y, z)
d = C - Pc
dist = float(np.hypot(*d))
a = float(np.arcsin(R / dist))           # rotate Pc->C by the tangent angle
ca, sa = np.cos(a), np.sin(a)
t = np.array([d[0] * ca + d[1] * sa, -d[0] * sa + d[1] * ca]) / dist
n2 = np.array([t[1], -t[0]])             # outward unit normal of the right face
if n2[0] < 0:
    n2 = -n2
assert abs(abs(float(n2 @ d)) - R) < 1e-6  # really tangent to the ridge
z_t = zc + R * abs(n2[1])                # height where flat face meets rounding
off = float(n2 @ Pc)                     # plane offset (same for both faces)

# Tangent point on the right face (top of the flat slant), and the slant unit
# direction from base corner up to it.
T = C + R * n2                           # (y, z)
slant_vec = T - Pc
slant_len = float(np.hypot(*slant_vec))
u = slant_vec / slant_len                # unit (y, z) up the slant

# Envelope solid (for clipping the lattice to the prism footprint).
slant_r = sk.half_space((0.0, n2[0], n2[1]), off)
slant_l = sk.half_space((0.0, -n2[0], n2[1]), off)
bottom = sk.half_space((0, 0, -1), 0.0)            # solid above z=0
end_a = sk.half_space((1, 0, 0), L / 2)            # |x| <= L/2
end_b = sk.half_space((-1, 0, 0), L / 2)
ridge_cap = sk.capsule((-L, 0, zc), (L, 0, zc), R)
wedge = sk.intersect(slant_r, slant_l, bottom, end_a, end_b)
envelope = sk.intersect(wedge, sk.union(sk.half_space((0, 0, 1), z_t), ridge_cap))


# --- Blue-noise seed points on a rectangle (neighbour repulsion) -------------
def blue_noise_rect(ax, ay, count, relax, seed):
    """count roughly-even points in [0, ax] x [0, ay]."""
    from scipy.spatial import cKDTree

    rng = np.random.default_rng(seed)
    pts = rng.random((count, 2)) * np.array([ax, ay])
    spacing = math.sqrt(ax * ay / count)
    k = min(7, count)
    for _ in range(max(0, relax)):
        tree = cKDTree(pts)
        dd, nb = tree.query(pts, k=k)
        dd, nb = dd[:, 1:], nb[:, 1:]
        diff = pts[:, None, :] - pts[nb]
        dn = np.maximum(dd, 1e-9)[..., None]
        wgt = np.maximum(0.0, 1.0 - dd / (1.7 * spacing))[..., None]
        pts = pts + 0.3 * spacing * (diff / dn * wgt).mean(axis=1)
        pts[:, 0] = np.clip(pts[:, 0], 0.0, ax)
        pts[:, 1] = np.clip(pts[:, 1], 0.0, ay)
    return pts


n_face = max(8, round(L * slant_len / (CELL * CELL)))
faces = []
for sign, fseed in ((+1.0, SEED), (-1.0, SEED + 53)):
    rect = blue_noise_rect(L, slant_len, n_face, RELAX, fseed)
    x = rect[:, 0] - L / 2
    s = rect[:, 1]
    y = sign * (W / 2 + s * u[0])
    z = s * u[1]
    faces.append(np.column_stack([x, y, z]))
seeds = np.vstack(faces)
print(f"seeds: {len(seeds)} ({n_face}/face), cells ~{CELL:.0f} mm")

# --- Voronoi lattice on the two slant planes (unsigned two-plane sheet) ------
nR = np.array([0.0, n2[0], n2[1]], dtype=np.float64)
nL = np.array([0.0, -n2[0], n2[1]], dtype=np.float64)


def sheet(p):
    p = np.asarray(p, dtype=np.float64)
    return np.minimum(np.abs(p @ nR - off), np.abs(p @ nL - off))


lattice = og.voronoi_lattice(seeds, sheet, strut_r=STRUT_R)
if WARP_A > 0:
    lattice = sk.warp(lattice, WARP_A, WARP_F, seed=SEED + 9)
# Keep the struts on the prism (tubes ride +/-strut_r off the surface).
lattice = sk.intersect(lattice, sk.offset(envelope, STRUT_R + WARP_A + 1.0))

# --- Precise solid parts -----------------------------------------------------
# Top pencil ridge bar (the laptop rests here; rear feet tuck behind it).
ridge_bar = sk.capsule((-L / 2 - 2, 0, zc), (L / 2 + 2, 0, zc), R)

# Base perimeter frame: 2 long rails + 2 short rails -> stable rectangle.
ry = W / 2 - RW / 2
rx = L / 2 - RW / 2
base_frame = sk.union(
    sk.box((L, RW, BH), center=(0, ry, BH / 2)),
    sk.box((L, RW, BH), center=(0, -ry, BH / 2)),
    sk.box((RW, W, BH), center=(rx, 0, BH / 2)),
    sk.box((RW, W, BH), center=(-rx, 0, BH / 2)),
)

# Slant edge rails at both open ends (frame the cut lattice cleanly).
end_rails = []
for x0 in (-L / 2, L / 2):
    for sign in (+1.0, -1.0):
        b = (x0, sign * W / 2, 0.0)
        tp = (x0, sign * float(T[0]), float(T[1]))
        end_rails.append(sk.capsule(b, tp, ER))
end_rails = sk.union(*end_rails)

# Center split rib: solid full cross-section slab at x=0 -> glue/align joint.
center_rib = sk.intersect(envelope, sk.box((RIB_T, W + 10, H + 10), center=(0, 0, H / 2)))

# --- Assemble, trim to flat ends + flat z=0 bottom ---------------------------
solid = sk.smooth_union(BLEND, lattice, ridge_bar, base_frame, end_rails, center_rib)
solid = sk.intersect(solid, end_a, end_b, bottom, sk.half_space((0, 0, 1), H))

# --- Mesh, self-check, export ------------------------------------------------
pad = 3 * VOXEL
y_max = W / 2 + STRUT_R + WARP_A
m = sk.mesh(
    solid,
    bounds=((-L / 2 - pad, -y_max - pad, -pad), (L / 2 + pad, y_max + pad, H + pad)),
    voxel=VOXEL,
    decimate_to=P.get("decimate_to"),
)

size = m.extents
print(f"target  {L:.1f} x {W:.1f} x {H:.1f} mm (struts add ~{2*STRUT_R:.1f} in Y)")
print(f"actual  {size[0]:.2f} x {size[1]:.2f} x {size[2]:.2f} mm")
err_x = abs(size[0] - L)
err_z = abs(size[2] - H)
err_y = size[1] - W                      # struts legitimately bulge Y outward
if err_x > 1.5 or err_z > 1.5 or not (-1.0 < err_y < 2 * STRUT_R + 2 * WARP_A + 1.5):
    print(
        f"ERROR: dims out of tolerance (x {err_x:.2f}, y_extra {err_y:.2f}, z {err_z:.2f})",
        file=sys.stderr,
    )
    sys.exit(1)

sk.save_stl(m, MODEL_DIR / "output" / "voronoi_laptop_riser.stl")
