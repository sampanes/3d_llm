"""
Tactical style build + checks (called from model.py when params STYLE == "tactical").

  - renders every part (world frame for the checks, print frame for output/),
  - the tooth discs mesh at each tilt and clash half a tooth off,
  - nothing on the cradle side touches the base, arm, fin disc or deck studs, swept every
    SWEEP_STEP degrees between the end tilts (the cradle passes every angle while adjusting),
  - the arm's tenon clears the mortise, the studs clear their holes,
  - bolt stack as before,
  - tip-over: the CoG of phone + cradle + base stays inside the foot at every tilt.
"""
import math
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import trimesh

PRINT = ["t_base", "t_base_inlay", "t_arm", "t_arm_inlay", "m_spine", "m_shoe", "disc", "t_knob", "t_knob_inlay",
         "t_stud", "m_pad", "m_coupon_slot", "m_coupon_tabs"]
SHARE_MATRIX = {"t_base_inlay": "t_base", "t_arm_inlay": "t_arm", "t_knob_inlay": "t_knob"}  # colour pairs
FIXED = ["t_base_w", "t_arm_w", "t_arm_inlay_w", "fin_disc_asm", "t_base_studs_w"]
MOVING = ["m_spine_w", "m_shoe_w", "hub_disc_asm", "t_knob_asm", "phone_dummy", "t_cradle_studs_w", "m_pads_w"]
OTHER = ["t_inlay_w", "bolt_asm", "t_knob_inlay_asm", "m_coupon_tab_lo", "m_coupon_tab_hi",
         "m_shoe_lift_w", "m_shoe_up_w", "m_shoe_mid_w", "m_shoe_low_w"]   # shoe on its way in
SWEEP_STEP = 4.0
FILL = {"t_base_w": 0.55, "t_arm_w": 0.6, "m_spine_w": 0.7, "m_shoe_w": 0.8}   # printed mass / solid mass


