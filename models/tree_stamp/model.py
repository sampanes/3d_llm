"""Stamp that plugs into the tree cutter and stops at a fixed depth."""
import json
from pathlib import Path

import trimesh
from shapely import affinity
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
P = json.loads((HERE / "params.json").read_text())


def section(mesh, z):
    path, tf = mesh.section([0, 0, 1], [0, 0, z]).to_2D()
    return [affinity.translate(q, tf[0, 3], tf[1, 3]) for q in path.polygons_full]


def prism(shape, z0, z1):
    parts = []
    for q in getattr(shape, "geoms", [shape]):
        m = trimesh.creation.extrude_polygon(q, z1 - z0)
        m.apply_translation([0, 0, z0])
        parts.append(m)
    return parts


def sharpen(cutter, hole):
    """Rebuild the cutter with the blade tapered from the outside only."""
    zmax = cutter.extents[2]
    flange = Polygon(max(section(cutter, 1), key=lambda q: q.area).exterior)
    blade = Polygon(max(section(cutter, 5), key=lambda q: q.area).exterior)
    full = 1.5
    z0 = zmax - P["edge_flat"] - P["edge_taper"]
    n = round(P["edge_taper"] / 0.2)
    solids = prism(flange, 0, 3.0)
    solids += prism(blade, 0, z0)
    for k in range(1, n + 1):  # nested walls, one step per print layer
        t = full + (P["edge_t"] - full) * k / n
        top = zmax if k == n else z0 + 0.2 * k
        solids += prism(hole.buffer(t).simplify(0.005).intersection(blade), 0, top)
    body = trimesh.boolean.union(solids, engine="manifold")
    # cut the opening once, so the inner wall is a single clean surface
    return trimesh.boolean.difference([body] + prism(hole, -1, zmax + 1),
                                      engine="manifold")


def build():
    src_path = HERE / "vendor" / "tree_v1.stl"
    if not src_path.exists():
        raise SystemExit(f"[X] missing {src_path.name}: see spec.md for the download")
    src = trimesh.load(src_path)
    cutter, stamp = sorted(src.split(), key=lambda b: -b.extents[2])
    hole = Polygon(max(section(cutter, 1), key=lambda q: q.area).interiors[0])
    flange = Polygon(max(section(cutter, 1), key=lambda q: q.area).exterior)
    lines = unary_union(section(stamp, 5))
    cutter = sharpen(cutter, hole)
    plug = hole.buffer(-P["clearance"])
    lead = hole.buffer(-P["clearance"] - P["lead_in"])
    cx, cy = hole.envelope.centroid.coords[0]
    w, h = P["ear_span"] / 2 - 5, P["ear_w"] / 2 - 5
    ears = box(cx - w, cy - h, cx + w, cy + h).buffer(5)
    top = P["plug"]
    step = top - P["lead_in_h"]
    eps = 0.05  # overlap so the solids fuse
    solids = (prism(unary_union([flange, ears]), -P["lip"], 0)
              + prism(plug, -eps, step) + prism(lead, step - eps, top)
              + prism(lines, top - eps, top + P["line_h"]))
    out = trimesh.boolean.union(solids, engine="manifold")

    assert lead.contains(lines), "stamp lines overhang the plug"
    assert abs(cutter.bounds[0, 2]) < 1e-6
    tip = cutter.extents[2] - (top + P["line_h"])
    assert abs(P["dough"] - tip - P["press_depth"]) < 1e-6
    # every level of the cutter must clear the plug along the whole insertion
    for z in (0.2, 1, 2, 2.9, 4, 5, 6, 9):
        walls = unary_union(section(cutter, z))
        assert walls.distance(plug) > P["clearance"] - 0.02, z
    clash = trimesh.boolean.intersection([out, cutter], engine="manifold")
    assert clash.is_empty or abs(clash.volume) < 0.01
    return cutter, out


def knockout(cutter):
    """Edge-only pusher: enters from the wide side, stops just past the blade."""
    ring = max(section(cutter, 1), key=lambda q: q.area)
    hole, flange = Polygon(ring.interiors[0]), Polygon(ring.exterior)
    outer = hole.buffer(-P["ko_clearance"])
    inner = outer.buffer(-P["ko_wall"])
    cx, cy = hole.envelope.centroid.coords[0]
    w, h = P["ear_span"] / 2 - 5, P["ear_w"] / 2 - 5
    ears = box(cx - w, cy - h, cx + w, cy + h).buffer(5)
    lip = P["ko_lip"]
    body = trimesh.boolean.union(
        prism(unary_union([flange, ears]), -lip, 0)
        + prism(outer, -0.05, P["ko_travel"]), engine="manifold")
    out = trimesh.boolean.difference(
        [body] + prism(inner, -lip - 1, P["ko_travel"] + 1), engine="manifold")
    assert P["ko_travel"] > cutter.extents[2]
    clash = trimesh.boolean.intersection([out, cutter], engine="manifold")
    assert clash.is_empty or abs(clash.volume) < 0.01
    assert out.body_count == 1
    out.apply_translation([0, 0, lip])
    return out


if __name__ == "__main__":
    out = HERE / "output"
    out.mkdir(exist_ok=True)
    cutter, stamp = build()
    pusher = knockout(cutter)
    stamp.apply_translation([0, 0, P["lip"]])
    for name, m in (("tree_cutter", cutter), ("tree_stamp", stamp),
                    ("tree_knockout", pusher)):
        c = m.bounds.mean(axis=0)
        m.apply_translation([-c[0], -c[1], 0])
        m.export(out / f"{name}.stl")
    print("[OK] fit and depth checks passed")
