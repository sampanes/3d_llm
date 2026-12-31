# Senet / Royal Game of Ur flip box

A two-game board box in an Egyptian style. Senet is recessed into the top face and the Royal Game
of Ur into the bottom face: lift the box off its stand, turn it over, set it back. It sits on a
stand frame carried by the traced legs from `models/senet_legs` on cast lion-paw feet. A drawer
in each end stores the shared pieces and throw sticks.

## Parts

| Part | Qty | Size (mm) | Print pose |
|---|---|---|---|
| box_a / box_b | 1 + 1 | 175 x 113 x 54 each | standing on the seam face |
| drawer | 2 | 140 x 106.1 x 41.5 | upright, floor down |
| lid | 2 | 135.6 x 98.9 x 1.8 | flat |
| knob | 2 | d16 x 11 | head down |
| pin | 4 box + 2 frame | d6 x 27 | upright |
| frame_a / frame_b | 1 + 1 | 184.5 x 132 x 19 each | flat, rim up |
| leg front / back | 2 + 2 | see senet_legs | slab down |

## Hard numbers

| Item | Value | Note |
|---|---|---|
| Box | 350 x 113 x 54 | split at x = 0; was 440 x 140 x 90 with 39 cells, the legs looked skinny under it |
| Cells | 30 square (picked from printed 30/34 coupons), 3 dividers, 3.5 deep | 45 deg bevel 2.5 at the floor: prints on end without support |
| Senet | 3 x 10, boustrophedon | 15 ankh, 26 nefer, 27 water, 28 III, 29 II, 30 sun (0.8 deep) |
| Ur | 3 x 8 | 4-block, 2-cell bridge, 2-block; 5 rosettes; outer-row gap = start/home well (63 x 30) |
| Seam | on a divider on both faces | Senet 5/6 divider, Ur 4/5 divider; both at x = 0 |
| Drawer tunnel | 105 x 42, from the seam wall (4) to the end face | pin bosses 16 square x 30 at the seam end |
| Drawer | 0.25 clearance per side, sliding lid in a rim slot | spring tab (22 x 12, bump 0.8) clicks into a dimple when shut |
| Seam pins | d6 in d6.15 x 14 holes | 4 in the box, 2 in the frame; glue optional |
| Frame | 369 x 132 x 15, rim 4 high x 5 wide | seat 0.5 clearance around the box; open centre 290 x 61 (box - 60 / - 52) |
| Leg fixing | #8 screw down through the frame (d4.5, head counterbore d9 x 4 under the box) into a d3.6 x 20 pilot in each leg slab | |
| Height | about 197 overall | foot 18 + leg 110 + frame 15 + box 54 |

## Checks (model.py)

- Every print part fits the 256 mm bed and is watertight.
- Drawer placed in its tunnel (front flush with the end face) has zero overlap with the box half.

## Flip-top redesign (decided 2026-12-27; replaces the 350 x 113 flipping box above)

- Only the board panel lifts out and turns over; the body, side decoration and drawers stay put.
- Size B, 290 x 120: Senet squares 28 (26 clear), Ur squares (L - W) / 5 = 34 (32 clear), 2 mm dividers.
  Ur border 9 on all sides. Senet margins 5 at the ends, 18 at the sides (room for hieroglyph bands).
  Picked against A 240 x 100 (21 / 26 clear, too much of a travel game) and C 340 x 140 (`layout_sizes.py`).
- Panel (`fliptop.scad`, `fliptop.json`, `fliptop.py`): two 4.9 mm faces joined back to back, 9.8 thick.
  Each face has a steel-disc pocket under each of its own squares, 30 + 20 = 50, loaded by hand from the back.
  One 25 x 0.5 sticky-backed iron disc per square, sticky side to the pocket roof. 1 mm of plastic between disc
  and piece (FLOOR: thin it if the hold is weak). Beside a Senet pocket 1.3 mm is left at the seam.
- Each face prints face up in two halves. Senet splits at x = 0, Ur at the divider one square to the left,
  so each face bridges the other's joint. Bits of 1.75 filament in 10 back holes line them up.
- Cell glyphs are flush 0.4 mm inlays (second colour).
- No magnets inside any print: each piece has a magnet hole in its base and a screw pilot. A countersunk ring
  magnet (12 x 5, 3 mm hole) goes in with an M3 x 12 flat-head screw, dab of glue and felt optional.
- Printed legs v1 are kept. No reprint.
- Not modelled yet: body, drawers and stand frame at this size, side decoration, hieroglyph bands, Ur border pattern.
- Before the panel: measure the real discs, magnets and screws; print the test tile (two Senet squares, one Ur
  square) and one piece, and judge the pull. Sizes above are the listing's, 2026-12-27.

## Open

- Colours per part; spool grams.
- Cast foot fixing (hole spacing and screws) under the leg bands.
- Pieces (7 per player, two colours) and 4 two-sided throw sticks, shared by both games.
- Optional gold cell tiles glued into the floors.
