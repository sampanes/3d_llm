"""Build a 5x6 openGrid Full tile and a wall mount with a wider screw seat."""

import hashlib
import json
import os
from pathlib import Path
import sys

import cadquery as cq
import numpy as np
import trimesh


MODEL = Path(__file__).resolve().parent
PROJECT = Path(os.environ.get("OPEN_GRID_PROJECT", MODEL.parent.parent))
sys.path.insert(0, str(PROJECT))
from scripts.openscad_runner import OpenSCADRunner

UPSTREAM = PROJECT / "models" / "opengrid_tile" / "upstream"
OUT = MODEL / "output"
P = json.loads((MODEL / "params.json").read_text(encoding="utf-8"))


def build_board():
    nx, ny = P["board_cells_x"], P["board_cells_y"]
    source = UPSTREAM / "generator" / "openGrid.scad"
    wrapper = OUT / "generate_tile.scad"
    wrapper.write_text(
        f"include <{source.as_posix()}>\n"
        'Full_or_Lite = "Full";\n'
        f"Board_Width = {nx};\nBoard_Height = {ny};\n"
        'Screw_Mounting = "None";\nChamfers = "Corners";\nConnector_Holes = true;\n',
        encoding="utf-8",
    )
    stl = OUT / "opengrid_5x6_full.stl"
    result = OpenSCADRunner(timeout=180).render_stl(wrapper, stl)
    if not result.success:
        raise RuntimeError(f"openGrid generator failed: {result.errors}")

    board = trimesh.load_mesh(stl)
    low, high = board.bounds
    board.apply_translation((-((low[0] + high[0]) / 2), -((low[1] + high[1]) / 2), -low[2]))
    pitch = P["pitch_mm"]
    thick = P["thickness_mm"]
    if not np.allclose(board.extents, (nx * pitch, ny * pitch, thick), atol=0.02):
        raise RuntimeError(f"Unexpected grid dimensions: {board.extents}")
    if not (board.is_volume and board.body_count == 1):
        raise RuntimeError("Tile must be one closed volume")
    cell_x = (np.arange(nx) - (nx - 1) / 2) * pitch
    cell_y = (np.arange(ny) - (ny - 1) / 2) * pitch
    cells = [(x, y) for x in cell_x for y in cell_y]
    webs = [(x + pitch / 2, y) for x in cell_x[:-1] for y in cell_y]
    webs += [(x, y + pitch / 2) for x in cell_x for y in cell_y[:-1]]
    origins = [(x, y, thick + 1) for x, y in cells + webs]
    locations, indices, _ = board.ray.intersects_location(origins, [(0, 0, -1)] * len(origins))
    first_hits = {index for index, xyz in zip(indices, locations) if abs(xyz[2] - thick) < 0.02}
    if any(indices < len(cells)) or first_hits != set(range(len(cells), len(origins))):
        raise RuntimeError("Grid cell or web probe failed")
    board.export(stl)
    print(f"Validated {len(cells)} open cells and {len(webs)} full-thickness webs")


def build_mount():
    step = UPSTREAM / P["mount_source"]
    record = json.loads((UPSTREAM / "SOURCES.json").read_text(encoding="utf-8"))[step.name]
    if hashlib.sha256(step.read_bytes()).hexdigest() != record["sha256"]:
        raise RuntimeError("The source wall-mount STEP does not match its recorded hash")
    original = cq.importers.importStep(str(step)).solids().val()

    bore_radius = P["mount_shank_diameter_mm"] / 2
    seat_radius = P["mount_countersink_diameter_mm"] / 2
    top_z = P["mount_seat_top_z_mm"]
    cone_height = seat_radius - bore_radius
    cone_start = top_z - cone_height
    if cone_start <= 0:
        raise ValueError("The countersink must leave some straight bore")
    epsilon = 0.05
    shank = cq.Solid.makeCylinder(bore_radius, cone_start + epsilon, (0, 0, -epsilon))
    cone = cq.Solid.makeCone(bore_radius, seat_radius + epsilon, cone_height + epsilon, (0, 0, cone_start))
    mount = original.cut(shank, cone).clean()
    if not mount.isValid() or len(mount.Solids()) != 1 or mount.Volume() >= original.Volume():
        raise RuntimeError("Widened wall mount must be one valid solid with material removed")
    removed = original.cut(mount)
    envelope = removed.BoundingBox()
    if max(envelope.xlen, envelope.ylen) > 2 * (seat_radius + epsilon) + 0.001 or envelope.zmax > top_z + epsilon + 0.001:
        raise RuntimeError("The screw-seat cut extends outside the central mounting pad")
    print(f"Screw seat: {2*bore_radius:.2f} mm bore, {2*seat_radius:.2f} mm at 90 degrees, {cone_start:.2f} mm land")
    cq.exporters.export(
        mount, str(OUT / "snap_wall_mount_wide_4p6.stl"), tolerance=0.015, angularTolerance=0.08
    )


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    build_board()
    build_mount()