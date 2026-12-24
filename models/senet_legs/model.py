"""Senet board legs, front and back, traced from the user's reference renders.

Each reference image holds two views of one leg: front view on the left half, side view on the
right half (toes point left = forward = -Y). The silhouettes give, per height, the leg's
half-width a(z) (front view), half-depth b(z) and fore/aft centre cy(z) (side view). The solid is
a loft of superellipse sections |x/a|^n + |(y-cy)/b|^n = 1: n is high at the top slab (square),
falls through the flared capital and is nearly round down the shin. The paw is cut off under the
gold bands (the bought zinc foot goes there); the bands are rebuilt as three rounded rings.

Frame: z = 0 is the bottom of the bands (sits on the zinc foot plate), z = LEG_H is the slab top
(against the board). Outputs (output/): leg_<name>.stl upright, leg_<name>_print.stl upside down
(slab on the bed), bands.json (band height for the colour change), and preview images.
The traced silhouettes are stored in traces/<name>.json, so the legs rebuild without the images.

Run:  .venv\\Scripts\\python models\\senet_legs\\model.py [--retrace]
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

MODEL_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(MODEL_DIR.parent.parent))
from scripts import sdf_kit as sk  # noqa: E402

P = json.loads((MODEL_DIR / "params.json").read_text(encoding="ascii"))
OUT = MODEL_DIR / "output"


def _smooth(v, k):
    if k <= 1:
        return v
    pad = np.pad(v, k, mode="edge")
    return np.convolve(pad, np.ones(k) / k, mode="same")[k:-k]


def trace(ref_path):
    """Per-row silhouette data of one reference image (pixel units)."""
    im = np.asarray(Image.open(ref_path).convert("RGB")).astype(int)
    h, w, _ = im.shape
    fg = ~((im.min(axis=2) > 200) & (np.ptp(im, axis=2) < 30))
    gold = (im[:, :, 0] > 150) & (im[:, :, 2] < 110) & (im[:, :, 0] - im[:, :, 2] > 60)
    halves = {"front": (0, w // 2), "side": (w // 2, w)}
    g = gold[:, : w // 2].sum(1)
    gold_rows = np.where(g > 20)[0]
    y_top = int(np.where(fg[:, : w // 2].any(1))[0].min())
    y_band, y_bot = int(gold_rows.min()), int(gold_rows.max()) + 1
    rows = np.arange(y_top, y_bot + 1)
    ext = {}
    for k, (x0, x1) in halves.items():
        lr = []
        for y in rows:
            c = np.where(fg[y, x0:x1])[0]
            lr.append((c.min() + x0, c.max() + x0))
        ext[k] = np.array(lr, float)
    return {"rows": rows, "y_top": y_top, "y_band": y_band, "y_bot": y_bot, "front": ext["front"],
            "side": ext["side"]}


def load_trace(name, cfg, retrace=False):
    """Silhouette data for one leg. The traced numbers live in traces/<name>.json (committed); the
    reference images stay local (refs/ is not in git). Re-trace when the image is present and the
    json is missing or --retrace is given."""
    js = MODEL_DIR / "traces" / f"{name}.json"
    ref = MODEL_DIR / cfg["ref"]
    if ref.exists() and (retrace or not js.exists()):
        t = trace(ref)
        js.parent.mkdir(exist_ok=True)
        js.write_text(json.dumps({"y_top": t["y_top"], "y_band": t["y_band"], "y_bot": t["y_bot"],
                                  "front_lr": t["front"].astype(int).tolist(),
                                  "side_lr": t["side"].astype(int).tolist()}, separators=(",", ":")),
                      encoding="ascii")
        print(f"[OK] traced {ref.name} -> traces/{name}.json")
    d = json.loads(js.read_text(encoding="ascii"))
    return {"rows": np.arange(d["y_top"], d["y_bot"] + 1), "y_top": d["y_top"], "y_band": d["y_band"],
            "y_bot": d["y_bot"], "front": np.array(d["front_lr"], float), "side": np.array(d["side_lr"], float)}


def profiles(t):
    """Height-indexed section data in mm: z, a (half-width), b (half-depth), cy, n."""
    s = P["LEG_H"] / (t["y_bot"] - t["y_top"])
    rows = t["rows"]
    z = (t["y_bot"] - rows) * s
    k = P["SMOOTH_PX"]
    fl, fr = t["front"][:, 0], t["front"][:, 1]
    sl, sr = t["side"][:, 0], t["side"][:, 1]
    wf = fr - fl
    slab_bot = rows[np.where(wf >= wf.max() - 3)[0].max()]
    # light smoothing keeps the slab and its step crisp; heavy smoothing below kills pixel terraces
    soft = np.clip((rows - (slab_bot + 10)) / 20.0, 0.0, 1.0)

    def sm(v):
        return (1 - soft) * _smooth(v, 3) + soft * _smooth(_smooth(v, k), k)
    a = sm((fr - fl) / 2) * s
    b = sm((sr - sl) / 2) * s
    c_side = sm((sl + sr) / 2)
    cy = (c_side - c_side[-1]) * s            # ankle centred over the foot; forward (left) = -y
    # bands: base leg held at the section just above them, rings added in the SDF
    band = rows >= t["y_band"]
    j = np.where(rows == t["y_band"] - 4)[0][0]
    a[band], b[band] = a[j], b[j]
    # optional beef-up toward the top; the ankle keeps its size (it must fit the foot plate)
    kt = P.get("THICKEN_TOP", 1.0)
    if kt != 1.0:
        f = 1.0 + (kt - 1.0) * np.clip(z / P["LEG_H"], 0.0, 1.0) ** 1.5
        a, b, cy = a * f, b * f, cy * f
    # section exponent: square slab, flared capital, round shin
    n = np.interp(rows, [slab_bot, slab_bot + 15, slab_bot + 200],
                  [P["N_SLAB"], P["N_FLARE"], P["N_SHIN"]])
    order = np.argsort(z)
    return {"z": z[order], "a": a[order], "b": b[order], "cy": cy[order], "n": n[order],
            "zb": (t["y_bot"] - t["y_band"]) * s, "s": s}


def leg_sdf(pr):
    zz, A, B, CY, N = pr["z"], pr["a"], pr["b"], pr["cy"], pr["n"]
    zb, H = pr["zb"], P["LEG_H"]
    rc, bulge = P["RING_COUNT"], P["RING_BULGE"]

    def f(p):
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        a = np.interp(z, zz, A)
        b = np.interp(z, zz, B)
        cy = np.interp(z, zz, CY)
        n = np.interp(z, zz, N)
        u = np.abs(x) / a
        v = np.abs(y - cy) / b
        r = (u ** n + v ** n) ** (1.0 / n)
        d = (r - 1.0) * np.minimum(a, b)
        # three rounded rings over the band zone
        ph = np.clip(z / zb, 0.0, 1.0) * rc
        w = 2.0 * (ph - np.floor(ph)) - 1.0                     # -1..1 across each ring
        ring = bulge * np.sqrt(np.clip(1.0 - w * w, 0.0, 1.0)) * (z < zb) * (z > 0)
        d = d - ring
        d = np.maximum(d, np.maximum(-z, z - H))
        # pilot hole in the slab top for the #8 screw from the stand frame
        pil = np.maximum(np.hypot(x, y - CY[-1]) - P["TOP_PILOT_D"] / 2, (H - P["TOP_PILOT_DEPTH"]) - z)
        return np.maximum(d, -pil).astype(np.float32)
    return f


def build(name, cfg, retrace=False):
    t = load_trace(name, cfg, retrace)
    pr = profiles(t)
    f = leg_sdf(pr)
    m = P["RING_BULGE"] + 2
    lo = (-pr["a"].max() - m, (pr["cy"] - pr["b"]).min() - m, -1.0)
    hi = (pr["a"].max() + m, (pr["cy"] + pr["b"]).max() + m, P["LEG_H"] + 1.0)
    mesh = sk.mesh(f, bounds=(lo, hi), voxel=P["VOXEL"])
    sk.save_stl(mesh, OUT / f"leg_{name}.stl")
    flip = mesh.copy()
    flip.apply_transform(np.diag([1.0, -1.0, -1.0, 1.0]))
    flip.apply_translation((0, 0, P["LEG_H"]))
    sk.save_stl(flip, OUT / f"leg_{name}_print.stl")
    return t, pr, mesh


def overlay(name, t, pr, mesh):
    """Model silhouette (red) drawn over the reference image, both views (needs the local image)."""
    from PIL import ImageDraw
    ref = MODEL_DIR / P["legs"][name]["ref"]
    if not ref.exists():
        print(f"[!] {ref.name} not here; skipping the overlay")
        return
    im = Image.open(ref).convert("RGB")
    dr = ImageDraw.Draw(im)
    s = pr["s"]
    v = mesh.vertices
    w = im.width
    side_c = (t["side"][-1, 0] + t["side"][-1, 1]) / 2
    front_c = (t["front"][-1, 0] + t["front"][-1, 1]) / 2
    for zc in np.arange(0.2, P["LEG_H"], 0.6):
        sel = v[np.abs(v[:, 2] - zc) < 0.3]
        if len(sel) == 0:
            continue
        y = t["y_bot"] - zc / s
        for xs, c in ((sel[:, 0], front_c), (sel[:, 1], side_c)):
            for px in (c + xs.min() / s, c + xs.max() / s):
                dr.ellipse([px - 2, y - 2, px + 2, y + 2], fill=(230, 30, 30))
    im.save(OUT / f"overlay_{name}.png")


def render(meshes, zbs):
    import pyvista as pv
    pl = pv.Plotter(off_screen=True, shape=(1, 2), window_size=(1800, 1000))
    for i, (cam_name, cam) in enumerate((("front", (0, -1, 0.12)), ("side (toes left)", (1, 0, 0.12)))):
        pl.subplot(0, i)
        pl.set_background("#f4f1ea")
        for k, (name, m) in enumerate(meshes.items()):
            mm = m.copy()
            mm.apply_translation((k * 45.0 if i == 0 else 0, 0 if i == 0 else k * 45.0, 0))
            pm = pv.wrap(mm)
            z = pm.points[:, 2]
            pm["c"] = (z < zbs[name]).astype(float)
            pl.add_mesh(pm, scalars="c", cmap=["#1b1714", "#d4a52a"], show_scalar_bar=False,
                        smooth_shading=True, specular=0.6, specular_power=30)
        pl.add_text(cam_name, font_size=11)
        c = np.array([22.0 if i == 0 else 0, 0 if i == 0 else 22.0, P["LEG_H"] / 2])
        pl.camera_position = [tuple(c + np.array(cam) * 260), tuple(c), (0, 0, 1)]
    pl.screenshot(str(OUT / "legs_render.png"))


def main():
    OUT.mkdir(exist_ok=True)
    meshes, zbs, info = {}, {}, {}
    for name, cfg in P["legs"].items():
        t, pr, mesh = build(name, cfg, retrace="--retrace" in sys.argv)
        overlay(name, t, pr, mesh)
        meshes[name], zbs[name] = mesh, pr["zb"]
        ext = mesh.extents
        info[name] = {"band_top_mm": round(pr["zb"], 2), "extents_mm": [round(e, 1) for e in ext],
                      "ankle_mm": [round(2 * pr["a"][0], 1), round(2 * pr["b"][0], 1)],
                      "mm_per_px": round(pr["s"], 4), "volume_cm3": round(mesh.volume / 1000, 1),
                      "slab_center_y_mm": round(float(pr["cy"][-1]), 2)}
        print(f"[OK] leg_{name}: {info[name]}")
    (OUT / "bands.json").write_text(json.dumps(info, indent=1), encoding="ascii")
    render(meshes, zbs)


if __name__ == "__main__":
    main()
