// Senet + Royal Game of Ur flip box (OpenSCAD). Parameters come from output/gen/params.scad.
// The wrapper sets PART.
//
// Box frame: x along the box (seam at x = 0, ends at +-BOX_L/2), y across, z up. Senet is recessed
// into the top face (z = BOX_H), Ur into the bottom face (z = 0); flip the box over to change game.
// Each half holds a drawer tunnel that opens at its end face. Half A is x < 0, half B is x > 0.
// Print poses: box halves stand on the seam face; drawer upright (floor down); lid, knob, pins and
// frame halves flat.

$fn = 64;
EPS = 0.01;

PITCH = CELL + DIVIDER;
TUN_W = BOX_W - 2 * SIDE_WALL;                       // drawer tunnel
TUN_Z0 = CELL_DEPTH + WEB;
TUN_Z1 = BOX_H - CELL_DEPTH - WEB;
TUN_H = TUN_Z1 - TUN_Z0;
TUN_X0 = SEAM_WALL;                                  // tunnel from the seam wall to the end face
PIN_Y = TUN_W / 2 - BOSS / 2;
PIN_ZS = [TUN_Z0 + BOSS / 2, TUN_Z1 - BOSS / 2];

DR_W = TUN_W - 2 * DRAWER_CLEAR;
DR_H = TUN_H - 2 * DRAWER_CLEAR;
DR_L = BOX_L / 2 - TUN_X0 - BOSS_L - 1.0;            // stops short of the pin bosses
TAB_X = DR_L / 2 + TAB_L / 2 - 3;                    // bump position from the drawer front
LID_Z = DR_H - RIM_BAND / 2 - LID_SLOT_H / 2;        // bottom of the lid slot
LID_W = DR_W - 2 * DRAWER_WALL - 0.8;              // 0.4 per side in the slot

SEAT_L = BOX_L + 2 * FRAME_SEAT_CLEAR;
SEAT_W = BOX_W + 2 * FRAME_SEAT_CLEAR;
FR_L = SEAT_L + 2 * (FRAME_RIM_W + FRAME_OVER);
FR_W = SEAT_W + 2 * (FRAME_RIM_W + FRAME_OVER);
LEG_X = FR_L / 2 - LEG_INSET - LEG_SLAB[0] / 2;
LEG_Y = FR_W / 2 - LEG_INSET - LEG_SLAB[1] / 2;
FR_PIN_Y = (FRAME_OPEN_W / 2 + FR_W / 2) / 2;

echo(str("tunnel ", TUN_W, " x ", TUN_H, "  drawer ", DR_W, " x ", DR_H, " x ", DR_L,
         "  frame ", FR_L, " x ", FR_W, "  legs at +-", LEG_X, ", +-", LEG_Y));

module chamfer_box(size, c) {
    hull() {
        cube([size[0], size[1] - 2 * c, size[2] - 2 * c], center = true);
        cube([size[0] - 2 * c, size[1], size[2] - 2 * c], center = true);
        cube([size[0] - 2 * c, size[1] - 2 * c, size[2]], center = true);
    }
}

include <glyphs.scad>

// ---------------------------------------------------------------- cells
// pocket of size (lx, ly) at (cx, cy) on the top face (top = true) or the bottom face
module pocket(cx, cy, lx, ly, top, glyph = "") {
    zf = top ? BOX_H : 0;
    s = top ? -1 : 1;                                // into the box
    translate([cx, cy, zf]) {
        hull() {
            translate([0, 0, s * (CELL_DEPTH - CELL_BEVEL - 1) / 2]) cube([lx, ly, CELL_DEPTH - CELL_BEVEL + 1], center = true);
            translate([0, 0, s * CELL_DEPTH]) cube([lx - 2 * CELL_BEVEL, ly - 2 * CELL_BEVEL, 2 * EPS], center = true);
        }
        if (glyph != "")
            translate([0, 0, s * (CELL_DEPTH + GLYPH_DEPTH / 2)]) mirror([0, top ? 0 : 1, 0])
                linear_extrude(GLYPH_DEPTH + 2 * EPS, center = true) glyph2d(glyph);
    }
}
// Senet: 3 x 10, boustrophedon 1-10 (row y+), 11-20 back (middle), 21-30 (row y-).
// Marked: 15 rebirth (ankh), 26 happiness (nefer), 27 water, 28 three, 29 two, 30 sun.
function senet_glyph(r, c) =
    (r == 1 && c == 5) ? "ankh" :
    (r == 2 && c == 5) ? "nefer" : (r == 2 && c == 6) ? "water" :
    (r == 2 && c == 7) ? "three" : (r == 2 && c == 8) ? "two" : (r == 2 && c == 9) ? "sun" : "";
