"""Cut sideways trapped-nut slots: a hex nut standing on edge, dropped in at a print pause.

The bolt axis lies flat (in XY).  Each slot is open to the top of the slot only:
the printer stops at a pause, the nut is dropped in edge-first, and printing
then bridges over it.  The slot is as wide as the nut is thick, so the nut can
only go in one way, and its bottom is half a hexagon, so the nut sits on a flat
and cannot turn when a screw is driven into it.  A clearance hole runs along
the bolt axis through the wall the nut sits in.

    side view (across the bolt)        top view

      |         |  <- open until            ___|  |___
      |         |     the pause            |   |  |   |  <- bolt hole
       \_______/   <- half hex seat           slot

The slot top lands on a layer boundary, and the tool prints the ``--pause``
height (the top of the first layer printed over the nuts) for
``print-lan slice --pause``.

Usage::

    .venv\\Scripts\\python -m scripts.nut_slot part.stl out.stl --at 21,-31.6 \\
        --axis-deg 90 --nut "#8"
"""

from __future__ import annotations

from dataclasses import dataclass

import click
import numpy as np
import trimesh
from shapely.geometry import Polygon

# across-flats, thickness (nominal, mm) and bolt clearance hole diameter
NUTS = {
    "M3": (5.5, 2.4, 3.4),
    "M4": (7.0, 3.2, 4.5),
    "M5": (8.0, 4.0, 5.5),
    "M6": (10.0, 5.0, 6.6),
    "#4": (6.35, 2.4, 3.3),
    "#6": (7.94, 2.8, 3.8),
    "#8": (8.73, 3.2, 4.6),
    "#10": (9.53, 3.2, 5.3),
}


class NutSlotError(ValueError):
    pass


@dataclass(frozen=True)
class SlotReport:
    at: tuple                 # nut centre x, y, z
    walls: tuple              # plastic left along the axis on each side of the slot (mm)
    hole_span: tuple          # hole extent along the axis from the nut centre (-, +)


@dataclass(frozen=True)
class SlotResult:
    mesh: trimesh.Trimesh
    slot_top: float           # z of the slot top (layer boundary)
    pause_z: float            # top of the first layer over the slot
    floor: float              # plastic under the seat
    roof: float               # plastic over the slot
    slots: list


def _exit_distance(mesh, origin, direction, start, limit=500.0):
    """Distance along ``direction`` from ``origin`` to where the ray leaves the solid,
    ignoring hits closer than ``start``.  None if it never leaves."""
    locs, _, _ = mesh.ray.intersects_location([origin], [direction])
    if len(locs) == 0:
        return None
    t = np.sort((locs - origin) @ direction)
    t = t[t > start]
    return float(t[0]) if len(t) and t[0] < limit else None


def cut_slots(mesh: trimesh.Trimesh, centres, axis_deg: float, nut: str = "#8",
              z: float | None = None, af_clear: float = 0.3, t_clear: float = 0.4,
              layer: float = 0.2, roof_clear: float = 0.4, hole_d: float | None = None,
              hole_extra: float = 1.0, min_skin: float = 1.0) -> SlotResult:
    """Cut a sideways nut slot + bolt hole at each (x, y) in ``centres``.

    axis_deg: bolt axis direction in XY (90 = along Y).
    z: nut centre height (default: mid-height of the mesh).
    The bolt hole runs from the nut out through the wall on both sides, stopping
    ``hole_extra`` past where it leaves the solid, so it never drills into other
    features further along the axis.
    """
    if nut not in NUTS:
        raise NutSlotError(f"unknown nut {nut!r}; known: {', '.join(NUTS)}")
    af, thick, clear_d = NUTS[nut]
    af += af_clear
    thick += t_clear
    hole_d = clear_d if hole_d is None else hole_d
    zb0, zb1 = float(mesh.bounds[0, 2]), float(mesh.bounds[1, 2])
    zc = (zb0 + zb1) / 2 if z is None else z
    r = af / np.sqrt(3)                      # centre to corner
    top = zb0 + np.ceil((zc - zb0 + af / 2 + roof_clear) / layer - 1e-9) * layer
    floor = (zc - af / 2) - zb0
    roof = zb1 - top
    if floor < min_skin or roof < min_skin:
        raise NutSlotError(f"too little plastic: floor {floor:.2f}, roof {roof:.2f} mm "
                           f"(min {min_skin}); use a smaller nut or a thicker part")

    a = np.radians(axis_deg)
    d = np.array([np.cos(a), np.sin(a), 0.0])
    u = np.array([-np.sin(a), np.cos(a), 0.0])   # across the slot, in XY; (u, z, d) right-handed
    cutters, reports = [], []
    for (x, y) in centres:
        c = np.array([x, y, zc])
        if not mesh.contains([c])[0]:
            raise NutSlotError(f"nut centre {x},{y},{zc:.2f} is not inside the part")
        lo = _exit_distance(mesh, c, -d, thick / 2)
        hi = _exit_distance(mesh, c, d, thick / 2)
        if lo is None or hi is None:
            raise NutSlotError(f"bolt axis at {x},{y} never leaves the part")
        # slot: lower half hex + straight walls, extruded across the axis
        ang = np.radians([180, 240, 300, 360])
        pts = [(r * np.cos(t), r * np.sin(t)) for t in ang] + [(r, top - zc), (-r, top - zc)]
        s = trimesh.creation.extrude_polygon(Polygon(pts), thick)
        # local (p, q, w): p across (u), q up (z), w along the axis (d)
        T = np.eye(4)
        T[:3, 0], T[:3, 1], T[:3, 2] = u, [0, 0, 1], d
        T[:3, 3] = c - d * thick / 2
        s.apply_transform(T)
        length = lo + hi + 2 * hole_extra
        h = trimesh.creation.cylinder(radius=hole_d / 2, height=length, sections=48)
        R = trimesh.geometry.align_vectors([0, 0, 1], d)
        h.apply_transform(R)
        h.apply_translation(c + d * (hi - lo) / 2)
        cutters += [s, h]
        reports.append(SlotReport((x, y, zc), (lo - thick / 2, hi - thick / 2), (-lo - hole_extra, hi + hole_extra)))

    cut = trimesh.boolean.union(cutters, engine="manifold")
    out = trimesh.boolean.difference([mesh, cut], engine="manifold")
    if not out.is_watertight:
        raise NutSlotError("result is not watertight")
    return SlotResult(out, top, top + layer, floor, roof, reports)


