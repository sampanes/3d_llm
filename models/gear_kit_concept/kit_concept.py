"""Concept render of the modular gear kit: grid boards, bolt-down posts, lift-off gears.
Not a printable model; simple shapes to show the idea."""
import importlib.util
import math
import sys
from pathlib import Path

import numpy as np
import pyvista as pv
import trimesh
from shapely.geometry import Point, Polygon

OUT = sys.argv[1]
G = 28.0
M = 2.0
GEAR_T = 8.0
COL = {20: "#f28c28", 28: "#9b59b6", 36: "#2f80ed"}


def gear_poly(teeth, phase=0.0, bore=6.25):
    r = M * teeth / 2
    ro, rr = r + M, r - 1.25 * M
    pts = []
    step = 2 * math.pi / teeth
    for k in range(teeth):
        a = phase + k * step
        for da, rad in ((-0.5, rr), (-0.28, rr), (-0.12, ro), (0.12, ro), (0.28, rr), (0.5, rr)):
            ang = a + da * step
            pts.append((rad * math.cos(ang), rad * math.sin(ang)))
    poly = Polygon(pts).buffer(0)
    hub_holes = []
    if teeth >= 28:  # lightening holes so it reads as a toy gear
        for k in range(5):
            ang = k * 2 * math.pi / 5
            rc = (rr + bore + 3) / 2
            hub_holes.append(Point(rc * math.cos(ang), rc * math.sin(ang)).buffer((rr - bore - 6) / 2.6))
    for h in hub_holes:
        poly = poly.difference(h)
    return poly.difference(Point(0, 0).buffer(bore))


def gear(teeth, x, y, z, phase=0.0):
    m = trimesh.creation.extrude_polygon(gear_poly(teeth, phase), GEAR_T)
    m.apply_translation((x, y, z))
    return m


def cyl(r, z0, z1, x=0, y=0):
    m = trimesh.creation.cylinder(radius=r, height=z1 - z0, sections=48)
    m.apply_translation((x, y, (z0 + z1) / 2))
    return m


def board(nx, ny, x0, y0):
    m = trimesh.creation.box(extents=(nx * G, ny * G, 14))
    m.apply_translation((x0 + nx * G / 2, y0 + ny * G / 2, -7))
    holes = [cyl(5.5, -0.5, 0.3, x0 + (i + 0.5) * G, y0 + (j + 0.5) * G) for i in range(nx) for j in range(ny)]
    return m, trimesh.util.concatenate(holes)


def post(x, y, tall=False):
    top = 26 if tall else 12
    return trimesh.util.concatenate([cyl(8, 0, 3, x, y), cyl(6, 3, top, x, y), cyl(4.5, top, top + 1.5, x, y)])


def phase_for(driver_teeth, driver_phase, dx, dy, teeth):
    """Phase of a gear meshing with a driver at offset (dx, dy) from the driver."""
    line = math.atan2(dy, dx)
    off_a = driver_phase - line
    back = line + math.pi
    return back - off_a * driver_teeth / teeth + math.pi / teeth


def scene(lift=0.0):
    parts = []  # (mesh, color, opacity)
    b, h = board(6, 5, 70, -70)
    parts += [(b, "#d9d9d9", 1), (h, "#555555", 1)]
    # corner module on its own 5x3 tile, linked at x = 70
    spec = importlib.util.spec_from_file_location(
        "asm", Path(__file__).resolve().parents[1] / "gear_corner" / "assembly.py")
    asm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(asm)
    poses = asm.pose(0.0)
    ccol = {"plate": "#c4c4c4", "bevel_v": "#f2c94c", "bevel_h": "#f2c94c", "gantry": "#27ae60",
            "cap": "#eb5757", "crank": "#eb5757"}
    for k, p in asm.PARTS.items():
        m = trimesh.load(p)
        m.apply_transform(poses[k])
        parts.append((m, ccol[k], 1))
    # spur train on the big board
    A = (112, -28); B = (168, -28); C = (168, 28); D = (224, 28); F = (224, -28)
    pa = 0.0
    pb = phase_for(36, pa, B[0] - A[0], B[1] - A[1], 20)
    pc = phase_for(20, pb, C[0] - B[0], C[1] - B[1], 36)
    pd = phase_for(36, pc, D[0] - C[0], D[1] - C[1], 20)
    pd2 = 0.3
    pf = phase_for(36, pd2, F[0] - D[0], F[1] - D[1], 20)
    for (x, y), tall in ((A, False), (B, False), (C, False), (D, True), (F, True)):
        parts.append((post(x, y, tall), "#7f8c8d", 1))
    z0 = 3
    parts.append((gear(36, *A, z0, pa), COL[36], 1))
    parts.append((cyl(5, z0 + GEAR_T, z0 + GEAR_T + 22, A[0] + 26, A[1]), "#eb5757", 1))  # crank handle
    parts.append((gear(20, *B, z0 + lift, pb), COL[20], 1))
    parts.append((gear(36, *C, z0, pc), COL[36], 1))
    # compound gear on the tall post: 20T below + 36T one layer (14 mm) up, one part
    parts.append((gear(20, *D, z0, pd), COL[20], 1))
    parts.append((cyl(9, z0 + GEAR_T, z0 + 14, *D), "#2f80ed", 1))
    parts.append((gear(36, *D, z0 + 14, pd2), COL[36], 1))
    parts.append((cyl(8, 0, 3 + 14, *F), "#7f8c8d", 1))  # spacer so the upper-layer gear sits at +14
    parts.append((gear(20, *F, z0 + 14, pf), COL[20], 1))
    return parts