module senet_cells() {
    for (r = [0 : 2], c = [0 : 9])
        pocket(-4.5 * PITCH + c * PITCH, (1 - r) * PITCH, CELL, CELL, true, senet_glyph(r, c));
}

// Ur: 3 x 8 with the 4-block at x-, bridge (middle row only) in columns 4-5, 2-block at x+.
// Rosettes: outer rows column 0, middle row column 3, outer rows column 7. The empty outer-row
// stretch beside the bridge is each player's start/home well.
function ur_x(k) = -3.5 * PITCH + k * PITCH;
module ur_cells() {
    for (r = [-1 : 1], k = [0 : 7]) {
        bridge = (k == 4 || k == 5);
        if (!bridge || r == 0) {
            ros = (r != 0 && (k == 0 || k == 7)) || (r == 0 && k == 3);
            pocket(ur_x(k), r * PITCH, CELL, CELL, false, ros ? "rosette" : "");
        }
    }
    for (r = [-1, 1]) pocket((ur_x(4) + ur_x(5)) / 2, r * PITCH, 2 * CELL + DIVIDER, CELL, false);
}

// ---------------------------------------------------------------- box
module tunnel(sx) {        // sx = +1 for half B, -1 for half A
    difference() {
        translate([sx * (TUN_X0 + BOX_L / 2 + 1) / 2, 0, (TUN_Z0 + TUN_Z1) / 2])
            cube([BOX_L / 2 - TUN_X0 + 1, TUN_W, TUN_H], center = true);
        for (y = [-1, 1], z = [0, 1])
            translate([sx * (TUN_X0 + BOSS_L / 2) - sx * 1, y * (TUN_W / 2 - BOSS / 2 + 1), z == 0 ? TUN_Z0 + BOSS / 2 - 1 : TUN_Z1 - BOSS / 2 + 1])
                cube([BOSS_L + 2, BOSS + 2, BOSS + 2], center = true);
    }
    // detent pockets for the drawer's spring tabs (both side walls, mid-length of the drawer)
    for (y = [-1, 1])
        translate([sx * (BOX_L / 2 - TAB_X), y * TUN_W / 2, (TUN_Z0 + TUN_Z1) / 2])
            scale([2.8, TAB_BUMP + 0.3, 2.8]) sphere(r = 1, $fn = 32);
}

module box_half(sx) {
    difference() {
        translate([0, 0, BOX_H / 2]) chamfer_box([BOX_L, BOX_W, BOX_H], BOX_CHAMFER);
        // keep this half only
        translate([-sx * BOX_L / 2, 0, BOX_H / 2]) cube([BOX_L, BOX_W + 2, BOX_H + 2], center = true);
        senet_cells();
        ur_cells();
        tunnel(sx);
        for (y = [-1, 1], z = PIN_ZS)
            translate([0, y * PIN_Y, z]) rotate([0, 90, 0]) cylinder(d = PIN_HOLE_D, h = 2 * PIN_DEPTH, center = true);
    }
}

// print pose: seam face on the bed, end face up
module box_half_print(sx) {
    m = sx > 0 ? [[0, 0, -1, BOX_H], [0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 1]]
               : [[0, 0, 1, 0], [0, 1, 0, 0], [-1, 0, 0, 0], [0, 0, 0, 1]];
    multmatrix(m) box_half(sx);
}

