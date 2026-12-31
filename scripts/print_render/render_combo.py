"""Render printed parts in filament colours with layer lines (headless Blender, EEVEE).

Lightweight on purpose: one Principled BSDF per filament with a procedural layer-line bump
along the part's own Z (the STLs must be in print orientation, Z = build direction), no
slicing, no G-code. Good for "which colour combo looks best", not for print-defect realism.

Usage:
  blender -b --factory-startup --python render_combo.py -- CONFIG.json OUT_DIR

CONFIG.json:
  {
    "parts_dir": "D:/path/to/parts",            # searched recursively for *.stl
    "layer_height": 0.2,
    "filaments": {"black": {"color": "#141414", "roughness": 0.55}, ...},
    "roles": {"body": ["receiver_upper*", "housing_block*"], "grip": [...], ...},
    "default_role": "small",                     # role for parts no pattern matches
    "hide": ["pin_*", "spring_*"],               # optional: leave these out
    "combos": {"black_gold": {"body": "black", "grip": "black", "small": "gold"}, ...},
    "resolution": [1600, 1000]
  }
Writes OUT_DIR/<combo>.png for every combo.
"""
import bpy, fnmatch, json, math, os, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
cfg = json.load(open(argv[0]))
out_dir = argv[1]
os.makedirs(out_dir, exist_ok=True)
LH = float(cfg.get("layer_height", 0.2))


def hex_rgb(h):
    h = h.lstrip("#")
    srgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb] + [1.0]


def material(name, spec):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgb(spec["color"])
    bsdf.inputs["Roughness"].default_value = spec.get("roughness", 0.4)
    if "metallic" in spec:
        bsdf.inputs["Metallic"].default_value = spec["metallic"]
    if spec.get("subsurface"):
        bsdf.inputs["Subsurface Weight"].default_value = spec["subsurface"]
        bsdf.inputs["Subsurface Radius"].default_value = (0.5, 0.5, 0.5)
    # layer lines: |sin(pi * z / LH)| along the object's own Z, as a bump
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = math.pi / LH
    sin = nt.nodes.new("ShaderNodeMath"); sin.operation = "SINE"
    ab = nt.nodes.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"
    pw.inputs[1].default_value = 0.5           # rounder bead profile than a plain sine
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = spec.get("lines", 0.35)
    bump.inputs["Distance"].default_value = 0.04
    L = nt.links
    L.new(tc.outputs["Object"], sep.inputs[0])
    L.new(sep.outputs["Z"], mul.inputs[0])
    L.new(mul.outputs[0], sin.inputs[0])
    L.new(sin.outputs[0], ab.inputs[0])
    L.new(ab.outputs[0], pw.inputs[0])
    L.new(pw.outputs[0], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


# --- scene
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.scale_length = 0.001          # 1 unit = 1 mm
eng = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in
      bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
sc.render.engine = eng
sc.render.resolution_x, sc.render.resolution_y = cfg.get("resolution", [1600, 1000])
sc.render.film_transparent = False
sc.view_settings.view_transform = "AgX" if "AgX" in [v.identifier for v in
    sc.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
try:
    sc.eevee.use_raytracing = True
    sc.eevee.taa_render_samples = 64
except AttributeError:
    pass

# --- parts: import, then shelf-pack in print orientation
paths = []
for root, _, files in os.walk(cfg["parts_dir"]):
    paths += [os.path.join(root, f) for f in files if f.lower().endswith(".stl")]
hide = cfg.get("hide", [])
paths = [p for p in paths if not any(fnmatch.fnmatch(os.path.basename(p), h) for h in hide)]


def role_of(name):
    for role, pats in cfg["roles"].items():
        if any(fnmatch.fnmatch(name, p) for p in pats):
            return role
    return cfg.get("default_role", "small")


objs = []
for p in sorted(paths):
    bpy.ops.wm.stl_import(filepath=p)
    o = bpy.context.selected_objects[0]
    o.name = os.path.basename(p)[:-4]
    # origin at the footprint centre, sitting on z=0
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
    hi = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
    o.data.transform(__import__("mathutils").Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))))
    o.location = (0, 0, 0)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(35)) if hasattr(bpy.ops.object, "shade_auto_smooth") else None
    objs.append((o, hi - lo, role_of(o.name)))

objs.sort(key=lambda t: -t[1].x * t[1].y)
gap, row_w = 8.0, cfg.get("row_width", 260.0)
x = y = row_h = 0.0
for o, size, _ in objs:
    if x + size.x > row_w and x > 0:
        x, y, row_h = 0.0, y - row_h - gap, 0.0
    o.location = (x + size.x / 2, y - size.y / 2, 0)
    x += size.x + gap
    row_h = max(row_h, size.y)
xs = [o.location.x for o, _, _ in objs]; ys = [o.location.y for o, _, _ in objs]
cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
for o, _, _ in objs:
    o.location.x -= cx; o.location.y -= cy
span = max(max(xs) - min(xs), max(ys) - min(ys)) + 60

# --- floor, lights, camera
bpy.ops.mesh.primitive_plane_add(size=span * 6, location=(0, 0, 0))
floor = bpy.context.object
fm = bpy.data.materials.new("floor"); fm.use_nodes = True
fb = fm.node_tree.nodes["Principled BSDF"]
fb.inputs["Base Color"].default_value = hex_rgb(cfg.get("floor", "#8a8784"))
fb.inputs["Roughness"].default_value = 0.8
floor.data.materials.append(fm)

world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.6, 0.62, 0.65, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35
for loc, energy, size in (((-span, -span, span * 1.2), 6e6, span), ((span, span * 0.5, span), 2.5e6, span * 0.8)):
    bpy.ops.object.light_add(type="AREA", location=loc)
    lt = bpy.context.object
    lt.data.energy, lt.data.size = energy * (span / 300) ** 2, size
    lt.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

bpy.ops.object.camera_add(location=(0, -span * 1.15, span * 1.35))
cam = bpy.context.object
cam.data.lens = 50
cam.data.clip_end = span * 20
cam.rotation_euler = (Vector((0, 0, 0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam

# --- one render per combo
mats = {k: material(k, v) for k, v in cfg["filaments"].items()}
for combo, assign in cfg["combos"].items():
    for o, _, role in objs:
        fil = assign.get(role, assign.get("*"))
        o.data.materials.clear()
        o.data.materials.append(mats[fil])
    sc.render.filepath = os.path.join(out_dir, combo + ".png")
    bpy.ops.render.render(write_still=True)
    print(f"[OK] {combo} -> {sc.render.filepath}")
