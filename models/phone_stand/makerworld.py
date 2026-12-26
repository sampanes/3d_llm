"""
Write the shoe as ONE OpenSCAD file for MakerWorld's Parametric Model Maker (its customizer
takes a single .scad and only the libraries it ships, so no local includes).

The shoe is the only part sized to the phone; everything else in the kit is the same for every
phone and is shared as ordinary print files.  This script does not copy code by hand: it reads
stand.scad + tactical.scad, keeps only the top-level items the shoe and the pads need (by
following the names they use), puts the phone numbers at the top as customizer parameters and
the rest of params.json under [Hidden].  Then it renders the file and checks that it makes
exactly the shoe the full model makes (same STL as output/m_shoe.stl, print frame).

Run (from the repo root, after a build):
    .venv\\Scripts\\python models\\phone_stand\\makerworld.py
Output: models/phone_stand/makerworld/phone_shoe_maker.scad
"""
import json
import re
import sys
from pathlib import Path

MODEL_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = MODEL_DIR.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import trimesh  # noqa: E402

from scripts.openscad_runner import OpenSCADRunner  # noqa: E402

OUT_DIR = MODEL_DIR / "makerworld"
OUT = OUT_DIR / "phone_shoe_maker.scad"
ROOTS = ["m_shoe_w", "m_pad", "FLOOR_T", "PH_LIP"]
FIT_ABOVE_LIP = 6          # fit-test plate: rail stub left above the lips (mm)

# customizer name, params.json key, range / step, description (shown by the customizer).
# The range ends are the t_* phones in params PHONES: each corner was built and passed every
# check (fits, the shoe going on, the tilt sweep), so keep the ranges and those in step.
CUSTOM = [
    ("Your phone (measure WITH its case)", [
        ("phone_width", "PH_W", "[55:0.05:100]", "Width, side to side (mm)"),
        ("phone_thickness", "PH_T", "[7:0.05:17.5]", "Thickness, front to back (mm)"),
        ("screen_lip", "PH_LIP", "[2:0.05:8]", "From the case's side edge in to the screen (mm): the shoe's front lips stop here"),
        ("corner_radius", "PH_R", "[1:0.1:9]", "Rounding of the case's edges seen from the end (mm)"),
        ("rail_height", "M_RAIL_H", "[30:1:90]", "Side rails, from the phone's bottom edge up (mm); keep them under the lowest side button"),
    ]),
    ("Fit", [
        ("phone_clearance", "CH_CLR", "[0.3:0.05:1]", "Gap around the phone (mm)"),
        ("dovetail_clearance", "M_DT_CLR", "[0:0.01:0.2]", "Shoe-to-spine dovetail gap (mm); 0.05 slides in with no wiggle on a P1S, raise it if yours is tight"),
        # a dropdown, not a checkbox: MakerWorld's customizer turned the checkbox off after the
        # first change to any other value and never back on (2026-12-23)
        ("top_hooks", "M_HOOK", "[1:Yes, 0:No]", "Hooks behind the spine's top studs, so the shoe's top cannot pull forward"),
    ]),
]
COLOURS = [("shoe_colour", "#6F5034", "Shoe"), ("pad_colour", "#000000", "Grip pads")]

TOKEN = re.compile(r"\$?[A-Za-z_][A-Za-z0-9_]*")
HEAD = re.compile(r"^(?:module|function)\s+(\w+)|^(\$?\w+)\s*=")


def items(path):
    """Top-level items of a .scad file: (name or None, text).  An item starts at a line in
    column 0 and runs until the next column-0 line that is not a closing brace."""
    out, cur = [], []
    for line in path.read_text().splitlines():
        if line and not line[0].isspace() and not line.startswith("}"):
            if cur:
                out.append(cur)
            cur = [line]
        else:
            cur.append(line)
    if cur:
        out.append(cur)
    res = []
    for lines in out:
        text = "\n".join(lines).rstrip()
        m = HEAD.match(lines[0])
        res.append((m.group(1) or m.group(2) if m else None, text))
    return res


