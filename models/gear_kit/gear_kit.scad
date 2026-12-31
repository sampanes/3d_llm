// Gear kit on openGrid, first test set (OpenSCAD + BOSL2). Parameters come from
// output/gen/params.scad (written by model.py). The wrapper sets PART, PIN_D, SLOP and LABEL.
//
// Post frame (also the world frame of one post): z = 0 is the snap back face (against the
// wall or table), z = SNAP_T is the board front face, +z points out of the board.
//   post        official openGrid Bare Snap + flange on the board face + shoulder + pin
//   gear        608 pressed in from the BACK face; a ledge on the FRONT face holds the outer
//               ring, so pulling a gear outward loads the bearing, which the cap holds
//   cap         screws onto the pin (2-start thread, about 2 turns) until its contact face
//               clamps the inner ring only against the post shoulder
// Print poses: post snap back face down; gear back face down (crank up); cap top face down.
include <BOSL2/std.scad>
include <BOSL2/gears.scad>
include <BOSL2/threading.scad>

$fn = 96;
$gear_steps = 20;
EPS = 0.01;

FL_TOP = SNAP_T + FLANGE_T;           // flange top
SH = FL_TOP + GEAR_GAP;               // shoulder top = bearing back face = gear back face
BRG_FRONT = SH + BRG_W;               // bearing front face = cap contact face
GEAR_FRONT = SH + GEAR_T;
PIN_TOP = BRG_FRONT + PIN_ABOVE;
THREAD_D = min(PIN_DS) - THREAD_UNDERSIZE;          // one thread for every post, so caps swap
TH_Z0 = BRG_FRONT + THREAD_START_GAP;              // external thread starts here
CAP_THREAD_L = PIN_ABOVE + 1.2;                    // cap bore depth: 1.2 past the pin tip
RELIEF_H = BRG_W - SEAT_GRIP;
SEP = MOD * (Z_BIG + Z_SMALL) / 2;
assert(abs(SEP - 2 * GRID) < 1e-6, "gear centres must be two openGrid cells apart");
assert(CAP_NECK_H > GEAR_T - BRG_W + 0.5, "cap knob must clear the gear front face");
SPIN_BIG = -90;
SPIN_SMALL = 90 - 180 / Z_SMALL;

echo(str("SH ", SH, "  BRG_FRONT ", BRG_FRONT, "  PIN_TOP ", PIN_TOP));

module thread_shape(l, internal, slop) {
    threaded_rod(d = THREAD_D, l = l, pitch = THREAD_PITCH, starts = THREAD_STARTS,
                 internal = internal, bevel = internal ? false : true, $slop = slop, $fn = 64, anchor = BOTTOM);
}

// ---------------------------------------------------------------- post
module flange() {
    hull() {
        translate([0, 0, SNAP_T - EPS])
            linear_extrude(FLANGE_T - FLANGE_CHAMFER + EPS) rect(FLANGE_W, rounding = FLANGE_R);
        translate([0, 0, FL_TOP - EPS])
            linear_extrude(EPS) rect(FLANGE_W - 2 * FLANGE_CHAMFER, rounding = FLANGE_R - FLANGE_CHAMFER);
    }
}

module post_part(pin_d, label) {
    difference() {
        union() {
            import("vendor/bare_snap.stl", convexity = 6);
            flange();
            translate([0, 0, FL_TOP - EPS]) cylinder(d = SHOULDER_D, h = SH - FL_TOP + EPS);
            translate([0, 0, SH - EPS]) cylinder(d = pin_d, h = TH_Z0 - SH + EPS);       // bearing journal
            translate([0, 0, TH_Z0 - EPS]) thread_shape(PIN_TOP - TH_Z0 + EPS, false, 0);
        }
        translate([0, -9.5, FL_TOP - LABEL_DEPTH]) linear_extrude(LABEL_DEPTH + 1)
            text(label, size = LABEL_SIZE, halign = "center", valign = "center");
    }
}

// ---------------------------------------------------------------- gears
module bearing_seat_cut() {
    translate([0, 0, -1]) cylinder(d = RELIEF_D, h = RELIEF_H + 1 + EPS);
    translate([0, 0, RELIEF_H]) cylinder(d = SEAT_D, h = SEAT_GRIP + EPS);
    translate([0, 0, -1]) cylinder(d = LEDGE_ID, h = GEAR_T + 2);
}

module gear_body(z, spin) {
    spur_gear(mod = MOD, teeth = z, thickness = GEAR_T, pressure_angle = PA,
              profile_shift = 0, backlash = BACKLASH_EACH, gear_spin = spin, anchor = BOTTOM);
}

module gear_big_part() {
    difference() {
        union() {
            gear_body(Z_BIG, SPIN_BIG);
            translate([CRANK_R, 0, GEAR_T - EPS]) {
                cylinder(d1 = CRANK_ROOT_D, d2 = CRANK_D, h = CRANK_ROOT_H + EPS);
                cylinder(d = CRANK_D, h = CRANK_H - CRANK_D / 2 + EPS);
                translate([0, 0, CRANK_H - CRANK_D / 2]) sphere(d = CRANK_D);
            }
        }
        bearing_seat_cut();
    }
}

module gear_small_part() {
    difference() { gear_body(Z_SMALL, SPIN_SMALL); bearing_seat_cut(); }
}

// ---------------------------------------------------------------- cap (local: c = 0 contact face, +c outward)
module cap_local(slop, label) {
    flare = (CAP_D - CAP_NECK_D) / 2;
    difference() {
        union() {
            cylinder(d = CAP_NECK_D, h = CAP_NECK_H + EPS);
            translate([0, 0, CAP_NECK_H]) cylinder(d1 = CAP_NECK_D, d2 = CAP_D, h = flare + EPS);
            translate([0, 0, CAP_NECK_H + flare]) cylinder(d = CAP_D, h = CAP_H - CAP_NECK_H - flare);
        }
        translate([0, 0, -EPS]) thread_shape(CAP_THREAD_L, true, slop);
        translate([0, 0, -EPS]) cylinder(d = max(PIN_DS) + 0.45, h = 0.8 + EPS);           // clears the journal top
        translate([0, 0, 0.8]) cylinder(d1 = max(PIN_DS) + 0.45, d2 = THREAD_D - 0.6, h = 0.8);   // lead-in
        for (i = [0 : CAP_SCALLOPS - 1]) rotate(i * 360 / CAP_SCALLOPS + 180 / CAP_SCALLOPS)
            translate([CAP_D / 2 + CAP_SCALLOP_D * 0.25, 0, CAP_NECK_H + flare + 1.0])
                cylinder(d = CAP_SCALLOP_D, h = CAP_H);
        translate([0, 0, CAP_H - LABEL_DEPTH]) linear_extrude(LABEL_DEPTH + 1)
            text(label, size = LABEL_SIZE, halign = "center", valign = "center");
    }
}

// print pose: top face on the bed; world = translate(axis, BRG_FRONT) * rotZ(phase) * this flip
module cap_print(slop, label) { translate([0, 0, CAP_H]) rotate([180, 0, 0]) cap_local(slop, label); }

module part_by_name(n) {
    if (n == "post") post_part(PIN_D, LABEL);
    else if (n == "gear_big") gear_big_part();
    else if (n == "gear_small") gear_small_part();
    else if (n == "cap") cap_print(SLOP, LABEL);
}

if (PART != "none") part_by_name(PART);
