"""Render a sampled top-view see-through map of an STL mesh.

The mesh is loaded through :mod:`trimesh`, so both ASCII and binary STL files
are supported.  Dark pixels are sample points where a vertical line intersects
the mesh, shaded by the highest intersection.  White pixels had no sampled
intersection.

This is a quick visual diagnostic, not a geometric proof: a feature narrower
than the sampling step, or one that falls between sample points, can be missed.
Use a finer step and an exact geometry/clearance check for critical openings.

Usage::

    .venv\Scripts\python -m scripts.holemap part.stl holemap.png --step 0.25
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import click
import numpy as np
from PIL import Image


SAMPLING_CAVEAT = (
    "White means no triangle covered that sample point; it is not proof that "
    "the full pixel area or opening is clear. Reduce --step and use an exact "
    "geometry check for critical features."
)


class HolemapError(ValueError):
    """Raised when a hole map cannot be rendered from the requested mesh."""


@dataclass(frozen=True)
class HolemapResult:
    """Summary returned by :func:`render_holemap`.

    ``enclosed_hole_area_mm2`` counts uncovered samples enclosed by the
    projected silhouette; white exterior background is excluded.
    """

    input_path: Path
    output_path: Path
    step_mm: float
    width_px: int
    height_px: int
    hit_pixels: int
    enclosed_hole_area_mm2: float
    top_z_min: float | None
    top_z_max: float | None

    @property
    def see_through_area_mm2(self) -> float:
        """Backward-compatible alias for the enclosed sampled hole area."""

        return self.enclosed_hole_area_mm2


def _load_stl(path: Path):
    """Load *path* as one trimesh mesh, with clear errors for empty input."""
    import trimesh

    if not path.is_file():
        raise HolemapError(f"File not found: {path}")
    if path.stat().st_size == 0:
        raise HolemapError(f"STL file is empty: {path}")

    try:
        mesh = trimesh.load(str(path), force="mesh", process=False)
    except Exception as exc:
        raise HolemapError(f"Failed to load STL {path}: {exc}") from exc

    if not isinstance(mesh, trimesh.Trimesh) or mesh.is_empty:
        raise HolemapError(f"STL contains no mesh geometry: {path}")
    if len(mesh.faces) == 0 or len(mesh.vertices) == 0:
        raise HolemapError(f"STL contains no triangles: {path}")
    if not np.isfinite(mesh.vertices).all():
        raise HolemapError(f"STL contains non-finite vertex coordinates: {path}")
    return mesh


def render_holemap(
    stl_path: str | Path,
    output_path: str | Path,
    *,
    step: float = 0.25,
    max_pixels: int = 4_000_000,
) -> HolemapResult:
    """Render a sampled top-view hole map and return its metrics.

    Parameters
    ----------
    stl_path:
        ASCII or binary STL input.
    output_path:
        PNG file to write. Parent directories are created when needed.
    step:
        XY distance in millimetres between sample points.
    max_pixels:
        Safety limit for the output raster.

    Notes
    -----
    White pixels only mean that no projected triangle covered the pixel's
    centre sample. Thin features can fall between samples, so this function is
    a visualization rather than proof that an opening is unobstructed. The
    reported hole area includes only enclosed white regions, using
    eight-neighbour background connectivity; exterior white pixels are not
    counted.
    """
    stl_path = Path(stl_path).resolve()
    output_path = Path(output_path).resolve()
    if output_path == stl_path:
        raise HolemapError("Output PNG must not be the input STL path")
    if output_path.suffix.lower() != ".png":
        raise HolemapError("Output path must use the .png extension")
    step = float(step)
    if not np.isfinite(step) or step <= 0:
        raise HolemapError("Sampling step must be a finite number greater than zero")
    if isinstance(max_pixels, (bool, np.bool_)) or not isinstance(
        max_pixels, (int, np.integer)
    ):
        raise HolemapError("max_pixels must be an integer")
    max_pixels = int(max_pixels)
    if max_pixels < 1:
        raise HolemapError("max_pixels must be at least 1")

    mesh = _load_stl(stl_path)
    triangles = np.asarray(mesh.triangles, dtype=float)
    xy = triangles[:, :, :2]

    # A one-sample border makes the outside visibly white and also gives
    # zero-width XY bounds (for example, one vertical triangle) a valid raster.
    low = xy.min(axis=(0, 1)) - step
    high = xy.max(axis=(0, 1)) + step
    width, height = np.maximum(1, np.ceil((high - low) / step).astype(int))
    width, height = int(width), int(height)
    if width * height > max_pixels:
        raise HolemapError(
            f"Hole map would be {width} x {height} ({width * height:,} pixels), "
            f"above the {max_pixels:,}-pixel safety limit; increase --step"
        )

    top = np.full((height, width), -np.inf, dtype=float)
    bary_eps = 1e-10

    for triangle in triangles:
        x, y, z = triangle[:, 0], triangle[:, 1], triangle[:, 2]

        # Work on a conservative pixel window, then use barycentric coordinates
        # to select sample centres actually covered by the projected triangle.
        i0 = max(0, int(np.floor((x.min() - low[0]) / step)))
        i1 = min(width, int(np.ceil((x.max() - low[0]) / step)) + 1)
        j0 = max(0, int(np.floor((y.min() - low[1]) / step)))
        j1 = min(height, int(np.ceil((y.max() - low[1]) / step)) + 1)
        if i1 <= i0 or j1 <= j0:
            continue

        denominator = (
            (y[1] - y[2]) * (x[0] - x[2])
            + (x[2] - x[1]) * (y[0] - y[2])
        )
        # A triangle seen exactly edge-on has zero projected area. It can only
        # affect a measure-zero set of vertical lines, so the sampled map skips it.
        if abs(denominator) <= np.finfo(float).eps:
            continue

        gx, gy = np.meshgrid(
            low[0] + (np.arange(i0, i1) + 0.5) * step,
            low[1] + (np.arange(j0, j1) + 0.5) * step,
        )
        l0 = (
            (y[1] - y[2]) * (gx - x[2])
            + (x[2] - x[1]) * (gy - y[2])
        ) / denominator
        l1 = (
            (y[2] - y[0]) * (gx - x[2])
            + (x[0] - x[2]) * (gy - y[2])
        ) / denominator
        l2 = 1.0 - l0 - l1
        covered = (l0 >= -bary_eps) & (l1 >= -bary_eps) & (l2 >= -bary_eps)
        if not covered.any():
            continue

        sample_z = l0 * z[0] + l1 * z[1] + l2 * z[2]
        region = top[j0:j1, i0:i1]
        np.maximum(region, np.where(covered, sample_z, -np.inf), out=region)

    hit = np.isfinite(top)
    hit_pixels = int(hit.sum())
    # Count only uncovered samples enclosed by the projected silhouette.  The
    # white exterior border is intentionally excluded from the hole-area metric.
    from scipy.ndimage import binary_fill_holes

    hole_pixels = (
        np.asarray(binary_fill_holes(hit, structure=np.ones((3, 3), dtype=bool)), dtype=bool)
        & ~hit
    )
    image = np.full((height, width, 3), 255, dtype=np.uint8)

    if hit_pixels:
        z_min = float(top[hit].min())
        z_max = float(top[hit].max())
        shade = (
            40.0
            + 170.0 * (top[hit] - z_min) / max(z_max - z_min, 1e-9)
        ).astype(np.uint8)
        image[hit] = np.column_stack((shade, shade, shade))
    else:
        z_min = None
        z_max = None

    output_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(image[::-1]).save(output_path, format="PNG")

    return HolemapResult(
        input_path=stl_path,
        output_path=output_path,
        step_mm=step,
        width_px=width,
        height_px=height,
        hit_pixels=hit_pixels,
        enclosed_hole_area_mm2=float(hole_pixels.sum() * step * step),
        top_z_min=z_min,
        top_z_max=z_max,
    )


@click.command("holemap")
@click.argument(
    "stl_file",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
)
@click.argument(
    "output_png",
    type=click.Path(dir_okay=False, path_type=Path),
)
@click.option(
    "--step",
    type=click.FloatRange(min=1e-9, min_open=True),
    default=0.25,
    show_default=True,
    help="XY sample spacing in millimetres.",
)
def cli(stl_file: Path, output_png: Path, step: float) -> None:
    """Render a sampled top-view see-through map of STL_FILE to OUTPUT_PNG."""
    try:
        result = render_holemap(stl_file, output_png, step=step)
    except (HolemapError, OSError) as exc:
        raise click.ClickException(str(exc)) from exc

    click.echo(
        f"{result.output_path} {result.width_px}x{result.height_px}, "
        f"{result.hit_pixels:,} hit samples, "
        f"~{result.enclosed_hole_area_mm2:,.2f} mm^2 sampled enclosed openings"
    )
    if result.top_z_min is None:
        click.echo(
            "Warning: no projected triangle covered a sample point; "
            "the PNG is all white.",
            err=True,
        )
    else:
        click.echo(
            f"Sampled top Z range: {result.top_z_min:.3f}.."
            f"{result.top_z_max:.3f} mm"
        )
    click.echo(f"Sampling caveat: {SAMPLING_CAVEAT}")


if __name__ == "__main__":
    cli()
