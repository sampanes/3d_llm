// Gear kit corner module v0 (OpenSCAD + BOSL2). Parameters come from output/gen/params.scad.
// A vertical miter gear (bevel_v) on a 608 turns a horizontal miter gear (bevel_h) on a 608.
// The gantry bridges over bevel_v: it is bolted to the plate at FOOT_X and clamps bevel_v's inner
// ring on the axle, and holds the horizontal bolt. A low cap knob tightens the horizontal nut.
//
// World frame: plate top z=0, vertical axle = z axis, horizontal axle = line y=0, z=H_AXIS (+x).
// Every part module below is built in its PRINT pose; assembly.py holds the world poses:
//   plate    world = T(0,0,-PLATE_T)
//   bevel_v  world = T(0,0,A_BACK_Z)
//   bevel_h  world = T(B_BACK_X,0,H_AXIS) * R      (R: local z -> world -x, local x -> world +z)
//   gantry   world = flip about x, then up ARM_TOP (built in world, printed upside down)
//   cap      world = T(CAP_END,0,H_AXIS) * R
//   crank    world = bevel_h world * T(CRANK_R,0,-CRANK_L)
include <BOSL2/std.scad>
include <BOSL2/gears.scad>

$fn = 96;
EPS = 0.01;

R_PITCH = MOD * TEETH / 2;                          // 28
assert(abs(R_PITCH - GRID) < 1e-6, "miter pitch radius must be one grid cell");
A_PITCHBASE_Z = H_AXIS - R_PITCH;                   // 14
A_BOTTOM = A_PITCHBASE_Z - A_BACK_Z;                // 5
A_BRG_BOT = A_BACK_Z + LEDGE_T;                     // 10.2 world
A_BRG_TOP = A_BRG_BOT + BRG_W;                      // 17.2 world
B_BOTTOM = B_BACK_X - R_PITCH;                      // 4
B_BRG_IN = B_BACK_X - BRG_W;                        // 25 (apex-side face of the bearing)
ARM_Z0 = H_AXIS - ARM_H / 2;                        // 30
ARM_TOP = H_AXIS + ARM_H / 2;                       // 54
NUT_TIP_Z = -PLATE_T + (NUT_POCKET - NUT_H);        // nut lower face, pulled up to its pocket ceiling
V_HEAD_Z = NUT_TIP_Z + BOLT_V;                      // underside of the vertical bolt heads
H_HEAD_X = ARM_END_X - HEAD_WALL;                   // underside of the horizontal bolt head
H_TIP_X = H_HEAD_X + BOLT_H;
CAP_NUT_X = B_BACK_X + CAP_FLOOR;
CAP_END = max(CAP_NUT_X + NUT_H, H_TIP_X) + 1.1;
CAP_H = CAP_END - B_BACK_X;
COL_Z0 = A_BRG_TOP + 2;                              // wide column starts above bevel_v's hub
assert(H_TIP_X >= CAP_NUT_X + NUT_H, "horizontal bolt must pass through the whole nut");
assert(V_HEAD_Z > ARM_Z0 + 4, "vertical bolt heads must sit inside the arm");
assert(B_BRG_IN - ARM_END_X >= SPIGOT_H, "arm boss too short");

echo(str("A pitchbase ", A_PITCHBASE_Z, "  V head z ", V_HEAD_Z, "  H tip x ", H_TIP_X,
         "  cap h ", CAP_H, "  well depth ", ARM_TOP - V_HEAD_Z - HEAD_H));

// circle of diameter d plus 45 deg flanks to a flat at local -x (rotate([0,90,0]) sends local -x
// to world +z). Flat width 2r(sqrt2-1), corner radius 1.08 r.
module flat_teardrop(d, h) {
    r = d / 2;
    linear_extrude(h) hull() {
        circle(r = r);
        translate([-r, 0]) square([2 * EPS, 2 * r * (sqrt(2) - 1)], center = true);
    }
}

module hex_prism(depth) { cylinder(d = HEX_AF / cos(30), h = depth, $fn = 6); }

// ---------------------------------------------------------------- plate (print pose)
function cell_centres(n) = [for (i = [0 : n - 1]) (i - (n - 1) / 2) * GRID];

