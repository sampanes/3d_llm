// Tactical style: hard-surface parts around the same hinge, phone channel and tilt range as
// stand.scad (included from there; uses its derived values and mechanism modules).
//   base   black, prints UPSIDE DOWN: the deck lies on the textured plate and its gold topo
//          lines are the first layer (t_base_inlay), so the colour swap happens once
//   arm    black, prints FLAT on its outer face; tenon + 2 x #8-32 screws into captive nuts
//   cradle brown, prints upright; bevelled frame, slanted windows, topo relief on the back
//   knob   gold, knurled, mountain mark on the end; studs gold (press-in); pads black (glue-in)
// Every edge bevel is an exact 45 deg roof (needs --enable=roof).
include <output/gen/topo.scad>

// ---------------- derived ----------------
T_ARM_X1 = FIN_X1;                       // tooth face of the arm
T_ARM_X0 = FIN_X1 - T_ARM_T;             // outer face (on the bed when printing)
T_HEX_X1 = FIN_X0 + HEAD_DEPTH;          // bolt head bearing face, same bolt stack as before
T_TEN_X0 = T_ARM_X0;                     // tenon flush with the outer face (prints flat)
T_TEN_X1 = T_ARM_X1 - T_TENON_IN;
T_TEN_XC = (T_TEN_X0 + T_TEN_X1) / 2;
T_TEN_Y0 = T_ARM_PTS[0][0] + T_TENON_END;
T_TEN_Y1 = T_ARM_PTS[1][0] - T_TENON_END;
T_MORT_Z = T_BASE_H - T_TENON_D;         // mortise floor
T_NUT_Z = T_MORT_Z + T_NUT_ZOFF;         // nut centre height
ZB = ZL - FLOOR_T;                       // cradle bottom
ZT = ZL + PLATE_H;                       // cradle top
YF = YC - PH_T - CH_CLR - WALL;          // cradle front face
YB = YC + BACK_T;                        // cradle plate back face

// ---------------- bevelled prisms ----------------
// children (2D) extruded z 0..h, 45 deg bevel c0 on the bottom edges and c1 on the top edges
module cprism(h, c0, c1) intersection() {
    translate([-1e3, -1e3, 0]) cube([2e3, 2e3, h]);
    union() {
        translate([0, 0, c0 > 0 ? c0 : -1]) linear_extrude(h - (c0 > 0 ? c0 : -1) - (c1 > 0 ? c1 : -1)) children();
        if (c1 > 0) translate([0, 0, h - c1]) roof(method = "straight") children();
        if (c0 > 0) translate([0, 0, c0]) mirror([0, 0, 1]) roof(method = "straight") children();
    }
}
// the same for a CONVEX outline, as a hull of offset slices (roof() degenerates on long arcs)
module cprism_hull(h, c0, c1) hull() {
    linear_extrude(0.01) offset(delta = -c0) children();
    translate([0, 0, c0]) linear_extrude(h - c0 - c1) children();
    translate([0, 0, h - 0.01]) linear_extrude(0.01) offset(delta = -c1) children();
}
module yz_cprism_hull(x0, x1, c0, c1) translate([x0, 0, 0])
    multmatrix([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]]) cprism_hull(x1 - x0, c0, c1) children();
// (y, z) profile along X from x0 to x1, bevels c0 at x0 and c1 at x1
module yz_cprism(x0, x1, c0, c1) translate([x0, 0, 0])
    multmatrix([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]]) cprism(x1 - x0, c0, c1) children();
// (x, z) profile along Y from y0 to y1, bevels cf at y0 (front) and cb at y1 (back)
module xz_cprism(y0, y1, cf, cb) translate([0, y1, 0])
    multmatrix([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]]) cprism(y1 - y0, cb, cf) children();
module xz_extrude(y0, y1) translate([0, y1, 0])   // plain (no roof), same frame as xz_cprism
    multmatrix([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]]) linear_extrude(y1 - y0) children();
// convex 2D (x, z) cutter through y0..y1, flared by c at y1 (a bevelled hole rim)
module xz_flared_cut(y0, y1, c) {
    xz_extrude(y0, y1 - c + 0.01) children();
    hull() {
        xz_extrude(y1 - c, y1 - c + 0.01) children();
        xz_extrude(y1 + 1, y1 + 1.01) offset(delta = c + 1) children();
    }
}

// ---------------- base (use frame) ----------------
module t_oct2d(d = 0) offset(delta = -d) let(w = T_BASE_W / 2, y0 = T_BASE_Y0, y1 = T_BASE_Y1, c = T_BASE_C)
    polygon([[-w + c, y0], [w - c, y0], [w, y0 + c], [w, y1 - c], [w - c, y1], [-w + c, y1], [-w, y1 - c], [-w, y0 + c]]);
module t_band(z0, d0, z1, d1) hull() {
    translate([0, 0, z0]) linear_extrude(0.01) t_oct2d(d0);
    translate([0, 0, z1 - 0.01]) linear_extrude(0.01) t_oct2d(d1);
}
T_DECK_D = T_BASE_PROF[len(T_BASE_PROF) - 1][1];   // inset of the flat deck top
module t_base_shape() for (i = [0 : len(T_BASE_PROF) - 2])
    t_band(T_BASE_PROF[i][0], T_BASE_PROF[i][1], T_BASE_PROF[i + 1][0], T_BASE_PROF[i + 1][1]);
module t_mortise2d(grow = 0) translate([T_TEN_X0 - T_TENON_CLR - grow, T_TEN_Y0 - T_TENON_CLR - grow])
    square([T_TEN_X1 - T_TEN_X0 + 2 * (T_TENON_CLR + grow), T_TEN_Y1 - T_TEN_Y0 + 2 * (T_TENON_CLR + grow)]);
function t_base_studs() = let(x = T_BASE_STUD[0], f = T_BASE_STUD[1], b = T_BASE_STUD[2])
    [[-x, f], [x, f], [-x, b], [x, b]];
function t_feet() = let(x = T_FEET[0], f = T_FEET[1], b = T_FEET[2]) [[-x, f], [x, f], [-x, b], [x, b]];
// arm footprint on the deck (the beam's bottom edge, full arm thickness)
module t_arm_foot2d(grow = 0) translate([T_ARM_X0 - grow, T_ARM_PTS[0][0] - grow])
    square([T_ARM_T + 2 * grow, T_ARM_PTS[1][0] - T_ARM_PTS[0][0] + 2 * grow]);
