"""Gear bar v1 full-cycle sweep: the big gear turns one full revolution (input angle a), the
small gear turns -a * Z_BIG / Z_SMALL. Frame and knobs are fixed. The 608 bearings are not
modelled; the pairs below check every printed part against the parts that move."""
import json
from pathlib import Path

import numpy as np

# pairs are plain (a, b, min_clearance_mm) tuples so the file also runs under -m scripts.assembly_check

HERE = Path(__file__).resolve().parent
P = json.loads((HERE / "params.json").read_text(encoding="ascii"))

OUT = HERE / "output"
PARTS = {
    "frame": OUT / "frame.stl",
    "gear_big": OUT / "gear_big.stl",
    "gear_small": OUT / "gear_small.stl",
    "knob_big": OUT / "knob.stl",
    "knob_small": OUT / "knob.stl",
}
PAIRS = [
    ("gear_big", "gear_small", 0.0),   # meshing teeth
    ("gear_big", "frame", 0.5),
    ("gear_small", "frame", 0.5),
    ("gear_big", "knob_big", 0.5),
    ("gear_small", "knob_small", 0.5),
    ("gear_big", "knob_small", 0.5),
    ("gear_small", "knob_big", 0.5),
]
STEPS = 37   # 9.73 deg apart: not a multiple of the 10 deg tooth pitch, so the samples walk through the mesh phase

SEP = P["MOD"] * (P["Z_BIG"] + P["Z_SMALL"]) / 2
GEAR_Z0 = P["FRAME_T"] + P["BOSS_H"] - P["LEDGE_T"]
GEAR_TOP = GEAR_Z0 + P["GEAR_T"]
KNOB_H = (P["NUT_POCKET"] - P["NUT_H"] + P["BOLT_LEN"]) - GEAR_TOP + P["HEAD_POCKET"]


def _t(x, y, z):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


def _rz(a):
    m = np.eye(4)
    m[:2, :2] = [[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]
    return m


# knob print pose = translate(0,0,KNOB_H) * rotX(180); it is its own inverse
_KNOB_FLIP = np.diag([1.0, -1.0, -1.0, 1.0])
_KNOB_FLIP[2, 3] = KNOB_H


def pose(angle_rad):
    small = -angle_rad * P["Z_BIG"] / P["Z_SMALL"]
    return {
        "frame": np.eye(4),
        "gear_big": _t(0, 0, GEAR_Z0) @ _rz(angle_rad),
        "gear_small": _t(SEP, 0, GEAR_Z0) @ _rz(small),
        "knob_big": _t(0, 0, GEAR_TOP) @ _KNOB_FLIP,
        "knob_small": _t(SEP, 0, GEAR_TOP) @ _KNOB_FLIP,
    }