def code_tokens(text):
    text = re.sub(r"//[^\n]*", "", text)
    text = re.sub(r'"[^"]*"', '""', text)
    return set(TOKEN.findall(text))


def literal(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, str):
        return '"' + v + '"'
    return "[" + ", ".join(literal(x) for x in v) + "]"


def build_text(P):
    src = [it for f in ("stand.scad", "tactical.scad") for it in items(MODEL_DIR / f)]
    defs = {}
    for name, text in src:
        if name and not text.startswith("include"):
            defs.setdefault(name, []).append(text)
    params = {k: v for k, v in P.items() if k.isupper() and not isinstance(v, dict)}

    need, todo = set(), list(ROOTS) + ["$fn", "E"]
    while todo:
        n = todo.pop()
        if n in need:
            continue
        if n in defs:
            need.add(n)
            for t in defs[n]:
                todo += [x for x in code_tokens(t) if x in defs or x in params]
        elif n in params:
            need.add(n)
    missing = sorted(t for n in need if n in defs for d in defs[n] for t in code_tokens(d)
                     if re.search(r"\b" + re.escape(t) + r"\s*\(", d) and t not in defs and t not in BUILTINS)
    if missing:
        raise SystemExit(f"[X] the shoe calls things defined nowhere in the model: {missing}")

    custom_keys = {k for _, rows in CUSTOM for _, k, _, _ in rows}
    out = ["// Phone shoe maker -- the per-phone front of the Hirth tilt phone stand.",
           "// Measure your phone WITH its case, set the numbers, print the fit test (plate 3) and",
           "// try your phone in it on the spine; then print the shoe (plate 1) and two grip pads",
           "// (plate 2).  The spine, base, arm, knob, discs and studs are the same for every phone",
           "// and come with the kit.  Prints upright, no supports.",
           "// Generated by makerworld.py from the model source -- edit that, not this file.", ""]
    for section, rows in CUSTOM:
        out.append(f"/* [{section}] */")
        for name, key, rng, desc in rows:
            out.append(f"// {desc}")
            v = P[key]
            if key == "M_HOOK":
                out.append(f"{name} = {1 if v else 0}; // {rng}")
            else:
                out.append(f"{name} = {literal(v)}; // {rng}")
        out.append("")
    out.append("/* [Colours] */")
    for name, hexv, desc in COLOURS:
        out += [f"// {desc}", f'{name} = "{hexv}"; // color']
    out += ["", "/* [Hidden] */"]
    alias = {key: name for _, rows in CUSTOM for name, key, _, _ in rows}
    for k, v in params.items():
        if k in need:
            if k == "M_HOOK":
                # whatever form the customizer hands the value back in (number, string, bool)
                n = alias[k]
                out.append(f'{k} = ({n} == 1 || {n} == "1" || {n} == true || {n} == "true" || {n} == "Yes") ? 1 : 0;')
            elif k in custom_keys:
                out.append(f"{k} = {alias[k]};")
            else:
                out.append(f"{k} = {literal(v)};")
    out.append("")
    for name, text in src:
        if name in need and name not in params:
            out.append(text)
    out += ["",
            "// ---------------- MakerWorld plates (print frame: centred, on z = 0) ----------------",
            "module mw_shoe_print()",
            "    translate([0, -(M_YF + max(M_SF + M_DT_DEPTH, M_HOOK ? M_HK_Y1 : M_SF)) / 2, -ZB]) m_shoe_w();",
            "module mw_plate_1() color(shoe_colour) mw_shoe_print();",
            "module mw_plate_2() color(pad_colour) for (sx = [-1, 1]) translate([sx * 8, 0, 0]) m_pad();",
            "// fit test: the shoe's bottom, cut flat 6 mm above its lips (floor, lips, rail stubs and",
            "// the lower part of the dovetail tab).  It sits on the spine where the shoe does, so the",
            "// phone, the lips and the dovetail can all be tried before printing the whole shoe.",
            f"MW_FIT_H = FLOOR_T + PH_LIP + {FIT_ABOVE_LIP};",
            "module mw_plate_3() color(shoe_colour) intersection() {",
            "    mw_shoe_print();",
            "    translate([-500, -500, -1]) cube([1000, 1000, MW_FIT_H + 1]);",
            "}",
            "mw_plate_1();", ""]
    return "\n".join(out)


