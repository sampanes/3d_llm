"""Shared layout for model.py and assembly.py: derived positions (mirrors holder.scad),
the part list with print orientations, and the world placement of every instance."""
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
P = json.loads((HERE / "params.json").read_text(encoding="utf-8"))

# ---- derived (keep in step with holder.scad) ----
R_BRG1 = P["R_BRG0"] + P["BRG_W"]
R_CHEEK0 = R_BRG1 + P["BRG_PROUD"]
R_CHEEK1 = R_CHEEK0 + P["R_CHEEK_T"]
F_LUG0 = P["F_BRG0"] + P["BRG_PROUD"]
F_LUG1 = F_LUG0 + P["LUG_T"]
R_LUG1 = R_CHEEK0 - 0.2
R_LUG0 = R_LUG1 - P["LUG_T"]
F_SCREW_Y = (F_LUG1 + P["F_FLANGE_Y1"]) / 2
R_SCREW_Y = (P["R_FLANGE_Y0"] + R_LUG0) / 2
ZR = P["Z_ROLL"]
T0 = math.radians(P["LOCK_THETA0"])
BOSS = (P["LOCK_RS"] * math.cos(T0), ZR + P["LOCK_RS"] * math.sin(T0))
SB = ZR + P["SPINE_ABOVE_AXIS"]
ST = SB + P["SPINE_H"]
ARM_Z0 = SB - P["ARM_DROP"]             # arms hang below the spine: thicker toothed hinge
ARM_TOP = ARM_Z0 + P["SPINE_H"]
PAD_TOP = ARM_TOP + P["SHELF_T"]
HZ_STEP = 360.0 / P["HIRTH_N"]
HZ_S = 2 * math.sin(math.radians(HZ_STEP / 4)) * math.tan(math.radians(P["HIRTH_FLANK"]))
# how far the arm must drop (knob backed off) before it can turn: the engaged tooth height + 0.3
HZ_LIFT = (1 - 2 * P["HIRTH_TRUNC"]) * HZ_S * P["HIRTH_R"] - P["HIRTH_GAP"] + 0.3
XE = P["LAPTOP_W"] / 2
YF = P["HINGE_Y"]
YB = YF + P["LAPTOP_D"]
KNOB_Q20_H = P["KNOB_Q20_H"]


def T(x=0.0, y=0.0, z=0.0):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


