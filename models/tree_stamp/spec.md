# Self-aligning tree stamp

Replaces the loose stamp of a downloaded cutter + stamp set. Plugs into the back of
the cutter, whose blade is tapered on the outside (inside outline unchanged).

**Needs a download to build.** The tree outline and stamp lines come from someone
else's file, which is not in this repo. Get "Christmas tree cookie cutter and stamp"
from MakerWorld and save its `tree v1.stl` as `vendor/tree_v1.stl` (git ignores that
folder; sha256 starts ec38a1de0acb). The generated STLs are based on that file too, so
check its license before sharing them.

Status: fit and depth checks pass in software. The real fit of the stamp and the line
depth in dough are not confirmed yet.

| Feature | Value (mm) |
|---|---|
| Side clearance, plug to cutter | 0.25 (0.65 at the lead-in) |
| Plug depth inside cutter | 3.0 |
| Line height below plug face | 2.65 |
| Line depth in 6.35 dough | 2.0, set by the lip resting on the cutter |
| Blade edge | 1.5 tapering to 0.84 over 2.4, last 1.6 straight |
| Lip thickness | 3.0 |
| Pull ears, tip to tip | 92 |

- Cutter is 10 tall, so line tips stop 4.35 above the counter.
- Print lip-down, lines up, no supports. Cutter prints blade up.

Knockout: open edge-only ring (2.5 wall, 0.4 side clearance) that enters from
the wide side after the stamp is out; its lip stops it 0.6 past the blade.
