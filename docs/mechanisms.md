# Moving Mechanisms: Gears, Geneva Drives, Fits, and Validation

Use this guide for printed assemblies whose parts move relative to one
another: spur trains, planetary stages, Geneva drives, cams, toggles, and
similar mechanisms. Read `AGENTS.md` first; this document extends its normal
model-folder workflow with kinematic and assembly checks.

The starting values below came from one successful PLA mechanism printed with
a 0.4 mm nozzle. They are useful evidence, not universal truth. Printer,
material, layer orientation, speed, wear, and measured hardware all change a
fit. Put every fit and clearance in `params.json`, print a coupon, and record
the calibrated value in `spec.md` before committing to a long print.

## The mechanism workflow

1. **Capture the interfaces.** In `spec.md`, name every printable part, shaft,
   bearing, pin, fixed axis, intended contact, forbidden contact, motion range,
   and required clearance. Include the print orientation and support policy for
   every part.
2. **Solve the kinematics first.** Use the reusable math under `scripts.mech`
   for gear and Geneva calculations. Derive axes and ratios from shared
   parameters; never make a bad mesh appear to work by nudging one axis.
3. **Generate separate printables.** A source file may show an assembly, but
   each selected printable must export as one closed solid. For OpenSCAD, use a
   top-level `part` selector like the one in
   `templates/openscad/gear_pair_plate.scad`.
4. **Validate each static part.** Build the model folder, inspect every STL,
   and inspect every preview. Use the hole map when a window or channel must
   pass completely through a part.
5. **Validate the whole motion.** Add a model-local `assembly.py` and sweep a
   complete input cycle. A collision-free home pose proves almost nothing.
6. **Calibrate and test-print.** Print small fit/backlash coupons before the
   full assembly. Update `params.json` and `spec.md` with the measured result.

The usual commands are:

```cmd
.venv\Scripts\python -m scripts.build_model models\<name>
.venv\Scripts\python -m scripts.assembly_check models\<name>\assembly.py
.venv\Scripts\python -m scripts.holemap models\<name>\output\plate.stl models\<name>\output\plate_holemap.png --step 0.25
```

Set `"moving_assembly": true` in `params.json`. `build_model` then requires
`assembly.py`, runs it automatically, and rejects any `PARTS` STL that was not
refreshed by the current generator run. The direct assembly command is useful
while iterating on poses and pair rules.

## Gear rules

### Tooth geometry and axis placement

- Every meshing pair must use the same module and pressure angle. Parallel
  helical gears also need compatible, normally opposite, helix angles.
- For unshifted external spur gears, the nominal centre distance is
  `module * (teeth_1 + teeth_2) / 2`.
- If profile shift, helical teeth, internal gears, or spacing backlash is in
  play, use the library calculation. In BOSL2 that is `gear_dist(...)`; pass
  the same module, tooth counts, pressure angle, helix, and profile shifts used
  to generate the gears.
- A layout with a fixed centre distance may require profile shift. Solve for a
  valid tooth count and shift; do not move axes off their specified locations.
- Conventional, unshifted 20 degree full-depth pinions below about 17 teeth
  are prone to undercut. A 25 degree pressure angle or a validated positive
  profile shift can strengthen a small pinion, but either choice changes the
  mesh and must be applied consistently.
- Prefer spur gears for simple drop-in printed assemblies: they create no
  axial thrust and have no handedness. Use helical or herringbone teeth only
  when the assembly controls the additional axial and fabrication constraints.

### Ratios and direction

- An external mesh reverses direction. Two external meshes through one idler
  preserve the output direction relative to the input; the idler changes phase
  and packaging, not the magnitude of the ratio.
- For a planet carried around a fixed sun, the planet's absolute spin is
  `carrier_angle * (1 + sun_teeth / planet_teeth)`. Check the required phase at
  every detent, not only after a full revolution.
- Equally spaced planets need a compatible tooth count and phase. Validate the
  assembly condition before generating carriers or drilling axes.
- A sector gear needs teeth only over its used arc, plus run-in/run-out margin.
  Confirm the complete motion never reaches the cut end of the sector.