def Rx(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    m = np.eye(4)
    m[1:3, 1:3] = [[c, -s], [s, c]]
    return m


def Ry(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    m = np.eye(4)
    m[0, 0], m[0, 2], m[2, 0], m[2, 2] = c, s, -s, c
    return m


def Rz(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    m = np.eye(4)
    m[:2, :2] = [[c, -s], [s, c]]
    return m


# part -> (rotation into print orientation, how many to print, note)
PRINT = {
    "mount":        (Rx(90),  1, "front face down (as the original block); tree supports for the channel lips"),
    "rear_cheek":   (Rx(90),  1, "flat, front face down"),
    "lug_front":    (Rx(90),  1, "bearing face down; nut collars print horizontally with point-up hex roofs"),
    "lug_rear":     (Rx(-90), 1, "bearing face down; nut collars print horizontally with point-up hex roofs"),
    "spine":        (Rx(180), 1, "upside down (top face on the bed); diamond windows need no support"),
    "spine_hex_coupon": (Rx(180), 1, "pocket openings on the same bed face as the spine; test before reprinting spine"),
    "arm":          (np.eye(4), 4, "flat, knuckle on the bed; knuckle teeth face up"),
    "hinge_coupon_knuckle": (np.eye(4), 1, "flat like the arm; test the teeth before reprinting"),
    "hinge_coupon_ear": (Rx(180), 1, "upside down like the spine; ear teeth face up"),
    "rack_coupon_arm": (np.eye(4), 1, "flat like the arm; ridges face up; test the slider rack"),
    "rack_coupon_cup": (np.eye(4), 1, "base down like the retainers; grooves on the bed side"),
    "cup_front_r":  (np.eye(4), 1, "base down; front adjustment fin; no supports"),
    "cup_front_l":  (np.eye(4), 1, "base down; front adjustment fin; no supports"),
    "cup_back_r":   (np.eye(4), 1, "base down; rear scoop; tree supports below the upper lip"),
    "cup_back_l":   (np.eye(4), 1, "base down; rear scoop; tree supports below the upper lip"),
    "knob_q20":     (Rx(180), 8, "bearing face down; pause after layer 50 at Z=10.0 and insert 1/4-20 nuts"),
    "knob_wing":    (np.eye(4), 1, "rim down, wings up; no supports; loose wing key for any 26 mm knob"),
    "axle_bolt":    (Rx(180), 1, "knob down; 4 x 25.15 pin core"),
    "lock_bolt":    (Rx(180), 1, "knob down; 4 x 25.15 pin core"),
    "thumbscrew":   (Rx(180), 2, "knob down; 4 x 30.15 pin core"),
    "lip_nut":      (np.eye(4), 2, "flat"),
}
REFERENCE = {
    "laptop_dummy": np.eye(4),
    "armhead_dummy": np.eye(4),
    "lug_nut_dummy": np.eye(4),
    "slider_head_dummy": np.eye(4),
}   # not printed; only for the clearance sweep


def cup_bolts():
    """World XY of the four cup bolts, keyed by corner."""
    fb, bb = P["F_BOLT"], P["B_BOLT"]
    return {
        "fr": (XE + fb[0], YF + fb[1]), "fl": (-XE - fb[0], YF + fb[1]),
        "br": (XE + bb[0], YB + bb[1]), "bl": (-XE - bb[0], YB + bb[1]),
    }


def pivots():
    pf, pb = P["PX_F"], P["PX_B"]
    return {"fr": (pf, P["PY_F"]), "fl": (-pf, P["PY_F"]), "br": (pb, P["PY_B"]), "bl": (-pb, P["PY_B"])}


def arm_geometry():
    """corner -> (angle_deg, radius from pivot to the cup bolt)."""
    out = {}
    cb, pv = cup_bolts(), pivots()
    for k in cb:
        dx, dy = cb[k][0] - pv[k][0], cb[k][1] - pv[k][1]
        out[k] = (math.degrees(math.atan2(dy, dx)), math.hypot(dx, dy))
    return out


def instances():
    """name -> (part, world placement of the generated geometry, moves_with_roll)."""
    inst = {
        "mount": ("mount", np.eye(4), False),
        "rear_cheek": ("rear_cheek", np.eye(4), False),
        "axle_bolt": ("axle_bolt", T(0, P["R_BRG0"] + 0.3, ZR) @ Rx(-90), False),
        "lug_front": ("lug_front", np.eye(4), True),
        "lug_rear": ("lug_rear", np.eye(4), True),
        "spine": ("spine", np.eye(4), True),
        "lock_bolt": ("lock_bolt", T(BOSS[0], R_LUG0 + 0.2, BOSS[1]) @ Rx(-90), True),
        "laptop": ("laptop_dummy", np.eye(4), True),
        "armhead": ("armhead_dummy", np.eye(4), False),
    }
    nut_z = SB - P["FLANGE_T"] - P["LUG_NUT_HARDWARE_H"]
    for row, y in (("front", F_SCREW_Y), ("rear", R_SCREW_Y)):
        for side, x in (("left", -8), ("right", 8)):
            inst[f"lug_nut_{row}_{side}"] = ("lug_nut_dummy", T(x, y, nut_z), True)
    geo, pv, cb = arm_geometry(), pivots(), cup_bolts()
    for k in ("fr", "fl", "br", "bl"):
        ang, _ = geo[k]
        inst[f"arm_{k}"] = ("arm", T(pv[k][0], pv[k][1], ARM_Z0) @ Rz(ang), True)
        inst[f"knob_hinge_{k}"] = ("knob_q20", T(pv[k][0], pv[k][1], ARM_Z0 - KNOB_Q20_H), True)
        # The captive-nut knob is the only rotating member.  The measured bolt
        # head is captured in the retainer above the arm and checked against the
        # laptop as a separate real-size hardware envelope.
        inst[f"knob_cup_{k}"] = ("knob_q20", T(cb[k][0], cb[k][1], ARM_Z0 - KNOB_Q20_H), True)
        side = "r" if k[1] == "r" else "l"
        cy = YF if k[0] == "f" else YB
        cx = XE if side == "r" else -XE
        inst[f"cup_{k}"] = (f"cup_{'front' if k[0] == 'f' else 'back'}_{side}", T(cx, cy, ARM_TOP), True)
        inst[f"slider_head_{k}"] = (
            "slider_head_dummy",
            T(cb[k][0], cb[k][1], ARM_TOP + P["SLIDER_FLOOR"]),
            True,
        )
    ls = P["LIP_SCREW"]
    for side, sx in (("r", 1), ("l", -1)):
        x, y = sx * (XE + ls[0]), YB + ls[1]
        inst[f"thumbscrew_{side}"] = ("thumbscrew", T(x, y, PAD_TOP + P["TB_PLACEHOLDER"] + 0.1), True)
        # turned 30 deg: the printed nut has flats on X, the pocket has corners on X
        inst[f"lip_nut_{side}"] = ("lip_nut", T(x, y, PAD_TOP + P["LIP_GAP"]) @ Rz(30), True)
    return inst


def roll_matrix(deg):
    """Rotation about the roll axis (along Y through x 0, z Z_ROLL)."""
    return T(0, 0, ZR) @ Ry(deg) @ T(0, 0, -ZR)
