"""Build a one-piece N64 hanger and matching hand-fit coupon in millimeters."""

import hashlib
import json
import os
from pathlib import Path

import cadquery as cq


MODEL_DIR = Path(__file__).resolve().parent
PROJECT_DIR = Path(os.environ.get("N64_OPENGRID_PROJECT", MODEL_DIR.parent.parent))
UPSTREAM = PROJECT_DIR / "models" / "opengrid_tile" / "upstream"
OUT = MODEL_DIR / "output"
P = json.loads((MODEL_DIR / "params.json").read_text(encoding="utf-8"))


def rounded_rectangle(plane, width, height, radius):
    rectangle = cq.Workplane(plane).rect(width, height).val()
    return rectangle.fillet2D(radius, rectangle.Vertices())


def spool_section(z, center_y, width, height, radius):
    plane = cq.Plane(origin=(0, center_y, z), xDir=(1, 0, 0), normal=(0, 0, 1))
    return rounded_rectangle(plane, width, height, radius)


def tongue_section(y, center_z, width, depth, radius):
    plane = cq.Plane(origin=(0, y, center_z), xDir=(1, 0, 0), normal=(0, 1, 0))
    return rounded_rectangle(plane, width, depth, radius)


def load_snap():
    path = UPSTREAM / P["snap_file"]
    sources = json.loads((UPSTREAM / "SOURCES.json").read_text(encoding="utf-8"))
    actual_hash = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual_hash != sources[path.name]["sha256"]:
        raise RuntimeError(f"Unexpected openGrid STEP digest for {path.name}")

    snap = cq.importers.importStep(str(path)).solids().val()
    board_thickness = P["board_thickness_mm"]
    if abs(snap.BoundingBox().zlen - board_thickness) > 0.001:
        raise RuntimeError("The imported snap does not match the Full board")
    # The STEP has its accessory face at +6.8 mm and its upper hook at +Y.
    return snap.translate((0, 0, -board_thickness))


def make_spool(snap):
    spool = P["spool"]
    center_y = spool["center_y_mm"]
    rear_start = P["neck_depth_mm"]
    rear_end = rear_start + spool["rear_flange_thickness_mm"]
    core_start = rear_end + spool["rear_flange_transition_mm"]
    core_end = core_start + spool["clear_winding_depth_mm"]
    front_face = core_end + spool["front_flange_thickness_mm"]

    front = max(snap.Faces(), key=lambda face: face.Center().z)
    snap_profile = front.outerWire()
    # Continue the snap outline into the holder with a 45-degree transition
    # toward the rear flange. The installed upper hook stays clear for insertion.
    neck_solid = cq.Solid.makeLoft(
        [
            snap_profile.translate((0, 0, -P["snap_overlap_mm"])),
            snap_profile,
            snap_profile.translate((0, -rear_start, rear_start)),
        ],
        ruled=True,
    )

    rear_profile = (
        spool["rear_flange_width_mm"],
        spool["rear_flange_height_mm"],
        spool["flange_radius_mm"],
    )
    core_profile = (
        spool["core_width_mm"],
        spool["core_height_mm"],
        spool["core_radius_mm"],
    )
    rear_to_core = cq.Solid.makeLoft(
        [
            spool_section(rear_start, center_y, *rear_profile),
            spool_section(rear_end, center_y, *rear_profile),
            spool_section(core_start, center_y, *core_profile),
            spool_section(core_end, center_y, *core_profile),
        ],
        ruled=True,
    )

    bevel = spool["front_flange_bevel_mm"]
    width = spool["front_flange_width_mm"]
    height = spool["front_flange_height_mm"]
    radius = spool["flange_radius_mm"]
    front_flange = cq.Solid.makeLoft(
        [
            spool_section(core_end, center_y, width, height, radius),
            spool_section(front_face - bevel, center_y, width, height, radius),
            spool_section(
                front_face, center_y, width - 2 * bevel, height - 2 * bevel, radius - bevel
            ),
        ],
        ruled=True,
    )
    notch_radius = spool["cord_notch_width_mm"] / 2
    notch_center_x = spool["cord_notch_tip_x_mm"] + notch_radius
    slot = (
        cq.Workplane("XY", origin=(notch_center_x, center_y, core_end))
        .moveTo(0, -notch_radius)
        .lineTo(width / 2, -notch_radius)
        .lineTo(width / 2, notch_radius)
        .lineTo(0, notch_radius)
        .threePointArc((-notch_radius, 0), (0, -notch_radius))
        .close()
        .extrude(front_face - core_end)
        .val()
    )
    return neck_solid.fuse(rear_to_core, front_flange.cut(slot)), front_face


def make_tongue(front_face):
    t = P["tongue"]
    center_z = front_face - t["depth_mm"] / 2
    return cq.Solid.makeLoft(
        [
            tongue_section(t["base_y_mm"], center_z, t["width_mm"], t["depth_mm"], t["radius_mm"]),
            tongue_section(t["taper_start_y_mm"], center_z, t["width_mm"], t["depth_mm"], t["radius_mm"]),
            tongue_section(t["end_y_mm"], center_z, t["tip_width_mm"], t["tip_depth_mm"], t["radius_mm"]),
        ],
        ruled=True,
    )


def print_pose(shape, part_name):
    if not shape.isValid() or len(shape.Solids()) != 1:
        raise RuntimeError(f"{part_name} must form one valid solid")

    flipped = shape.rotate((0, 0, 0), (1, 0, 0), 180)
    bounds = flipped.BoundingBox()
    return flipped.translate(
        (-(bounds.xmin + bounds.xmax) / 2, -(bounds.ymin + bounds.ymax) / 2, -bounds.zmin)
    )


def export_part(shape, name):
    posed = print_pose(shape, name)
    b = posed.BoundingBox()
    cq.exporters.export(
        posed, str(OUT / f"{name}.stl"), tolerance=0.025, angularTolerance=0.08
    )
    print(f"{name}: {b.xlen:.2f} x {b.ylen:.2f} x {b.zlen:.2f} mm")


def main():
    snap = load_snap()
    spool, front_face = make_spool(snap)
    tongue = make_tongue(front_face)
    holder = snap.fuse(spool, tongue).clean()

    y_min = P["coupon_start_y_mm"]
    spool_spec = P["spool"]
    width = spool_spec["front_flange_width_mm"]
    y_max = P["tongue"]["end_y_mm"]
    clip_z = front_face - P["tongue"]["depth_mm"]
    coupon_bounds = cq.Solid.makeBox(
        width + 2, y_max - y_min + 1, P["tongue"]["depth_mm"] + 1,
        cq.Vector(-width / 2 - 1, y_min, clip_z),
    )
    coupon = holder.intersect(coupon_bounds).clean()

    # Nothing added by this model may change the snap surfaces inside the board.
    board_zone = cq.Solid.makeBox(100, 100, P["board_thickness_mm"], cq.Vector(-50, -50, -P["board_thickness_mm"]))
    if holder.intersect(board_zone).cut(snap).Volume() > 0.001:
        raise RuntimeError("Holder adds material inside the openGrid board")

    OUT.mkdir(exist_ok=True)
    export_part(holder, "n64_opengrid_holder")
    export_part(coupon, "n64_slot_fit_coupon")


if __name__ == "__main__":
    main()