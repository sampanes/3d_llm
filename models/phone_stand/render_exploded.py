"""
Exploded assembly view of the tactical stand: every printed part and every piece of hardware
the user has to put together, numbered by assembly step.

Run:  python render_exploded.py [out.png]   (after a build, reads output/gen)
"""
import json
import sys
from pathlib import Path

import numpy as np
import pyvista as pv
import trimesh

MODEL_DIR = Path(__file__).resolve().parent
GEN = MODEL_DIR / "output" / "gen"
P = json.loads((MODEL_DIR / "params.json").read_text())

BLACK = dict(color="#1d1e20", metallic=0.15, roughness=0.55)
BROWN = dict(color="#6F5034", metallic=0.1, roughness=0.5)
GOLD = dict(color="#E4BD68", metallic=0.45, roughness=0.32)
STEEL = dict(color="#c9ccd1", metallic=0.6, roughness=0.3)

# explode offsets
BASE_DZ = -45          # base drops
SCREW_DZ = -95         # arm screws below the base
NUT_DX = 26            # #8 nuts slide out of the tenon slots
BOLT_DX = -55          # hinge bolt out of the arm's outer face
FIN_DX, HUB_DX, CRADLE_DX, KNOB_DX = 20, 44, 70, 135
PAD_DX = 16            # pads out of their side pockets
CSTUD_DY = 22          # cradle studs out of the back rim
BSTUD_DZ = 16          # deck studs above their holes


def load(n):
    return trimesh.load(GEN / f"{n}.stl", force="mesh")


def mv(m, v):
    return m.copy().apply_translation(v)


def arm_screw(x, y):   # #8-32 x 1/2 in pan head, as seated against the counterbore ceiling
    cb = P["T_SCREW_CB_H"]
    hd = trimesh.creation.cylinder(radius=3.95, height=2.6, sections=48)
    hd.apply_translation([0, 0, cb - 1.3])
    sh = trimesh.creation.cylinder(radius=2.08, height=12.7, sections=32)
    sh.apply_translation([0, 0, cb + 6.35])
    m = trimesh.util.concatenate([hd, sh])
    m.apply_translation([x, y, 0])
    return m


def hex_nut(af, h, bore, center, axis):
    n = trimesh.creation.cylinder(radius=af / 2 / np.cos(np.pi / 6), height=h, sections=6)
    n = trimesh.boolean.difference([n, trimesh.creation.cylinder(radius=bore / 2, height=h + 2, sections=24)],
                                   engine="manifold")
    if axis == "x":
        n.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
    n.apply_translation(center)
    return n


