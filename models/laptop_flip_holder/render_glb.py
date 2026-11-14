"""blender -b --python render_glb.py -- IN.glb OUTPREFIX"""
import bpy, sys, mathutils
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=a[0])
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'VERTEX'
sc.display.shading.show_cavity = True; sc.display.shading.show_object_outline = True
sc.render.resolution_x, sc.render.resolution_y = 1000, 760
w = bpy.data.worlds.new("w"); sc.world = w; w.color = (0.22, 0.22, 0.24)
cd = bpy.data.cameras.new("c"); cd.type = 'ORTHO'
cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam
pts = []
for o in sc.objects:
    if o.type == 'MESH' and o.name != "arm_standin":
        pts += [o.matrix_world @ mathutils.Vector(c) for c in o.bound_box]
mn = mathutils.Vector([min(p[i] for p in pts) for i in range(3)]); mx = mathutils.Vector([max(p[i] for p in pts) for i in range(3)])
ctr = (mn + mx) / 2; size = max(mx - mn)
cd.ortho_scale = size * float(a[2]) if len(a) > 2 else size * 1.15; cd.clip_end = size * 20
views = {"iso": (1, -1.2, 0.8), "iso_back": (-1, 1.3, 0.7), "front": (0, -1, 0), "side": (1, 0, 0), "top": (0, 0, 1), "under": (0.6, 0.4, -1)}
for n, d in views.items():
    d = mathutils.Vector(d).normalized(); cam.location = ctr + d * size * 3
    cam.rotation_euler = (0, 0, 0) if n == "top" else (-d).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f"{a[1]}_{n}.png"; bpy.ops.render.render(write_still=True)
print("==== rendered")
