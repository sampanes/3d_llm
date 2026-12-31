// Laptop flip holder: roll joint on the user's click-in block, spine on two 608s,
// four swing-out arms with sliding corner cups. Every part is modelled in the
// WORLD frame of the user's mockup (X right, Y back, screen hangs at -Y, Z up)
// or, for repeated hardware, in a small local frame noted on the module.
// model.py sets PART and turns each part to its print orientation.
include <BOSL2/std.scad>
include <BOSL2/threading.scad>
include <output/params.scad>

$fn = 72;
E = 0.01;

// ---------------- derived layout ----------------
F_BRG1 = F_BRG0 + BRG_W;
F_LUG0 = F_BRG0 + BRG_PROUD;
F_LUG1 = F_LUG0 + LUG_T;
R_BRG1 = R_BRG0 + BRG_W;
R_CHEEK0 = R_BRG1 + BRG_PROUD;
R_LUG1 = R_CHEEK0 - 0.2;              // lug face 0.2 off the cheek: the lock clamps lug to cheek here
R_LUG0 = R_LUG1 - LUG_T;
R_CHEEK1 = R_CHEEK0 + R_CHEEK_T;
BOSS = [LOCK_RS * cos(LOCK_THETA0), Z_ROLL + LOCK_RS * sin(LOCK_THETA0)];
BOSS_Y1 = R_CHEEK0 - 0.2;
SB = Z_ROLL + SPINE_ABOVE_AXIS;        // spine bottom = arm bottom
ST = SB + SPINE_H;                     // spine top = arm top
// The arms hang ARM_DROP below the spine so the hinge (knuckle + ear) is SPINE_H + ARM_DROP
// thick; the laptop still clears the spine top because the arm top is ARM_DROP under it.
ARM_Z0 = SB - ARM_DROP;                // arm bottom
ARM_TOP = ARM_Z0 + SPINE_H;            // arm top: the retainers sit here
PAD_TOP = ARM_TOP + SHELF_T;           // laptop bottom
// Hinge face (arm-local z, 0 = arm bottom): knuckle and ear meet flat-to-flat on a land ring
// at HIRTH_ZP (r HIRTH_R..HIRTH_LAND_R); inside it, Hirth teeth stand half above and half
// below that plane.  Every tooth facet runs through a point on the axis, so the teeth mesh at
// every radius: HZ_S * r valley to peak.
HZ_STEP = 360 / HIRTH_N;
HZ_S = 2 * sin(HZ_STEP / 4) * tan(HIRTH_FLANK);
EAR_Z0 = ARM_Z0 + HIRTH_ZP;            // ear underside = the land plane (teeth inside HIRTH_R)
SP_Y1 = PY_B + EAR_R;
XE = LAPTOP_W / 2;
YF = HINGE_Y;
YB = HINGE_Y + LAPTOP_D;
F_SCREW_Y = (F_LUG1 + F_FLANGE_Y1) / 2;
R_SCREW_Y = (R_FLANGE_Y0 + R_LUG0) / 2;
DECK_Z0 = BLK_TOP + TONGUE_UP + TONGUE_CLR;   // deck underside, TONGUE_CLR over the arm's tongue
RAIL_STEP_Y = R_LUG0 - 3;              // rails drop to RAIL_TOP before the rear lug's lock boss
CS_Z = (RAIL_Z0 + RAIL_TOP) / 2;         // rear cheek screws
NUT8_AC = NUT8_AF / cos(30);
H_BACK = SHELF_T + LIP_GAP + LIP_T;    // back cup height above the arm top

// #8 knobs: floor (head underside to bearing face) + head pocket. Screw under-head lengths:
// hinge 3/4 in = floor 3 + knuckle 8 + gap 0.4 + ear 7.6 -> tip flush with the spine top;
// cup 1 in = floor 5 + arm 16 + shelf 5 - 0.6 -> tip 0.6 under the laptop.
KN8_H_HINGE = KNOB8_FLOOR_HINGE + SHCS8_HEAD_H + 0.3;
KN8_H_CUP = KNOB8_FLOOR_CUP + SHCS8_HEAD_H + 0.3;
NUT8_D = (NUT8_AF + NUT8_CLR) / cos(30);
LUG_NUT_D = LUG_NUT_POCKET_AF / cos(30);
SLIDER_HEAD_D = SLIDER_HEAD_POCKET_AF / cos(30);
AX_TIP = R_BRG1 - (R_BRG0 + 0.3);
AX_HEAD = 10.5;
LK_THREAD = R_CHEEK1 - R_LUG0;        // starts 0.2 inside the boss, head stops 0.2 off the cheek
LK_HEAD = 10.0;

// ---------------- helpers ----------------
// 2D profile in (x, z_world), extruded between y0 and y1
module along_y(y0, y1) translate([0, y1, 0]) rotate([90, 0, 0]) linear_extrude(y1 - y0) children();
// cylinder along +Y
module ycyl(d, y0, y1, x = 0, z = Z_ROLL) translate([x, y0, z]) rotate([-90, 0, 0]) cylinder(d = d, h = y1 - y0);
module m12_int(l) threaded_rod(d = 12, l = l, pitch = M12_PITCH, internal = true, bevel = true,
                               $slop = THREAD_SLOP, anchor = BOTTOM);
module m12_ext(l) threaded_rod(d = 12, l = l, pitch = M12_PITCH, bevel = true,
                               $slop = THREAD_SLOP, anchor = BOTTOM);
