// Aquarium siphon handle: a cradle glued under the end of the old laptop arm, a snap
// channel for the tube under the arm, and a nozzle past the arm's knuckle end.
// Frame = the arm's own frame: knuckle bore at the origin, arm along +X, arm bottom z=0.
// The nozzle points along -X. model.py sets PART and lays the part flat for printing.
include <output/params.scad>

$fn = 96;
E = 0.01;

ZT = -FLOOR - CHANNEL_D / 2 * sqrt(2); // tube axis: channel teardrop apex touches the cradle floor
XCF = -EAR_R - CLR - WALL;            // cradle front face = nozzle start
X_GRIP = XCF - GUIDE_L;               // loose straight guide, then the grip taper
X_STOP = X_GRIP - GRIP_L;
X_CUP = X_STOP - STOP_L;
X_MOUTH = X_CUP - CUP_L;

// ---- the old arm (57fd4ce), 2D ----
module knuckle_2d() hull() { circle(r = EAR_R); translate([ARM_BODY_X0, -ARM_W / 2]) square([4, ARM_W]); }
module body_2d() hull() {
    translate([ARM_BODY_X0, -ARM_W / 2]) square([1, ARM_W]);
    translate([ARM_L, 0]) circle(d = ARM_TIP_W);
}
module outline_2d() union() { knuckle_2d(); body_2d(); }
module bore_2d() circle(d = KNUCKLE_BORE);
module window_2d() hull() { translate([WIN_X0, 0]) circle(d = WIN_D0); translate([WIN_X1, 0]) circle(d = WIN_D1); }
module slot_2d() hull() for (x = [SLOT_R0, SLOT_R1]) translate([x, 0]) circle(d = SLOT_W, $fn = 24);
module upto_2d(x1) intersection() { children(); translate([-100, -100]) square([100 + x1, 200]); }

// simplified arm solid (no edge chamfers or flutes) for the clearance check
module arm_dummy() difference() {
    union() {
        linear_extrude(KNUCKLE_T) knuckle_2d();
        linear_extrude(ARM_T) body_2d();
    }
    translate([0, 0, -1]) linear_extrude(ARM_T + 2) { bore_2d(); window_2d(); slot_2d(); }
}

// ---- helpers ----
// cone/cylinder along +X from x0 to x1 on the tube axis
module xcone(x0, x1, d0, d1) translate([x0, 0, ZT]) rotate([0, 90, 0]) cylinder(h = x1 - x0, d1 = d0, d2 = d1);
// same with a 45 deg pointed roof, so a long horizontal bore prints without a flat bridge
module xtear(x0, x1, d0, d1) hull() {
    xcone(x0, x1, d0, d1);
    translate([x0, -E, ZT + d0 / 2 * sqrt(2) - E]) cube([E, 2 * E, E]);
    translate([x1 - E, -E, ZT + d1 / 2 * sqrt(2) - E]) cube([E, 2 * E, E]);
}
// flat-bottomed, pointed-top sleeve section along X (prints without supports)
module sleeve_2d() hull() {
    translate([0, ZT]) circle(r = SLEEVE_R);
    translate([-SLEEVE_R, ZT - SLEEVE_R]) square([2 * SLEEVE_R, SLEEVE_R]);
    translate([0, ZT + SLEEVE_R * sqrt(2)]) square(2 * E, center = true);
}
module along_x(x0, x1) translate([x0, 0, 0]) rotate([90, 0, 90]) linear_extrude(x1 - x0) children();
// peg with a lead-in chamfer on top (the 2D shapes are convex)
module peg(h) hull() {
    linear_extrude(h - PEG_LEAD) offset(delta = -CLR) children();
    translate([0, 0, h - E]) linear_extrude(E) offset(delta = -CLR - PEG_LEAD) children();
}

// arm swept downward (it drops into the cradle from above), minus the pegs that fill its holes
module cavity() difference() {
    linear_extrude(ARM_T + 20) offset(delta = CLR) outline_2d();
    peg(PEG_H_KNUCKLE) bore_2d();
    peg(PEG_H_BODY) window_2d();
    peg(PEG_H_BODY) upto_2d(X_END - 1) slot_2d();
}

module handle() difference() {
    union() {
        // cradle walls + floor
        translate([0, 0, -FLOOR]) linear_extrude(FLOOR + WALL_TOP)
            upto_2d(X_END) offset(r = CLR + WALL) outline_2d();
        // skirt from the tube channel out to the cradle floor (sides under 45 deg)
        hull() {
            along_x(XCF, X_END) sleeve_2d();
            translate([0, 0, -FLOOR]) linear_extrude(E) upto_2d(X_END) offset(r = CLR + WALL) outline_2d();
        }
        // nozzle past the arm end
        along_x(X_MOUTH, XCF + E) sleeve_2d();
    }
    cavity();
    // snap channel under the cradle, open at the bottom
    xtear(XCF - E, X_END + 1, CHANNEL_D, CHANNEL_D);
    translate([XCF + 4, -CHANNEL_GAP / 2, ZT - SLEEVE_R - 1]) cube([X_END - XCF, CHANNEL_GAP, SLEEVE_R + 1]);
    // tube grip: tapers so any tube near 13.2-14.4 OD wedges in
    xtear(X_GRIP - E, XCF + E, CHANNEL_D, CHANNEL_D);
    xtear(X_STOP, X_GRIP + E, GRIP_D_END, GRIP_D_IN);
    // stop ring the tube end butts against
    xtear(X_CUP - E, X_STOP + E, STOP_D, STOP_D);
    // pump cup, kept round because it seals here (its 25 mm roof bridges fine): tapers so it seals on the pump outlet ridge and pulls off easily
    xcone(X_MOUTH - E, X_CUP + E, CUP_D_MOUTH, CUP_D_DEEP);
    xcone(X_MOUTH - E, X_MOUTH + MOUTH_CHAMFER, CUP_D_MOUTH + 2 * MOUTH_CHAMFER, CUP_D_MOUTH);
}

if (PART == "handle") handle();
else if (PART == "arm_dummy") arm_dummy();
else if (PART == "both") { handle(); %arm_dummy(); }
