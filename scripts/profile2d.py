"""2D-profile tools for flat extruded parts (a shape drawn in XY, extruded along Z).

Many printed brackets, hooks and holders are just a 2D outline extruded to a
thickness.  For those, edits are far easier on the outline than on the mesh:

* :func:`load_profile` -- recover the outline (holes included) from an STL and
  verify that the mesh really is a straight extrusion.
* :func:`bend_profile` -- cut the outline along a line, turn the piece on one
  side about a pivot (like a heat-gun bend), and fill the wedge the turn opens
  at each place where the cut went through solid material.
* :func:`extrude` -- turn an outline back into a mesh.

The bend returns the 3x3 transform applied to the moved piece, so features in
that piece (holes, nut slots) can be positioned in its original coordinates;
``scripts.nut_slot`` accepts the same numbers through its ``--frame-*`` options.

Usage::

    .venv\\Scripts\\python -m scripts.profile2d bend part.stl bent.stl \\
        --cut 0,-27 --cut-deg 0 --move-side 50,-40 --deg -10 --pivot 0,-27
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import reduce

import click
import numpy as np
import trimesh
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union


class ProfileError(ValueError):
    """Raised when a mesh is not a straight extrusion or a bend is ill-posed."""


@dataclass(frozen=True)
class Profile:
    polygon: Polygon          # outline in XY, holes kept
    z0: float                 # bottom of the extrusion
    height: float             # extrusion length along Z
    edges_differ: bool        # top/bottom sections differ (chamfered or filleted edges)


def _loops_to_polygon(loops) -> BaseGeometry:
    # even-odd fill: XOR all closed loops, so nested loops become holes
    polys = [Polygon(np.asarray(lp)[:, :2]).buffer(0) for lp in loops if len(lp) >= 4]
    if not polys:
        raise ProfileError("section produced no closed loops")
    return reduce(lambda a, b: a.symmetric_difference(b), polys)


def _section(mesh, z):
    sec = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if sec is None:
        raise ProfileError(f"no section at z={z:.2f}")
    return _loops_to_polygon(sec.discrete)


def load_profile(mesh: trimesh.Trimesh, rel_tol: float = 0.01) -> Profile:
    """Return the XY outline of a Z-extruded mesh, after checking it is one.

    Sections at 25/50/75 % of the height must match to ``rel_tol`` of the area
    (symmetric-difference area), else :class:`ProfileError`.  The mid section is
    the outline.  Sections near the top and bottom are compared too, but only
    reported (``edges_differ``): chamfered or filleted edges are common, and the
    re-extruded part has square edges instead.
    """
    z0, z1 = float(mesh.bounds[0, 2]), float(mesh.bounds[1, 2])
    h = z1 - z0
    if h <= 0:
        raise ProfileError("mesh has no height")
    mid = [_section(mesh, z0 + f * h) for f in (0.25, 0.5, 0.75)]
    ref = mid[1]
    for s in mid:
        if ref.symmetric_difference(s).area > rel_tol * ref.area:
            raise ProfileError("sections at 25/50/75 % of the height differ: not a straight extrusion")
    if ref.geom_type != "Polygon":
        raise ProfileError(f"outline is a {ref.geom_type}; expected one connected Polygon")
    ends = [_section(mesh, z0 + f * h) for f in (0.02, 0.98)]
    differ = any(ref.symmetric_difference(s).area > rel_tol * ref.area for s in ends)
    return Profile(ref, z0, h, differ)


def extrude(polygon: Polygon, height: float, z0: float = 0.0) -> trimesh.Trimesh:
    m = trimesh.creation.extrude_polygon(polygon, height)
    if z0:
        m.apply_translation([0, 0, z0])
    return m


def rigid_matrix(deg: float, pivot=(0.0, 0.0), shift=(0.0, 0.0)) -> np.ndarray:
    """3x3 homogeneous transform: rotate ``deg`` (CCW) about ``pivot``, then shift."""
    a = np.radians(deg)
    c, s = np.cos(a), np.sin(a)
    px, py = pivot
    return np.array([[c, -s, px - c * px + s * py + shift[0]],
                     [s, c, py - s * px - c * py + shift[1]],
                     [0, 0, 1.0]])


def _half_plane(point, direction_deg, side_point, size) -> Polygon:
    d = np.array([np.cos(np.radians(direction_deg)), np.sin(np.radians(direction_deg))])
    n = np.array([-d[1], d[0]])
    p = np.asarray(point, float)
    if np.dot(np.asarray(side_point, float) - p, n) < 0:
        n = -n
    a, b = p - d * size, p + d * size
    return Polygon([a, b, b + n * size, a + n * size])


@dataclass(frozen=True)
class BendResult:
    polygon: Polygon
    matrix: np.ndarray        # transform applied to the moved piece
    joints: int               # number of filled joints


def bend_profile(polygon: Polygon, cut_point, cut_deg: float, move_side,
                 deg: float, pivot=None, shift=(0.0, 0.0), band: float = 3.0) -> BendResult:
    """Cut ``polygon`` along a line and turn the piece on one side.

    cut_point, cut_deg: the cut line (a point on it and its direction in degrees).
    move_side: any point on the side that moves.
    deg: rotation of the moved piece, CCW positive.  pivot defaults to cut_point.
    shift: extra translation of the moved piece after the rotation.
    band: how far either side of the cut is used to build each joint filler.

    Each stretch of the cut line that runs through solid material (material on
    both sides) becomes a joint: the convex hull of the fixed piece's band and
    the moved piece's band there, which closes the wedge the turn opens.  A cut
    lying along an existing edge has material on one side only and gets no filler.
    """
    pivot = cut_point if pivot is None else pivot
    minx, miny, maxx, maxy = polygon.bounds
    size = 10 * max(maxx - minx, maxy - miny, 1.0)
    side = _half_plane(cut_point, cut_deg, move_side, size)
    moved = polygon.intersection(side)
    fixed = polygon.difference(side)
    if moved.is_empty or fixed.is_empty:
        raise ProfileError("the cut line does not split the outline")
    M = rigid_matrix(deg, pivot, shift)

    def place(g):
        return affinity.affine_transform(g, [M[0, 0], M[0, 1], M[1, 0], M[1, 1], M[0, 2], M[1, 2]])

    d = np.array([np.cos(np.radians(cut_deg)), np.sin(np.radians(cut_deg))])
    n = np.array([-d[1], d[0]])
    line = LineString([np.asarray(cut_point) - d * size, np.asarray(cut_point) + d * size])
    pieces = polygon.intersection(line)
    segs = [g for g in getattr(pieces, "geoms", [pieces]) if g.geom_type == "LineString" and g.length > 0]
    fillers = []
    for seg in segs:
        mid = np.asarray(seg.interpolate(0.5, normalized=True).coords[0])
        both = all(polygon.contains(Point(*(mid + k * 0.05 * n))) for k in (1, -1))
        if not both:
            continue
        region = seg.buffer(band, cap_style=2)
        fb, mb = fixed.intersection(region), moved.intersection(region)
        if fb.area > 1e-6 and mb.area > 1e-6:
            fillers.append(unary_union([fb, place(mb)]).convex_hull)
    out = unary_union([fixed, place(moved)] + fillers).buffer(0.01).buffer(-0.01)
    if out.geom_type != "Polygon":
        raise ProfileError(f"bent outline is a {out.geom_type}; the pieces no longer touch "
                           "(move the pivot onto the cut where the material is)")
    return BendResult(out, M, len(fillers))


def _xy(s: str):
    try:
        x, y = (float(v) for v in s.split(","))
    except ValueError as e:
        raise click.BadParameter(f"expected x,y, got {s!r}") from e
    return x, y


@click.group()
def cli():
    """2D-profile tools for flat extruded STLs."""


@cli.command()
@click.argument("stl", type=click.Path(exists=True, dir_okay=False))
@click.argument("out", type=click.Path(dir_okay=False))
@click.option("--cut", "cut", required=True, help="a point on the cut line, x,y (mm)")
@click.option("--cut-deg", default=0.0, show_default=True, help="cut line direction (deg)")
@click.option("--move-side", required=True, help="any point x,y on the piece that moves")
@click.option("--deg", required=True, type=float, help="rotation of the moved piece, CCW positive")
@click.option("--pivot", default=None, help="x,y; default the --cut point")
@click.option("--shift", default="0,0", show_default=True, help="x,y translation after the turn")
@click.option("--band", default=3.0, show_default=True, help="joint filler reach either side of the cut")
def bend(stl, out, cut, cut_deg, move_side, deg, pivot, shift, band):
    """Bend a flat extruded STL along a line, as a heat gun would."""
    mesh = trimesh.load(stl, force="mesh")
    try:
        prof = load_profile(mesh)
        res = bend_profile(prof.polygon, _xy(cut), cut_deg, _xy(move_side), deg,
                           _xy(pivot) if pivot else None, _xy(shift), band)
    except ProfileError as e:
        raise click.ClickException(str(e))
    if prof.edges_differ:
        click.echo("[!] the top/bottom edges are chamfered or rounded; the bent part has square edges")
    part = extrude(res.polygon, prof.height, prof.z0)
    if not part.is_watertight:
        raise click.ClickException("result is not watertight")
    part.export(out)
    piv = _xy(pivot) if pivot else _xy(cut)
    click.echo(f"[OK] wrote {out}: {res.joints} joint(s) filled")
    click.echo(f"     moved piece: rotate {deg} deg about {piv[0]},{piv[1]} then shift {shift}")
    click.echo(f"     (nut_slot: --frame-deg {deg} --frame-pivot {piv[0]},{piv[1]} --frame-shift {shift})")


if __name__ == "__main__":
    cli()
