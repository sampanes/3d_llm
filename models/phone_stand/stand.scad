// Phone stand with a toothed (Hirth) tilt hinge, the same tooth form as the laptop flip
// holder's arm hinges.  World frame: X right, Y back (the phone faces -Y), Z up, desk at
// z = 0.  The tilt axis runs along X through (AY, AZ).  The two tooth faces meet on the
// plane x = JX: the base's post (fin) lies at x < JX, the cradle's hub at x > JX.
//
// The cradle is modelled at tilt 90 (phone upright); model.py turns it about the axis for
// the other tilts.  Both tooth faces are separate identical DISCS that print flat, teeth
// up, and drop into teardrop-keyed pockets (teardrop point up, so the pockets print in
// the vertical faces of the post and the hub without supports).
include <BOSL2/std.scad>
include <output/params.scad>

$fn = 72;
E = 0.01;

// ---------------- derived ----------------
HZ_STEP = 360 / HIRTH_N;
HZ_S = 2 * sin(HZ_STEP / 4) * tan(HIRTH_FLANK);
DISC_LAND = DISC_POCKET + DISC_PROUD;          // disc bottom -> land plane
KEY_TIP = (DISC_KEY_R + DISC_CLR) * sqrt(2);   // pocket teardrop tip radius
FIN_T = HEAD_DEPTH + FIN_FLOOR + DISC_POCKET;  // fin face sits DISC_PROUD off the land plane
FIN_X0 = JX - DISC_PROUD - FIN_T;
FIN_X1 = JX - DISC_PROUD;
HUB_T = DISC_POCKET + HUB_FLOOR;
HUB_X0 = JX + DISC_PROUD;
HUB_X1 = HUB_X0 + HUB_T;                       // knob bearing face
CW2 = PH_W / 2 + CH_CLR + WALL;                // cradle outer half width
YC = AY - D_AX;                                // phone back = cradle contact plane
ZL = AZ - S_AX;                                // phone bottom = ledge top
HEAD_D = HEAD_AF / cos(30);

// ---------------- frames ----------------
// fin-side disc frame: local z -> +X, local y -> +Z (up), local x -> +Y
module fin_axis() translate([JX, AY, AZ]) multmatrix([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]]) children();
// hub-side disc frame (the same disc turned to face -X, key still up):
// local z -> -X, local y -> +Z, local x -> -Y
module hub_axis() translate([JX, AY, AZ]) multmatrix([[0, 0, -1, 0], [-1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]]) children();
// 2D (y, z) profile extruded along X from x0 to x1
module yz_extrude(x0, x1) translate([x0, 0, 0])
    multmatrix([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]]) linear_extrude(x1 - x0) children();

// ---------------- 2D helpers ----------------
module round2d(r) offset(r = r) offset(delta = -r) children();
module teardrop2d(r) hull() { circle(r = r); translate([0, r * sqrt(2) - 0.01]) square(0.02, center = true); }
// hex (vertex up) with a 45 deg roof, so a horizontal hex pocket prints without support
module hex_tear2d(af) { d = af / cos(30);
    hull() { rotate(90) circle(d = d, $fn = 6); translate([0, af / 2 / sqrt(3) + af / 2 - 0.01]) square(0.02, center = true); } }

