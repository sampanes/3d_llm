# Gothic vanity: makeup brush + palette organizer

Black Gothic Revival "furniture" with hot pink carved ornament. The look references are
local only (`refs/` is gitignored).

## Dimensions

| What | Target | Built |
|---|---|---|
| Footprint | about 120 wide, up to 155 deep | 119.7 x 154.7, 128.4 tall |
| Large openings | 2 ovals 25 x 20 (long side left-right), front to back | gauge passes, 50 deep |
| Small openings | 7 round, 10 dia, 4 rear + 3 front staggered | gauge passes, 50 deep, 17 pitch; in two drop-in blocks |
| Rear row above front row | 15-20 | 18 (`rear_row_rise_mm`) |
| Brush floors above palette floor | 0 | 0 (`brush_lift_mm`) |
| Palette slots | 3, front to back, 20 clear | 20 slab, 300 wide, passes each slot |
| Retaining walls | 40 high | 40 high, 88 wide (written spec said 40 wide, the picture shows wide ones) |

Slots are measured from the crest of the relief, not from the panel. Openings are 0.2 oversize for
FDM shrink (`opening_comp_mm`). Slots are open at both ends: side rails stop at floor level and the
front pillars stand in front of slot 1, so a palette may stick out left and right.

## Construction (why it is panels)

Pink relief on upright walls would need a swap on nearly every layer. Here every ornamented face is a
flat panel printed face up: black to z = 3.0, ONE swap, pink above. Joints are hidden:

1. Arcades drop into the pockets of the brush block, walls 2 and 3 into the 4 mm floor grooves.
2. Side panels hook on the dovetail tabs of the floor: hold 6 mm low, press in, slide up.
3. Front and back panels press on to their floor tabs.
4. Posts push up from below over the panel tongues (grooves open at the top, closed at the bottom),
   so the table pushes the joint together and the posts lock all four panels.
5. Pink edge trims: a U frame slides down over each palette wall and clicks near its feet; strips go on the side
   sweeps and the back gable (dab of glue, nothing holds them otherwise).
6. The two brush blocks drop in from the top, last, and lift out any time. Oval rims drop in, toppers go on steel dowels, stone goes in its pocket.
A dab of glue in the post grooves, arcade pockets, stone and finials. Clearances per side, from the
brown test print (2026-12-28):

| Joint | Tested 0.05 / 0.15 / 0.30 | Used |
|---|---|---|
| Dovetail hook | very snug / snug / loose | 0.15 |
| Panel tongue in groove | snug / loose / - | 0.10 (real joints are longer than the coupon) |
| Peg in finial (0.05 / 0.13 / 0.25) | snug / loose / loose | 0.05 |
| Small rim in socket | fits, drops out upside down / loose / loose | gone: rims are printed onto the blocks |
| Oval rim in socket | not tested | 0.10, meant to lift out |

Nothing was too tight, so a future coupon should add a 0.00 step.

`assembly_order.py` slides every part along that path and fails on any overlap.

## Drop-in brush blocks (`blocks.py`)

Each black step is an open box; a block with the holes in it drops in and its lid covers the seam. New set of
brushes = one new block, not a new body. All blocks share one outside, so any layout fits either step.

- Layouts are lists in `params.json`: `"layouts": {"name": [[x, y, width, depth], ...]}`, mm from the middle of the
  block, +y = back. `"blocks"` says which one sits in front and rear. Holes may be round or oval.
- Usable area about 65 x 24, minus a corner at the back right (rear post). `model.py` refuses holes closer than
  1.0 to each other or to the outside; rims get narrower by themselves when holes are close.
- Every layout is written to `output/print/block_<name>.stl`. Print upright, black, `--change 49.4:TRAY` for the rims.
- Play: 0.2 round the plug, 0.15 round the lid. NOT yet confirmed by a print.

## Edge trim (`trim.py`)

A border printed on the panel leaves its edge half black, half pink. So the edge is a separate pink part, seen as
pink from the front, the top and the back. The panel's edge is a V ridge, the trim has the V groove; both print
flat, back down, no supports. The outer size and the slots do not change.

- `trim_frame_x3` (front, wall 2, wall 3), `trim_side_left / _right`, `trim_back`; all in the pink plate.
- The rail beside the floor and the apron keep a printed border in line with the trim: the hook tabs need that edge.
- Print 1 (wall 2 + frame, 0.10 play, straight legs): looks good, but the frame SLIDES OFF. The bumps sit at the tips
  of 35 mm legs that just spring open. The wall is kept; only the frame changes.
- Side and back strips had no hold at all: now two push-in tabs each (4 x 3.5 x 1.6, crush ribs 0.15 proud,
  `trim_tab_clear_mm`) in sockets open at the panel's back. All tabs of a strip point along its push direction.
