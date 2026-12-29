"""The carved-relief kit: draw (ornament) or trace (trace_relief), then mesh (relief_mesh)."""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image
from shapely.geometry import Point, box

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts import ornament as o, trace_relief  # noqa: E402
from scripts.relief_mesh import field_solid, relief_solid, solid, to_tri  # noqa: E402

BOUNDS = (-11, -11, 11, 11)
CLIP = box(-10, -10, 10, 10)


class OrnamentTests(unittest.TestCase):
    def test_every_motif_meshes_watertight_at_its_height(self):
        motifs = {"rose": o.rose((0, 0), 16, 2.4), "fleur": o.fleur((0, 0), 14, 1.6), "scroll": o.scroll((0, 0), 0, 4.0),
                  "acanthus": o.acanthus((0, -6), 90, 14), "arch": o.arch(0, 14, -8, -2), "foil": o.foil((0, 0), 6),
                  "frond": o.frond((0, 0), 30, 9, 60), "leaf": o.leaf((0, -5), 90, 12, 5)}
        for name, rel in motifs.items():
            with self.subTest(name):
                t = to_tri(solid(relief_solid(rel, CLIP, BOUNDS)))
                self.assertTrue(t.is_watertight)
                self.assertAlmostEqual(t.bounds[0][2], 0.0, delta=0.01)
                self.assertGreater(t.bounds[1][2], o.EDGE_H)
                self.assertLess(t.bounds[1][2], 2.9)

    def test_clip_and_height_cap_hold(self):
        t = to_tri(relief_solid(o.rose((8, 0), 16, 2.4), CLIP, BOUNDS, hmax=1.0))
        self.assertLess(t.bounds[1][0], 10.15)
        self.assertLess(t.bounds[1][2], 1.05)

    def test_sym_mirrors(self):
        c = o.scroll((2, 0), 0, 3.0).sym().outline()
        self.assertAlmostEqual(c.bounds[0], -c.bounds[2], places=6)

    def test_empty_relief_is_an_error(self):
        with self.assertRaises(ValueError):
            relief_solid(o.Relief().add(Point(0, 0).buffer(0.3), 1.0, 0.3), CLIP, BOUNDS)


class TraceTests(unittest.TestCase):
    def test_disc_is_found_in_place_and_hairline_is_dropped(self):
        px = 10                                     # 20 x 20 mm panel at 10 px/mm in a 260 px picture
        img = np.full((260, 260), 150, np.uint8)    # gray surround
        img[30:230, 30:230] = 0                     # black panel
        r, c = np.mgrid[:260, :260]
        img[np.hypot(r - 80, c - 180) < 4 * px] = 230    # 8 mm disc centred at (5, 5) mm
        img[180:183, 50:210] = 230                  # 0.3 mm line: too thin to print
        step = 0.2
        u = v = -11 + np.arange(111) * step
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "art.png"
            Image.fromarray(img).save(path)
            D, H, cover = trace_relief.field([dict(path=path)], CLIP, u, v, step, 2.0)
        self.assertAlmostEqual(cover, np.pi * 16 / 400, delta=0.02)
        iu, iv = np.where(D > 0)
        self.assertAlmostEqual(u[iu].mean(), 5.0, delta=0.25)
        self.assertAlmostEqual(v[iv].mean(), 5.0, delta=0.25)
        self.assertLessEqual(H.max(), 2.0)
        self.assertTrue(to_tri(solid(field_solid(u, v, D, H, step))).is_watertight)


if __name__ == "__main__":
    unittest.main()
