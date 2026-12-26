"""
Modular cradle views: the universal spine + per-phone shoe.
  1. assembled on the stand (tilt 78), phone in
  2. the shoe lifted out of the spine: entry pocket + dovetail slot in the spine face
  3. the shoe from behind: the dovetail tab and its 45 deg seat
  4. the fit coupon: one slot block, four tabs (0, 0.05, 0.10, 0.15 clearance)

Run:  python render_modular.py [out.png]   (after a build, reads output/gen)
"""
import math
import sys
from pathlib import Path

import pyvista as pv
import trimesh

MODEL_DIR = Path(__file__).resolve().parent
GEN = MODEL_DIR / "output" / "gen"
OUT = MODEL_DIR / "output"

BLACK = dict(color="#1d1e20", metallic=0.15, roughness=0.55)
BROWN = dict(color="#6F5034", metallic=0.1, roughness=0.5)
SHOE = dict(color="#8a6a48", metallic=0.1, roughness=0.5)
GOLD = dict(color="#E4BD68", metallic=0.45, roughness=0.32)
STEEL = dict(color="#b8bcc2", metallic=0.5, roughness=0.35)
GLASS = dict(color="#15171c", metallic=0.2, roughness=0.15, opacity=0.55)


def load(name, folder=GEN):
    return trimesh.load(folder / f"{name}.stl", force="mesh")


def mv(m, d):
    m = m.copy()
    m.apply_translation(d)
    return m


def scene(p, parts, cam, title, angle=24):
    for m, mat in parts:
        p.add_mesh(pv.wrap(m), pbr=True, smooth_shading=True, split_sharp_edges=True, **mat)
    p.remove_all_lights()
    p.add_light(pv.Light(position=(300, -400, 500), focal_point=(0, 0, 60), intensity=1.0))
    p.add_light(pv.Light(position=(-400, -100, 300), focal_point=(0, 0, 60), intensity=0.5))
    p.add_light(pv.Light(position=(-100, 500, 400), focal_point=(0, 0, 60), intensity=0.6))
    p.add_light(pv.Light(position=(0, 0, 600), focal_point=(0, 0, 0), intensity=0.25))
    p.set_background("#2b2a28", top="#4a4744")
    p.camera_position = cam
    p.camera.view_angle = angle
    p.add_text(title, font_size=11, color="#d8d2c4")


def main(out=None):
    out = Path(out or OUT / "modular_views.png")
    R = trimesh.transformations.rotation_matrix(math.radians(78 - 90), [1, 0, 0], [0, 0, 98])
    fixed = [(load("t_base_w"), BLACK), (load("t_inlay_w"), GOLD), (load("t_arm_w"), BLACK),
             (load("t_arm_inlay_w"), GOLD), (load("fin_disc_asm"), BROWN), (load("bolt_asm"), STEEL),
             (load("t_base_studs_w"), GOLD)]
    moving = [(load("m_spine_w"), BROWN), (load("m_shoe_w"), SHOE), (load("hub_disc_asm"), BROWN),
              (load("t_knob_asm"), GOLD), (load("t_knob_inlay_asm"), BLACK), (load("t_cradle_studs_w"), GOLD),
              (load("m_pads_w"), BLACK), (load("phone_dummy"), GLASS)]
    asm = fixed + [(m.copy().apply_transform(R), mat) for m, mat in moving]

    spine, shoe, pads = load("m_spine_w"), load("m_shoe_w"), load("m_pads_w")
    lift = [0, -34, 30]
    expl = [(spine, BROWN), (load("t_cradle_studs_w"), GOLD), (load("hub_disc_asm"), BROWN),
            (mv(shoe, lift), SHOE), (mv(pads, lift), BLACK)]
    back = [(shoe, SHOE), (pads, BLACK)]

    slot = load("m_coupon_slot", OUT)
    tabs = load("m_coupon_tabs", OUT)
    coupon = [(mv(slot, [0, 26, 0]), BROWN), (tabs, SHOE)]

    p = pv.Plotter(shape=(2, 2), off_screen=True, window_size=(2400, 2000), border=False)
    p.subplot(0, 0)
    scene(p, asm, [(330, -420, 260), (0, -5, 70), (0, 0, 1)], "assembled (tilt 78): spine brown, shoe light")
    p.subplot(0, 1)
    scene(p, expl, [(170, -330, 260), (0, -30, 75), (0, 0, 1)],
          "shoe lifted out: entry pocket + dovetail slot in the spine face")
    p.subplot(1, 0)
    scene(p, back, [(-150, 160, 120), (0, -30, 50), (0, 0, 1)], "shoe from behind: dovetail tab, 45 deg seat")
    p.subplot(1, 1)
    scene(p, coupon, [(90, -170, 120), (0, 5, 8), (0, 0, 1)],
          "fit coupon: slot block + tabs 0 / 0.05 / 0.10 / 0.15")
    p.screenshot(str(out))
    return out


if __name__ == "__main__":
    print("[OK]", main(sys.argv[1] if len(sys.argv) > 1 else None))