### Strength and backlash

- Backlash is a calibrated manufacturing allowance. The source mechanism used
  about 0.25 mm total modeled backlash as a successful PLA case study; begin
  with a coupon, not that number as a guarantee. BOSL2's per-gear `backlash`
  values add across a pair, so name parameters clearly (`backlash_each_mm` or
  `total_mesh_backlash_mm`) and do not also add spacing backlash accidentally.
- One large, thin printed wheel needed roughly 8 mm of material between its
  tooth roots and internal windows to avoid flexing out of mesh. Treat that
  **8 mm rim as a case-study starting point**, not a universal minimum. Scale
  the rim for gear diameter, module, face width, material, load, and spoke
  geometry, then test deflection.
- Share a single source of truth for gear module, pressure angle, tooth counts,
  profile shifts, backlash, and centre distance. Echo or report the derived
  distance so the value is visible in build logs.

## Geneva and intermittent motion

For a conventional `n`-slot external Geneva drive, let `amp = 180 deg / n`
be half of the star's output step and let `c` be the distance between the star
and driver axes. The ideal geometry is:

```text
crank radius a = c * sin(amp)
star entry radius R = c * cos(amp)
half engagement window gamma = 90 deg - amp
```

The pin must enter and leave the radial slot tangentially so output velocity is
zero at the dwell boundaries. A double Geneva can use counter-rotating drivers
to create dwell-push-dwell-return motion. Generate locking-disc relief by
sweeping the star through the full cycle in each driver's frame; a notch based
on one pose is not sufficient.

The reusable implementation under `scripts.mech` supplies plain and double
Geneva geometry plus sampled checks. Those 2D checks complement, but do not
replace, the 3D `assembly.py` sweep. Also verify pin length and adjacent-layer
clearance: a correct top view can still collide above or below the mechanism.

Whenever possible, derive a secondary motion geometrically from the primary
moving part (for example, a cam slot on the rocker) instead of timing a second
independent cam. Geometric coupling cannot drift out of phase.

## Empirical fit starting points

These values are from the source PLA/0.4 mm-nozzle case study. Measure the
actual hardware and print a coupon on the target printer before using them.

| Hardware or interface | Case-study printed feature | Qualification |
|---|---:|---|
| 608 bearing, nominal 22 mm OD | 21.9 mm seat | Grip only about 5 mm of bearing length; leave the rest relieved. Calibrate for the printer and material. |
| 4 mm steel pin, press fit | 4.1 mm hole | The measured rods were near 3.99 mm. Hole compensation varies substantially by printer. Short engagement only. |
| 4 mm steel pin as a long core (25-30 mm, vertical hole through a printed bolt) | 4.3 mm hole | 4.1 was far too tight over that length; hammering the pin snapped the bolt at its head. Slide it in, a dab of CA if loose. Never hammer pins into threaded parts. |
| 4 mm moving pin in Geneva slot | 4.8 mm slot | This includes running clearance; tune for surface finish, load, and wear. |
| Printed M12 x 1.75 bolt + nut (BOSL2 `threaded_rod` / `threaded_nut`) | `$slop` 0.15 | Ran smooth by hand on the first try: PLA, 0.20 mm layers, both parts printed axis-vertical. Test one pair before a batch. |
| Spur gear backlash | about 0.25 mm total | Successful case-study value only; print a mesh coupon and clarify whether the CAD parameter is per gear or total. |

**Bearing clamp rule.** Full screw tension may press on one ring of a ball bearing only:
inner ring between fixed parts, or outer ring between moving parts, never one across the
other (that drives the clamp through the balls and binds or brinells them). Shoulders and
ledges must be sized to touch a single ring (for a 608: shoulder under ~11 mm touches only
the inner ring, ledge hole ~20 mm only the outer ring). With two bearings on one axis, make
one locating and let the other float axially, and route any lock or clamp so it closes
part-to-part rather than through a bearing. Trace every screw's load path in `spec.md`.

