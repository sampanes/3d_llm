"""Measure how a printed flat part differs from its model, from one photo.

Typical use: a test print was bent with a heat gun (or trimmed, or sanded) until
it fit, and the change should go back into the model.  Lay the part flat, take
a photo looking straight down, and:

1. the part is picked out of the photo by its colour (``--color``, the filament
   colour) and its outline is traced;
2. the outline is registered to the model's XY section (scale, rotation,
   translation, optional mirror) using only the region that did NOT change
   (``--rigid``), so the change cannot pull the fit;
3. each ``--measure`` region of the model is fitted to the photo with its own
   rigid transform, and the tool reports how far it turned and moved.

The registration residual on the rigid region is the honesty check: well under
1 mm means the photo is usable.  A steep camera angle shows up as a large
residual (the fit is a similarity, not a perspective model).

Writes an overlay PNG (model black, photo green, refitted regions red).

Usage::

    .venv\\Scripts\\python -m scripts.photo_fit part.stl photo.jpg overlay.png \\
        --color "#96D8AF" --rigid=-5,-22,120,20 --measure=12,-37,90,-26
"""

from __future__ import annotations

import colorsys
from dataclasses import dataclass, field

import click
import numpy as np
import trimesh
from PIL import Image, ImageOps
from scipy import ndimage
from scipy.spatial import cKDTree


class PhotoFitError(ValueError):
    pass


@dataclass
class RegionFit:
    box: tuple
    deg: float                # CCW rotation of the region in the photo vs the model
    shift: tuple              # translation after rotating about the region centroid
    centroid: tuple
    residual: float           # median distance, mm


@dataclass
class FitResult:
    px_per_mm: float
    mirrored: bool
    residual: float           # median distance on the rigid region, mm
    photo_pts: np.ndarray     # photo outline in model coordinates
    model_pts: np.ndarray
    regions: list = field(default_factory=list)
    mirror_ambiguous: bool = False   # mirrored fit nearly as good: handedness unknown


# ---------------------------------------------------------------- outlines
def _densify(loop, step):
    pts = []
    for a, b in zip(loop[:-1], loop[1:]):
        n = max(1, int(np.linalg.norm(b - a) / step))
        pts.append(a + (b - a) * np.linspace(0, 1, n, endpoint=False)[:, None])
    return np.vstack(pts)


def model_outline(mesh: trimesh.Trimesh, step: float = 0.3, z: float | None = None) -> np.ndarray:
    z = float(mesh.bounds[:, 2].mean()) if z is None else z
    sec = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if sec is None:
        raise PhotoFitError("model has no section at that height")
    return np.vstack([_densify(lp[:, :2], step) for lp in sec.discrete])


def parse_color(s: str):
    s = s.strip().lstrip("#")
    if len(s) == 6:
        return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(int(v) for v in s.split(","))


def color_mask(img: Image.Image, rgb, hue_tol: float = 15.0, search: float = 45.0,
               min_sat: float = 0.2, min_val: float = 0.2) -> np.ndarray:
    """Pixels of the part's colour.

    Lighting shifts a filament's hue by 10-30 degrees from its spool colour
    (a #96D8AF green read 155 deg under daylight and 171 deg under warm light,
    against 143 nominal), so the nominal hue only seeds the search: the
    strongest hue peak within ``search`` degrees of it is the part, and the mask
    is ``hue_tol`` either side of that peak.
    """
    hsv = np.asarray(img.convert("HSV")).astype(float) / 255.0
    hue = hsv[..., 0] * 360
    ok = (hsv[..., 1] > min_sat) & (hsv[..., 2] > min_val)
    h0 = colorsys.rgb_to_hsv(*(c / 255.0 for c in rgb))[0] * 360

    def dist(h, ref):
        d = np.abs(h - ref) % 360
        return np.minimum(d, 360 - d)

    near = ok & (dist(hue, h0) < search)
    if near.sum() < 100:
        raise PhotoFitError(f"almost no pixels near hue {h0:.0f} deg; check --color")
    hist, edges = np.histogram(hue[near], bins=360, range=(0, 360))
    hist = np.convolve(np.r_[hist[-3:], hist, hist[:3]], np.ones(7) / 7, "valid")
    peak = edges[np.argmax(hist)] + 0.5
    return ok & (dist(hue, peak) < hue_tol)


