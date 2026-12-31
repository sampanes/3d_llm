# Aquarium siphon handle

## Request (plain language)

A handle for the aquarium siphon tube, glued onto a spare arm from the laptop holder (the
OLD arm, before the bigger bolts: commit 57fd4ce geometry, 4.8 mm slot, measured 4.7). The
tube runs along under the arm and its end sits in a nozzle that sticks out past the arm.
The nozzle's open end slips over the pump outlet (OD about 13.75 mm, tube OD about the
same) with an OKAY seal: hold it on while the pump runs, pull it off, and the siphon is
started. The same open end is then the intake for sucking up food and algae, so hands stay
out of the water. Fast to pull off matters more than an exact diameter.

## Hard dimensional requirements

| Dimension | Value | Where enforced |
|---|---|---|
| Arm fit | arm outline + 0.2 mm, pegs = holes - 0.2 mm | `cavity()`; model.py: zero overlap and straight drop-in |
| Pump cup | 25 mm deep, taper 14.6 mouth -> 13.4 deep, 0.8 mm lead-in | `CUP_*`; radial ray probe |
| Tube section | 95 mm loose guide (14.4) + 25 mm grip taper 14.4 -> 13.2, then a stop ring 11.0 | `GUIDE_L`, `GRIP_*`, `STOP_*` |
| Tube channel | 14.4 bore under the cradle, 10 mm snap opening at the bottom | `CHANNEL_*` |
| Nozzle reach | 147 mm past the cradle front, about 150 mm past the arm end | `GUIDE_L + GRIP_L + STOP_L + CUP_L` |
| Cradle | knuckle, window and start of the slot (to x = 75): overlap only for glue and stability, the user wants length out the nozzle end instead | `X_END` |

## Look & feel

- Glued-on saddle under the arm end, three keyed pegs (knuckle bore, window, slot).
- Tube snaps into the channel under the arm and pushes forward until it wedges in the grip
  taper against the stop ring.
- The tapers make the fit self-finding: press the cup on until it seals on the outlet's
  13.75 ridge, pull straight off.

## Print notes

- Orientation: as modelled. Flat bottom on the bed, cradle open upward, pegs up. No supports.
  The channel, grip and stop bores have 45 deg pointed roofs (a round 220 mm bore roof was
  a flat bridge and Bambu flagged it as a floating cantilever). Only the 25 mm pump cup is
  round, because it seals there.
- Slimmed 2026-11-26 (walls 2.0, floor 2.0, side walls 9 high, nozzle R 9.2). Sliced: 1 h 18 min,
  58 g. Then cradle cut back to x = 75 and nozzle lengthened: 237 mm long, 1 h 13 min, 53 g,
  tray 3 white, 3 walls 15 % (light-duty handle).
- Material: PLA (only PLA loaded). Short dips in tank water are fine; PETG would be better
  for a permanent in-water part.
- Glue: CA (super glue) into the cradle, arm pressed in. Cured CA is aquarium-safe.


## Reproduce / vary

```
.venv\Scripts\python -m scripts.build_model models\siphon_handle
```
