// Parametric BOSL2 spur-gear pair on a bearing plate.
//
// Purpose:
//   Reference for exact gear-axis placement, separately selectable printables,
//   qualified hardware fits, and backend-safe boolean cuts.
//
// Print orientation:
//   plate  - bottom face on the bed, z=0
//   gear_1 - one flat face on the bed, z=0
//   gear_2 - one flat face on the bed, z=0
//
// `assembly` is a LOOK-only pose. Export plate/gear_1/gear_2 separately and
// validate motion with a model-local assembly.py (docs/mechanisms.md).

include <BOSL2/std.scad>
include <BOSL2/gears.scad>

// [Output]
part = "plate";  // [plate,gear_1,gear_2,assembly]

// [Gear geometry]
gear_module_mm = 2.0;
gear_1_teeth = 18;
gear_2_teeth = 30;
pressure_angle_deg = 20;
profile_shift_1 = 0.0;
profile_shift_2 = 0.0;
gear_thickness_mm = 8.0;
gear_bore_d_mm = 8.3;  // Calibrate against the actual shaft with a coupon.

// BOSL2 narrows each gear's teeth by its `backlash` value. The two values add
// across the mesh. 0.125 + 0.125 = 0.25 mm total, a PLA case-study STARTING
// POINT only; print a mesh coupon and tune this for the target process.
backlash_each_mm = 0.125;

// [Plate and hardware]
plate_thickness_mm = 8.0;
plate_margin_mm = 8.0;
plate_corner_radius_mm = 4.0;
assembly_axial_gap_mm = 1.0;

// Empirical PLA/0.4-nozzle case-study values, not universal fits.
bearing_608_seat_d_mm = 21.9;
bearing_608_relief_d_mm = 22.4;
bearing_grip_depth_mm = 5.0;
mount_pin_hole_d_mm = 4.1;
mount_hole_edge_inset_mm = 6.0;

// [Render quality and boolean backend]
render_backend = "manifold";  // [manifold,legacy]
boolean_epsilon_mm = render_backend == "manifold" ? 0.01 : 0.05;
$fn = 96;
$gear_steps = 20;

// Exact derived geometry. Do not replace gear_centre_mm with a hand-nudged
// spacing. The same module, teeth, pressure angle, and profile shifts appear
// in both gear_dist() and spur_gear(). Tooth thinning supplies backlash here,
// so gear_dist() deliberately receives backlash=0 to avoid double-counting.
gear_centre_mm = gear_dist(
    mod = gear_module_mm,
    teeth1 = gear_1_teeth,
    teeth2 = gear_2_teeth,
    profile_shift1 = profile_shift_1,
    profile_shift2 = profile_shift_2,
    pressure_angle = pressure_angle_deg,
    backlash = 0
);

gear_1_outer_r_mm = outer_radius(
    mod = gear_module_mm,
    teeth = gear_1_teeth,
    profile_shift = profile_shift_1,
    pressure_angle = pressure_angle_deg
);
gear_2_outer_r_mm = outer_radius(
    mod = gear_module_mm,
    teeth = gear_2_teeth,
    profile_shift = profile_shift_2,
    pressure_angle = pressure_angle_deg
);

largest_gear_r_mm = max(gear_1_outer_r_mm, gear_2_outer_r_mm);
plate_width_mm = gear_centre_mm + 2 * largest_gear_r_mm + 2 * plate_margin_mm;
plate_depth_mm = 2 * largest_gear_r_mm + 2 * plate_margin_mm;
gear_1_x_mm = -gear_centre_mm / 2;
gear_2_x_mm = gear_centre_mm / 2;

gear_1_spin_deg = -90;
gear_2_spin_deg = 90 - 180 / gear_2_teeth;

assert(
    part == "plate" || part == "gear_1" || part == "gear_2" || part == "assembly",
    "part must be plate, gear_1, gear_2, or assembly"
);
assert(gear_module_mm > 0, "gear_module_mm must be positive");
assert(gear_1_teeth >= 6 && gear_2_teeth >= 6, "gears need at least 6 teeth");
assert(backlash_each_mm >= 0, "backlash_each_mm must be nonnegative");
assert(
    bearing_grip_depth_mm > 0 && bearing_grip_depth_mm <= plate_thickness_mm,
    "bearing grip depth must fit inside the plate"
);
assert(
    plate_corner_radius_mm >= 0 && 2 * plate_corner_radius_mm < min(plate_width_mm, plate_depth_mm),
    "plate corner radius is too large"
);