// ---------------- Hirth face (from laptop_flip_holder/holder.scad) ----------------
// Solid from z_base up to a stepped sheet: teeth inside HIRTH_R (every facet through a point
// on the axis, so they mesh at every radius), a flat land at zp out to RL.  The tooth sheet
// sits HIRTH_GAP / 2 into the part and the peaks are cut back HIRTH_TRUNC, so the lands
// bear flat on flat and the teeth only index.  Valleys at angles k * HZ_STEP.
function hz_w(u) = 1 - abs(2 * u - 1);
function hz_dedupe(f) = [for (i = [0 : len(f) - 1]) if (f[i] != f[(i + 1) % len(f)]) f[i]];
module hirth_cap(z_base, zp, RL) {
    tr = HIRTH_TRUNC; R = HIRTH_R;
    dz = -HIRTH_GAP / 2;
    wc = 0.5 - dz / (HZ_S * R);
    u0 = [0, tr / 2, wc / 2, (1 - tr) / 2, 0.5, (1 + tr) / 2, 1 - wc / 2, 1 - tr / 2];
    us = deduplicate(sort(concat(u0, [for (u = u0) (u + 0.5) % 1])));
    m = len(us);
    n = HIRTH_N * m;
    ang = [for (k = [0 : HIRTH_N - 1]) for (u = us) (k + u) * HZ_STEP];
    zt = [for (k = [0 : HIRTH_N - 1]) for (u = us) zp + dz + HZ_S * R * (min(hz_w(u), 1 - tr) - 0.5)];
    cross = [for (i = [0 : n - 1]) abs(zt[i] - zp) < 1e-9];
    fpos = [for (i = [0 : n - 1]) if (!cross[i]) i];
    frank = [for (i = [0 : n - 1]) len([for (j = fpos) if (j < i) j])];
    ring = function(r, z) [for (i = [0 : n - 1]) [r * cos(ang[i]), r * sin(ang[i]), z]];
    T = [for (i = [0 : n - 1]) [R * cos(ang[i]), R * sin(ang[i]), zt[i]]];
    F = [for (i = fpos) [R * cos(ang[i]), R * sin(ang[i]), zp]];
    nf = len(F);
    pts = concat(T, F, ring(RL, zp), ring(RL, z_base), [[0, 0, zp + dz], [0, 0, z_base]]);
    t = function(i) i % n;
    f = function(i) cross[i % n] ? i % n : n + frank[i % n];
    l = function(i) n + nf + i % n;
    mm = function(i) 2 * n + nf + i % n;
    A = 3 * n + nf;
    D = A + 1;
    faces = concat(
        [for (i = [0 : n - 1]) [A, t(i + 1), t(i)]],
        [for (i = [0 : n - 1]) hz_dedupe([t(i), t(i + 1), f(i + 1), f(i)])],
        [for (i = [0 : n - 1]) [f(i), f(i + 1), l(i + 1), l(i)]],
        [for (i = [0 : n - 1]) [l(i), l(i + 1), mm(i + 1), mm(i)]],
        [for (i = [0 : n - 1]) [D, mm(i), mm(i + 1)]]);
    polyhedron(pts, faces, convexity = 10);
}

// ---------------- tooth disc (print frame: bottom on the bed, teeth up) ----------------
// Teardrop key below the face (point = local +Y), tooth land DISC_PROUD above the face.
// DISC_PHASE turns the teeth against the key so that, with both discs keyed point-up,
// the hinge meshes at tilt 90 (and every HZ_STEP from there).
module disc() difference() {
    union() {
        rotate([0, 0, DISC_PHASE]) hirth_cap(0, DISC_LAND, HIRTH_LAND_R);
        // key is a ring outside the teeth: a full disc here would fill the tooth valleys
        linear_extrude(DISC_POCKET - 0.1) difference() { teardrop2d(DISC_KEY_R); circle(r = HIRTH_LAND_R - 1); }
    }
    translate([0, 0, -1]) cylinder(d = BOLT_BORE, h = DISC_LAND + 3, $fn = 40);
    // small chamfer on the bed edge of the bore against elephant foot
    translate([0, 0, -E]) cylinder(d1 = BOLT_BORE + 1.2, d2 = BOLT_BORE, h = 0.6, $fn = 40);
}
module disc_pocket() translate([0, 0, -E]) linear_extrude(DISC_LAND + 1.5) teardrop2d(DISC_KEY_R + DISC_CLR);
module bolt_bore(z0, h) translate([0, 0, z0]) linear_extrude(h) teardrop2d(BOLT_BORE / 2);

