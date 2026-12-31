"""
openGrid 6x6 Full tile + test snaps - "generator" for vendored official files.

Nothing here models openGrid. The geometry is the official upstream mesh
(upstream/, fetched by fetch_upstream.py, CC-BY 4.0, David D). This script:

1. verifies every upstream file against the sha256 in upstream/SOURCES.json
2. loads each 3MF and only TRANSLATES it (centre on XY, bottom on z=0)
3. checks the tile against the published openGrid dimensions: outer size,
   thickness, 28 mm pitch (ray probes: every cell open, every web solid)
4. checks every part fits the P1S plate with a margin
5. optionally renders the pinned parametric generator (QuackWorks
   openGrid.scad) and requires it to match the official tile

Run:  .venv\\Scripts\\python -m scripts.build_model models\\opengrid_tile
"""
import hashlib
import json
import sys
from pathlib import Path

MODEL_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = MODEL_DIR.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import numpy as np  # noqa: E402
import trimesh  # noqa: E402

from scripts.mesh_tools import load_3mf  # noqa: E402
from scripts.openscad_runner import OpenSCADRunner  # noqa: E402

P = json.loads((MODEL_DIR / "params.json").read_text(encoding="utf-8"))
UP = MODEL_DIR / "upstream"
OUT = MODEL_DIR / "output"
OUT.mkdir(exist_ok=True)
failures = []


def fail(msg):
    print(f"[X] {msg}")
    failures.append(msg)


def scad_kv(k, v):
    if isinstance(v, bool):
        return f"{k} = {'true' if v else 'false'};"
    return f'{k} = "{v}";' if isinstance(v, str) else f"{k} = {v};"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


# 1. upstream integrity ------------------------------------------------------
rec_path = UP / "SOURCES.json"
if not rec_path.exists():
    sys.exit("[X] upstream/SOURCES.json missing: run models\\opengrid_tile\\fetch_upstream.py")
rec = json.loads(rec_path.read_text(encoding="utf-8"))
for name, r in rec.items():
    f = UP / name
    if not f.exists():
        fail(f"{name} missing (run fetch_upstream.py)")
    elif sha256(f) != r["sha256"]:
        fail(f"{name} does not match its recorded sha256 (edited or corrupted)")
if failures:
    sys.exit(1)
print(f"[OK] {len(rec)} upstream files match SOURCES.json")

# 2. place each part (translation only) and export ---------------------------
bed = np.array(P["bed_mm"])
margin = P["bed_margin_mm"]
meshes = {}
for part in P["parts"]:
    m = load_3mf(UP / part["src"])
    lo, hi = m.bounds
    shift = np.array([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]])
    v0 = m.vertices.copy()
    m.apply_translation(shift)
    if not np.allclose(m.vertices - v0, shift, atol=1e-9):
        fail(f"{part['src']}: placement was not a pure translation")
    if not (m.is_watertight and m.is_winding_consistent):
        fail(f"{part['src']}: not watertight/consistently wound")
    if m.body_count != 1:
        fail(f"{part['src']}: {m.body_count} bodies, expected 1")
    ext = m.extents
    if ext[0] > bed[0] - 2 * margin or ext[1] > bed[1] - 2 * margin or ext[2] > bed[2]:
        fail(f"{part['src']}: {ext.round(2)} does not fit the plate with {margin} mm margin")
    meshes[part["out"]] = m
    m.export(OUT / f"{part['out']}.stl")
    print(f"[OK] {part['out']:34s} {ext[0]:7.2f} x {ext[1]:7.2f} x {ext[2]:5.2f} mm  "
          f"V {m.volume / 1000:6.2f} cm3  <- {part['src']}")

# 3. tile against the published dimensions ----------------------------------
tile = meshes[P["tile_part"]]
nx, ny, pitch, t = P["cells_x"], P["cells_y"], P["pitch_mm"], P["thickness_mm"]
want = np.array([nx * pitch, ny * pitch, t])
err = np.abs(tile.extents - want)
if err.max() > P["dim_tol_mm"]:
    fail(f"tile {tile.extents.round(3)} != {want} (tol {P['dim_tol_mm']})")
else:
    print(f"[OK] tile {want[0]:.1f} x {want[1]:.1f} x {want[2]:.1f} mm (max err {err.max():.4f})")