// 4 mm pin core: slide fit (PIN_HOLE) with two short pinch rings (PIN_PINCH_D) at 30 % and
// 70 % of the length, tapered in and out, so the pin pushes in by hand and grips only there.
// A full-length 4.1 press was too tight over 25-30 mm (hammering snapped a bolt at the head).
module pin_hole(z0, l) {
    r = PIN_HOLE / 2; rp = PIN_PINCH_D / 2; t = PIN_PINCH_TAPER; w = PIN_PINCH_L;
    pinch = function(zc) [[r, zc - w / 2 - t], [rp, zc - w / 2], [rp, zc + w / 2], [r, zc + w / 2 + t]];
    translate([0, 0, z0 - E]) rotate_extrude($fn = 32)
        polygon(concat([[0, 0], [r, 0]], pinch(0.3 * l), pinch(0.7 * l), [[r, l + 2 * E], [0, l + 2 * E]]));
}
module knurl(d, h) difference() {
    cyl(d = d, h = h, chamfer = 1, anchor = BOTTOM);
    n = floor(PI * d / 6);
    for (i = [0 : n - 1]) rotate(i * 360 / n) translate([d / 2 + 1.0, 0, -1]) cylinder(r = 2.2, h = h + 2, $fn = 24);
}
// 2D child extruded h tall with soft edges: quarter-round (r) or 45 deg chamfer (when the
// matching ch flag is set: use it on the face that goes on the bed, a round there overhangs).
// Stepped in n layers of EQUAL inset (r / n): equal-angle steps start with a 0.02 mm inset,
// and walls that close together left zero-volume slivers (non-watertight STL). A side with
// r = 0 ends exactly at its face (no E overlap), so two slabs can meet flush.
module slab(h, rt = 0, rb = 0, cht = false, chb = false, n = 6) {
    function inset(r, i, ch) = r * i / n;
    function rise(r, i, ch) = ch ? r * i / n : r * sqrt(1 - pow(1 - i / n, 2));
    z0 = rb > 0 ? rb - E : 0;
    z1 = rt > 0 ? h - rt + E : h;
    translate([0, 0, z0]) linear_extrude(z1 - z0) children();
    if (rt > 0) for (i = [1 : n])
        translate([0, 0, h - rt + rise(rt, i - 1, cht) - E])
            linear_extrude(rise(rt, i, cht) - rise(rt, i - 1, cht) + 2 * E) offset(delta = -inset(rt, i, cht)) children();
    if (rb > 0) for (i = [1 : n])
        translate([0, 0, rb - rise(rb, i, chb) - E])
            linear_extrude(rise(rb, i, chb) - rise(rb, i - 1, chb) + 2 * E) offset(delta = -inset(rb, i, chb)) children();
}
// round inside corners (closing) and outside corners (opening) of a 2D shape
module fillet2d(r) offset(r = -r) offset(r = r) children();
module round2d(r) offset(r = r) offset(delta = -r) children();
// Legacy #8 captive-nut pocket retained for the old spare knob geometry.
module nut8_pocket(x, y, z_top, z_bot) {
    translate([x, y, z_top - NUT8_POCKET]) cylinder(d = NUT8_D, h = NUT8_POCKET + 1, $fn = 6);
    translate([x, y, z_bot - 1]) cylinder(d = CLEAR_8, h = z_top - z_bot + 2, $fn = 24);
}
// The eight spine pockets use the user's larger 2026-11-14 hardware. The opening flare is on
// the spine's top face, which is placed against the bed, to tolerate elephant
// foot.  Rotate 30 degrees so the paired centre pockets face flats toward one
// another and retain the most material between them.
module spine_hex_pocket(x, y, z_top, z_bot, af = SPINE_HEX_AF_MEASURED + SPINE_HEX_AF_CLEARANCE,
                        depth = SPINE_HEX_DEPTH) {
    d = af / cos(30);
    d_open = (af + SPINE_HEX_LEADIN_EXTRA) / cos(30);
    translate([x, y, z_top - depth]) rotate([0, 0, 30])
        cylinder(d = d, h = depth - SPINE_HEX_LEADIN + E, $fn = 6);
    translate([x, y, z_top - SPINE_HEX_LEADIN]) rotate([0, 0, 30])
        cylinder(d1 = d, d2 = d_open, h = SPINE_HEX_LEADIN + E, $fn = 6);
    translate([x, y, z_bot - 1]) cylinder(d = SPINE_HEX_BORE, h = z_top - z_bot + 2, $fn = 32);
}
// The slider bolt enters from the laptop side.  Its head bears on the solid
// SLIDER_FLOOR below this pocket, so tightening the rotating nut-knob under
// the arm clamps the retainer instead of merely squeezing the arm itself.
module slider_head_pocket(x, y, z_top, z_bot) {
    d_open = (SLIDER_HEAD_POCKET_AF + SLIDER_HEAD_LEADIN_EXTRA) / cos(30);
    assert(abs((z_top - z_bot) - (SLIDER_FLOOR + SLIDER_HEAD_DEPTH)) < 0.001,
           "slider shelf must equal the head recess plus its load-bearing floor");
    translate([x, y, z_top - SLIDER_HEAD_DEPTH]) rotate([0, 0, 30])
        cylinder(d = SLIDER_HEAD_D, h = SLIDER_HEAD_DEPTH - SLIDER_HEAD_LEADIN + E, $fn = 6);
    translate([x, y, z_top - SLIDER_HEAD_LEADIN]) rotate([0, 0, 30])
        cylinder(d1 = SLIDER_HEAD_D, d2 = d_open, h = SLIDER_HEAD_LEADIN + E, $fn = 6);
    translate([x, y, z_bot - 1]) cylinder(d = SLIDER_BORE, h = z_top - z_bot + 2, $fn = 32);
}
module block() rotate([90, 0, 0]) import(BLOCK_STL, convexity = 8);
module block_top_fp() projection(cut = true) translate([0, 0, -(BLK_TOP - 0.5)]) block();
module arc_slot2d() {
    pts = [for (t = [LOCK_THETA0 - ROLL_MAX : 2 : LOCK_THETA0 + ROLL_MAX + E])
           [LOCK_RS * cos(t), Z_ROLL + LOCK_RS * sin(t)]];
    for (i = [0 : len(pts) - 2]) hull() {
        translate(pts[i]) circle(d = SLOT_W12);
        translate(pts[i + 1]) circle(d = SLOT_W12);
    }
}

// ---------------- fixed: block + floor + rib + front cheek + front stub ----------------
// two rails either side of the arm's tongue and pipe (the tongue sticks up TONGUE_UP above the
// block, the pipe arcs back from its top), a deck over the tongue, the front cheek on the deck
module rail_2d() polygon([[BLK_Y0, BLK_TOP - E], [BLK_Y0, FLOOR_TOP], [RAIL_STEP_Y, FLOOR_TOP],
    [RAIL_STEP_Y, RAIL_TOP], [R_CHEEK0, RAIL_TOP], [R_CHEEK0, RAIL_Z0], [BLK_Y1 + 13, RAIL_Z0], [BLK_Y1, BLK_TOP - E]]);
module rails() for (m = [0, 1]) mirror([m, 0, 0])
    translate([RAIL_X0, 0, 0]) rotate([90, 0, 90]) linear_extrude(RAIL_X1 - RAIL_X0) rail_2d();
// rear cheek screw: hole along Y into the rail end, hex nut slid in from the rail's outer face
module cheek_screw_nut(s) {
    translate([s * CS_X, R_CHEEK0 - 14, CS_Z]) rotate([-90, 0, 0]) cylinder(d = CLEAR_8, h = 14 + E, $fn = 24);
    x0 = CS_X - (NUT8_AF + NUT8_CLR) / 2;
    mirror([s < 0 ? 1 : 0, 0, 0]) translate([x0, R_CHEEK0 - CS_NUT_Y - NUT8_H - NUT8_CLR, CS_Z - (NUT8_AC + NUT8_CLR) / 2])
        cube([RAIL_X1 + 1 - x0, NUT8_H + NUT8_CLR, NUT8_AC + NUT8_CLR]);
}
module mount() difference() {
    union() {
        block();
        rails();
        // deck spans only between the rails (1 mm into each): an outer face flush with the rails'
        // left a zero-volume sliver; its front sits 0.02 behind the front face (flush also left slivers)
        translate([-RAIL_X0 - 1, BLK_Y0 + 0.02, DECK_Z0]) cube([2 * RAIL_X0 + 2, BLK_Y1 - BLK_Y0 - 0.02, FLOOR_TOP - DECK_Z0 - E]);
        along_y(BLK_Y0, 0) hull() {
            translate([-FC_HW, FLOOR_TOP - E]) square([2 * FC_HW, Z_ROLL - FLOOR_TOP]);
            translate([0, Z_ROLL]) circle(r = FC_R);
        }
        ycyl(SHOULDER_D, -E, F_BRG0);
        translate([0, F_BRG0 - E, Z_ROLL]) rotate([-90, 0, 0])
            cyl(d = STUB_D, h = BRG_W - 0.2, chamfer2 = 0.6, anchor = BOTTOM);
    }
    for (s = [-1, 1]) cheek_screw_nut(s);
}

