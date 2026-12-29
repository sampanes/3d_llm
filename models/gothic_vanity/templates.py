"""Blank panel silhouettes to hand to an image generator; traced art then lands at a known scale."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from shapely import contains_xy
from shapely.affinity import scale as sscale
from shapely.geometry import Point, box

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import panels as pn  # noqa: E402

OUT = HERE / "output" / "templates"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    stone = sscale(Point(0, pn.GEM_Z).buffer(1, 64), pn.GEM[0] + 1.3, pn.GEM[1] + 1.3, origin=(0, pn.GEM_Z))
    jobs = {"front": (pn.front(), (1536, 1024), stone), "side": (pn.side(), (1536, 1024), None),
            "wall": (pn.wall(0), (1536, 1024), None), "back": (pn.back(), (1024, 1024), None)}
    for name, ((outline, _, clip), (W, H), hole) in jobs.items():
        shape = clip if name != "wall" else clip.intersection(box(-99, pn.G.FT + 0.7, 99, 999))
        if hole is not None:
            shape = shape.difference(hole)
        x0, y0, x1, y1 = shape.bounds
        px = min(W * 0.94 / (x1 - x0), H * 0.94 / (y1 - y0))
        u = (np.arange(W) - W / 2 + 0.5) / px + (x0 + x1) / 2
        v = (H / 2 - np.arange(H) - 0.5) / px + (y0 + y1) / 2
        U, V = np.meshgrid(u, v)
        img = np.where(contains_xy(shape, U, V), 0, 150).astype(np.uint8)
        Image.fromarray(img).save(OUT / f"{name}_template.png")
        print(f"{name}: {x1 - x0:.1f} x {y1 - y0:.1f} mm, {px:.2f} px/mm, 1.0 mm = {px:.0f} px")


if __name__ == "__main__":
    main()
