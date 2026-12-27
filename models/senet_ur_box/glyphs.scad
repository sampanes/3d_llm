// Shared 2D cell glyphs, included by senet_ur_box.scad and fliptop.scad.

// ---------------------------------------------------------------- glyphs (2D, about 22 mm)
module g_ring(r, w) { difference() { circle(r); circle(r - w); } }
module g_ankh() {
    translate([0, 5]) g_ring(5, 2);
    translate([-1, -12]) square([2, 13]);
    translate([-7, -1]) square([14, 2]);
}
module g_nefer() {
    translate([0, -5]) g_ring(6, 2);
    translate([-1, 0]) square([2, 12]);
    translate([-4, 7]) square([8, 2]);
}
module g_water() {
    for (j = [-1 : 1]) translate([0, j * 6])
        for (i = [-3 : 2]) translate([i * 4, 0]) polygon([[0, 0], [2, 2], [4, 0], [4, 1.6], [2, 3.6], [0, 1.6]]);
}
module g_strokes(n) { for (i = [0 : n - 1]) translate([(i - (n - 1) / 2) * 5 - 1, -8]) square([2, 16]); }
module g_sun() { g_ring(9, 2); circle(2.5); }
module g_rosette() {
    g_ring(10, 1.6);
    circle(2.2);
    for (a = [0 : 45 : 315]) rotate(a) translate([6, 0]) circle(2.1);
}

module glyph2d(g) {
    if (g == "ankh") g_ankh();
    else if (g == "nefer") g_nefer();
    else if (g == "water") g_water();
    else if (g == "three") g_strokes(3);
    else if (g == "two") g_strokes(2);
    else if (g == "sun") g_sun();
    else if (g == "rosette") g_rosette();
}
