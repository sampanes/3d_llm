# Phone stand with a toothed tilt hinge

A desk / nightstand stand for one phone (in its case). The phone slides down into a cradle
whose side rails and bottom lip curl over the front edges without covering the screen. The
cradle tilts on a Hirth (toothed face) hinge, the same tooth form as the laptop flip
holder's arm hinges: loosen the knob, pull the cradle about 2 mm off the teeth, turn it,
then tighten.

Tilt only (no swivel, no portrait/landscape spin). No charging cable.

## Phone (measured by the user, with case)

| What | Value | Notes |
|---|---|---|
| Width at widest | 76.4 | rounded edges; section modelled as a 76.4 x 13.1 rounded rectangle, r 5.5 (estimated from a photo) |
| Thickness | 13.1 | |
| Lip over each front edge | 4.39 | holds the phone without covering the screen |
| Centre of gravity | 82.4 above the bottom | |
| Side buttons | from 82 up | rails must stop below this |
| Flat back | up to 100 | camera bump above |
| Bottom edge | mic, two speaker grilles, USB-C in the middle | floor has a 56 mm slot under them |
| Length | not measured | not needed: the phone slides in from the top |

## Hard dimensions

| Item | Value | Tolerance |
|---|---|---|
| Channel clearance | 0.6 per side around the phone section | |
| Side rails | 78 tall at the back, sloping 10 down to the front | under the 82 buttons |
| Back plate | 97 tall at the centre (arched) | under the 100 camera line |
| Tilt axis | 60 up the phone, 29 behind the phone back, 88 above the desk | raised from 80 so the cradle can face down |
| Tilt steps | 30 teeth = 12 deg; meshes at 30, 42, 54, 66, 78, 90 (straight up), 102, 114, 126 (36 deg face down) | all swept clear in model.py; 138 hits the foot |
| Tooth face | r 10 teeth, land r 10..13 flat on flat, 60 deg flanks, 0.2 gap, 15% tip cut | as the laptop holder |
| Bolt | 1/4-20 hex bolt, 1-1/4 in (or 1-1/2 in); head trapped in the post | stack 17.5 under the head |
| Knob | the laptop holder's gold `knob_q20`, nut dropped in at the Z 10.0 pause | |

## Parts (print orientation is the STL as written)

| Part | Qty | Orientation | Notes |
|---|---|---|---|
| base | 1 | foot down | hex head pocket and teardrop disc pocket are self-supporting (point up) |
| cradle | 1 | standing on its floor, phone opening up | rails, lips, windows, stalk underside all <= 45 deg |
| disc | 2 | flat, teeth up | identical; one drops into the post, one into the cradle hub, teardrop point up |
| knob_q20 | 1 | bearing face down, pause after layer 50 (Z 10.0) | drop a 1/4-20 nut in |

Assembly: disc into each pocket (point up), bolt from the post's outer face (head in the
hex), through post, both discs, hub, then the knob. Tooth phase is built in: with both
discs keyed point up the teeth mesh at the angles above.

## Look