// ---------------- base: foot + post (fin) ----------------
function bez(p0, p1, p2, t) = (1 - t) * (1 - t) * p0 + 2 * (1 - t) * t * p1 + t * t * p2;
NECK_P0 = [AY, AZ];
NECK_P1 = [AY + NECK_DY + 8, AZ * 0.5];
NECK_P2 = [AY + NECK_DY, 0];
module fin2d() union() {
    hull() {
        translate([AY, AZ]) circle(r = FIN_HEAD_R);
        translate([AY, AZ + KEY_TIP + 3]) circle(r = 1);
        // fill under the head's front so it does not overhang the neck (prints upright)
        translate(bez(NECK_P0, NECK_P1, NECK_P2, 0.3)) circle(r = NECK_R_TOP + (NECK_R_BOT - NECK_R_TOP) * 0.3);
    }
    n = 14;
    for (i = [0 : n - 1]) hull() for (j = [i, i + 1]) {
        t = j / n;
        translate(bez(NECK_P0, NECK_P1, NECK_P2, t)) circle(r = NECK_R_TOP + (NECK_R_BOT - NECK_R_TOP) * t);
    }
}
module foot2d() translate([0, (FOOT_Y0 + FOOT_Y1) / 2])
    offset(r = FOOT_CORNER) square([FOOT_W - 2 * FOOT_CORNER, FOOT_Y1 - FOOT_Y0 - 2 * FOOT_CORNER], center = true);
module foot() hull() {
    linear_extrude(FOOT_T - FOOT_EDGE) foot2d();
    linear_extrude(FOOT_T) offset(delta = -FOOT_EDGE) foot2d();
}
// flare where the fin meets the foot
module fin_root() {
    cy = AY + NECK_DY; r = NECK_R_BOT;
    hull() {
        translate([FIN_X0 - 7, cy - r - 4, FOOT_T - E]) cube([FIN_T + 14, 2 * r + 8, 0.01]);
        translate([FIN_X0, cy - r, FOOT_T + 9]) cube([FIN_T, 2 * r, 0.01]);
    }
}
module base_csg() difference() {
    union() {
        foot();
        intersection() {
            yz_extrude(FIN_X0, FIN_X1) fin2d();
            translate([-200, -200, 0]) cube([400, 400, 400]);
        }
        fin_root();
    }
    // tooth disc pocket in the fin face (point up)
    fin_axis() translate([0, 0, -DISC_LAND]) disc_pocket();
    // bolt bore and the hex head pocket on the outer face (vertex up + 45 deg roof)
    fin_axis() bolt_bore(-FIN_T - 5, FIN_T + 10);
    fin_axis() translate([0, 0, -DISC_PROUD - FIN_T - 1]) linear_extrude(HEAD_DEPTH + 1) hex_tear2d(HEAD_AF);
    // lead-in chamfer on the hex pocket mouth
    fin_axis() translate([0, 0, -DISC_PROUD - FIN_T - E]) linear_extrude(0.6, scale = HEAD_AF / (HEAD_AF + 1.2))
        hex_tear2d(HEAD_AF + 1.2);
}

// ---------------- cradle (modelled at tilt 90) ----------------
module phone2d(c = 0) translate([0, YC - PH_T / 2])
    offset(r = PH_R + c) square([PH_W - 2 * PH_R, PH_T - 2 * PH_R], center = true);
