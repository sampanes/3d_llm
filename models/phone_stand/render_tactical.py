"""
Colour render of the tactical stand: front three-quarter, back three-quarter and side, with
PBR materials (black, brown, gold) on a dark studio background.

Run:  python render_tactical.py [tilt] [out.png]   (after a build, reads output/gen)
"""
import math
import sys
from pathlib import Path

import numpy as np
import pyvista as pv
import trimesh

MODEL_DIR = Path(__file__).resolve().parent
GEN = MODEL_DIR / "output" / "gen"

BLACK = dict(color="#1d1e20", metallic=0.15, roughness=0.55)
BROWN = dict(color="#6F5034", metallic=0.1, roughness=0.5)
GOLD = dict(color="#E4BD68", metallic=0.45, roughness=0.32)
STEEL = dict(color="#b8bcc2", metallic=0.5, roughness=0.35)
GLASS = dict(color="#15171c", metallic=0.2, roughness=0.15, opacity=0.55)

FIXED = {"t_base_w": BLACK, "t_inlay_w": GOLD, "t_arm_w": BLACK, "t_arm_inlay_w": GOLD, "fin_disc_asm": BROWN,
         "bolt_asm": STEEL, "t_base_studs_w": GOLD}
MOVING = {"m_spine_w": BROWN, "m_shoe_w": BROWN, "hub_disc_asm": BROWN, "t_knob_asm": GOLD, "t_knob_inlay_asm": BLACK,
          "t_cradle_studs_w": GOLD, "m_pads_w": BLACK, "phone_dummy": GLASS}


def load(name):
    p = GEN / f"{name}.stl"
    return trimesh.load(p, force="mesh") if p.exists() else None


def render(tilt=78.0, out=None, az=98.0):
    out = Path(out or MODEL_DIR / "output" / f"tactical_{int(tilt)}.png")
    R = trimesh.transformations.rotation_matrix(math.radians(tilt - 90), [1, 0, 0], [0, 0, az])
    parts = []
    for name, mat in FIXED.items():
        m = load(name)
        if m is not None:
            parts.append((m, mat))
    for name, mat in MOVING.items():
        m = load(name)
        if m is not None:
            parts.append((m.copy().apply_transform(R), mat))
    views = [
        ("front", [(330, -420, 260), (0, -5, 70), (0, 0, 1)]),
        ("back", [(-320, 400, 250), (0, 10, 70), (0, 0, 1)]),
        ("side", [(-500, -40, 150), (0, 5, 75), (0, 0, 1)]),
    ]
    p = pv.Plotter(shape=(1, 3), off_screen=True, window_size=(2700, 1100), border=False)
    for i, (title, cam) in enumerate(views):
        p.subplot(0, i)
        for m, mat in parts:
            p.add_mesh(pv.wrap(m), pbr=True, smooth_shading=True, split_sharp_edges=True, **mat)
        floor = pv.Plane(center=(0, 0, -0.05), direction=(0, 0, 1), i_size=600, j_size=600)
        p.add_mesh(floor, color="#3a3836", pbr=True, metallic=0.0, roughness=0.9)
        p.remove_all_lights()
        p.add_light(pv.Light(position=(300, -400, 500), focal_point=(0, 0, 60), intensity=1.0))
        p.add_light(pv.Light(position=(-400, -100, 300), focal_point=(0, 0, 60), intensity=0.45))
        p.add_light(pv.Light(position=(-100, 500, 400), focal_point=(0, 0, 60), intensity=0.6))
        p.add_light(pv.Light(position=(0, 0, 600), focal_point=(0, 0, 0), intensity=0.25))
        p.set_background("#2b2a28", top="#4a4744")
        p.camera_position = cam
        p.camera.view_angle = 24
        p.add_text(title, font_size=11, color="#d8d2c4")
    p.screenshot(str(out))
    return out


if __name__ == "__main__":
    tilt = float(sys.argv[1]) if len(sys.argv) > 1 else 78.0
    print("[OK]", render(tilt, sys.argv[2] if len(sys.argv) > 2 else None))
