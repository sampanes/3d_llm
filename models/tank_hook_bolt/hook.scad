// Tank hook, round 3: hook + M12 stud, a top-hat sleeve that fills the 18 mm hole, a D-washer
// keyed by the box's inner rim, and a slim knurled nut.
// Hook frame = print frame: the J profile lies in XY (Y = up in use, X = out from the bin wall),
// extruded along Z by HOOK_W, so it prints flat on its side. The bin wall occupies
// x in [0, WALL_T] with its top edge at y = 0. The stud runs along +X at y = -BOLT_DROP with its
// axis STUD_FLAT_R above the bed, cut flat there (into the thread core) so it sits on the bed.
include <BOSL2/std.scad>
include <BOSL2/threading.scad>
include <output/params.scad>

$fn = 96;
E = 0.01;

XI0 = -GAP_CLR / 2 - LEG_T;          // inner leg, inside the bin
XI1 = -GAP_CLR / 2;
XO0 = WALL_T + GAP_CLR / 2;          // outer leg, outside the bin
XO1 = XO0 + LEG_T;
Y_TOP = BRIDGE_T;                    // bridge rests on the wall top (y = 0)
Y_BOT = -BOLT_DROP - OUT_BELOW_BOLT; // outer leg bottom
ZS = STUD_FLAT_R;                    // stud axis height in the print

module rrect(x0, y0, x1, y1, r) translate([x0 + r, y0 + r]) offset(r = r) square([x1 - x0 - 2 * r, y1 - y0 - 2 * r]);

module hook_2d() union() {
    rrect(XI0, -IN_L, XI1, Y_TOP, EDGE_R);                 // inner leg
    rrect(XO0, Y_BOT, XO1, Y_TOP, EDGE_R);                 // outer leg
    rrect(XI0, 0, XO1, Y_TOP, EDGE_R);                     // bridge
}

module hook_body() linear_extrude(HOOK_W) hook_2d();

module stud() intersection() {
    translate([XO1 - E, -BOLT_DROP, ZS]) rotate([0, 90, 0]) intersection() {
        union() {
            threaded_rod(d = STUD_D, l = STUD_L + 5, pitch = STUD_PITCH, blunt_start = false, anchor = BOTTOM);
            cylinder(d1 = STUD_D + 2 * ROOT_FILLET, d2 = STUD_D - 2, h = ROOT_FILLET + 1);
        }
        // full length, then a 45 deg lead-in chamfer at the free end
        rotate_extrude() polygon([[0, -1], [STUD_D, -1], [STUD_D, STUD_L - STUD_LEAD],
                                  [STUD_D / 2, STUD_L - STUD_LEAD], [STUD_D / 2 - STUD_LEAD, STUD_L + E], [0, STUD_L + E]]);
    }
    // flat on the bed side only (into the core); the top half of a lying cylinder prints fine
    translate([XO1 - 5, -BOLT_DROP - STUD_D, 0]) cube([STUD_L + 10, 2 * STUD_D, HOOK_W]);
}

module hook() union() { hook_body(); stud(); }

// top hat: flange on the bed, tube up
module sleeve() difference() {
    union() {
        cylinder(d = SLEEVE_FLANGE_D, h = SLEEVE_FLANGE_T);
        cylinder(d = SLEEVE_OD, h = SLEEVE_FLANGE_T + SLEEVE_TUBE_L);
        // tube end chamfer helps it into the hole
    }
    translate([0, 0, -1]) cylinder(d = SLEEVE_ID, h = 20);
    translate([0, 0, SLEEVE_FLANGE_T + SLEEVE_TUBE_L - 0.5]) difference() {
        cylinder(d = SLEEVE_OD + 2, h = 1); cylinder(d1 = SLEEVE_OD, d2 = SLEEVE_OD - 1, h = 0.5 + E); }
}

module washer() difference() {
    intersection() {
        cylinder(d = WASHER_OD, h = WASHER_T);
        translate([-WASHER_OD, -WASHER_OD / 2, -1]) cube([WASHER_OD + WASHER_FLAT, WASHER_OD, WASHER_T + 2]);
    }
    // second cut: the box's inner rim runs flat, then turns away at a chamfered corner
    // (photo 2026-12-06); the edge leaves the flat WASHER_CUT2_AT from the centre at WASHER_CUT2_ANG.
    // Symmetric through its thickness, so flip the washer to put the cut on the other side.
    translate([WASHER_FLAT, -WASHER_CUT2_AT, -1]) rotate([0, 0, -WASHER_CUT2_ANG])
        translate([0, -50, 0]) cube([50, 50, WASHER_T + 2]);
    translate([0, 0, -1]) cylinder(d = WASHER_ID, h = WASHER_T + 2);
}

module nut(slop, dots) difference() {
    cylinder(d = NUT_OD, h = NUT_H);
    for (k = [0 : NUT_GROOVES - 1]) rotate([0, 0, k * 360 / NUT_GROOVES])
        translate([NUT_OD / 2 + NUT_GROOVE_D * 0.15, 0, -1]) cylinder(d = NUT_GROOVE_D, h = NUT_H + 2, $fn = 20);
    translate([0, 0, NUT_H - 0.6]) difference() { cylinder(d = NUT_OD + 2, h = 1); cylinder(d1 = NUT_OD, d2 = NUT_OD - 1.2, h = 0.6 + E); }
    translate([0, 0, -E]) difference() { cylinder(d = NUT_OD + 2, h = 0.5); cylinder(d1 = NUT_OD - 1, d2 = NUT_OD, h = 0.5 + E); }
    translate([0, 0, -E]) threaded_rod(d = STUD_D, l = NUT_H + 2 * E, pitch = STUD_PITCH, internal = true,
                                        bevel = true, $slop = slop, anchor = BOTTOM);
    for (i = [0 : dots - 1]) rotate([0, 0, 90 + (i - (dots - 1) / 2) * 22])
        translate([(STUD_D / 2 + NUT_OD / 2) / 2 + 0.4, 0, NUT_H - NUT_DOT_DEPTH]) cylinder(d = NUT_DOT_D, h = 1, $fn = 20);
}

// stand-ins (hook frame): the bin wall, and the box panel with the hole and its inner rim
module wall_dummy() translate([0, -60, -20]) cube([WALL_T, 60, HOOK_W + 40]);
module panel_dummy() {
    x0 = XO1 + SLEEVE_FLANGE_T;
    translate([x0, -BOLT_DROP, ZS]) rotate([0, 90, 0]) difference() {
        translate([-30, -30, 0]) cube([60, 60, TARGET_T]);
        translate([0, 0, -1]) cylinder(d = TARGET_HOLE_D, h = TARGET_T + 2);
    }
    // inner rim beside the hole (height a guess, 8)
    translate([x0 + TARGET_T, -BOLT_DROP + RIM_FROM_CENTRE, ZS - 30]) cube([8, 2, 60]);
}

if (PART == "hook") hook();
else if (PART == "sleeve") sleeve();
else if (PART == "washer") washer();
else if (PART == "nut_a") nut(NUT_SLOP_A, 1);
else if (PART == "nut_b") nut(NUT_SLOP_B, 2);
else if (PART == "wall_dummy") wall_dummy();
else if (PART == "panel_dummy") panel_dummy();
