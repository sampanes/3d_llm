"""Blender views of output/asm. Run: blender -b -P render.py -- VIEW [SAMPLES]   (iso front side top back explode)"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
args = sys.argv[sys.argv.index("--") + 1:]
view, samples = args[0], int(args[1]) if len(args) > 1 else 48
ASM = Path(args[2]) if len(args) > 2 else HERE / "output" / "asm"        # optional: another set of parts
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def mat(name, col, rough, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    for k, v in kw.items():
        b.inputs[k].default_value = v
    return m


MATS = {"brown": mat("brown", (0.16, 0.075, 0.032), 0.45), "handle": mat("handle", (0.75, 0.62, 0.5), 0.4), "black": mat("black", (0.012, 0.012, 0.014), 0.42), "pink": mat("pink", (0.86, 0.004, 0.17), 0.33),
        "stone": mat("stone", (0.9, 0.01, 0.22), 0.08, **{"Coat Weight": 1.0})}
OFF = {"block": (0, 0, 75), "trim_front": (0, -70, 45), "trim_back": (0, 70, 35), "trim_side_left": (-80, -25, 30), "trim_side_right": (80, -25, 30), "trim_wall": (0, 0, 120),
       "front": (0, -70, 0), "back": (0, 70, 0), "side_left": (-80, 0, 0), "side_right": (80, 0, 0), "wall2": (0, 0, 75), "wall3": (0, 0, 75),
       "arcade_low": (0, -10, 115), "arcade_high": (0, -10, 95), "rim": (0, 0, 60), "stone": (0, -110, 0)}
for f in sorted(ASM.glob("*.ply")):
    col, name = f.stem.split("__")
    bpy.ops.wm.ply_import(filepath=str(f))
    ob = bpy.context.selected_objects[0]
    ob.data.materials.clear(); ob.data.materials.append(MATS[col])
    bpy.context.view_layer.objects.active = ob
    if col != "stone":
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(32))
    if view == "explode":
        d = next((v for k, v in OFF.items() if name.startswith(k)), (0, 0, 0))
        if name.startswith(("post", "finial")):
            sx, sy = (-1 if "left" in name else 1), (-1 if "front" in name else 1)
            d = (sx * 75, sy * 70, -45 if name.startswith("post") else 0)
        ob.location = Vector(d)
bpy.ops.mesh.primitive_plane_add(size=6000, location=(0, 0, -46 if view == "explode" else 0))
bpy.context.object.data.materials.append(mat("table", (0.55, 0.42, 0.44), 0.35))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.95, 0.85, 0.88, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.4


def light(loc, size, power):
    d = bpy.data.lights.new("a", "AREA"); d.size = size; d.energy = power
    ob = bpy.data.objects.new("a", d); sc.collection.objects.link(ob); ob.location = loc
    ob.rotation_euler = (Vector((0, 0, 50)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


light((-350, -350, 420), 180, 2.3e6); light((420, -250, 300), 300, 0.9e6); light((50, 420, 380), 200, 1.6e6)
CAM = {"iso": ((-250, -440, 235), (0, -6, 58), 72), "iso2": ((270, -440, 235), (0, -6, 58), 72), "front": ((0, -620, 75), (0, 0, 62), 75), "side": ((-640, 0, 80), (0, 0, 62), 75),
       "top": ((0, -1, 720), (0, 0, 0), 75), "back": ((180, 520, 200), (0, 0, 58), 66), "explode": ((-560, -800, 520), (0, 0, 60), 60),
       "rose": ((-330, -160, 120), (-50, 8, 52), 80), "detail": ((-150, -300, 120), (-5, -60, 45), 80),
       "blocks": ((-150, -330, 330), (6, 22, 88), 80), "edges": ((-190, -260, 260), (0, -25, 62), 95)}
loc, tgt, lens = CAM[view]
c = bpy.data.cameras.new("c"); c.lens = lens; c.clip_end = 9000
cam = bpy.data.objects.new("c", c); sc.collection.objects.link(cam); cam.location = loc
cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); sc.camera = cam
sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True
try:
    pr = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "CUDA"):
        try:
            pr.compute_device_type = t; pr.get_devices()
            for d in pr.devices:
                d.use = True
            sc.cycles.device = "GPU"; break
        except TypeError:
            continue
except Exception as e:
    print("CPU render", e)
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.resolution_x, sc.render.resolution_y = 1400, 1100
sc.render.filepath = str(ASM.parent / f"view_{view}.png")
bpy.ops.render.render(write_still=True)
