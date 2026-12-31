# Gothic vanity: makeup brush + palette organizer

Black Gothic Revival "furniture" with hot pink carved ornament. The look references are
local only (`refs/` is gitignored).

This is version 2. Version 1 (three palette slots, 155 deep, loose posts) was printed and dropped: too deep, and
the joints relied on friction, so it came apart in the hands. Lesson: check that every part is HELD, not only that it
goes in (`assembly_order.py`, `scripts/hold_check.py`).

## Dimensions

| What | Built |
|---|---|
| Footprint | 119.7 x 130.1, 128.4 tall |
| Large openings | 2 ovals 25 x 20 (long side left-right), front to back, 50 deep |
| Small openings | 7 round, 10 dia, 4 rear + 3 front staggered, 50 deep, 17 pitch; in two drop-in blocks |
| Rear row above front row | 18 (`rear_row_rise_mm`) |
| Palette slots | 2, front to back, 20 clear, open at both ends |
| Retaining walls | 40 high, 85.6 wide |
| Body off the table | 18, on four feet |

Slots are measured from the crest of the relief, not from the panel. Openings are 0.2 oversize for FDM shrink.

## Construction: no glue, no hardware, PLA only

Pink relief on upright walls would need a swap on nearly every layer. So every ornamented face is a flat panel printed
face up: black to z = 3.0, ONE swap, pink above. The body is one piece with its four posts.

| Part | Goes in | Held by |
|---|---|---|
| Arcade panels | slide straight down in front of the brush steps | dovetail side edges; nose of the brush block above |
| Palette wall (`wall2`) | slides in sideways, foot in a dovetail channel in the floor | the side panels |
| Pink U frame of a wall | slides down, feet held 1.3 behind the panel, then spring forward | dovetail keys in the panel's back |
| Side, front, back panels | slide straight down over dovetail rails and into the grooves of the posts | caps on the posts |
| Pink strips (sides, back) | laid on their panel, go in with it | groove of the post, end nubs under the rear toppers, low tab |
| Rear toppers, candlesticks | drop on, a quarter turn, click | twist lock; their underside covers the panels' nubs |
| Big-hole tubes | drop in, stand on a ledge | the pink rim above |
| Pink oval rims | press in, two spring clips click (0.5 bead) | pull hard to take out |
| Brush blocks | drop in last | lift out on purpose |

Order: arcades, wall 2 + frame, side panels, front, back, caps, tubes, rims, blocks. `assembly_order.py` slides every part along its path and fails
on any overlap, then pushes every part 1 mm in six directions. The slots of the rails run out through the lower edge of the
panels; that is on purpose. The sockets are open to the ground: `print/liner_through.stl` is a tube without a floor for a very tall brush.

Clearances per side: dovetails 0.15 or less, rims and short tongues 0.10, twist lock 0.15.

First full print (2026-12-30): goes together; dovetail rails good, front panel (12 mm of groove) good. The back panel stuck
half way: 0.10 is too tight over 90 mm of groove, because drag adds up with the length. Changed since, NOT yet printed:

- The grooves in the two rear posts have 0.25 to 0.30 air, and small round reliefs in their deep corners (`roomy()`).
- Only the lowest `groove_snug_mm` (10) keep 0.10; a pad one layer thick near the top of the tongue (`tongue_pads()`)
  fills the wide part there. So the panel runs free and both ends get snug together in the last 10 mm.
- Panels without pads fit the new body. Panels WITH pads do not fit a body from before this change (commit 43ef7e8).

## Drop-in brush blocks (`blocks.py`)

Each black step is an open box; a block with the holes in it drops in and its lid covers the seam. New set of
brushes = one new block, not a new body. All blocks share one outside, so any layout fits either step.

- Layouts are lists in `params.json`: `"layouts": {"name": [[x, y, width, depth], ...]}`, mm from the middle of the
  block, +y = back. `"blocks"` says which one sits in front and rear. Holes may be round or oval.
- Usable area about 65 x 24, minus a corner at the back right (rear post). `model.py` refuses holes closer than
  1.0 to each other or to the outside; rims get narrower by themselves when holes are close.
