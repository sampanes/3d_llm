// Two-sided board panel (Senet up, Ur down) where every part is located by another part.
//   base     one per side, two halves that key together: pockets for the tiles, wells for the steel discs,
//            and thin ribs standing up on the lines between squares. The two bases lie back to back.
//   tile     drops loose into its pocket, over the disc; prints face down
//   bars     one piece per side, grooved underneath: caps the ribs and laps the tile edges;
//            tongues on its ends tuck into the rim (full size prints diagonally)
//   rim      four mitred pieces shared by both sides. A slot along the inside slides over both bases,
//            lines them up and traps everything. Prints standing on its outer edge, slot up.
// Each side is modelled face up with its back at z = 0. The wrapper sets PART, SIDE ("senet", "ur"),
// TEST (2 x 2 squares per side), FIT (bar groove clearance per side), MARK (0-3 dimples on the bars).
$fn = 48;
EPS = 0.01;
L = TEST ? 86 : 290; W = TEST ? 86 : 120;
function pitch(s) = s == "senet" ? 28 : 34;
function cols(s) = TEST ? 2 : s == "senet" ? 10 : 8;
ROWS = TEST ? 2 : 3;
function gx(s) = cols(s) * pitch(s);
function gy(s) = ROWS * pitch(s);
FLOOR = 0.6; WELL = 0.6; TILE = 1.0;              // stack under a square, back to face
ZB = FLOOR + WELL; ZT = ZB + TILE;
RIB = 1.2; RIB_UP = 1.0; ZR = ZT + RIB_UP;
BAR = 3; BAR_H = 2.2; TONGUE_H = 1.1; TONGUE_L = 3; TONGUE_C = 0.2;
RIM_UP = 2.4; T = ZT + RIM_UP;                    // half the panel thickness
WALL = 2; SLOT_C = 0.1; J = 0.1; TILE_C = 0.2;
DISC_WELL = 25.4; ART = 0.4;
function ix(s) = gx(s) / 2 - BAR / 2;             // inner edge of the rim
function iy(s) = gy(s) / 2 - BAR / 2;
function joint(s) = s == "senet" ? 14 : -17;      // under tile centres, different on the two sides
function rowlines(s) = [for (i = [1 : ROWS - 1]) -gy(s) / 2 + i * pitch(s)];
function collines(s) = [for (i = [1 : cols(s) - 1]) -gx(s) / 2 + i * pitch(s)];
function short(s, x) = !TEST && s == "ur" && x == 34;   // the divider between the two Ur side gaps

include <glyphs.scad>

UR_ART = [["rosette", "step", "dots", "step", "", "", "rosette", "step"],
          ["dots", "eyes", "five", "rosette", "dots", "five", "eyes", "dots"],
          ["rosette", "step", "dots", "step", "", "", "rosette", "step"]];
function art(s, r, c) = TEST ? (s == "ur" ? [["rosette", "step"], ["dots", "eyes"]] : [["ankh", "nefer"], ["water", "sun"]])[r][c] :
    s == "ur" ? UR_ART[r][c] : (r == 1 && c == 5) ? "ankh" : r != 2 ? "" : c == 5 ? "nefer" : c == 6 ? "water" :
    c == 7 ? "three" : c == 8 ? "two" : c == 9 ? "sun" : "";
function cells(s) = [for (r = [0 : ROWS - 1], c = [0 : cols(s) - 1]) if (TEST || s != "ur" || r == 1 || (c != 4 && c != 5))
    [(c - (cols(s) - 1) / 2) * pitch(s), ((ROWS - 1) / 2 - r) * pitch(s), art(s, r, c)]];
function blanks(s) = (!TEST && s == "ur") ? [[34, 34], [34, -34]] : [];
module box(x0, x1, y0, y1, z0, z1) { translate([x0, y0, z0]) cube([x1 - x0, y1 - y0, z1 - z0]); }

