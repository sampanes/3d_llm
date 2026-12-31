"""Slot-together two-sided board panel (Senet / Ur) and a two-sided 2 x 2 test -> output/slotin/.

Checks: no overlaps when assembled, each rim piece can slide in from outside, parts fit the bed, and
with every loose part pushed as far as its slot allows no gap opens on either face.

Run:  .venv\\Scripts\\python models\\senet_ur_box\\slotin.py
"""
import itertools
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import manifold3d as mf
import numpy as np
import trimesh

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))
from scripts.openscad_runner import OpenSCADRunner  # noqa: E402

OUT = HERE / "output" / "slotin"
GEN = HERE / "output" / "gen"
BED = 250.0
SIDE_PARTS = ["base_a", "base_b", "bars", "tiles", "art", "discs"]
RIMS = ["rim_long", "rim_long2", "rim_short"]
FIT = 0.10
TEST_FITS = [0.04, 0.10, 0.18]                    # bar groove clearance per side: tight, middle, loose
TILE_PLAY, BAR_PLAY = 0.2, 0.18                   # sideways play per direction (loosest bars)
SIZES = {"test": (86, 86), "full": (290, 120)}


def render(job):
    test, side, part, fit, mark, stem = job
    w = GEN / f"_slotin_{stem}.scad"
    w.write_text(f'TEST = {str(test).lower()};\nSIDE = "{side}";\nPART = "{part}";\nFIT = {fit};\nMARK = {mark};\n'
                 "include <../../slotin.scad>\n", encoding="ascii")
    res = OpenSCADRunner(timeout=900).render_stl(w, OUT / f"{stem}.stl")
    if not res.success:
        raise RuntimeError(f"[X] OpenSCAD failed for {stem}: {res.errors}")


def man(m):
    r = mf.Manifold(mf.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
    assert r.status() == mf.Error.NoError, r.status()
    return r


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    GEN.mkdir(parents=True, exist_ok=True)
    jobs = []
    for k in SIZES:
        jobs += [(k == "test", s, p, FIT, 0, f"{k}_{s}_{p}") for s in ("senet", "ur") for p in SIDE_PARTS]
        jobs += [(k == "test", "ur", p, FIT, 0, f"{k}_{p}") for p in RIMS + ["ticks"]]
    jobs.append((False, "ur", "panels", FIT, 0, "full_ur_panels"))
    jobs += [(True, "ur", "bars", f, i + 1, f"test_ur_bars_{i + 1}") for i, f in enumerate(TEST_FITS)]
    with ThreadPoolExecutor(max_workers=6) as ex:
        list(ex.map(render, jobs))
    m = {j[5]: trimesh.load(OUT / f"{j[5]}.stl") for j in jobs}
    ok = True

    def say(good, text):
        nonlocal ok
        ok &= bool(good)
        print(f"{'[OK]' if good else '[X]'} {text}")
    for k, (w, h) in SIZES.items():
        q = {f"{s}_{p}": man(m[f"{k}_{s}_{p}"]) for s in ("senet", "ur") for p in SIDE_PARTS}
        if k == "full":
            q["ur_panels"] = man(m["full_ur_panels"])
        q = {n: (v.rotate((180, 0, 0)) if n.startswith("ur") else v) for n, v in q.items()}
        inner = mf.Manifold()
        for v in q.values():
            inner += v
        rims = {p: man(m[f"{k}_{p}"]) for p in RIMS}
        rims["rim_short2"] = rims["rim_short"].rotate((0, 0, 180))
        worst = max(((a[1] ^ b[1]).volume(), a[0], b[0]) for a, b in itertools.combinations((q | rims).items(), 2))
        say(worst[0] < 0.05, f"{k}: assembled parts do not overlap (worst {worst[0]:.3f} mm3 {worst[1]}/{worst[2]})")
        v = 0
        for n, r in rims.items():
            sgn = -1 if n.endswith("2") else 1
            others = inner
            for o, x in rims.items():
                if o != n:
                    others += x
            for d in (0.5, 1, 2, 3, 4, 6, 9, 14, 20):
                v = max(v, (r.translate((0, sgn * d, 0) if "long" in n else (sgn * d, 0, 0)) ^ others).volume())
        say(v < 0.05, f"{k}: every rim piece slides straight in (worst clash {v:.3f} mm3)")
        z = m[f"{k}_rim_long"].extents[2]
        say(z < 10, f"{k}: panel {z:.1f} mm thick")
        for s, up in (("senet", 1), ("ur", -1)):
            rim = mf.CrossSection()
            for r in rims.values():
                rim += r.trim_by_plane((0, 0, up), 2.5).project()
            full = mf.CrossSection.square((w - 3, h - 3), True)
            gap = 0
            for dx, dy in itertools.product((-1, 1), repeat=2):
                see = full - rim.offset(0.02) - q[f"{s}_bars"].project().translate((-dx * BAR_PLAY, -dy * BAR_PLAY))
                for p in ("tiles", "art", "panels"):
                    if f"{s}_{p}" not in q:
                        continue
                    see -= q[f"{s}_{p}"].project().translate((dx * TILE_PLAY, dy * TILE_PLAY))
                gap = max(gap, see.offset(-0.13).offset(0.13).area())  # ignore the hairline where bars meet the rim
            say(gap < 0.05, f"{k} {s}: everything pushed to its limit, base showing through {gap:.3f} mm2")
    for i, f in enumerate(TEST_FITS, 1):
        v = (man(m[f"test_ur_bars_{i}"]) ^ (man(m["test_ur_base_a"]) + man(m["test_ur_base_b"]))).volume()
        say(v < 0.05, f"test bars {i} (clearance {f}): overlap {v:.3f} mm3")
    for n, t in m.items():
        if n.endswith(("tiles", "art", "discs", "panels", "ticks")):
            say(t.is_watertight, f"{n}: {t.body_count} bodies, closed")
            continue
        a = np.radians(np.arange(0, 91, 5))[:, None]
        x, y = t.vertices[:, 0], t.vertices[:, 1]
        need = np.maximum(np.ptp(x * np.cos(a) - y * np.sin(a), axis=1), np.ptp(x * np.sin(a) + y * np.cos(a), axis=1)).min()
        say(t.is_watertight and t.body_count == 1 and need <= BED,
            f"{n}: {t.extents[0]:.1f} x {t.extents[1]:.1f} x {t.extents[2]:.1f} mm, bed needed {need:.0f} mm")
    if not ok:
        raise SystemExit("[X] checks failed")


if __name__ == "__main__":
    main()