module t_band2d(g0, g1) difference() { offset(delta = -g0) children(); offset(delta = -g1) children(); }
DB0 = T_DECK_D + T_DECK_BORDER[0];
DB1 = DB0 + T_DECK_BORDER[1];
module t_deck_field2d() difference() {
    t_oct2d(DB1 + T_INLAY_MARGIN);
    t_arm_foot2d(T_ROOT_FRAME[0] + T_ROOT_FRAME[1] + T_INLAY_MARGIN);
    for (p = t_base_studs()) translate(p) circle(d = T_STUD_HEAD_D + 2 * T_INLAY_MARGIN, $fn = 32);
}
module t_label_box2d(l) translate([l[0], l[1]]) rotate(l[2])
    square([len(l[3]) * T_LABEL_SIZE * 0.68 + 2.4, T_LABEL_SIZE + 2.0], center = true);
module t_label2d(l) translate([l[0], l[1]]) rotate(l[2])
    text(l[3], size = T_LABEL_SIZE, font = "Liberation Sans:style=Bold", halign = "center", valign = "center");
module t_inlay2d() union() {
    intersection() {
        difference() { topo_deck_raw2d(); for (l = TOPO_DECK_LABELS) t_label_box2d(l); }
        t_deck_field2d();
    }
    for (l = TOPO_DECK_LABELS) t_label2d(l);
    // border just inside the deck bevel, and a frame round the arm's root
    difference() { t_oct2d(DB0); t_oct2d(DB1); }
    difference() { t_arm_foot2d(T_ROOT_FRAME[0] + T_ROOT_FRAME[1]); t_arm_foot2d(T_ROOT_FRAME[0]); }
}
// one long grip slot: v-shaped ends and roof so it prints either way up
module t_grip_slot(len) hull() {
    translate([-len / 2, -0.01, T_GRIP_Z[0]]) cube([len, 0.02, T_GRIP_Z[1] - T_GRIP_Z[0]]);
    translate([-len / 2 + T_GRIP_D, T_GRIP_D, T_GRIP_Z[0] + T_GRIP_D])
        cube([len - 2 * T_GRIP_D, 0.02, T_GRIP_Z[1] - T_GRIP_Z[0] - 2 * T_GRIP_D]);
}
module t_grip_ribs(len) for (s = [-len / 2 + T_GRIP_D + 1.2 : T_GRIP_PITCH : len / 2 - T_GRIP_D - 1.2])
    translate([s, T_GRIP_D - 0.6, 0]) rotate([0, 0, 45]) translate([-0.45, -0.45, T_GRIP_Z[0]])
        cube([0.9, 0.9, T_GRIP_Z[1] - T_GRIP_Z[0]]);
module t_grip_cut(len) difference() { t_grip_slot(len); t_grip_ribs(len); }
module t_base_solid() difference() {
    t_base_shape();
    // mortise with a lead-in at the deck
    translate([0, 0, T_MORT_Z]) linear_extrude(T_TENON_D + 1) t_mortise2d();
    hull() {
        translate([0, 0, T_BASE_H - 0.6]) linear_extrude(0.01) t_mortise2d();
        translate([0, 0, T_BASE_H + 0.01]) linear_extrude(0.01) t_mortise2d(0.6);
    }
    // #8-32 screws up into the tenon nuts: clearance + counterbore from below
    for (y = T_NUT_Y) translate([T_TEN_XC, y, 0]) {
        translate([0, 0, -1]) cylinder(d = T_SCREW_CLR, h = T_MORT_Z + 2, $fn = 24);
        translate([0, 0, -1]) cylinder(d = T_SCREW_CB_D, h = T_SCREW_CB_H + 1, $fn = 40);
    }
    // grip slots: both sides and the front
    for (sx = [-1, 1]) translate([sx * T_BASE_W / 2, (T_BASE_Y0 + T_BASE_Y1) / 2 + T_GRIP_SIDE_DY, 0])
        rotate([0, 0, sx > 0 ? 90 : -90]) t_grip_cut(T_GRIP_SIDE_L);
    translate([0, T_BASE_Y0, 0]) t_grip_cut(T_GRIP_FRONT_L);
    // stud holes in the deck, rubber feet recesses underneath
    for (p = t_base_studs()) translate([p[0], p[1], T_BASE_H - T_STUD_HOLE_DEPTH]) cylinder(d = T_STUD_HOLE_D, h = T_STUD_HOLE_DEPTH + 1, $fn = 24);
    for (p = t_feet()) translate([p[0], p[1], -1]) cylinder(d = T_FOOT_D, h = T_FOOT_H + 1, $fn = 48);
}
module t_inlay_w() translate([0, 0, T_BASE_H - T_INLAY_H]) linear_extrude(T_INLAY_H) t_inlay2d();
module t_base_w() difference() {
    t_base_solid();
    translate([0, 0, T_BASE_H - T_INLAY_H]) linear_extrude(T_INLAY_H + 1) t_inlay2d();
}
module t_base_flip() multmatrix([[1, 0, 0, 0], [0, -1, 0, 0], [0, 0, -1, T_BASE_H], [0, 0, 0, 1]]) children();

