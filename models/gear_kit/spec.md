# Gear kit on openGrid -- first test set

A gear toy for kids aged 4 to 7 that builds on any official openGrid board (28 mm grid). Kids do
everything themselves with no tools: click a post into any cell, drop a gear on, screw the cap down.
It must stay firm when kids are rough with it, spin smoothly, and work on a wall (the default
case) as well as flat on a table.

## Parts

| Part | What | Print pose |
|---|---|---|
| post | official openGrid Bare Snap (shape unmodified, CC BY 4.0, David D, see `vendor/ATTRIBUTION.md`) + 27.4 mm square flange resting on the board face + d 11 shoulder + d 7.85/7.95 journal for the 608 + 2-start thread | snap back face down |
| gear_big | 36T module 2 spur, 608 pressed in from the back, ledge on the front holds the outer ring, crank d 12 x 26 tall on the front face at r 24 | back face down, crank up |
| gear_small | 20T, same bearing seat | back face down |
| cap | d 24 knob, screws on clockwise (about 2 turns, lead 4), contact face clamps the bearing inner ring only | top face down |

## Hard numbers

| Item | Value | Note |
|---|---|---|
| Grid | 28.0 | openGrid; gear centres = T1 + T2 mm (module 2), 36T + 20T = 56 = 2 cells |
| Snap | 24.8 square x 6.8 | front face flush with the board front; flex walls sit in slots along its sides, front face solid |
| Bearing | 608 = 8 x 22 x 7 | seat 22.0 grip 5, relief 22.4, ledge ID 19.8 (outer ring only) |
| Shoulder / cap contact | d 11 | inner ring only (bearing clamp rule) |
| Gear back face above board | 3.5 | flange top + 1.5 |
| Cap clearance to gear front | 0.8 | |
| Backlash | 0.15 per gear | |

## Fit bracket (first print)

- Posts: journal d 7.85 (label 85) and 7.95 (label 95) for the 608 bore.
- Caps: thread clearance $slop 0.05 / 0.08 / 0.12 (labels 05 / 08 / 12; internal thread d + 4 x slop).
- The thread itself is the same on every post (d 7.75), so any cap fits any post.

## Why a screw cap, not a quarter-turn

A quarter-turn bayonet was built first and passed its geometry check, but its clamp relied on
0.4 to 0.7 mm of designed interference with no spring in the loop; solid PLA would jam or shear
the lugs. A thread tightens until snug, so the clamp adjusts itself to the print, and the
clamped inner ring does not turn, so a spinning gear cannot loosen it.

## Checks (model.py, assembly.py)

- Every cap screws onto every post along the whole helix with zero overlap, tightens clockwise
  seen from the front, and collides half a pitch off the helix (proves the threads interlock).
- Full-revolution sweep on a real 6x6 openGrid tile: gears mesh, clear the board, posts and caps.

## Open questions for the test print

- Does the snap hold when a kid yanks a gear outward (wall use)?
- Which journal is smooth without wobble, which cap thread is easy for small hands but not sloppy?
- Next modules after this: tall post (+14 mm layer), 28T, more gear sizes, flywheel.
