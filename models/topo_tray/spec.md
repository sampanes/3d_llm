# Topographic tray

A valet / catch-all tray with a terraced topographic-map floor: black rim, gold terraces, brown
contour lines and a dashed drainage line. The terrain comes from real elevation data (AWS
Terrarium tiles, `fetch_dem.py`), stylized: levels are histogram-mixed (`equalize`) so the lines
spread evenly instead of bunching on steep ground.

## Hard dimensions

| Item | Value | Note |
|---|---|---|
| Outside | 304.8 x 203.2 mm (12 x 8 in) | corner radius 20 |
| Depth | 12.7 mm (1/2 in) | from the insert bottom area to the rim top |
| Total height | 15.5 mm | floor 1.6 + insert + depth |
| Wall | 4.0 mm | top edge rounded r 1.6, 0.4 foot chamfer |
| Terraces | 14 levels x 0.2 mm | insert base 1.2, top 4.0 |
| Contour lines | 1.0 mm wide, 2 layers deep, on the edge of each terrace | dash 4 on / 3 off, 1.0 wide |

## Colours

Rim / shell black (tray 1), terrain gold (tray 2), contour lines brown (tray 3).

## Parts (the tray is wider than the P1S bed)

| Part | Colour | Note |
|---|---|---|
| shell_left, shell_right | black | straight cut at x = 49 (chosen >= 15 mm from the insert seam); one d 2.0 hole per long wall for a 1.75 filament dowel; glued |
| insert_A (gold + brown) | gold, brown | spans x -66..148, bridges the shell joint |
| insert_B (gold + brown) | gold, brown | spans x -148..33 |

The insert splits along the level-7 contour, at the foot of a brown riser, so the joint reads as
a contour line. Insert clearance 0.3 per side. Colour swaps happen only in the insert.

## Build checks

- All STLs watertight. Brown parts report many components (separate rings) by design; the
  build report marks that as a failure, which is expected here.
- `unkiss()` pulls duplicate manifold vertices 0.01 mm apart so features touching the seam clip
  leave no non-manifold edges.

## Print record

| Part | Settings | Material |
|---|---|---|
| shell_left | Studio send, leveling on | 103 g black |
| shell_right | Studio send | 56 g black |
| insert_A | multi-part slice, lines at outer_wall_line_width 0.52 (2 x 0.52 = the 1.0 band, no gap fill), flush buried in hidden infill, top shells 5 / 1.0 mm | ~76 g gold, 4 g brown |
| insert_B | same, lean: top shells 3, top thickness 0, bottom 2, sparse 10% grid | ~38 g gold, 2 g brown |

Lessons:
- Thin terraces + top_shell_thickness 1.0 make most of the insert solid; the lean settings cut
  the gold by about a third (insert_B used them and looked fine in hand).
- Silk gold shows a sheen patchwork by top-fill direction (pale vs dark terraces in photos).
- Fit: shell halves and inserts fit as designed. Superglue alone at the shell joint is weak;
  use CA plus the dowels, or epoxy, if the tray will be handled roughly.
