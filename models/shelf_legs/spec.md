# Shelf legs

## Request (plain language)

A board shelf (end face 9 in deep x 1/2 in thick) with its underside 9 in off the ground, books
about 15 kg. It stays by the printer for good, so it should look good: style reference in
refs/style_ref.png (Art Nouveau end frames). The user's design note: the structure itself must
be organic (continuous curvature, flowing surfaces), not a flat outline with decoration on it.
Final plan from the user: four prints, two tall legs (top flat, with peg holes) and two separate
shelf holders. Snap or snug fits preferred over glue.

## Hard dimensional requirements

| Dimension | Value | Tolerance | Where enforced |
|---|---|---|---|
| Board seat (holder top) | 228.6 mm (9.00 in) | +-0.3 | underside_z_mm, checks() |
| Leg top | seat - holder_seat_t = 218.6 | +-0.5 | leg_sdf clip |
| Lip gap | board depth + 0.4, ribs 0.5 proud each | measured board | gap_clear_mm, rib_proud_mm |
| Pins | 4 x 25 steel dowels, 2 per joint | -- | leg hole 4.3 x 18.5 snug, holder 4.5 x 7.5 slip |
| Leg | 247 x 110 x 218.6 | fits the 256 bed | checks() |

## Design (v3, model.py)

- Leg: one SDF solid (2D outline raster SDF, rounded extrusion with depth half_t(z), marching
  cubes). Feet flare in x and y so it stands alone; waist at z 92; top flares back out. Lancet
  arch springing at z 10, apex 190, apex tangent 52 deg. Every edge rounded 7 mm.
- Split (user, 2026-12-07): white upper + black "socks". Second round from the user's sketch:
  the cuff line (params cuff_line, front view) has a small point on the outer edge at z 84 and
  runs diagonally up to a tip on the arch edge at z ~172, so black climbs the arch and the
  middle of each leg; the white keeps the top band and the outer upper corners. Each sock
  carries a core (33 x 15, z 40 to 140) that rises into a socket in the white, 0.2 mm
  clearance (core in the black, not the white: 270 g of white instead of 296). White prints
  upside down on its flat top (two per plate); socks print standing (four per plate).
- Holder: rounded extrusion of the seat-and-lips outline; lips curl outward; crush ribs on the
  inner faces; flat underside on the white top with a 1.5 mm reveal all round. Two 4 x 25 steel
  dowels per frame: leg hole 4.3 x 18.5 (snug), holder hole 4.5 x 7.5 (slip).
- v1 (plain frames) is kept in v1/.

## Status (2026-12-07)

- Sliced, none sent: shelf_whites (tray 3 white matte, both uppers, walls 2, 5h01, 270 g) and
  shelf_holders (tray 2 gold, both, 2h09, 110 g). Socks: no black filament yet.
- Board depth: the user will make the nominal 9 in work. Dowels: plenty on hand.
