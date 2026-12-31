# openGrid 6x6 Full tile -- first test print (narrow wall panel)

## What was asked

One official **openGrid Full** tile, 6 x 6 cells, for the narrow (about 1 ft x 2 ft)
return of an ABS wall backplate. It is a test of print quality, geometry, snap fit,
appearance and the eventual mounting plan. The interface must be the official one:
**no reconstructed grid, no added holes, no changes to the ABS or furniture.** Also
prepare the official mounting snaps and accessory connectors for later tests.

This folder does not model openGrid. It vendors the official files unmodified
(`upstream/`). `model.py` only translates each mesh onto z=0 and checks it against
the published dimensions.

## Hard dimensions (official spec, checked by model.py)

| Feature | Value | Source | Check |
|---|---|---|---|
| Grid pitch | 28.0 mm | opengrid.world/guides/board | ray probes: 36 open cells, 60 full-thickness webs |
| Full board thickness | 6.8 mm | board guide, Tile Dimensions.pdf | bbox z, tol 0.02 |
| 6x6 outer size | 168.0 x 168.0 mm | 6 x 28 | bbox x/y, tol 0.02 |
| Cell opening | 24.7 mm | Tile Dimensions.pdf | (not probed, comes with the mesh) |
| Plate fit | inside 236 x 236 mm | P1S 256 x 256, 10 mm margin | every part |
| Wall Mount screw hole | 4.1 mm, 90 deg countersink to about 7.2 mm | measured from the official mesh | spec note only |
| M3 Nut Snap | 3.4 mm hole, 6.0 mm hex pocket | measured from the official mesh | spec note only |

## Parts (output/)

| STL | Upstream file | Role | Print |
|---|---|---|---|
| `opengrid_6x6_full.stl` | openGrid 6x6.3mf | the board | 1 |
| `snap_wall_mount.stl` | openGrid Wall Mount.3mf | **board -> substrate** (countersunk screw) | 3-4 |
| `tile_connector.stl` | openGrid Connector.3mf | tile -> tile edge peg (alignment only) | 2-4 (fit test) |
| `snap_multiconnect.stl` | openGrid Multiconnect Snap.3mf | **accessory interface**, light loads | 2 |
| `snap_multiconnect_directional_v2.stl` | openGrid Multiconnect Directional Snap v2.3mf | **accessory interface**, load-bearing (arrow up) | 2 |
| `snap_m3_nut.stl` | openGrid M3 Nut Snap.3mf | **accessory interface** for custom M3-bolted holders | 2 |

Upstream also holds (not exported): 2 mm / 4 mm offset wall mounts (shims), the Open
Wall Mount + cover snap (hides the screw), the M3 directional snap, the connector
insert tool, and bare snaps (modeling bases, not for printing).

## Print (from the official printing guide)

PLA is fine for this use (PETG/ASA for demanding uses, nothing flexible). 0.4 nozzle,
0.2 mm layers, **3 walls** (guide: ">= 3"), **15 % infill** (guide: "at least 15%";
board guide: 15-20 %). Flat as supplied, no supports, Textured PEI. The upstream 3MFs
carry no slicer settings (plain mesh exports).

## Mounting (recommendation only, nothing fixed)

See README.md "Mounting". In short: Wall Mount snaps only in the cell column that lands
on the wooden upright, about 3 of them (top, middle, bottom row); the rest of the tile
bears on the ABS in compression only. Final cells and screws wait for measurements.

## Status

- Geometry: official, unmodified (translation only), sha256-verified.
- Not printed yet.

## 5x9 board for the narrow side (2026-11-26)

The 6x6 (168 mm) printed in gold was a bit wide for the narrow return. Replacement:
**5 cells wide x 9 tall = 140 x 252 mm**. 9 is the most cells the 256 mm plate takes
(10 x 28 = 280); laid diagonally fits less. It comes from the pinned official generator
with the same settings that reproduce the official 6x6 to 0.033 % (Full, Chamfers=Corners,
no screw holes, connector slots on all four sides), so the interface is unchanged.
`output/opengrid_5x9_full.stl`; model.py checks size, 45 open cells, 76 full webs, and the
plate edge (1.5 mm min, skirt 0, auto brim adds none). Board_Width (9) runs along X on the
plate, clear of the front-left exclusion zone.

Connector slots sit at every interior grid line on each edge: 8 per long edge, 4 per short
edge. Two boards joined on their 5-cell edges take 4 `tile_connector` pins.

Sliced (print-lan job `opengrid_5x9_gold`): board + 8 connectors, tray 2 gold, 3 walls,
15 %, 1 h 58 min, 55.3 g, no supports, no brim, extrusion X 2.2..253.8 mm.

**Update 2026-11-27:** the 5x9 printed but lifted and peeled at one end (252 mm, about 2 mm
from the plate edges, no brim). The board is now **5x8 = 224 x 140 mm**
(`output/opengrid_5x8_full.stl`, 40 cells, 67 webs), sliced with a 5 mm **outer** brim
(never inner: it fills every cell). Job `opengrid_5x8_gold`: board only, tray 2 gold, 3 walls,
15 %, 1 h 46 min, 49.1 g, brim spans X 11.6..244.4 mm. The 8 pins came off the 5x9 plate.

**8x8 (2026-11-27):** `output/opengrid_8x8_full.stl`, 224 x 224 mm, 64 cells, 112 webs; job
`opengrid_8x8_gold` (5 mm outer brim, tray 2, 3 walls, 15 %, 2 h 40 min, 77.8 g). User will print
several. A 6x7 may follow for the small side once the user confirms the space.

**6x7 (2026-11-27):** `output/opengrid_6x7_full.stl`, 196 x 168 mm, 42 cells, 71 webs, from
the same generator settings. 22 connector slots (6 per 7-cell edge, 5 per 6-cell edge). Plate
file `output/opengrid_6x7_full_pins24.stl` = the board plus 24 `tile_connector` pins in two
rows in front of it, 11 mm apart so the 5 mm brims stay separate (print-lan `ring.py --rows`;
Studio's own arrange packed them against the board's brim). Job `opengrid_6x7_gold_pins24`:
tray 2 gold, 3 walls, 15 %, 5 mm outer brim, 2 h 4 min, 55.1 g. Size taken from the note
above; the user had not confirmed the space when it was made.