// ---------------------------------------------------------------- base
module upstands(s, c, up) {                       // the ribs above tile level; c = extra width per side
    r = RIB / 2 + c;
    for (x = collines(s)) { e = short(s, x) ? pitch(s) / 2 : iy(s) - 0.4; box(x - r, x + r, -e, e, ZT - EPS, ZR + up); }
    for (y = rowlines(s)) box(-ix(s) + 0.4, ix(s) - 0.4, y - r, y + r, ZT - EPS, ZR + up);
}
module base(s) {
    p = pitch(s) - RIB;
    difference() {
        union() { box(-L / 2 + WALL + J, L / 2 - WALL - J, -W / 2 + WALL + J, W / 2 - WALL - J, 0, ZT); upstands(s, 0, 0); }
        for (c = cells(s)) translate([c[0], c[1], 0]) { box(-p / 2, p / 2, -p / 2, p / 2, ZB, 20); translate([0, 0, FLOOR]) cylinder(d = DISC_WELL, h = 20); }
        for (b = blanks(s)) translate([b[0], b[1], ZB]) box(-pitch(s) + RIB / 2, pitch(s) - RIB / 2, -p / 2, p / 2, 0, 20);
    }
}
module half(s, c) {                               // -x side of the joint, with a dovetail on every rib line
    linear_extrude(60, center = true) {
        translate([-L, -W]) square([L + joint(s) + c, 2 * W]);
        for (y = rowlines(s)) translate([joint(s), y]) offset(delta = c) polygon([[-1, -2], [0, -2], [6, -3.6], [6, 3.6], [0, 2], [-1, 2]]);
    }
}
// ---------------------------------------------------------------- tiles and bars
module tiles(s) {
    q = pitch(s) - RIB - 2 * TILE_C;
    difference() {
        union() {
            for (c = cells(s)) translate([c[0], c[1], ZB]) box(-q / 2, q / 2, -q / 2, q / 2, 0, TILE);
        }
        inlay(s);
    }
}
module panels(s) {                                // plain pieces for the two Ur side gaps
    q = pitch(s) - RIB - 2 * TILE_C;
    for (b = blanks(s)) translate([b[0], b[1], ZB]) box(-pitch(s) / 2 - q / 2, pitch(s) / 2 + q / 2, -q / 2, q / 2, 0, TILE);
}
module inlay(s) { for (c = cells(s)) translate([c[0], c[1], ZT - ART]) linear_extrude(ART + EPS) scale((pitch(s) - BAR) / 28) pattern(c[2]); }
module bar(l) { rotate([90, 0, 90]) linear_extrude(l, center = true)
    polygon([[-1.5, 0], [1.5, 0], [1.5, 1.2], [1.2, 1.75], [0.6, BAR_H], [-0.6, BAR_H], [-1.2, 1.75], [-1.5, 1.2]]); }
