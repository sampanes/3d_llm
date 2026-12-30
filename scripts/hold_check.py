"""Does an assembly STAY together?  Push every part a little in six directions; another part has to stop it.

`assembly_check` finds parts that collide.  This finds the opposite: parts that nothing holds, so that they fall
out, slide off or need glue.  Friction does not count.  Parts are manifold3d solids in their assembled places::

    from scripts.hold_check import held, load_parts

    parts = load_parts({"base": "output/base.stl", "lid": "output/lid.stl"})
    for r in held(parts, fixed=["base"], allowed={("lid", "up"): "lifts off on purpose"}):
        print(r)            # [OK] lid: held all round (up: lifts off on purpose)

It is a test of single parts, each against all the others at rest, along the axes.  It does not find a part that
leaves at a slant or by turning, nor two parts that fall off together; and a spring clip counts as free, so list it in
`allowed`.  Play larger than `play_mm` also shows up as free."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Mapping

DIRECTIONS = {"left": (-1, 0, 0), "right": (1, 0, 0), "front": (0, -1, 0), "back": (0, 1, 0), "up": (0, 0, 1), "down": (0, 0, -1)}


@dataclass
class HoldResult:
    name: str
    free: list[str] = field(default_factory=list)             # directions nothing stops
    allowed: dict[str, str] = field(default_factory=dict)      # free too, but on purpose: direction -> reason

    @property
    def ok(self) -> bool:
        return not self.free

    def __str__(self) -> str:
        text = f"FREE to move {', '.join(self.free)}" if self.free else "held all round"
        note = "; ".join(f"{d}: {why}" for d, why in self.allowed.items())
        return f"[{'OK' if self.ok else 'X'}] {self.name}: {text}" + (f" ({note})" if note else "")


def load_parts(paths: Mapping[str, str]) -> dict:
    """Mesh files (STL, PLY, ...) in assembled position -> manifold3d solids."""
    import manifold3d as m3
    import numpy as np
    import trimesh

    out = {}
    for name, path in paths.items():
        mesh = trimesh.load(path, force="mesh")
        mesh.merge_vertices()
        solid = m3.Manifold(m3.Mesh(np.asarray(mesh.vertices, np.float32), np.asarray(mesh.faces, np.uint32)))
        if solid.is_empty():
            raise ValueError(f"{name}: {path} is not a closed solid")
        out[name] = solid
    return out


def held(parts: Mapping[str, object], fixed: Iterable[str] = (), allowed: Mapping[tuple[str, str], str] | None = None,
         play_mm: float = 1.0, touch_mm3: float = 0.3, floor_z: float | None = 0.0) -> list[HoldResult]:
    """One result per part that is not in `fixed`.

    A direction is stopped when the part, moved `play_mm` that way, overlaps another one by more than `touch_mm3`, or
    dips below `floor_z` (the table; None = no table)."""
    allowed, fixed, results = allowed or {}, set(fixed), []
    unknown = (fixed | {n for n, _ in allowed}) - set(parts)
    if unknown:
        raise ValueError(f"no such part: {', '.join(sorted(unknown))}")
    for name, part in parts.items():
        if name in fixed:
            continue
        r = HoldResult(name)
        for d, v in DIRECTIONS.items():
            moved = part.translate(tuple(play_mm * q for q in v))
            if d == "down" and floor_z is not None and moved.bounding_box()[2] < floor_z:
                continue
            if any((moved ^ other).volume() > touch_mm3 for n, other in parts.items() if n != name):
                continue
            if (name, d) in allowed:
                r.allowed[d] = allowed[name, d]
            else:
                r.free.append(d)
        results.append(r)
    return results
