"""Blender render of the box built by woodbox.py.

blender -b -P models/senet_ur_box/render_box.py -- OUTPUT.png [open|closed|end] [samples]
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
target, mode = args[0], (args[1] if len(args) > 1 else "closed")
samples = int(args[2]) if len(args) > 2 else 96
src = Path(__file__).parent / "output" / "woodbox"
bpy.ops.wm.read_factory_settings(use_empty=True)
S = 0.01
LOOK = {  # base colour, metallic, roughness
    "black": ((0.012, 0.012, 0.014), 0, 0.42), "gold": ((0.83, 0.50, 0.14), 1, 0.27),
    "blue": ((0.015, 0.045, 0.25), 0, 0.3), "cream": ((0.80, 0.68, 0.46), 0, 0.4),
    "red": ((0.42, 0.02, 0.015), 0, 0.4), "grey": ((0.3, 0.32, 0.34), 0, 0.5),
}
mats = {}
for name, (c, metal, rough) in LOOK.items():
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    mats[name] = m
m = bpy.data.materials.new("wood")
m.use_nodes = True
n, l = m.node_tree.nodes, m.node_tree.links
b = n["Principled BSDF"]
b.inputs["Roughness"].default_value = 0.42
co, mp, no, ra = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeMapping"), n.new("ShaderNodeTexNoise"), n.new("ShaderNodeValToRGB")
mp.inputs["Scale"].default_value = (0.006, 0.11, 0.11)
no.inputs["Scale"].default_value = 1.6
no.inputs["Detail"].default_value = 8
no.inputs["Distortion"].default_value = 0.6
ra.color_ramp.elements[0].position, ra.color_ramp.elements[1].position = 0.32, 0.7
ra.color_ramp.elements[0].color, ra.color_ramp.elements[1].color = (0.055, 0.018, 0.006, 1), (0.24, 0.085, 0.025, 1)
l.new(co.outputs["Object"], mp.inputs["Vector"])
l.new(mp.outputs["Vector"], no.inputs["Vector"])
l.new(no.outputs["Fac"], ra.inputs["Fac"])
l.new(ra.outputs["Color"], b.inputs["Base Color"])
mats["wood"] = m

for name, look in json.loads((src / "scene.json").read_text()).items():
    if mode != "open" and name.startswith("drawer_man"):
        continue
    bpy.ops.wm.stl_import(filepath=str(src / f"{name}.stl"), global_scale=S)
    o = bpy.context.selected_objects[0]
    o.data.materials.clear()
    o.data.materials.append(mats[look])
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(32))
    if mode == "open" and name.startswith("drawer"):
        o.location.x -= 1.75
    if mode == "open" and name.startswith("board"):
        o.location.z += 0.9

floor = -1.28
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, floor))
g = bpy.data.materials.new("floor")
g.use_nodes = True
g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.36, 0.29, 0.25, 1)
g.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.7
bpy.context.object.data.materials.append(g)

def lamp(loc, size, watt, col=(1, 1, 1)):
    d = bpy.data.lights.new("a", "AREA")
    d.size, d.energy, d.color = size, watt, col
    o = bpy.data.objects.new("a", d)
    o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(o)

lamp((-7, 1, 4.5), 3.5, 380, (1, 0.95, 0.88))
lamp((3, -8, 3.5), 5, 330, (1, 0.93, 0.85))
lamp((3, 6, 6), 4, 300)
w = bpy.data.worlds.new("w")
bpy.context.scene.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.7, 0.66, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.35

cam = bpy.data.cameras.new("c")
cam.lens = 70
o = bpy.data.objects.new("c", cam)
VIEWS = {"closed": ((0, 0, -0.38), (-6.6, -7.2, 5.2), 92), "open": ((-0.75, 0, 0.12), (-6.6, -7.2, 6.4), 76),
         "end": ((-1.35, -0.15, 0.3), (-7.5, -4.6, 3.4), 190)}
at, away, cam.lens = VIEWS[mode]
look = Vector(at)
o.location = look + Vector(away)
o.rotation_euler = (look - o.location).to_track_quat("-Z", "Y").to_euler()
bpy.context.collection.objects.link(o)
sc = bpy.context.scene
sc.camera = o
sc.render.engine = "CYCLES"
sc.cycles.samples = samples
sc.cycles.use_denoising = True
try:
    pr = bpy.context.preferences.addons["cycles"].preferences
    pr.compute_device_type = "OPTIX"
    pr.get_devices()
    for d in pr.devices:
        d.use = True
    sc.cycles.device = "GPU"
except Exception as e:
    print("CPU render:", e)
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = 0.5
sc.render.resolution_x, sc.render.resolution_y = 1400, 1300
sc.render.filepath = str(Path(target).resolve())
bpy.ops.render.render(write_still=True)
