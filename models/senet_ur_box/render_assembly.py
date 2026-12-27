"""Assembled view: box on the stand frame, legs (models/senet_legs) on block-out feet, one drawer
pulled out; second panel shows the box flipped to the Ur side. -> output/assembly_view.png"""
import json
from pathlib import Path

import numpy as np
import pyvista as pv
import trimesh

HERE = Path(__file__).resolve().parent
OUT = HERE / "output"
LEGS = HERE.parent / "senet_legs" / "output"
P = json.loads((HERE / "params.json").read_text(encoding="ascii"))
LEG_INFO = json.loads((LEGS / "bands.json").read_text(encoding="ascii"))
LEG_PARAMS = json.loads((HERE.parent / "senet_legs" / "params.json").read_text(encoding="ascii"))

FOOT_H = 18.0                       # cast foot under the gold rings (listing height)
LEG_H = LEG_PARAMS["LEG_H"]
TUN_Z0 = P["CELL_DEPTH"] + P["WEB"]
SEAT_L = P["BOX_L"] + 2 * P["FRAME_SEAT_CLEAR"]
SEAT_W = P["BOX_W"] + 2 * P["FRAME_SEAT_CLEAR"]
FR_L = SEAT_L + 2 * (P["FRAME_RIM_W"] + P["FRAME_OVER"])
FR_W = SEAT_W + 2 * (P["FRAME_RIM_W"] + P["FRAME_OVER"])
LEG_X = FR_L / 2 - P["LEG_INSET"] - P["LEG_SLAB"][0] / 2
LEG_Y = FR_W / 2 - P["LEG_INSET"] - P["LEG_SLAB"][1] / 2
Z_FRAME = FOOT_H + LEG_H
Z_BOX = Z_FRAME + P["FRAME_T"]
BLACK, GOLD, BRONZE = "#3b3631", "#d2a630", "#8a6a3e"


def T(x=0.0, y=0.0, z=0.0):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


def Rz(deg):
    a = np.radians(deg)
    m = np.eye(4)
    m[:2, :2] = [[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]
    return m


def Rx(deg):
    a = np.radians(deg)
    m = np.eye(4)
    m[1:3, 1:3] = [[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]
    return m


def load(path, M):
    m = trimesh.load(path)
    m.apply_transform(M)
    return m


def drawer_pose(sx, pull):
    """drawer print frame -> box frame (box bottom at z = 0)."""
    if sx > 0:
        M = np.array([[-1, 0, 0, P["BOX_L"] / 2 + pull], [0, -1, 0, 0], [0, 0, 1, TUN_Z0 + P["DRAWER_CLEAR"]], [0, 0, 0, 1]], float)
    else:
        M = np.array([[1, 0, 0, -P["BOX_L"] / 2 - pull], [0, 1, 0, 0], [0, 0, 1, TUN_Z0 + P["DRAWER_CLEAR"]], [0, 0, 0, 1]], float)
    return M


def knob_in_drawer():
    k = P["KNOB_H"] - P["DRAWER_FRONT"]
    dr_h = (P["BOX_H"] - 2 * TUN_Z0) - 2 * P["DRAWER_CLEAR"]
    return np.array([[0, 0, 1, -k], [0, 1, 0, 0], [-1, 0, 0, dr_h / 2], [0, 0, 0, 1]], float)


def scene(flipped):
    parts = []                                       # (mesh, colour)
    box_M = T(0, 0, Z_BOX) @ (T(0, 0, P["BOX_H"]) @ Rx(180) if flipped else np.eye(4))
    for half in ("a", "b"):
        parts.append((load(OUT / f"box_{half}_use.stl", box_M), BLACK))
    for sx, pull in ((1, 0.0 if flipped else 70.0), (-1, 0.0)):
        D = box_M @ drawer_pose(sx, pull)
        parts.append((load(OUT / "drawer.stl", D), BLACK))
        parts.append((load(OUT / "knob.stl", D @ knob_in_drawer()), GOLD))
    for half in ("a", "b"):
        parts.append((load(OUT / f"frame_{half}.stl", T(0, 0, Z_FRAME)), BLACK))
    for sx, name in ((-1, "front"), (1, "back")):
        cy = LEG_INFO[name]["slab_center_y_mm"]
        for sy in (-1, 1):
            # leg frame: toes -y; turn so the toes point to -x (the animal walks toward -x)
            M = T(sx * LEG_X - cy, sy * LEG_Y, FOOT_H) @ Rz(-90)
            leg = load(LEGS / f"leg_{name}.stl", M)
            z = leg.vertices[:, 2] - FOOT_H
            zb = LEG_INFO[name]["band_top_mm"]
            gold = leg.submesh([np.where(z[leg.faces].mean(1) < zb)[0]], append=True)
            black = leg.submesh([np.where(z[leg.faces].mean(1) >= zb)[0]], append=True)
            parts += [(black, BLACK), (gold, GOLD)]
            fm = trimesh.creation.cylinder(radius=7.0, height=FOOT_H)
            fm.apply_translation((sx * LEG_X - cy, sy * LEG_Y, FOOT_H / 2))
            parts.append((fm, BRONZE))
    return parts


def main():
    pl = pv.Plotter(off_screen=True, shape=(1, 2), window_size=(2400, 1100))
    for i, flipped in enumerate((False, True)):
        pl.subplot(0, i)
        pl.set_background("#efebe3")
        for m, c in scene(flipped):
            pl.add_mesh(pv.wrap(m), color=c, smooth_shading=True, specular=0.5, specular_power=25)
        pl.add_text("Senet side up, drawer out" if not flipped else "flipped: Royal Game of Ur", font_size=12)
        c = np.array([0.0, 0.0, Z_BOX * 0.75])
        pl.camera_position = [tuple(c + np.array([560, -640, 560])), tuple(c), (0, 0, 1)]
    pl.screenshot(str(OUT / "assembly_view.png"))
    print(OUT / "assembly_view.png")


if __name__ == "__main__":
    main()
