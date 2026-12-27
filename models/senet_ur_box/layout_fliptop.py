"""Flip-top layout study: both faces of the board panel to scale with the steel disc positions,
and a massing view of the smaller body on the legs that are already printed (senet_legs/printed_v1).

Panel: Ur square = (length - width) / 5 gives the same border on all four sides.
Run:  .venv\\Scripts\\python models\\senet_ur_box\\layout_fliptop.py   -> output/fliptop_*.png
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pyvista as pv
import trimesh
from matplotlib.patches import Circle, Rectangle

HERE = Path(__file__).resolve().parent
OUT = HERE / "output"
LEGS = HERE.parent / "senet_legs" / "printed_v1"
PANEL_L, PANEL_W, SENET = 240.0, 100.0, 23.0
UR = (PANEL_L - PANEL_W) / 5
DIVIDER, DISC_D, MAGNET_D, PIECE_D = 2.0, 15.0, 10.0, 18.0
WALL, BODY_H, FRAME_T, FRAME_OVER = 5.0, 50.0, 12.0, 2.5   # massing only
FOOT_H, LEG_H, SLAB = 18.0, 110.0, (34.0, 32.0)

senet = [(-4.5 * SENET + c * SENET, r * SENET) for r in (1, 0, -1) for c in range(10)]
ur = [(-3.5 * UR + k * UR, r * UR) for r in (1, 0, -1) for k in range(8) if r == 0 or k not in (4, 5)]
ROSETTES = {(0, 1), (0, -1), (3, 0), (7, 1), (7, -1)}


def report():
    print(f"Ur square {UR:.1f} = {UR / SENET:.3f} x Senet")
    for n, s, k in (("Senet", SENET, 10), ("Ur", UR, 8)):
        print(f"{n}: margins {(PANEL_L - k * s) / 2:.1f} ends, {(PANEL_W - 3 * s) / 2:.1f} sides; "
              f"opening {s - DIVIDER:.0f} mm")
    miss = sum(min(np.hypot(x - a, y - b) for a, b in senet) > (DISC_D - MAGNET_D) / 2 for x, y in ur)
    print(f"Ur cells whose magnet is not fully over a Senet disc: {miss} of {len(ur)}")
    print(f"discs, one per cell per face: {len(senet)} + {len(ur)} = {len(senet) + len(ur)}")
    ln, wd = PANEL_L + 2 * WALL, PANEL_W + 2 * WALL
    print(f"body {ln:.0f} x {wd:.0f}, frame {ln + 2 * FRAME_OVER:.0f} x {wd + 2 * FRAME_OVER:.0f} (bed 256)")
    print(f"overall height {FOOT_H + LEG_H + FRAME_T + BODY_H:.0f}")


def faces():
    fig, axes = plt.subplots(2, 1, figsize=(12, 11.2))
    for ax, name, cells, s in ((axes[0], "Senet", senet, SENET), (axes[1], "Royal Game of Ur", ur, UR)):
        ax.add_patch(Rectangle((-PANEL_L / 2, -PANEL_W / 2), PANEL_L, PANEL_W, fc="#ddd6c6", ec="black", lw=1.5))
        for x, y in cells:
            o = s - DIVIDER
            ax.add_patch(Rectangle((x - o / 2, y - o / 2), o, o, fc="#fbf8f0", ec="#555555", lw=0.8))
            ax.add_patch(Circle((x, y), DISC_D / 2, fc="#c4ccd4", ec="#7a8894", lw=0.8))
            if s == UR and (round(x / UR + 3.5), round(y / UR)) in ROSETTES:
                ax.text(x + o / 2 - 1, y + o / 2 - 1, "rosette", ha="right", va="top", fontsize=6.5)
        x, y = cells[0]
        ax.add_patch(Circle((x, y), PIECE_D / 2, fc="none", ec="#b04a2a", lw=2))
        if s == SENET:
            for q in (1, -1):
                ax.text(0, q * 42, "hieroglyph band, 15.5 mm", ha="center", va="center", fontsize=10)
        else:
            for q in (1, -1):
                ax.text(UR, q * UR, "start / home", ha="center", va="center", fontsize=9)
        ax.set_title(f"{name}: {s:.0f} mm squares on a {PANEL_L:.0f} x {PANEL_W:.0f} mm panel", fontsize=13)
        ax.set_xlim(-124, 124); ax.set_ylim(-54, 54); ax.set_aspect("equal"); ax.axis("off")
    fig.text(0.5, 0.02, "grey circle = 15 mm steel disc      red ring = 18 mm playing piece", ha="center", fontsize=11)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(OUT / "fliptop_faces.png", dpi=110)


def massing():
    info = json.loads((LEGS / "bands.json").read_text(encoding="ascii"))
    ln, wd = PANEL_L + 2 * WALL, PANEL_W + 2 * WALL
    fl, fw = ln + 2 * FRAME_OVER, wd + 2 * FRAME_OVER
    zf = FOOT_H + LEG_H
    top = zf + FRAME_T + BODY_H
    pl = pv.Plotter(off_screen=True, shape=(1, 2), window_size=(2200, 1000))
    for i in range(2):
        pl.subplot(0, i)
        pl.set_background("#efebe3")

        def box(l, w, z0, z1, col, x=0.0, y=0.0):
            pl.add_mesh(pv.Box((x - l / 2, x + l / 2, y - w / 2, y + w / 2, z0, z1)), color=col)
        box(fl, fw, zf, zf + FRAME_T, "#6d655b")
        box(ln, wd, zf + FRAME_T, top - 0.5, "#8b8277")
        box(PANEL_L, PANEL_W, top - 1, top, "#c9b990")
        cells, s = (senet, SENET) if i == 0 else (ur, UR)
        for x, y in cells:
            box(s - DIVIDER, s - DIVIDER, top, top + 0.3, "#f4eedd", x, y)
        lx, ly = fl / 2 - 3 - SLAB[0] / 2, fw / 2 - 3 - SLAB[1] / 2
        for sx, name in ((-1, "front"), (1, "back")):
            cy = info[name]["slab_center_y_mm"]
            for sy in (-1, 1):
                m = trimesh.load(LEGS / f"leg_{name}.stl")
                m.apply_transform([[0, 1, 0, sx * lx - cy], [-1, 0, 0, sy * ly], [0, 0, 1, FOOT_H], [0, 0, 0, 1]])
                pl.add_mesh(pv.wrap(m), color="#6d655b")
                pl.add_mesh(pv.Cylinder(center=(sx * lx - cy, sy * ly, FOOT_H / 2), direction=(0, 0, 1), radius=7, height=FOOT_H), color="#8a6a3e")
        pl.add_text("Senet up" if i == 0 else "Ur up", font_size=14, color="black")
        pl.camera_position = [(330, -520, 440), (0, 0, 105), (0, 0, 1)]
    pl.screenshot(str(OUT / "fliptop_massing.png"))


if __name__ == "__main__":
    report()
    faces()
    massing()
