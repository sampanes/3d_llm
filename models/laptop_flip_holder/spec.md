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
  (4 x 25.15, 4 x 30.15), #8 machine screws, and the measured approximately 1/4 in
  hardware now used by the spine, hinges, and arm sliders. No M8 rod.

World frame = the user's `mockup.blend`: X right, Y back (screen hangs at -Y), Z up, mm.

## Dimensions

| Item | Value | Source |
| --- | --- | --- |
| Laptop footprint | 354 x 235 | maker spec |
| Base thickness | 10 placeholder (9-16 closed incl. lid) | the back-cup thumbscrews take up any value |
| Hinge edge | y -13.3 | user's mockup |
| Ports from hinge edge | USB-C 19, audio 38 | measured by the user |
| Roll axis | along Y at x 0, z 103.5 | raised to clear the measured arm head |
| Roll range | +-12 deg | |
| Laptop bottom | z 144.9 | arm top (6 under the spine top) + 9.4 retainer shelf (2026-12-04 rack) |
| 608 seat | 21.9 press, ledge 20 | fit coupon (gear3d) |
| Pin core hole | 4.3 slide with two 4.1 x 2 mm pinch rings (1 mm tapers) at 30% / 70% of the length; push by hand, never hammer | 4.1 was too tight over 25-30 mm vertical cores: hammering the pin in snapped a bolt_cup at the head (fit test 2026-11-10) |
| 608 seat 21.9 / ledge 20 | good | fit test 2026-11-10 |
| Square head in cup pocket, thumbscrew + 8 mm lip nut | good | fit test 2026-11-10 |
| #8 pilot / clearance | 3.6 / 4.6 | gear3d planetary fidget |
| Other screw joints | #8-32 machine screw + captive hex nut (8.7 AF, 3.2 thick) | user 2026-11-11: through-bolt into a nut, not self-tapping ("I find that satisfying"); the eight spine pockets have the newer dimensions below |
| Spine hex hardware, all 8 pockets | head measured 10.9 AF x 4.5 tall; rod measured about 6.1; model 11.3 AF x 4.8 deep with a 0.6 opening lead-in and 6.8 through-bore | user 2026-11-14; this row remains the head geometry. The 11.1 AF x 5.5 mating nut is now parameterized separately for the lugs below; update the remaining parts one at a time |
| Spine-to-lug nuts, 4 pockets | nut measured 11.1 AF x 5.5 tall; coupon-selected pocket 11.3 AF, 3.0 capture depth, 6.8 through-bore, 18 x 3 downward collar | user 2026-11-14: the middle coupon feels good for both nut and bolt. The nut may protrude; preserve the original 6 mm flange as its load-bearing roof |
| Gold knob hardware, 8 identical | 1/4-20 x 1-1/4 in hex bolt (31.75 under-head), measured nut 11.1 AF x 5.5; knob pocket 11.3 AF x 6.0, 4.0 bearing floor, pause Z 10.0 after layer 50 at fixed 0.20 | user 2026-11-14: knobs capture the nuts and rotate; the stationary bolt heads remain in the spine or laptop retainers. The 26.8 mm capped tower hides the hinge's worst-case 20.55 mm bolt protrusion |
| Retainer slider hardware, 4 identical | measured head 10.9 AF x 4.5; pocket 11.3 AF x 5.5 with 0.6 lead-in; 6.8 bore; 3.9 load-bearing floor in a 9.4 shelf (3.0 under the rack grooves); 20.0 minimum boss | same 1/4-20 x 1-1/4 in bolt and rotating captive-nut knob as the hinges. The deeper application pocket leaves the head about 1.0 mm shy of the hard laptop plane; cover the support face with about 0.8 mm adhesive felt/TPU |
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
| cup_front_r/l (front adjustment fins) | 1 + 1 | base down, no supports | rounded 9.4 mm shelf (rack grooves underneath) + 10.5 mm tall side fin that ramps away before the first port at 19 mm; top-loaded 1/4-20 head on a 3.9 mm floor |
| cup_back_r/l (rear scoop grabbers) | 1 + 1 | base down; tree supports below the upper lip | deep rounded scoop with rising side/back walls, M12 upper pressure adjuster, and the same top-loaded 1/4-20 slider interface |
| knob_q20 | 8 | bearing face down; fixed 0.20 layers; pause after layer 50 at Z 10.0 | one universal gold 26 mm scalloped knob. Drop a plain 1/4-20 nut into each calibrated 11.3 AF pocket, then the print contracts to a 7.2 mm blind well and closes as a capped teepee. Four serve the hinges; four serve the laptop retainers |
| knob_wing | 1 | rim down, wings up; no supports; 4 mm brim | loose wing key for any 26 mm scalloped knob (q20 and the #8 spares). Slide it up over the tower: the 0.4-clearance socket keys on the six scallops and a 45-degree seat stops it on the grip edge, rim 2.4 mm off the arm. Pinch the 74 mm wings like a wing nut. Fits every knob position: tightest is the front hinge (lug_front at r 40, mount at r 32 but 5 mm deeper than the key) |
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
3 mm over it (z 78.5), and the roll axis went up 40.5 to z 103.5. The laptop support plane rose
with that redesign and another 3.5 mm when the former 5 mm retainer shelf became 8.5 mm.
The old floor + centre rib became two rails at x +-12..24 either side of the tongue and pipe.
The rails' bottoms stay at z 50 behind the block (hub top ~40, bracket ~35). The rear cheek
bolts onto the rail ends with two #8 x 3/4 screws into hex nuts slid into the rails' outer
faces. `assembly.py` sweeps every part against an arm-head stand-in (tongue, pipe, hub,
bracket) with 2 mm clearance.

## Strength (fit test 2026-11-10)

The snapped bolt_cup split cleanly between two layers at the head/shank corner: smooth face on
smooth face. The bolts print head down, so the clamp pulls the head off the shank straight across
the layer bonds. At the profile default (2 walls, 15% infill) the shank ring between the outer
walls and the pin-hole walls is mostly sparse infill, and the corner is sharp. Structural parts
are sliced with at least `--walls 4 --infill 30`. The final hinge and retainer-slider clamps use
1/4-20 steel bolts plus plain hex nuts embedded in rotating knobs (steel in tension, plastic only
squeezed); the rear-cheek screws remain #8. See "Hardware to buy".

## Hardware to buy (upper half)

The measured 6.1 mm shank, 10.9 mm head flats, and 11.1 x 5.5 mm nut resolve to ordinary
1/4-20 hardware. Design length is **1-1/4 in / 31.75 mm under the head**. Home Depot listings
checked 2026-11-14: Everbilt stainless hex bolts, model 812220, five-pack (buy two packs for
eight plus two spares), `homedepot.com/p/302007771`; Everbilt zinc-plated plain hex nuts,
model 802181, ten-pack, `homedepot.com/p/204274116`. Do not substitute nyloc or flange nuts
inside the knobs. The existing 2026-11-13 gold #8 SHCS knobs are now spares.

The eight new knobs capture the nuts, not the bolts. At the four hinges, each bolt head is
captured by the spine while the knob remains free to rotate. At each laptop retainer, the bolt
head enters from above and bears on a 3 mm printed floor; the knob/nut remains the sole rotating end.
The slider clamp stack is arm 16 + retainer load-bearing floor 3 = 19 mm. With a 31.75 mm bolt
and the knob's 4 mm floor, a full 5.5 mm nut remains engaged with 3.25 mm of thread beyond it;
the absolute full-nut stack limit is 22.25 mm.

Unchanged rear-cheek screws may still use the earlier #8 hardware and driver-accessible heads.
Also still to print: a second thumbscrew + lip_nut pair (only the orange fit-test pair exists).

## Laptop retainers (2026-11-15 redesign)

The front parts are locating fins, not top clamps: their side wall rises 10.5 mm above the shelf
(175% of the previous 6 mm height, requested 2026-11-15), stays full height for the first 12 mm from the hinge edge and
then ramps into the shelf before the first laptop port at 19 mm. The rear parts remain deep scoop
grabbers with rising side/back walls and the already fit-tested M12 pressure adjuster above the
laptop. Retainers are allowed to swivel about their slider bolt as well as move along the arm slot;
do not add an arm-edge key that would prevent the four arms from accommodating different widths.

The former 5 mm/#8 shelf is now 8.5 mm: 3.0 mm of solid load-bearing floor plus a 5.5 mm top-opening
hex recess. A 20 mm local boss leaves 3.13 mm outside the 11.9 AF lead-in's hex corners, and the
measured 10.9 AF head has 2.05 mm of contact land per side around the 6.8 bore. Base-down printing
puts the floor layers in compression when clamped and makes the vertical hardware fit accurate.
The rear scoop needs removable tree support below its upper lip; the front fin needs no support.

Laptop corner radii, feet, vents, and speaker positions have not yet been measured. First physical
test should therefore be one right front fin plus one right rear scoop. Insert the bolt first, then
cover the pocket and every laptop-contact face with thin adhesive felt or TPU. Verify the head stays
below the hard support plane even under load, plus port clearance, foot clearance, scoop reach, and free
sliding/swivelling before printing the mirrored pair. For compact folding, treat all four retainers
as removable until a retainer-inclusive fold arrangement has been physically checked.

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
- Arm hinges: the knuckle turns on the ear's 11 mm printed spigot (bore 11.5). A 1/4-20 bolt
  head is captured in the spine and its shank points down through the spigot; the embedded nut
  rotates with the knob below. Clamp path is bolt head -> ear -> knuckle -> knob/nut. The spigot
  ends 1 mm above the knuckle bottom, so the knob always bears on the knuckle.
- Laptop-retainer sliders: the 1/4-20 bolt head enters from the laptop side into an 11.3 AF x
  5.5 pocket and bears on a 3 mm printed floor. Its shank passes through the 6.8 arm slot into
  the same rotating captive-nut knob below. Clamp path is head -> retainer floor -> arm ->
  knob/nut. The measured 4.5 mm head remains about 1.0 mm shy of the bare support plane.

Clearance rules in `assembly.py` (pairs whose bounding boxes never come within 5 mm over the roll range are skipped): fixed parts (mount, rear cheek, axle bolt) vs everything
that rolls >= 0.5 mm over the full +-12 deg sweep, except the designed gaps: rear cheek vs
rear lug and lock bolt >= 0.1, mount vs front lug >= 0.3. The laptop stand-in may touch the
cups, cup bolt heads and thumbscrew tips (contact, no overlap) and must stay >= 1 mm from
everything else. Bearings, pins and screw shanks are not modelled; the four new lug nuts are
modelled at their measured 11.1 AF x 5.5 envelope, and the four retainer bolt heads are modelled
at their measured 10.9 AF x 4.5 envelope so laptop clearance is checked rather than assumed.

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
- Gold nut knobs: CAD targets standard 1/4-20 x 1-1/4 in bolts, but confirm the purchased or
  on-hand bolt's actual under-head length before printing all eight. The final sliced G-code must
  be inspected to prove its pause occurs after layer 50 at Z 10.0, before the first capture-taper
  path at Z 10.2. At the pause, all eight nuts must sit below the rim and all insertion bolts must
  be removed before resume.

## Toothed hinges (user 2026-12-03)

Prototype assembled and used for an evening. Verdict: "it bows and doesn't stay put no
matter how much I tighten." The ear/knuckle faces were flat and smooth, so only friction on a
26 mm disc resisted a 100-150 mm arm lever, and the 8 mm knuckle / 7.6 mm ear (2.8 mm under the
bolt head) flexed. User: "thicken and add grooves to these joints such that they interlock more
and more when tight."

Round 2 (teeth only, arms 5 lower) was sliced as a test pair (hinge_coupon_teal, printed
2026-12-03). User then asked for: teeth "recessed about 50% on each surface ... protrusion proud
of the surface but also cut ins shy of it, and the flat area around teeth touch flat to flat",
"a lot more strength for the bowing", and accepts buying longer bolts. Round 3 (current):

- Face: flat land ring at `HIRTH_ZP` from `HIRTH_R` 9 to `HIRTH_LAND_R` 12.5 where ear and
  knuckle bear flat on flat; inside it 24 Hirth teeth (15 deg steps, 60 deg flanks, every facet
  through a point on the axis) standing half above and half below the land plane (2.04 mm valley
  to peak at r 9). Each part's tooth sheet sits `HIRTH_GAP`/2 = 0.1 into the part (flank play
  ~0.1 mm) and its peaks are cut back `HIRTH_TRUNC` 0.15, so the land takes the clamp. Outside
  the land each part steps back `HIRTH_RIM` 0.3, so the knuckle neck never rubs a wing.
  Geometry: one stepped polyhedron `hirth_cap` (knuckle); the ear is it mirrored about the land
  plane and turned half a tooth. Ring points include the half-tooth-shifted set, so both walls
  at r 9 share facets (otherwise 0.008 mm^3 chord overlap).
