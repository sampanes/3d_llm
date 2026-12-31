"""Relief field -> watertight solid, plus the manifold3d <-> trimesh helpers that needs.

Input is what `ornament.Relief.field()` and `trace_relief.field()` return: signed inside distance D
and height H on a (u, v) grid.  Output is a manifold3d Manifold with its base at w = 0."""
import manifold3d as m3
import numpy as np
import trimesh
from skimage import measure


def from_mesh(v, f):
    """Manifold from vertex and triangle arrays; raises if they do not close."""
    mesh = m3.Mesh(np.asarray(v, np.float32), np.asarray(f, np.uint32))
    mesh.merge()
    r = m3.Manifold(mesh)
    if r.status() != m3.Error.NoError:
        raise RuntimeError(f"mesh is not manifold: {r.status()}")
    return r


def to_tri(man):
    k = man.to_mesh()
    return trimesh.Trimesh(np.asarray(k.vert_properties)[:, :3], np.asarray(k.tri_verts), process=False)


def solid(man):
    """Collapse sliver edges until the mesh survives the float32 STL round trip."""
    for tol in (0.0, 0.003, 0.006, 0.01, 0.015, 0.02, 0.03):
        c = man if tol == 0 else man.simplify(tol)
        t = to_tri(c)
        r = trimesh.Trimesh(np.asarray(t.triangles, np.float32).reshape(-1, 3), np.arange(len(t.faces) * 3).reshape(-1, 3))
        r.merge_vertices()
        if r.is_watertight and len(r.faces) == len(t.faces):
            return c
    raise RuntimeError(f"no watertight export, bounds {man.bounding_box()}")


def field_solid(u, v, D, H, step=0.2, wmap=None, min_volume=0.35):
    """Mesh a relief field on a grid of `step` mm.  wmap(vertices) bends it, e.g. round a cup; crumbs under min_volume mm3 are dropped."""
    st, dz = step, 0.1
    nz = int(H.max() / dz) + 3
    zs = np.arange(-1, nz) * dz
    F = np.minimum(D[..., None], H[..., None] - zs[None, None, :]).astype(np.float32)
    F[..., 0] = -1e4
    F = np.pad(F, ((1, 1), (1, 1), (0, 0)), constant_values=-1.0)
    vv, ff, _, _ = measure.marching_cubes(F, 0.0, spacing=(st, st, dz))
    vv += (u[0] - st, v[0] - st, -dz)
    vv[:, 2] = np.where(np.abs(vv[:, 2]) < 5e-3, 0.0, vv[:, 2])
    if wmap is not None:
        vv = wmap(vv)
    man = from_mesh(vv, ff[:, ::-1])
    if man.volume() < 0:
        man = from_mesh(vv, ff)
    man = man.simplify(0.012)
    keep = [c for c in man.decompose() if c.volume() > min_volume]
    if not keep:
        raise ValueError("relief is empty: nothing larger than min_volume")
    return m3.Manifold.batch_boolean(keep, m3.OpType.Add)


def relief_solid(rel, clip, bounds, step=0.2, wmap=None, hmax=None):
    """Solid of a drawn `ornament.Relief`, cut to `clip`."""
    return field_solid(*rel.field(bounds, step, clip, hmax), step, wmap)
