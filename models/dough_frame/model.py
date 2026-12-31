"""Open frame that sets the size and thickness of a cookie dough slab."""
import json
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
P = json.loads((HERE / "params.json").read_text())


def build():
    ox = P["opening_x"] + 2 * P["end_rail"]
    oy = P["opening_y"] + 2 * P["rail"]
    h = P["height"]
    body = (cq.Workplane("XY").rect(ox, oy).extrude(h)
            .edges("|Z").fillet(P["outer_corner_r"]))
    hole = cq.Workplane("XY").rect(P["opening_x"], P["opening_y"]).extrude(h)
    frame = body.cut(hole)
    bb = frame.val().BoundingBox()
    assert abs(bb.xlen - ox) < 0.01 and abs(bb.ylen - oy) < 0.01
    assert abs(bb.zlen - h) < 0.01 and abs(bb.zmin) < 0.01
    return frame


if __name__ == "__main__":
    out = HERE / "output"
    out.mkdir(exist_ok=True)
    cq.exporters.export(build(), str(out / "dough_frame.stl"))
    print("[OK] dough_frame.stl written")