def run(P, render, OUT, GEN, rot_about_axis, overlap):
    import topo
    topo.write(P, GEN / "topo.scad")
    with ThreadPoolExecutor(max_workers=6) as ex:
        gen = dict(ex.map(render, PRINT + FIXED + MOVING + OTHER))
    m = {k: trimesh.load(v, force="mesh") for k, v in gen.items()}

    mats = {}
    for name in PRINT:
        lo, hi = m[SHARE_MATRIX.get(name, name)].bounds
        M = np.eye(4)
        M[:3, 3] = [-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]]
        mats[name] = M
    with ThreadPoolExecutor(max_workers=6) as ex:
        list(ex.map(lambda n: render(n, mats[n]), PRINT))

    problems = []
    for name in PRINT:
        mm = trimesh.load(OUT / f"{name}.stl", force="mesh")
        e = mm.extents
        wt = "watertight" if mm.is_watertight else "NOT WATERTIGHT"
        print(f"  {name:13s} {e[0]:6.1f} x {e[1]:6.1f} x {e[2]:6.1f} mm  {mm.volume / 1000:6.1f} cm3  {wt}")
        if not mm.is_watertight:
            problems.append(f"{name} not watertight")
        if max(e[0], e[1]) > 250:
            problems.append(f"{name} does not fit the bed")

    # ---- static fits ----
    for a, b, what in (("t_arm_w", "t_base_w", "arm tenon in mortise"),
                       ("t_inlay_w", "t_base_w", "deck inlay vs base"),
                       ("t_arm_inlay_w", "t_arm_w", "arm inlays vs arm"),
                       ("t_knob_inlay_asm", "t_knob_asm", "knob fill vs knob"),
                       ("t_base_studs_w", "t_base_w", "deck studs in holes"),
                       ("t_cradle_studs_w", "m_spine_w", "cradle studs in holes"),
                       ("m_pads_w", "m_shoe_w", "grip pads in pockets"),
                       ("m_shoe_w", "m_spine_w", "shoe tab in spine slot"),
                       ("phone_dummy", "m_shoe_w", "phone in shoe"),
                       ("phone_dummy", "m_spine_w", "phone on spine"),
                       ("m_shoe_w", "t_cradle_studs_w", "shoe hooks vs studs"),
                       ("m_shoe_lift_w", "m_spine_w", "shoe in, lifted + forward vs spine"),
                       ("m_shoe_lift_w", "t_cradle_studs_w", "shoe in, lifted + forward vs studs"),
                       ("m_shoe_up_w", "m_spine_w", "shoe in, lifted vs spine"),
                       ("m_shoe_up_w", "t_cradle_studs_w", "shoe in, lifted vs studs"),
                       ("m_shoe_mid_w", "m_spine_w", "shoe in, half down vs spine"),
                       ("m_shoe_mid_w", "t_cradle_studs_w", "shoe in, half down vs studs"),
                       ("m_shoe_low_w", "m_spine_w", "shoe in, 4/5 down vs spine"),
                       ("m_shoe_low_w", "t_cradle_studs_w", "shoe in, 4/5 down vs studs"),
                       ("m_coupon_tab_lo", "m_coupon_slot", "coupon tightest tab"),
                       ("m_coupon_tab_hi", "m_coupon_slot", "coupon loosest tab"),
                       ("fin_disc_asm", "t_arm_w", "fin disc in pocket"),
                       ("hub_disc_asm", "m_spine_w", "hub disc in pocket")):
        v = overlap(m[a], m[b])
        flag = "[OK]" if v < 0.05 else "[X]"
        print(f"  fit {what:22s} overlap {v:.3f} mm3 {flag}")
        if flag == "[X]":
            problems.append(f"{what}: overlap {v:.2f}")

    # ---- bolt stack (unchanged mechanics) ----
    under_head = (P["FIN_FLOOR"] + P["DISC_POCKET"] + 2 * P["DISC_PROUD"] + P["DISC_POCKET"] + P["HUB_FLOOR"])
    nut_top = P["KNOB_Q20_FLOOR"] + P["nut_h"]
    well = P["KNOB_Q20_TIP_STRAIGHT_Z"]
    for L in P["bolt_lengths_mm"]:
        tip = L - under_head
        ok = nut_top + 1.0 <= tip <= well - 1.0
        print(f"  bolt {L:5.2f}: tip {tip:.2f} in the knob (nut top {nut_top:.1f}, well {well:.1f}) "
              f"{'[OK]' if ok else '[X]'}")
        if not ok:
            problems.append(f"bolt {L} does not fit the stack")

    # ---- teeth at the detents ----
    step = 360.0 / P["HIRTH_N"]
    fin = m["fin_disc_asm"]
    for tilt in P["tilts"]:
        mesh_v = overlap(fin, m["hub_disc_asm"].copy().apply_transform(rot_about_axis(tilt)))
        clash_v = overlap(fin, m["hub_disc_asm"].copy().apply_transform(rot_about_axis(tilt + step / 2)))
        ok = mesh_v < 0.5 and clash_v > 5
        if not ok:
            problems.append(f"tilt {tilt}: teeth mesh {mesh_v:.2f} clash {clash_v:.1f}")
    print(f"  teeth mesh at {P['tilts'][0]}..{P['tilts'][-1]} every {step:.0f}: "
          f"{'[OK]' if not any('teeth' in p for p in problems) else '[X]'}")

    # ---- collision sweep ----
    t0, t1 = min(P["tilts"]), max(P["tilts"])
    worst = {}
    for tilt in np.arange(t0, t1 + 1e-6, SWEEP_STEP):
        R = rot_about_axis(tilt)
        for k in MOVING:
            mv = m[k].copy().apply_transform(R)
            for s in FIXED:
                if k == "hub_disc_asm" and s == "fin_disc_asm":
                    continue
                v = overlap(mv, m[s])
                if v > 0.05:
                    worst.setdefault(f"{k}/{s}", []).append((round(float(tilt)), round(v, 1)))
    if worst:
        for pair, hits in worst.items():
            print(f"  [X] sweep {pair}: {hits}")
            problems.append(f"sweep {pair} hits at {[h[0] for h in hits]}")
    else:
        print(f"  sweep {t0}..{t1} every {SWEEP_STEP:.0f} deg: no contact [OK]")

    # ---- tip-over ----
    rho = P["pla_g_cm3"] / 1000.0
    mass = {k: m[k].volume * rho * FILL[k] for k in FILL}
    yc = P["AY"] - P["D_AX"]
    zl = P["AZ"] - P["S_AX"]
    phone_c = np.array([0.0, yc - P["PH_T"] / 2, zl + P["PH_COG"]])
    w2 = P["T_BASE_W"] / 2 - 1
    y0, y1, c = P["T_BASE_Y0"] + 1, P["T_BASE_Y1"] - 1, P["T_BASE_C"]
    foot = np.array([[-w2 + c, y0], [w2 - c, y0], [w2, y0 + c], [w2, y1 - c], [w2 - c, y1],
                     [-w2 + c, y1], [-w2, y1 - c], [-w2, y0 + c]])
    print(f"  masses (est.): base {mass['t_base_w']:.0f} g, arm {mass['t_arm_w']:.0f} g, "
          f"spine {mass['m_spine_w']:.0f} g, shoe {mass['m_shoe_w']:.0f} g, phone {P['phone_mass_g']:.0f} g")
    for tilt in (t0, 90, t1):
        R = rot_about_axis(tilt)
        pc = (R @ np.append(phone_c, 1))[:3]
        cc = (R @ np.append(m["m_spine_w"].center_mass, 1))[:3]
        sc = (R @ np.append(m["m_shoe_w"].center_mass, 1))[:3]
        tot = (P["phone_mass_g"] * pc + mass["m_spine_w"] * cc + mass["m_shoe_w"] * sc + mass["t_base_w"] * m["t_base_w"].center_mass
               + mass["t_arm_w"] * m["t_arm_w"].center_mass) / (P["phone_mass_g"] + sum(mass.values()))
        margin = _inside_margin(foot, tot[:2])
        flag = "[OK]" if margin > 8 else "[X]"
        print(f"  tilt {tilt:5.1f}: CoG y {tot[1]:6.1f} z {tot[2]:5.1f}, {margin:5.1f} mm inside the foot edge {flag}")
        if flag == "[X]":
            problems.append(f"tilt {tilt}: CoG only {margin:.1f} mm inside the foot")

    if problems:
        for p in problems:
            print("  [X] " + p, file=sys.stderr)
        sys.exit(1)
    print("  [OK] all tactical checks passed")


def _inside_margin(poly, pt):
    """Signed distance from pt to the edges of a convex CCW polygon (positive inside)."""
    d = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        e = b - a
        n = np.array([-e[1], e[0]]) / np.linalg.norm(e)
        d.append(float(np.dot(pt - a, n)))
    return min(d)