The repo-wide defaults still apply: **1.2 mm minimum wall/feature for ordinary
FDM work with a 0.4 mm nozzle**, 0.2 mm clearance per side for an unspecified
mating interface, and a flat Z=0 print surface. A mechanism-specific calibrated
fit can differ, but the exception and evidence belong in `spec.md`.

## Boolean and export rules

- A cutter must cross the target completely. Avoid leaving a cutter face
  coplanar with a part face; offset or extend it by the backend-appropriate
  epsilon. The bundled runner uses Manifold, for which 0.01 mm is the normal
  starting epsilon.
- Export every printable as one closed, connected solid. A collection of
  individually watertight shells is not one printable part.
- Keep decorative openings clear through the entire part. Generate a sampled
  top-view diagnostic when that matters:

  ```cmd
  .venv\Scripts\python -m scripts.holemap part.stl part_holemap.png --step 0.25
  ```

  White means a sampled vertical ray encountered no surface. Read the image
  alongside the normal mesh preview; it is visual evidence, never geometric
  proof, and it is not a substitute for the STL validator.
- Remove scratch/debug geometry from the selected export and write the slicer
  requirement next to each part: supports none, build-plate-only, or enabled.
- Layered decorative spokes are often stronger and easier to print than tall,
  thin walls. Keep each raised step supported by the layer below and retain the
  canonical 1.2 mm minimum unless a documented coupon proves an exception.

## Full-cycle assembly contract

A moving model can add `models/<name>/assembly.py` beside `model.py`. It
defines:

- `PARTS`: mapping from stable part names to generated STL paths.
- `pose(angle_rad)`: mapping from every part name to a 4x4 world transform at
  that input angle.
- optional `PAIRS`: the **complete checked set** of
  `PairRule(a, b, min_clearance_mm)` entries. Pairs not listed are not checked.
  A modeled surface-contact pair can require 0 mm clearance, but intersection
  volume must still remain zero.
- optional `STEPS`: samples over one complete input cycle.

The spatial measurement at each sampled pose uses Manifold's full-surface
minimum gap and Boolean intersection, not vertex sampling. Time is still
sampled: increase `STEPS` until tight engagements converge.

A minimal shape is:

```python
from pathlib import Path
import numpy as np

from scripts.assembly_check import PairRule

HERE = Path(__file__).resolve().parent
PARTS = {
    "driver": HERE / "output" / "driver.stl",
    "follower": HERE / "output" / "follower.stl",
    "plate": HERE / "output" / "plate.stl",
}
PAIRS = [
    PairRule("driver", "plate", min_clearance_mm=0.25),
    PairRule("follower", "plate", min_clearance_mm=0.25),
]
STEPS = 360


def pose(angle_rad):
    driver = np.eye(4)
    driver[:2, :2] = [
        [np.cos(angle_rad), -np.sin(angle_rad)],
        [np.sin(angle_rad), np.cos(angle_rad)],
    ]
    return {
        "driver": driver,
        "follower": np.eye(4),  # replace with the solved follower pose
        "plate": np.eye(4),
    }
```

All transforms must come from the same kinematic equations and axis locations
used to generate the solids. Sample the complete periodic input interval,
including both endpoints or a wrap-equivalent set, and increase `STEPS` around
short engagements or tight clearances. A sampled sweep cannot mathematically
prove continuous clearance, but it catches the failure mode that a single-pose
preview misses.

For every failure, report the part pair, input angle, intersection or clearance
value, and required threshold. Intended surface contacts such as meshing teeth
can use `min_clearance_mm=0`; excluding them silently can hide a phase or
centre-distance error. Omit a pair designed to overlap, or whose contact is not
meaningfully modeled, only when that exclusion and its rationale are explicit
in `spec.md`.

## Definition of done

A mechanism is not done until:

- every printable STL passes static validation as one connected solid;
- hard dimensions, axis locations, and calibrated fits match `spec.md`;
- a full-cycle `assembly.py` sweep passes its pair rules;
- previews show correct tooth phase, support strategy, and part separation;
- required through-windows pass the hole-map inspection;
- a fit/backlash coupon has been measured when hardware or meshing is critical;
- the final STL paths, dimensions, triangle counts, and assembly-check result
  are recorded in the handoff.
