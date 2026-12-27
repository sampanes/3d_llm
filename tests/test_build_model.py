"""Regression tests for the reproducible model-folder build contract."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

import trimesh
from click.testing import CliRunner

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.build_model import cli  # noqa: E402


class BuildModelTests(unittest.TestCase):
    def setUp(self):
        self.runner = CliRunner()

    @staticmethod
    def complete_folder(root: Path, model_source: str) -> None:
        (root / "spec.md").write_text("# Test model\n", encoding="utf-8")
        (root / "params.json").write_text("{}\n", encoding="utf-8")
        (root / "model.py").write_text(model_source, encoding="utf-8")

    def test_requires_spec_params_and_generator(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.runner.invoke(cli, [tmp, "--skip-preview", "--skip-validation"])
            self.assertNotEqual(result.exit_code, 0)
            self.assertIn("spec.md", result.output)
            self.assertIn("params.json", result.output)
            self.assertIn("model.py", result.output)

    def test_stale_output_cannot_make_noop_generator_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / "output"
            out.mkdir()
            trimesh.creation.box(extents=(1.0, 1.0, 1.0)).export(out / "old.stl")
            (out / "report.json").write_text(
                json.dumps({"passed": True, "status": "passed"}), encoding="utf-8"
            )
            self.complete_folder(root, "# Intentionally produces nothing.\n")
            result = self.runner.invoke(cli, [str(root), "--skip-preview", "--skip-validation"])
            self.assertNotEqual(result.exit_code, 0)
            self.assertIn("no new or updated STL", result.output)
            self.assertIn("ignored 1 stale STL", result.output)
            report = json.loads((out / "report.json").read_text(encoding="utf-8"))
            self.assertFalse(report["passed"])
            self.assertEqual(report["status"], "failed")
            self.assertTrue(any("no new or updated STL" in error for error in report["errors"]))

    def test_report_contains_only_fresh_stls_and_names_stale_ones(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / "output"
            out.mkdir()
            trimesh.creation.box(extents=(1.0, 1.0, 1.0)).export(out / "old.stl")
            self.complete_folder(
                root,
                "from pathlib import Path\n"
                "import trimesh\n"
                "out = Path(__file__).resolve().parent / 'output'\n"
                "out.mkdir(exist_ok=True)\n"
                "trimesh.creation.box(extents=(2, 2, 2)).export(out / 'fresh.stl')\n",
            )
            result = self.runner.invoke(cli, [str(root), "--skip-preview", "--skip-validation"])
            self.assertEqual(result.exit_code, 0, result.output)
            report = json.loads((out / "report.json").read_text(encoding="utf-8"))
            self.assertEqual([entry["file"] for entry in report["stls"]], ["fresh.stl"])
            self.assertEqual(report["stale_stls_ignored"], ["old.stl"])
            self.assertTrue(report["passed"])
            self.assertEqual(report["status"], "passed")
            self.assertEqual(
                report["assembly"],
                {"present": False, "checked": False, "required": False},
            )

    def test_static_build_invalidates_leftover_assembly_success_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / "output"
            out.mkdir()
            (out / "assembly_report.json").write_text(
                json.dumps({"passed": True}), encoding="utf-8"
            )
            self.complete_folder(
                root,
                "from pathlib import Path\n"
                "import trimesh\n"
                "out = Path(__file__).resolve().parent / 'output'\n"
                "trimesh.creation.box().export(out / 'fresh.stl')\n",
            )

            result = self.runner.invoke(
                cli, [str(root), "--skip-preview", "--skip-validation"]
            )

            self.assertEqual(result.exit_code, 0, result.output)
            assembly_report = json.loads(
                (out / "assembly_report.json").read_text(encoding="utf-8")
            )
            self.assertFalse(assembly_report["passed"])
            self.assertEqual(assembly_report["status"], "not_applicable")
            self.assertFalse(assembly_report["present"])

    def test_model_local_assembly_failure_fails_build_and_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / "output"
            self.complete_folder(
                root,
                "from pathlib import Path\n"
                "import trimesh\n"
                "out = Path(__file__).resolve().parent / 'output'\n"
                "out.mkdir(exist_ok=True)\n"
                "box = trimesh.creation.box(extents=(2, 2, 2))\n"
                "box.export(out / 'a.stl')\n"
                "box.export(out / 'b.stl')\n",
            )
            (root / "assembly.py").write_text(
                "from scripts.assembly_check import rotation_z\n"
                "PARTS = {'a': 'output/a.stl', 'b': 'output/b.stl'}\n"
                "STEPS = 4\n"
                "def pose(theta):\n"
                "    return {'b': rotation_z(0, (1.5, 0, 0))}\n",
                encoding="utf-8",
            )
            result = self.runner.invoke(cli, [str(root), "--skip-preview", "--skip-validation"])
            self.assertNotEqual(result.exit_code, 0)
            self.assertIn("a/b: FAIL", result.output)
            report = json.loads((out / "report.json").read_text(encoding="utf-8"))
            self.assertFalse(report["passed"])
            self.assertFalse(report["assembly"]["passed"])
            self.assertTrue((out / "assembly_report.json").is_file())

    def test_successful_assembly_uses_only_fresh_parts_and_writes_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / "output"
            self.complete_folder(
                root,
                "from pathlib import Path\n"
                "import trimesh\n"
                "out = Path(__file__).resolve().parent / 'output'\n"
                "out.mkdir(exist_ok=True)\n"
                "box = trimesh.creation.box(extents=(2, 2, 2))\n"
                "box.export(out / 'a.stl')\n"
                "box.export(out / 'b.stl')\n",
            )
            (root / "params.json").write_text(
                json.dumps({"moving_assembly": True}), encoding="utf-8"
            )
            (root / "assembly.py").write_text(
                "from scripts.assembly_check import PairRule, rotation_z\n"
                "PARTS = {'a': 'output/a.stl', 'b': 'output/b.stl'}\n"
                "PAIRS = [PairRule('a', 'b', min_clearance_mm=1.0)]\n"
                "STEPS = 3\n"
                "def pose(theta):\n"
                "    return {'b': rotation_z(0, (4, 0, 0))}\n",
                encoding="utf-8",
            )
            result = self.runner.invoke(cli, [str(root), "--skip-preview", "--skip-validation"])
            self.assertEqual(result.exit_code, 0, result.output)
            report = json.loads((out / "report.json").read_text(encoding="utf-8"))
            self.assertTrue(report["passed"])
            self.assertEqual(report["status"], "passed")
            self.assertTrue(report["assembly"]["present"])
            self.assertTrue(report["assembly"]["checked"])
            self.assertTrue(report["assembly"]["required"])
            self.assertTrue(report["assembly"]["passed"])
            assembly_report = json.loads(
                (out / "assembly_report.json").read_text(encoding="utf-8")
            )
            self.assertTrue(assembly_report["passed"])

    def test_assembly_cannot_use_stale_parts_and_overwrites_old_success_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / "output"
            out.mkdir()
            box = trimesh.creation.box(extents=(2, 2, 2))
            box.export(out / "stale_a.stl")
            box.export(out / "stale_b.stl")
            (out / "assembly_report.json").write_text(
                json.dumps({"passed": True}), encoding="utf-8"
            )
            self.complete_folder(
                root,
                "from pathlib import Path\n"
                "import trimesh\n"
                "out = Path(__file__).resolve().parent / 'output'\n"
                "out.mkdir(exist_ok=True)\n"
                "trimesh.creation.box(extents=(1, 1, 1)).export(out / 'fresh.stl')\n",
            )
            (root / "assembly.py").write_text(
                "PARTS = {'a': 'output/stale_a.stl', 'b': 'output/stale_b.stl'}\n"
                "STEPS = 3\n"
                "def pose(theta):\n"
                "    return {}\n",
                encoding="utf-8",
            )
            result = self.runner.invoke(cli, [str(root), "--skip-preview", "--skip-validation"])
            self.assertNotEqual(result.exit_code, 0, result.output)
            report = json.loads((out / "report.json").read_text(encoding="utf-8"))
            self.assertFalse(report["passed"])
            self.assertTrue(report["assembly"]["checked"])
            assembly_report = json.loads(
                (out / "assembly_report.json").read_text(encoding="utf-8")
            )
            self.assertFalse(assembly_report["passed"])
            self.assertTrue(
                any("fresh" in error.lower() or "refreshed" in error.lower()
                    for error in assembly_report["errors"]),
                assembly_report,
            )

    def test_moving_assembly_flag_requires_definition(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.complete_folder(root, "# Must not run when the contract is incomplete.\n")
            (root / "params.json").write_text(
                json.dumps({"moving_assembly": True}), encoding="utf-8"
            )
            result = self.runner.invoke(cli, [str(root), "--skip-preview", "--skip-validation"])
            self.assertNotEqual(result.exit_code, 0)
            self.assertIn("assembly.py is missing", result.output)
            report = json.loads((root / "output" / "report.json").read_text(encoding="utf-8"))
            self.assertFalse(report["passed"])
            self.assertEqual(report["status"], "failed")
            self.assertTrue(report["assembly"]["required"])
            self.assertFalse(report["assembly"]["present"])

    def test_moving_assembly_flag_must_be_a_json_boolean(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.complete_folder(root, "# Invalid params prevent execution.\n")
            (root / "params.json").write_text(
                json.dumps({"moving_assembly": "yes"}), encoding="utf-8"
            )
            result = self.runner.invoke(cli, [str(root), "--skip-preview", "--skip-validation"])
            self.assertNotEqual(result.exit_code, 0)
            self.assertIn("must be true or false", result.output)
            report = json.loads((root / "output" / "report.json").read_text(encoding="utf-8"))
            self.assertFalse(report["passed"])
            self.assertEqual(report["status"], "failed")


    ISLANDS = (
        "from pathlib import Path\n"
        "import trimesh\n"
        "out = Path(__file__).resolve().parent / 'output'\n"
        "out.mkdir(exist_ok=True)\n"
        "a = trimesh.creation.box(extents=(2, 2, 2))\n"
        "b = a.copy(); b.apply_translation((5, 0, 0))\n"
        "trimesh.util.concatenate((a, b)).export(out / 'inlay.stl')\n"
    )

    def test_multi_body_part_fails_unless_listed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.complete_folder(root, self.ISLANDS)
            result = self.runner.invoke(cli, [str(root), "--skip-preview"])
            self.assertNotEqual(result.exit_code, 0, result.output)
            self.assertIn("2 disconnected components", result.output)

    def test_listed_multi_body_part_passes_and_records_reason(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.complete_folder(root, self.ISLANDS)
            (root / "params.json").write_text(
                json.dumps({"multi_body": {"inlay": "two separate islands"}}),
                encoding="utf-8",
            )
            result = self.runner.invoke(cli, [str(root), "--skip-preview"])
            self.assertEqual(result.exit_code, 0, result.output)
            report = json.loads((root / "output" / "report.json").read_text(encoding="utf-8"))
            self.assertTrue(report["passed"])
            self.assertEqual(report["stls"][0]["multi_body"], "two separate islands")

    def test_multi_body_needs_a_reason_per_part(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.complete_folder(root, "# Invalid params prevent execution.\n")
            for bad in (["inlay"], {"inlay": ""}, {"inlay": True}):
                (root / "params.json").write_text(json.dumps({"multi_body": bad}), encoding="utf-8")
                result = self.runner.invoke(cli, [str(root), "--skip-preview"])
                self.assertNotEqual(result.exit_code, 0)
                self.assertIn("multi_body must map", result.output)


if __name__ == "__main__":
    unittest.main()
