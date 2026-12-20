"""
Spine + shoe thickness sheet: where the material is, measured from the built meshes.
  top row: 3D views (front 3/4, back 3/4)
  then sections in the cradle frame (tilt 90, phone faces -Y), each with thickness rulers:
  every solid run a ruler crosses is labelled with its length in mm.

Run:  python render_slim.py [out.png]   (after a build, reads output/gen)
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pyvista as pv
import shapely.geometry as sg
import shapely.ops as so
import trimesh

MODEL_DIR = Path(__file__).resolve().parent
GEN = MODEL_DIR / "output" / "gen"
OUT = MODEL_DIR / "output"

C_SPINE = "#6F5034"
C_SHOE = "#c9a67a"
C_PHONE = "#5a6b80"
C_GOLD = "#E4BD68"
C_BLACK = "#1d1e20"


def load(name):
    return trimesh.load(GEN / f"{name}.stl", force="mesh")


def section(mesh, axis, c):
    """Cross-section at world axis = c, as shapely geometry in the other two axes
    (axis 0 -> (y, z), axis 1 -> (x, z), axis 2 -> (x, y))."""
    n = np.zeros(3)
    n[axis] = 1
    o = np.zeros(3)
    o[axis] = c
    s = mesh.section(plane_origin=o, plane_normal=n)
    if s is None:
        return sg.Polygon()
    keep = [i for i in range(3) if i != axis]
    rings = [sg.Polygon(d[:, keep]) for d in s.discrete if len(d) > 3]
    rings = [r.buffer(0) for r in rings if r.area > 1e-3]
    # even-odd: symmetric difference of all rings gives holes right
    g = sg.Polygon()
    for r in rings:
        g = g.symmetric_difference(r)
    return g


def draw_geom(ax, g, color, alpha=1.0, ec="#111", lw=0.6, ls="-"):
    geoms = getattr(g, "geoms", [g])
    for p in geoms:
        if p.is_empty or p.geom_type != "Polygon":
            continue
        x, y = p.exterior.xy
        ax.fill(x, y, color=color, alpha=alpha, ec=ec, lw=lw, ls=ls)
        for h in p.interiors:
            hx, hy = h.xy
            ax.fill(hx, hy, color="white", ec=ec, lw=lw)


def ruler(ax, solid, p0, p1, color="#c0392b", side=1, min_len=0.6, fs=7):
    """Line from p0 to p1; label every solid run it crosses."""
    line = sg.LineString([p0, p1])
    ax.plot(*zip(p0, p1), color=color, lw=0.6, ls=":")
    hit = line.intersection(solid)
    segs = [hit] if hit.geom_type == "LineString" else list(getattr(hit, "geoms", []))
    d = np.subtract(p1, p0)
    d = d / np.linalg.norm(d)
    nrm = np.array([-d[1], d[0]]) * side
    for sgm in segs:
        if sgm.geom_type != "LineString" or sgm.length < min_len:
            continue
        a, b = np.array(sgm.coords[0]), np.array(sgm.coords[-1])
        ax.plot([a[0], b[0]], [a[1], b[1]], color=color, lw=2.0, solid_capstyle="butt")
        m = (a + b) / 2 + nrm * 2.2
        ax.text(m[0], m[1], f"{sgm.length:.1f}", color=color, fontsize=fs, ha="center", va="center",
                fontweight="bold", bbox=dict(fc="white", ec="none", alpha=0.8, pad=0.5))


def render3d(parts, cam, path):
    p = pv.Plotter(off_screen=True, window_size=(1100, 1000))
    for m, color in parts:
        p.add_mesh(pv.wrap(m), color=color, smooth_shading=True, split_sharp_edges=True,
                   ambient=0.25, diffuse=0.8, specular=0.15)
    p.remove_all_lights()
    p.add_light(pv.Light(position=(300, -400, 500), focal_point=(0, -20, 80), intensity=1.0))
    p.add_light(pv.Light(position=(-400, -100, 300), focal_point=(0, -20, 80), intensity=0.5))
    p.add_light(pv.Light(position=(-100, 500, 400), focal_point=(0, -20, 80), intensity=0.7))
    p.set_background("#f2efe8")
    p.camera_position = cam
    p.camera.view_angle = 26
    p.screenshot(str(path))
    p.close()
    return plt.imread(str(path))


def main(out=None):
    out = Path(out or OUT / "slim_sheet.png")
    spine, shoe = load("m_spine_w"), load("m_shoe_w")
    studs, pads, disc = load("t_cradle_studs_w"), load("m_pads_w"), load("hub_disc_asm")
    phone = load("phone_dummy")

    tmp = OUT / "_slim_tmp.png"
    parts = [(spine, C_SPINE), (shoe, C_SHOE), (studs, C_GOLD), (pads, C_BLACK), (disc, C_SPINE)]
    img_f = render3d(parts, [(190, -260, 170), (0, -15, 82), (0, 0, 1)], tmp)
    img_b = render3d(parts, [(-170, 240, 150), (0, -15, 82), (0, 0, 1)], tmp)
    tmp.unlink()

    fig = plt.figure(figsize=(22, 26))
    gs = fig.add_gridspec(3, 3, height_ratios=[1.0, 1.1, 1.1])

    ax = fig.add_subplot(gs[0, 0])
    ax.imshow(img_f)
    ax.set_title("front 3/4 (spine brown, shoe light)", fontsize=12)
    ax.axis("off")
    ax = fig.add_subplot(gs[0, 1])
    ax.imshow(img_b)
    ax.set_title("back 3/4", fontsize=12)
    ax.axis("off")

    # --- top section through the shoe rails and spine (z = 58: mid rail, below the pads' top)
    z = 58.0
    ax = fig.add_subplot(gs[0, 2])
    sp, sh, ph = section(spine, 2, z), section(shoe, 2, z), section(phone, 2, z)
    draw_geom(ax, sp, C_SPINE)
    draw_geom(ax, sh, C_SHOE)
    draw_geom(ax, ph, C_PHONE, alpha=0.25, ls="--")
    both = sp.union(sh)
    ruler(ax, both, (-50, -35.5), (50, -35.5), side=1)          # across the rails
    ruler(ax, both, (-42, -50), (-42, 20), side=-1)              # side rail front-to-back
    ruler(ax, both, (0, -50), (0, 20), side=1)                   # centre: tab, spine plate, keel
    ruler(ax, both, (20, -50), (20, 20), side=1)                 # plate away from the keel
    ax.set_title(f"top section at z={z:.0f} (phone outline dashed)", fontsize=12)
    ax.set_aspect("equal")
    ax.grid(alpha=0.25)

    # --- side section at x = 0 (centre line, through the speaker slot, tab, keel, hub)
    ax = fig.add_subplot(gs[1, 0])
    sp, sh, ph = section(spine, 0, 0.0), section(shoe, 0, 0.0), section(phone, 0, 0.0)
    dsc = section(disc, 0, 1.5)
    draw_geom(ax, sp, C_SPINE)
    draw_geom(ax, sh, C_SHOE)
    draw_geom(ax, ph, C_PHONE, alpha=0.2, ls="--")
    both = sp.union(sh)
    for zz in (34.5, 45, 60, 75, 95, 125):
        ruler(ax, both, (-50, zz), (25, zz), side=1)
    ruler(ax, both, (-40, 28), (-40, 82), side=1)
    ax.set_ylim(25, 140)
    ax.set_title("side section x=0 (centre line)", fontsize=12)
    ax.set_aspect("equal")
    ax.grid(alpha=0.25)

    # --- side section at x = 25 (floor strip beside the speaker slot, plate between windows)
    x = 25.0
    ax = fig.add_subplot(gs[1, 1])
    sp, sh, ph = section(spine, 0, x), section(shoe, 0, x), section(phone, 0, x)
    draw_geom(ax, sp, C_SPINE)
    draw_geom(ax, sh, C_SHOE)
    draw_geom(ax, ph, C_PHONE, alpha=0.2, ls="--")
    both = sp.union(sh)
    for zz in (35, 60, 95, 125):
        ruler(ax, both, (-50, zz), (25, zz), side=1)
    ruler(ax, both, (-40, 28), (-40, 82), side=1)
    ruler(ax, both, (-26.5, 28), (-26.5, 140), side=-1)
    ax.set_ylim(25, 140)
    ax.set_title(f"side section x={x:.0f} (plate, windows)", fontsize=12)
    ax.set_aspect("equal")
    ax.grid(alpha=0.25)

    # --- side section through the rail (x = 40)
    x = 40.0
    ax = fig.add_subplot(gs[1, 2])
    sp, sh = section(spine, 0, x), section(shoe, 0, x)
    draw_geom(ax, sp, C_SPINE)
    draw_geom(ax, sh, C_SHOE)
    both = sp.union(sh)
    for zz in (35, 60, 76, 100, 125):
        ruler(ax, both, (-50, zz), (25, zz), side=1)
    ruler(ax, both, (-44, 28), (-44, 82), side=-1)
    ruler(ax, both, (-30, 28), (-30, 140), side=1)
    ax.set_title(f"side section x={x:.0f} (shoe rail, spine rim)", fontsize=12)
    ax.set_aspect("equal")
    ax.grid(alpha=0.25)

    # --- spine face-on section in the plate (y = -27), windows and webs
    y = -27.0
    ax = fig.add_subplot(gs[2, 0])
    sp, sh = section(spine, 1, y), section(shoe, 1, -26.0)
    draw_geom(ax, sp, C_SPINE)
    draw_geom(ax, sh, C_SHOE, alpha=0.6)
    for zz in (54, 80, 106):
        ruler(ax, sp, (-50, zz), (50, zz), side=1)
    for xx in (-26, 35):
        ruler(ax, sp, (xx, 28), (xx, 140), side=-1)
    ax.set_title(f"spine face-on section at y={y:.0f} (in the plate; shoe tab light)", fontsize=12)
    ax.set_aspect("equal")
    ax.grid(alpha=0.25)

    # --- side section through the hinge hub (x = 6): the stalk that carries everything
    x = 6.0
    ax = fig.add_subplot(gs[2, 1])
    sp, sh, ph = section(spine, 0, x), section(shoe, 0, x), section(phone, 0, x)
    draw_geom(ax, sp, C_SPINE)
    draw_geom(ax, sh, C_SHOE)
    draw_geom(ax, ph, C_PHONE, alpha=0.2, ls="--")
    for zz in (78, 90, 106):
        ruler(ax, sp, (-35, zz), (25, zz), side=1)
    ruler(ax, sp, (-12, 60), (-12, 140), side=-1)
    ax.set_xlim(-50, 25)
    ax.set_ylim(25, 140)
    ax.set_title(f"side section x={x:.0f} (hinge hub + stalk)", fontsize=12)
    ax.set_aspect("equal")
    ax.grid(alpha=0.25)

    # --- shoe top view section through the floor (z = 35)
    z = 35.0
    ax = fig.add_subplot(gs[2, 2])
    sh, sp = section(shoe, 2, z), section(spine, 2, z)
    draw_geom(ax, sp, C_SPINE, alpha=0.5)
    draw_geom(ax, sh, C_SHOE)
    ruler(ax, sh, (-50, -40), (50, -40), side=1)
    ruler(ax, sh, (-50, -30), (50, -30), side=-1)
    for xx in (0, 30, 40):
        ruler(ax, sh.union(sp), (xx, -50), (xx, 20), side=1)
    ax.set_title(f"floor section z={z:.0f} (speaker slot, tab)", fontsize=12)
    ax.set_aspect("equal")
    ax.grid(alpha=0.25)

    fig.suptitle("spine + shoe: where the material is (mm, red = solid run along the dotted ruler)",
                 fontsize=16)
    fig.tight_layout(rect=[0, 0, 1, 0.98])
    fig.savefig(out, dpi=80)
    return out


if __name__ == "__main__":
    print("[OK]", main(sys.argv[1] if len(sys.argv) > 1 else None))
