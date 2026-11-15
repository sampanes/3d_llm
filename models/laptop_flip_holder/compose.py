"""Compose the holder in the world frame at a roll angle -> one .glb with colours."""
import json, sys
from pathlib import Path
import numpy as np, trimesh
MD = Path(__file__).resolve().parent
sys.path.insert(0, str(MD))
import layout as L
roll, out, with_laptop = float(sys.argv[1]), sys.argv[2], sys.argv[3] == "1"
tr = {k: np.linalg.inv(np.array(v)) for k, v in json.loads((MD / "output/print_transforms.json").read_text()).items()}
R = L.roll_matrix(roll)
col = {"mount": (235, 235, 230), "rear_cheek": (235, 235, 230), "spine": (240, 240, 236), "lug": (90, 140, 210),
       "arm": (240, 240, 236), "cup": (90, 140, 210), "slider": (170, 170, 175), "bolt": (215, 170, 60), "knob": (215, 170, 60),
       "thumb": (215, 170, 60), "lip": (215, 170, 60), "axle": (215, 170, 60), "lock": (215, 170, 60),
       "laptop": (70, 70, 80)}
sc = trimesh.Scene()
for name, (part, place, moving) in L.instances().items():
    if name == "laptop" and not with_laptop:
        continue
    m = trimesh.load(MD / "output" / f"{part}.stl", force="mesh")
    M = place @ tr[part]
    if moving: M = R @ M
    m.apply_transform(M)
    key = next((k for k in col if name.startswith(k)), "mount")
    m.visual.face_colors = list(col[key]) + [255]
    sc.add_geometry(m, node_name=name)
# the user's arm stand-in (cylinder r17 from behind/below)
arm = trimesh.creation.cylinder(radius=17, height=200, sections=48)
arm.apply_transform(trimesh.transformations.rotation_matrix(1.246, [1, 0, 0]))
arm.apply_translation([0, 102, -26]); arm.visual.face_colors = [50, 50, 55, 255]
sc.add_geometry(arm, node_name="arm_standin")
sc.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))  # Z-up -> glTF Y-up
sc.export(out)
print("==== composed", out)
