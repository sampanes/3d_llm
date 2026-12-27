// Square-size coupon: 4 board cells in a T, recessed in a slab with a raised rim, exactly as the
// board face would be at this CELL size (glyphs scaled with the cell). Size number engraved
// underneath. Parameters: output/gen/params.scad, then the wrapper sets CELL.
// Prints flat, cells up.

include <senet_ur_box.scad>

C_RIM = 6;                        // rim beyond the outer cells
C_FLOOR = 2.5;                    // under the cell floor (same as the board web)
C_T = C_FLOOR + CELL_DEPTH;
C_CELLS = [[-1, 0], [0, 0], [1, 0], [0, -1]];
C_GLYPH = ["", "ankh", "", "rosette"];
G_SCALE = CELL / 39;              // glyphs were drawn for 39 mm cells

module c_outline() {
    offset(r = 1.5) offset(delta = C_RIM - DIVIDER / 2 - 1.5)
        for (c = C_CELLS) translate(c * PITCH) square(PITCH, center = true);
}

module cell_coupon() {
    difference() {
        linear_extrude(C_T) c_outline();
        for (i = [0 : 3]) translate([C_CELLS[i][0] * PITCH, C_CELLS[i][1] * PITCH, C_T]) {
            hull() {
                translate([0, 0, -(CELL_DEPTH - CELL_BEVEL - 1) / 2]) cube([CELL, CELL, CELL_DEPTH - CELL_BEVEL + 1], center = true);
                translate([0, 0, -CELL_DEPTH]) cube([CELL - 2 * CELL_BEVEL, CELL - 2 * CELL_BEVEL, 2 * EPS], center = true);
            }
            if (C_GLYPH[i] != "")
                translate([0, 0, -CELL_DEPTH - GLYPH_DEPTH / 2])
                    linear_extrude(GLYPH_DEPTH + 2 * EPS, center = true) scale(G_SCALE) glyph2d(C_GLYPH[i]);
        }
        translate([0, 0.2 * PITCH, -EPS]) linear_extrude(0.6) mirror([1, 0])
            text(str(CELL, " mm"), size = 7, halign = "center", valign = "center", font = "Liberation Sans:style=Bold");
    }
}

cell_coupon();
