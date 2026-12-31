"""Gear corner v0 full-cycle sweep. bevel_v turns about the world z axis by angle a; the 1:1
miter bevel_h (and the glued crank) turn about the horizontal axle (y=0, z=H_AXIS) by +a.
Plate, gantry and cap are fixed. The 608 bearings and the bolts are not modelled."""
import json
from pathlib import Path

import numpy as np

# pairs are plain (a, b, min_clearance_mm) tuples so the file also runs under -m scripts.assembly_check

HERE = Path(__file__).resolve().parent
P = json.loads((HERE / "params.json").read_text(encoding="ascii"))

OUT = HERE / "output"
PARTS = {
    "plate": OUT / "plate.stl",
    "bevel_v": OUT / "bevel_v.stl",
    "bevel_h": OUT / "bevel_h.stl",
    "gantry": OUT / "gantry.stl",
    "cap": OUT / "cap.stl",
    "crank": OUT / "crank.stl",
}
PAIRS = [
    ("bevel_v", "bevel_h", 0.0),   # meshing teeth
    ("bevel_v", "plate", 0.5),
    ("bevel_v", "gantry", 0.5),
    ("bevel_h", "gantry", 0.5),
    ("bevel_h", "plate", 0.5),
    ("bevel_h", "cap", 0.5),
    ("crank", "cap", 0.5),
    ("crank", "plate", 0.5),
    ("crank", "gantry", 0.5),
    ("crank", "bevel_v", 0.5),
]
STEPS = 37   # 9.73 deg apart: not a multiple of the 12.86 deg tooth pitch

H = P["H_AXIS"]
B_BACK_X = P["B_BACK_X"]
NUT_TIP_X = B_BACK_X + P["CAP_FLOOR"] + P["NUT_H"]
H_TIP_X = P["ARM_END_X"] - P["HEAD_WALL"] + P["BOLT_H"]
CAP_END = max(NUT_TIP_X, H_TIP_X) + 1.1
ARM_TOP = H + P["ARM_H"] / 2


def _t(x, y, z):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


def _rz(a):
    m = np.eye(4)
    m[:2, :2] = [[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]
    return m


def _rx(a):
    m = np.eye(4)
    m[1:3, 1:3] = [[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]
    return m


# R: local x -> world +z, local y -> world y, local z -> world -x (print pose -> horizontal axle)
_R = np.array([[0, 0, -1, 0], [0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 1]], dtype=float)

# gantry is printed upside down: world = flip about x, then up ARM_TOP (self-inverse)
_FLIP = np.diag([1.0, -1.0, -1.0, 1.0])
_FLIP[2, 3] = ARM_TOP


def pose(angle_rad):
    b = _t(0, 0, H) @ _rx(angle_rad) @ _t(B_BACK_X, 0, 0) @ _R
    return {
        "plate": _t(0, 0, -P["PLATE_T"]),
        "bevel_v": _t(0, 0, P["A_BACK_Z"]) @ _rz(angle_rad),
        "bevel_h": b,
        "gantry": _FLIP,
        "cap": _t(CAP_END, 0, H) @ _R,
        "crank": b @ _t(P["CRANK_R"], 0, -P["CRANK_L"]),
    }