module shell2d(c = CH_CLR) round2d(1.5) union() {
    offset(r = WALL) phone2d(c);
    cw = PH_W / 2 + c + WALL;
    translate([-cw, YC - PH_T / 2]) square([2 * cw, PH_T / 2 + BACK_T]);
}
module front_open2d() translate([-(PH_W / 2 - PH_LIP), YC - PH_T - 20]) square([2 * (PH_W / 2 - PH_LIP), 20 + PH_T / 2]);
module rail2d(c = CH_CLR) round2d(0.5) difference() { shell2d(c); phone2d(c); front_open2d(); }
module ring2d(c = CH_CLR) round2d(0.5) difference() { shell2d(c); phone2d(c); }
// bottom lip across the front opening: 0.05 inside the rail walls where it overlaps them, so no
// two extrusions share a wall (coincident walls left zero-volume slivers)
module lipfill2d(c = CH_CLR) intersection() {
    offset(delta = -0.05) ring2d(c);
    translate([-(PH_W / 2 - PH_LIP + 1), YC - PH_T - 20]) square([2 * (PH_W / 2 - PH_LIP + 1), 20 + PH_T / 2]);
}
module plate2d() offset(delta = -0.05) difference() {
    intersection() { shell2d(); translate([-CW2 - 1, YC]) square([2 * CW2 + 2, BACK_T + 2]); }
    phone2d(CH_CLR);
}
module spk2d() translate([-SPK_W / 2, YC - PH_T + SPK_EDGE]) square([SPK_W, PH_T - 2 * SPK_EDGE]);
module window2d() round2d(2) polygon([[0, -WIN_H / 2], [WIN_W / 2, 0], [0, WIN_H / 2], [-WIN_W / 2, 0]]);
module stalk2d() {
    yb = YC + BACK_T - 1;
    zl = max(ZL, AZ - HUB_R - (AY - yb) - 1);
    hull() {
        translate([AY, AZ]) circle(r = HUB_R);
        translate([AY, AZ + KEY_TIP + 3]) circle(r = 1);
        translate([yb, zl]) square([1, AZ + STALK_TOP - zl]);
    }
}
ARC_R = (CW2 * CW2 + ARCH * ARCH) / (2 * ARCH);
module cradle_csg() difference() {
    union() {
        intersection() {
            union() {
                translate([0, 0, ZL - FLOOR_T]) linear_extrude(FLOOR_T) difference() { shell2d(); spk2d(); }
                translate([0, 0, ZL]) linear_extrude(PH_LIP) lipfill2d();
                // side rails stop under the phone's buttons; their tops slope down to the front
                intersection() {
                    translate([0, 0, ZL]) linear_extrude(RAIL_H) rail2d();
                    translate([0, YC, ZL + RAIL_H]) rotate([atan(RAIL_DROP / (PH_T + CH_CLR + WALL)), 0, 0])
                        translate([-200, -200, -400]) cube([400, 400, 400]);
                }
                // above the rails only the flat back plate goes on (camera bump starts higher)
                translate([0, 0, ZL]) linear_extrude(PLATE_H) plate2d();
            }
            // arched top
            translate([0, 0, ZL + PLATE_H - ARC_R]) rotate([90, 0, 0]) cylinder(r = ARC_R, h = 400, center = true, $fn = 360);
        }
        yz_extrude(HUB_X0, HUB_X1) stalk2d();
    }
    // back windows
    for (sx = [-1, 1]) for (z = WIN_Z) translate([sx * WIN_X, YC - 1, ZL + z]) rotate([-90, 0, 0])
        linear_extrude(BACK_T + 2) rotate(0) mirror([0, 1]) window2d();
    hub_axis() translate([0, 0, -DISC_LAND]) disc_pocket();
    hub_axis() bolt_bore(-HUB_T - 5, HUB_T + 10);
}


