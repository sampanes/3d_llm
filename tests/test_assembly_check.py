"""Tests for full-surface, sampled-motion assembly interference checks."""

import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.assembly_check import (  # noqa: E402
    PairRule,
    check_cycle,
    check_definition_file,
    identity,
    rotation_z,
)


class AssemblyCheckTests(unittest.TestCase):
    @staticmethod
    def boxes():
        return {
            "fixed": trimesh.creation.box(extents=(2.0, 2.0, 2.0)),
            "moving": trimesh.creation.box(extents=(2.0, 2.0, 2.0)),
        }

    def test_safe_pair_reports_required_clearance(self):
        report = check_cycle(
            self.boxes(),
            lambda _theta: {"moving": rotation_z(0.0, (3.0, 0.0, 0.0))},
            [PairRule("fixed", "moving", min_clearance_mm=0.9)],
            steps=8,
        )
        self.assertTrue(report.passed)
        pair = report.pairs[0]
        self.assertAlmostEqual(pair.min_clearance_mm, 1.0, places=6)
        self.assertEqual(pair.max_intersection_mm3, 0.0)

    def test_crossed_bars_measure_face_interior_gap(self):
        # Closest points lie in the face interiors, far from every vertex.
        parts = {
            "a": trimesh.creation.box(extents=(10.0, 1.0, 1.0)),
            "b": trimesh.creation.box(extents=(1.0, 10.0, 1.0)),
        }
        report = check_cycle(
            parts,
            lambda _theta: {"b": rotation_z(0.0, (0.0, 0.0, 2.1))},
            [PairRule("a", "b", min_clearance_mm=2.0)],
            steps=4,
        )
        self.assertFalse(report.passed)
        self.assertAlmostEqual(report.pairs[0].min_clearance_mm, 1.1, places=5)
        self.assertIn("manifold3d min_gap", report.clearance_method)

    def test_collision_only_mid_cycle_reports_worst_angle_and_volume(self):
        # x = 3 + 2*cos(theta): separated at 0 deg, 1 mm overlap at 180 deg.
        report = check_cycle(
            self.boxes(),
            lambda theta: {"moving": rotation_z(0.0, (3.0 + 2.0 * math.cos(theta), 0.0, 0.0))},
            steps=16,
        )
        self.assertFalse(report.passed)
        pair = report.pairs[0]
        self.assertAlmostEqual(pair.max_intersection_angle_deg, 180.0, places=6)
        self.assertAlmostEqual(pair.max_intersection_mm3, 4.0, places=5)
        self.assertEqual(pair.min_clearance_mm, 0.0)

    def test_surface_contact_is_not_volume_intersection(self):
        report = check_cycle(
            self.boxes(),
            lambda _theta: {"moving": rotation_z(0.0, (2.0, 0.0, 0.0))},
            [PairRule("fixed", "moving")],
            steps=4,
        )
        self.assertTrue(report.passed)
        self.assertAlmostEqual(report.pairs[0].min_clearance_mm, 0.0, places=6)
        self.assertAlmostEqual(report.pairs[0].max_intersection_mm3, 0.0, places=8)

    def test_explicit_pairs_leave_intentional_pair_unchecked(self):
        parts = self.boxes()
        parts["overlap_allowed"] = trimesh.creation.box(extents=(2.0, 2.0, 2.0))
        report = check_cycle(
            parts,
            lambda _theta: {
                "moving": rotation_z(0.0, (3.0, 0.0, 0.0)),
                "overlap_allowed": identity(),
            },
            [PairRule("fixed", "moving")],
            steps=4,
        )
        self.assertTrue(report.passed)
        self.assertEqual([(p.a, p.b) for p in report.pairs], [("fixed", "moving")])

    def test_definition_file_resolves_part_paths_beside_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / "output"
            out.mkdir()
            trimesh.creation.box(extents=(2.0, 2.0, 2.0)).export(out / "a.stl")
            trimesh.creation.box(extents=(2.0, 2.0, 2.0)).export(out / "b.stl")
            (root / "assembly.py").write_text(
                "from scripts.assembly_check import PairRule, rotation_z\n"
                "PARTS = {'a': 'output/a.stl', 'b': 'output/b.stl'}\n"
                "PAIRS = [PairRule('a', 'b', min_clearance_mm=0.5)]\n"
                "STEPS = 7\n"
                "def pose(theta):\n"
                "    return {'b': rotation_z(0, (3, 0, 0))}\n",
                encoding="utf-8",
            )
            report = check_definition_file(root / "assembly.py")
            self.assertTrue(report.passed)
            self.assertEqual(report.steps, 7)
            # Must remain JSON serialisable for build_model's report.
            json.dumps(report.summary_dict())

    def test_definition_file_can_require_fresh_part_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / "output"
            out.mkdir()
            a = out / "a.stl"
            b = out / "b.stl"
            trimesh.creation.box(extents=(2.0, 2.0, 2.0)).export(a)
            trimesh.creation.box(extents=(2.0, 2.0, 2.0)).export(b)
            definition = root / "assembly.py"
            definition.write_text(
                "from scripts.assembly_check import rotation_z\n"
                "PARTS = {'a': 'output/a.stl', 'b': 'output/b.stl'}\n"
                "STEPS = 4\n"
                "def pose(theta):\n"
                "    return {'b': rotation_z(0, (3, 0, 0))}\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "not one of the outputs refreshed"):
                check_definition_file(definition, allowed_part_paths={a})
            self.assertTrue(
                check_definition_file(definition, allowed_part_paths={a, b}).passed
            )

    def test_rejects_invalid_pose_matrix(self):
        report = check_cycle(
            self.boxes(),
            lambda _theta: {"moving": np.eye(3)},
            steps=4,
        )
        self.assertFalse(report.passed)
        self.assertTrue(any("4x4" in error for error in report.errors))

    def test_rejects_non_rigid_pose_transform(self):
        scale = np.diag((2.0, 1.0, 1.0, 1.0))
        report = check_cycle(
            self.boxes(),
            lambda _theta: {"moving": scale},
            steps=4,
        )
        self.assertFalse(report.passed)
        self.assertTrue(any("rigid" in error for error in report.errors))

    def test_rejects_non_finite_pair_thresholds(self):
        for kwargs in (
            {"min_clearance_mm": math.nan},
            {"min_clearance_mm": math.inf},
            {"max_intersection_mm3": math.nan},
            {"max_intersection_mm3": math.inf},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaisesRegex(ValueError, "finite"):
                PairRule("a", "b", **kwargs)

    def test_rejects_non_finite_numeric_tolerances(self):
        with self.assertRaisesRegex(ValueError, "finite"):
            check_cycle(self.boxes(), lambda _theta: {}, steps=4, clearance_tolerance_mm=math.nan)
        with self.assertRaisesRegex(ValueError, "finite"):
            check_cycle(
                self.boxes(),
                lambda _theta: {},
                steps=4,
                intersection_tolerance_mm3=math.inf,
            )

    def test_rejects_non_integral_sample_settings(self):
        with self.assertRaisesRegex(ValueError, "steps must be an integer"):
            check_cycle(self.boxes(), lambda _theta: {}, steps=4.5)
        with self.assertRaisesRegex(ValueError, "max_clearance_samples must be an integer"):
            check_cycle(
                self.boxes(),
                lambda _theta: {},
                steps=4,
                max_clearance_samples=12.5,
            )

    def test_definition_file_does_not_truncate_fractional_steps(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / "output"
            out.mkdir()
            trimesh.creation.box(extents=(2.0, 2.0, 2.0)).export(out / "a.stl")
            trimesh.creation.box(extents=(2.0, 2.0, 2.0)).export(out / "b.stl")
            definition = root / "assembly.py"
            definition.write_text(
                "PARTS = {'a': 'output/a.stl', 'b': 'output/b.stl'}\n"
                "STEPS = 7.5\n"
                "def pose(theta): return {}\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "steps must be an integer"):
                check_definition_file(definition)

    def test_rejects_disconnected_part_mesh(self):
        first = trimesh.creation.box(extents=(1.0, 1.0, 1.0))
        second = trimesh.creation.box(extents=(1.0, 1.0, 1.0))
        second.apply_translation((3.0, 0.0, 0.0))
        disconnected = trimesh.util.concatenate((first, second))
        parts = {
            "disconnected": disconnected,
            "other": trimesh.creation.box(extents=(1.0, 1.0, 1.0)),
        }
        with self.assertRaisesRegex(ValueError, "one face-connected solid"):
            check_cycle(parts, lambda _theta: {}, steps=4)


if __name__ == "__main__":
    unittest.main()