- Phase: teeth are phased per pivot to the deployed arm angle (`HINGE_PHASE`), so the current
  laptop fits exactly; folding is a whole-tooth turn (90 deg = 6 teeth). To swing an arm: back
  the knob off ~1.5 turns, drop the arm `HZ_LIFT` (1.53 mm), turn, re-seat, tighten.
  fold_check.py models that drop while an arm moves; spine/arm clearance 0 (land contact).
- Strength: `SPINE_H` 16 -> 22 (spine and arms), `ARM_DROP` 6: joint 28 thick, knuckle 14 (12.8
  under its valleys, vs 8), ear 14 (8.0 under the bolt head, vs 2.8). Stiffness ~ h^3: arms and
  spine ~2.6x, knuckle ~4x, ear wings ~6x. Laptop height unchanged (bottom 144.0, 2.5 above the
  spine top).
- Bolts: all eight knob bolts become 1/4-20 x 1-1/2 in (`KNOB_Q20_BOLT_LENGTH` 38.1): hinge stack
  23.2 (tip 14.9 into the knob), retainer stack 25.0 (tip 13.1, 3.6 past a full nut). Same gold
  knobs. Lug bolts unchanged: their spine pockets are `SPINE_H - SPINE_H_LUG_REF` (6) deeper.
- Reprint: spine + 4 arms. Knobs, retainers, roll head unchanged. Test pair:
  `hinge_coupon_ear` + `hinge_coupon_knuckle`.