// ---------------- organic switch + exact feature solids for organic.py ----------------
module base() if (ORGANIC > 0) import(str(ORG_DIR, "/base_org.stl"), convexity = 10); else base_csg();
module cradle() if (ORGANIC > 0) import(str(ORG_DIR, "/cradle_org.stl"), convexity = 10); else cradle_csg();
module base_cut() union() {
    fin_axis() translate([0, 0, -DISC_LAND]) disc_pocket();
    fin_axis() bolt_bore(-FIN_T - 40, FIN_T + 45);
    fin_axis() translate([0, 0, -DISC_PROUD - FIN_T - 40]) linear_extrude(HEAD_DEPTH + 40) hex_tear2d(HEAD_AF);
}
module cradle_cut() union() {
    translate([0, 0, ZL]) linear_extrude(300) phone2d(CH_CLR);
    translate([0, 0, ZL + PH_LIP]) linear_extrude(300) front_open2d();
    translate([0, 0, ZL - FLOOR_T - 1]) linear_extrude(FLOOR_T + 2) spk2d();
    hub_axis() translate([0, 0, -DISC_LAND]) disc_pocket();
    hub_axis() bolt_bore(-HUB_T - 40, HUB_T + 45);
    translate([HUB_X1, AY, AZ]) rotate([0, 90, 0]) cylinder(r = KNOB_Q20_D / 2 + 2, h = 80);
    translate([JX + DISC_PROUD - 80, AY, AZ]) rotate([0, 90, 0]) cylinder(r = ORG_FIN_CLEAR_R, h = 80);
}
module cradle_keep() intersection() {
    translate([-300, -300, ZL - FLOOR_T]) cube([600, 600, 600]);
    union() {
        // rails zone: under the sloped rail-top plane
        translate([0, YC, ZL + RAIL_H]) rotate([atan(RAIL_DROP / (PH_T + CH_CLR + WALL)), 0, 0])
            translate([-200, -200, -400]) cube([400, 400, 400]);
        // plate zone: behind the phone back, under the arch
        intersection() {
            translate([-200, YC, -100]) cube([400, 300, 600]);
            translate([0, 0, ZL + PLATE_H - ARC_R]) rotate([90, 0, 0]) cylinder(r = ARC_R, h = 600, center = true, $fn = 360);
        }
        translate([HUB_X0, -300, AZ - 60]) cube([HUB_X1 - HUB_X0, 600, 60 + 26]);
    }
}

// ---------------- knob (identical to the laptop holder's gold knob) ----------------
module knob_q20_grip_2d() round2d(1) difference() {
    circle(d = KNOB_Q20_D);
    for (i = [0 : 5]) rotate(i * 60 + 30) translate([KNOB_Q20_D / 2 + 2.5, 0]) circle(r = 5);
}
module kslab(h, rb) {   // chamfered bed edge, as holder.scad slab(h, 0, rb, chb = true)
    n = 6;
    translate([0, 0, rb - E]) linear_extrude(h - rb + E) children();
    for (i = [1 : n]) translate([0, 0, rb - rb * i / n - E])
        linear_extrude(rb / n + 2 * E) offset(delta = -rb * i / n) children();
}
module knob_q20_print() {
    nut_d = LUG_NUT_POCKET_AF / cos(30);
    taper_z1 = KNOB_Q20_PAUSE_Z + KNOB_Q20_CAPTURE_TAPER_H;
    difference() {
        union() {
            kslab(KNOB_Q20_GRIP_H, 1.0) knob_q20_grip_2d();
            translate([0, 0, KNOB_Q20_TOWER_Z0])
                cylinder(d1 = KNOB_Q20_TOWER_BASE_D, d2 = KNOB_Q20_TOWER_TOP_D,
                         h = KNOB_Q20_H - KNOB_Q20_TOWER_Z0, $fn = 64);
        }
        translate([0, 0, -E]) cylinder(d = LUG_NUT_BORE, h = KNOB_Q20_FLOOR + 2 * E, $fn = 32);
        translate([0, 0, KNOB_Q20_FLOOR]) rotate([0, 0, LUG_NUT_ROT])
            cylinder(d = nut_d, h = KNOB_Q20_NUT_POCKET_H + E, $fn = 6);
        hull() {
            translate([0, 0, KNOB_Q20_PAUSE_Z - E]) rotate([0, 0, LUG_NUT_ROT]) cylinder(d = nut_d, h = 2 * E, $fn = 6);
            translate([0, 0, taper_z1 - E]) cylinder(d = KNOB_Q20_TIP_CAVITY_D, h = 2 * E, $fn = 32);
        }
        translate([0, 0, taper_z1 - E])
            cylinder(d = KNOB_Q20_TIP_CAVITY_D, h = KNOB_Q20_TIP_STRAIGHT_Z - taper_z1 + 2 * E, $fn = 32);
        translate([0, 0, KNOB_Q20_TIP_STRAIGHT_Z - E])
            cylinder(d1 = KNOB_Q20_TIP_CAVITY_D, d2 = 0.8, h = KNOB_Q20_TIP_CONE_H + E, $fn = 32);
    }
}

