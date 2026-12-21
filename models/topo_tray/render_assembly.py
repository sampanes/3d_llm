"""Colour render of the assembled tray (shell + insert in place) to output/assembly_view.png."""
import json
from pathlib import Path

import pyvista as pv
import trimesh

HERE = Path(__file__).resolve().parent
OUT = HERE / "output"
P = json.loads((HERE / "params.json").read_text())
PARTS = {"shell_left": "#202020", "shell_right": "#262626", "insert_A_gold": "#d9b45a",
         "insert_B_gold": "#cfa94f", "insert_A_brown": "#5a3a1e", "insert_B_brown": "#5a3a1e"}


def main():
    meshes = {}
    for k in PARTS:
        m = trimesh.load(OUT / f"{k}.stl")
        if k.startswith("insert"):
            m.apply_translation((0, 0, P["floor_mm"]))
        meshes[k] = pv.wrap(m)
    pl = pv.Plotter(off_screen=True, shape=(2, 1), window_size=(1800, 2200), border=False)
    pl.set_background("#c8c8c8")
    pl.subplot(0, 0)
    for k, c in PARTS.items():
        pl.add_mesh(meshes[k], color=c, smooth_shading=False)
    pl.add_text("top", font_size=10)
    pl.view_xy()
    pl.enable_parallel_projection()
    pl.camera.parallel_scale = 108
    pl.subplot(1, 0)
    for k, c in PARTS.items():
        pl.add_mesh(meshes[k], color=c, smooth_shading=False)
    pl.add_text("iso", font_size=10)
    pl.camera_position = [(-60, -260, 170), (20, 0, 0), (0, 0, 1)]
    pl.screenshot(str(OUT / "assembly_view.png"))
    print(OUT / "assembly_view.png")


if __name__ == "__main__":
    main()
