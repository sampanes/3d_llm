"""Test coupons for the flip box -> output/coupons/.

coupon_cells_<N>.stl: four board cells in a T at N mm square, to pick the board's cell size.

Run:  .venv\\Scripts\\python models\\senet_ur_box\\coupons.py
(run model.py once first: it writes output/gen/params.scad)
"""
import sys
from pathlib import Path

MODEL_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(MODEL_DIR.parent.parent))
from scripts.openscad_runner import OpenSCADRunner  # noqa: E402

OUT = MODEL_DIR / "output" / "coupons"
GEN = MODEL_DIR / "output" / "gen"
CELL_SIZES = [30, 34]


def cell_coupon(n):
    w = GEN / f"_coupon_cells_{n}.scad"
    w.write_text(f'PART = "none";\ninclude <params.scad>\nCELL = {float(n)};\n'
                 f'include <../../coupon_cells.scad>\n', encoding="ascii")
    out = OUT / f"coupon_cells_{n}.stl"
    res = OpenSCADRunner(timeout=600).render_stl(w, out)
    if not res.success:
        raise RuntimeError(f"[X] OpenSCAD failed for cells {n}: {res.errors}")
    import trimesh
    m = trimesh.load(out)
    print(f"[OK] {out.name}: {m.extents[0]:.1f} x {m.extents[1]:.1f} x {m.extents[2]:.1f} mm, "
          f"watertight {m.is_watertight}, {m.volume / 1000:.1f} cm3")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for n in CELL_SIZES:
        cell_coupon(n)


if __name__ == "__main__":
    main()
