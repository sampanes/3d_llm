"""
add_legs.py - generate lion-style legs on top of a mocked foot (Blender).

Run inside Blender: Scripting tab -> Text > Open -> this file -> Run Script
(Alt+P). Re-running is safe: it deletes and rebuilds the "Legs_gen"
collection only. Your foot object and anything else are left untouched.

What it builds (all in collection "Legs_gen", placed beside your foot):
  - 4 linked copies of the foot (they share the foot's mesh, so editing the
    original foot updates all four), in a quadruped stance.
  - 2 front legs: mostly straight (slight wrist set-back, elbow behind).
  - 2 back legs: long angled lower leg up to a hock that juts BACK, then the
    shin runs up and FORWARD to the stifle (true knee), then up to the hip.
  Legs are bevelled Bezier curves: Tab into one and move the control points
  to reshape it; radius per point (Alt+S in edit mode) sets thickness.

Scene units: 1 Blender unit = 1 mm (unit scale 0.001, length mm).
Toes point toward -Y, so -Y is "forward" for the animal.
"""

import bpy
from mathutils import Vector

FOOT_NAME = "Cube"          # your foot object
TOTAL_H = 100.0             # foot bottom to top of leg, mm
OFFSET = Vector((60, 0, 0))  # where the generated stance sits (beside the foot)
STANCE_X = 18.0             # half the distance between left and right feet
STANCE_Y = 40.0             # half the distance between front and back feet
LEG_R = 6.8                 # base leg radius (front-to-back), matches ankle
SIDE_SQUASH = 0.91          # side-to-side / front-to-back (oval section)
COLL = "Legs_gen"

# Side profiles: (forward/back offset, height) as fractions of leg length,
# plus a thickness multiplier. +Y = toward the back of the animal. Bones run
# straight between joints; JOINT_ROUND sets how soft each bend is. The first
# and last points leave vertically so the leg sits flat on the ankle and has
# a level top for the body.
FRONT = [
    (0.00, -0.06, 1.00),   # buried in the ankle so it fuses
    (0.035, 0.17, 0.90),   # wrist, set back a touch
    (0.05, 0.68, 1.20),    # elbow, just behind the line
    (-0.01, 1.00, 1.45),   # shoulder / body attach
]
BACK = [
    (0.00, -0.06, 1.00),
    (0.14, 0.34, 1.00),    # hock: juts back
    (-0.04, 0.68, 1.30),   # stifle (knee): forward
    (0.06, 1.00, 1.55),    # hip / body attach
]
JOINT_ROUND = 0.06         # joint handle length, fraction of leg length

foot = bpy.data.objects[FOOT_NAME]
ws = [foot.matrix_world @ v.co for v in foot.data.vertices]
z_bot = min(v.z for v in ws)
z_top = max(v.z for v in ws)
top = [v for v in ws if v.z > z_top - 0.5]
ankle = sum(top, Vector()) / len(top)          # centre of the ankle top
L = (z_bot + TOTAL_H) - z_top                   # leg length above the ankle

# Fresh collection
old = bpy.data.collections.get(COLL)
if old:
    for o in list(old.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(old)
coll = bpy.data.collections.new(COLL)
bpy.context.scene.collection.children.link(coll)


def make_leg(name, profile, base):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = LEG_R
    cu.bevel_resolution = 6
    cu.resolution_u = 16
    cu.use_fill_caps = True
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(profile) - 1)
    pts = [Vector((0, fy * L, fz * L)) for fy, fz, _ in profile]
    up = Vector((0, 0, 1))
    for i, (bp, (_, _, r)) in enumerate(zip(sp.bezier_points, profile)):
        if i in (0, len(pts) - 1):
            t, h = up, 0.1 * L                 # vertical at both ends
        else:
            t = ((pts[i] - pts[i - 1]).normalized()
                 + (pts[i + 1] - pts[i]).normalized()).normalized()
            h = JOINT_ROUND * L
        bp.co = pts[i]
        bp.handle_left_type = bp.handle_right_type = "ALIGNED"
        bp.handle_left = pts[i] - t * h
        bp.handle_right = pts[i] + t * h
        bp.radius = r
    ob = bpy.data.objects.new(name, cu)
    ob.location = base
    ob.scale = (SIDE_SQUASH, 1, 1)
    coll.objects.link(ob)
    return ob


for tag, sy, profile in (("Front", -STANCE_Y, FRONT), ("Back", STANCE_Y, BACK)):
    for side, sx in (("L", -STANCE_X), ("R", STANCE_X)):
        f = bpy.data.objects.new(f"Foot_{tag}_{side}", foot.data)   # linked
        f.matrix_world = foot.matrix_world.copy()
        f.location = foot.location + OFFSET + Vector((sx, sy, 0))
        coll.objects.link(f)
        base = Vector((ankle.x, ankle.y, z_top)) + OFFSET + Vector((sx, sy, 0))
        make_leg(f"Leg_{tag}_{side}", profile, base)

print(f"[OK] legs built: ankle top z={z_top:.2f}, leg length {L:.1f} mm, "
      f"overall height {TOTAL_H:.1f} mm")
