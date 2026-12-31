# <Model name>

## Request (plain language)

<What was asked for, in the user's words. Link reference images in refs/ if any.>

## Hard dimensional requirements

| Dimension | Value | Tolerance | Where enforced |
|---|---|---|---|
| Width (X) | 40.0 mm | ±0.5 | rounded_box size |
| Depth (Y) | 30.0 mm | ±0.5 | rounded_box size |
| Height (Z) | 20.0 mm | ±0.5 | rounded_box size |

## Look & feel

- <Bullet list of the qualitative goals — what should the preview look like?>

## Moving assembly (delete this section for a static model)

Describe one complete input cycle and the solved relationship between every
moving part. Do not infer motion from a single assembly preview.

| Part | Fixed/moving axis | Motion over one input cycle | Hardware / calibrated fit |
|---|---|---|---|
| `<driver>` | `<axis location and direction>` | `<0..360 deg>` | `<shaft/bearing/pin and measured feature>` |
| `<follower>` | `<axis location and direction>` | `<ratio, dwell, or travel>` | `<running clearance>` |

`assembly.py` is required for a moving model. It defines `PARTS`,
`pose(angle_rad)`, the complete checked `PAIRS` set using
`PairRule(a, b, min_clearance_mm)`, and `STEPS`. List intentional exclusions
here; a surface-contact pair can use 0 mm minimum clearance but must still have
zero intersection volume.

Set `"moving_assembly": true` in `params.json`. The build will then fail
closed if `assembly.py` is missing or if `PARTS` refers to an STL that was not
refreshed by the current generator run.

| Checked pair | Minimum clearance | Intended contact / exclusion rationale |
|---|---:|---|
| `<driver>` / `<plate>` | 0.25 mm | forbidden contact |
| `<gear_1>` / `<gear_2>` | 0.00 mm | intended tooth-surface contact; no overlap |

Reproduce the motion check directly with:

```cmd
.venv\Scripts\python -m scripts.assembly_check models\<name>\assembly.py
```

Use `docs/mechanisms.md` for gear/Geneva rules and qualified fit starting
points. Hardware fits and backlash belong in `params.json` only after a coupon
has calibrated them for the target printer, material, and orientation.

## Print notes

- Orientation: flat base on bed. Material: PLA.
- Supports by printable: `<part>: none / build-plate-only / required`.
- Canonical minimum wall/ordinary feature: 1.2 mm for a 0.4 mm nozzle.
- Fit/backlash coupons: `<coupon and measured result, or not applicable>`.
- Critical through-openings: inspect with `scripts.holemap`, or not applicable.

## Reproduce / vary

```
.venv\Scripts\python -m scripts.build_model models\<name>
```

Change `params.json` and rebuild; same seed + params = same STL.
If `assembly.py` exists, `build_model` also runs the full-cycle assembly check.
