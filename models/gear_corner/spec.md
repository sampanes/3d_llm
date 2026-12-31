# Gear corner v0 (gear kit, right-angle module)

First 3D module of a kids' gear kit (ages 4 to 7, adult assembles). Turn the crank on the
horizontal miter gear and the vertical miter gear spins under the bridge. Everything sits on
one grid so later modules (spur trains, a swivelling differential carrier) bolt to the same plate.

## Kit grid

- XY unit 28 mm (openGrid cell). Holes at cell centres.
- Z unit 14 mm (half a cell): two layers make a cube, so a plate stood on edge keeps its holes on
  the grid. Plate top = z 0 = a cell boundary; the horizontal axle is at z 42 = a cell centre.
- Hardware: 1/4-20 hex bolts (1, 1-1/4, 1-1/2, 2 in on hand), 1/4-20 nuts, 608 bearings.

## Requirements

- Bearing clamp rule (docs/mechanisms.md): each bolt clamps ONE bearing ring.
- Nuts used as nuts, held in hex pockets.
- Low bolt holders (gear bar v1's 22 mm knobs were too tall): 2 in bolts sit in wells; the only
  knob is the 14.7 mm cap. Taller crank than v1 (26 mm, was 14).
- Rounded, chamfered edges for small hands.

## Hard dimensions

| Item | Value | Note |
|---|---|---|
| Gears | straight miter pair, module 2, 28T, PA 20, face 10 | pitch radius 28 = one cell |
| Backlash | 0.2 per gear | first try, calibrate |
| Vertical gear | pitch base z 14, back face z 9 | 608 at z 10.2-17.2, ledge under the outer ring |
| Horizontal gear | pitch base x 28, back face x 32, axle z 42 | 608 at x 25-32, ledge on the apex side |
| Plate | 5 x 3 cells (140 x 84), 14 thick | 15 holes, bore 6.8, nut pocket 11.3 AF x 6 from below |
| Pedestal | d 18 base, d 11 shoulder at z 10.2, spigot d 7.8 | inner ring only |
| Gantry arm | x -68..20, 22 wide, z 30..54 | foot column at x -56, axle column d 24 at x 0 |
| Bolt wells | d 19, heads at z 37.3 (12 mm down) | 7/16 socket fits |
| Horizontal head slot | 11.3 AF x 4.8, keyed, drop-in from the arm top | head underside at x 17 |
| Cap | d 24 x 14.7 incl. spigot | nut well 11.3 AF, open outer end |
| Crank | d 12 x 26 + peg d 8 x 6 | glued into a d 8.3 x 6.5 socket at r 20 |

## Hardware

- 2 x 608
- 2 x 1/4-20 x 2 in (vertical axle, gantry foot), 1 x 1/4-20 x 1 in (horizontal axle)
- 3 x 1/4-20 nuts

## Clamp paths

- Vertical axle: head (well floor, gantry) -> gantry column d 11 -> bevel_v INNER ring -> plate
  pedestal d 11 -> plate -> pocket ceiling -> nut. bevel_v holds the outer ring on its ledge.
- Gantry foot: head -> gantry -> foot column -> plate -> nut. Two bolts stop the gantry turning.
- Horizontal axle: head (keyed slot in the arm) -> arm boss d 11 -> bevel_h INNER ring -> cap
  neck d 11 -> cap floor -> nut (keyed in the cap). Turning the cap tightens it.

## Parts and print orientation

| Part | Orientation | Supports |
|---|---|---|
| plate | bottom down | none (nut pocket ceilings bridge) |
| bevel_v | back face down, teeth up | none |
| bevel_h | back face down, teeth up | none (ledge overhangs 1.1 mm) |
| gantry | arm top down | none (well floors bridge d 19) |
| cap | outer end down, spigot up | none |
| crank | hand end down, peg up | none |

## Assembly check (assembly.py)

bevel_v turns a full revolution, bevel_h and the crank turn +a about the horizontal axle.
Pairs: mesh 0.0; everything else 0.5. Bearings and bolts not modelled.

## Later

Swivelling carrier (differential): the gantry rides on its own 608 around the vertical axle.
Spur gears on the same plate holes; a T-key tool for the wells.
