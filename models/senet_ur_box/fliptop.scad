// Flip-top board panel: two thin faces joined back to back, Senet on one and Ur on the other.
// Parameters come from output/gen/fliptop_params.scad; the wrapper sets PART.
//
// Each face is modelled face up with its back at z = 0, which is also the print pose. The back has
// one steel-disc pocket under every square; the other face closes them. The Senet face splits at
// x = 0 and the Ur face one square to the left, so each face bridges the other's joint.
// Short bits of 1.75 filament in the back holes line the two faces up. Glyphs are flush inlays.

$fn = 64;
EPS = 0.01;
UR = (PANEL_L - PANEL_W) / 5;                        // gives Ur the same border on all four sides
POCKET_H = DISC_COUNT * DISC_T + DISC_CLEAR_H;
FACE_T = POCKET_H + FLOOR + CELL_DEPTH;
Z_FLOOR = POCKET_H + FLOOR;
SEAM_SENET = 0;
SEAM_UR = -UR;                                       // a divider on all three rows
DOWEL_Y = PANEL_W / 2 - 4;
DOWELS = [for (x = [-PANEL_L / 2 + 12, -UR - 20, -17, 17, PANEL_L / 2 - 12], y = [-1, 1]) [x, y * DOWEL_Y]];

include <glyphs.scad>

echo(str("face ", FACE_T, "  panel ", 2 * FACE_T, "  Ur ", UR));

// cell = [x, y, glyph]
function senet_glyph(r, c) =
    (r == 1 && c == 5) ? "ankh" :
    (r == 2 && c == 5) ? "nefer" : (r == 2 && c == 6) ? "water" :
    (r == 2 && c == 7) ? "three" : (r == 2 && c == 8) ? "two" : (r == 2 && c == 9) ? "sun" : "";
SENET_CELLS = [for (r = [0 : 2], c = [0 : 9]) [(c - 4.5) * SENET, (1 - r) * SENET, senet_glyph(r, c)]];
UR_CELLS = [for (r = [-1 : 1], k = [0 : 7]) if (r == 0 || (k != 4 && k != 5))
    [(k - 3.5) * UR, r * UR, ((r != 0 && (k == 0 || k == 7)) || (r == 0 && k == 3)) ? "rosette" : ""]];

module opening(lx, ly) {                             // recess from the face down to the square's floor
    b = CELL_BEVEL;
    hull() {
        translate([0, 0, Z_FLOOR + CELL_DEPTH / 2 + b / 2 + 0.5]) cube([lx, ly, CELL_DEPTH - b + 1], center = true);
        translate([0, 0, Z_FLOOR + EPS]) cube([lx - 2 * b, ly - 2 * b, 2 * EPS], center = true);
    }
}
module disc_pocket() { translate([0, 0, -1]) cylinder(d = DISC_D + DISC_CLEAR_D, h = POCKET_H + 1); }

module glyphs(cells, s, extra) {
    for (c = cells) if (c[2] != "")
        translate([c[0], c[1], Z_FLOOR - INLAY]) linear_extrude(INLAY + extra)
            scale((s - DIVIDER) / 28) glyph2d(c[2]);
}
module blank() {
    hull() {
        translate([-PANEL_L / 2, -PANEL_W / 2, 0]) cube([PANEL_L, PANEL_W, FACE_T - EDGE]);
        translate([-PANEL_L / 2 + EDGE, -PANEL_W / 2 + EDGE, 0]) cube([PANEL_L - 2 * EDGE, PANEL_W - 2 * EDGE, FACE_T]);
    }
}
module face(cells, s) {
    difference() {
        blank();
        for (c = cells) translate([c[0], c[1], 0]) { opening(s - DIVIDER, s - DIVIDER); disc_pocket(); }
        if (s == UR) for (y = [-1, 1]) translate([UR, y * UR, 0]) opening(2 * UR - DIVIDER, UR - DIVIDER);
        for (d = DOWELS) translate([d[0], d[1], -1]) cylinder(d = DOWEL_D, h = DOWEL_DEPTH + 1, $fn = 24);
        glyphs(cells, s, EPS);
    }
}
module side(seam, sx) {                              // keep the part on side sx of the seam
    intersection() {
        children();
        translate([sx > 0 ? seam : seam - 2 * PANEL_L, -PANEL_W, -1]) cube([2 * PANEL_L, 2 * PANEL_W, 50]);
    }
}

// ---------------------------------------------------------------- test tile and piece
// Two Senet squares (one disc / two discs) and one Ur square, same floor and pockets as the panel.
T_R = 5;
T_L = 2 * SENET + UR + 2 * T_R - DIVIDER;
T_W = UR + 2 * T_R - DIVIDER;
module test_tile() {
    x0 = -T_L / 2 + T_R - DIVIDER / 2;
    difference() {
        hull() {
            translate([-T_L / 2, -T_W / 2, 0]) cube([T_L, T_W, FACE_T - EDGE]);
            translate([-T_L / 2 + EDGE, -T_W / 2 + EDGE, 0]) cube([T_L - 2 * EDGE, T_W - 2 * EDGE, FACE_T]);
        }
        for (i = [0, 1]) translate([x0 + (i + 0.5) * SENET, 0, 0]) { opening(SENET - DIVIDER, SENET - DIVIDER); disc_pocket(); }
        translate([x0 + 2 * SENET + UR / 2, 0, 0]) { opening(UR - DIVIDER, UR - DIVIDER); disc_pocket(); }
    }
}
module piece() {                                     // plain test piece, magnet side up on the bed's far side
    r = PIECE_D / 2;
    difference() {
        rotate_extrude($fn = 96) polygon([[0, 0], [r - 0.6, 0], [r, 0.6], [r, 5], [r - 1.2, 6.2], [r * 0.6, 10],
            [r * 0.55, 13], [r * 0.72, 16], [r * 0.72, 18.5], [r * 0.6, PIECE_H], [0, PIECE_H]]);
        translate([0, 0, -1]) cylinder(d = MAGNET_D + MAGNET_CLEAR_D, h = MAGNET_T + 1);
        translate([0, 0, MAGNET_T - EPS]) cylinder(d = SCREW_PILOT_D, h = SCREW_PILOT_L, $fn = 32);
    }
}

if (PART == "senet_a") side(SEAM_SENET, -1) face(SENET_CELLS, SENET);
else if (PART == "senet_b") side(SEAM_SENET, 1) face(SENET_CELLS, SENET);
else if (PART == "ur_a") side(SEAM_UR, -1) face(UR_CELLS, UR);
else if (PART == "ur_b") side(SEAM_UR, 1) face(UR_CELLS, UR);
else if (PART == "senet_b_inlay") side(SEAM_SENET, 1) glyphs(SENET_CELLS, SENET, 0);
else if (PART == "ur_a_inlay") side(SEAM_UR, -1) glyphs(UR_CELLS, UR, 0);
else if (PART == "ur_b_inlay") side(SEAM_UR, 1) glyphs(UR_CELLS, UR, 0);
else if (PART == "test_tile") test_tile();
else if (PART == "piece") piece();