// ---------------- fixed: rear cheek (bolts onto the rail ends) ----------------
module rear_cheek_2d() difference() {
    union() {
        hull() {
            translate([-RC_HW, RAIL_Z0]) square([2 * RC_HW, Z_ROLL - RAIL_Z0]);
            translate([0, Z_ROLL]) circle(r = RC_R);
        }
        intersection() {
            translate([RC_HW - E, RAIL_TOP - 12]) square([WING_X1 - RC_HW, Z_ROLL + WING_TOP - RAIL_TOP + 12]);
            translate([0, Z_ROLL]) circle(r = WING_R);
        }
        translate([-RAIL_X1, RAIL_Z0]) square([2 * RAIL_X1, RAIL_TOP - RAIL_Z0]);   // crossbar on the rail ends
    }
    arc_slot2d();
}
module rear_cheek() difference() {
    along_y(R_CHEEK0, R_CHEEK1) rear_cheek_2d();
    translate([0, R_CHEEK0 - E, Z_ROLL]) rotate([-90, 0, 0]) m12_int(R_CHEEK_T + 2 * E);
    // relief so the cheek never touches the rear 608's inner ring (the rear bearing floats)
    ycyl(AX_RELIEF_D, R_CHEEK0 - E, R_CHEEK0 + AX_FLOAT);
    // two #8 screws, heads on the back face, into the nuts in the rail ends
    for (s = [-1, 1]) translate([s * CS_X, R_CHEEK0 - E, CS_Z]) rotate([-90, 0, 0])
        cylinder(d = CLEAR_8, h = R_CHEEK_T + 2 * E, $fn = 24);
}

// ---------------- moving: bearing lugs (bolt under the spine) ----------------
module lug_plate_2d() hull() {
    translate([0, Z_ROLL]) circle(r = LUG_R);
    translate([-LUG_HW, Z_ROLL]) square([2 * LUG_HW, SB - Z_ROLL]);
}
module lug_nut_collar(x, y) {
    assert((LUG_NUT_COLLAR_D - LUG_NUT_D) / 2 >= 2,
           "lug nut collar needs at least 2 mm wall at the hex corners");
    assert(16 - LUG_NUT_POCKET_AF >= 4,
           "paired lug nut pockets need at least a 4 mm center web");
    assert((LUG_NUT_POCKET_AF - LUG_NUT_BORE) / 2 >= 2,
           "lug nut needs at least a 2 mm bearing land around the bore");
    translate([x, y, SB - FLANGE_T - LUG_NUT_COLLAR_H])
        cylinder(d = LUG_NUT_COLLAR_D, h = LUG_NUT_COLLAR_H + E, $fn = 48);
}
module lug_nut_pocket(x, y) {
    assert(LUG_NUT_POCKET_DEPTH <= LUG_NUT_COLLAR_H,
           "lug nut pocket must stay inside the collar so the flange remains intact");
    z0 = SB - FLANGE_T - LUG_NUT_COLLAR_H;
    translate([x, y, z0 - E])
        cylinder(d = LUG_NUT_BORE, h = LUG_NUT_COLLAR_H + FLANGE_T + 2 * E, $fn = 32);
    translate([x, y, z0 - E]) rotate([0, 0, LUG_NUT_ROT])
        cylinder(d = LUG_NUT_D, h = LUG_NUT_POCKET_DEPTH + E, $fn = 6);
}
module lug(front) {
    y0 = front ? F_LUG0 : R_LUG0;
    y1 = y0 + LUG_T;
    fy0 = front ? y0 : R_FLANGE_Y0;
    fy1 = front ? F_FLANGE_Y1 : y1;
    sy = front ? F_SCREW_Y : R_SCREW_Y;
    difference() {
        union() {
            along_y(y0, y1) lug_plate_2d();
            translate([-LUG_HW, fy0, SB - FLANGE_T]) cube([2 * LUG_HW, fy1 - fy0, FLANGE_T]);
            // The nut points down in the assembly.  Its shallow collar captures rotation
            // while leaving the original 6 mm flange intact as the load-bearing roof.
            for (sx = [-1, 1]) lug_nut_collar(sx * 8, sy);
            if (!front) {
                // web kept high near the axis: a hull from the hub came 0.3 mm from the rib at full roll
                along_y(y0, y1) hull() { translate([10, Z_ROLL]) circle(r = 8); translate(BOSS) circle(r = TAB_R); }
                ycyl(2 * TAB_R, y0, BOSS_Y1, BOSS[0], BOSS[1]);
            }
        }
        // 608 seat (outer race, open on the cheek side) + ledge
        if (front) {
            ycyl(BRG_OD_HOLE, y0 - E, F_BRG1);
            ycyl(BRG_OD_HOLE + 1.2, y0 - E, y0 + 0.6);
            ycyl(BRG_LEDGE_D, F_BRG1 - E, y1 + E);
        } else {
            ycyl(BRG_OD_HOLE, R_BRG0, y1 + E);
            ycyl(BRG_OD_HOLE + 1.2, y1 - 0.6, y1 + E);
            ycyl(BRG_LEDGE_D, y0 - E, R_BRG0 + E);
            translate([BOSS[0], y0 - E, BOSS[1]]) rotate([-90, 0, 0]) m12_int(BOSS_Y1 - y0 + 2 * E);
        }
        for (sx = [-1, 1]) {
            lug_nut_pocket(sx * 8, sy);
        }
    }
}