module tongues(s, c) {
    b = BAR / 2 + c;
    for (y = rowlines(s)) box(-gx(s) / 2 - TONGUE_L - c, gx(s) / 2 + TONGUE_L + c, y - b, y + b, ZT - c, ZT + TONGUE_H + c);
    for (x = collines(s)) if (!short(s, x)) box(x - b, x + b, -gy(s) / 2 - TONGUE_L - c, gy(s) / 2 + TONGUE_L + c, ZT - c, ZT + TONGUE_H + c);
}
module bars(s) {
    difference() {
        union() {
            translate([0, 0, ZT]) {
                for (y = rowlines(s)) translate([0, y, 0]) bar(2 * ix(s) - 2 * J);
                for (x = collines(s)) translate([x, 0, 0]) rotate(90) bar(short(s, x) ? pitch(s) : 2 * iy(s) - 2 * J);
            }
            difference() { tongues(s, 0); box(-ix(s) + 1, ix(s) - 1, -iy(s) + 1, iy(s) - 1, 0, 20); }
        }
        upstands(s, FIT, 0.2);
        for (k = [0 : 2]) intersection() { upstands(s, FIT + 0.3 - 0.1 * k, 0); box(-L, L, -W, W, 0, ZT + 0.1 + 0.1 * k); }
        for (i = [1 : 1 : MARK]) translate([5 + 3 * i, rowlines(s)[0], ZT + BAR_H - 0.5]) cylinder(d = 1, h = 1);
    }
}
// ---------------------------------------------------------------- rim, both sides: senet z > 0, ur z < 0
module under() { rotate([180, 0, 0]) children(); }
module rim() {
    difference() {
        hull() { box(-L / 2, L / 2, -W / 2, W / 2, -T + 1.2, T - 1.2); box(-L / 2 + 1.2, L / 2 - 1.2, -W / 2 + 1.2, W / 2 - 1.2, -T, T); }
        box(-L / 2 + WALL, L / 2 - WALL, -W / 2 + WALL, W / 2 - WALL, -ZT - SLOT_C, ZT + SLOT_C);
        box(-L / 2 + 1, L / 2 - 1, -W / 2 + 1, W / 2 - 1, -1.2, 1.2);          // glue groove in the bottom of the slot
        rimcut("senet");
        under() rimcut("ur");
    }
}
module rimcut(s) {
    box(-ix(s), ix(s), -iy(s), iy(s), 0, 20);
    tongues(s, TONGUE_C);
    ticks(1.9);
}
module ticks(d) {                                 // grooves for snips of 1.75 filament
    for (x = [0 : 8 : L / 2 - 10], m = [-1, 1], n = [-1, 1]) translate([m * x, n * (W / 2 - 1), T - 0.35]) rotate([90, 0, 0]) cylinder(d = d, h = 8, center = true);
}
module mitre(long, s) {                           // cut on the line from the outer corner to the opening's corner
    x = ix(s); y = iy(s); ox = L - x; oy = W - y;
    linear_extrude(20) if (long) polygon([[-ox, oy], [ox, oy], [x, y], [x, y - 1], [-x, y - 1], [-x, y]]);
                       else polygon([[ox, oy], [ox, -oy], [x, -y], [x - 1, -y], [x - 1, y], [x, y]]);
}
module rim_piece(long) { intersection() { rim(); union() { mitre(long, "senet"); mirror([0, 0, 1]) mitre(long, "ur"); } } }

module pattern(n) {                               // 28 mm square; the Ur ones are placeholders
    if (n == "dots") for (x = [-6, 6], y = [-6, 6]) translate([x, y]) { difference() { circle(3.6); circle(2.8); } circle(1.2); }
    else if (n == "five") { for (p = [[0, 0], [5, 5], [-5, 5], [5, -5], [-5, -5]]) translate(p) circle(1.5);
        difference() { square(21, center = true); square(19.4, center = true); } }
    else if (n == "eyes") for (y = [-5.5, 5.5]) translate([0, y]) { difference() { eye(8); offset(-0.8) eye(8); } circle(1.7); }
    else if (n == "step") { for (a = [15.75, 10.5]) rotate(45) difference() { square(a, center = true); square(a - 1.6, center = true); }
        for (p = [[0, 0], [2.6, 0], [-2.6, 0], [0, 2.6], [0, -2.6]]) translate(p) circle(0.8); }
    else if (n != "") glyph2d(n);
}
module eye(r) { intersection() { translate([0, -r * 0.75]) circle(r * 1.25); translate([0, r * 0.75]) circle(r * 1.25); } }

if (PART == "base_a") intersection() { base(SIDE); half(SIDE, 0); }
else if (PART == "base_b") difference() { base(SIDE); half(SIDE, 0.08); }
else if (PART == "bars") bars(SIDE);
else if (PART == "tiles") tiles(SIDE);
else if (PART == "art") inlay(SIDE);
else if (PART == "discs") for (c = cells(SIDE)) translate([c[0], c[1], FLOOR]) cylinder(d = 25, h = 0.55);
else if (PART == "panels") panels(SIDE);
else if (PART == "rim_long") rim_piece(true);
else if (PART == "rim_long2") intersection() { rim(); rotate(180) { mitre(true, "senet"); mirror([0, 0, 1]) mitre(true, "ur"); } }   // -y side: no bar ends in the Ur gap
else if (PART == "rim_short") rim_piece(false);
else if (PART == "ticks") intersection() { ticks(1.75); box(-L, L, -W / 2 + 0.3, W / 2 - 0.3, 0, T + 0.2); }
