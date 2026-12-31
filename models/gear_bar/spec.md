# Gear bar v1 (handheld gear fidget)

A handheld bar with two spur gears on 608 bearings. Turn the crank post on the big gear, or
flick the small gear with a thumb while holding the grip. First module of a gear fidget family
laid out on the 28 mm openGrid pitch, so later modules and wall adapters share hole positions.

## Requirements

- Handheld, with a real grip (a planetary fidget without one was unpleasant to hold).
- Standard 1/4-20 hex nuts used as nuts, not weights.
- Bearing clamp rule (docs/mechanisms.md): every screw's clamp force goes through ONE ring only.
- Every axle and mounting hole on the 28 mm grid.
- Start small and simple.

## Hard dimensions

| Item | Value | Note |
|---|---|---|
| Gear module / pressure angle | 2.0 / 20 deg | unshifted spur |
| Big gear | 36T, pitch d 72, OD 76 | crank post d 10 at r 24, 14 tall |
| Small gear | 20T, pitch d 40, OD 44 | ratio 1.8 |
| Centre distance | 56.0 = 2 grid cells | asserted in gear_bar.scad |
| Backlash | 0.125 per gear (0.25 total) | case-study start, calibrate |
| Gear thickness | 8.2 | 1.2 ledge + 7.0 bearing |
| Bearing | 608, 8 x 22 x 7 | seat 22.0 for 5 mm, 22.4 relief above |
| Outer-ring ledge | ID 19.8 | touches the outer ring only |
| Inner-ring shoulders | d 11.0 (frame boss, knob neck) | touch the inner ring only |
| Bore spigots | d 7.8 x 3.2 from each side | 0.6 gap between them inside the bore |
| Frame | 9.0 thick, bosses 2.0 tall | grip rises to about 22 |
| Nut pocket | 11.3 AF x 6.0 from the frame bottom, bore 6.8 | coupon-tested on the laptop holder |
| Head pocket | 11.3 AF x 4.8 in the knob top | head 10.9 AF x 4.5 |
| Grid holes | x = 0, 56 (axles), 112, 140 (grip) | bore 6.8 + nut pocket |

## Hardware (per bar)

- 2 x 608 bearings
- 2 x 1/4-20 x 1-1/4 in hex bolts (31.75 under the head)
- 2 x 1/4-20 hex nuts

## Clamp path (each axle)

Bolt head -> knob floor -> knob neck (d 11) -> 608 INNER ring -> frame boss (d 11) -> frame ->
pocket ceiling -> nut. The gear holds the 608 OUTER ring on its ledge and in its seat and is
never clamped. Only the knob+bolt rotates while tightening; the nut is held by its hex pocket.
The bolt tip ends flush with the nut's lower face when the bolt is 1-1/4 in.

## Parts and print orientation

| Part | Qty | Orientation | Supports |
|---|---|---|---|
| frame | 1 | bottom on bed | none (pocket ceilings bridge 11 mm) |
| gear_big | 1 | ledge side down, crank up | none |
| gear_small | 1 | ledge side down | none |
| knob | 2 | top (head pocket) down | none |

## Assembly check (assembly.py)

Big gear one full turn, small gear -a*36/20. Pairs: gear/gear 0.0 (mesh); gears vs frame and
both knobs 0.5. Bearings are not modelled.

## Later modules (not built)

Clicky ratchet, nut-free flywheel, Geneva / cam, extension bars bolted at grid holes, openGrid
adapter.