// ---------------- arm (use frame) ----------------
module t_arm_beam2d() polygon(T_ARM_PTS);
module t_arm_outline2d() offset(delta = -T_ARM_FILLET) offset(r = T_ARM_FILLET) union() {
    translate([AY, AZ]) circle(r = T_HEAD_R);
    t_arm_beam2d();
}
module t_arm_windows2d() offset(r = T_WIN_R) offset(delta = -T_WIN_R) difference() {
    intersection() {
        offset(delta = -T_ARM_WEB) t_arm_beam2d();
        translate([-100, T_BASE_H]) square([300, 300]);
    }
    translate([AY, AZ]) circle(r = T_HEAD_R + T_ARM_WEB - 2);
    for (z = T_ARM_STRUTS) translate([-100, z - T_ARM_STRUT_W / 2]) square([300, T_ARM_STRUT_W]);
    translate([-100, T_BASE_H - 50]) square([300, 50 + T_ARM_WEB]);
}
module t_arm_solid() difference() {
    union() {
        yz_cprism(T_ARM_X0, T_ARM_X1, T_ARM_CHAMF, T_ARM_CHAMF) difference() { t_arm_outline2d(); t_arm_windows2d(); }
        translate([T_TEN_X0, T_TEN_Y0, T_MORT_Z]) cube([T_TEN_X1 - T_TEN_X0, T_TEN_Y1 - T_TEN_Y0, T_TENON_D + 1]);
    }
    // the arm's bottom is the deck: nothing below the tenon, a flat seat on the deck
    translate([-200, -200, -100]) cube([400, 400, 100 + T_MORT_Z]);
    // tooth disc pocket in the tooth face
    fin_axis() translate([0, 0, -DISC_LAND]) disc_pocket();
    // bolt bore; a one-layer skin over the hex pocket ceiling prints as a bridge (push the bolt through)
    translate([T_HEX_X1 + T_SKIN, AY, AZ]) rotate([0, 90, 0]) cylinder(d = BOLT_BORE, h = 40, $fn = 40);
    // hex head pocket from the outer face, lead-in chamfer at the mouth
    translate([T_ARM_X0 - 1, AY, AZ]) rotate([0, 90, 0]) rotate([0, 0, 30])
        cylinder(d = HEAD_AF / cos(30), h = T_HEX_X1 - T_ARM_X0 + 1, $fn = 6);
    translate([T_ARM_X0 - 0.01, AY, AZ]) rotate([0, 90, 0]) rotate([0, 0, 30])
        cylinder(d1 = (HEAD_AF + 1.4) / cos(30), d2 = HEAD_AF / cos(30), h = 0.7, $fn = 6);
    // captive #8-32 nuts, slid in from the tenon's inner face, and the screw holes
    for (y = T_NUT_Y) {
        translate([T_TEN_XC, y, T_MORT_Z - 1]) cylinder(d = T_SCREW_CLR, h = T_NUT_ZOFF + 8, $fn = 24);
        translate([T_TEN_XC, y, T_NUT_Z - T_NUT_SLOT_H / 2]) {
            cylinder(d = (T_NUT_AF + T_NUT_CLR) / cos(30), h = T_NUT_SLOT_H, $fn = 6);
            translate([0, -(T_NUT_AF + T_NUT_CLR) / 2, 0]) cube([T_TEN_X1 - T_TEN_XC + 1, T_NUT_AF + T_NUT_CLR, T_NUT_SLOT_H]);
        }
    }
}
// face pinstripes: a band T_STRIPE[0]..+T_STRIPE[1] inside the flat face (inside the bevel)
module t_arm_face2d() difference() { t_arm_outline2d(); t_arm_windows2d(); }
module t_stripe2d() t_band2d(T_ARM_CHAMF + T_STRIPE[0], T_ARM_CHAMF + T_STRIPE[0] + T_STRIPE[1]) t_arm_face2d();
module t_hex2d(grow) translate([AY, AZ]) circle(d = (HEAD_AF + 2 * grow) / cos(30), $fn = 6);
// outer face: stripe + a ring round the bolt-head pocket
module t_arm_out2d() union() {
    t_stripe2d();
    difference() { t_hex2d(0.7 + T_STRIPE[0] + T_STRIPE[1]); t_hex2d(0.7 + T_STRIPE[0]); }
}
// inner face: stripe stops at the head, where a tilt dial takes over: a ring and one tick per
// detent.  In this (y, z) frame the hub's teardrop tip points at angle = tilt.
module t_arm_in2d() union() {
    difference() { t_stripe2d(); translate([AY, AZ]) circle(r = T_HEAD_R + 1, $fn = 96); }
    translate([AY, AZ]) {
        difference() { circle(r = T_DIAL[0] + T_DIAL[1], $fn = 96); circle(r = T_DIAL[0], $fn = 96); }
        for (t = tilts_list()) rotate(t) translate([T_DIAL[0], -(t == 90 ? 0.55 : 0.35)])
            square([(t == 90 ? T_DIAL[3] : T_DIAL[2]) - T_DIAL[0], t == 90 ? 1.1 : 0.7]);
    }
}
function tilts_list() = [for (t = [30 : 12 : 126]) t];
module t_arm_inlay_prisms() {
    yz_extrude(T_ARM_X0 - 1, T_ARM_X0 + T_FACE_INLAY_H) t_arm_out2d();
    yz_extrude(T_ARM_X1 - T_FACE_INLAY_H, T_ARM_X1 + 1) t_arm_in2d();
}
module t_arm_w() difference() { t_arm_solid(); t_arm_inlay_prisms(); }
module t_arm_inlay_w() intersection() { t_arm_solid(); t_arm_inlay_prisms(); }

// print: outer face down (use x -> print z)
module t_arm_lay() multmatrix([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, -T_ARM_X0], [0, 0, 0, 1]]) children();

// ---------------- cradle (tilt 90) ----------------
// 0.3 oversize on the outside: the envelope in t_frame() makes the real faces (no coincident walls)
module t_shell2d(c = CH_CLR) let(yf = YC - PH_T - c - WALL - 0.3, k = T_RAIL_C, w = T_CW + 0.3)
    polygon([[-w + k, yf], [w - k, yf], [w, yf + k], [w, YB - k], [w - k, YB], [-w + k, YB], [-w, YB - k], [-w, yf + k]]);
module t_ring2d(c = CH_CLR) round2d(0.5) difference() { t_shell2d(c); phone2d(c - 0.05); }
module t_rail2d(c = CH_CLR) round2d(0.5) difference() { t_shell2d(c); phone2d(c - 0.05); offset(delta = -0.05) front_open2d(); }
module t_lip2d(c = CH_CLR) intersection() {
    offset(delta = -0.05) t_ring2d(c);
    translate([-(PH_W / 2 - PH_LIP + 1), YC - PH_T - 20]) square([2 * (PH_W / 2 - PH_LIP + 1), 20 + PH_T / 2]);
}
module t_plate2d() offset(delta = -0.05) difference() {
    intersection() { t_shell2d(); translate([-T_CW - 1, YC]) square([2 * T_CW + 2, BACK_T + 2]); }
    phone2d(CH_CLR);
}
module t_env2d(d = 0) offset(delta = -d) let(w = T_CW, a = T_TOP_C, b = T_BOT_C)
    polygon([[-w + b, ZB], [w - b, ZB], [w, ZB + b], [w, ZT - a], [w - a, ZT], [-w + a, ZT], [-w, ZT - a], [-w, ZB + b]]);
