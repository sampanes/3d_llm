"""Gear kit test set: full-cycle sweep on a real openGrid board.

Two posts clicked into an official 6x6 Full tile two cells apart (56 mm), the 36T crank gear on
post_85 and the 20T on post_95, a cap screwed down on each. The big gear turns one revolution
(input angle a); the small gear turns -a * Z_BIG / Z_SMALL. The 608 bearings are not modelled.
"""
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
P = json.loads((HERE / "params.json").read_text(encoding="ascii"))
OUT = HERE / "output"

PARTS = {
    "board": OUT / "ref_board.stl",   # cropped official tile, written by model.py
    "post_a": OUT / "post_85.stl",
    "post_b": OUT / "post_95.stl",
    "gear_big": OUT / "gear_big.stl",
    "gear_small": OUT / "gear_small.stl",
    "cap_a": OUT / "cap_08.stl",
    "cap_b": OUT / "cap_08.stl",
}
PAIRS = [
    ("gear_big", "gear_small", 0.0),   # meshing teeth
    ("gear_big", "board", 1.0),
    ("gear_small", "board", 1.0),
    ("gear_big", "post_a", 0.5),
    ("gear_big", "post_b", 0.5),
    ("gear_small", "post_a", 0.5),
    ("gear_small", "post_b", 0.5),
    ("gear_big", "cap_a", 0.5),
    ("gear_big", "cap_b", 0.5),
    ("gear_small", "cap_a", 0.5),
    ("gear_small", "cap_b", 0.5),
]
STEPS = 37   # 9.73 deg apart: walks through the 10 deg tooth pitch of the big gear

SEP = P["MOD"] * (P["Z_BIG"] + P["Z_SMALL"]) / 2
SH = P["SNAP_T"] + P["FLANGE_T"] + P["GEAR_GAP"]
BRG_FRONT = SH + P["BRG_W"]


def _t(x, y, z):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


def _rz(a):
    m = np.eye(4)
    m[:2, :2] = [[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]
    return m


_CAP_FLIP = np.diag([1.0, -1.0, -1.0, 1.0])   # cap print pose -> local; its own inverse
_CAP_FLIP[2, 3] = P["CAP_H"]


def pose(angle_rad):
    small = -angle_rad * P["Z_BIG"] / P["Z_SMALL"]
    return {
        "board": np.eye(4),   # model.py already shifted a cell centre onto the origin
        "post_a": np.eye(4),
        "post_b": _t(SEP, 0, 0),
        "gear_big": _t(0, 0, SH) @ _rz(angle_rad),
        "gear_small": _t(SEP, 0, SH) @ _rz(small),
        "cap_a": _t(0, 0, BRG_FRONT) @ _CAP_FLIP,
        "cap_b": _t(SEP, 0, BRG_FRONT) @ _CAP_FLIP,
    }