def photo_outline(mask: np.ndarray, max_pts: int = 6000) -> np.ndarray:
    """Boundary pixels of the largest blob (holes included), as x right / y up."""
    from skimage import measure
    lab, n = ndimage.label(mask)
    if n == 0:
        raise PhotoFitError("no pixels of that colour in the photo")
    big = np.argmax(np.bincount(lab.ravel())[1:]) + 1
    blob = ndimage.binary_opening(lab == big, iterations=2)
    cs = [c for c in measure.find_contours(blob.astype(float), 0.5) if len(c) > 100]
    if not cs:
        raise PhotoFitError("the part's outline is too small in the photo")
    pts = np.vstack(cs)[:, ::-1] * [1.0, -1.0]
    step = max(1, len(pts) // max_pts)
    return pts[::step]


# ---------------------------------------------------------------- fitting
def _procrustes(src, dst, scale=True):
    ms, md = src.mean(0), dst.mean(0)
    S, D = src - ms, dst - md
    U, sig, Vt = np.linalg.svd(S.T @ D)
    dd = np.sign(np.linalg.det(Vt.T @ U.T))
    Dm = np.diag([1.0, dd])
    R = Vt.T @ Dm @ U.T
    k = (sig * np.diag(Dm)).sum() / (S ** 2).sum() if scale else 1.0
    return R, k, ms, md


def _icp(A, target, select, iters, scale=True, keep_pct=70):
    """Move A onto target; only points where select(A) is True pull."""
    tree = cKDTree(target)
    for _ in range(iters):
        d, i = tree.query(A)
        sel = select(A)
        if sel.sum() < 10:
            break
        keep = sel & (d <= np.percentile(d[sel], keep_pct))
        R, k, ms, md = _procrustes(A[keep], target[i[keep]], scale)
        A = (A - ms) @ R.T * k + md
    d, _ = tree.query(A)
    sel = select(A)
    return A, float(np.median(d[sel])) if sel.any() else np.inf


def _in_box(P, box):
    x0, y0, x1, y1 = box
    return (P[:, 0] >= x0) & (P[:, 0] <= x1) & (P[:, 1] >= y0) & (P[:, 1] <= y1)


def fit_photo(model_pts: np.ndarray, photo_px: np.ndarray, rigid=None, measure=(),
              try_mirror: bool = True, angle_step: float = 15.0) -> FitResult:
    """Register the photo outline (pixels) to the model outline (mm)."""
    rigid = rigid or (-1e9, -1e9, 1e9, 1e9)
    target = model_pts[_in_box(model_pts, rigid)]
    if len(target) < 20:
        raise PhotoFitError("--rigid box holds almost none of the model outline")
    mext = np.ptp(model_pts, axis=0)
    per_mirror = {}                           # mirror -> (A, coarse err, P)
    for mirror in ((False, True) if try_mirror else (False,)):
        P = photo_px * ([-1.0, 1.0] if mirror else [1.0, 1.0])
        s0 = np.linalg.norm(mext) / np.linalg.norm(np.ptp(P, axis=0))
        for ang in np.arange(0, 360, angle_step):
            a = np.radians(ang)
            R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
            A = (P - P.mean(0)) @ R.T * s0 + model_pts.mean(0)
            A, err = _icp(A, target, lambda X: _in_box(X, rigid), 40)
            if mirror not in per_mirror or err < per_mirror[mirror][1]:
                per_mirror[mirror] = (A, err, P)
    refined = {}
    for mirror, (A, _, P) in per_mirror.items():
        A, err = _icp(A, target, lambda X: _in_box(X, rigid), 200)
        refined[mirror] = (A, err, P)
    mirror = min(refined, key=lambda m: refined[m][1])
    A, err, P = refined[mirror]
    # a near-symmetric rigid region fits almost as well mirrored: then the
    # handedness, and the sign of any measured turn, cannot be trusted
    errs = sorted(r[1] for r in refined.values())
    ambiguous = len(errs) == 2 and errs[1] < 2.0 * errs[0] + 0.05
    _, k, _, _ = _procrustes(P, A)            # A is a similarity of P: k = mm per pixel
    res = FitResult(float(1.0 / k), mirror, err, A, model_pts, mirror_ambiguous=ambiguous)

    for box in measure:
        src0 = model_pts[_in_box(model_pts, box)]
        if len(src0) < 20:
            raise PhotoFitError(f"--measure box {box} holds almost none of the model outline")
        c = src0.mean(0)
        photo_far = A[~_in_box(A, rigid)] if (~_in_box(A, rigid)).sum() > 20 else A
        bestr = None
        for ang in np.arange(-30, 31, 3.0):
            a = np.radians(ang)
            R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
            B = (src0 - c) @ R.T + c
            B, e = _icp(B, photo_far, lambda X: np.ones(len(X), bool), 60, scale=False, keep_pct=80)
            if bestr is None or e < bestr[1]:
                bestr = (B, e)
        B, e = bestr
        R, _, ms, md = _procrustes(src0, B, scale=False)
        deg = float(np.degrees(np.arctan2(R[1, 0], R[0, 0])))
        moved_c = (c - ms) @ R.T + md
        res.regions.append(RegionFit(tuple(box), deg, tuple(moved_c - c), tuple(c), e))
    return res


def fit_files(stl, photo, color, rigid=None, measure=(), hue_tol=15.0, try_mirror=True):
    mesh = trimesh.load(stl, force="mesh")
    img = ImageOps.exif_transpose(Image.open(photo)).convert("RGB")
    mask = color_mask(img, parse_color(color), hue_tol)
    return fit_photo(model_outline(mesh), photo_outline(mask), rigid, measure, try_mirror)


def plot(res: FitResult, out: str):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(12, 8))
    ax.plot(res.model_pts[:, 0], res.model_pts[:, 1], "k.", ms=0.6, label="model")
    ax.plot(res.photo_pts[:, 0], res.photo_pts[:, 1], "g.", ms=0.6, label="photo")
    for r in res.regions:
        src = res.model_pts[_in_box(res.model_pts, r.box)]
        a = np.radians(r.deg)
        R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        c = np.array(r.centroid)
        B = (src - c) @ R.T + c + r.shift
        ax.plot(B[:, 0], B[:, 1], "r.", ms=0.6)
        ax.annotate(f"{r.deg:+.1f} deg", B.mean(0), color="r")
    ax.set_aspect("equal")
    ax.grid(alpha=0.3)
    ax.set_title(f"photo fit: {res.px_per_mm:.1f} px/mm, rigid residual {res.residual:.2f} mm"
                 + (", photo mirrored" if res.mirrored else ""))
    fig.savefig(out, dpi=90, bbox_inches="tight")
    plt.close(fig)


