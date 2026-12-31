# voronoi_laptop_riser -- open-cell Voronoi laptop riser (triangular prism)

## What was asked

A Voronoi laptop holder shaped as a **triangular prism**. It is a riser for an
**open laptop in use**: the laptop's back edge rests up on the prism's top
ridge while its front edge stays on the desk, so the keyboard sits at a tilt.
The laptop's rear rubber **feet tuck behind the pencil-thick top ridge bar**,
which stops it sliding forward off the riser.

Surface treatment: an **open-cell Voronoi lattice** (round struts on the cell
edges, no solid skin) on the two slanted faces -- the "skeleton" look, like
`models/voronoi_funnel/`. The base footprint shape is not critical; a
triangular prism with a flat rectangular bottom is used for desk stability.

The earlier dimension description lived in `prompts/sdf/few_shot_examples.md`
(Example 2): 14 in x 5 in base, 14 in horizontal top ridge, pencil-thick
struts. Height there was a guessed 7 in; the user corrected it to **~6 in**
(the real back-edge rise of an open laptop).

## Dimensions

| Feature | Value | Tolerance | Source |
|---|---|---|---|
| Length (along ridge, X) | 355.6 mm (14 in) | +/-1.5 mm | given |
| Base depth (Y) | 127.0 mm (5 in) | +/-1.5 mm | given |
| Ridge height (Z) | 152.4 mm (6 in) | +/-1.5 mm | given (corrected from 7 in) |
| Top ridge bar dia | ~7.6 mm (R 3.8) | pencil-thick | given |
| Strut dia | ~7.0 mm (R 3.5) | "about a pencil" | given |
| Voronoi cell size | ~34 mm center spacing | look reference | chosen |
| Base frame rail | 12 mm wide x 6 mm tall | -- | chosen (stability) |

Hard outer dims (L, W, H) are enforced by the triangular-prism **envelope**;
struts ride on its surface so the real bbox is ~strut_r larger in Y.

## Printing (Bambu P1S, 256 mm bed)

- **Does NOT fit in one piece (355 mm > 256 mm bed).** Printed in **2 halves
  split at X=0**, glued. A solid triangular **center rib** at X=0 gives each
  half a flat full-cross-section mating face for a strong glue joint and
  alignment. Halves are produced after the full model validates (see below).
- Print orientation: as modelled, flat rectangular bottom on the bed -- the
  base perimeter frame is the brim contact, no supports (open lattice can't
  have removable internal supports).
- PLA fine; load is mostly compression down the struts into the base frame.
- Pencil-thick struts + solid ridge bar + base frame carry the laptop's weight.

## Construction

Triangular-prism envelope (rounded horizontal pencil ridge, slant faces
tangent to the ridge circle) -> blue-noise seed points on each slant face ->
`og.voronoi_lattice` round struts on a two-plane sheet -> `sk.warp` for wavy
organic edges -> clipped to the envelope (+strut_r) -> unioned with the precise
solid parts: ridge bar, base perimeter frame, slant end-edge rails, center
split rib -> trimmed to flat ends and flat z=0 bottom.

## Status / look check

After each build, open `output/voronoi_laptop_riser_preview.png` and confirm:
clean open Voronoi cells on both slant faces, a continuous solid top ridge bar,
struts reaching the base frame (nothing floating), framed open ends, and a
visible solid rib down the middle (the split joint).
