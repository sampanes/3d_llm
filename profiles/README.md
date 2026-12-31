# Printer profiles (reverse-engineered from g-code)

Normalized, machine-agnostic print profiles extracted from sliced `.gcode`
with `scripts/gcode_profile.py`. The JSON files here are the **source of
truth**; regenerate them any time from a representative g-code file.

Two ways the data is recovered, picked automatically:

| Slicer | How | Fidelity |
|---|---|---|
| **Bambu Studio / Orca** | Reads the `; CONFIG_BLOCK ... ` settings dump the slicer embeds | Exact (every setting verbatim) |
| **Cura / vanilla Marlin** | **Measures** speeds from real `G1 F...` feedrates (bucketed by Cura's `;TYPE:` tags) and temps from `M104/M109/M140/M190` | As-printed (no settings block exists) |

## The profiles

| File | Machine | Source g-code |
|---|---|---|
| `p1s.json` | Bambu Lab P1S | `P1S_3DBenchy by Creative Tools_PLA.gcode` (stock 0.20 Standard, 0.25 mm) |
| `ender3_v2.json` | Creality Ender-3 V2 | a sliced sample part (Cura 5.3) |
| `p1s_calm.json` | Bambu Lab P1S (tuned) | derived from `p1s.json` -- quieter/safer speeds |

## Side by side

| Field | Ender-3 V2 | P1S (stock) | P1S calm |
|---|---:|---:|---:|
| layer height (mm) | 0.20 | 0.25 | 0.25 |
| walls / infill | -- / -- | 3 / 15% | 3 / 15% |
| **outer wall** (mm/s) | 22 | **160** | 120 |
| **inner wall** (mm/s) | 25 | **500** | 200 |
| **sparse infill** (mm/s) | 40 | **500** | 250 |
| solid infill (mm/s) | -- | 120 | 100 |
| top surface (mm/s) | 16 | 80 | 70 |
| initial layer (mm/s) | 15 | 150 | 100 |
| travel (mm/s) | 150 | 500 | 350 |
| **acceleration** (mm/s^2) | ~firmware default | **20 000** | 10 000 |
| nozzle / bed ( degC) | 215 / 50 | 220 / 55 | 220 / 55 |
| max volumetric (mm^3/s) | n/a | 99 (uncapped) | 15 |

## Why the Bambu benchy felt fast

The P1S runs everything the eye can't see at warp speed: **inner walls and
infill at 500 mm/s (~20x the Ender) and acceleration at 20 000 mm/s^2 (~40x)**.
Only the *outer* wall is reined in to 160 mm/s for surface quality. That's the
whole Bambu design philosophy -- hide the speed in the invisible parts. Nothing
was wrong with the print; it's just a much faster machine.

### `p1s_calm` -- what changed and why

`p1s_calm` is a descriptive spec of a quieter, more conservative P1S setup
(type these into Bambu Studio; this repo doesn't slice). Levers, in order of
impact:

- **`max_volumetric_speed` 99 -> 15 mm^3/s** -- the real safety lever. It caps how
  fast plastic can actually be pushed regardless of the speed numbers, so it
  prevents under-extrusion when walls/infill are aggressive. 15 mm^3/s is a safe
  ceiling for standard PLA.
- **acceleration 20 000 -> 10 000** -- the biggest source of the "violent" feel
  and ringing/ghosting; halving it calms motion and noise a lot.
- **speeds** cut to roughly Bambu's "Silent"-ish range: outer 120, inner 200,
  infill 250, travel 350, first layer 100 (better bed adhesion).

This still prints far faster than the Ender, just without the white-knuckle
acceleration.

> Note: the Ender g-code carries **no settings block**, so its numbers are
> *measured* and reflect that one slice. Across several files from that printer the
> stable values are infill 40, travel 150, bed 50, skin ~16-18 mm/s, while
> outer/inner wall (22-40) and nozzle (208-215) were hand-tweaked per project.

## Using the tool

```cmd
:: Inspect any g-code (auto-detects Bambu vs Cura)
.venv\Scripts\python -m scripts.gcode_profile analyze "path\to\file.gcode"

:: Save a normalized profile
.venv\Scripts\python -m scripts.gcode_profile analyze file.gcode --name myprof --save profiles\myprof.json

:: Compare profiles or raw g-code, side by side
.venv\Scripts\python -m scripts.gcode_profile compare profiles\ender3_v2.json profiles\p1s.json profiles\p1s_calm.json

:: Derive a tuned variant via dotted overrides
.venv\Scripts\python -m scripts.gcode_profile tune profiles\p1s.json -o profiles\p1s_calm.json --name p1s_calm ^
    --set speeds.outer_wall=120 --set accel.default=10000 --set filament.max_volumetric_speed=15
```