module t_rim2d() difference() { t_env2d(-0.3); t_env2d(T_RIM_W); }
module t_win2d(sx, zc) let(x0 = sx * T_WIN_X, xo = x0 + sx * T_WIN_W / 2, xi = x0 - sx * T_WIN_W / 2,
                           h = T_WIN_H / 2, s = T_WIN_W / 2 * T_WIN_SLOPE)
    polygon([[xi, zc - h - s], [xo, zc - h + s], [xo, zc + h + s], [xi, zc + h - s]]);
module t_windows2d() for (sx = [-1, 1]) for (z = T_WIN_Z) t_win2d(sx, ZL + z);
function t_cradle_studs() = [for (sx = [-1, 1]) for (z = [ZB + T_CSTUD_Z[0], ZT - T_CSTUD_Z[1]]) [sx * (T_CW - T_RIM_W / 2), z]];
module t_relief2d() intersection() {
    topo_back_raw2d();
    difference() {
        t_env2d(T_RIM_W - 0.5);
        offset(delta = T_RELIEF_MARGIN) t_windows2d();
        for (p = t_cradle_studs()) translate(p) circle(d = T_STUD_HEAD_D + 2, $fn = 32);
    }
}
module t_pad2d(grow = 0) let(yc = (YF + YB) / 2, a = T_PAD_W / 2 + grow, z0 = ZL + T_PAD_Z[0] - grow, z1 = ZL + T_PAD_Z[1] + grow)
    polygon([[yc - a, z0 + a], [yc, z0], [yc + a, z0 + a], [yc + a, z1 - a], [yc, z1], [yc - a, z1 - a]]);
module t_stalk2d() hull() {
    yb = YB - 3;     // root strip buried in the plate, clear of its back face
    zl = max(ZL, AZ - HUB_R - (AY - yb) - 1);
    translate([AY, AZ]) circle(r = HUB_R);
    translate([AY, AZ + KEY_TIP + T_TIP_M]) circle(r = 1);
    translate([yb, zl]) square([1, AZ + STALK_TOP - zl]);
}
module t_frame() intersection() {
    union() {
        translate([0, 0, ZB - 0.3]) linear_extrude(FLOOR_T + 0.3) t_shell2d();
        translate([0, 0, ZL - E]) linear_extrude(PH_LIP + E) t_lip2d();
        intersection() {
            translate([0, 0, ZL - E]) linear_extrude(RAIL_H) t_rail2d();
            translate([0, YC, ZL + RAIL_H]) rotate([atan(RAIL_DROP / (PH_T + CH_CLR + WALL)), 0, 0])
                translate([-200, -200, -400]) cube([400, 400, 400]);
        }
        translate([0, 0, ZL - E]) linear_extrude(PLATE_H + 1) t_plate2d();
        xz_cprism(YB - 0.5, YB + T_RIM_T, 0, T_RIM_BEVEL) t_rim2d();
        xz_extrude(YB - 0.5, YB + T_RELIEF_H) t_relief2d();
    }
    xz_cprism(YF, YB + T_RIM_T, T_CHAMF, T_CHAMF) t_env2d();
}
// clearance for the arm's round head as the cradle tilts: a cylinder on the hinge axis, only as
// wide as the arm (it used to run 80 mm and scooped the far rim corner for nothing)
module t_fin_clear() let(x0 = T_ARM_X0 - T_FIN_CLEAR_X, x1 = JX + DISC_PROUD)
    translate([x0, AY, AZ]) rotate([0, 90, 0]) cylinder(r = T_FIN_CLEAR_R, h = x1 - x0);
module t_cradle_w() difference() {
    union() {
        t_frame();
        // bracket, then the hub ring standing proud of it on the knob side
        yz_cprism_hull(HUB_X0, HUB_X1 - T_HUB_STEP, T_HUB_CHAMF, T_HUB_CHAMF) t_stalk2d();
        yz_cprism_hull(HUB_X0, HUB_X1, T_HUB_CHAMF, T_HUB_CHAMF) hull() {
            translate([AY, AZ]) circle(r = HUB_R, $fn = 96);
            translate([AY, AZ + KEY_TIP + T_TIP_M]) circle(r = 1);
        }
    }
    // phone channel, front opening, speaker slot (as stand.scad's cradle_cut)
    translate([0, 0, ZL]) linear_extrude(300) phone2d(CH_CLR);
    translate([0, 0, ZL + PH_LIP]) linear_extrude(300) front_open2d();
    translate([0, 0, ZB - 1]) linear_extrude(FLOOR_T + 2) spk2d();
    // slanted windows with a bevelled rim on the back
    for (sx = [-1, 1]) for (z = T_WIN_Z) xz_flared_cut(YC - 1, YB, T_WIN_BEVEL) t_win2d(sx, ZL + z);
    // grip pad pockets in the rail sides
    for (sx = [-1, 1]) translate([sx * T_CW, 0, 0]) mirror([sx < 0 ? 1 : 0, 0, 0]) hull() {
        yz_cprism(-T_PAD_DEPTH, -T_PAD_DEPTH + 0.01, 0, 0) t_pad2d();
        yz_cprism(0.6, 0.61, 0, 0) t_pad2d(1.2);
    }
    // stud holes in the rim corners
    for (p = t_cradle_studs()) translate([p[0], YB + T_RIM_T + 1, p[1]]) rotate([90, 0, 0])
        cylinder(d = T_STUD_HOLE_D, h = T_STUD_HOLE_DEPTH + 1, $fn = 24);
    // hinge: disc pocket + bore in the hub
    hub_axis() translate([0, 0, -DISC_LAND]) disc_pocket();
    hub_axis() bolt_bore(-HUB_T - 5, HUB_T + 10);
    // keep clear of the arm's head
    t_fin_clear();
}

// ---------------- knob (model frame: hub face at z 0, mark on the far end) ----------------
// It prints turned over (t_knob_flip): the mark on the bed reads best, and the nut goes in at a
// pause near the end (the pocket's flat roof then bridges over the nut).
module t_knob_flip() translate([0, 0, T_KNOB_H]) rotate([180, 0, 0]) children();
function t_kr(a, z, R, n, d, p) = let(u = n * a / 360 + z / p, v = n * a / 360 - z / p,
    fu = abs(u - round(u)), fv = abs(v - round(v))) R - d + d * min(1, 2.4 * min(fu, fv));
