# Senet board legs

Four legs for a Senet game board in an Egyptian style: black leg, flat slab on top against the
board, flared capital, slim shin, three gold rings at the ankle. The paw is a bought cast
lion-paw furniture foot (top plate about 13 x 14 mm) that goes under the rings.

## Approach

The shape is traced, not guessed. Each reference render shows one leg twice: front view on the
left half, side view on the right half (toes pointing left). Per image row, the silhouettes give
the half-width a(z), the half-depth b(z) and the fore/aft centre cy(z). The solid is an SDF loft of
superellipse sections |x/a|^n + |(y - cy)/b|^n = 1:

| Zone | n | Note |
|---|---|---|
| top slab | 10 | square, crisp step to the capital |
| capital flare | 4 | rounded square |
| shin | 2.3 | nearly round |

The paw is cut off at the bottom of the gold bands; the rings are rebuilt as three rounded bulges
(0.7 mm) on a constant ankle section. The traced numbers are kept in `traces/*.json`, so the legs
rebuild without the reference images (which stay local in `refs/`).

## Derived numbers (LEG_H 110)

| Leg | Ankle (w x d) | Band height | Bounding box | Volume |
|---|---|---|---|---|
| front | 12.6 x 12.3 | 7.7 | 32.3 x 34.1 x 110 | 38.2 cm3 |
| back | 11.7 x 11.7 | 7.4 | 33.8 x 36.4 x 110 | 45.5 cm3 |

- The scale is set by LEG_H (slab top to band bottom); the ankle comes out about 12 mm, which
  matches the foot plate. Overall height with the foot is about LEG_H + 18.
- Profile smoothing: 3 px at the slab, a double 17 px moving average below it (single-pass light
  smoothing left visible pixel terraces on the shin).
- Check: `output/overlay_<leg>.png` draws the model outline on the reference; it sits on the edge.

## Printed

- Version 1 printed 2026-12-23: 4 legs on one plate, slab down, black with one swap to gold at
  Z 102.6 for the rings. Frozen copy, settings and the v2 wish list: `printed_v1/README.md`.
- Slab top has a d3.6 x 20 pilot (TOP_PILOT_D / TOP_PILOT_DEPTH) for a #8 screw from the frame.
- The ankle face has no holes in v1; the feet are screwed on through hand-drilled pilots. v2 should
  add small pilots for the foot screws (needs the foot's hole spacing and screw size).

## Open

- The foot's screw-hole spacing and screw size (for the v2 ankle pilots).

## History

- `add_legs.py` is the earlier Blender attempt (Bezier-curve legs on a block-out foot), kept for
  reference; it is superseded by `model.py`.
