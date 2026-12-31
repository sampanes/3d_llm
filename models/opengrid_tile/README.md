# openGrid 6x6 Full tile -- first test print

Official openGrid geometry, unmodified. `model.py` only translates each upstream mesh onto
z=0 and checks it against the published spec. Rebuild:

```
.venv\Scripts\python models\opengrid_tile\fetch_upstream.py      (optional: files are in upstream/; Printables now blocks scripted downloads)
.venv\Scripts\python -m scripts.build_model models\opengrid_tile
```

## Files

| Path | What |
|---|---|
| `output/opengrid_6x6_full.stl` | the board, 168.0 x 168.0 x 6.8 mm, watertight, 1 body |
| `output/snap_wall_mount.stl` | board -> substrate mounting snap |
| `output/tile_connector.stl` | tile -> tile edge connector (alignment only) |
| `output/snap_multiconnect*.stl`, `output/snap_m3_nut.stl` | accessory interfaces |
| `output/bambu/opengrid_6x6_full.gcode.3mf` | sliced Bambu Studio project, board |
| `output/bambu/opengrid_snap_kit.gcode.3mf` | sliced project: 4 wall mounts, 4 connectors, 2 each Multiconnect / Multiconnect Directional v2 / M3 nut snap |
| `upstream/*.3mf`, `*.step` | official files exactly as downloaded (STEP opens in Inventor/FreeCAD) |
| `upstream/SOURCES.json` | per file: Printables file id, sha256, license, download date |
| `upstream/openGrid Tile Dimensions.pdf` | official tile drawing |
| `upstream/generator/openGrid.scad` | parametric source (OpenSCAD + BOSL2), pinned |

## Sources and licenses

- **openGrid** by David D, Printables model 1214361 (mirror: MakerWorld 1179191), last
  file revision 2025-08-14. **CC BY 4.0**. Files used unmodified (translation only).
- **openGrid Metric Screw Snaps** by David D, Printables 1217921. **CC BY 4.0**.
- **Parametric generator**: `openGrid/openGrid.scad` from AndyLevesque/QuackWorks at commit
  `e0c1cb7ec78dd9e9a8476ed739bd3402074354f3` (OpenSCAD by BlackjackDuck, design by David D).
  The code is **CC BY-NC-SA 4.0** and its header says derived parts are CC BY. It is the
  MakerWorld "openGrid tile generator" source. With Full, 6x6, Chamfers=Corners and
  Screw_Mounting=None it matches the official mesh to 0.033 % volume (checked every build).
- The `.shapr` masters (Shapr3D, up to 116 MB) were not downloaded.

## Print settings (official printing guide)

PLA, 0.4 nozzle, 0.2 mm layers, >= 3 walls, >= 15 % infill, default pattern. Flat as
supplied, no supports, Textured PEI. The tile is mirror-symmetric, so it has no up side.

| Job | Time | Filament |
|---|---|---|
| board | 1 h 43 min | 42.3 g |
| snap kit (14 parts) | 1 h 00 min | 22.6 g |

Sliced for tray 1 (PLA Translucent orange) with 0.20mm Standard, 3 walls, 15 %. Nothing
was sent to the printer. If Studio re-slices on send, its time and grams must match these.

## Mounting

**Board -> substrate** (these carry the board): **Wall Mount** (countersunk screw), **Open
Wall Mount + cover snap** (screw hidden), **2 mm / 4 mm Offset Wall Mount** (stand-offs, the
official way to shim across non-coplanar supports later). Tile connectors align tiles and
are not structural.

**Accessory interfaces** (carry accessories, not the board): Multiconnect Snap (light
loads), Multiconnect Directional Snap v2 (arrow up, for load: controllers, headphones),
M3 Nut Snap (custom M3-bolted electronics holders), Lock Snap (beta). Bare snaps are
modeling bases.

**Screw (measured from the official Wall Mount)**: 4.1 mm hole, 90 deg countersink to
about 7.2 mm, head about 2.5 mm above the back face. Use **#6 (3.5 mm) flat-head wood
screws**. #8 does not fit cleanly (4.17 mm shank, about 7.9 mm head). Length = about 2.5
seat + 3.2 ABS + wood bite. The tip must stay inside the wood.

**Recommended arrangement (narrow side, one upright)**: centre one cell column on the
upright and put 3 Wall Mounts in it (top, middle and bottom rows). The usual corner mounts
would land on ABS only, so skip them. The rest of the tile bears on the ABS in compression
only, so keep heavier accessories in or next to the screwed column. Measure before fixing
anything: the upright's centreline, width and depth, the existing ABS screw heads (they
must fall inside open cells or the tile will not sit flat), and the cable run.