module t_knurl(R, h, n, d) {
    na = n * 8;
    p = 2 * PI * R / n;
    nz = ceil(h / (p / 8));
    pts = concat(
        [for (i = [0 : nz]) for (j = [0 : na - 1]) let(a = 360 * j / na, z = h * i / nz, r = t_kr(a, z, R, n, d, p))
            [r * cos(a), r * sin(a), z]],
        [[0, 0, 0], [0, 0, h]]);
    c0 = (nz + 1) * na;
    idx = function(i, j) i * na + (j % na);
    faces = concat(
        [for (i = [0 : nz - 1]) for (j = [0 : na - 1]) [idx(i, j), idx(i, j + 1), idx(i + 1, j + 1), idx(i + 1, j)]],
        [for (j = [0 : na - 1]) [c0, idx(0, j + 1), idx(0, j)]],
        [for (j = [0 : na - 1]) [c0 + 1, idx(nz, j), idx(nz, j + 1)]]);
    polyhedron(pts, [for (f = faces) [for (i = [len(f) - 1 : -1 : 0]) f[i]]], convexity = 4);
}
// mountain mark: filled range, a snow line cut across the high peak
module t_logo2d() rotate(90) difference() {
    polygon([[-10.5, -4.6], [-5.2, 2.4], [-3.4, 0.6], [2.4, 6.8], [10.5, -4.6]]);
    for (s = [[[-0.6, 3.6], [1.0, 2.6]], [[1.0, 2.6], [2.4, 3.9]], [[2.4, 3.9], [3.9, 2.6]], [[3.9, 2.6], [5.4, 3.5]]])
        hull() { translate(s[0]) circle(d = 0.9, $fn = 12); translate(s[1]) circle(d = 0.9, $fn = 12); }
    for (s = [[[-7.4, -0.5], [-5.2, -1.3]], [[-5.2, -1.3], [-3.9, -0.4]]])
        hull() { translate(s[0]) circle(d = 0.8, $fn = 12); translate(s[1]) circle(d = 0.8, $fn = 12); }
}
module t_knob() {
    R = T_KNOB_D / 2;
    H = T_KNOB_H;
    nut_d = LUG_NUT_POCKET_AF / cos(30);
    taper_z1 = KNOB_Q20_PAUSE_Z + KNOB_Q20_CAPTURE_TAPER_H;
    difference() {
        intersection() {
            t_knurl(R, H, T_KNURL_N, T_KNURL_D);
            union() {
                cylinder(r1 = R - T_KNOB_C0, r2 = R + 1, h = T_KNOB_C0 + 1, $fn = 96);
                translate([0, 0, T_KNOB_C0 + 1 - E]) cylinder(r = R + 1, h = H - T_KNOB_C0 - T_KNOB_C1 - 2 + 2 * E, $fn = 96);
                translate([0, 0, H - T_KNOB_C1 - 1]) cylinder(r1 = R + 1, r2 = R - T_KNOB_C1, h = T_KNOB_C1 + 1, $fn = 96);
            }
        }
        // the laptop holder knob's bolt / nut cavity, unchanged
        translate([0, 0, -E]) cylinder(d = LUG_NUT_BORE, h = KNOB_Q20_FLOOR + 2 * E, $fn = 32);
        translate([0, 0, KNOB_Q20_FLOOR]) rotate([0, 0, LUG_NUT_ROT]) cylinder(d = nut_d, h = KNOB_Q20_NUT_POCKET_H + E, $fn = 6);
        hull() {
            translate([0, 0, KNOB_Q20_PAUSE_Z - E]) rotate([0, 0, LUG_NUT_ROT]) cylinder(d = nut_d, h = 2 * E, $fn = 6);
            translate([0, 0, taper_z1 - E]) cylinder(d = KNOB_Q20_TIP_CAVITY_D, h = 2 * E, $fn = 32);
        }
        translate([0, 0, taper_z1 - E]) cylinder(d = KNOB_Q20_TIP_CAVITY_D, h = KNOB_Q20_TIP_STRAIGHT_Z - taper_z1 + 2 * E, $fn = 32);
        translate([0, 0, KNOB_Q20_TIP_STRAIGHT_Z - E]) cylinder(d1 = KNOB_Q20_TIP_CAVITY_D, d2 = 0.8, h = KNOB_Q20_TIP_CONE_H + E, $fn = 32);
        // end face: engraved ring + mountain mark (smooth face inside the knurl)
        translate([0, 0, H - T_ENGRAVE]) linear_extrude(1) t_knob_mark2d();
    }
}
module t_knob_mark2d() {
    difference() { circle(r = T_KNOB_RING_R + 0.35, $fn = 96); circle(r = T_KNOB_RING_R - 0.35, $fn = 96); }
    t_logo2d();
}
// black fill of the mark, flush with the end face (first layers of the turned-over knob print)
module t_knob_inlay() translate([0, 0, T_KNOB_H - T_ENGRAVE]) linear_extrude(T_ENGRAVE) t_knob_mark2d();
module t_knob_inlay_asm() translate([HUB_X1, AY, AZ]) rotate([0, 90, 0]) t_knob_inlay();
module t_knob_asm() translate([HUB_X1, AY, AZ]) rotate([0, 90, 0]) t_knob();

// ---------------- small parts (print frames) ----------------
module t_stud() difference() {
    union() {
        cylinder(d1 = T_STUD_HEAD_D - 1.2, d2 = T_STUD_HEAD_D, h = 0.6, $fn = 40);
        translate([0, 0, 0.6 - E]) cylinder(d = T_STUD_HEAD_D, h = T_STUD_HEAD_H - 0.6 + E, $fn = 40);
        translate([0, 0, T_STUD_HEAD_H - E]) cylinder(d = T_STUD_PIN_D, h = T_STUD_PIN_L - 0.4 + E, $fn = 24);
        translate([0, 0, T_STUD_HEAD_H + T_STUD_PIN_L - 0.4 - E]) cylinder(d1 = T_STUD_PIN_D, d2 = T_STUD_PIN_D - 0.8, h = 0.4 + E, $fn = 24);
    }
    translate([0, 0, -E]) cylinder(d = T_STUD_SOCKET / cos(30), h = T_STUD_SOCKET_H, $fn = 6);
}
module t_base_studs_w() for (p = t_base_studs()) translate([p[0], p[1], T_BASE_H + T_STUD_HEAD_H]) rotate([180, 0, 0]) t_stud();
module t_cradle_studs_w() for (p = t_cradle_studs()) translate([p[0], YB + T_RIM_T + T_STUD_HEAD_H, p[1]]) rotate([90, 0, 0]) t_stud();
// grip pad: glued into a rail pocket; ribbed face. Print frame: back on the bed.
module t_pad() let(h = T_PAD_DEPTH - 0.1 + T_PAD_PROUD) difference() {
    cprism(h, 0, T_PAD_BEVEL) t_pad_flat2d();
    for (s = [-40 : T_PAD_RIB_PITCH : 40]) translate([0, s, h - T_PAD_RIB_D])
        translate([-20, -T_PAD_RIB_W / 2, 0]) cube([40, T_PAD_RIB_W, 1]);
}
// the pad outline in its own plane (pad2d's y -> x, z -> y), shrunk for the glue gap
module t_pad_flat2d() offset(delta = -T_PAD_CLR) translate([-(YF + YB) / 2, -ZL - (T_PAD_Z[0] + T_PAD_Z[1]) / 2]) t_pad2d();
module t_pads_w() for (sx = [-1, 1]) translate([sx * (T_CW - T_PAD_DEPTH + 0.1), (YF + YB) / 2, ZL + (T_PAD_Z[0] + T_PAD_Z[1]) / 2])
    multmatrix([[0, 0, sx, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]]) t_pad();