BUILTINS = set("""
cube sphere cylinder polyhedron square circle polygon text import surface linear_extrude rotate_extrude
translate rotate scale resize mirror multmatrix color offset hull minkowski union difference intersection
render children echo assert let for intersection_for if each len concat lookup str chr ord search
version version_num norm cross parent_module abs sign sin cos tan acos asin atan atan2 floor round ceil
ln log pow sqrt exp min max rands is_undef is_bool is_num is_string is_list is_function projection
""".split())


def main():
    P = json.loads((MODEL_DIR / "params.json").read_text())
    text = build_text(P)
    OUT_DIR.mkdir(exist_ok=True)
    OUT.write_text(text + "\n", encoding="ascii")
    print(f"[OK] wrote {OUT} ({len(text.splitlines())} lines)")

    # the same shoe as the full model?
    stl = OUT_DIR / "_check_shoe.stl"
    res = OpenSCADRunner(timeout=600).render_stl(OUT, stl)
    if not res.success:
        raise SystemExit(f"[X] OpenSCAD failed on the flat file: {res.errors}")
    a = trimesh.load(stl, force="mesh")
    b = trimesh.load(MODEL_DIR / "output" / "m_shoe.stl", force="mesh")
    a.apply_translation(-a.bounds.mean(0) * [1, 1, 0] - [0, 0, a.bounds[0][2]])
    b.apply_translation(-b.bounds.mean(0) * [1, 1, 0] - [0, 0, b.bounds[0][2]])
    diff = trimesh.boolean.difference([a, b], engine="manifold").volume + \
        trimesh.boolean.difference([b, a], engine="manifold").volume
    print(f"  flat file shoe {a.volume / 1000:.2f} cm3, model shoe {b.volume / 1000:.2f} cm3, "
          f"difference {diff:.3f} mm3 {'[OK]' if diff < 0.5 else '[X]'}")
    stl.unlink()
    if diff >= 0.5:
        sys.exit(1)

    # plate 3, the fit test: the model shoe cut at the same height?
    # a copy of the file calling plate 3 (not use <>: a used file's $fn does not reach its
    # modules, so the circles came out with other facets)
    wrap = OUT_DIR / "_check_fit.scad"
    assert text.rstrip().endswith("mw_plate_1();")
    wrap.write_text(text.rstrip()[:-len("mw_plate_1();")] + "mw_plate_3();\n", encoding="ascii")
    res = OpenSCADRunner(timeout=600).render_stl(wrap, stl)
    wrap.unlink()
    if not res.success:
        raise SystemExit(f"[X] OpenSCAD failed on the fit test plate: {res.errors}")
    c = trimesh.load(stl, force="mesh")
    stl.unlink()
    h = P["FLOOR_T"] + P["PH_LIP"] + FIT_ABOVE_LIP
    c.apply_translation(-c.bounds.mean(0) * [1, 1, 0] - [0, 0, c.bounds[0][2]])
    box = trimesh.creation.box(extents=[1000, 1000, h])
    box.apply_translation([0, 0, h / 2])
    ref = trimesh.boolean.intersection([b, box], engine="manifold")
    ref.apply_translation(-ref.bounds.mean(0) * [1, 1, 0])
    diff = trimesh.boolean.difference([c, ref], engine="manifold").volume + \
        trimesh.boolean.difference([ref, c], engine="manifold").volume
    ok = diff < 0.5 and c.is_watertight and abs(c.bounds[1][2] - h) < 0.01
    print(f"  fit test {c.extents[0]:.1f} x {c.extents[1]:.1f} x {c.extents[2]:.2f} mm, "
          f"{c.volume / 1000:.2f} cm3 (~{c.volume / 1000 * 1.24:.1f} g PLA), "
          f"watertight {c.is_watertight}, vs cut model shoe {diff:.3f} mm3 {'[OK]' if ok else '[X]'}")
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
