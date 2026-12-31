# Laptop wall scoop (bottom support)

User request 2026-12-01: a scoop that snaps into a 2 x 2 openGrid area and holds the laptop folded
shut, flat against the wall. Bottom part only for now; a top retainer comes later.
Sketch: `refs/sketch_scoop.jpg` (pouch on a 2 x 2 plate, front lip about halfway up).

## Design

- Back plate 56 x 56 x 5 mm, four official openGrid Bare Snaps (same as garmin_dock_clip).
- Sloped floor: a 5 mm slab rising out from the plate at 42 deg from the wall-normal (so it
  prints on its back with no supports), braced by three 3 mm ribs underneath (ends and middle),
  flat-bottomed on the plate's bottom edge.
- The laptop's back lies on the plate, its bottom front corner rests on the slope, so its weight
  pushes it back onto the plate.
- Round 2 (user: "a higher scoop than I drew, secure ish"): the lip rises 20 mm above the
  laptop's bottom edge (lift 20 mm to take it out), so it stands 38 mm off the plate and its top
  is 42 mm above the plate bottom. Round 1 had 8 mm of grip, a solid wedge, lip at mid-plate.
- 3 mm fillet at the slope root, 1.5 mm round on the lip.

## Departures from the sketch

- No side walls: the laptop (354 mm) is far wider than the scoop (56 mm), so side walls would hold
  it off the floor. The sketch's swooping sides only make sense for something narrower.
- The front is a 42 deg slope, not an upright wall: an upright wall would be a flat ceiling when
  printed on the snaps.

## Assumptions to confirm

- Laptop = XPS 15 9575 2-in-1, 16 mm at its thickest (Dell spec, not measured). If the laptop is
  different or thicker, change `laptop_thickness_mm`.
- How many scoops: one in the middle carries the whole laptop (about 2 kg); two, spaced apart,
  stop it rocking sideways.

## Round 3 (2026-12-01): two parts, a real U

User: "more scoopy"; one laptop at a time, either of two (the pair stacks to 41.69 mm by
caliper, one is "like 22"). Pocket 24.3 mm for 22 mm.

- A U with an upright front wall cannot print on the snaps (the front wall is a ceiling), and a
  snap printed on its side has 235 mm2 of overhang vs 63 flat. So two parts:
  - PLATE (`laptop_wall_scoop_plate.stl`): 2 x 2 plate, four Bare Snaps, vertical dovetail rail
    on the front (12 -> 18 mm wide, 5 tall, flanks 31 deg, 45 deg peaked top). Prints on its back.
  - SCOOP (`laptop_wall_scoop_scoop.stl`): U across 56 mm, back wall 8.5 (holds the slot),
    floor 4, front wall 4 rising 25 mm above the floor, 10 mm inner corner fillets, 45 deg outer
    chamfer, 2 mm lead-in on the lip. Dovetail slot open at the bottom, 45 deg peaked roof.
    Prints upright. Drops onto the rail from above; weight seats the roof on the rail peak.
- Fit: 0.05 mm per side (coupon, see below), 0.3 deep; the scoop drops 0.07 mm onto the peak. Pulled out from the
  wall it hits the rail; lifted it comes off.
- The 22 mm laptop sits 7 mm up in the corner fillets; the front wall is 18 mm above its bottom
  edge.
- Round 2 kept as `output/laptop_wall_scoop_r2_slope.stl`.

## Fit coupon

- Round 1 (0.15 / 0.25 / 0.35 per side, `coupon_rail.stl` + `coupon_slots.stl`, tray 1 teal): all
  three slide on and all wobble a little. The sweep did not bracket the fit; it is tighter than 0.15.
- Round 2 (`coupon_slots2.stl`, blocks only, reuse the round-1 rail): 0.00 / 0.05 / 0.10, notches
  1 / 2 / 3. 0.00 is line-to-line and is expected to bind.
- Round 2 result (blue): 0.10 falls out upside down (as all of round 1), 0.05 slides on with a gentle
  push and stays when flipped, 0.00 goes on with toothpaste-squeeze force. Chosen: 0.05
  (`slot_clear_mm`). The scoop's slot engages about 3x the coupon's length, so expect a firmer push.

## Side clip (2026-12-02)

User sketch `refs/sketch_side_clip.jpg`: "one that goes sideways ... shove a backwards C shape down
onto it". Same plate and rail; `side_clip.py` makes a piece that is a C seen from above (back wall
8.5 on the rail, side wall 4, front lip reaching 25 mm across the laptop's face, 10 mm inner
corners, 24.3 mm pocket), 56 tall, dropped onto the rail like the scoop (0.05 fit). The laptop's
vertical edge slides in sideways and stops 7 mm from the side wall on the corner fillets; the lip
covers 18 mm of its face. `_R` holds the laptop's right-hand edge, `_L` the left. Printed upright,
no overhangs but the slot roof. No floor: it holds the edge, not the weight.
- Round 2 (user: "shaped just like our current one ... MORE boxy and wider"): front lip runs the
  full 56 mm (covers 52 mm of the laptop's face), inner corners r 2.5, outer chamfers 1.5. The
  laptop edge now goes all the way to the side wall. A box sleeve open on one side, top and bottom.
- Round 3 (user: "roomier pocket and send it"): pocket 28 mm (was 24.3). Sliced as an L + R pair,
  not sent: the user wants one side only (below).

Printed 2026-12-02: one R clip only (user wants a single side), with its own plate, job
side_clip_R_plate_teal (tray 1, 62.71 g, 1h53m). Next, later: a top piece that drops two levels
of pin shafts down to hold the laptop more firmly in place.

## Sliding top (slide_top.py, 2026-12-02/03)

User: a block slides up and down the mount and lands on the laptop's top (8" or 9.5" laptop); a
second block slides the same travel RELATIVE to the first, on its front, and drops past the
laptop's face; tracks interlock "like those hexagon fidget things". (A gravity drop-pin version,
pin_top.py, was rejected. Not printed.)
- Round 1: two plain bricks on dovetails. User: "almost exactly what I imagined" but too
  brutalist; wants pleasing shapes where function allows, and one-handed removal by lifting the
  whole thing with a finger. Round 1's preview drew block 1 over the plate (matplotlib draws
  separate collections in list order): previews now put every mesh in one collection.
- Round 2: block 1 tapered rounded section (40 back, 34 front), arched top; block 2 a slim 24 x 9
  fin with a toe (finger rest, cove blend). Block 2's key rides a slot down block 1's front, hangs
  on its 45 deg floor; a 4 x 30.15 rod across the slot top stops the key, so lifting block 2 62 mm
  lifts block 1 too. Block 1 travel 66 (38 between laptops + one grid pitch), 27 mm of rail left
  in at the top. Fit 0.10 (free fall). Block 1 97.5 cm3, block 2 20.8 cm3. Over-lifting block 1
  past its travel takes it off the plate rail (no stop there).
