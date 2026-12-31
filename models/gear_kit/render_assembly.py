"""Colour render of the test set on an openGrid board hung on a wall -> output/assembly_view.png."""
import importlib.util
from pathlib import Path

import numpy as np
import pyvista as pv
import trimesh

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("asm", HERE / "assembly.py")
asm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(asm)

COL = {"board": "#d9b45a", "post_a": "#303030", "post_b": "#303030", "gear_big": "#2f6db5",
       "gear_small": "#d0782a", "cap_a": "#c83a3a", "cap_b": "#c83a3a"}
WALL = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)   # board z -> world -y


def main():
    poses = asm.pose(np.radians(20))
    meshes = {}
    for k, path in asm.PARTS.items():
        m = trimesh.load(path)
        m.apply_transform(WALL @ poses[k])
        meshes[k] = pv.wrap(m)
    pl = pv.Plotter(off_screen=True, shape=(1, 2), window_size=(2200, 1100), border=False)
    pl.set_background("#e8e6e1")
    for i, (name, cam) in enumerate([("front (on the wall)", [(28, -260, 10), (28, 0, 0), (0, 0, 1)]),
                                     ("side", [(-170, -150, 90), (28, -10, 0), (0, 0, 1)])]):
        pl.subplot(0, i)
        for k, mesh in meshes.items():
            pl.add_mesh(mesh, color=COL[k], smooth_shading=False)
        pl.add_text(name, font_size=11)
        pl.camera_position = cam
    out = HERE / "output" / "assembly_view.png"
    pl.screenshot(str(out))
    print(out)


if __name__ == "__main__":
    main()