// ---------------- modular cradle: universal SPINE + per-phone SHOE ----------------
// The spine is the cradle behind the phone's back plane (hub, plate, windows, rim, studs) and
// is the same for every phone.  The shoe (floor, screen-edge lips, short side rails) is the
// only part sized to the phone.  A dovetail tab on the shoe's back hooks into an entry pocket
// in the spine's front face and drops into the slot below it; the tab's 45 deg underside sits
// on a matching seat, so the phone's weight wedges the shoe back against the spine.
M_SF = YC + M_SF_OFF;                                   // spine front face (phone back rests here)
M_DT_K = 0.3;                                          // flanks start this far behind the face
M_DT_IN = M_DT_MOUTH + 2 * (M_DT_DEPTH - M_DT_K) * tan(M_DT_ANG);  // width at the slot bottom
M_SEAT_Z = ZB + M_SLOT_SKIN;                            // seat height at the spine face
M_PH_R = max(0.5, min(PH_R, PH_T / 2 - 0.3));                 // a too-big corner radius is clamped
M_W = PH_W / 2 + CH_CLR + M_WALL;                       // shoe outer half width
M_YF = M_SF - PH_T - 2 * CH_CLR - M_WALL;               // shoe front face
function m_slot_z1(len) = M_SEAT_Z + len;               // top of the dovetail section
function m_entry_z1(len) = m_slot_z1(len) + len + M_DT_DEPTH + 1;
M_KEEL_W = M_DT_IN / 2 + M_KEEL_SIDE;

// the dovetail, its mouth carried 2 mm forward of the spine face (one polygon: no seams)
module m_dt2d(grow = 0) offset(delta = grow) polygon([[-M_DT_MOUTH / 2, M_SF - 2], [M_DT_MOUTH / 2, M_SF - 2],
    [M_DT_MOUTH / 2, M_SF + M_DT_K], [M_DT_IN / 2, M_SF + M_DT_DEPTH], [-M_DT_IN / 2, M_SF + M_DT_DEPTH], [-M_DT_MOUTH / 2, M_SF + M_DT_K]]);
// everything above the 45 deg seat plane (rises toward +Y from M_SEAT_Z at the spine face)
module m_above_seat() yz_extrude(-200, 200)
    polygon([[M_SF - 20, M_SEAT_Z - 20], [M_SF + 40, M_SEAT_Z + 40], [M_SF + 40, 1000], [M_SF - 20, 1000]]);
// female: dovetail slot on the seat, plain entry pocket above it (open to the front face)
module m_slot_cut(len = M_TAB_L) {
    intersection() {
        translate([0, 0, ZB - 1]) linear_extrude(m_slot_z1(len) + 0.5 - ZB + 1) m_dt2d();
        m_above_seat();
    }
    translate([-M_DT_IN / 2 - 0.3, M_SF - 1, m_slot_z1(len)])
        cube([M_DT_IN + 0.6, 1 + M_DT_DEPTH + 0.3, m_entry_z1(len) - m_slot_z1(len)]);
}
// male: the tab, clr smaller all round; its mouth part runs forward into the shoe's floor
module m_tab(clr = M_DT_CLR, len = M_TAB_L) intersection() {
    translate([0, 0, ZB]) linear_extrude(M_SLOT_SKIN + len) m_dt2d(-clr);
    m_above_seat();
}

// ---- spine ----
// strip on the back of the plate behind the slot, back edges bevelled 1 mm (a hull: roof() left
// zero-area slivers on this plain box)
module m_keel() let(z1 = m_entry_z1(M_TAB_L) + 4) hull() {
    translate([-M_KEEL_W, YB - 0.5, ZB]) cube([2 * M_KEEL_W, M_KEEL_T - 0.5, z1 - ZB]);
    translate([-M_KEEL_W + 1, YB - 0.5, ZB]) cube([2 * M_KEEL_W - 2, M_KEEL_T + 0.5, z1 - 1 - ZB]);
}
module m_spine_w() difference() {
    union() {
        intersection() {
            t_cradle_w();
            union() {
                // the plate from the phone back plane, front edges bevelled like the old frame
                xz_cprism(M_SF, YB + T_RIM_T + 1, T_CHAMF, 0) t_env2d();
                // hub and stalk behind it untouched
                translate([-200, M_SF + T_CHAMF + 0.01, -200]) cube([400, 400, 600]);
            }
        }
        m_keel();
    }
    m_slot_cut();
    t_fin_clear();
}

// ---- shoe ----
module m_phone2d(c = CH_CLR) translate([0, M_SF - c - PH_T / 2])
    offset(r = M_PH_R + c) square([PH_W - 2 * M_PH_R, PH_T - 2 * M_PH_R], center = true);
module m_shoe2d() let(w = M_W, k = T_RAIL_C, yf = M_YF)
    polygon([[-w + k, yf], [w - k, yf], [w, yf + k], [w, M_SF], [-w, M_SF], [-w, yf + k]]);
