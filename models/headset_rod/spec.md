# Headset rod with cord storage (openGrid, one cell)

## Request (plain language)

A one-square openGrid mount for a small bone-conduction headset (back band, ear hooks, mic):
a rod about as long as the square is wide, sticking out of the wall at a slight upward angle,
that also captures the headset's short charging cord. Take the headset off and the cord stays;
take the rod off the wall and rod and cord come together, to charge at a USB port (charging
happens away from the wall). Photos: `refs/rod_spot_on_wall.jpg` (finger where the rod goes),
`refs/headset.jpg`, `refs/charging_cord.jpg` (magnetic 2-pin T plug, USB-A plug).

User, on how the cord goes on: "plug in USB side, wrap around a normal rod, then the end of the
cord slips into a hook type thing ... a J or something. Maybe with flex to let it hold it kinda
tight."

Revisions:
1. 2026-12-01: spool rod, V notch under the rim and V slot in the plate edge (`model_v1_notch.py`,
   `params_v1_notch.json`). Rejected: an open V captures nothing.
2. 2026-12-01: pigtail corkscrew (`model_v2_pigtail.py`, `params_v2_pigtail.json`). Rejected:
   no place for the USB plug, and not a rod.
3. 2026-12-01 (current, `model.py`, `params.json`): v1's rod with no notches; a flexing
   two-prong snap clip on the plate under the rod for the cable before the magnetic plug.

## Hard dimensional requirements

| Dimension | Value | Source | Where enforced |
|---|---|---|---|
| Footprint | 28 x 28 mm, one Bare Snap | openGrid Full | check(): width <= 28 |
| Rod length | 28 mm along its axis | request ("as long as the square is wide") | params |
| Tilt | 15 deg up | request ("slight upward angle") | params |
| USB-A plug shell | 12.0 x 4.5 x 12 mm | USB standard | pocket 12.3 x 4.8 x 11 |
| Cable diameter | about 2.2 mm (estimate) | photo, against the 12 mm USB-A shell | clip seat 2.3, mouth 1.5 (1.8..3 mm cables snap in) |
| Cord length | short (user) | - | spool holds about 80 cm of 2.2 mm cable |

## Design

- Back plate 28 x 28 x 4 mm, one official openGrid Bare Snap (upstream STEP, unmodified).
- Rod: stadium section 16 x 10 mm (flat top so the band does not roll), 28 mm long, 15 deg up,
  tip 31 mm out from the wall. It flares at 35 deg to a 28 x 22 mm rim at the tip.
- USB-A plug goes into the pocket in the tip end like a port. The cable comes back over the rim
  and wraps round the rod toward the wall.
- Clip: two prongs 1.8 mm thick stand 6 mm out of the plate front, centred under the rod, from
  the plate's bottom edge up 5 mm. Between them a vertical channel: 2.3 mm seat at the plate, a
  1.5 mm mouth (narrower than the cable, so the cable snaps past and stays), 45 deg lead-in at the
  tips. The seat has a 45 deg teardrop top so it prints on its back. The last bit of cable before
  the magnetic plug presses into it.
- The headset hangs by its back band over the wrapped rod; the rim keeps it from sliding off.

## Checks (model.py)

One valid watertight solid; no wider than the cell; snap 6.8 mm deep; spool capacity estimate;
USB pocket walls; clip seat and mouth measured on the mesh by ray casts (mouth < 1.8 mm,
seat >= cable); clip top 4 mm below the rod's root; nothing steeper than 52 deg from vertical
above the plate back when printed on its back (the flare's underside leans 50 deg at worst).

## Printing

Lying on its back, snap on the plate; no supports. 3 walls, 15 % infill. Jobs (print-lan):
`headset_rod3_green` (rod alone, tray 4) and `n64EF_rod3_green` (with N64 plugs E and F).

## Unverified

- Cable diameter (estimated from the photo) and whether the 1.5 mm mouth grips well or is too
  stiff; widen `clip_mouth_mm` or thin `clip_prong_mm` if so.
- USB-A pocket grip (12.3 x 4.8 for a 12.0 x 4.5 shell): may be loose or tight.
- Whether the headset band clears the rim when lifted off, and whether 15 deg is enough tilt.
