# Laptop flip holder

## What was asked

A holder for a 2-in-1 laptop on a desk/bed laptop arm. The base (keyboard up) is held; the
screen is folded over the FRONT edge (hinge) and hangs upside down, display facing out.
Foundation: the user's existing click-in block for the arm head (`refs/click_block.stl`,
local only, not committed). Requirements, in the user's words and decisions:

- **Roll** adjustment is the one that matters (the arm already has yaw and some pitch; the
  screen's own hinge sets screen pitch).
- Heavy laptop, 256 mm bed: multi-part, bearings and bolts. "Arms of a foldable drone but
  with stronger hinges", swinging out so a smaller laptop fits too.
- Threads where they make it adjustable. Hardware on hand: 608 bearings, 4 mm steel pins
  (4 x 25.15, 4 x 30.15), #8 machine screws. No M8 rod.

World frame = the user's `mockup.blend`: X right, Y back (screen hangs at -Y), Z up, mm.

## Dimensions

| Item | Value | Source |
| --- | --- | --- |
| Laptop footprint | 354 x 235 | maker spec |
| Base thickness | 10 placeholder (9-16 closed incl. lid) | the back-cup thumbscrews take up any value |
| Hinge edge | y -13.3 | user's mockup |
| Ports from hinge edge | USB-C 19, audio 38 | measured by the user |
| Roll axis | along Y at x 0, z 63 | |
| Roll range | +-12 deg | |
| Laptop bottom | z 100 (59 above the mockup) | |
| 608 seat | 21.9 press, ledge 20 | fit coupon (gear3d) |
| Pin core hole | 4.3 slide with two 4.1 x 2 mm pinch rings (1 mm tapers) at 30% / 70% of the length; push by hand, never hammer | 4.1 was too tight over 25-30 mm vertical cores: hammering the pin in snapped a bolt_cup at the head (fit test 2026-11-10) |
| 608 seat 21.9 / ledge 20 | good | fit test 2026-11-10 |
| Square head in cup pocket, thumbscrew + 8 mm lip nut | good | fit test 2026-11-10 |
| #8 pilot / clearance | 3.6 / 4.6 | gear3d planetary fidget |
| Other screw joints | #8-32 machine screw + captive hex nut (8.7 AF, 3.2 thick) | user 2026-11-11: through-bolt into a nut, not self-tapping ("I find that satisfying"); the eight spine pockets have the newer dimensions below |
| Spine hex hardware, all 8 pockets | head measured 10.9 AF x 4.5 tall; rod measured about 6.1; model 11.3 AF x 4.8 deep with a 0.6 opening lead-in and 6.8 through-bore | user 2026-11-14; this row remains the head geometry. The 11.1 AF x 5.5 mating nut is now parameterized separately for the lugs below; update the remaining parts one at a time |
| Spine-to-lug nuts, 4 pockets | nut measured 11.1 AF x 5.5 tall; coupon-selected pocket 11.3 AF, 3.0 capture depth, 6.8 through-bore, 18 x 3 downward collar | user 2026-11-14: the middle coupon feels good for both nut and bolt. The nut may protrude; preserve the original 6 mm flange as its load-bearing roof |
| Printed threads | M12 x 1.75, BOSL2 $slop 0.15 | test knob + lock bolt printed 2026-11-10: runs smooth |

## Parts (print orientation, supports)

| Part | Qty | Print | Notes |
| --- | --- | --- | --- |
| mount | 1 | front face down, tree supports (the click block's channel lips are a 12 mm flat overhang at 12.5 mm; Studio flags it as a floating cantilever) | click-in block + two rails + deck over the tongue + front cheek + 8 mm stub axle; 2 hex nuts slide into the rails' outer faces |
| rear_cheek | 1 | flat | M12 thread for the axle bolt, arc slot for the lock, crossbar bolted to both rail ends (2 #8 x 3/4 + nuts) |
| lug_front, lug_rear | 1 + 1 | flat, bearing face down | 608 each; rear has the lock boss (M12). The spine captures two bolt heads per lug; each 6.1 shank passes down through a 6.8 bore into an 11.3 AF nut collar under the flange. Print/test `lug_front` first |
| spine | 1 | upside down, no supports | drone-frame style (user 2026-11-12: "not so blocky and boring"): waisted bar, 7 diamond windows (45 deg, self-supporting), swept ear wings; all 8 top-opening hex pockets use the 2026-11-14 measured hardware. v2 (2026-11-13, folds flat): pivots at x +-56 front, +-29 back, full-depth gusset under the front wings |
| spine_hex_coupon | 1 test only | pocket openings down, matching the spine | left-to-right: 11.1 / 11.3 / 11.5 AF. Physical result 2026-11-14: middle 11.3 feels good for both nut and bolt; 4.8 depth leaves the bolt head barely shy, while the taller nut would need more depth to sit shy |
| arm | 4 | flat | tapered (28 -> 20), knuckle bore 11.5 on the spigot, window, side flutes, 6.8-wide rod slot with centers 47..145 from the pivot |
| cup_front_r/l | 1 + 1 | on the outer wall | rounded shelf + side wall that ramps down by 18 mm (ports start at 19); #8 nut in the shelf top |
| cup_back_r/l | 1 + 1 | on the outer wall | rounded shelf, side + back walls that swoop up to the lip, lip with a printed nut + thumbscrew; #8 nut in the shelf top |
| knob8_hinge | 4 | bearing face down | scalloped knob; a #8-32 x 3/4 socket head cap screw's head presses in from below (vise; hex socket stays reachable). Up through knuckle + ear into the nut: tip flush with the spine top |
| knob8_cup | 4 | bearing face down | same with #8-32 x 1: up through the arm slot + shelf into the nut, tip 0.6 under the laptop |
| axle_bolt | 1 | knob down | rear 608 axle, threads into the rear cheek |
| lock_bolt | 1 | knob down | roll lock through the arc slot into the rear lug |
| thumbscrew, lip_nut | 2 + 2 | knob down / flat | press the palm-rest corners down |

## Arm head (measured by the user 2026-11-11)

| Item | Value |
| --- | --- |
| Tongue (cast plate the block clicks onto), total height | 116 (115.9) |
| Tongue top above the top of the click block | 38 |
| Tongue width above the block | within the block channel's top width, +-9 (stand-in uses +-9.5) |
| Pipe (D-loop from the tongue top back to the hub) | d 13 |
| Hub (arm joint) | d 43.3, 44 thick, centre 60 behind the tongue front |
| Pipe path, hub height, bracket | from the user's side photo (8.4 px/mm, +-5 mm): params `PIPE_PTS`, `HUB_Z`, `BRACKET` |

Fit on the arm (v2 mount printed white 2026-11-12, user's photo): the tongue top ends roughly
halfway up the window between block top and deck, so it stands only ~20 above the block top
(photo estimate); the 38 was where the user's part stops touching, not the tip. The deck has
~15-20 spare. The user likes the extra height: KEEP it; drop the deck only if they ask.

Consequence: everything over the tongue must sit above block top + 38. The deck underside is
3 mm over it (z 78.5), the roll axis went up 40.5 to z 103.5 (laptop bottom up the same), and
the old floor + centre rib became two rails at x +-12..24 either side of the tongue and pipe.
The rails' bottoms stay at z 50 behind the block (hub top ~40, bracket ~35). The rear cheek
bolts onto the rail ends with two #8 x 3/4 screws into hex nuts slid into the rails' outer
faces. `assembly.py` sweeps every part against an arm-head stand-in (tongue, pipe, hub,
bracket) with 2 mm clearance.

## Strength (fit test 2026-11-10)

The snapped bolt_cup split cleanly between two layers at the head/shank corner: smooth face on
smooth face. The bolts print head down, so the clamp pulls the head off the shank straight across
the layer bonds. At the profile default (2 walls, 15% infill) the shank ring between the outer
walls and the pin-hole walls is mostly sparse infill, and the corner is sharp. Structural parts
are sliced with `--walls 4 --infill 30`. Since 2026-11-12 the hinge and cup clamps are #8 socket head
screws + hex nuts (steel in tension, plastic only squeezed); see "Hardware to buy".

## Hardware to buy (upper half)

Knobs come last, after the arms (user 2026-11-14). They will capture hardware internally and
their heights must be sized around the actual bolt lengths the user has. Their slicer jobs will
need a pause at a precisely chosen layer so the hardware can be dropped in before the cavity
closes. The user described both captive nuts and dropping bolts into the print; confirm which
item each knob captures before changing their geometry. The 2026-11-13 gold SHCS knobs are spares.
Listed at Home Depot (checked 2026-11-13): 3/4 in = Everbilt 35642 Phillips hex 25-pack
(homedepot.com/p/203437537), 806402 zinc 50-pack (/p/204283034), Everbilt 810811 slotted hex
8-pack (/p/204791404); 1 in = Prime-Line slotted indented hex 100-pack (seen in search, listing
not confirmed). The four new spine-to-lug bolts are approximately 1 in / 25 mm for the measured
6.1 mm shank hardware; confirm the exact standard and length against the physical bolt. The old
list still applies to unchanged joints: 3/4 in x 6 (2 rear cheek, 4 hinge), 1 in x 4 (cups), plus
their #8 nuts. Cheek screws can use any head (round counterbores, turned with a driver).
Also still to print: a second thumbscrew + lip_nut pair (only the orange fit-test pair exists).

## Folding (user 2026-11-13: "folds smaller")

The front arms fold back and the rear arms fold forward, side by side along the spine: the
front pivots sit wider (x +-56) than the rear (x +-29), so a folded front arm lies outside a
folded rear arm. Rule: PX_F - PX_B >= the two arms' half widths where they overlap (23.6) + a
gap. Each wing stays +-EAR_R wide for WING_FLAT (16) before its ear, so a folded arm body (which
starts 14 from the pivot) passes it 1 mm clear. Cups slide along the slots to sit apart when
folded, or come off. Fold the rear/inner arms forward first, then the front/outer arms back;
unfold in reverse order. Moving both arms on one side together makes their sweep paths cross.
Committed `fold_check.py` sweeps that complete sequence with the four generated arm meshes,
checking every arm against the generated spine and every arm pair that can approach on the same
side; opposite-side arms remain in disjoint half-planes. `model.py` runs it automatically and
writes `output/fold_report.json`.
v1 spine (pivots +-32, printed 2026-11-12) could not fold: the front and rear arms met end to end.

## Arm slot calibration (user 2026-11-14)

The old long slot was 4.8 mm for an approximately 4.1 mm rod. The new hardware rod measures
about 6.1 mm, so all four identical arms now use a parameterized 6.8 mm slot: 0.35 mm nominal
clearance per side. Its centerline begins at 47 mm instead of 45 mm and still ends at 145 mm.
This leaves a calculated 3.1 mm web after the decorative window while retaining at least the
5 mm conservative fluted-side wall requirement. The deployed front and rear cup positions are
checked against an 8 mm minimum margin at both ends of the slot on every build. The 11.5 mm
knuckle bore is unchanged because it fits the separate 11.0 mm printed hinge spigot.
The same build also sweeps an actual-diameter 6.1 mm rod proxy through the complete exported STL
slot, including both rounded endpoints, requires at least 0.3 mm surface clearance, and writes
`output/slider_report.json`.

## Axes, contacts, clearances

- Bearing rule (user, 2026-11-10): full screw tension may press on ONE ring of a bearing
  only, never across inner and outer ring (that loads the balls).
- Roll: both 608s pressed into the lugs; each lug's ledge (d 20) touches only the outer ring.
  Front 608 = locating bearing: on the mount's 7.95 stub, the 9.8 shoulder touches only the
  inner ring, no screw acts on it. Rear 608 = floating: on the axle bolt's 7.95 tip with NO
  shoulder (the cheek has a d 13 x 0.5 relief), so nothing fixed touches its inner ring.
  The axle bolt's knob stops on the cheek; tightening it loads only the cheek.
- Roll lock: lock bolt in the rear lug's boss through the arc slot; the lug face is 0.2 off
  the cheek and clamps on it. The path is knob -> cheek -> lug face; the rear 608 slides
  0.2 along its tip, so no lock force crosses a bearing.
- Arm hinges: the knuckle turns on the ear's 11 mm printed spigot (bore 11.5); the #8 screw only
  clamps: knob face -> knuckle -> ear -> nut. The spigot ends 1 mm above the knuckle bottom, so
  the knob always bears on the knuckle.
- Cups: #8 screw up through the knob and the arm slot into the nut in the cup shelf. Loose,
  a cup slides and swivels to meet any corner.

Clearance rules in `assembly.py` (pairs whose bounding boxes never come within 5 mm over the roll range are skipped): fixed parts (mount, rear cheek, axle bolt) vs everything
that rolls >= 0.5 mm over the full +-12 deg sweep, except the designed gaps: rear cheek vs
rear lug and lock bolt >= 0.1, mount vs front lug >= 0.3. The laptop stand-in may touch the
cups, cup bolt heads and thumbscrew tips (contact, no overlap) and must stay >= 1 mm from
everything else. Bearings, pins and screws are not modelled; the four new lug nuts are modelled
at their measured 11.1 AF x 5.5 envelope so their downward protrusion is included in the sweep.

## Open checks

- Arm head vs the floor: WRONG at first (3 mm relief); fixed by the rails + deck redesign, see "Arm head".
- Printed M12 threads: checked 2026-11-10, the test knob runs smooth on the lock bolt
  (PLA, 0.20 mm layers).
- Lug pair: printed in black and installed 2026-11-14. The 11.3 AF pockets fit, but the
  installation exposed a mechanism error: the spine captured each bolt head against rotation
  while the facing lug captured its nut against rotation. Once the two mating surfaces were
  constrained, neither side could turn to engage or tighten the thread; uncontrolled thread
  phase means matching the pocket angles would not solve it. Installation required forcing a
  hex and marred the plastic. Future rule: every threaded joint must leave exactly one member
  rotatable during assembly--normally a driver-accessible bolt head opposite one captive nut,
  or captured hardware inside a knob that itself rotates. Never capture both ends in stationary
  mating parts. The installed parts are accepted; no lug reprint is planned.
