"""Unit tests for scripts.validate_stl against real meshes (uses trimesh)."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.validate_stl import validate_stl  # noqa: E402


class ValidateStlTests(unittest.TestCase):
    def test_watertight_box_passes(self):
        import trimesh

        with tempfile.TemporaryDirectory() as d:
            stl = Path(d) / "box.stl"
            trimesh.creation.box(extents=(10.0, 10.0, 10.0)).export(str(stl))
            report = validate_stl(stl)
            self.assertTrue(report.passed)
            self.assertTrue(report.is_watertight)
            self.assertTrue(report.is_volume)
            self.assertEqual(report.component_count, 1)
            self.assertEqual(report.summary_dict()["components"], 1)
            for axis in report.bbox_size:
                self.assertAlmostEqual(axis, 10.0, places=3)

    def test_report_says_where_the_hole_is(self):
        import numpy as np
        import trimesh

        with tempfile.TemporaryDirectory() as d:
            stl = Path(d) / "open.stl"
            mesh = trimesh.creation.box(extents=(10.0, 10.0, 10.0))
            mesh.update_faces(np.arange(len(mesh.faces)) != int(mesh.triangles_center[:, 2].argmax()))
            mesh.export(str(stl))
            report = validate_stl(stl)
            self.assertFalse(report.is_watertight)
            text = " ".join(report.warnings)
            self.assertIn("3 bad edges", text)
            self.assertIn("5.0)", text)

    def test_disconnected_watertight_bodies_fail(self):
        import trimesh

        with tempfile.TemporaryDirectory() as d:
            stl = Path(d) / "two_boxes.stl"
            left = trimesh.creation.box(extents=(2.0, 2.0, 2.0))
            right = left.copy()
            right.apply_translation((5.0, 0.0, 0.0))
            trimesh.util.concatenate((left, right)).export(str(stl))

            report = validate_stl(stl)

            self.assertTrue(report.is_watertight)
            self.assertTrue(report.is_volume)
            self.assertEqual(report.component_count, 2)
            self.assertFalse(report.passed)
            self.assertTrue(
                any("disconnected components" in error for error in report.errors)
            )

    def test_disconnected_bodies_pass_when_allowed(self):
        import trimesh

        with tempfile.TemporaryDirectory() as d:
            stl = Path(d) / "islands.stl"
            left = trimesh.creation.box(extents=(2.0, 2.0, 2.0))
            right = left.copy()
            right.apply_translation((5.0, 0.0, 0.0))
            trimesh.util.concatenate((left, right)).export(str(stl))

            report = validate_stl(stl, allow_multi_body=True)

            self.assertEqual(report.component_count, 2)
            self.assertTrue(report.passed, report.errors)

    def test_allowed_multi_body_still_needs_every_body_closed(self):
        import trimesh

        with tempfile.TemporaryDirectory() as d:
            stl = Path(d) / "islands_open.stl"
            left = trimesh.creation.box(extents=(2.0, 2.0, 2.0))
            right = left.copy()
            right.apply_translation((5.0, 0.0, 0.0))
            right.update_faces(list(range(len(right.faces) - 2)))
            trimesh.util.concatenate((left, right)).export(str(stl))

            report = validate_stl(stl, allow_multi_body=True)

            self.assertFalse(report.is_watertight)
            self.assertFalse(report.passed)

    def test_point_contact_does_not_merge_two_printable_solids(self):
        import trimesh

        with tempfile.TemporaryDirectory() as d:
            stl = Path(d) / "corner_touch.stl"
            first = trimesh.creation.box(extents=(2.0, 2.0, 2.0))
            second = first.copy()
            second.apply_translation((2.0, 2.0, 2.0))
            trimesh.util.concatenate((first, second)).export(stl)

            report = validate_stl(stl)

            self.assertEqual(report.component_count, 2)
            self.assertFalse(report.passed)

    def test_repair_refreshes_report_metrics_from_repaired_mesh(self):
        import numpy as np
        import trimesh

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            broken_path = root / "broken.stl"
            fixed_path = root / "fixed.stl"
            broken = trimesh.creation.box(extents=(3.0, 4.0, 5.0))
            broken.update_faces(np.arange(len(broken.faces)) != 0)
            broken.remove_unreferenced_vertices()
            broken.export(broken_path)

            report = validate_stl(broken_path, fix=True, output_path=fixed_path)
            repaired = trimesh.load_mesh(fixed_path, force="mesh")

            self.assertTrue(report.repaired)
            self.assertEqual(report.triangle_count, len(repaired.faces))
            self.assertEqual(report.vertex_count, len(repaired.vertices))
            self.assertAlmostEqual(report.surface_area, repaired.area)
            self.assertAlmostEqual(report.volume, repaired.volume)
            self.assertEqual(report.component_count, 1)

    def test_empty_file_fails_with_error(self):
        with tempfile.TemporaryDirectory() as d:
            stl = Path(d) / "empty.stl"
            stl.write_bytes(b"")
            report = validate_stl(stl)
            self.assertFalse(report.passed)
            self.assertTrue(report.errors)

    def test_missing_file_fails_with_error(self):
        report = validate_stl(Path("definitely_missing_98765.stl"))
        self.assertFalse(report.passed)
        self.assertTrue(any("not found" in e.lower() for e in report.errors))


if __name__ == "__main__":
    unittest.main()