## Slider rack (user 2026-12-04)

User: "for the swingy arms i almost wanna add a sort of tiny-toothed 'ridged' strip on each side
of the bolt channel and opposite ridges on the bottom of my thingies that I place." Retainers
only held by friction on the arm top; this makes them lock in steps.

- Arm: two strips of cross ridges on the arm top, lanes `RACK_Y0` 4.0 to 8.0 off the slot axis,
  from x `RACK_X0` 39 to the tip, clipped `RACK_EDGE` 2 inside the arm outline. Ridges
  `RACK_PITCH` 2.0, `RACK_H` 0.8 tall, 45 deg flanks (90 deg V), 0.4 crest flat, crests at
  x = k * pitch from the pivot.
- Retainers: matching V grooves cut up into the base (the ridge profile grown `RACK_GAP` 0.1,
  lanes `RACK_LANE_CLR` 0.3 wider each side), phased to each bolt's design radius (`CUP_ARM`,
  written by model.py) so the current laptop position is seated. The rest of the base bears flat
  on the arm top. About 0.14 mm play along the arm.
- Why ridges on the arm and grooves in the retainers: the arm prints top up; the retainers print
  base down, where a groove is a 45 deg overhang and a ridge would stand on its tip.
- Floor: the grooves take 0.9 out of the retainer floor, so `SLIDER_FLOOR` 3.0 -> 3.9 and
  `SHELF_T` 8.5 -> 9.4 (3.0 still under the bolt head). Laptop rises 0.9 (bottom 144.9).
  Retainer stack 25.9: a 1-1/2 in bolt reaches 12.2 into the knob, 2.7 past a full nut.
- Use: loosen the knob about one turn so the retainer lifts off the ridges, slide, re-tighten.
  Steps of 2 mm. The grooves follow the deployed arm angle: if an arm is turned to another tooth
  for a different laptop, the retainer crosses the ridges at that angle and will not seat.
- Reprint: 4 arms (with the hinge round 3) + 4 retainers. Test pair: `rack_coupon_arm` (arm tip
  end from z 6 up, slot end included so it is one piece) + `rack_coupon_cup` (real pocket, floor
  and grooves). Its short stack takes the current 1-1/4 in bolt and a gold knob.
