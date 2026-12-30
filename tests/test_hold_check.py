"""Unit tests for scripts.hold_check on simple solids."""
import sys
import tempfile
import unittest
from pathlib import Path

import manifold3d as m3

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.hold_check import held, load_parts  # noqa: E402


def cube(x0, y0, z0, x1, y1, z1):
    return m3.Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


TRAY = cube(0, 0, 0, 30, 30, 20) - cube(5, 5, 5, 25, 25, 99)
BLOCK = cube(5.2, 5.2, 5, 24.8, 24.8, 15)


class HoldCheckTests(unittest.TestCase):
    def test_block_in_an_open_tray_can_only_go_up(self):
        (r,) = held({"tray": TRAY, "block": BLOCK}, fixed=["tray"])
        self.assertEqual((r.ok, r.free), (False, ["up"]))

    def test_allowed_direction_passes_and_keeps_its_reason(self):
        (r,) = held({"tray": TRAY, "block": BLOCK}, fixed=["tray"], allowed={("block", "up"): "lifts out"})
        self.assertTrue(r.ok)
        self.assertIn("up: lifts out", str(r))

    def test_lid_locks_the_block(self):
        lid = cube(0, 0, 20, 30, 30, 22) + cube(5.5, 5.5, 15.2, 24.5, 24.5, 20)
        r = {x.name: x for x in held({"tray": TRAY, "block": BLOCK, "lid": lid}, fixed=["tray"])}
        self.assertTrue(r["block"].ok)
        self.assertEqual(r["lid"].free, ["up"])

    def test_the_table_stops_only_what_stands_on_it(self):
        post = cube(0, 0, 0, 5, 5, 10)
        self.assertNotIn("down", held({"post": post})[0].free)
        self.assertIn("down", held({"post": post.translate((0, 0, 3))})[0].free)

    def test_typo_in_a_name_is_an_error(self):
        with self.assertRaises(ValueError):
            held({"tray": TRAY}, fixed=["trya"])

    def test_loads_mesh_files(self):
        import trimesh
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "a.stl"
            trimesh.creation.box(extents=(10, 10, 10)).export(str(f))
            self.assertAlmostEqual(load_parts({"a": str(f)})["a"].volume(), 1000.0, places=2)


if __name__ == "__main__":
    unittest.main()