def _box(s):
    try:
        v = tuple(float(t) for t in s.split(","))
    except ValueError as e:
        raise click.BadParameter(f"expected x0,y0,x1,y1, got {s!r}") from e
    if len(v) != 4:
        raise click.BadParameter(f"expected x0,y0,x1,y1, got {s!r}")
    return v


@click.command()
@click.argument("stl", type=click.Path(exists=True, dir_okay=False))
@click.argument("photo", type=click.Path(exists=True, dir_okay=False))
@click.argument("overlay", type=click.Path(dir_okay=False))
@click.option("--color", required=True, help="part colour, #RRGGBB or R,G,B (the filament colour)")
@click.option("--hue-tol", default=15.0, show_default=True, help="hue window either side of the detected peak, degrees")
@click.option("--rigid", default=None, help="x0,y0,x1,y1 model box that did not change (default all)")
@click.option("--measure", "measures", multiple=True, help="x0,y0,x1,y1 model box to measure (repeatable)")
@click.option("--no-mirror", is_flag=True, help="do not try the photo mirrored")
def cli(stl, photo, overlay, color, hue_tol, rigid, measures, no_mirror):
    """Register a top-down photo of a flat part to its STL and measure what moved."""
    try:
        res = fit_files(stl, photo, color, _box(rigid) if rigid else None,
                        [_box(m) for m in measures], hue_tol, not no_mirror)
    except PhotoFitError as e:
        raise click.ClickException(str(e))
    plot(res, overlay)
    click.echo(f"[OK] {res.px_per_mm:.1f} px/mm, rigid residual {res.residual:.2f} mm"
               + (" (photo mirrored)" if res.mirrored else ""))
    if res.residual > 1.0:
        click.echo("[!] residual over 1 mm: photo angled, colour mask noisy, or --rigid includes what changed")
    if res.mirror_ambiguous:
        click.echo("[!] the rigid region fits nearly as well mirrored; check the overlay, or pass --no-mirror "
                   "if the photo shows the same face as the model's top view")
    for r in res.regions:
        click.echo(f"     region {r.box}: turned {r.deg:+.2f} deg, moved {r.shift[0]:+.2f},{r.shift[1]:+.2f} mm "
                   f"(about its centroid {r.centroid[0]:.1f},{r.centroid[1]:.1f}), residual {r.residual:.2f} mm")
    click.echo(f"     overlay: {overlay}")


if __name__ == "__main__":
    cli()