module plate_outline(inset) {
    L = PLATE_CELLS_X * GRID;
    W = PLATE_CELLS_Y * GRID;
    offset(r = PLATE_ROUND - inset) square([L - 2 * PLATE_ROUND, W - 2 * PLATE_ROUND], center = true);
}

module plate_part() {
    ch = 1.5;   // 45 deg chamfer on the top edge, for small hands
    difference() {
        union() {
            hull() {
                linear_extrude(PLATE_T - ch) plate_outline(0);
                linear_extrude(PLATE_T) plate_outline(ch);
            }
            // pedestal under bevel_v: wide below the gear, d 11 shoulder on the inner ring only
            translate([0, 0, PLATE_T - EPS]) {
                cylinder(d = PEDESTAL_D, h = A_BACK_Z - 1 + EPS);
                translate([0, 0, A_BACK_Z - 1])
                    cylinder(d1 = PEDESTAL_D, d2 = SHOULDER_D, h = (PEDESTAL_D - SHOULDER_D) / 4);
                cylinder(d = SHOULDER_D, h = A_BRG_BOT + EPS);
                cylinder(d = SPIGOT_D, h = A_BRG_BOT + SPIGOT_H);
            }
        }
        for (x = cell_centres(PLATE_CELLS_X), y = cell_centres(PLATE_CELLS_Y))
            translate([x, y, -1]) {
                cylinder(d = BORE, h = 100);
                hex_prism(NUT_POCKET + 1);
            }
    }
}

// ---------------------------------------------------------------- bevel gears
module miter(bottom, spin) {
    bevel_gear(mod = MOD, teeth = TEETH, mate_teeth = TEETH, shaft_angle = 90,
               face_width = FACE_W, bottom = bottom, spiral = 0, cutter_radius = 0, slices = 1,
               backlash = BACKLASH_EACH, gear_spin = spin, anchor = "pitchbase");
}

// vertical gear, print pose = world pose shifted down A_BACK_Z. Ledge at the bottom: the mesh
// pushes this gear down (away from the apex), onto the ledge, into the outer ring.
module bevel_v_part() {
    brg0 = LEDGE_T;
    difference() {
        union() {
            translate([0, 0, A_BOTTOM]) miter(A_BOTTOM, 0);
            cylinder(d = HUB_D, h = brg0 + BRG_W);
        }
        translate([0, 0, -1]) cylinder(d = LEDGE_ID, h = brg0 + 2);
        translate([0, 0, brg0]) cylinder(d = SEAT_D, h = SEAT_GRIP + EPS);
        translate([0, 0, brg0 + SEAT_GRIP]) cylinder(d = RELIEF_D, h = 100);
        translate([0, 0, brg0 + BRG_W]) cylinder(r = CENTRE_CUT_R, h = 100);
    }
}

// horizontal gear, print pose: back face on the bed, apex up. The mesh pushes it away from the
// apex (toward its back), so its ledge is on the APEX side of the outer ring (top of the seat);
// the bearing goes in from the back. Crank socket in the back face.
module bevel_h_part() {
    difference() {
        union() {
            translate([0, 0, B_BOTTOM]) miter(B_BOTTOM, 180 / TEETH);
            cylinder(d = HUB_D, h = BRG_W + LEDGE_T);
        }
        translate([0, 0, -1]) cylinder(d = RELIEF_D, h = BRG_W - SEAT_GRIP + 1 + EPS);
        translate([0, 0, BRG_W - SEAT_GRIP]) cylinder(d = SEAT_D, h = SEAT_GRIP + EPS);
        translate([0, 0, BRG_W - EPS]) cylinder(d = LEDGE_ID, h = LEDGE_T + 2 * EPS);
        translate([0, 0, BRG_W + LEDGE_T]) cylinder(r = CENTRE_CUT_R, h = 100);
        translate([CRANK_R, 0, -1]) cylinder(d = SOCKET_D, h = SOCKET_L + 1);
    }
}

// ---------------------------------------------------------------- gantry (built in WORLD pose)
module head_slot_h() {
    // horizontal bolt head: hex with flats facing +-y (keyed), open to the arm top
    hull() for (dz = [0, 30])
        translate([H_HEAD_X - HEAD_SLOT, 0, H_AXIS + dz]) rotate([0, 90, 0])
            rotate([0, 0, 0]) cylinder(d = HEX_AF / cos(30), h = HEAD_SLOT, $fn = 6);
}