// ---------------- hinge face (user 2026-12-03) ----------------
// Round 1 (flat smooth faces) slipped at any torque.  Round 2 (teeth only) was redone so the
// teeth are half proud of / half cut into each face and the land around them bears flat on
// flat (user: "protrusion proud of the surface but also cut ins shy of it").
// hirth_cap(z_base) is the KNUCKLE side: solid from z_base up to a stepped sheet: teeth
// (r <= HIRTH_R), flat land at HIRTH_ZP (to HIRTH_LAND_R), then a rim HIRTH_RIM lower (to
// HIRTH_OUT_R) so nothing outside the land touches.  Its tooth sheet sits HIRTH_GAP / 2 into
// the part and its peaks are cut back HIRTH_TRUNC of the full height (valleys stay sharp), so
// the land, not a tooth tip, takes the clamp.  The knuckle is intersected with this cap.  The
// EAR side is a plug: the same solid (no rim, r <= HIRTH_R + 0.5) mirrored about HIRTH_ZP and
// turned half a tooth, set into a hole in an ear layer whose underside is the land plane.
function hz_w(u) = 1 - abs(2 * u - 1);
function hz_dedupe(f) = [for (i = [0 : len(f) - 1]) if (f[i] != f[(i + 1) % len(f)]) f[i]];
module hirth_cap(z_base, RL = HIRTH_LAND_R, RO = HIRTH_OUT_R) {
    tr = HIRTH_TRUNC; R = HIRTH_R;
    rim = RO > RL;
    zp = HIRTH_ZP; dz = -HIRTH_GAP / 2;
    wc = 0.5 - dz / (HZ_S * R);                 // the tooth sheet crosses zp at w = wc
    u0 = [0, tr / 2, wc / 2, (1 - tr) / 2, 0.5, (1 + tr) / 2, 1 - wc / 2, 1 - tr / 2];
    // plus the same points half a tooth on, so the ear (this cap turned half a tooth) has its
    // facets at exactly the same angles and the two walls at HIRTH_R coincide instead of cross
    us = deduplicate(sort(concat(u0, [for (u = u0) (u + 0.5) % 1])));
    m = len(us);
    n = HIRTH_N * m;
    ang = [for (k = [0 : HIRTH_N - 1]) for (u = us) (k + u) * HZ_STEP];
    zt = [for (k = [0 : HIRTH_N - 1]) for (u = us) zp + dz + HZ_S * R * (min(hz_w(u), 1 - tr) - 0.5)];
    cross = [for (i = [0 : n - 1]) abs(zt[i] - zp) < 1e-9];
    fpos = [for (i = [0 : n - 1]) if (!cross[i]) i];               // land-edge points not on a crossing
    frank = [for (i = [0 : n - 1]) len([for (j = fpos) if (j < i) j])];
    ring = function(r, z) [for (i = [0 : n - 1]) [r * cos(ang[i]), r * sin(ang[i]), z]];
    T = [for (i = [0 : n - 1]) [R * cos(ang[i]), R * sin(ang[i]), zt[i]]];
    F = [for (i = fpos) [R * cos(ang[i]), R * sin(ang[i]), zp]];
    nf = len(F);
    pts = rim ? concat(T, F, ring(RL, zp), ring(RL, zp - HIRTH_RIM), ring(RO, zp - HIRTH_RIM), ring(RO, z_base),
                       [[0, 0, zp + dz], [0, 0, z_base]])
              : concat(T, F, ring(RL, zp), ring(RL, z_base), [[0, 0, zp + dz], [0, 0, z_base]]);
    t = function(i) i % n;
    f = function(i) cross[i % n] ? i % n : n + frank[i % n];
    l = function(i) n + nf + i % n;
    mm = function(i) 2 * n + nf + i % n;
    o = function(i) 3 * n + nf + i % n;
    b = function(i) 4 * n + nf + i % n;
    A = (rim ? 5 : 3) * n + nf;
    D = A + 1;
    faces = rim ? concat(
        [for (i = [0 : n - 1]) [A, t(i + 1), t(i)]],
        [for (i = [0 : n - 1]) hz_dedupe([t(i), t(i + 1), f(i + 1), f(i)])],
        [for (i = [0 : n - 1]) [f(i), f(i + 1), l(i + 1), l(i)]],
        [for (i = [0 : n - 1]) [l(i), l(i + 1), mm(i + 1), mm(i)]],
        [for (i = [0 : n - 1]) [mm(i), mm(i + 1), o(i + 1), o(i)]],
        [for (i = [0 : n - 1]) [o(i), o(i + 1), b(i + 1), b(i)]],
        [for (i = [0 : n - 1]) [D, b(i), b(i + 1)]])
      : concat(
        [for (i = [0 : n - 1]) [A, t(i + 1), t(i)]],
        [for (i = [0 : n - 1]) hz_dedupe([t(i), t(i + 1), f(i + 1), f(i)])],
        [for (i = [0 : n - 1]) [f(i), f(i + 1), l(i + 1), l(i)]],
        [for (i = [0 : n - 1]) [l(i), l(i + 1), mm(i + 1), mm(i)]],
        [for (i = [0 : n - 1]) [D, mm(i), mm(i + 1)]]);
    polyhedron(pts, faces, convexity = 10);
}
// ear plug, arm-local: teeth + a 0.5 land ring, from the ear sheet up to HIRTH_ZP + 3
module hirth_ear_plug() rotate([0, 0, HZ_STEP / 2])
    translate([0, 0, HIRTH_ZP]) mirror([0, 0, 1]) translate([0, 0, -HIRTH_ZP])
        hirth_cap(HIRTH_ZP - 3, HIRTH_R + 0.5, 0);
// the hole the plug sits in (0.25 inside the plug's rim, up past the deepest valley)
module hirth_ear_hole() translate([0, 0, HIRTH_ZP - 1]) cylinder(r = HIRTH_R + 0.25, h = 3.5, $fn = 96);

// ---------------- slider rack (user 2026-12-04) ----------------
// Two strips of cross ridges on the arm top, one each side of the slot, and matching
// V grooves cut up into each retainer base.  Tightening the knob seats the ridges in
// the grooves, so a retainer moves only in RACK_PITCH steps and cannot twist on its
// bolt.  Ridges sit on the arm (it prints top up); grooves go in the retainers (they
// print base down, and a groove is a 45 deg overhang where a ridge tip would be a
// point on the bed).  Each groove is the ridge grown by RACK_GAP, so the flat base
// around the strips bears flat on the arm top.
RK_TF = RACK_PITCH - 2 * RACK_H;       // crest flat (45 deg flanks, sharp valleys)
function rack_pts(k0, k1, below) = concat(
    [[(k0 - 0.5) * RACK_PITCH, -below]],
    [for (k = [k0 : k1]) each [[(k - 0.5) * RACK_PITCH, 0],
                               [k * RACK_PITCH - RK_TF / 2, RACK_H],
                               [k * RACK_PITCH + RK_TF / 2, RACK_H]]],
    [[(k1 + 0.5) * RACK_PITCH, 0], [(k1 + 0.5) * RACK_PITCH, -below]]);
// profile in the XZ plane (crests at x = k * RACK_PITCH), extruded across Y
module rack_bar(x0, x1, below, grow, wy) rotate([90, 0, 0]) linear_extrude(wy, center = true)
    offset(delta = grow) polygon(rack_pts(floor(x0 / RACK_PITCH) - 1, ceil(x1 / RACK_PITCH) + 1, below));
module rack_lanes_2d(x0, x1, clr) for (s = [-1, 1])
    translate([x0, s > 0 ? RACK_Y0 - clr : -RACK_Y0 - RACK_W - clr]) square([x1 - x0, RACK_W + 2 * clr]);
// arm frame: ridges stand on the arm top (z SPINE_H), rooted 0.3 into it
module arm_rack() intersection() {
    translate([0, 0, SPINE_H]) rack_bar(RACK_X0, ARM_L + ARM_TIP_W, 0.3, 0, 2 * (RACK_Y0 + RACK_W) + 2);
    translate([0, 0, SPINE_H - 1]) linear_extrude(RACK_H + 2) intersection() {
        offset(delta = -RACK_EDGE) arm_body_2d();
        rack_lanes_2d(RACK_X0, ARM_L + ARM_TIP_W, 0);
    }
}
// retainer frame: bolt at the origin, arm direction along +X, retainer base at z 0.
// R = this bolt's design radius from the pivot, so the grooves line up with the ridges.
module rack_cut(R) {
    f = R - RACK_PITCH * round(R / RACK_PITCH);
    intersection() {
        translate([-f, 0, 0]) rack_bar(-RACK_CUP_HALF_L - 2, RACK_CUP_HALF_L + 2, 1, RACK_GAP,
                                       2 * (RACK_Y0 + RACK_W) + 4);
        translate([0, 0, -2]) linear_extrude(RACK_H + 3)
            rack_lanes_2d(-RACK_CUP_HALF_L, RACK_CUP_HALF_L, RACK_LANE_CLR);
    }
}
// ca = [arm angle, bolt radius] from CUP_ARM (written by model.py)
module cup_rack_cut(b, ca) translate([b[0], b[1], 0]) rotate([0, 0, ca[0]]) rack_cut(ca[1]);

