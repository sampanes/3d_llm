# cat_stencil

Kids' drawing stencil traced from `refs/cat_fish.png`: a fat cat (facing
right, tail curled on the left) plus a small fish floating above its head,
both cut out of one plate.

## What was asked

- White in the image = cut-out (kids draw inside it). Black = plastic.
- Plastic is a 6 mm border that follows the outlines, not a rectangle
  (first asked as ~10 mm; cut down after the first preview).
  The cat and fish share one plate.
- At least 5 mm of plastic between the two holes. (In the image the fish
  nearly touches an ear, so the model pushes the fish away until the web
  is 5 mm.)
- No islands: any enclosed black inside a white shape is filled (the
  image has none).
- Hole walls bevelled for fat kid pencils: short vertical land at the
  paper, then a 45 deg flare widening toward the top face.
- Two raised grip scoops for small hands: one near the top of the butt
  (behind the back, by the tail), one under the back feet. They sit
  at the border edge, as close to the shapes as they can get while the
  wall stays >= 2 mm (`scoop_min_clear_mm`) from the top-face hole edge;
  a scoop on a concave stretch of border slides outward automatically to
  keep that. The concave face points OUTWARD: fingers on the outside pinch
  in, so across the stencil the pair reads as `)(`. `scoop_shift_in_mm`
  slides them further in.

## Dimensions

| Feature | Value | Tolerance |
|---|---|---|
| Cat cut-out width at paper side | 50 mm | +/- 0.05 |
| Fish | same scale as image (`fish_scale` = 1.0) | -- |
| Border around shapes | 6 mm | -- |
| Web between cat and fish holes (paper side) | >= 5 mm | -- |
| Plate thickness | 2.0 mm | -- |
| Vertical edge land at paper | 0.4 mm | -- |
| Bevel | 45 deg (holes 1.6 mm wider per side on top) | -- |
| Grip scoops | 16 mm wide, 11 mm reach + 2 mm lip, rise 8 mm above plate | -- |

## Print notes

- Print paper side (flat face, narrow hole edge) down. Bevel recedes as it
  rises and scoops are solid quarter-pipes, so no supports.
- PLA/PETG, 0.2 mm layers; the bevel prints as 0.16 mm-per-layer steps.