def main(out):
    xc = ((-0.3 - P["T_ARM_T"]) + (-0.3 - P["T_TENON_IN"])) / 2
    zn = P["T_BASE_H"] - P["T_TENON_D"] + P["T_NUT_ZOFF"]
    az = P["AZ"]
    knob = load("t_knob_asm")
    knob_nut_x = knob.bounds[0][0] + P["KNOB_Q20_FLOOR"] + 0.25 + 2.75 if "KNOB_Q20_FLOOR" in P else knob.bounds[0][0] + 7

    pads = load("t_pads_w").split(only_watertight=False)
    # (mesh, material, label or None); the label sits on the part
    parts = [
        (mv(load("t_base_w"), [0, 0, BASE_DZ]), BLACK, None),
        (mv(load("t_inlay_w"), [0, 0, BASE_DZ]), GOLD, None),
        (mv(load("t_base_studs_w"), [0, 0, BASE_DZ + BSTUD_DZ]), GOLD, "3  4 gold studs press into the deck"),
        (load("t_arm_w"), BLACK, None),
        (load("t_arm_inlay_w"), GOLD, None),
        (mv(load("bolt_asm"), [BOLT_DX, 0, 0]), STEEL, "6  1/4-20 hex bolt: head into the arm's hex"),
        (mv(load("fin_disc_asm"), [FIN_DX, 0, 0]), BROWN, "5  tooth disc into the arm head, point up"),
        (mv(load("hub_disc_asm"), [HUB_DX, 0, 0]), BROWN, "5  tooth disc into the cradle hub, point up"),
        (mv(load("t_cradle_w"), [CRADLE_DX, 0, 0]), BROWN, None),
        (mv(load("t_cradle_studs_w"), [CRADLE_DX, CSTUD_DY, 0]), GOLD, "3  4 gold studs press into the cradle back"),
        (mv(knob, [KNOB_DX, 0, 0]), GOLD, "7  knob threads on (1/4-20 nut sealed inside at the print pause)"),
        (mv(load("t_knob_inlay_asm"), [KNOB_DX, 0, 0]), BLACK, None),
    ]
    for pd in pads:
        sx = 1 if pd.centroid[0] > 0 else -1
        parts.append((mv(pd, [CRADLE_DX + sx * PAD_DX, 0, 0]), BLACK, "4  black pads glue into the side pockets" if sx > 0 else None))
    for i, y in enumerate(P["T_NUT_Y"]):
        parts.append((mv(arm_screw(xc, y), [0, 0, SCREW_DZ]), STEEL,
                      "2  arm plugs into the base; 2x #8-32 x 1/2in screws up from below" if i else None))
        parts.append((hex_nut(P["T_NUT_AF"] - 0.4, 3.2, 4.2, [xc + NUT_DX, y, zn], "z"), STEEL,
                      "1  2x #8-32 nuts slide into the arm's plug" if i else None))
    # the 1/4-20 nut is sealed in the knob at the print pause: drawn ghosted inside it
    kn = hex_nut(11.1, 5.5, 6.4, [knob_nut_x + KNOB_DX, 0, az], "x")

    pl = pv.Plotter(off_screen=True, window_size=(2600, 1700), border=False)
    for m, mat, _ in parts:
        pl.add_mesh(pv.wrap(m), pbr=True, smooth_shading=True, split_sharp_edges=True, **mat)
    pl.add_mesh(pv.wrap(kn), pbr=True, opacity=0.5, **STEEL)
    # assembly guide lines
    guide = dict(color="#e8e0c8", line_width=2)
    pl.add_mesh(pv.Line((BOLT_DX - 20, 0, az), (KNOB_DX + 40, 0, az)), **guide)
    for y in P["T_NUT_Y"]:
        pl.add_mesh(pv.Line((xc, y, SCREW_DZ + 18), (xc, y, BASE_DZ - 2)), **guide)
        pl.add_mesh(pv.Line((xc + NUT_DX - 6, y, zn), (xc + 2, y, zn)), **guide)
    labels = []
    for m, _, t in parts:
        if t:
            c = m.bounds.mean(axis=0)
            below = "cradle hub" in t
            labels.append(((c[0], c[1], m.bounds[0][2] - 2 if below else m.bounds[1][2] + 2), t))
    pl.add_point_labels([np.array(p, float) for p, _ in labels], [t for _, t in labels], font_size=17,
                        text_color="#f2ead6", shape_color="#2b2a28", shape_opacity=0.75, point_size=10,
                        point_color="#E4BD68", render_points_as_spheres=True, always_visible=True)
    bom = ("BUY / HAVE:  1x 1/4-20 hex bolt 1-1/4in (1-1/2in fits)   1x 1/4-20 nut (goes in the knob at the pause)\n"
           "             2x #8-32 x 1/2in screws (5/8 fits)   2x #8-32 nuts   CA glue for the pads\n"
           "PRINTED:     base   arm   cradle   2 tooth discs   knob   8 studs   2 pads")
    pl.add_text(bom, position="lower_left", font_size=12, color="#e8e0c8", font="courier")
    pl.add_text("phone stand: what you assemble", position="upper_left", font_size=16, color="#e8e0c8")
    pl.remove_all_lights()
    for pos, i in (((250, 450, 500), 1.0), ((-400, 100, 300), 0.5), ((300, -400, 300), 0.55), ((0, 0, -400), 0.25)):
        pl.add_light(pv.Light(position=pos, focal_point=(30, 0, 40), intensity=i))
    pl.set_background("#2b2a28", top="#4a4744")
    pl.camera_position = [(-40, 560, 230), (34, 0, 35), (0, 0, 1)]
    pl.camera.view_angle = 30
    pl.screenshot(str(out))
    print("[OK]", out)


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else MODEL_DIR / "output" / "tactical_exploded.png")
