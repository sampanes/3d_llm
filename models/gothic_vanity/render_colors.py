"""Colour ideas: the assembled organizer in several filament pairs, from several sides, for the listing and for choosing.

  blender -b -P render_colors.py -- [SAMPLES] [combo or view ...]     -> makerworld/colors/<combo>_<view>.jpg

Every combo is two filaments: BASE (body, panels, blocks) and TRIM (carving, edges, rims, toppers).The overview sheets all_colors.jpg and all_angles.jpg are made by color_sheets.py."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
OUT = HERE / "makerworld" / "colors"
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
samples = int(args[0]) if args else 64
# sRGB hex, metal (0 = plain PLA, more = silk or metallic PLA)
BLACK, WHITE, GOLD, SILVER = ("161618", 0), ("F2F0EC", 0), ("E3C07A", 0.75), ("BFC3C9", 0.8)
COMBOS = {
    "black_hotpink": (BLACK, ("F5307C", 0)),
    "white_gold": (WHITE, GOLD),
    "black_gold": (BLACK, GOLD),
    "burgundy_gold": (("5E1020", 0), GOLD),
    "emerald_gold": (("0E4A35", 0), GOLD),
    "purple_silver": (("3E1F63", 0), SILVER),
    "white_blush": (WHITE, ("EFA9B8", 0)),
    "black_red": (BLACK, ("B00F1C", 0)),
}
VIEWS = {"left": ((-250, -440, 235), (0, -6, 58), 72), "right": ((270, -440, 235), (0, -6, 58), 72),
         "front": ((0, -560, 250), (0, 0, 56), 92), "back": ((-250, 440, 215), (0, 0, 60), 72)}
wanted = [a for a in args[1:] if a in COMBOS] or list(COMBOS)
views = [a for a in args[1:] if a in VIEWS] or list(VIEWS)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def linear(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v] + [1.0]


def material(name, rough=0.38):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    return m, b


base, trim, table = material("base"), material("trim"), material("table", 0.5)
for f in sorted((HERE / "output" / "asm").glob("*.ply")):
    bpy.ops.wm.ply_import(filepath=str(f))
    ob = bpy.context.selected_objects[0]
    ob.data.materials.clear(); ob.data.materials.append((base if f.stem.startswith("black__") else trim)[0])
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(32))
bpy.ops.mesh.primitive_plane_add(size=6000)
bpy.context.object.data.materials.append(table[0])
table[1].inputs["Base Color"].default_value = (0.36, 0.34, 0.33, 1)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.95, 0.95, 1.0, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.45


def aim(ob, loc, target):
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


for loc, size, power in (((-350, -350, 420), 200, 2.3e6), ((420, -250, 300), 300, 1.1e6), ((50, 420, 380), 250, 1.6e6)):
    d = bpy.data.lights.new("a", "AREA"); d.size = size; d.energy = power
    ob = bpy.data.objects.new("a", d); sc.collection.objects.link(ob); aim(ob, loc, (0, 0, 50))
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_end = 9000
sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True
sc.render.use_persistent_data = True
pr = bpy.context.preferences.addons["cycles"].preferences
for t in ("OPTIX", "CUDA"):
    try:
        pr.compute_device_type = t; pr.get_devices()
        for d in pr.devices:
            d.use = True
        sc.cycles.device = "GPU"; break
    except TypeError:
        continue
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.resolution_x, sc.render.resolution_y = 1600, 1200      # 4:3
sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 92
OUT.mkdir(parents=True, exist_ok=True)
for name in wanted:
    for (_, shader), (col, metal) in zip((base, trim), COMBOS[name]):
        shader.inputs["Base Color"].default_value = linear(col)
        shader.inputs["Metallic"].default_value = metal
        shader.inputs["Roughness"].default_value = 0.3 if metal else 0.4
    for view in views:
        loc, target, lens = VIEWS[view]
        cam.data.lens = lens; aim(cam, loc, target)
        sc.render.filepath = str(OUT / f"{name}_{view}.jpg")
        bpy.ops.render.render(write_still=True)
    print("done", name, flush=True)
