# Bracket joint coupons

## Request (plain language)

"Extra long brackets on extra small printer, make them stiff and strong but not very wide and
make them click together such that there's no wiggle or angle-give."

This first round is test coupons for the joint, not the brackets: short stubs of a bracket
section with the splice on the ends, printed at three crush-rib settings to find the fit.

## How the joint removes wiggle

- **End faces are the axial datum.** Two latch arms on the female's top and bottom edges hook
  notches in the male. The catch face leans 20 deg, so the arm stays bent DRAW (0.4) outward when
  seated and pulls the faces shut. At 20 deg it is close to self-locking in pull. In bending, the
  tension side goes through an arm (stiff in tension), and the compression side bears on the faces.
- **A long hex tongue locates Y, Z and twist.** Its flat bottom sits on the bed and its 45 deg
  chevron faces print without support. The socket has 0.15 clearance on those faces, and one
  crush rib per face takes up the slack. The flats never touch, so nothing fights the faces.
- **No double datum.** The tongue never bottoms in the socket (1 mm spare).
- **Elephant foot relief.** The bottom 0.4 mm of every part is inset 0.15, so a first-layer
  bulge cannot hold the faces open at the bottom and tilt the joint.

## Dimensions

| Item | Value | Note |
| --- | --- | --- |
| Bracket section | 24 tall (Y, load plane) x 12 thick (Z) | placeholder, not from the user |
| Print orientation | lying on its side, length along the bed | bending stress runs along the extrusions |
| Tongue | 18 long, hex 14 wide at the points, 8 tall, 45 deg faces | tip leads in over 2 mm |
| Socket clearance | 0.15 normal to each chevron face | flats clear by 0.4 at top, open at bottom |
| Crush ribs | 1 per chevron face, 1.2 base, 0.2 interference | chosen in round 1 |
| Latch arms | 22 long, 1.8 thick, full 12 deep | round 2: hook D 1.4 / E 1.8, snaps back 0.8 / 1.2 |
| Catch | 20 deg lean, DRAW 0.4 | arm leftover bend pulls the faces shut |
| Coupon lengths | male 30 + 18 tongue, female 24 + 22 arms | |

## Print notes

Rim flat on the bed as modelled, no supports. The socket roof bridges 6 mm. Label letter on top
of each half (A/B/C). To test, push each pair together until it clicks, then try to wiggle,
twist and bend it by hand. Look for a gap at the end faces. Pick the letter that has no play
and still goes together by hand. If none clicks shut, DRAW or the notch position needs moving.

## Coupon results

| Round | Coupons | Result |
| --- | --- | --- |
| 1 | A/B/C: rib 0.1/0.2/0.3, hook 1.0, arm 18 | C forced, only 75% home, needed pliers to undo. A and B went together fine, B preferred. Neither clicked well: the arm bent 0.8 while sliding but sprang back only 0.4 (DRAW kept the other 0.4), too small to feel. |
| 2 | D/E: rib 0.2, hook 1.4/1.8, arm 22 | D chosen: clicks. E did not really click (cause not yet known). |

Lesson: the click you feel is HOOK_H - ARM_GAP - DRAW, the arm's spring-back. Aim for at least 0.8. Chosen joint: rib 0.2, arm 22 x 1.8, hook 1.4, DRAW 0.4 (coupon D).
