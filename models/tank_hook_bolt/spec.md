# Tank hook bolt

User 2026-12-06: a printed threaded bolt for an 18 mm hole in a plastic part (about 3 mm
thick). It hangs on a plastic trough/bin that sits on the fish tank: a hook over the bin
wall, and the bolt sticks out at a right angle, horizontal, perpendicular to the wall,
on the OUTSIDE. Bolt centre 15 mm below the wall's top edge.

## Dimensions

| Item | Value | Note |
| --- | --- | --- |
| Bin wall | 6 mm | user "like 6mm"; hook gap 6.6 (GAP_CLR 0.6) |
| Inner leg | 15 mm down inside the bin | |
| Bolt drop | 19 mm below the wall top | user: 15, then 'hang lower by about 25%' (r2) |
| Bolt | 17.0 major, 2.5 pitch, 35 long | passes the 18 mm hole; r2 lengthened from 20 |
| Bolt flats | 14 across (hook width) | cut into the core (minor dia 14.3) so the bed side is solid; threads remain on ~220 deg |
| Nut | 30 OD knurled, 9 tall | hand tight |
| Nut slop | A 0.15 / B 0.25 / C 0.35 | 1 / 2 / 3 dots on the top face |

## Print

- Hook: flat on its side (the J outline on the bed). Layers follow the hook's bend and the
  bolt's length, so the bolt cannot snap off at a layer line at its root (a vertical printed
  bolt split at its head on the laptop holder). No supports.
- Nuts: flat. Print all three; keep the one that runs on by hand without wobble.
- Load-bearing: `--walls 4 --infill 30`.

## Round 2 (2026-12-06)

The 18 mm hole is in a black box panel with a raised perimeter wall right beside the hole on
the nut side, so the 30 mm nut could not sit against the panel. The box only needs retaining,
not clamping: the bolt is now 35 long so the nut runs on past the top of that wall (fits a
wall up to ~22 tall with a 3 mm panel). Bolt dropped 15 -> 19. Nuts from round 1 reused.

## Round 3 (2026-12-06): clamp, sealed

User: the nut must sit flat and pull the hook tight; the hole will be siliconed. The box's
inner rim is ~1.5-2 mm from the hole edge (estimated from photos, bolt end 17 mm as scale), so
only a ~19 mm nut fits beside it. New set:

| Part | Size | Note |
| --- | --- | --- |
| Hook stud | M12 x 1.75, 19 long, centre 19 below the wall top | printed on its side, bed flat at r 4.8 (core) |
| Sleeve | top hat: tube 17.5 OD x 2.4 (fills the hole), flange 24 x 1.2 | tube shorter than the panel so the washer clamps the panel |
| D-washer | 28 OD, flat 10.0 from centre, 2 thick | flat goes against the rim; the rim stops it turning |
| Nut | 19 OD knurled, 8 tall; slop A 0.15 (1 dot) / B 0.25 (2 dots) | fits beside the rim (rim ~10.5 from centre) |

Stack from the hook leg: flange 1.2, panel 3, washer 2, nut 8 -> 4.8 of thread spare.
