# N64 controller tree (layout study)

## Request (plain language)

A "tree" stand holding four N64 controllers by their pak slots, using the pak plug (round 4,
plug F, which the user prefers). One on top pointing up; three around the base pointing left,
right and forward, with the left and right ones offset higher than the centre one.
Find an N64 controller model to scale and arrange them, and share a picture. (2026-12-01)

**Building this needs files that are not in the repo:** the controller scan (next section, in `refs/`), and plug F and
the 96T gear exported from the gear3d repo, checked out next to this one.

## Controller model

`refs/scan_download/N64_Controller_front_mm.stl` and `_back_mm.stl`: 3D scan of an OEM N64
controller, in mm, attached to the BitBuilt forum thread "N64 OEM Controller Scan"
(bitbuilt.net/forums/threads/n64-oem-controller-scan.3823). Kept local as a reference only,
not for redistribution. Overall 153.4 x 159.1 x 68 mm (dimensions.com lists 152.6 x 160 x 66.7).
`refs/n64_controller_*_80k.stl` are 80k-face decimations used for layout.

Scan frame: +X top edge (cable), -X prong tips, Y across, +Z face, -Z back. The two halves are
already in one frame. The pak slot opens toward -Z near the top edge: inside 16 x 52 mm at
x 44..60, y -25..27, from the rim at z -28.2 to about z +10.

## Plug F in the slot

Plug frame -> scan: scan = (43.3 + y, 1 - x, z - 36.8). Shaft fills the 16 x 52 slot, flange top
(z 8.6) on the rim (z -28.2), tip at scan z 10.6. The bulb (plug +y) points to the cable edge, so
on a hung controller the bulb side is UP.

2026-12-02 correction: the first fit had the plug turned 180 deg about its shaft (bulb toward the
handles). The user: "How would that work if bulbous side is UP and flat side is DOWN". The scan
agrees with the user: that way round the bulb runs through the controller's shell (3995 scan
points inside it), the right way round none, and the controller's latch lands in the plug's catch
groove (`output/bulb_direction_check.png`, `output/n64_tree_joint.png`).

