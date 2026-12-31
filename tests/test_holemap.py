"""Tests for the sampled STL hole-map renderer."""

import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from click.testing import CliRunner
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.holemap import (  # noqa: E402
    SAMPLING_CAVEAT,
    HolemapError,
    cli,
    render_holemap,
)


class HolemapTests(unittest.TestCase):
    def test_renders_binary_and_ascii_stl(self):
        import trimesh

        box = trimesh.creation.box(extents=(2.0, 3.0, 4.0))
        box.apply_translation((0.0, 0.0, 2.0))

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            binary_stl = root / "box_binary.stl"
            ascii_stl = root / "box_ascii.stl"
            box.export(str(binary_stl))
            ascii_stl.write_text(
                trimesh.exchange.stl.export_stl_ascii(box), encoding="ascii"
            )

            for stl in (binary_stl, ascii_stl):
                png = stl.with_suffix(".png")
                result = render_holemap(stl, png, step=0.5)

                self.assertTrue(png.is_file())
                self.assertGreater(result.hit_pixels, 0)
                self.assertEqual(result.output_path, png.resolve())
                self.assertAlmostEqual(result.top_z_min, 4.0, places=6)
                self.assertAlmostEqual(result.top_z_max, 4.0, places=6)
                with Image.open(png) as image:
                    self.assertEqual(image.mode, "RGB")
                    self.assertEqual(
                        image.size, (result.width_px, result.height_px)
                    )

    def test_edge_on_mesh_produces_all_white_image_without_crashing(self):
        import trimesh

        mesh = trimesh.Trimesh(
            vertices=np.array(
                [[0.0, 0.0, 0.0], [0.0, 2.0, 0.0], [0.0, 0.0, 2.0]]
            ),
            faces=np.array([[0, 1, 2]]),
            process=False,
        )

        with tempfile.TemporaryDirectory() as d:
            stl = Path(d) / "edge_on.stl"
            png = Path(d) / "edge_on.png"
            mesh.export(str(stl))

            result = render_holemap(stl, png, step=0.25)

            self.assertEqual(result.hit_pixels, 0)
            self.assertIsNone(result.top_z_min)
            self.assertIsNone(result.top_z_max)
            with Image.open(png) as image:
                pixels = np.asarray(image)
            self.assertTrue(np.all(pixels == 255))
            self.assertEqual(result.see_through_area_mm2, 0.0)

    def test_see_through_area_excludes_exterior_and_detects_enclosed_hole(self):
        import trimesh

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            solid = trimesh.creation.cylinder(radius=3.0, height=1.0, sections=96)
            ring = trimesh.creation.annulus(r_min=1.0, r_max=3.0, height=1.0, sections=96)
            solid_stl, ring_stl = root / "solid.stl", root / "ring.stl"
            solid.export(solid_stl)
            ring.export(ring_stl)

            solid_result = render_holemap(solid_stl, root / "solid.png", step=0.2)
            ring_result = render_holemap(ring_stl, root / "ring.png", step=0.2)

            self.assertEqual(solid_result.see_through_area_mm2, 0.0)
            self.assertGreater(ring_result.see_through_area_mm2, 2.0)
            self.assertLess(ring_result.see_through_area_mm2, 4.5)

    def test_empty_input_reports_clear_library_and_cli_errors(self):
        with tempfile.TemporaryDirectory() as d:
            stl = Path(d) / "empty.stl"
            png = Path(d) / "empty.png"
            stl.write_bytes(b"")

            with self.assertRaisesRegex(HolemapError, "empty"):
                render_holemap(stl, png)

            result = CliRunner().invoke(cli, [str(stl), str(png)])
            self.assertNotEqual(result.exit_code, 0)
            self.assertIn("empty", result.output.lower())
            self.assertNotIn("Traceback", result.output)

    def test_cli_states_sampling_limit(self):
        import trimesh

        with tempfile.TemporaryDirectory() as d:
            stl = Path(d) / "box.stl"
            png = Path(d) / "box.png"
            trimesh.creation.box().export(str(stl))

            result = CliRunner().invoke(
                cli, [str(stl), str(png), "--step", "0.5"]
            )

            self.assertEqual(result.exit_code, 0, result.output)
            self.assertIn("Sampling caveat:", result.output)
            self.assertIn("not proof", SAMPLING_CAVEAT)

    def test_refuses_to_overwrite_input_or_write_non_png_output(self):
        import trimesh

        with tempfile.TemporaryDirectory() as d:
            stl = Path(d) / "box.stl"
            trimesh.creation.box().export(str(stl))
            original = stl.read_bytes()

            with self.assertRaisesRegex(HolemapError, "must not be the input"):
                render_holemap(stl, stl)
            self.assertEqual(stl.read_bytes(), original)

            with self.assertRaisesRegex(HolemapError, r"\.png extension"):
                render_holemap(stl, Path(d) / "holemap.jpg")

            with self.assertRaisesRegex(HolemapError, "must be an integer"):
                render_holemap(stl, Path(d) / "holemap.png", max_pixels=float("inf"))


if __name__ == "__main__":
    unittest.main()