def frame_point(x, y, deg=0.0, pivot=(0.0, 0.0), shift=(0.0, 0.0)):
    """Map a point given in a bent piece's original coordinates to the final part."""
    from scripts.profile2d import rigid_matrix
    p = rigid_matrix(deg, pivot, shift) @ [x, y, 1.0]
    return float(p[0]), float(p[1])


def _xy(s):
    try:
        x, y = (float(v) for v in s.split(","))
    except ValueError as e:
        raise click.BadParameter(f"expected x,y, got {s!r}") from e
    return x, y


@click.command()
@click.argument("stl", type=click.Path(exists=True, dir_okay=False))
@click.argument("out", type=click.Path(dir_okay=False))
@click.option("--at", "ats", multiple=True, required=True, help="nut centre x,y (repeatable)")
@click.option("--axis-deg", required=True, type=float, help="bolt axis direction in XY (90 = along Y)")
@click.option("--nut", default="#8", show_default=True, type=click.Choice(list(NUTS)))
@click.option("--z", type=float, default=None, help="nut centre height (default mid-height)")
@click.option("--layer", default=0.2, show_default=True)
@click.option("--hole-d", type=float, default=None, help="bolt hole diameter (default per nut)")
@click.option("--frame-deg", default=0.0, help="--at points are in a bent piece's frame: its rotation")
@click.option("--frame-pivot", default="0,0", help="... its pivot x,y")
@click.option("--frame-shift", default="0,0", help="... its shift x,y")
def cli(stl, out, ats, axis_deg, nut, z, layer, hole_d, frame_deg, frame_pivot, frame_shift):
    """Cut sideways trapped-nut slots (nut dropped in at a pause) plus bolt holes."""
    mesh = trimesh.load(stl, force="mesh")
    pv, sh = _xy(frame_pivot), _xy(frame_shift)
    centres = [frame_point(*_xy(p), frame_deg, pv, sh) for p in ats]
    try:
        res = cut_slots(mesh, centres, axis_deg + frame_deg, nut, z, layer=layer, hole_d=hole_d)
    except NutSlotError as e:
        raise click.ClickException(str(e))
    res.mesh.export(out)
    click.echo(f"[OK] wrote {out}: {len(res.slots)} {nut} slot(s)")
    for s in res.slots:
        click.echo(f"     nut at {s.at[0]:.2f},{s.at[1]:.2f},{s.at[2]:.2f}: walls {s.walls[0]:.2f} / {s.walls[1]:.2f} mm")
    click.echo(f"     floor {res.floor:.2f}, roof {res.roof:.2f}, slot top z {res.slot_top:.2f}")
    click.echo(f"     --pause {res.pause_z - float(mesh.bounds[0, 2]):.2f}   (height above the bed)")


if __name__ == "__main__":
    cli()
