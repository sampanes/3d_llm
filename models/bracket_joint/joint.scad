// Bracket joint coupons: a click-together splice for brackets longer than the bed.
// Frame: X along the bracket, Y = bracket height (load plane), Z = thickness (up).
// Both halves print as modelled, no supports. The wrapper (model.py) defines every
// UPPER_CASE parameter plus PART ("male" | "female" | "both") and LABEL.
//
// How it stays rigid:
//   * the end faces are the axial datum, held shut by the latch arms (a flange);
//   * a long hex tongue locates Y, Z and twist through crush ribs on its 45 deg faces;
//   * the latch catch leans CATCH_ANGLE, so the arms' leftover bend pulls the faces
//     together and resists pull-out (bending tension goes through the arms).

E = 0.01;

// ---------- helpers ----------
// a 2D (y, z) outline swept along X from x0 to x1
module yz_prism(pts, x0, x1) translate([x0, 0, 0]) rotate([90, 0, 90])
    linear_extrude(x1 - x0) polygon(pts);

function hex(a, c, top = 0, bot = 0) =
    [[-(a - c - bot), -bot], [a - c - bot, -bot], [a, c],
     [a - c - top, 2 * c + top], [-(a - c - top), 2 * c + top], [-a, c]];

// Elephant-foot relief: the first EF_H mm of a part is its own z = EF_H/2 slice inset by EF_D.
module ef_relief() {
    difference() { children(); translate([-500, -500, -1]) cube([1000, 1000, 1 + EF_H]); }
    linear_extrude(EF_H + E) offset(delta = -EF_D)
        projection(cut = true) translate([0, 0, -EF_H / 2]) children();
}

module label(x) translate([x, 0, T - LABEL_DEPTH]) linear_extrude(1)
    text(LABEL, size = 5, halign = "center", valign = "center");

// ---------- male: body, hex tongue, crush ribs, latch recesses ----------
A = TONGUE_A;
C = TONGUE_C;
Y_AI = H / 2 - ARM_T;               // arm inner face (undeflected)
Y_FLOOR = Y_AI - ARM_GAP;           // recess floor on the male
XC = -ARM_L + HOOK_H / tan(HOOK_LEAD) + HOOK_FLAT;   // hook catch face, bottom corner

module ribs() {
    h = SOCK_CLR + RIB_I;
    x1 = LT - TIP_LEAD - 3;
    for (my = [0, 1]) mirror([0, my, 0]) for (mz = [0, 1])
        // the upper face is the lower one mirrored about z = C
        translate([0, 0, mz * 2 * C]) mirror([0, 0, mz]) hull() {
            yz_prism(rib_pts(h), 0, x1);
            yz_prism(rib_pts(0.02), x1 + 2.5, x1 + 2.5 + E);
        }
}
// a rib on the lower-right chevron face (a - c, 0) -> (a, c), outward normal (1, -1)/sqrt2
function rib_pts(h) = let(m = [A - C / 2, C / 2], t = [1, 1] / sqrt(2), n = [1, -1] / sqrt(2))
    [m - t * RIB_W / 2 - n * 0.1, m + t * RIB_W / 2 - n * 0.1, m + n * h];

module tongue() hull() {
    yz_prism(hex(A, C), -1, LT - TIP_LEAD);
    yz_prism(hex(A - TIP_LEAD * 0.4, C), LT - E, LT);
}

// Notch the hook drops into. Its +X wall is the hook's catch face moved out by DRAW,
// so a seated joint leaves the arm bent DRAW outward, pulling the faces shut.
function wall_x(y) = XC + (y - (Y_AI - HOOK_H + DRAW)) * tan(CATCH_ANGLE);
module latch_cut() {
    x_end = -(ARM_L + ARM_TIP_GAP);
    y_nb = Y_AI - HOOK_H - NOTCH_DEEP;
    FL = HOOK_H - ARM_GAP + FLOOR_LEAD_EXTRA;   // lead-in deeper than the hook tip rides
    translate([x_end, Y_FLOOR, -1]) cube([-x_end + 1, H, T + 2]);           // recess
    translate([0, 0, -1]) linear_extrude(T + 2) {
        polygon([[wall_x(y_nb), y_nb], [wall_x(Y_FLOOR + 0.5), Y_FLOOR + 0.5],
                 [x_end - 0.5, Y_FLOOR + 0.5], [x_end - 0.5, y_nb]]);         // notch
        polygon([[E, Y_FLOOR - FL], [E, Y_FLOOR + 0.5],
                 [-FL - 0.5, Y_FLOOR + 0.5]]);                        // lead-in
    }
}

module male() ef_relief() difference() {
    union() {
        translate([-LM, -H / 2, 0]) cube([LM, H, T]);
        tongue();
        ribs();
    }
    for (my = [0, 1]) mirror([0, my, 0]) latch_cut();
    label(-LM + 7);
}

// ---------- female: body, socket, latch arms ----------
module hook_2d() polygon([
    [-ARM_L, Y_AI + E], [-ARM_L, Y_AI],
    [-ARM_L + HOOK_H / tan(HOOK_LEAD), Y_AI - HOOK_H],
    [XC, Y_AI - HOOK_H],
    [XC + HOOK_H * tan(CATCH_ANGLE), Y_AI + E]]);

module arm() linear_extrude(T) {
    translate([-ARM_L, Y_AI]) square([ARM_L + 0.5, ARM_T]);
    hook_2d();
}

module female() ef_relief() difference() {
    union() {
        translate([0, -H / 2, 0]) cube([LF, H, T]);
        for (my = [0, 1]) mirror([0, my, 0]) arm();
    }
    sa = A + SOCK_CLR * sqrt(2);
    yz_prism(hex(sa, C, TOP_CLR, 1), -1, LT + SOCK_EXTRA);
    hull() {   // mouth chamfer so the ribs start straight
        yz_prism(hex(sa + MOUTH * sqrt(2), C, TOP_CLR, 1), -1, E);
        yz_prism(hex(sa, C, TOP_CLR, 1), MOUTH, MOUTH + E);
    }
    label(LF / 2);
}

if (PART == "male") male();
else if (PART == "female") female();
else { color("orange") male(); color("gray") female(); }