module gantry_world() {
    difference() {
        union() {
            translate([(ARM_X0 + ARM_END_X) / 2, 0, H_AXIS])
                cuboid([ARM_END_X - ARM_X0, ARM_W, ARM_H], rounding = ARM_ROUND,
                       except = TOP);
            translate([FOOT_X, 0, 0]) cylinder(d = COLUMN_D, h = ARM_Z0 + 1);
            translate([0, 0, COL_Z0]) cylinder(d = COLUMN_D, h = ARM_Z0 - COL_Z0 + 1);
            translate([0, 0, A_BRG_TOP]) cylinder(d = SHOULDER_D, h = COL_Z0 - A_BRG_TOP + EPS);
            translate([0, 0, A_BRG_TOP - SPIGOT_H]) cylinder(d = SPIGOT_D, h = SPIGOT_H + EPS);
            // horizontal boss + spigot: flat-topped teardrops (flat faces world +z = print-down),
            // so they print without support; corners stay inside the inner ring (r 6.05)
            translate([ARM_END_X - EPS, 0, H_AXIS]) rotate([0, 90, 0]) {
                flat_teardrop(SHOULDER_D, B_BRG_IN - ARM_END_X + EPS);
                flat_teardrop(SPIGOT_D, B_BRG_IN - ARM_END_X + SPIGOT_H);
            }
        }
        for (x = [0, FOOT_X]) {
            translate([x, 0, -1]) cylinder(d = BORE, h = 100);
            translate([x, 0, V_HEAD_Z]) cylinder(d = WELL_D, h = 100);
        }
        translate([H_HEAD_X - 1, 0, H_AXIS]) rotate([0, 90, 0]) cylinder(d = BORE, h = 100);
        head_slot_h();
    }
}

// print pose: arm top on the bed
module gantry_part() { translate([0, 0, ARM_TOP]) rotate([180, 0, 0]) gantry_world(); }

// ---------------------------------------------------------------- cap knob (print pose)
// local z=0 = outer end (on the bed), z=CAP_H = contact face on the inner ring, spigot above.
// The nut drops into the open hex well; turning the cap turns the nut onto the bolt.
module cap_part() {
    flare = (CAP_D - SHOULDER_D) / 2;
    neck = 1.0;
    difference() {
        union() {
            cylinder(d = CAP_D, h = CAP_H - neck - flare + EPS);
            translate([0, 0, CAP_H - neck - flare]) cylinder(d1 = CAP_D, d2 = SHOULDER_D, h = flare + EPS);
            translate([0, 0, CAP_H - neck]) cylinder(d = SHOULDER_D, h = neck + EPS);
            translate([0, 0, CAP_H]) cylinder(d = SPIGOT_D, h = SPIGOT_H);
        }
        translate([0, 0, -1]) cylinder(d = BORE, h = 100);
        translate([0, 0, -1]) hex_prism(CAP_H - CAP_FLOOR + 1);
        for (i = [0 : CAP_SCALLOPS - 1]) rotate(i * 360 / CAP_SCALLOPS)
            translate([CAP_D / 2 + CAP_SCALLOP_D * 0.25, 0, -1])
                cylinder(d = CAP_SCALLOP_D, h = CAP_H - neck - flare - 1.5 + 1);
    }
}

// ---------------------------------------------------------------- crank handle (print pose)
// top (hand end) on the bed, peg up; the peg is glued into bevel_h's back-face socket.
module crank_part() {
    union() {
        cyl(d = CRANK_D, h = CRANK_L, chamfer1 = 1.5, anchor = BOTTOM);
        translate([0, 0, CRANK_L - EPS]) cylinder(d = PEG_D, h = PEG_L + EPS);
    }
}

module part_by_name(n) {
    if (n == "plate") plate_part();
    else if (n == "bevel_v") bevel_v_part();
    else if (n == "bevel_h") bevel_h_part();
    else if (n == "gantry") gantry_part();
    else if (n == "cap") cap_part();
    else if (n == "crank") crank_part();
}

if (PART != "none") part_by_name(PART);