For the tree the bulb is cut off at plug y 20 ("too much flat area ... we don't need to adhere
perfectly to our test template"); nothing in the slot changes. Mount point = centre of the trimmed
flange face, scan (52.5, 1, -31.6). Mounts moved 10.7 mm toward the cable edge to match (front
146.7, sides 184.7, top 10.7 mm back), so the controllers stay where revision 3 put them.

## Layout (arrange.py, params.json)

Revision 1: 37 mm gaps, 304 mm tall ("Way too far apart").
Revision 2: compact search, sides only 15 mm above the front; the user's sketch
(refs: chat 2026-12-01) asked for the sides raised up under the top and the front tucked in.
Revision 3 (current):

- Trunk 30 mm round on a 190 x 10 mm base disc.
- F: face forward, mount at z 136 as before (prongs 8 mm above the base), plug pad sunk into the
  trunk so the mount is 17 mm from the trunk axis (was 24).
- L, R: face left and right, mounts 37 mm out and 37 mm back at z 174 (38 mm above F, was 15).
  What held them down was the top's 57 mm plug flange and the boss round its slot; moving them
  out from 28 to 37 mm lets their upper flanges sit beside it. Their pads cover only the lower
  16 mm of the flange, and their arms leave the trunk 30 mm lower and climb to the pad.
- T: face up, prongs to the front, mount at z 173 (unchanged).

Checks: controllers at least 7.5 mm apart (F-R); every other mount, the trunk and the base at
least 5.5 mm from each controller; lowest controller point 17.9 mm above the table; centre of
mass 5 mm from the base centre. Overall 218 x 236 x 245 mm.
Searches (scratch, not kept): max side height vs setback at reach 28 and 34; front reach and tilt
(tilting the front's prongs back gains little: the trunk stops it at about 4 deg).

## Printable parts (model.py), 2026-12-01

Joint revision: first version had diamond pegs, plug pushed straight onto them. The user: "I'd
prefer to press the clickers down onto the tree than in, because that's a different direction
than what I'll do taking controllers off the clickers." Now hooks:

- `output/stand.stl`: one piece, printed upright as it stands (190 x 190 x 194 mm, 493 cm3 solid).
  Base 190 x 10 disc, 30 mm trunk, a 6 mm slab behind each plug flange (45 deg V at its bottom),
  two hooks on each slab (plug-frame x +-8): an 8 mm wide stem 3.5 mm out of the slab with a
  45 deg V underneath, and a toe at its end rising 3 mm. Sloped web under the front and top
  slabs (the top web kept behind the front plug's path, world Y >= -16, with a 45 deg bevel under
  the top slab's front edge); a 20 mm diamond-section beam from the trunk to each side slab,
  trimmed at the slab's back face. Side reach 42 mm (layout had 37) so the side slabs clear the
  top controller.
- `output/tree_plug.stl`: plug F (round 4), bulb trimmed at plug y 20 (flange face now about
  57 x 22 mm instead of 57 x 40), with two L-shaped pockets in its flange face (0.25 mm
  clearance). Print 4, flange down as before. Hung bulb side up.
- Side beams meet their slabs 5 mm above the slab bottom and leave the trunk 66 mm below the
  mount, so they pass under the top plug (2026-12-02, after the flip).
- Fitting a plug (front and sides): hold it 3.5 mm above its seat against the slab, push in
  7 mm, let it drop. The flange's lip settles between the slab and the hook toes; the controller's
  weight keeps it down. The top plug: hold it 3.5 mm toward the back, lower it onto its slab,
  slide it forward 3.5 mm. Controllers then click onto the plugs with their own pak latch and
  come off by pulling straight out, which the toes resist.

`output/n64_tree_joint.png`: cut through a hook of the front plug in the three fitting steps.

Checks (all [OK], 2026-12-02 after the flip; stand 190 x 190 x 196 mm, 466 cm3; plug 29.9 cm3):
both parts one watertight solid; stand fits the P1S; plug walls round the
pockets >= 2.1 mm (flange face left out, it is the pockets' mouth); each plug clear of the stand
locked, held high, half pushed in and off the hooks; no stand overhang steeper than 52 deg
except the top hooks' 3 mm toes (48 mm2, allowed); controllers >= 10 mm apart; stand >= 3.4 mm
from every controller (not counting each plug's own hooks, which sit inside it).

## Cable spool connectors (2026-12-02, current)

The user: "make the tree less material and the connectors more material such that I can wrap
the cables around the same shafts that click into their backs."

- Connector (`output/tree_plug.stl`, print 4): plug F (bulb trimmed) on a spool. From the stand
  out: 3 mm back plate (stadium, 72 x 44, the hook pockets open in its face), core 48 x 20 mm
  stadium with 34 mm of bare length, 45 deg chamfer up to a 60 x 32 rim, then plug F's flange and
  shaft. Prints back plate down, shaft up, no supports (same shaft orientation as plug F was
  printed). 87 mm tall, 79 cm3 solid.
- Cable: retail listings give about 1.8 m and about 5 mm. Sized for 2.2 m of 4.5 mm: two layers,
  9 mm build-up inside the 12 mm back rim. Not checked on a real cable.
- Each controller sits 45 mm farther from its mount than before, so the layout was searched
  again (`search_spool.py`; rules: controllers 8 mm apart, the wound-cable space round each spool
  5 mm from other controllers and 6 mm from other cable spaces; front mount kept on the trunk
  under the top). Mounts: top z 158, 38 mm back; front z 140; sides 43 out, 0 back, z 172.
  The 3 mm side shift came from the cable space check against the side slabs.
- Stand, less material: base is a 230 mm ring (14 x 8 mm) with 5 spokes instead of a solid
  190 x 10 disc (wider because the side controllers hang about 135 mm from the axis); pads only
  as big as the spool core; side pads are downward pentagons standing on the tip of their beam
  (the first slice showed their flat bottom edges floating).
- Stand 230 x 230 x 183 mm, 325 cm3 solid (was 466). Sliced (0.20 mm Standard, 2 walls, 15 %):
  stand 130.7 g, 4h25; four connectors 130.7 g, 4h17. Slicer still warns "floating cantilever":
  that is the top hooks' 3 mm toes, flat because they are the catch faces.
- Wind the cable with the connector in the controller, off the tree, then hook the pair on;
  the top spool sits under its controller where there is little room for hands.

### Pass 2: tighter (2026-12-02)

The user: "Yeah but now the controllers sit too far apart". Pass 1 minimised the bounding box
and spaced them 48-80 mm.

- Spool shortened 34 -> 24 mm, controller-side chamfer 6 -> 3: controller 32 mm out from its
  mount (was 45). Holds about 2 m of 4.5 mm cable (two layers and part of a third in the 12 mm
  rim). Connector 65 cm3 solid.
- `search_spool.py` now minimises the sum of neighbour gaps (clearances 6 mm controllers, 4 mm
  cable spaces). Mounts: top z 169 (search 165, raised 4 to clear the side spools' cable spaces),
  48 back; front z 145; sides 20 out, 20 forward, z 200 (above the top mount, nearly over the trunk).
- Side slabs: pentagon tip moved 16 mm toward the back and 15 mm lower (plug x 16, y -24.8) so
  their beams stay out of the front connector's path.
- Base ring back to 200 mm (controller centres now ~100 mm from the axis).
- Result: controllers T-L 12.6, T-R 8.9, F-L 7.3, F-R 6.8 mm apart (T-F 73: the top sits back);
  side cable spaces 8.1 / 5.9 mm from the top controller. Stand 200 x 200 x 211, 314 cm3.
  Sliced: stand 124.7 g 4h24, four connectors 112.2 g 3h48 (0.20 Standard, 2 walls, 15 %).

### Gear base (2026-12-02)

The user: "make the bottom look like one of my coolest gears with spokes". The base is now the
SATOR hand build's 96T gear itself (`gear3d/cad/export/Gear_96T_x4.stl`: straight x8 spokes
with barbs, two stepped layers, inner rim teeth, rim dots), 220 mm across, 8 mm thick, flat on
the table; the trunk fills its 21.9 bore. `base_ring()` stays as the fallback (drop
`base_gear_stl` from params.json). The export is closed but some faces are wound backwards
(is_volume False); `base_gear()` re-winds them before the union. Its tooth tips and roots have a
shallow chamfer underneath (1337 mm2 below 1.5 mm), exempted from the overhang check.
Stand 220 x 220 x 211, 312 cm3; sliced 143.0 g, 6h10 (0.20 Standard, 2 walls, 15 %). Thin wide
base under a tall part: slice with `--brim 5` when it goes to print.

## Not done yet

- Slice and print. Hook fit (0.25 mm) and whether 3 mm toes hold firmly are unverified; the top
  plug is held from sliding back only by friction.

## Shelf fit, hold-down nut, USB parking (2026-12-02)

- Shelf: about 195 mm deep, measured from the user's tape photo (they called it 8 in). The gear
  base is shrunk to 180 mm across (x and y only; it stays 8 mm thick) so it sits on the shelf.
  With the gear against the wall, the front controller hangs about 16 mm past the edge, which
  the user accepted.
- Hold-down: a 16 mm round boss on the back spoke, 38 mm in from the gear's back edge (the same
  distance from the wall as the user's existing shelf stud). The nut pocket is a copy of the
  printed knight's (knight_alt_85mm_nutcap.stl, measured): sealed hex 9.0 mm across flats,
  floor 3.0, cavity z 3.0..6.6, and a 4.6 mm bolt hole with a 0.8 mm 45 deg entry chamfer.
  The hole runs right through the top, so a bolt that is too long pokes out. It takes the
  knight's nut (likely #8-32). The print pauses at Z 6.8 (layer 34, about 2h03m in by the
  M73 estimate) to drop the nut in. A bolt then comes up through a hole drilled in the shelf
  and pulls the nut onto the 3 mm floor. Sizes are params (base_nut_*, base_bolt_hole_mm).
- USB-A parking: a tab on each connector's back plate top edge (plug +y, outside the wound
  cable). Its pocket is 12.3 x 4.8 x 12.5 mm for the plug's metal shell, axis along plug x.
  Wind the cable, then push the USB end in. Its overmold lies along the top of the back plate.
- Check: a 16 x 9 x 35 mm stand-in overmold must clear everything by 2 mm in all four poses.
  Tightest is F, 2.5 mm from a neighbouring connector.
- Close-ups: output/n64_tree_details.png (detail_view.py).
- Slices:
  - n64_tree_stand_shelf: tray 1, brim 5, pause at Z 6.8 for the nut, 120.4 g, 5h17m.
  - n64_tree_connectors_usb: tray 4, 4 copies, 117.9 g, 4h00m.
- Colour fade (user, 2026-12-02): green gear, the trunk fading to blue, no purging.
  - Job n64_tree_stand_fade: tray 1 green (#96D8AF) to tray 4 blue (#B8CDE9), --flush 0, so
    no prime tower.
  - 10 bands of 9 mm from Z 10 to 100. The blue share goes up a step each band (4, 8 ... 41 of
    45 layers). Solid blue from Z 91.8 up, so the branches (from about 103) are blue.
  - 19 swaps:
    `--change 18.4:4 19.2:1 26.6:4 28.2:1 34.8:4 37.2:1 43:4 46.2:1 51.2:4 55.2:1 59.2:4 64.2:1 67.4:4 73.2:1 75.6:4 82.2:1 83.8:4 91.2:1 92:4`
  - Each swap's flush block is only the 2 mm re-prime after the temperature wait. The colour
    left in the nozzle prints into the trunk and softens each band edge.
  - Nut pause still at Z 6.8. 120.5 g, 5h38m.

## Side slabs: U saddle instead of beam tips (2026-12-03)

- The first printed stand held each side slab on the corner of a diamond beam (the slab narrowed to a
  point to stay out of the front connector's space). The user found it weak and sketched a U between the
  side slabs.
- Now (params side_support = spine): both side slabs are full width and one U saddle joins them across
  their whole inner faces, flaring into the trunk 35 mm below them. Behind y -14 it is solid down to the
  trunk; in front of that it starts at z 182 with a 45 deg underside, clear of the front connector's
  plug, wound cable and parked USB end (which reach z 178.5). The side slabs' front-lower corners are
  trimmed to that same 45 deg line (else they start in mid air; the hooks sit above it). U arms 6 mm on
  each slab, U bottom z 192.
- All model.py checks pass (plug paths, controllers, cable spaces, USB parking, overhang 0 mm2).
- The stand actually printed (2026-12-03, job n64_tree_stand_fade) is the beam version
  (side_support "beam" rebuilds it). The user will reprint with the U saddle only if it breaks; job
  n64_tree_stand_u (125.5 g, 5h38m, same fade and pause, no brim: the user found the printed
  stand's 5 mm brim hard to remove) is sliced for that.

## Top holder lift and tilt (2026-12-03, saved for later, not built)

- The user wants the top controller lifted and tilted forward to fill the 73 mm gap above the front
  controller, with the printed stand unchanged (so: a special top holder, same hook pockets, taller
  and wedge shaped). Tilting in place fails: the top controller's wings hit the side controllers
  by 9 deg (6 deg already leaves only 4 mm).
- Searched lift (up the slab normal), forward shift and tilt about x through the lifted plug base,
  against the printed stand, the F/L/R controllers and their holders plus wound-cable spaces
  (scratchpad lift_tilt2.py). Passing options (>= 6 mm to controllers, >= 3 to holders/cable/stand):
  | option | lift | forward | tilt | gap to front ctrl | top z |
  | now    | 0    | 0       | 0    | 73 mm             | 273   |
  | A      | 30   | 0       | 24   | 46 mm             | 293   |
  | B      | 60   | 0       | 42   | 32 mm             | 314   |
  | C      | 80   | 30      | 60   | 7 mm              | 316   |
  Tilting moves the top controller away from the wall (back edge y 73 -> -8 for C).
- Open: shelf clearance above (needs >= 316 for C) and which option. Build C as a thick solid
  riser across the whole top slab, not a post: the user is wary of leaning loaded parts.

## Crown on the cut trunk (2026-12-07)

The user: top controller rotated forward, sides "like 2mm more" out, without reprinting the gear
base or the connectors and wraps: cut the tree off the pole and slide a new part over it.

- The printed stand's trunk is bare 30 mm from the gear (top z 8) to z 106, where the branches
  start. Cut it 92 mm above the gear's top face (z 100). Anywhere 87-96 above the gear works: the
  crown sits on the cut, so everything moves with it (lowest controller is 8 mm above the gear).
  Saw it, do not snap it (a snap can break at the gear).
- `crown.py` -> `output/crown.stl`, `output/n64_crown.png`. Params in params.json `crown`;
  `crown.overrides` swap the layout keys for the crown only (stand.stl is unchanged).
  - Sleeve 38 OD, bore 30.6 (0.3 per side), 40 mm over the stub, ending in a 45 deg cone that
    rests on the cut rim (no bridged roof). 56 mm foot flare at the bottom = bed face.
  - Two #8 set screws from the back (50 and 130 deg), 14 mm above the sleeve bottom. Nut pockets
    (9.0 AF, 3.6 deep, 45 deg peaked roof) open into the bore: the screw's reaction pushes the nut
    outward onto 4.6 mm of wall. Screw 3/8 in reaches about 1 mm into the stub with the head flush.
  - Branches are model.py's own (slabs, hooks, front web, side U saddle), so the printed
    connectors hook on as before. model.py gained `top_tilt_deg` in poses(), `build_parts()`, the
    tilted-top web (clipped behind the slab face) and an `EXEMPT` list for allowed overhangs.
- Layout: front unchanged (z 145). Sides 22 out (was 20), z 200, 20 forward. Top tilted forward
  55 deg, mount (0, 30, 239). Top-tilt search (scratch, sides at 22): about 1 mm of lift per degree
  up to 30 deg, little after; at 0/20/40/55/60 deg the top of the top controller is
  272/287/305/310/313 (search) and its gap to the front controller 71/49/26/8/6 mm.
  Built: top controller top z 312 (was 273), gaps T-F 8.7, T-L 10.4, T-R 7.6, F-L 8.9, F-R 8.6.
  Tilted, the top plug's "up" (plug +y) points up and back, so it drops into its hooks like the
  side ones.
- All checks pass (plug paths, controllers, cable spaces, USB parking, stub clear, overhangs).
- Slice n64_crown: tray 4 blue (matches the blue top of the trunk), walls 4, infill 25, no brim
  (P1S is CoreXY: the bed does not sling), 105.5 g, 3h03. Slicer warns "floating cantilever":
  a support test put it under the side hooks' stems (7 mm long V ridges out of the slab, the same
  hooks as on the printed stand, which printed fine). Support there would block the plug's drop.
