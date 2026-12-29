"""Turn a generated height-map picture into a printable relief field.

The picture is a black panel with gray-to-white ornament on a gray surround (worked example:
models/gothic_vanity, whose templates.py writes blank panels to draw on).  The
surround is flood filled away, the panel's bounding box is matched to the real panel, and brightness
becomes height.  Gaps and lines the nozzle cannot make are closed or dropped."""
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from shapely import contains_xy
from shapely.geometry import Polygon


def surround(a):
    """Gray area connected to the picture's border."""
    g = np.abs(a - np.median(np.r_[a[2], a[-3], a[:, 2], a[:, -3]])) < 26
    lab, _ = ndi.label(ndi.binary_opening(g, iterations=1))
    edge = np.unique(np.r_[lab[1], lab[-2], lab[:, 1], lab[:, -2]])
    return ndi.binary_dilation(np.isin(lab, edge[edge > 0]), iterations=2)


def layer(path, clip, U, V, symmetric=None, cut=None, scale=1.0, about=(0, 0), shift=(0, 0), bounds=None):
    """Brightness (0-1) of one picture sampled at panel points; `cut` = polygon in picture pixels, left half.
    The picture is stretched to `bounds` (default: the bounds of `clip`)."""
    a = np.asarray(Image.open(path).convert("L"), float)
    panel = ~surround(a)
    lab, n = ndi.label(panel)
    panel = lab == 1 + np.argmax(ndi.sum(panel, lab, range(1, n + 1)))
    r, c = np.where(panel.any(1))[0], np.where(panel.any(0))[0]
    r0, r1, c0, c1 = r[0], r[-1] + 1, c[0], c[-1] + 1
    x0, y0, x1, y1 = bounds or clip.bounds
    sx, sy = (c1 - c0) / (x1 - x0), (r1 - r0) / (y1 - y0)
    a = np.where(panel, a, 0)
    X = (U - shift[0] - about[0]) / scale + about[0]
    Y = (V - shift[1] - about[1]) / scale + about[1]
    if symmetric:                                   # keep one half, mirror it
        X = -np.abs(X) if symmetric == "left" else np.abs(X)
    px, py = c0 + (X - x0) * sx, r1 - (Y - y0) * sy
    L = ndi.map_coordinates(ndi.gaussian_filter(a, 0.05 * sx), [py, px], order=1, cval=0)
    if cut is not None:
        L = np.where(contains_xy(Polygon(cut), px, py), L, 0)
    top = np.percentile(L[L > LEVEL], 99)
    return L / top, LEVEL / top


LEVEL = 46


def field(layers, clip, u, v, step, hmax, beads=None, pit=0.8, base=0.6, min_line=0.8, min_gap=0.45):
    """Merge picture layers and drawn beads; returns signed inside distance and height on (u, v)."""
    f = 2                                           # work at twice the grid
    fu = u[0] + np.arange((len(u) - 1) * f + 1) * step / f
    fv = v[0] + np.arange((len(v) - 1) * f + 1) * step / f
    fine = step / f
    U, V = np.meshgrid(fu, fv, indexing="ij")
    L, m = np.zeros(U.shape), np.zeros(U.shape, bool)
    for kw in layers:
        q, lev = layer(clip=clip, U=U, V=V, **kw)
        m |= q > lev
        L = np.maximum(L, q)
    disk = lambda d: np.hypot(*np.mgrid[-9:10, -9:10]) <= d / 2 / fine
    m = ndi.binary_closing(m, disk(min_gap))
    lab, n = ndi.label(~m)                          # pits in deep folds (mm2)
    size = ndi.sum(~m, lab, range(1, n + 1)) * fine ** 2
    m |= np.isin(lab, 1 + np.where(size < pit)[0])
    m = ndi.binary_opening(m & contains_xy(clip, U, V), disk(min_line))
    lab, n = ndi.label(m)
    size = ndi.sum(m, lab, range(1, n + 1)) * fine ** 2
    m = np.isin(lab, 1 + np.where(size > 1.5)[0])
    lo = np.percentile(L[m], 4)
    t = np.clip((L - lo) / (1 - lo), 0, 1)
    detail = t - ndi.gaussian_filter(t, 0.9 / fine)
    H = base + (hmax - base) * np.clip(t + 0.6 * detail, 0, 1)          # veins cut a little deeper
    D = (ndi.distance_transform_edt(m) - ndi.distance_transform_edt(~m)) * fine
    D = ndi.gaussian_filter(np.clip(D, -2, 2), 1.0)
    H = np.minimum(H, 0.45 + 1.5 * np.sqrt(np.clip(D, 0, None) + 0.02))    # rounded shoulders, no cliffs
    H = np.clip(ndi.gaussian_filter(H, 0.8), 0.4, hmax)[::f, ::f]
    D = D[::f, ::f]
    cover = m.sum() * fine ** 2 / clip.area
    if beads is not None:
        _, _, Db, Hb = beads
        H = np.where(Db > 0, np.where(D > 0, np.maximum(H, Hb), Hb), H)
        D = np.maximum(D, Db)
    return D, H, cover
