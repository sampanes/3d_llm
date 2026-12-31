# Charging dock clip for openGrid

## Request (plain language)

A "four square" (2 x 2 cell) openGrid clip that holds a wedge-shaped charging dock on the
wall, solid enough to feel permanent, so the device can be plugged in one-handed, cord pointing
down. One printed piece. Sketch of the wanted outline: `refs/clip_sketch.jpg`.

Revisions:
1. 2026-11-29: sloped hooks over the ridge, swing-in snap.
2. 2026-11-29: flat tabs to heat and bend down. Expected to snap off.
3. 2026-11-30: slide-in, nothing bends, wider lips, chamfered edges. Printed: WRONG ORIENTATION.
   It had the dock's back against the wall, so lips to shelf was the back height (37.7 mm), about
   6.7 mm short, and the cord had to turn sideways through the plate.
4. 2026-11-30 (current): the orientation from the user's sketch (`refs/sketch_on_wall.jpg`): the
   dock's FLAT BOTTOM lies on the plate, its BACK faces DOWN onto the shelf (the cable leaves the
   back, so it points straight down), the TIP points UP under the lips.

## Hard dimensional requirements

| Dimension | Value | Source | Where enforced |
|---|---|---|---|
| Dock width | 45.02 mm | calipers | closed-side cheek 0.2 mm clear |
| Dock depth (back to front tip) = height on the wall | 44.47 mm | calipers | lips to shelf 44.37 mm (0.10 pinch) |
| Dock back height = stand-off from the wall | 37.81 mm | calipers | slope for the lips and cheek top |
| Cable exit, out from the wall | 16.48 mm | calipers, jaw on the boot; side photo says centre ~19 | shelf only 9 mm deep, boot checked at 13.5 / 16.5 / 19.5 |
| Stiff boot length | 3.5 mm | user | nothing below the shelf in front of 9 mm |
| Watch body on the slope | about 12 mm down the slope from the tip | sketch photo | lips 7 mm along the slope |
| Footprint | 56 x 56 mm | openGrid 2 x 2 | check() |

## Design

- Back plate 5 mm thick with four official openGrid Bare Snaps (upstream STEP, unmodified).
- Shallow shelf (9 mm out from the plate, 3.5 mm thick) under the dock's back face, full width
  to the open end. The cord drops straight down in front of it wherever the dock is along the slide.
- Cheek on the closed (left, -X) side only: the end stop. Its top stays 3 mm under the slope.
- Two lips over the tip, 7..21.25 mm off centre, square to the slope: underside on the slope
  (7 mm along it, 4.5 mm out from the wall), 4.6 mm thick, top running back to the plate top.
- Insert: set the dock on the shelf at the open (right) side, tip under the lips, and slide it
  left to the cheek. Lips and shelf squeeze its 44.47 mm by 0.10 mm the whole way.
- Every convex edge on the front has a 0.8 mm chamfer.

## Checks (model.py)

One valid watertight solid inside 56 x 56; snaps 6.8 mm deep; 39 front edges chamfered, none
skipped; lips to shelf = dock depth - pinch; the seated dock overlaps only by the lip pinch; the
dock slid out in 1.5 mm steps never overlaps more than that; a 6.5 mm boot with its cord straight
down never touches the clip along the slide (boot centre 13.5, 16.48, 19.5 mm out); no overhang
steeper than 52 deg from vertical above the plate back (the lip undersides are 49.6 deg).

## Printing

Lying on its back, snaps on the plate; no supports. The first print is an orange fit test, on one
plate with N64 taper round 2 (3 walls, 15 %). Final: 4 walls, 30 % infill.

Status 2026-11-30: v4 printed in orange (plate `garmin_v4_n64_AB_orange.gcode.3mf`, copied to
`gear3d/export/n64_solid_45_taper2/`). Fit not reported yet. When it fits, print the final in
4 walls / 30 % infill.

## Unverified

- Where the cable leaves the back, side to side (taken as centred; the shelf is open in front, so
  any position works) and how far out (13.5..19.5 mm checked).
- Whether the dock's tip is rounded enough to sit lower under the lips than the wedge model.
- The pinch (0.10 mm) and whether friction alone keeps the dock from creeping out of the open side.