module m_front_open2d() translate([-(PH_W / 2 - PH_LIP), M_YF - 1]) square([2 * (PH_W / 2 - PH_LIP), 1 + PH_T / 2 + M_WALL]);
// speaker slot: centred on the phone's thickness, round ends, narrow enough to leave a deep
// floor strip behind it (that strip carries the shoe's load to the tab)
module m_spk2d() let(w = min(SPK_W, PH_W - 16), h = min(M_SPK_H, PH_T - 2 * SPK_EDGE), yc = M_SF - CH_CLR - PH_T / 2)
    hull() for (sx = [-1, 1]) translate([sx * (w - h) / 2, yc]) circle(d = h, $fn = 32);
// pad outline in the (y, z) plane of a rail's outer face
module m_pad2d(grow = 0) let(yc = (M_YF + M_SF) / 2, a = M_PAD_W / 2 + grow,
                             z0 = ZL + M_PAD_ZZ[0] - grow, z1 = ZL + M_PAD_ZZ[1] + grow)
    polygon([[yc - a, z0 + a], [yc, z0], [yc + a, z0 + a], [yc + a, z1 - a], [yc, z1], [yc - a, z1 - a]]);
// grip pad pockets in the rail sides (pads are made from the same numbers, so they always fit)
module m_pad_pockets(out = 0.6) for (sx = [-1, 1]) translate([sx * M_W, 0, 0]) mirror([sx < 0 ? 1 : 0, 0, 0]) hull() {
    yz_extrude(-T_PAD_DEPTH, -T_PAD_DEPTH + 0.01) m_pad2d();
    yz_extrude(out, out + 0.01) m_pad2d(1.2);
}
// the phone's space in the shoe (also kept clear of the hooks: a phone wider than the spine
// reaches past the spine edge, where the hook uprights stand)
module m_channel() translate([0, 0, ZL]) linear_extrude(300) union() {
    m_phone2d();
    translate([-(PH_W / 2 + CH_CLR - 0.5), M_SF - PH_T / 2]) square([PH_W + 2 * CH_CLR - 1, PH_T / 2 + 1]);
}
// pads shorten with low rails (rails kept under the phone's side buttons)
// front-bottom bevel grows on thick phones: that corner swings nearest the deck at full forward tilt
M_FRONT_CC = M_FRONT_C + max(0, PH_T + 2 * CH_CLR - 1.2 - M_FRONT_T0) * M_FRONT_K;
M_PAD_ZZ = [M_PAD_Z[0], min(M_PAD_Z[1], M_RAIL_H - 8)];
// ... and narrow on thin phones, clear of the rail's front chamfer
M_PAD_W = min(T_PAD_W, (M_SF - M_YF) - T_RAIL_C - 2);
module m_shoe_w() union() {
    m_shoe_body();
    if (M_HOOK) difference() {
        m_hooks();
        m_pad_pockets(T_PAD_PROUD + 1);
        m_channel();
    }
}
module m_shoe_body() difference() {
    union() {
        // 1 mm taller than the rail: the sloped rail-top cut below removes the whole top face
        // (flush, it left a zero-width strip at the back edge: non-manifold on wide shoes)
        translate([0, 0, ZB]) cprism_hull(FLOOR_T + M_RAIL_H + 1, 0.6, 0) m_shoe2d();   // convex: no roof()
        m_tab();
    }
    // channel, open through the back: above the floor the tab starts 1 mm behind the spine face
    m_channel();
    translate([0, 0, ZL + PH_LIP]) linear_extrude(300) m_front_open2d();
    translate([0, 0, ZB - 1]) linear_extrude(FLOOR_T + 2) m_spk2d();
    // front-bottom edge bevelled 45 deg: it swings closest to the deck at full forward tilt
    yz_extrude(-200, 200) polygon([[M_YF - 1, ZB + M_FRONT_CC + 1], [M_YF - 1, ZB - 1], [M_YF + M_FRONT_CC + 1, ZB - 1]]);
    // rail tops slope down toward the front
    yz_extrude(-200, 200) let(k = M_RAIL_DROP / (M_SF - M_YF), z1 = ZL + M_RAIL_H)
        polygon([[M_SF + 5, z1 + 5 * k], [M_YF - 5, z1 - (M_SF - M_YF + 5) * k], [M_YF - 5, 1000], [M_SF + 5, 1000]]);
    // grip pad pockets in the rail sides (same pad for every shoe)
    m_pad_pockets();
}
// ---- top hook: a finger behind each top gold stud ----
// The shoe goes on by lifting it M_LIFT (tab above the slot), pushing it back into the entry
// pocket, then dropping it.  Lifted, the finger is above the spine top; dropped, it slides
// down behind the back face (clear of the stud heads, which stand proud of it) and ends up
// behind the top stud, so a forward pull on the shoe's top presses the finger on the stud head.
// The stud height is fixed on the spine, so the hook does not care how tall the rails are:
// below the stud the upright reaches down to the rail, above it the rail is already there.
M_LIFT = M_SLOT_SKIN + M_TAB_L;                          // tab bottom to slot top
M_HK_Z = ZT - T_CSTUD_Z[1];                             // top stud centre
M_HK_SX = T_CW - T_RIM_W / 2;
M_HK_R = T_STUD_HEAD_D / 2;
M_HK_XI = T_CW + M_HOOK_CLR;                            // upright inner face, beside the spine edge
M_HK_XO = max(M_W - 0.3, M_HK_XI + M_HOOK_T);         // never flush with the rail face (coplanar union)
M_HK_Y0 = YB + T_RIM_T + T_STUD_HEAD_H + M_HOOK_GAP;    // finger front face, behind the stud head
M_HK_Y1 = M_HK_Y0 + M_HOOK_FT;
M_HK_YE = M_SF - M_HOOK_EAR;                            // ear front, over the rail end
M_HK_XIN = M_HK_SX - M_HK_R + 0.8;                      // finger inner end
M_HK_TOP = M_HK_Z + M_HK_R + 1.5;
M_HK_FB = M_HK_Z - M_HK_R - (M_HK_XI - M_HK_XIN);       // finger underside at the upright (45 deg)
function m_rail_top(y) = ZL + M_RAIL_H - (M_SF - y) * M_RAIL_DROP / (M_SF - M_YF);
M_HK_UB = min(M_HK_FB - 1 - (M_HK_Y1 - M_HK_YE), m_rail_top(M_HK_YE) - 2);   // upright underside at the ear
M_HK_XW = M_W - M_WALL / 2;                             // bridge root, inside the rail wall
M_HK_BB = M_HK_UB - (M_HK_XO - M_HK_XW);                // bridge underside at its root
module m_hook_r() {
    // finger: underside rises 45 deg inward, so it prints without support
    xz_extrude(M_HK_Y0, M_HK_Y1 - 0.2) polygon([[M_HK_XIN, M_HK_Z - M_HK_R], [M_HK_XI + 0.5, M_HK_FB - 0.5],
        [M_HK_XI + 0.5, M_HK_TOP], [M_HK_XIN, M_HK_TOP]]);
    // upright beside the spine edge: underside rises 45 deg toward the back
    yz_extrude(M_HK_XI, M_HK_XO) polygon([[M_HK_YE, M_HK_UB], [M_HK_Y1, M_HK_UB + (M_HK_Y1 - M_HK_YE)],
        [M_HK_Y1, M_HK_TOP], [M_HK_YE, M_HK_TOP]]);
    // bridge from the rail wall out to the upright, in front of the spine face, under the rail top
    // (kept 0.2-0.3 inside the upright's faces: shared faces made the union non-manifold)
    xz_extrude(M_HK_YE + 0.2, M_SF - M_HOOK_CLR) polygon([[M_HK_XW, M_HK_BB], [M_HK_XO - 0.3, M_HK_UB - 0.3],
        [M_HK_XO - 0.3, m_rail_top(M_HK_YE) - 0.3], [M_HK_XW, m_rail_top(M_HK_YE) - 0.3]]);
}
module m_hooks() for (sx = [-1, 1]) mirror([sx < 0 ? 1 : 0, 0, 0]) m_hook_r();

