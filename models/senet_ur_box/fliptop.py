"""Flip-top board panel (Senet / Ur), test tile and test piece -> output/fliptop/.

Renders fliptop.scad, then checks bed fit, closed meshes, that inlays fill their recesses without
overlap, that the faces join back to back with the alignment holes lined up, and that every disc
pocket stays clear of its square, its neighbours, the seams and the alignment holes.

Run:  .venv\\Scripts\\python models\\senet_ur_box\\fliptop.py
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import manifold3d as mf
import numpy as np
import pyvista as pv
import trimesh

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))
from scripts.openscad_runner import OpenSCADRunner  # noqa: E402

OUT = HERE / "output" / "fliptop"
GEN = HERE / "output" / "gen"
P = json.loads((HERE / "fliptop.json").read_text(encoding="ascii"))
FACES = ["senet_a", "senet_b", "ur_a", "ur_b"]
INLAYS = ["senet_b_inlay", "ur_a_inlay", "ur_b_inlay"]
PARTS = FACES + INLAYS + ["test_tile", "piece"]
BED = 256.0


def render(name):
    w = GEN / f"_fliptop_{name}.scad"
    w.write_text(f'PART = "{name}";\ninclude <fliptop_params.scad>\ninclude <../../fliptop.scad>\n', encoding="ascii")
    res = OpenSCADRunner(timeout=900).render_stl(w, OUT / f"{name}.stl")
    if not res.success:
        raise RuntimeError(f"[X] OpenSCAD failed for {name}: {res.errors}")
    return name


def man(m):
    r = mf.Manifold(mf.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
    assert r.status() == mf.Error.NoError, r.status()
    return r


def checks(m):
    ok = True

    def say(good, text):
        nonlocal ok
        ok &= bool(good)
        print(f"{'[OK]' if good else '[X]'} {text}")
    for n in PARTS:
        e = m[n].extents
        say(max(e) <= BED and m[n].is_watertight and abs(m[n].bounds[0][2]) < 0.01 or n in INLAYS and m[n].is_watertight,
            f"{n}: {e[0]:.1f} x {e[1]:.1f} x {e[2]:.1f} mm, {m[n].volume / 1000:.1f} cm3, closed {m[n].is_watertight}")
    solid = {n: man(m[n]) for n in PARTS}
    for n in INLAYS:
        base = solid[n.replace("_inlay", "")]
        v = (base ^ solid[n]).volume()
        say(v < 0.05, f"{n} sits in its recess: overlap {v:.3f} mm3")
    pocket = P["DISC_COUNT"] * P["DISC_T"] + P["DISC_CLEAR_H"]
    ur = (P["PANEL_L"] - P["PANEL_W"]) / 5
    r = (P["DISC_D"] + P["DISC_CLEAR_D"]) / 2
    # one disc per square, placed in the joined panel, must touch neither face
    top = solid["senet_a"] + solid["senet_b"]
    bot = (solid["ur_a"] + solid["ur_b"]).rotate((180, 0, 0))
    v = (top ^ bot).volume()
    say(v < 0.05, f"faces back to back: overlap {v:.3f} mm3")
    stack = P["DISC_COUNT"] * P["DISC_T"]
    disc = mf.Manifold.cylinder(stack, P["DISC_D"] / 2, P["DISC_D"] / 2, 48)
    s = P["SENET"]
    sc = [((c - 4.5) * s, q * s) for q in (-1, 0, 1) for c in range(10)]
    uc = [((k - 3.5) * ur, q * ur) for q in (-1, 0, 1) for k in range(8) if q == 0 or k not in (4, 5)]
    v = sum((top ^ disc.translate((x, y, 0.01))).volume() for x, y in sc)
    v += sum((bot ^ disc.translate((x, -y, -stack - 0.01))).volume() for x, y in uc)
    say(v < 0.05, f"{len(sc)} + {len(uc)} disc stacks ({stack:.1f} mm) in their pockets: overlap {v:.3f} mm3")
    # alignment holes: a rod through each one must pass both faces
    xs = [-P["PANEL_L"] / 2 + 12, -ur - 20, -17, 17, P["PANEL_L"] / 2 - 12]
    rod = mf.Manifold.cylinder(2 * P["DOWEL_DEPTH"] - 0.2, 0.87, 0.87, 24, True)
    v = sum(((top + bot) ^ rod.translate((x, q * (P["PANEL_W"] / 2 - 4), 0))).volume() for x in xs for q in (-1, 1))
    say(v < 0.05, f"{2 * len(xs)} filament pins through both faces: overlap {v:.3f} mm3")
    gap = min([s / 2 - r, ur / 2 - r] + [np.hypot(x - a, abs(y) - (P["PANEL_W"] / 2 - 4)) - r - P["DOWEL_D"] / 2
                                         for x, y in sc + uc for a in xs])
    say(gap > 1.5, f"thinnest plastic beside a disc pocket {gap:.1f} mm")
    skin = pocket + P["FLOOR"] + P["CELL_DEPTH"] - P["DOWEL_DEPTH"]
    say(skin > 1.0, f"plastic over the pin holes {skin:.1f} mm; panel {2 * (pocket + P['FLOOR'] + P['CELL_DEPTH']):.1f} mm thick")
    floor_flat = s - P["DIVIDER"] - 2 * P["CELL_BEVEL"]
    say(P["PIECE_D"] < floor_flat - 1, f"piece {P['PIECE_D']} on a {floor_flat:.0f} mm flat Senet floor")
    if not ok:
        raise SystemExit("[X] checks failed")


def picture(m):
    C1, C2, C3 = "#8f8778", "#d9b04a", "#c3cad0"        # placeholders, colours not chosen
    pl = pv.Plotter(off_screen=True, shape=(2, 2), window_size=(2200, 1500))

    def add(mesh, col, off=(0, 0, 0)):
        t = mesh.copy()
        t.apply_translation(off)
        pl.add_mesh(pv.wrap(t), color=col, specular=0.2)
    views = [("Senet face", ["senet_a", "senet_b"]), ("Ur face", ["ur_a", "ur_b"])]
    for i, (title, names) in enumerate(views):
        pl.subplot(0, i)
        for n in names:
            add(m[n], C1)
            if n + "_inlay" in m:
                add(m[n + "_inlay"], C2)
        pl.add_text(title, font_size=14, color="black")
        pl.camera_position = [(0, -250, 420), (0, 0, 0), (0, 1, 0)]
    pl.subplot(1, 0)
    for n in ("ur_a", "ur_b"):
        t = m[n].copy()
        t.apply_transform(trimesh.transformations.rotation_matrix(np.pi, (1, 0, 0)))
        add(t, C1, (6 if n == "ur_b" else 0, 0, 0))
    ur = (P["PANEL_L"] - P["PANEL_W"]) / 5
    for q in (-1, 0, 1):
        for k in range(8):
            if q == 0 or k not in (4, 5):
                x = (k - 3.5) * ur
                pl.add_mesh(pv.Cylinder(center=(x + (6 if x > -ur else 0), q * ur, -0.6), direction=(0, 0, 1),
                                        radius=P["DISC_D"] / 2, height=1.0), color=C3)
    pl.add_text("back of the Ur face: discs dropped in, seam off centre", font_size=14, color="black")
    pl.camera_position = [(0, -250, 420), (0, 0, 0), (0, 1, 0)]
    pl.subplot(1, 1)
    add(m["test_tile"], C1)
    floor = P["DISC_COUNT"] * P["DISC_T"] + P["DISC_CLEAR_H"] + P["FLOOR"]
    x0 = -m["test_tile"].extents[0] / 2 + 5 - P["DIVIDER"] / 2
    add(m["piece"], C2, (x0 + P["SENET"] * 0.5, 0, floor))
    t = m["piece"].copy()
    t.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2 - 0.6, (1, 0, 0)))
    add(t, C2, (x0 + P["SENET"] * 1.6, -42, 10))
    pl.add_text("test tile and test piece (magnet hole, screw hole)", font_size=14, color="black")
    pl.camera_position = [(35, -170, 130), (0, -10, 0), (0, 0, 1)]
    pl.set_background("#efebe3", all_renderers=True)
    pl.screenshot(str(OUT / "fliptop.png"))
    print(OUT / "fliptop.png")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    GEN.mkdir(parents=True, exist_ok=True)
    (GEN / "fliptop_params.scad").write_text(
        "".join(f"{k} = {float(v)!r};\n" for k, v in P.items() if k.isupper()), encoding="ascii")
    with ThreadPoolExecutor(max_workers=5) as ex:
        list(ex.map(render, PARTS))
    m = {n: trimesh.load(OUT / f"{n}.stl") for n in PARTS}
    checks(m)
    picture(m)


if __name__ == "__main__":
    main()