// ---------------- moving: spine (drone-frame style) with the four hinge ears ----------------
// Bar with a soft waist and a row of diamond windows (45 deg sides, print without support);
// the ear wings sit above the arm knuckles. Each ear has a spigot the knuckle turns on and a
// 1/4-20 bolt head captured on top; its shank points down through the spigot and knuckle into
// the rotating captive-nut knob (the knob clamps the knuckle to the ear).
PIVOTS = [[PX_F, PY_F], [-PX_F, PY_F], [PX_B, PY_B], [-PX_B, PY_B]];
function sp_hw(y) = (y <= WAIST_Y[0] || y >= WAIST_Y[1]) ? SP_HW
    : SP_HW - (SP_HW - SP_WAIST_HW) * (1 - cos(360 * (y - WAIST_Y[0]) / (WAIST_Y[1] - WAIST_Y[0]))) / 2;
module spine_bar_2d() {
    ys = concat([for (y = [SP_Y0 : 2 : SP_Y1 - E]) y], [SP_Y1]);
    round2d(4) polygon(concat([for (y = ys) [sp_hw(y), y]], [for (i = [len(ys) - 1 : -1 : 0]) [-sp_hw(ys[i]), ys[i]]]));
}
// swept wing: the ear hulled to a 32 mm root on the centre line. It crosses the bar's side at
// an angle; a tangent fillet there left zero-volume slivers at the bar/ear-layer seam
// The last WING_FLAT before the ear stays +-EAR_R wide: a folded arm's body starts 14 from its
// pivot, so it passes the wing 1 mm clear.
// Two hulls, not one: a single hull from the 32 mm root to the ear bulges past +-EAR_R. A short
// wing (rear) is a straight +-EAR_R band; its edge then crosses the bar square-on.
module ear_wing_2d(px, py) for (m = [0, 1]) mirror([m, 0]) {
    fx = px - WING_FLAT;
    if (fx <= SP_HW + 4) hull() {
        translate([px, py]) circle(r = EAR_R);
        translate([0, py - EAR_R]) square([1, 2 * EAR_R]);
    } else {
        hull() { translate([0, py - 16]) square([1, 32]); translate([fx, py - EAR_R]) square([1, 2 * EAR_R]); }
        hull() { translate([fx, py - EAR_R]) square([1, 2 * EAR_R]); translate([px, py]) circle(r = EAR_R); }
    }
}
// full-depth gusset under the wide front wing, stopping WING_FLAT short of the pivot so the
// knuckle swings clear
module front_gusset_2d() intersection() {
    ear_wing_2d(PX_F, PY_F);
    translate([-(PX_F - WING_FLAT), PY_F - 50]) square([2 * (PX_F - WING_FLAT), 100]);
}
module spine_hex_pads_2d() for (sx = [-1, 1]) for (sy = [F_SCREW_Y, R_SCREW_Y])
    translate([sx * 8, sy])
        circle(r = (SPINE_HEX_AF_MEASURED + SPINE_HEX_AF_CLEARANCE + SPINE_HEX_LEADIN_EXTRA)
                   / (2 * cos(30)) + SPINE_HEX_PAD_WALL + EDGE_R);
module spine_top_2d() union() {
    spine_bar_2d();
    ear_wing_2d(PX_F, PY_F);
    ear_wing_2d(PX_B, PY_B);
    spine_hex_pads_2d();
}
module spine_low_2d() union() { spine_bar_2d(); front_gusset_2d(); spine_hex_pads_2d(); }
module spine() difference() {
    union() {
        // prints upside down: the top face goes on the bed, so its edges are chamfered.
        // bar below the ears, ear layer (bar + wings) above: they meet flush at EAR_Z0, because
        // overlapping slabs whose outlines blend tangentially left zero-volume slivers
        translate([0, 0, SB]) slab(EAR_Z0 - SB, 0, EDGE_R) spine_low_2d();
        difference() {
            translate([0, 0, EAR_Z0]) slab(ST - EAR_Z0, EDGE_R, 0, cht = true) spine_top_2d();
            for (p = PIVOTS) translate([p[0], p[1], ARM_Z0]) hirth_ear_hole();
        }
        for (i = [0 : 3]) translate([PIVOTS[i][0], PIVOTS[i][1], ARM_Z0])
            rotate([0, 0, HINGE_PHASE[i]]) hirth_ear_plug();
        for (i = [0 : 3]) translate([PIVOTS[i][0], PIVOTS[i][1], ARM_Z0 + 1])
            cyl(d = SPIGOT_D, h = HIRTH_ZP + 1, chamfer1 = 0.6, anchor = BOTTOM);
    }
    for (p = PIVOTS) spine_hex_pocket(p[0], p[1], ST, ARM_Z0);
    // Four lug fasteners plus the four pivots above make all eight enlarged pockets.
    // lug bolts keep the stack they were bought for: their heads sit as deep as in a
    // SPINE_H_LUG_REF spine
    for (sx = [-1, 1]) for (sy = [F_SCREW_Y, R_SCREW_Y])
        spine_hex_pocket(sx * 8, sy, ST, SB, depth = SPINE_HEX_DEPTH + SPINE_H - SPINE_H_LUG_REF);
    for (i = [0 : WIN_N - 1]) translate([0, WIN_Y[0] + i * (WIN_Y[1] - WIN_Y[0]) / (WIN_N - 1), SB + SPINE_H / 2])
        rotate([0, 90, 0]) cylinder(d = WIN_D, h = 2 * SP_HW + 2, center = true, $fn = 4);
}

// Same-orientation fit coupon for the measured 10.9 mm hardware.  Test 0.1,
// 0.2, and 0.3 mm clearance per side before committing to another full spine.
module spine_hex_coupon() difference() {
    translate([-28, -10, 0]) cube([56, 20, 8]);
    for (i = [0 : 2])
        spine_hex_pocket(-16 + i * 16, 0, 8, 0,
                         SPINE_HEX_AF_MEASURED + 0.2 + i * 0.2);
}

// ---------------- moving: arm (local: pivot at origin, along +X, z 0 = ARM_Z0) ----------------
// tapered drone arm: knuckle under the ear, a window, the cup slot, a flute along each side
module arm_body_2d() hull() {
    translate([ARM_BODY_X0, -ARM_W / 2]) square([1, ARM_W]);
    translate([ARM_L, 0]) circle(d = ARM_TIP_W);
}
module arm_knuckle_2d() hull() { circle(r = EAR_R); translate([ARM_BODY_X0, -ARM_W / 2]) square([4, ARM_W]); }
module arm() difference() {
    union() {
        intersection() {
            slab(SPINE_H, 0, EDGE_R, chb = true) arm_knuckle_2d();
            hirth_cap(-1);
        }
        slab(SPINE_H, EDGE_R, EDGE_R, chb = true) arm_body_2d();
        arm_rack();
    }
    translate([0, 0, -1]) cylinder(d = KNUCKLE_BORE, h = SPINE_H + 2);
    hull() for (r = [ARM_SLOT_R0, ARM_SLOT_R1])
        translate([r, 0, -1]) cylinder(d = ARM_SLOT_W, h = SPINE_H + 2, $fn = 24);
    hull() { translate([25, 0, -1]) cylinder(d = 11, h = SPINE_H + 2); translate([37, 0, -1]) cylinder(d = 7, h = SPINE_H + 2); }
    translate([0, 0, SPINE_H / 2 - 2.5]) linear_extrude(5) intersection() {
        difference() { offset(delta = 1) arm_body_2d(); offset(delta = -1.2) arm_body_2d(); }
        translate([26, -50]) square([ARM_L - 34, 100]);
    }
}