module m_pad() let(h = T_PAD_DEPTH - 0.1 + T_PAD_PROUD) difference() {
    cprism_hull(h, 0, T_PAD_BEVEL) m_pad_flat2d();   // convex: no roof()
    for (s = [-40 : T_PAD_RIB_PITCH : 40]) translate([0, s, h - T_PAD_RIB_D])
        translate([-20, -T_PAD_RIB_W / 2, 0]) cube([40, T_PAD_RIB_W, 1]);
}
module m_pad_flat2d() offset(delta = -T_PAD_CLR) translate([-(M_YF + M_SF) / 2, -ZL - (M_PAD_ZZ[0] + M_PAD_ZZ[1]) / 2]) m_pad2d();
module m_pads_w() for (sx = [-1, 1]) translate([sx * (M_W - T_PAD_DEPTH + 0.1), (M_YF + M_SF) / 2, ZL + (M_PAD_ZZ[0] + M_PAD_ZZ[1]) / 2])
    multmatrix([[0, 0, sx, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]]) m_pad();

// ---- dovetail fit coupon: one slot block (spine side) + a tab per clearance (shoe side) ----
// Both print upright like the real parts.  Tab labels: 0, 5, 10, 15 = clearance in 0.01 mm.
module m_coupon_slot() let(L = M_COUPON_TAB_L) difference() {
    translate([-M_KEEL_W - 2, M_SF, ZB]) cube([2 * M_KEEL_W + 4, YB + M_KEEL_T - M_SF + 2, m_entry_z1(L) + 3 - ZB]);
    m_slot_cut(L);
}
module m_coupon_tab(clr) let(L = M_COUPON_TAB_L, w = M_DT_IN / 2 + 4) difference() {
    union() {
        translate([-w, M_SF - 9, ZB]) cube([2 * w, 8.5, FLOOR_T]);
        m_tab(clr, L);
    }
    translate([0, M_SF - 4.5, ZL - 0.6]) linear_extrude(1) text(str(round(clr * 100)), size = 4.5,
        font = "Liberation Sans:style=Bold", halign = "center", valign = "center");
}
module m_coupon_tabs() for (i = [0 : len(M_COUPON_CLR) - 1]) translate([(i - (len(M_COUPON_CLR) - 1) / 2) * (M_DT_IN + 14), 0, 0])
    m_coupon_tab(M_COUPON_CLR[i]);
// coupon tabs seated in the slot block, for the overlap check (first and last clearance)
module m_coupon_fit_tab(i) m_coupon_tab(M_COUPON_CLR[i]);

// ---------------- names ----------------
module t_part_by_name(p) {
    if (p == "m_spine_w" || p == "m_spine") m_spine_w();
    else if (p == "m_shoe_w" || p == "m_shoe") m_shoe_w();
    else if (p == "m_shoe_lift_w") translate([0, -(M_DT_DEPTH + 1), M_LIFT + 0.3]) m_shoe_w();
    else if (p == "m_shoe_up_w") translate([0, 0, M_LIFT + 0.3]) m_shoe_w();
    else if (p == "m_shoe_mid_w") translate([0, 0, (M_LIFT + 0.3) / 2]) m_shoe_w();
    else if (p == "m_shoe_low_w") translate([0, 0, (M_LIFT + 0.3) / 5]) m_shoe_w();
    else if (p == "m_tab_w") m_tab();
    else if (p == "m_pads_w") m_pads_w();
    else if (p == "m_pad") m_pad();
    else if (p == "m_coupon_slot") m_coupon_slot();
    else if (p == "m_coupon_tabs") m_coupon_tabs();
    else if (p == "m_coupon_tab_lo") m_coupon_fit_tab(0);
    else if (p == "m_coupon_tab_hi") m_coupon_fit_tab(len(M_COUPON_CLR) - 1);
    else if (p == "t_base_w") t_base_w();
    else if (p == "t_inlay_w") t_inlay_w();
    else if (p == "t_arm_w") t_arm_w();
    else if (p == "t_arm_inlay_w") t_arm_inlay_w();
    else if (p == "t_arm_inlay") t_arm_lay() t_arm_inlay_w();
    else if (p == "t_knob_inlay") t_knob_flip() t_knob_inlay();
    else if (p == "t_knob_inlay_asm") t_knob_inlay_asm();
    else if (p == "t_cradle_w") t_cradle_w();
    else if (p == "t_knob_asm") t_knob_asm();
    else if (p == "t_base_studs_w") t_base_studs_w();
    else if (p == "t_cradle_studs_w") t_cradle_studs_w();
    else if (p == "t_pads_w") t_pads_w();
    else if (p == "t_base") t_base_flip() t_base_w();
    else if (p == "t_base_inlay") t_base_flip() t_inlay_w();
    else if (p == "t_arm") t_arm_lay() t_arm_w();
    else if (p == "t_cradle") t_cradle_w();
    else if (p == "t_knob") t_knob_flip() t_knob();
    else if (p == "t_stud") t_stud();
    else if (p == "t_pad") t_pad();
}