if (
    min(gear_1_teeth, gear_2_teeth) < 17 &&
    pressure_angle_deg <= 20 &&
    min(profile_shift_1, profile_shift_2) <= 0
) {
    echo("WARNING: small 20-degree unshifted pinion may undercut; validate profile shift or pressure angle");
}

echo(str("gear centre distance = ", gear_centre_mm, " mm"));
echo(str("modeled total tooth backlash = ", 2 * backlash_each_mm, " mm (calibrate)"));


module rounded_plate_blank() {
    linear_extrude(height = plate_thickness_mm)
        offset(r = plate_corner_radius_mm)
            square(
                [
                    plate_width_mm - 2 * plate_corner_radius_mm,
                    plate_depth_mm - 2 * plate_corner_radius_mm
                ],
                center = true
            );
}


module bearing_seat_cutter(x_mm) {
    // The lower plate thickness is relieved; only the top grip_depth uses the
    // tighter empirical seat. Cutters overlap by epsilon and cross both faces.
    translate([x_mm, 0, -boolean_epsilon_mm])
        cylinder(
            d = bearing_608_relief_d_mm,
            h = plate_thickness_mm - bearing_grip_depth_mm + 2 * boolean_epsilon_mm
        );

    translate([
        x_mm,
        0,
        plate_thickness_mm - bearing_grip_depth_mm - boolean_epsilon_mm
    ])
        cylinder(
            d = bearing_608_seat_d_mm,
            h = bearing_grip_depth_mm + 2 * boolean_epsilon_mm
        );
}


module mount_pin_cutters() {
    for (
        x = [
            -plate_width_mm / 2 + mount_hole_edge_inset_mm,
            plate_width_mm / 2 - mount_hole_edge_inset_mm
        ],
        y = [
            -plate_depth_mm / 2 + mount_hole_edge_inset_mm,
            plate_depth_mm / 2 - mount_hole_edge_inset_mm
        ]
    ) {
        translate([x, y, -boolean_epsilon_mm])
            cylinder(
                d = mount_pin_hole_d_mm,
                h = plate_thickness_mm + 2 * boolean_epsilon_mm
            );
    }
}


module plate_part() {
    difference() {
        rounded_plate_blank();
        bearing_seat_cutter(gear_1_x_mm);
        bearing_seat_cutter(gear_2_x_mm);
        mount_pin_cutters();
    }
}


module gear_1_part() {
    spur_gear(
        mod = gear_module_mm,
        teeth = gear_1_teeth,
        thickness = gear_thickness_mm,
        pressure_angle = pressure_angle_deg,
        profile_shift = profile_shift_1,
        backlash = backlash_each_mm,
        shaft_diam = gear_bore_d_mm,
        gear_spin = gear_1_spin_deg,
        anchor = BOTTOM
    );
}


module gear_2_part() {
    spur_gear(
        mod = gear_module_mm,
        teeth = gear_2_teeth,
        thickness = gear_thickness_mm,
        pressure_angle = pressure_angle_deg,
        profile_shift = profile_shift_2,
        backlash = backlash_each_mm,
        shaft_diam = gear_bore_d_mm,
        gear_spin = gear_2_spin_deg,
        anchor = BOTTOM
    );
}


module assembly_preview() {
    color("gainsboro") plate_part();

    color("orange")
        translate([gear_1_x_mm, 0, plate_thickness_mm + assembly_axial_gap_mm])
            gear_1_part();

    color("steelblue")
        translate([gear_2_x_mm, 0, plate_thickness_mm + assembly_axial_gap_mm])
            gear_2_part();
}


if (part == "plate") {
    plate_part();
} else if (part == "gear_1") {
    gear_1_part();
} else if (part == "gear_2") {
    gear_2_part();
} else {
    assembly_preview();
}
