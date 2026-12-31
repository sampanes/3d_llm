"""Render the assembled gear corner (world pose at angle 0) to output/assembly_view.png."""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pyvista as pv
import trimesh

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("asm", HERE / "assembly.py")
asm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(asm)

COLORS = {"plate": "#c9c9c9", "bevel_v": "#e0a030", "bevel_h": "#4a90d9", "gantry": "#7cc47c",
          "cap": "#d05050", "crank": "#d05050"}
VIEWS = [("iso", (1.2, -1.0, 0.8)), ("front", (0, -1, 0.0001)), ("back iso", (-1.0, 1.2, 0.7)),
         ("top", (0.0001, 0, 1))]


def main(angle_deg=0.0):
    poses = asm.pose(np.radians(angle_deg))
    pl = pv.Plotter(off_screen=True, shape=(2, 2), window_size=(1600, 1200))
    for i, (name, d) in enumerate(VIEWS):
        pl.subplot(i // 2, i % 2)
        for k, path in asm.PARTS.items():
            m = trimesh.load(path)
            m.apply_transform(poses[k])
            pl.add_mesh(pv.wrap(m), color=COLORS[k], smooth_shading=False)
        pl.add_text(name, font_size=10)
        pl.camera_position = [tuple(70 * 6 * np.array(d) / np.linalg.norm(d) + [0, 0, 25]), (0, 0, 25),
                              (0, 0, 1) if name != "top" else (0, 1, 0)]
        pl.enable_parallel_projection()
        pl.camera.parallel_scale = 80
    out = HERE / "output" / "assembly_view.png"
    pl.screenshot(str(out))
    print(out)


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 0.0)
