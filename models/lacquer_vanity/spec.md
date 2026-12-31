# Lacquer vanity

The `gothic_vanity` makeup organizer in a Chinese lacquerware style. Only the ornament differs: sizes, joints, slots,
brush blocks, liners and twist locks are imported from `../gothic_vanity` (read its spec first).

- `model.py` overrides artwork, block fascias, rim ornament and toppers, then runs the gothic build and its checks.
  `model.py --crop` cuts the generated sheet `refs/relief_sheet.png` (local only) into `art/`.
- Panels: traced from generated gray height maps drawn on our blank panel templates. Fascias (key pattern, plum
  blossom), ruyi clouds under the cup rims, pagoda and lotus toppers are drawn in code.
- Colours: black base, gold carving, red edges, rims and toppers. Three filaments, still two swaps: panels black to
  gold at 3.0 mm; blocks and front posts black to red. The edge strips, rims and pagodas are a plain red plate.
- `render_colors.py`: Blender renders to `output/colors/`.

Status: all size checks pass on the computer. Not sliced, not printed.
