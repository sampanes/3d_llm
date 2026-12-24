# Senet legs -- printed version 1 (2026-12-23)

This folder is the frozen copy of the legs that were actually printed. Pick up from here.

![v1 legs](legs_v1.png)

## What was printed

- 2 front legs + 2 back legs on one plate, slab down (`leg_*_print.stl`, upside down).
- PLA, 0.4 nozzle, 0.20 mm layers, 4 walls, 30% infill, textured PEI, no supports.
- Black for the leg, one filament swap to gold at Z 102.6 for the three ankle rings (they print
  last because the legs are upside down). Normal purge on that swap so the gold stays clean.
- 2h19m, 107.6 g (about 103 g black, 4 g gold).

## Files

| File | What | In git |
|---|---|---|
| `leg_front.stl`, `leg_back.stl` | upright, z = 0 at the bottom of the gold rings, slab top at z = 110 | no (12-14 MB each) |
| `leg_front_print.stl`, `leg_back_print.stl` | the same, flipped for printing (slab on the bed) | no |
| `senet_legs_gold.gcode.3mf` | the sliced job as sent, with the colour swap | no |
| `bands.json` | ankle size, gold band height, slab centre offset per leg | yes |
| `legs_v1.png` | render of the printed version | yes |

The STLs and the job stay on this machine only. They rebuild exactly from the committed code:
`model.py` with `params.json` and `traces/*.json` (the traced silhouettes). Run from the repo
root:

    .venv\Scripts\python models\senet_legs\model.py

## Geometry in this version

| Leg | Ankle (w x d) | Gold band height | Bounding box (mm) |
|---|---|---|---|
| front | 12.6 x 12.3 | 7.67 | 32.3 x 34.1 x 110 |
| back | 11.7 x 11.7 | 7.40 | 33.8 x 36.4 x 110 |

- Slab top: one pilot hole, d3.6 x 20 deep, for a #8 screw down from the stand frame. It sits on
  the slab centre, which is offset from the ankle by `slab_center_y_mm` in `bands.json`.
- Ankle (bottom face): flat, **no holes**. The bought cast lion-paw feet (top plate about
  13 x 14 mm, two screw holes) are fixed by holding a foot in place and drilling small pilots
  through its holes into the PLA by hand.

## Wanted in version 2

- **Small pre-made pilot holes in the ankle face** for the foot's two screws: they line the foot
  up and the screw threads bite into solid walls, not infill. Needed first: the foot's hole
  spacing, hole size and the screw size (measure a foot). Give the holes a few solid perimeters
  around them and keep them short of the gold-to-black colour change.
- Optional: a shallow locating recess in the ankle face shaped like the foot's top plate.
- Everything else (the traced shape, the rings, the slab) stays as it is.
