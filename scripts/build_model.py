"""
build_model - run a model folder end-to-end: generate, validate, preview
=========================================================================
The reproducible unit of work in this repo is a *model folder*::

    models/<name>/
        spec.md       what was asked for, in plain language + dimensions
        params.json   every tunable number (model.py reads this)
        model.py      generator script -> writes STL(s) into output/
        assembly.py   optional full-cycle moving-part definition
        output/       model.stl, report.json, *_preview.png  (generated)

This runner executes ``model.py``, then validates every STL it produced
in this invocation, renders preview contact sheets, and (when present) sweeps
``assembly.py`` through its full cycle, writing ``output/report.json``.
Pre-existing STL files that were not refreshed are ignored.
Every STL must be one connected body, except those named in params.json
``multi_body``: a map from STL stem to the reason it is several pieces, e.g.
``{"deck_inlay": "separate gold islands"}``.
Exit code is non-zero if generation, static validation, or assembly validation fails.

Usage:
    python -m scripts.build_model models/organ_coral
    python -m scripts.build_model models/organ_coral --skip-preview
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import click

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _file_signature(path: Path) -> tuple[int, int]:
    """Cheap proof that a generated file changed during this invocation."""

    stat = path.stat()
    return stat.st_mtime_ns, stat.st_size


def _write_report(path: Path, report: dict) -> None:
    """Persist the current build state so an older success cannot survive."""

    path.write_text(json.dumps(report, indent=2), encoding="utf-8")


def _record_failure(report_path: Path, report: dict, message: str) -> None:
    report["status"] = "failed"
    report["passed"] = False
    report.setdefault("errors", []).append(message)
    _write_report(report_path, report)


def _load_params_contract(path: Path) -> tuple[dict, bool, dict[str, str]]:
    """Read params.json; return it, the moving-assembly flag and the multi-body map."""

    try:
        params = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not read valid JSON from {path.name}: {exc}") from exc
    if not isinstance(params, dict):
        raise ValueError("params.json must contain a JSON object")
    moving = params.get("moving_assembly", False)
    if not isinstance(moving, bool):
        raise ValueError("params.json moving_assembly must be true or false")
    multi_body = params.get("multi_body", {})
    if not isinstance(multi_body, dict) or not all(
        isinstance(k, str) and isinstance(v, str) and v.strip()
        for k, v in multi_body.items()
    ):
        raise ValueError(
            "params.json multi_body must map STL stems to a reason, "
            'e.g. {"deck_inlay": "separate gold islands"}'
        )
    return params, moving, multi_body


@click.command("build-model")
@click.argument("model_dir", type=click.Path(exists=True, file_okay=False))
@click.option("--skip-preview", is_flag=True, help="Skip PNG preview rendering")
@click.option("--skip-validation", is_flag=True, help="Skip STL validation")
@click.option("--timeout", default=900, type=int, help="model.py timeout in seconds")
def cli(model_dir: str, skip_preview: bool, skip_validation: bool, timeout: int):
    """Run MODEL_DIR/model.py, then validate + preview everything it produced."""
    model_dir_p = Path(model_dir).resolve()
    model_py = model_dir_p / "model.py"
    missing = [name for name in ("spec.md", "params.json", "model.py") if not (model_dir_p / name).is_file()]
    if missing:
        raise click.ClickException(
            f"{model_dir_p} is not a complete model folder; missing: {', '.join(missing)}"
        )

    out_dir = model_dir_p / "output"
    out_dir.mkdir(exist_ok=True)
    report_path = out_dir / "report.json"
    assembly_report_path = out_dir / "assembly_report.json"
    assembly_py = model_dir_p / "assembly.py"
    try:
        report_model_dir = str(model_dir_p.relative_to(PROJECT_ROOT))
    except ValueError:
        report_model_dir = str(model_dir_p)
    report: dict = {
        "model_dir": report_model_dir,
        "status": "running",
        "passed": False,
        "build_seconds": None,
        "stale_stls_ignored": [],
        "stls": [],
        "assembly": {
            "present": assembly_py.is_file(),
            "checked": False,
            "required": False,
        },
        "errors": [],
    }
    _write_report(report_path, report)
    if assembly_py.is_file() or assembly_report_path.is_file():
        _write_report(
            assembly_report_path,
            {
                "passed": False,
                "status": "running" if assembly_py.is_file() else "not_applicable",
                "present": assembly_py.is_file(),
                "errors": [],
            },
        )

    try:
        _, moving_assembly, multi_body = _load_params_contract(model_dir_p / "params.json")
    except ValueError as exc:
        _record_failure(report_path, report, str(exc))
        raise click.ClickException(str(exc)) from exc
    report["assembly"]["required"] = moving_assembly
    _write_report(report_path, report)
    if moving_assembly and not assembly_py.is_file():
        message = "params.json declares moving_assembly=true, but assembly.py is missing"
        _record_failure(report_path, report, message)
        raise click.ClickException(message)

    before = {path.resolve(): _file_signature(path) for path in out_dir.glob("*.stl")}

    click.echo(f"== Running {model_py.relative_to(PROJECT_ROOT) if model_py.is_relative_to(PROJECT_ROOT) else model_py}")
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(
            [sys.executable, str(model_py)],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        message = f"model.py timed out after {timeout} seconds"
        _record_failure(report_path, report, message)
        raise click.ClickException(message) from exc
    elapsed = time.perf_counter() - t0
    report["build_seconds"] = round(elapsed, 1)
    if proc.stdout.strip():
        click.echo(proc.stdout.rstrip())
    if proc.returncode != 0:
        click.echo(proc.stderr.rstrip())
        message = f"model.py failed (exit {proc.returncode})"
        _record_failure(report_path, report, message)
        raise click.ClickException(message)
    click.echo(f"== model.py finished in {elapsed:.1f}s")

    all_stls = sorted(path.resolve() for path in out_dir.glob("*.stl"))
    stls = [path for path in all_stls if path not in before or _file_signature(path) != before[path]]
    stale_stls = [path for path in all_stls if path not in stls]
    if not stls:
        detail = f"; ignored {len(stale_stls)} stale STL(s)" if stale_stls else ""
        message = f"model.py produced no new or updated STL files in {out_dir}{detail}"
        report["stale_stls_ignored"] = [path.name for path in stale_stls]
        _record_failure(report_path, report, message)
        raise click.ClickException(message)

    report["stale_stls_ignored"] = [path.name for path in stale_stls]
    all_pass = True
    unknown = sorted(set(multi_body) - {path.stem for path in all_stls})
    if unknown:
        click.echo(f"  [!] params.json multi_body names no STL: {', '.join(unknown)}")

    for stl in stls:
        entry: dict = {"file": stl.name}
        if not skip_validation:
            from scripts.validate_stl import validate_stl

            v = validate_stl(stl, allow_multi_body=stl.stem in multi_body)
            entry["validation"] = v.summary_dict()
            if stl.stem in multi_body:
                entry["multi_body"] = multi_body[stl.stem]
            status = "PASS" if v.passed else "FAIL"
            if not v.passed:
                all_pass = False
            size = v.bbox_size
            click.echo(
                f"  {stl.name}: {status}  "
                f"({size[0]:.1f} x {size[1]:.1f} x {size[2]:.1f} mm, "
                f"{v.triangle_count:,} tris, watertight={v.is_watertight}"
                + (f", {v.component_count} bodies" if v.component_count != 1 else "")
                + ")"
            )
            if not v.passed:
                for error in v.errors:
                    click.echo(f"    - {error}")
        if not skip_preview:
            from scripts.mesh_preview import render_preview

            png = render_preview(stl, out_path=out_dir / f"{stl.stem}_preview.png")
            entry["preview"] = Path(png).name
            click.echo(f"  preview -> {png}")
        report["stls"].append(entry)

    if assembly_py.is_file():
        click.echo(f"== Sweeping moving assembly from {assembly_py.name}")
        try:
            from scripts.assembly_check import check_definition_file

            assembly = check_definition_file(assembly_py, allowed_part_paths=set(stls))
            assembly_data = assembly.summary_dict()
            report["assembly"] = {
                "present": True,
                "checked": True,
                "required": moving_assembly,
                **assembly_data,
            }
            assembly_report_path.write_text(json.dumps(assembly_data, indent=2), encoding="utf-8")
            for pair in assembly.pairs:
                status = "PASS" if pair.passed else "FAIL"
                click.echo(
                    f"  {pair.a}/{pair.b}: {status}  clearance={pair.min_clearance_mm:.3f} mm, "
                    f"intersection={pair.max_intersection_mm3:.6g} mm^3"
                )
            click.echo(f"  assembly report -> {assembly_report_path}")
            if not assembly.passed:
                all_pass = False
        except Exception as exc:
            all_pass = False
            assembly_data = {"passed": False, "errors": [str(exc)]}
            report["assembly"] = {
                "present": True,
                "checked": True,
                "required": moving_assembly,
                **assembly_data,
            }
            assembly_report_path.write_text(json.dumps(assembly_data, indent=2), encoding="utf-8")
            click.echo(f"  assembly: FAIL  {exc}")

    report["passed"] = all_pass
    report["status"] = "passed" if all_pass else "failed"
    _write_report(report_path, report)
    click.echo(f"== report -> {report_path}")

    if not all_pass:
        raise click.ClickException("One or more model checks failed")
    click.echo("== ALL CHECKS PASSED")


if __name__ == "__main__":
    cli()
