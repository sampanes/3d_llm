"""
G-code Profile Extractor
========================
Reverse-engineer a print "profile" from a sliced ``.gcode`` file and store it
in a normalized, machine-agnostic JSON form so different printers/slicers can
be compared side by side.

Two extraction strategies, picked automatically:

* **config_block** - Bambu Studio / OrcaSlicer write their *entire* settings
  dump into a ``; CONFIG_BLOCK_START ... ; CONFIG_BLOCK_END`` comment section.
  We read it verbatim (authoritative).
* **measured** - Cura / vanilla Marlin g-code carries no settings, so speeds
  are recovered from the actual ``G1 F...`` feedrates (bucketed by Cura's
  ``;TYPE:`` tags) and temps from ``M104/M109/M140/M190``.

Usage (standalone):
    python -m scripts.gcode_profile analyze model.gcode
    python -m scripts.gcode_profile analyze model.gcode --save profiles/p1s.json --name p1s
    python -m scripts.gcode_profile compare profiles/ender3_v2.json profiles/p1s.json
    python -m scripts.gcode_profile compare a.gcode b.gcode            # auto-analyze
    python -m scripts.gcode_profile tune profiles/p1s.json -o profiles/p1s_calm.json \
        --name p1s_calm --set speeds.outer_wall=120 --set accel.default=10000

Usage (as a library):
    from scripts.gcode_profile import analyze_gcode
    prof = analyze_gcode("model.gcode")
    print(prof.speeds["outer_wall"])
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import click

# ---------------------------------------------------------------------------
# Canonical, slicer-independent vocabulary
# ---------------------------------------------------------------------------

# Order matters: this is the row order in compare tables / printouts.
SPEED_KEYS = [
    "outer_wall",
    "inner_wall",
    "sparse_infill",
    "solid_infill",
    "top_surface",
    "initial_layer",
    "travel",
]
ACCEL_KEYS = ["default", "outer_wall", "inner_wall", "initial_layer", "travel"]
TEMP_KEYS = ["nozzle", "nozzle_initial", "bed", "bed_initial"]

# Bambu/Orca "curr_bed_type" -> the config key holding that plate's temp.
BED_TYPE_KEY = {
    "Cool Plate": "cool_plate_temp",
    "Cool Plate (SuperTack)": "supertack_plate_temp",
    "Supertack Plate": "supertack_plate_temp",
    "Engineering Plate": "eng_plate_temp",
    "High Temp Plate": "hot_plate_temp",
    "Smooth PEI Plate": "hot_plate_temp",
    "Textured PEI Plate": "textured_plate_temp",
}

# Cura ;TYPE: tag -> canonical speed key.
CURA_TYPE_TO_SPEED = {
    "WALL-OUTER": "outer_wall",
    "WALL-INNER": "inner_wall",
    "FILL": "sparse_infill",
    "SKIN": "top_surface",
}


# ---------------------------------------------------------------------------
# Data class
# ---------------------------------------------------------------------------


@dataclass
class GcodeProfile:
    """Normalized, machine-agnostic print profile."""

    name: str = ""
    machine: str = "unknown"
    slicer: str = "unknown"
    source: str = ""
    extraction: str = "measured"  # "config_block" | "measured"

    nozzle_diameter_mm: Optional[float] = None
    layer_height_mm: Optional[float] = None
    initial_layer_height_mm: Optional[float] = None
    line_width_mm: Optional[float] = None

    wall_loops: Optional[int] = None
    top_layers: Optional[int] = None
    bottom_layers: Optional[int] = None
    infill_density: Optional[str] = None
    infill_pattern: Optional[str] = None

    speeds: dict = field(default_factory=dict)        # mm/s
    accel: dict = field(default_factory=dict)         # mm/s^2
    temps: dict = field(default_factory=dict)         # deg C
    filament: dict = field(default_factory=dict)
    info: dict = field(default_factory=dict)          # est time, layers, bbox...
    notes: list[str] = field(default_factory=list)

    def summary_dict(self) -> dict:
        """Flat dict suitable for JSON serialization (stable key order)."""
        return {
            "name": self.name,
            "machine": self.machine,
            "slicer": self.slicer,
            "source": self.source,
            "extraction": self.extraction,
            "nozzle_diameter_mm": self.nozzle_diameter_mm,
            "layer_height_mm": self.layer_height_mm,
            "initial_layer_height_mm": self.initial_layer_height_mm,
            "line_width_mm": self.line_width_mm,
            "wall_loops": self.wall_loops,
            "top_layers": self.top_layers,
            "bottom_layers": self.bottom_layers,
            "infill_density": self.infill_density,
            "infill_pattern": self.infill_pattern,
            "speeds_mm_s": self.speeds,
            "accel_mm_s2": self.accel,
            "temps_c": self.temps,
            "filament": self.filament,
            "info": self.info,
            "notes": self.notes,
        }

    def save(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.summary_dict(), indent=2), encoding="utf-8")
        return path

    @classmethod
    def from_dict(cls, d: dict) -> "GcodeProfile":
        return cls(
            name=d.get("name", ""),
            machine=d.get("machine", "unknown"),
            slicer=d.get("slicer", "unknown"),
            source=d.get("source", ""),
            extraction=d.get("extraction", "measured"),
            nozzle_diameter_mm=d.get("nozzle_diameter_mm"),
            layer_height_mm=d.get("layer_height_mm"),
            initial_layer_height_mm=d.get("initial_layer_height_mm"),
            line_width_mm=d.get("line_width_mm"),
            wall_loops=d.get("wall_loops"),
            top_layers=d.get("top_layers"),
            bottom_layers=d.get("bottom_layers"),
            infill_density=d.get("infill_density"),
            infill_pattern=d.get("infill_pattern"),
            speeds=dict(d.get("speeds_mm_s", {})),
            accel=dict(d.get("accel_mm_s2", {})),
            temps=dict(d.get("temps_c", {})),
            filament=dict(d.get("filament", {})),
            info=dict(d.get("info", {})),
            notes=list(d.get("notes", [])),
        )


# ---------------------------------------------------------------------------
# Small parse helpers
# ---------------------------------------------------------------------------


def _f(val: Optional[str]) -> Optional[float]:
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _i(val: Optional[str]) -> Optional[int]:
    f = _f(val)
    return int(round(f)) if f is not None else None


def _round(val: Optional[float], n: int = 1) -> Optional[float]:
    return round(val, n) if isinstance(val, (int, float)) else None


# ---------------------------------------------------------------------------
# Extraction
# ---------------------------------------------------------------------------


def analyze_gcode(path: str | Path, name: Optional[str] = None) -> GcodeProfile:
    """Parse a g-code file into a normalized :class:`GcodeProfile`."""
    path = Path(path)
    text = path.read_text(errors="ignore")
    lines = text.splitlines()
    head = "\n".join(lines[:8])

    if "CONFIG_BLOCK_START" in text or "BambuStudio" in head or "OrcaSlicer" in head:
        prof = _from_config_block(lines)
    else:
        prof = _from_measured(lines)

    prof.source = path.name
    prof.name = name or path.stem
    return prof


def _parse_config_block(lines: list[str]) -> dict:
    cfg: dict[str, str] = {}
    inside = False
    for line in lines:
        if "CONFIG_BLOCK_START" in line:
            inside = True
            continue
        if "CONFIG_BLOCK_END" in line:
            break
        if inside and line.startswith(";") and " = " in line:
            key, _, value = line[1:].partition(" = ")
            cfg[key.strip()] = value.strip()
    return cfg


def _from_config_block(lines: list[str]) -> GcodeProfile:
    cfg = _parse_config_block(lines)
    p = GcodeProfile(extraction="config_block")

    # Identity
    p.machine = cfg.get("printer_model") or cfg.get("printer_settings_id", "unknown")
    ver = next((ln[2:].strip() for ln in lines[:8] if "BambuStudio" in ln
                or "OrcaSlicer" in ln), "")
    p.slicer = ver or "BambuStudio/Orca"

    # Quality
    p.nozzle_diameter_mm = _f(cfg.get("nozzle_diameter"))
    p.layer_height_mm = _f(cfg.get("layer_height"))
    p.initial_layer_height_mm = _f(cfg.get("initial_layer_print_height"))
    p.line_width_mm = _f(cfg.get("line_width"))
    p.wall_loops = _i(cfg.get("wall_loops"))
    p.top_layers = _i(cfg.get("top_shell_layers"))
    p.bottom_layers = _i(cfg.get("bottom_shell_layers"))
    p.infill_density = cfg.get("sparse_infill_density")
    p.infill_pattern = cfg.get("sparse_infill_pattern")

    # Speeds (mm/s)
    p.speeds = {
        "outer_wall": _f(cfg.get("outer_wall_speed")),
        "inner_wall": _f(cfg.get("inner_wall_speed")),
        "sparse_infill": _f(cfg.get("sparse_infill_speed")),
        "solid_infill": _f(cfg.get("internal_solid_infill_speed")),
        "top_surface": _f(cfg.get("top_surface_speed")),
        "initial_layer": _f(cfg.get("initial_layer_speed")),
        "travel": _f(cfg.get("travel_speed")),
    }

    # Acceleration (mm/s^2). 0 in Bambu means "fall back to default".
    def _accel(key: str) -> Optional[float]:
        v = _f(cfg.get(key))
        return v if v else None

    p.accel = {
        "default": _accel("default_acceleration"),
        "outer_wall": _accel("outer_wall_acceleration"),
        "inner_wall": _accel("inner_wall_acceleration"),
        "initial_layer": _accel("initial_layer_acceleration"),
        "travel": _accel("travel_acceleration"),
    }

    # Temps. Resolve the active bed plate.
    bed_type = cfg.get("curr_bed_type", "")
    bed_key = BED_TYPE_KEY.get(bed_type, "hot_plate_temp")
    p.temps = {
        "nozzle": _f(cfg.get("nozzle_temperature")),
        "nozzle_initial": _f(cfg.get("nozzle_temperature_initial_layer")),
        "bed": _f(cfg.get(bed_key)),
        "bed_initial": _f(cfg.get(f"{bed_key}_initial_layer")) or _f(cfg.get(bed_key)),
    }

    p.filament = {
        "type": cfg.get("filament_type"),
        "diameter_mm": _f(cfg.get("filament_diameter")),
        "flow_ratio": _f(cfg.get("filament_flow_ratio")),
        "max_volumetric_speed": _f(cfg.get("filament_max_volumetric_speed")),
    }

    # Header info (printing time / layers).
    for ln in lines[:8]:
        if "printing time" in ln:
            p.info["time"] = ln.split(":", 1)[1].strip()
        if "total layer number" in ln:
            p.info["layers"] = _i(ln.split(":", 1)[1])
    if bed_type:
        p.info["bed_plate"] = bed_type
    return p


def _from_measured(lines: list[str]) -> GcodeProfile:
    p = GcodeProfile(extraction="measured")

    # Identity / header (Cura style)
    for ln in lines[:30]:
        if "Generated with" in ln:
            p.slicer = ln.split("Generated with", 1)[1].strip()
        if ln.startswith(";Layer height:"):
            p.layer_height_mm = _f(ln.split(":", 1)[1])
        if ln.startswith(";TIME:"):
            secs = _i(ln.split(":", 1)[1])
            if secs:
                p.info["time"] = f"{secs // 3600}h {secs % 3600 // 60}m {secs % 60}s"
        if ln.startswith(";LAYER_COUNT:"):
            p.info["layers"] = _i(ln.split(":", 1)[1])
        if ln.startswith(";Filament used:"):
            p.info["filament_used"] = ln.split(":", 1)[1].strip()
    if p.slicer == "unknown" and any(";FLAVOR:Marlin" in ln for ln in lines[:5]):
        p.slicer = "Marlin (slicer unknown)"
    p.machine = "Marlin printer (measured)"

    # Single pass over motion.
    cur_type: Optional[str] = None
    feed: Optional[float] = None  # mm/min
    in_first_layer = False
    prev_e: Optional[float] = None
    type_feed: dict[str, set] = {}
    first_layer_feeds: set = set()
    travel_feeds: set = set()
    nozzle_temps: set = set()
    bed_temps: set = set()
    accel_default: set = set()
    accel_travel: set = set()
    move_re = re.compile(r"([XYEF])(-?\d*\.?\d+)")

    for line in lines:
        if line.startswith(";TYPE:"):
            cur_type = line[6:].strip()
            continue
        if line.startswith(";LAYER:"):
            in_first_layer = line.strip() == ";LAYER:0"
            continue
        if not line or line[0] == ";":
            continue

        code = line[:4]
        if code.startswith(("M104", "M109")):
            m = re.search(r"S(\d+)", line)
            if m and int(m.group(1)) > 0:
                nozzle_temps.add(int(m.group(1)))
        elif code.startswith(("M140", "M190")):
            m = re.search(r"S(\d+)", line)
            if m and int(m.group(1)) > 0:
                bed_temps.add(int(m.group(1)))
        elif code.startswith("M204"):
            for letter, store in (("P", accel_default), ("S", accel_default),
                                  ("T", accel_travel)):
                m = re.search(rf"{letter}(\d+)", line)
                if m:
                    store.add(int(m.group(1)))
        elif line[:2] in ("G0", "G1"):
            d = {k: float(v) for k, v in move_re.findall(line)}
            if "F" in d:
                feed = d["F"]
            has_xy = "X" in d or "Y" in d
            extruding = "E" in d and prev_e is not None and d["E"] > prev_e + 1e-6
            if has_xy and feed:
                if extruding and cur_type:
                    type_feed.setdefault(cur_type, set()).add(round(feed))
                    if in_first_layer:
                        first_layer_feeds.add(round(feed))
                elif not extruding:
                    travel_feeds.add(round(feed))
            if "E" in d:
                prev_e = d["E"]

    def top_speed(feeds: set) -> Optional[float]:
        return _round(max(feeds) / 60.0) if feeds else None

    p.speeds = {k: None for k in SPEED_KEYS}
    for cura_type, feeds in type_feed.items():
        key = CURA_TYPE_TO_SPEED.get(cura_type)
        if key:
            p.speeds[key] = top_speed(feeds)
    p.speeds["travel"] = top_speed(travel_feeds)
    # First-layer speed = slowest extrusion on layer 0 (Cura slows it down).
    if first_layer_feeds:
        p.speeds["initial_layer"] = _round(min(first_layer_feeds) / 60.0)

    p.accel = {k: None for k in ACCEL_KEYS}
    if accel_default:
        p.accel["default"] = float(max(accel_default))
    if accel_travel:
        p.accel["travel"] = float(max(accel_travel))

    p.temps = {
        "nozzle": float(max(nozzle_temps)) if nozzle_temps else None,
        "nozzle_initial": None,
        "bed": float(max(bed_temps)) if bed_temps else None,
        "bed_initial": None,
    }
    p.filament = {"type": None, "diameter_mm": 1.75,
                  "flow_ratio": None, "max_volumetric_speed": None}

    p.notes.append(
        "Speeds/temps MEASURED from motion (no settings block in this g-code). "
        "Speeds are top commanded feedrate per feature; 'top_surface' is Cura's "
        "SKIN (top+bottom); 'solid_infill' is not distinguished by Cura."
    )
    if not accel_default:
        p.notes.append("No M204 in file -> acceleration is the firmware default.")
    return p


# ---------------------------------------------------------------------------
# Rich output
# ---------------------------------------------------------------------------


def _fmt(v) -> str:
    if v is None:
        return "-"
    if isinstance(v, float):
        return f"{v:g}"
    return str(v)


def print_profile(p: GcodeProfile) -> None:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel

    console = Console()
    console.print(
        Panel(
            f"[bold]{p.name}[/]\n{p.machine}  |  {p.slicer}\n"
            f"source: {p.source}  |  extraction: [cyan]{p.extraction}[/]",
            title="G-code Profile",
        )
    )

    q = Table(title="Quality", show_header=False)
    q.add_column("k", style="cyan")
    q.add_column("v")
    q.add_row("Nozzle", f"{_fmt(p.nozzle_diameter_mm)} mm")
    q.add_row("Layer height", f"{_fmt(p.layer_height_mm)} mm "
              f"(first {_fmt(p.initial_layer_height_mm)})")
    q.add_row("Line width", f"{_fmt(p.line_width_mm)} mm")
    q.add_row("Walls", _fmt(p.wall_loops))
    q.add_row("Top / bottom", f"{_fmt(p.top_layers)} / {_fmt(p.bottom_layers)}")
    q.add_row("Infill", f"{_fmt(p.infill_density)} {_fmt(p.infill_pattern)}")
    console.print(q)

    s = Table(title="Speeds (mm/s)")
    s.add_column("Feature", style="cyan")
    s.add_column("Speed", justify="right")
    for k in SPEED_KEYS:
        s.add_row(k, _fmt(p.speeds.get(k)))
    console.print(s)

    a = Table(title="Acceleration (mm/s^2) / Temps (C) / Filament", show_header=False)
    a.add_column("k", style="cyan")
    a.add_column("v")
    a.add_row("accel default", _fmt(p.accel.get("default")))
    a.add_row("accel outer/inner", f"{_fmt(p.accel.get('outer_wall'))} / "
              f"{_fmt(p.accel.get('inner_wall'))}")
    a.add_row("nozzle / bed", f"{_fmt(p.temps.get('nozzle'))} / "
              f"{_fmt(p.temps.get('bed'))}")
    a.add_row("filament", f"{_fmt(p.filament.get('type'))} "
              f"d{_fmt(p.filament.get('diameter_mm'))} "
              f"maxvol {_fmt(p.filament.get('max_volumetric_speed'))}")
    if p.info:
        a.add_row("info", "  ".join(f"{k}={v}" for k, v in p.info.items()))
    console.print(a)

    for n in p.notes:
        console.print(f"[yellow]note:[/] {n}")


def print_comparison(profiles: list[GcodeProfile]) -> None:
    from rich.console import Console
    from rich.table import Table

    console = Console()
    t = Table(title="Profile comparison", show_lines=False)
    t.add_column("Field", style="cyan", no_wrap=True)
    for p in profiles:
        t.add_column(p.name, justify="right")

    def row(label, getter):
        t.add_row(label, *[_fmt(getter(p)) for p in profiles])

    row("machine", lambda p: p.machine)
    row("layer height", lambda p: p.layer_height_mm)
    row("walls", lambda p: p.wall_loops)
    row("infill", lambda p: p.infill_density)
    t.add_section()
    for k in SPEED_KEYS:
        row(f"speed {k}", lambda p, k=k: p.speeds.get(k))
    t.add_section()
    row("accel default", lambda p: p.accel.get("default"))
    row("nozzle C", lambda p: p.temps.get("nozzle"))
    row("bed C", lambda p: p.temps.get("bed"))
    console.print(t)


def _load(item: str) -> GcodeProfile:
    """Accept either a saved .json profile or a raw .gcode to analyze."""
    path = Path(item)
    if path.suffix.lower() == ".json":
        return GcodeProfile.from_dict(json.loads(path.read_text(encoding="utf-8")))
    return analyze_gcode(path)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


@click.group("gcode-profile")
def cli():
    """Reverse-engineer print profiles from sliced g-code."""


@cli.command("analyze")
@click.argument("gcode_file", type=click.Path(exists=True))
@click.option("--name", default=None, help="Profile name (default: filename stem)")
@click.option("--save", "save_path", default=None, type=click.Path(),
              help="Write normalized profile JSON here")
@click.option("--json", "as_json", is_flag=True, help="Print JSON instead of a table")
def analyze_cmd(gcode_file, name, save_path, as_json):
    """Extract a normalized profile from one g-code file."""
    prof = analyze_gcode(gcode_file, name=name)
    if as_json:
        click.echo(json.dumps(prof.summary_dict(), indent=2))
    else:
        print_profile(prof)
    if save_path:
        out = prof.save(save_path)
        click.echo(f"Saved profile -> {out}")


@cli.command("compare")
@click.argument("items", nargs=-1, required=True, type=click.Path(exists=True))
def compare_cmd(items):
    """Compare profiles side by side (.json profiles or .gcode files)."""
    profiles = [_load(it) for it in items]
    print_comparison(profiles)


@cli.command("tune")
@click.argument("base_json", type=click.Path(exists=True))
@click.option("-o", "--output", "output", required=True, type=click.Path(),
              help="Where to write the tuned profile")
@click.option("--name", default=None, help="Name for the tuned profile")
@click.option("--set", "overrides", multiple=True,
              help="Dotted override, e.g. speeds.outer_wall=120 or accel.default=10000")
def tune_cmd(base_json, output, name, overrides):
    """Derive a tuned variant from a base profile via dotted overrides."""
    prof = GcodeProfile.from_dict(json.loads(Path(base_json).read_text(encoding="utf-8")))
    section_map = {"speeds": prof.speeds, "accel": prof.accel, "temps": prof.temps,
                   "filament": prof.filament}
    for ov in overrides:
        key, _, raw = ov.partition("=")
        section, _, leaf = key.partition(".")
        target = section_map.get(section)
        if target is None or not leaf:
            raise click.BadParameter(f"unknown override target: {key}")
        target[leaf] = _f(raw) if _f(raw) is not None else raw
    if name:
        prof.name = name
    prof.notes.append(f"Tuned from {Path(base_json).name}: "
                      + ", ".join(overrides))
    out = prof.save(output)
    click.echo(f"Saved tuned profile -> {out}")
    print_profile(prof)


if __name__ == "__main__":
    cli()