// Hinge test pair (one ear + one knuckle with the arm's first window), printed like the
// real parts, to check the teeth mesh and hold with a real bolt and knob before reprinting.
module hinge_coupon_knuckle() intersection() {
    arm();
    translate([-EAR_R - 1, -ARM_W, -1]) cube([EAR_R + 1 + 43, 2 * ARM_W, SPINE_H + 2]);
}
module hinge_coupon_ear() difference() {
    top = SPINE_H + ARM_DROP;
    union() {
        difference() {
            translate([0, 0, HIRTH_ZP]) slab(top - HIRTH_ZP, EDGE_R, 0, cht = true)
                hull() { circle(r = EAR_R); translate([-45, -EAR_R]) square([1, 2 * EAR_R]); }
            hirth_ear_hole();
        }
        hirth_ear_plug();
        translate([0, 0, 1]) cyl(d = SPIGOT_D, h = HIRTH_ZP + 1, chamfer1 = 0.6, anchor = BOTTOM);
    }
    spine_hex_pocket(0, 0, SPINE_H + ARM_DROP, 0);
}

// Rack test pair: the arm's tip end (slot end included, so it stays one piece) from
// RACK_CPN_Z0 up, and a retainer pad with the real head pocket, floor and grooves.
// The short stack (arm piece + floor) lets a 1-1/4 in bolt reach the knob's full nut.
module rack_coupon_arm() translate([-RACK_CPN_X0, 0, -RACK_CPN_Z0]) intersection() {
    arm();
    translate([RACK_CPN_X0, -ARM_W, RACK_CPN_Z0]) cube([ARM_L + ARM_TIP_W, 2 * ARM_W, SPINE_H + 2]);
}
module rack_coupon_cup() difference() {
    slab(SHELF_T, 1, 1) hull() for (s = [-1, 1]) translate([s * 8, 0]) circle(r = 11);
    slider_head_pocket(0, 0, SHELF_T, 0);
    rack_cut(0);
}

// ---------------- moving: laptop retainers (local: laptop corner at origin, z 0 = arm top) ----------------
// The front pair are low port-clearing fins; the rear pair are deep adjustable
// scoops.  Each top-loaded 1/4-20 bolt passes through the arm slot to a rotating
// captive-nut knob below.  A 20 mm bearing pad surrounds every head pocket.
module cup_front_2d() union() {
    hull() {
        translate([-CUP_IN + 10, F_CUP_LEN - 10]) circle(r = 10);
        translate([-CUP_IN + 3, CUP_CLR + 3]) circle(r = 3);
        translate([CUP_CLR + WALL_T - 3, CUP_CLR + 3]) circle(r = 3);
        translate([CUP_CLR + WALL_T - 3, F_CUP_LEN - 3]) circle(r = 3);
    }
    translate(F_BOLT) circle(d = SLIDER_BOSS_D);
}
module cup_front_r() difference() {
    union() {
        slab(SHELF_T, 1, 1) cup_front_2d();
        // side wall: flat top over the first F_WALL_LEN, then a ramp down to the shelf before the ports
        intersection() {
            translate([CUP_CLR, 0, 0]) rotate([90, 0, 90]) linear_extrude(WALL_T) hull() {
                translate([CUP_CLR, 0]) square([1, SHELF_T + F_WALL_H - 1.5]);
                translate([CUP_CLR + 1.5, SHELF_T + F_WALL_H - 1.5]) circle(r = 1.5);
                translate([F_WALL_LEN - 2, SHELF_T + F_WALL_H - 2]) circle(r = 2);
                translate([F_WALL_LEN + 5, 0]) square([1, SHELF_T]);
            }
            linear_extrude(SHELF_T + F_WALL_H + 1) cup_front_2d();
        }
    }
    slider_head_pocket(F_BOLT[0], F_BOLT[1], SHELF_T, 0);
    cup_rack_cut(F_BOLT, CUP_ARM[0]);
}
function ease(t) = (1 - cos(180 * t)) / 2;
H_WALL = SHELF_T + LIP_GAP + 0.6;         // walls end inside the lip's bottom band (see the walls)
// wall height along one wall: SHELF_T + 6 at the far end s0, rising to full from s1 to the corner
module swoop2d(s0, s1) polygon(concat([[s0 - 1, 0], [s0 - 1, SHELF_T + 6]],
    [for (i = [0 : 16]) [s0 + (s1 - s0) * i / 16, SHELF_T + 6 + (H_WALL - SHELF_T - 6) * ease(i / 16)]],
    [[20, H_WALL], [20, 0]]));
module cup_back_2d() union() {
    hull() {
        translate([CUP_CLR + WALL_T - 6, CUP_CLR + WALL_T - 6]) circle(r = 6);
        translate([-CUP_IN + 3, CUP_CLR + WALL_T - 3]) circle(r = 3);
        translate([-CUP_IN + 10, -B_CUP_LEN + 10]) circle(r = 10);
        translate([CUP_CLR + WALL_T - 3, -B_CUP_LEN + 3]) circle(r = 3);
    }
    translate(B_BOLT) circle(d = SLIDER_BOSS_D);
}
module cup_back_r() difference() {
    union() {
        slab(SHELF_T, 1, 1) cup_back_2d();
        intersection() {
            // walls start 0.1 into the shelf's rounded top band and stop 0.6 into the lip's bottom band:
            // their outer faces never run alongside a near-identical slab wall (zero-volume slivers)
            translate([0, 0, SHELF_T - 0.9]) linear_extrude(H_WALL - SHELF_T + 0.9)
                difference() { cup_back_2d(); translate([-100, -100]) square([100 + CUP_CLR, 100 + CUP_CLR]); }
            translate([-50, 0, 0]) rotate([90, 0, 90]) linear_extrude(100) swoop2d(-B_CUP_LEN, -LIP_IN - 4);
            translate([0, 50, 0]) rotate([90, 0, 0]) linear_extrude(100) swoop2d(-CUP_IN, -LIP_IN - 2);
        }
        translate([0, 0, SHELF_T + LIP_GAP]) slab(LIP_T, 1.5, 1.5) intersection() {
            cup_back_2d();
            round2d(8) translate([-LIP_IN, -LIP_IN]) square([LIP_IN + 20, LIP_IN + 20]);
        }
    }
    slider_head_pocket(B_BOLT[0], B_BOLT[1], SHELF_T, 0);
    cup_rack_cut(B_BOLT, CUP_ARM[1]);
    translate([LIP_SCREW[0], LIP_SCREW[1], SHELF_T + LIP_GAP - E]) {
        cylinder(d = (NUT_AF + 0.3) / cos(30), h = NUT_H + 0.3, $fn = 6);
        cylinder(d = HOLE12, h = LIP_T + 1);
    }
}

