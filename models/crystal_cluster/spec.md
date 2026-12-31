# Crystal cluster lamp

User 2026-12-07: "crystals" like quartz grows, that slide into a base; slide individual
crystals out and replace them with other filament colours; a light underneath, so the
crystals want no infill or a non-square infill.

## What it is

- **Crystals**: separate prints, one colour each (no filament swaps, no purge). Each one is a
  straight hexagonal root, a slightly tapered six-sided prism and a quartz point (six faces
  that alternate big and small; face normal 38.2 deg from the prism face, as on real quartz).
  The hexagon is irregular, so a crystal fits only its own socket, one way round.
- **Base**: a cleaved, lumpy rock. Each socket is the root's hexagon plus clearance, then
  a lip (the stop) with a smaller window through to the light cavity underneath. A 45 deg
  cone with a small flat top forms the cavity roof, so the base prints without supports.
  A cable notch runs out at the bed.
- **Layout** (seeded, greedy): the main crystal stands near the centre, and the rest radiate
  from a point below the rock with a random wobble. A placement is rejected unless:
  - every crystal can pull straight out along its own axis without touching another;
  - there is at least `wall_min_mm` of rock between sockets and around each socket;
  - every lip sits in rock and every light window reaches the cavity.
  After 100 failed tries the generator draws a new, usually smaller, crystal.

## Dimensions

| Item | Value | Where |
| --- | --- | --- |
| Base (seed 7) | about 106 x 88 x 49 mm, 64 g, 1h43 | rock_radii_mm, rock_top_z_mm |
| Light cavity | 40 dia x 20 tall, then a 45 deg cone to a 10 mm flat top (the main window fills it; a wider flat top printed as one-sided bridges, slicer "floating cantilever") | light_* (default: LED tea light; to be set to the user's light) |
| Cable notch | 10 wide x 7 tall | cable_notch_* |
| Crystals | main 14 AF x 50 prism; others 6-12 AF, 2.2-4.5 x AF long | main_*, af_range_mm, aspect_range |
| Root in socket | 9 mm, 0.4 chamfer at the bed end | root_depth_mm, root_chamfer_mm |
| Socket clearance | 0.15 per side (placeholder until the coupon) | socket_clear_mm |
| Lip | 1.5 mm | lip_mm |
| Tilt | 40 deg max from vertical (keeps socket walls printable) | tilt_max_deg |

## Fit coupon (print first)

`fit_coupon.stl`: three sockets tilted 25 deg like the real ones, at 0.05 / 0.15 / 0.25 per
side (1 / 2 / 3 dimples). `fit_crystal.stl` is a 10 AF test crystal. The sweep must bracket
the fit: one too tight, one too loose. Set `socket_clear_mm` from the result.

## Print

- Crystals: upright, root end on the bed. No supports. A brim (`--brim 5`) is worth it on the
  tall thin ones. For glow, translucent PLA:
  - `--walls 2 --infill 0` gives a hollow crystal, brightest and evenly lit.
  - Gyroid infill at 10-15 % shows as internal structure when lit (needs a print-lan option
    for the infill pattern; not added yet).
- Base: flat on the bed, opaque filament, no supports.

## Outputs

`base.stl`, `crystal_N.stl` (print orientation), `fit_coupon.stl`, `fit_crystal.stl`,
`gen/assembled.stl`, `assembled_preview.png` (coloured render), `layout.json`.

## Reproduce / vary

```
.venv\Scripts\python -m scripts.build_model models\crystal_cluster
```

Change `seed` for a new cluster; same seed + params = same STLs.