def check_grid(board, nx, ny, label):
    """28 mm pitch by ray probes: every cell open, every interior web full thickness."""
    def first_hit_z(xy):
        origins = np.column_stack([xy, np.full(len(xy), t + 5.0)])
        dirs = np.tile([0.0, 0.0, -1.0], (len(xy), 1))
        locs, idx, _ = board.ray.intersects_location(origins, dirs, multiple_hits=True)
        z = np.full(len(xy), np.nan)
        for i in range(len(xy)):
            hits = locs[idx == i]
            if len(hits):
                z[i] = hits[:, 2].max()
        return z

    cx = (np.arange(nx) + 0.5) * pitch - nx * pitch / 2
    cy = (np.arange(ny) + 0.5) * pitch - ny * pitch / 2
    cells = np.array([(x, y) for x in cx for y in cy])
    open_cells = int(np.isnan(first_hit_z(cells)).sum())
    # web midpoints: on every interior grid line, halfway between two nodes
    wx = np.arange(1, nx) * pitch - nx * pitch / 2
    wy = np.arange(1, ny) * pitch - ny * pitch / 2
    webs = np.array([(x, y) for x in wx for y in cy] + [(x, y) for y in wy for x in cx])
    web_z = first_hit_z(webs)
    solid_webs = int(np.sum(np.abs(web_z - t) < 0.05))
    if open_cells != nx * ny:
        fail(f"{label}: only {open_cells}/{nx * ny} cells open at {pitch} mm pitch")
    if solid_webs != len(webs):
        fail(f"{label}: only {solid_webs}/{len(webs)} webs are full-thickness at {pitch} mm pitch")
    if open_cells == nx * ny and solid_webs == len(webs):
        print(f"[OK] {label} {pitch:g} mm pitch: {open_cells} cells open, {solid_webs} webs full {t} mm")


check_grid(tile, nx, ny, P["tile_part"])

# 5. parametric generator cross-check ---------------------------------------
summary = {"parts": {k: {"size_mm": m.extents.round(3).tolist(),
                         "volume_cm3": round(m.volume / 1000, 3)} for k, m in meshes.items()}}
if P.get("compare_generator"):
    gen_dir = OUT / "gen"
    gen_dir.mkdir(exist_ok=True)
    lines = ["// generated by model.py -- do not edit",
             "include <../../upstream/generator/openGrid.scad>"]
    for k, v in P["generator_overrides"].items():
        lines.append(scad_kv(k, v))
    wrapper = gen_dir / "_generator_6x6_full.scad"
    wrapper.write_text("\n".join(lines) + "\n", encoding="ascii")
    gstl = gen_dir / "generator_6x6_full.stl"
    res = OpenSCADRunner(timeout=600).render_stl(wrapper, gstl)
    if not res.success:
        fail(f"generator render failed: {res.errors[:3]}")
    else:
        g = trimesh.load(gstl, force="mesh")
        lo, hi = g.bounds
        g.apply_translation([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]])
        a = trimesh.boolean.difference([tile, g], engine="manifold").volume
        b = trimesh.boolean.difference([g, tile], engine="manifold").volume
        pct = 100 * (a + b) / tile.volume
        summary["generator_symdiff_pct"] = round(pct, 4)
        msg = (f"generator vs official: symmetric difference {a + b:.1f} mm3 "
               f"({pct:.3f}% of {tile.volume:.0f} mm3)")
        if pct > P["generator_max_symdiff_pct"]:
            fail(msg)
        else:
            print(f"[OK] {msg}")

# 6. other board sizes from the pinned generator (the official way to get non-6x6 sizes) ----
# Bed fit here uses the true plate edge minus bed_edge_min_mm: skirt is 0 and auto brim adds
# none on these boards, and the board's long side goes along X, clear of the front-left
# exclusion zone (0..18 x 0..28).
for gb in P.get("generated_boards", []):
    gen_dir = OUT / "gen"
    gen_dir.mkdir(exist_ok=True)
    lines = ["// generated by model.py -- do not edit",
             "include <../../upstream/generator/openGrid.scad>"]
    for k, v in gb["overrides"].items():
        lines.append(scad_kv(k, v))
    wrapper = gen_dir / f"_{gb['out']}.scad"
    wrapper.write_text("\n".join(lines) + "\n", encoding="ascii")
    stl = OUT / f"{gb['out']}.stl"
    res = OpenSCADRunner(timeout=900).render_stl(wrapper, stl)
    if not res.success:
        fail(f"{gb['out']}: generator render failed: {res.errors[:3]}")
        continue
    g = trimesh.load(stl, force="mesh")
    lo, hi = g.bounds
    g.apply_translation([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]])
    g.export(stl)
    gx, gy = gb["overrides"]["Board_Width"], gb["overrides"]["Board_Height"]
    want = np.array([gx * pitch, gy * pitch, t])
    err = np.abs(g.extents - want)
    if err.max() > P["dim_tol_mm"]:
        fail(f"{gb['out']}: {g.extents.round(3)} != {want}")
    if not (g.is_watertight and g.body_count == 1):
        fail(f"{gb['out']}: not one watertight body")
    edge = P["bed_edge_min_mm"]
    if g.extents[0] > bed[0] - 2 * edge or g.extents[1] > bed[1] - 2 * edge:
        fail(f"{gb['out']}: {g.extents.round(2)} does not fit the plate with {edge} mm edge")
    check_grid(g, gx, gy, gb["out"])
    summary["parts"][gb["out"]] = {"size_mm": g.extents.round(3).tolist(),
                                   "volume_cm3": round(g.volume / 1000, 3),
                                   "generator_overrides": gb["overrides"]}
    print(f"[OK] {gb['out']:34s} {g.extents[0]:7.2f} x {g.extents[1]:7.2f} x {g.extents[2]:5.2f} mm  "
          f"V {g.volume / 1000:6.2f} cm3  <- generator")

(OUT / "opengrid_checks.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
if failures:
    print(f"[X] {len(failures)} check(s) failed")
    sys.exit(1)
print("[OK] all openGrid checks passed")
