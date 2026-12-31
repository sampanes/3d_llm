# N64 controller pak plug

The part of a Rumble Pak that goes into the controller's accessory slot, as one solid piece with a flat flange on
top, to build holders onto (see `../n64_tree`).

**Needs two files that are not in this repo:** the halves of the Rumble Pak replica shell, Printables model 203258.
Save them as `refs/rumble_pack_front.stl` and `refs/rumble_pack_back.stl`, then build. They carry the real slot keying
and latch bumps.

| Item | Value | Where |
|---|---|---|
| Controller slot at the rim (measured) | 53.57 x 16.5, 40 deep | `slot_mm` |
| Plug length | 39.0 | `plug_length_mm` |
| Flange | 3.0 wider than the plug all round, 3.0 thick | `flange_margin_mm`, `flange_thickness_mm` |
| Connector mouth at the tip | 15 deep pocket | `mouth_depth_mm` |

Print flange down, plug pointing up. `n64_tree` uses a later, trimmed version of this plug.