// ---------------------------------------------------------------- drawer (print pose: floor down, front at x = 0)
// spring tab detail done as an explicit module so the U-slot is clear to read
module tab_cut(y) {
    zc = DR_H / 2;
    x0 = DR_L / 2 - TAB_L / 2;
    translate([0, y * (DR_W / 2 - DRAWER_WALL / 2), 0]) difference() {
        translate([x0 - TAB_SLOT, -DRAWER_WALL, zc - TAB_W / 2 - TAB_SLOT]) cube([TAB_L + TAB_SLOT, 2 * DRAWER_WALL, TAB_W + 2 * TAB_SLOT]);
        translate([x0 - TAB_SLOT - 1, -DRAWER_WALL - 1, zc - TAB_W / 2]) cube([TAB_L + 1, 2 * DRAWER_WALL + 2, TAB_W]);
    }
}
module drawer_part() {
    difference() {
        drawer_body();
        for (y = [-1, 1]) tab_cut(y);
    }
    // bump on each tab tip, outside face
    for (y = [-1, 1]) translate([TAB_X, y * DR_W / 2, DR_H / 2])
        scale([1, TAB_BUMP / 2.5, 1]) sphere(r = 2.5);
}
module drawer_body() {
    w_in = DR_W - 2 * DRAWER_WALL;
    difference() {
        union() {
            difference() {
                translate([0, -DR_W / 2, 0]) cube([DR_L, DR_W, DR_H]);
                translate([DRAWER_FRONT, -w_in / 2, DRAWER_FLOOR]) cube([DR_L - DRAWER_FRONT - DRAWER_WALL, w_in, DR_H]);
            }
            rim_band(w_in);
        }
        translate([DRAWER_FRONT, -w_in / 2, LID_Z]) cube([DR_L, w_in, LID_SLOT_H]);
        translate([DR_L - DRAWER_WALL - 1, -w_in / 2, LID_Z]) cube([DRAWER_WALL + 2, w_in, DR_H]);
        translate([-1, 0, DR_H / 2]) rotate([0, 90, 0]) cylinder(d = KNOB_HOLE_D, h = DRAWER_FRONT + 2);
    }
}
// inward rim along both sides and the front, with a 45 deg underside (prints without support)
module rim_band(w_in) {
    L = DR_L - DRAWER_FRONT - DRAWER_WALL;
    for (y = [-1, 1]) {
        yi = y * w_in / 2;                           // inner face of the side wall
        translate([DRAWER_FRONT - 0.5, 0, 0]) rotate([90, 0, 90]) linear_extrude(L + 1.0)   // overlap the end walls
            polygon([[yi + y * 0.5, DR_H - RIM_BAND - LID_SLOT_D], [yi + y * 0.5, DR_H], [yi - y * LID_SLOT_D, DR_H],
                     [yi - y * LID_SLOT_D, DR_H - RIM_BAND]]);   // root tucked 0.5 into the wall: no shared edges
    }
    translate([DRAWER_FRONT, 0, 0]) rotate([90, 0, 0]) linear_extrude(w_in + 1.0, center = true)
        polygon([[-0.5, DR_H - RIM_BAND - LID_SLOT_D], [-0.5, DR_H], [LID_SLOT_D, DR_H], [LID_SLOT_D, DR_H - RIM_BAND]]);
}

module lid() {                                         // flat; slides in from the drawer's back
    l = DR_L - DRAWER_FRONT - 0.4;
    difference() {
        translate([0, -LID_W / 2, 0]) cube([l, LID_W, LID_T - 0.2]);
        translate([l, 0, -1]) cylinder(d = 18, h = LID_T + 2);     // finger notch at the back edge
    }
}

module knob() {                                        // gold pull, printed head down
    cylinder(d = KNOB_D, h = 3);
    translate([0, 0, 3]) cylinder(d1 = KNOB_D, d2 = KNOB_D * 0.55, h = KNOB_H - 3 - DRAWER_FRONT);
    translate([0, 0, KNOB_H - DRAWER_FRONT - EPS]) cylinder(d = KNOB_PEG_D, h = DRAWER_FRONT + EPS);
}

module pin() { cylinder(d = PIN_D, h = 2 * PIN_DEPTH - 1, $fn = 48); }   // print upright

// ---------------------------------------------------------------- stand frame (print pose = use pose)
module frame_half(sx) {
    difference() {
        union() {
            translate([0, 0, FRAME_T / 2]) chamfer_box([FR_L, FR_W, FRAME_T], FRAME_CHAMFER);
            translate([0, 0, FRAME_T]) difference() {
                translate([0, 0, FRAME_RIM_H / 2]) cube([SEAT_L + 2 * FRAME_RIM_W, SEAT_W + 2 * FRAME_RIM_W, FRAME_RIM_H], center = true);
                cube([SEAT_L, SEAT_W, 3 * FRAME_RIM_H], center = true);
            }
        }
        translate([-sx * FR_L / 2, 0, 0]) cube([FR_L, FR_W + 2, 3 * (FRAME_T + FRAME_RIM_H)], center = true);
        cube([FRAME_OPEN_L, FRAME_OPEN_W, 3 * FRAME_T], center = true);
        for (y = [-1, 1]) {
            translate([sx * LEG_X, y * LEG_Y, -1]) cylinder(d = LEG_SCREW_D, h = FRAME_T + 2);
            translate([sx * LEG_X, y * LEG_Y, FRAME_T - LEG_SCREW_HEAD_H]) cylinder(d = LEG_SCREW_HEAD_D, h = LEG_SCREW_HEAD_H + 1);
            translate([0, y * FR_PIN_Y, FRAME_T / 2]) rotate([0, 90, 0]) cylinder(d = PIN_HOLE_D, h = 2 * PIN_DEPTH, center = true);
        }
    }
}

module part_by_name(n) {
    if (n == "box_a") box_half_print(-1);
    else if (n == "box_b") box_half_print(1);
    else if (n == "box_a_use") box_half(-1);
    else if (n == "box_b_use") box_half(1);
    else if (n == "drawer") drawer_part();
    else if (n == "lid") lid();
    else if (n == "knob") knob();
    else if (n == "pin") pin();
    else if (n == "frame_a") frame_half(-1);
    else if (n == "frame_b") frame_half(1);
}

if (PART != "none") part_by_name(PART);
