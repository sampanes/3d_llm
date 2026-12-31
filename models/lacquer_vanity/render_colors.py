"""Colour renders of the lacquer vanity.  blender -b -P render_colors.py -- [SAMPLES] [combo or view ...]

Three filaments: BASE, CARVING (relief on the panels) and TRIM (edges, rims, toppers)."""
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
src = (HERE.parent / "gothic_vanity" / "render_colors.py").read_text(encoding="utf-8")
cut = src.index("for name in wanted:")
exec(compile(src[:cut].replace("COMBOS = {", "COMBOS = {'lacquer': 0, 'jade': 0, 'ivory': 0,"), "render_setup", "exec"))
SETS = {"lacquer": (BLACK, ("E3B04A", 0.75), ("B3121C", 0)),
        "jade": (("0E4A35", 0), ("E3B04A", 0.75), ("E3B04A", 0.75)),
        "ivory": (WHITE, ("B3121C", 0), ("E3B04A", 0.75))}
VIEWS["side"] = ((-560, -10, 120), (0, 0, 55), 92)
views = [a for a in args[1:] if a in VIEWS] or list(VIEWS)
OUT = HERE / "output" / "colors"
OUT.mkdir(parents=True, exist_ok=True)
gold = material("carving")
for ob in bpy.data.objects:
    if ob.type == "MESH" and ob.data.materials[0] == trim[0] and ob.name.split("__")[-1].split("_pink")[0] in (
            "front", "back", "wall2", "side_left", "side_right", "arcade_low", "arcade_high"):
        ob.data.materials[0] = gold[0]
for name in [a for a in args[1:] if a in SETS] or ["lacquer"]:
    for (_, shader), (col, metal) in zip((base, gold, trim), SETS[name]):
        shader.inputs["Base Color"].default_value = linear(col)
        shader.inputs["Metallic"].default_value = metal
        shader.inputs["Roughness"].default_value = 0.3 if metal else 0.4
    for view in views:
        loc, target, lens = VIEWS[view]
        cam.data.lens = lens; aim(cam, loc, target)
        sc.render.filepath = str(OUT / f"{name}_{view}.jpg")
        bpy.ops.render.render(write_still=True)