- Every layout is written to `output/print/block_<name>.stl`. Print upright, black, `--change 49.4:TRAY` for the rims.
- Play: 0.2 round the plug, 0.15 round the lid. NOT yet confirmed by a print.
- The lid has a nose that reaches over the arcade panel below it (0.2 air).

### Customizer (`makerworld/brush_block_maker.scad`)

The same block as one OpenSCAD file for MakerWorld's Parametric Model Maker: type hole sizes per row ("10, 10, 14x8"), it spaces and
centres them, narrows the gaps when a row is full, and shows a sign instead of a block when they cannot fit. The outside is copied from
`blocks.py` by number: after changing that file run `check_maker.py`, which compares both and tries 21 inputs. Submitted to
MakerWorld with the organizer on 2026-12-30.

## Brush height

Front brushes stand level with the palettes, so a palette hides every front brush shorter than itself; the rear
row gets `rear_row_rise_mm` more. Front brush centres are about 16 behind the last slot, so a head wider than
about 32 leans into a palette there unless it clears the palette's top.

- Tried on version 1: `brush_lift_mm` (0-20) raises both rows; `rear_row_rise_mm` (15-30) sets the step between them.
  Body, blocks, side and back panels follow; run all checks again after a change.
- The traced side and back art stretches with the panel (about 22 % taller at 15 + 23): look at a render.

## Printing (0.4 nozzle, 0.20 layers)

| Plate | Files | Time | Black g | Pink g |
|---|---|---|---|---|
| pink: PRINTED | finial_rear_x2 (x2), rim_oval_x2 (x2), trim_frame_x2 (x2), trim_back, trim_side_left / _right | 0h39 | | 13 |
| body | core_black; 10 % infill, `--supports plate --support-grid 5` (tree supports took 6 h) | 3h55 | 145 | |
| panels | plates/panels.stl from `plates.py` (all seven), `--as-placed`; swap at 3.2 | 2h55 | 70 | 15 |
| blocks | print/block_three, block_four, candle_left, candle_right, liner_x2_black (x2); 10 % infill; swap at 49.4 | 1h56 | 66 | 3 |

Few, full plates on purpose: every start of the printer costs attention. The black part of a candlestick is as tall as a
brush block, so both change colour on the same layer and share a plate. Do not let the slicer arrange the panels; `plates.py` places them.
"Swap at 3.2" = the layer whose TOP is 3.2 is the first pink one (print-lan `--change 3.2:TRAY`).
Rims print upside down; `tie_up()` adds stalks so no tip of the lace starts in mid-air.

## Files

- `params.json` sizes, `panels.py` outlines + art layout, `model.py` build + gauges, `templates.py` blanks to draw art on
- Shared relief kit in `scripts/`: `ornament.py` (draw), `trace_relief.py` (picture -> relief), `relief_mesh.py` (mesh)
- `render_colors.py` colour ideas from four sides, `color_sheets.py` overviews: pictures in `makerworld/colors/` (local, not in git)
- `render.py` Blender views, `output/print/` fused one-swap panels, `output/*_black|_pink.stl` separate bodies
- The scrollwork is drawn for these panel sizes: after changing wall width or footprint, look at
  `python panels.py` (writes output/art/) again.
- Relief islands are listed in params.json.

## Decisions

- Pink = standard hot pink PLA, the stone too (printed with the front panel).
- Panel art is TRACED from generated gray height maps in `art/` (`scripts/trace_relief.py`, layout in `panels.artwork()`):
  side = rose sheet; front = calm sheet + palmette of the full sheet over the stone; back = calm crest and base +
  tall acanthus of the full sheet; inner wall = calm arches. The stone frame, the arcades and the rim lace are drawn.
- Pictures are only 5-8 px/mm (cut from combined sheets); one full-size picture per panel would sharpen the veins.
- Heights stay as they are (`brush_lift_mm` 0, rise 18): the tallest palette tried did not clash.
- Big spots stay generic 25 x 20 ovals. Handles that lean in them get their own drop-in tube later, shaped to the brush;
  the body needs no change for that.
- Slim front shafts are 3.8 radius because rings get hung there.