// ---------------- hardware (local frames, axis = +Z) ----------------
// #8 knob: scalloped, bearing face at z h (top in the world, on the bed when printed). A #8
// socket head cap screw's knurled head presses into the pocket from below; its hex socket
// stays open for a key.
module knob8(floor) {
    h = floor + SHCS8_HEAD_H + 0.3;
    difference() {
        slab(h, 1.2, 1.2, cht = true) round2d(1) difference() {
            circle(d = KNOB8_D);
            for (i = [0 : 5]) rotate(i * 60 + 30) translate([KNOB8_D / 2 + 2.5, 0]) circle(r = 5);
        }
        translate([0, 0, -E]) cylinder(d = SHCS8_PRESS, h = h - floor + E, $fn = 48);
        translate([0, 0, -1]) cylinder(d = CLEAR_8, h = h + 2, $fn = 24);
    }
}

// Universal 1/4-20 captive-nut knob, used at all four arm hinges and all four
// sliding laptop retainers.  knob_q20_print() is deliberately
// written in print coordinates: the flat bearing face is z=0 on the bed, the
// nut drops into the open hex at KNOB_Q20_PAUSE_Z, and the bolt-tip well closes
// as self-supporting tapers.  knob_q20() flips it back into the assembly frame,
// where the bearing face is the top and the capped "teepee" points down.
module knob_q20_grip_2d() round2d(1) difference() {
    circle(d = KNOB_Q20_D);
    for (i = [0 : 5]) rotate(i * 60 + 30)
        translate([KNOB_Q20_D / 2 + 2.5, 0]) circle(r = 5);
}
module knob_q20_print() {
    nut_d = LUG_NUT_POCKET_AF / cos(30);
    taper_z1 = KNOB_Q20_PAUSE_Z + KNOB_Q20_CAPTURE_TAPER_H;
    assert(abs(KNOB_Q20_PAUSE_Z - (KNOB_Q20_FLOOR + KNOB_Q20_NUT_POCKET_H)) < 0.001,
           "knob nut pocket must end exactly at the pause height");
    assert(abs(KNOB_Q20_H - (KNOB_Q20_TIP_STRAIGHT_Z + KNOB_Q20_TIP_CONE_H + KNOB_Q20_CAP_H)) < 0.001,
           "knob height must equal straight well + cone + cap");
    difference() {
        union() {
            slab(KNOB_Q20_GRIP_H, 0, 1.0, cht = true) knob_q20_grip_2d();
            translate([0, 0, KNOB_Q20_TOWER_Z0])
                cylinder(d1 = KNOB_Q20_TOWER_BASE_D, d2 = KNOB_Q20_TOWER_TOP_D,
                         h = KNOB_Q20_H - KNOB_Q20_TOWER_Z0, $fn = 64);
        }
        // Bolt entry through the load-bearing floor.
        translate([0, 0, -E])
            cylinder(d = LUG_NUT_BORE, h = KNOB_Q20_FLOOR + 2 * E, $fn = 32);
        // The physically calibrated 11.3 AF pocket remains open at the pause.
        translate([0, 0, KNOB_Q20_FLOOR]) rotate([0, 0, LUG_NUT_ROT])
            cylinder(d = nut_d, h = KNOB_Q20_NUT_POCKET_H + E, $fn = 6);
        // Contract from the hex to the round tip well over 3 mm.  This retains
        // the nut with supported perimeter slopes instead of a flat bridge over metal.
        hull() {
            translate([0, 0, KNOB_Q20_PAUSE_Z - E]) rotate([0, 0, LUG_NUT_ROT])
                cylinder(d = nut_d, h = 2 * E, $fn = 6);
            translate([0, 0, taper_z1 - E])
                cylinder(d = KNOB_Q20_TIP_CAVITY_D, h = 2 * E, $fn = 32);
        }
        translate([0, 0, taper_z1 - E])
            cylinder(d = KNOB_Q20_TIP_CAVITY_D,
                     h = KNOB_Q20_TIP_STRAIGHT_Z - taper_z1 + 2 * E, $fn = 32);
        // A 45-degree internal tent closes the blind well; the final solid cap
        // hides the bolt completely without a long unsupported ceiling.
        translate([0, 0, KNOB_Q20_TIP_STRAIGHT_Z - E])
            cylinder(d1 = KNOB_Q20_TIP_CAVITY_D, d2 = 0.8,
                     h = KNOB_Q20_TIP_CONE_H + E, $fn = 32);
    }
}
module knob_q20()
    translate([0, 0, KNOB_Q20_H]) rotate([180, 0, 0]) knob_q20_print();

// Loose wing key: slides over a knob's tower from below, its socket keys on the six
// scallops, and two wings in one axial plane give a wing-nut pinch close to the axis.
// Print frame = use frame: z=0 is the rim that faces the arm (on the bed), wings point
// away from the arm.  The seat is a 45-degree cone so the socket ceiling needs no support
// and stops on the grip's square tower-side edge.
module knob_wing_2d() {
    hub_r = KNOB_Q20_D / 2 + KNOB_WING_CLR + KNOB_WING_WALL;
    c = [KNOB_WING_SPAN / 2 - KNOB_WING_TIP_R, KNOB_WING_H - KNOB_WING_TIP_R];
    hull() {
        translate([hub_r - 2, 0]) square([2, 1]);
        translate([hub_r - 2, KNOB_WING_H - 6]) square([2, 1]);
        translate(c) circle(r = KNOB_WING_TIP_R, $fn = 48);
    }
}
module knob_wing() {
    sock_r = KNOB_Q20_D / 2 + KNOB_WING_CLR;
    hub_r = sock_r + KNOB_WING_WALL;
    seat_h = sock_r - KNOB_WING_TOP_HOLE_D / 2;
    hub_h = KNOB_WING_SOCKET_H + seat_h + KNOB_WING_TOP_T;
    t = KNOB_WING_T;
    dimple_r = 20;
    c = [KNOB_WING_SPAN / 2 - KNOB_WING_TIP_R - 2, KNOB_WING_H - KNOB_WING_TIP_R - 2];
    // The bottom edge of each wing must stay self-supporting.
    tip_c = [KNOB_WING_SPAN / 2 - KNOB_WING_TIP_R, KNOB_WING_H - KNOB_WING_TIP_R];
    dx = tip_c[0] - hub_r; dz = tip_c[1];
    assert(atan2(dz, dx) - asin(KNOB_WING_TIP_R / sqrt(dx * dx + dz * dz)) >= 45,
           "wing underside is flatter than 45 degrees");
    difference() {
        union() {
            slab(hub_h, 1.0, 0.3, chb = true) circle(r = hub_r, $fn = 96);
            for (a = [0, 180]) rotate([0, 0, a]) minkowski() {
                rotate([90, 0, 0]) linear_extrude(t - 2, center = true)
                    offset(delta = -1) knob_wing_2d();
                sphere(r = 1, $fn = 12);
            }
        }
        // Socket keyed to the six scallops, with a flared lead-in at the rim.
        translate([0, 0, -E]) linear_extrude(KNOB_WING_SOCKET_H + 2 * E)
            offset(r = KNOB_WING_CLR) knob_q20_grip_2d();
        for (i = [0 : 5]) translate([0, 0, -E + i * KNOB_WING_LEADIN / 6])
            linear_extrude(KNOB_WING_LEADIN / 6 + 2 * E)
                offset(r = KNOB_WING_CLR + KNOB_WING_LEADIN * (1 - i / 6)) knob_q20_grip_2d();
        // 45-degree seat, then the hole the tower passes through.
        translate([0, 0, KNOB_WING_SOCKET_H])
            cylinder(r1 = sock_r, r2 = KNOB_WING_TOP_HOLE_D / 2, h = seat_h + E, $fn = 96);
        translate([0, 0, -1]) cylinder(d = KNOB_WING_TOP_HOLE_D, h = hub_h + 2, $fn = 96);
        // Shallow fingertip dishes on both faces of both wings.
        for (a = [0, 180], s = [-1, 1]) rotate([0, 0, a])
            translate([c[0], s * (t / 2 + dimple_r - KNOB_WING_DIMPLE), c[1]])
                sphere(r = dimple_r, $fn = 64);
    }
}
// rear axle: tip into the rear 608 at z 0, thread through the cheek, knob head.
// No shoulder: nothing fixed touches the rear inner ring, so the roll lock's clamp
// (rear lug pulled 0.2 onto the cheek) goes lug -> cheek and never through the balls.
// The rear 608 floats along the 7.95 tip; the front 608 is the locating bearing.
module axle_bolt() difference() {
    union() {
        cyl(d = STUB_D, h = AX_TIP + BRG_PROUD + AX_FLOAT + E, chamfer1 = 0.6, anchor = BOTTOM);
        translate([0, 0, AX_TIP + BRG_PROUD + AX_FLOAT]) m12_ext(R_CHEEK_T - AX_FLOAT);
        translate([0, 0, AX_TIP + BRG_PROUD + R_CHEEK_T - E]) knurl(SMALL_KNOB_D, AX_HEAD);
    }
    pin_hole(0, AX_TIP + BRG_PROUD + R_CHEEK_T + AX_HEAD);
}
// roll lock: thread through the arc slot into the rear lug's boss, knob head
module lock_bolt() difference() {
    union() {
        m12_ext(LK_THREAD);
        translate([0, 0, LK_THREAD - E]) knurl(SMALL_KNOB_D, LK_HEAD);
    }
    pin_hole(0, LK_THREAD + LK_HEAD);
}
// back-cup thumbscrew: pad at z 0, thread, knob
module thumbscrew() difference() {
    union() {
        cyl(d = 10, h = 2 + E, chamfer1 = 0.8, anchor = BOTTOM);
        translate([0, 0, 2]) m12_ext(30);
        translate([0, 0, 32 - E]) knurl(THUMB_KNOB_D, 8);
    }
    pin_hole(10, 30);
}
module lip_nut() threaded_nut(nutwidth = NUT_AF, id = 12, h = NUT_H, pitch = M12_PITCH, bevel = true,
                              $slop = THREAD_SLOP, anchor = BOTTOM);