- Print 2 (legs toed in 3.0 to squeeze): bad idea. It also turns the corners, so the top bar bows up and out.
- Now KEYED, no pressure (NOT yet printed): each foot has a dovetail key (4 to 6.4 wide, 3 long, 1.2 thick) on the
  back face, the panel has a pocket for it, open at the back. Slide the frame down with the feet held about 1.3 mm
  behind the panel; at the bottom they spring forward into the pockets. Then it can neither lift nor spread. To take
  it off, pull the feet back. The V ridge is only on the top bar (`leg_zone()`): on the sides it would block the legs.
  `assembly_order.py` checks the slide, the swing and both locks.
- Old frames and the first wall 2 do not fit the new ones.

## Toppers

Steel dowel pins 4 x 25.15 (on hand, 4 needed): 6 mm in the topper (hole 4.15, snug), the rest in the post (hole
4.3, slides). They also stiffen the slim front posts, whose shaft went from 3.2 to 3.8 radius (1.15 wall round the
dowel). Not yet printed. The first toppers (hole 3.9 for a printed peg) are replaced.

## Brush height

Front brushes stand level with the palettes, so a palette hides every front brush shorter than itself; the rear
row gets `rear_row_rise_mm` more. Front brush centres are about 16 behind the last slot, so a head wider than
about 32 leans into a palette there unless it clears the palette's top.

- `brush_lift_mm` (tested 0-20) raises both rows; `rear_row_rise_mm` (tested 15-30) sets the step between them.
  Block, posts, side and back panels and the test rack follow. Lift 15 + rise 23 = 148.4 tall, all checks pass.
- The traced side and back art stretches with the panel (about 22 % taller at 15 + 23): look at a render.
- To feel it first: palette on the table 16 in front of the rack's front hole centres, spacers under the rack.

## Printing (0.4 nozzle, 0.20 layers, no supports)

| Plate | Files | Time | Black g | Pink g |
|---|---|---|---|---|
| pink | strips, 2 oval rims, stone: PRINTED. Still to print: trim_frame_x3 (x3), 4 finials | 0h29 | | 10 |
| panels | plates/panels.stl from `plates.py` (all eight); swap at 3.2 | 3h22 | 81 | 17 |
| black | core_black + the 4 posts (15 % infill) | 3h40 | 141 | |
| blocks | print/block_three, block_four (10 % infill); swap at 49.4 | 1h20 | 48 | 2 |

Few, full plates on purpose: every start of the printer costs attention. Do not let the slicer arrange the panels
(it hung one over the front edge); `plates.py` places them.
"Swap at 3.2" = the layer whose TOP is 3.2 is the first pink one (print-lan `--change 3.2:TRAY`).
Rims print upside down; `tie_up()` adds stalks so no tip of the lace starts in mid-air.

## Files

- `params.json` sizes, `panels.py` outlines + art layout, `model.py` build + gauges, `templates.py` blanks to draw art on
- Shared relief kit in `scripts/`: `ornament.py` (draw), `trace_relief.py` (picture -> relief), `relief_mesh.py` (mesh)
- `render.py` Blender views, `output/print/` fused one-swap panels, `output/*_black|_pink.stl` separate bodies
- The scrollwork is drawn for these panel sizes: after changing wall width or footprint, look at
  `python panels.py` (writes output/art/) again.
- Relief islands are listed in params.json.

## Decisions (2026-12-28)

- Walls stay 88 wide; palettes lift out from the top.
- Pink = standard hot pink PLA. Stone = translucent purple if available, else hot pink.
- Panel art is now TRACED from generated gray height maps in `art/` (`scripts/trace_relief.py`, layout in `panels.artwork()`):
  side = rose sheet; front = calm sheet + palmette of the full sheet over the stone; back = calm crest and base +
  tall acanthus of the full sheet; inner walls = calm arches. The stone frame is drawn, not traced.
  The arcades and rim lace are still drawn.
- Pictures are only 5-8 px/mm (cut from combined sheets); one full-size picture per panel would sharpen the veins.

- Heights stay as they are (`brush_lift_mm` 0, rise 18): the tallest palette tried did not clash.
- Big spots stay generic 25 x 20 ovals. Conical handles lean in them; later option: a drop-in rim with a tapered
  tube below it, shaped to one brush. The body needs no change for that.

## Test prints (`coupons.py`, output/coupons/)

- `gothic_test` (brown, 46 g, 1h48): a USABLE rack of thin tubes and webs holding 2 big + 7 small brushes at the real
  heights and places, all 50 deep; rear row at the designed 17 mm pitch, front row at 14 to compare. Plus a handle
  gauge 8-12 and the joints at 0.05 / 0.15 / 0.30 per side (peg 0.05 / 0.13 / 0.25), marked 1 / 2 / 3 dots. Results: table under Construction.
- `gothic_test_rose` (black, pink from the layer topping 1.4): the rose of the side panel on a 1.2 base.
- Outcome: 17 mm pitch stays for the standard blocks; other spacings are just other layouts.
