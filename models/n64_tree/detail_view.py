"""Close-ups for the shelf changes (2026-12-02): the hold-down nut pocket in the gear's back spoke,
and the USB-A parking tab on a connector with a stand-in plug (shell + overmold) parked in it.
Writes output/n64_tree_details.png.

Run: .venv\Scripts\python.exe models\n64_tree\detail_view.py
"""
import sys
from pathlib import Path

import numpy as np
import pyvista as pv
import trimesh

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arrange as A  # noqa: E402
import model as Mo  # noqa: E402

pv.OFF_SCREEN = True
stand = trimesh.load(Mo.OUT / "stand.stl")
plug = trimesh.load(Mo.OUT / "tree_plug.stl")
_, pk = A._usb_dims()
yc, zc = (pk[2] + pk[3]) / 2, (pk[4] + pk[5]) / 2
shell = A._box((pk[0] + 0.3, pk[0] + 12.3, pk[2] + 0.15, pk[3] - 0.15, pk[4] + 0.15, pk[5] - 0.15))
over = A._box((pk[1] - 1.0, pk[1] - 1.0 + 30.0, yc - 4.5, yc + 4.5, zc - 8.0, zc + 8.0))
cable = trimesh.creation.cylinder(radius=2.25, height=25, sections=24)
cable.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, (0, 1, 0)))
cable.apply_translation([pk[1] - 1.0 + 30.0 + 12.5, yc, zc])

pl = pv.Plotter(shape=(1, 3), window_size=(2100, 700), off_screen=True)
xy = Mo.nut_xy()
pl.subplot(0, 0); pl.set_background("white")
pl.add_mesh(pv.wrap(stand), color="#96D8AF")
c = np.array([xy[0], xy[1], 4.0])
pl.camera_position = [tuple(c + np.array([0.0, 0.9, 1.0]) * 120), tuple(c), (0, 0, 1)]
pl.add_text("hold-down nut pocket, back spoke\n(M4 nut drops in from the top)", font_size=11, color="black")
pl.subplot(0, 1); pl.set_background("white")
pl.add_mesh(pv.wrap(stand), color="#96D8AF")
pl.camera_position = [tuple(c + np.array([0.0, 0.3, -1.0]) * 140), tuple(c), (0, 1, 0)]
pl.add_text("from below: bolt hole", font_size=11, color="black")
pl.subplot(0, 2); pl.set_background("white")
pl.add_mesh(pv.wrap(plug), color="#E4BD68")
pl.add_mesh(pv.wrap(shell), color="#b0b0b0")
pl.add_mesh(pv.wrap(over), color="#303030")
pl.add_mesh(pv.wrap(cable), color="#303030")
pc = plug.bounds.mean(0)
pl.camera_position = [tuple(pc + np.array([0.55, 0.9, 0.6]) * 170), tuple(pc), (0, 1, 0)]
pl.add_text("connector: USB-A end parked on top\n(after winding the cable)", font_size=11, color="black")
pl.screenshot(str(Mo.OUT / "n64_tree_details.png"))
print("[OK] wrote", Mo.OUT / "n64_tree_details.png")