// laptop stand-in for the clearance sweep (world frame): base box + screen hanging off the hinge
// sits 0.05 above the shelves so designed contacts read as clearance 0, not a sliver overlap
module laptop_dummy() translate([0, 0, 0.05]) union() {
    translate([-XE, YF, PAD_TOP]) cube([LAPTOP_W, LAPTOP_D, TB_PLACEHOLDER]);
    translate([-XE, YF - 1 - 6, PAD_TOP + TB_PLACEHOLDER - LAPTOP_D]) cube([LAPTOP_W, 6, LAPTOP_D]);
    translate([-XE, YF - 1 - E, PAD_TOP]) cube([LAPTOP_W, 1 + 2 * E, TB_PLACEHOLDER]);
}

// the user's arm head above the block (world frame), for the clearance sweep only: tongue,
// the pipe arcing back from its top (photo path), the hub and its bracket (hub width HUB_T)
module armhead_dummy() union() {
    // starts 2.5 above the block top: below that it is inside the block, which holds it by design
    translate([-TONGUE_HW, TONGUE_Y0, BLK_TOP + 2.5]) cube([2 * TONGUE_HW, BLK_Y1 - TONGUE_Y0, TONGUE_UP - 2.5]);
    for (i = [0 : len(PIPE_PTS) - 2]) hull() for (q = [PIPE_PTS[i], PIPE_PTS[i + 1]])
        translate([0, q[0], q[1]]) sphere(d = PIPE_D, $fn = 24);
    translate([-HUB_T / 2, TONGUE_Y0 + HUB_BACK, HUB_Z]) rotate([0, 90, 0]) cylinder(d = HUB_D, h = HUB_T);
    translate([-HUB_T / 2, BRACKET[0], BRACKET[2]]) cube([HUB_T, BRACKET[1] - BRACKET[0], BRACKET[3] - BRACKET[2]]);
}

// Real-size nut envelope for the motion sweep only.  The four instances are
// placed under the lug flanges by layout.py; this is not a printable part.
module lug_nut_dummy() rotate([0, 0, LUG_NUT_ROT])
    cylinder(d = LUG_NUT_HARDWARE_AF / cos(30), h = LUG_NUT_HARDWARE_H, $fn = 6);

// Real measured bolt-head envelope for the laptop clearance sweep only.  It
// is placed on the 3 mm slider floor by layout.py; this is not a printable part.
module slider_head_dummy() rotate([0, 0, 30])
    cylinder(d = SLIDER_HEAD_HARDWARE_AF / cos(30), h = SLIDER_HEAD_HARDWARE_H, $fn = 6);

// ---------------- dispatch ----------------
module part_by_name(PART) {
if (PART == "mount") mount();
else if (PART == "rear_cheek") rear_cheek();
else if (PART == "lug_front") lug(true);
else if (PART == "lug_rear") lug(false);
else if (PART == "spine") spine();
else if (PART == "spine_hex_coupon") spine_hex_coupon();
else if (PART == "arm") arm();
else if (PART == "hinge_coupon_knuckle") hinge_coupon_knuckle();
else if (PART == "hinge_coupon_ear") hinge_coupon_ear();
else if (PART == "rack_coupon_arm") rack_coupon_arm();
else if (PART == "rack_coupon_cup") rack_coupon_cup();
else if (PART == "cup_front_r") cup_front_r();
else if (PART == "cup_front_l") mirror([1, 0, 0]) cup_front_r();
else if (PART == "cup_back_r") cup_back_r();
else if (PART == "cup_back_l") mirror([1, 0, 0]) cup_back_r();
else if (PART == "knob_q20") knob_q20();
else if (PART == "knob_wing") knob_wing();
else if (PART == "knob8_hinge") knob8(KNOB8_FLOOR_HINGE);
else if (PART == "knob8_cup") knob8(KNOB8_FLOOR_CUP);
else if (PART == "axle_bolt") axle_bolt();
else if (PART == "lock_bolt") lock_bolt();
else if (PART == "thumbscrew") thumbscrew();
else if (PART == "lip_nut") lip_nut();
else if (PART == "laptop_dummy") laptop_dummy();
else if (PART == "armhead_dummy") armhead_dummy();
else if (PART == "lug_nut_dummy") lug_nut_dummy();
else if (PART == "slider_head_dummy") slider_head_dummy();
else if (PART == "echo") echo(SB = SB, ST = ST, PAD_TOP = PAD_TOP, BOSS = BOSS,
                              KN8 = [KN8_H_HINGE, KN8_H_CUP], AX_TIP = AX_TIP, LK_THREAD = LK_THREAD);
}
part_by_name(PART);