def detail():
    """One post on a board section, exploded: bolt from below, post, gear lifting off."""
    parts = []
    b, h = board(2, 1, -28, -14)
    parts += [(b, "#d9d9d9", 1), (h, "#555555", 1)]
    parts.append((cyl(3.1, -40, 6, 0, 0), "#9e9e9e", 1))      # 1/4-20 bolt (exploded down)
    head = trimesh.creation.cylinder(radius=6.5, height=4, sections=6)
    head.apply_translation((0, 0, -42))
    parts.append((head, "#9e9e9e", 1))
    p = post(0, 0)
    p.apply_translation((0, 0, 0))
    parts.append((p, "#7f8c8d", 1))
    parts.append((gear(20, 0, 0, 3 + 22), COL[20], 1))
    return parts


def draw(pl, parts):
    for m, c, o in parts:
        pl.add_mesh(pv.wrap(m), color=c, opacity=o, smooth_shading=False, specular=0.2)


def main():
    pl = pv.Plotter(off_screen=True, shape=(2, 2), window_size=(2200, 1600), border=False)
    pl.set_background("white")
    # 1 iso of everything
    pl.subplot(0, 0)
    draw(pl, scene())
    pl.add_text("1  Two tiles linked: spur board (right) + corner tower (left)", font_size=11, color="black")
    pl.camera_position = [(-160, -330, 260), (90, 0, 10), (0, 0, 1)]
    # 2 top view with labels
    pl.subplot(0, 1)
    draw(pl, scene())
    pts = np.array([(112, -28, 40), (168, -28, 40), (168, 28, 40), (224, 28, 50), (224, -28, 50),
                    (140, -60, 40), (0, 0, 80)], dtype=float)
    labels = ["36T + crank", "20T", "36T", "20T below / 36T above\n(one compound gear, tall post)",
              "20T, upper layer", "2 cells = 56 mm = 36T + 20T", "corner module v0"]
    pl.add_point_labels(pts, labels, font_size=14, point_size=1, shape_opacity=0.75, always_visible=True)
    pl.add_text("2  Top: gears sit on hole centres, sizes pair to whole cells", font_size=11, color="black")
    pl.view_xy()
    pl.enable_parallel_projection()
    pl.camera.parallel_scale = 128
    pl.camera.focal_point = (118, 0, 0)
    pl.camera.position = (118, 0, 500)
    # 3 lift-off detail
    pl.subplot(1, 0)
    draw(pl, detail())
    pl.add_point_labels(np.array([(0, 0, 36), (16, 0, 10), (0, 0, -44)]),
                        ["gear: kid lifts it off / drops it on", "post: stays bolted (adult)",
                         "1/4-20 bolt from under the board"],
                        font_size=14, point_size=1, shape_opacity=0.75, always_visible=True)
    pl.add_text("3  How a gear goes on", font_size=11, color="black")
    pl.camera_position = [(110, -150, 60), (0, 0, -5), (0, 0, 1)]
    # 4 side view to show the two layers
    pl.subplot(1, 1)
    draw(pl, scene())
    pl.add_text("4  Side: layer 0 and layer +14 mm, so trains cross over each other", font_size=11,
                color="black")
    pl.view_xz()
    pl.enable_parallel_projection()
    pl.camera.focal_point = (170, 0, 18)
    pl.camera.position = (170, -500, 18)
    pl.camera.parallel_scale = 62
    pl.screenshot(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