// ---------------- assembly pieces (world frame, cradle-side ones at tilt 90) ----------------
module fin_disc_asm() fin_axis() translate([0, 0, -DISC_LAND]) disc();
module hub_disc_asm() hub_axis() translate([0, 0, -DISC_LAND]) disc();
module knob_asm() translate([HUB_X1, AY, AZ]) rotate([0, 90, 0]) knob_q20_print();
module bolt_asm(len) translate([FIN_X0 + HEAD_DEPTH - 4.5, AY, AZ]) rotate([0, 90, 0]) union() {
    rotate(30) cylinder(d = 10.9 / cos(30), h = 4.5, $fn = 6);
    cylinder(d = 6.35, h = 4.5 + len, $fn = 24);
}
module phone_dummy() translate([0, 0, ZL]) linear_extrude(PH_L_DUMMY) phone2d(0);

// ---------------- fit test pieces (print orientation) ----------------
// Bottom 14 mm of the cradle channel (floor, lips, rails) at clearance c, label on the back.
module test_channel(c) difference() {
    union() {
        translate([0, 0, ZL - FLOOR_T]) linear_extrude(FLOOR_T) difference() { shell2d(c); spk2d(); }
        translate([0, 0, ZL]) linear_extrude(PH_LIP) lipfill2d(c);
        translate([0, 0, ZL]) linear_extrude(TEST_CH_H) rail2d(c);
    }
    translate([0, YC + BACK_T - 0.6, ZL + TEST_CH_H / 2 + 1]) rotate([90, 0, 180])
        linear_extrude(1) text(str(c), size = 5, halign = "center", valign = "center");
}
// Head of the post: disc pocket + hex head pocket, printed upright like the base.
module test_post() intersection() {
    base();
    translate([FIN_X0 - 1, AY - TEST_POST_R, AZ - TEST_POST_R]) cube([FIN_T + 2, 2 * TEST_POST_R, 2 * TEST_POST_R + 8]);
}
// Cradle hub + stalk, laid on its knob face (pocket up): with test_post, two discs, a bolt
// and a gold knob it is a working hinge.
module test_hub() rotate([0, 90, 0]) intersection() {
    cradle();
    translate([HUB_X0 - 1, YC + BACK_T - 1, AZ - 45]) cube([HUB_T + 2, AY - YC + 25, 70]);
}

module part_by_name(p) {
    if (p == "base") base();
    else if (p == "base_cut") base_cut();
    else if (p == "cradle_cut") cradle_cut();
    else if (p == "cradle_keep") cradle_keep();
    else if (p == "cradle") cradle();
    else if (p == "disc") disc();
    else if (p == "knob_q20") knob_q20_print();
    else if (p == "fin_disc_asm") fin_disc_asm();
    else if (p == "hub_disc_asm") hub_disc_asm();
    else if (p == "knob_asm") knob_asm();
    else if (p == "bolt_asm") bolt_asm(31.75);
    else if (p == "phone_dummy") phone_dummy();
    else if (p == "test_channel_03") test_channel(0.3);
    else if (p == "test_channel_06") test_channel(0.6);
    else if (p == "test_channel_10") test_channel(1.0);
    else if (p == "test_post") test_post();
    else if (p == "test_hub") test_hub();
    else t_part_by_name(p);
}

include <tactical.scad>