Foot 96 x 116 (neck swept back so the cradle bottom clears it face down), a curved neck rising to a teardrop head, cradle with diamond windows in the
back plate (same windows as the laptop holder's spine).

## Tactical style, modular cradle (current design, STYLE "tactical")

The parts in `tactical.scad` replace the original base/cradle above. The cradle is two parts so that
only a small piece depends on the phone:

| Part | Sized to the phone? | Notes |
|---|---|---|
| spine (`m_spine`) | no, the same for every phone | hub, back plate (phone back rests on its face), windows, rim, 4 stud holes; ~39 g |
| shoe (`m_shoe`) | yes: width, thickness, lip, clearance | floor (6), screen-edge lips, 70 mm side rails, pad pockets; ~19 g |
| pads (`m_pad`) | no | identical to the printed `t_pad` strips (54 long, `M_PAD_Z` = `T_PAD_Z`); need rails >= ~70 |

Joint: a dovetail tab on the shoe's back (mouth 16, depth 3.5, 30 deg flanks, 22 long) hooks into an
entry pocket in the spine's face and drops into the slot below it. The tab's underside and the slot's
seat are 45 deg, so the phone's weight pulls the shoe back against the spine. Fit clearance per side
`M_DT_CLR` 0.05, from the coupon (2026-12-20, brown PLA Basic, upright): 0 does not go on,
0.05 no wiggle and no resistance (chosen), 0.10 slides but visibly wiggles. Fit coupon: `m_coupon_slot` + `m_coupon_tabs`
(clearances 0 / 0.05 / 0.10 / 0.15, labelled in 0.01 mm).

### Loads (phone 230 g, CoG 82.4 up; cradle frame)

| Tilt | Into the spine | Down onto the shoe floor | Forward pull | Tip moment |
|---|---|---|---|---|
| 30 | +1.95 N | 1.13 N | 0 | 0 |
| 90 | 0 | 2.26 N | 0 | 0 |
| 126 | -1.33 N | 1.83 N | 1.33 N | 109 Nmm (2.7 N at the 40 mm rail tops) |

Tilts above 90 pull the phone off the spine; that load runs rails -> floor -> tab neck -> dovetail.
Sized for it (2026-12-20): tab neck 54 mm2 (was 35), floor strip behind the speaker slot 4.65 deep
(was 3.2; slot now 5 wide, round ends). The 6 mm floor needed a 2.5 mm 45 deg bevel on the shoe's
front-bottom edge to clear the deck at 122..126.

Slimming pass (2026-12-20, from `render_slim.py` -> output/slim_sheet.png, a section sheet with
measured thicknesses): spine width `T_CW` 44 -> 42.3 so its sides run flush with the shoe
(`M_W` = PH_W/2 + CH_CLR + M_WALL; keep the two equal if the wall changes), windows `T_WIN_X` 26.5 /
`T_WIN_W` 14 so the outer frame bars are 8.1 (were 10.8) and the centre column stays 39. Left alone
on purpose: hub + stalk (the hinge load path), tab neck and the 3.2 behind the slot, 6 mm floor,
5.7 mm rim (it is what stiffens the 3.2 plate), rail walls (pad pockets already take them to 2.1).
Rails 40 -> 70 (2026-12-20) so the pad strips already printed with the arm fit: the 40 mm shoe had
orphaned them. Rail tops stay under the phone's buttons (82). Shoe 14 -> 19 g; sweep still clear.

Per-phone shoes: params PHONES holds PH_* overrides per phone; `set PHONE=b` before the build
writes output/m_shoe_b.stl (the default build stays phone a). Only the shoe changes; spine, discs and
pads are shared. All checks pass for phone b (CoG margin 34.6 mm at tilt 126 with an estimated PH_COG 90).

Top hook (M_HOOK): each shoe rail grows an upright beside the spine edge with a finger that
sits 0.3 mm behind the top gold stud (ZT - T_CSTUD_Z[1]); a forward pull on the shoe's top
presses the finger on the stud head. Fits the printed spine (studs only, no spine change).
Assembly: lift the shoe M_LIFT (24.2; the entry pocket allows up to 26.5) so the fingers clear
the spine top, push back, drop. Checks: shoe vs studs seated, and the shoe on its way in
(lifted + forward, lifted, half and 4/5 down) vs spine and studs. Undersides are 45 deg, no supports.
The finger height follows the stud, not the rails, so any rail height works.

Arm-head clearance (t_fin_clear): was an 80 mm cylinder that scooped 2.8 mm out of the back
rim on the arm side (z 86-110) where nothing passes; now only the arm's width + T_FIN_CLEAR_X.
The spine printed before this keeps that groove (cosmetic).

Sharing (MakerWorld): the shoe is the only per-phone part, so it is published as ONE OpenSCAD file
for MakerWorld's Parametric Model Maker (single file, no local includes, no roof()):
`makerworld.py` writes makerworld/phone_shoe_maker.scad from stand.scad + tactical.scad (only
the items the shoe and pads use) and checks it renders the same shoe as output/m_shoe.stl.
Plates: mw_plate_1 = shoe, mw_plate_2 = 2 grip pads (pads follow rail height and phone thickness),
mw_plate_3 = fit test (2026-12-26): the shoe cut flat at FLOOR_T + PH_LIP + 6 (floor, lips, rail
stubs, lower dovetail tab), so a user tries phone, lips and dovetail on the spine before the whole
shoe. makerworld.py checks it equals output/m_shoe.stl cut at that height (0.000 mm3). Default
84.6 x 21.2 x 16.4, ~13 g (the 6 mm floor is most of it); range corners 6.6 g (55 x 7, lip 2)
to 19.8 g (100 x 17.5, lip 8), all watertight, one body, no OpenSCAD warnings. Its check renders a
copy of the file calling plate 3, not `use <>`: a used file's $fn does not reach its modules.
Customizer ranges = the t_* phones in params PHONES, each built and passing every check:
width 55-100, thickness 7-17.5, lip 2-8, rails 30-90, phone clearance 0.3-1.0, dovetail 0-0.2.
Thick phones: the shoe's front-bottom bevel grows above 13.75 mm (M_FRONT_T0, M_FRONT_K) so the
front corner clears the deck at tilts 114-126 (a 15 mm phone touched it with the fixed 2.5 bevel).
Wide phones (wider than the spine): the hooks are cut clear of the phone channel.
The universal parts (base, arm, knob, spine, discs, studs) go up as ordinary print files.

### Print status

| Part | Status |
|---|---|
| base (black + gold inlays) | printed 2026-12-19 |
| arm + 2 pads (black + gold inlays) | printed 2026-12-19 (pads are the old long ones; shoe uses `m_pad`) |
| knob + 8 studs (gold, black mark) | printed 2026-12-20; 4 studs in the deck, 4 for the spine |
| dovetail coupon | printed 2026-12-20; 0.05 chosen |
| spine (BLACK, colourway C) | sliced, job phone_m_spine_blk (1h43, 46 g, 6 mm brim: stands on a 76.6 x 6.5 strip, auto brim skipped it) |
| shoe, phone a + 2 x disc (brown) | job phone_m_shoe is pre-hook: re-slice the shoe with hooks; discs already printed |
| shoe, phone b + 2 x disc (brown) | printed 2026-12-20 (no hook); discs in use |
| shoe, phone b with top hooks (brown) | printing 2026-12-23, job phone_m_shoe_b2 (1h08, 25.2 g) |
| pads | use the 2 printed with the arm (same part as `m_pad`) |
| shoe, iPad mini 6 landscape (brown) | printed 2026-12-23, job phone_m_shoe_ipad_mini (38 min, 19.3 g; rails 30, no hooks) |

Knob print orientation (2026-12-25): mark DOWN on the bed (t_knob_flip), black mark in the first
2 layers; the nut goes in at the pause before the layer with top Z 23.6 (pocket roof at 23.4,
about 87% through). Same part, only turned over.
