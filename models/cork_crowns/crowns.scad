// Cork crowns: little crowns that slide onto the top of a wine cork.
// Print frame = use frame: rim on the bed, points up, no supports.
// The wrapper (written by model.py) defines every UPPER_CASE parameter and STYLE
// before including this file, so nothing here assigns them.

E = 0.01;
$fn = 96;

SOCK_R = CORK_D / 2 + CORK_CLR;
RO = SOCK_R + BAND_WALL;          // band outer radius
B = BAND_H;                       // points start here
LEDGE_R = SOCK_R - LEDGE;         // the cork top stops on a 45 deg ledge
TANF = tan(FLARE);
ABOVE = 24;                       // tallest point above the band, generous

function n_for(s) = s == "princess" ? PRINCESS_N : s == "hearts" ? HEARTS_N
                  : s == "stars" ? STARS_N : FLOWER_N;
N = n_for(STYLE);
W = RO * tan(180 / N);            // half sector width at RO, in wedge (tan) units
function r_mid(z) = RO - PT_WALL / 2 + max(z - B, 0) * TANF;

// ---------- band with socket, crush ribs, stop ledge, beads ----------
module rib() {
    tri = [[SOCK_R + 0.3, -RIB_W / 2], [SOCK_R - RIB_H, 0], [SOCK_R + 0.3, RIB_W / 2]];
    stub = [[SOCK_R + 0.3, -RIB_W / 2], [SOCK_R + 0.05, 0], [SOCK_R + 0.3, RIB_W / 2]];
    hull() {
        linear_extrude(E) polygon(stub);
        translate([0, 0, 1.5]) linear_extrude(SOCKET_H - 1.5) polygon(tri);
    }
}
module band() {
    difference() {
        union() {
            cylinder(r = RO, h = B);
            rotate_extrude() polygon([[RO - 1, 0], [RO + BEAD, 0], [RO + BEAD, BEAD_H],
                                      [RO - 1, BEAD_H + BEAD + 1]]);
            rotate_extrude() polygon([[RO - 1, B - BEAD_H - BEAD - 1], [RO + BEAD, B - BEAD_H],
                                      [RO + BEAD, B], [RO - 1, B]]);
        }
        translate([0, 0, -E]) cylinder(r = SOCK_R, h = SOCKET_H + 2 * E);
        translate([0, 0, SOCKET_H]) cylinder(r1 = SOCK_R, r2 = LEDGE_R, h = LEDGE + E);
        translate([0, 0, -1]) cylinder(r = LEDGE_R, h = B + 2);
        translate([0, 0, -E]) cylinder(r1 = SOCK_R + LEADIN, r2 = SOCK_R, h = LEADIN + E);
    }
    for (i = [0 : RIB_N - 1]) rotate(i * 360 / RIB_N + 180 / RIB_N) rib();
}

// A faceted gem on the band face; every lower facet is steeper than 45 deg.
module gem(a) {
    z = (BEAD_H + BEAD + B - BEAD_H - BEAD) / 2;
    rotate(a) hull() for (p = [[RO - 0.3, 0, z - GEM_H / 2], [RO - 0.3, 0, z + GEM_H / 2],
                               [RO - 0.3, -GEM_W / 2, z], [RO - 0.3, GEM_W / 2, z],
                               [RO + GEM_P, 0, z]])
        translate(p) cube(0.02, center = true);
}

// A ball with a 45 deg cone under it, so it prints without support.
module drop_ball(a, z, r = BALL_R) {
    rotate(a) translate([r_mid(z), 0, z]) hull() {
        sphere(r = r, $fn = 32);
        translate([0, 0, -r * sqrt(2)]) sphere(r = 0.05, $fn = 8);
    }
}

// ---------- the points: 2D silhouettes wrapped onto a flared shell ----------
module shell() difference() {
    translate([0, 0, B - 0.5]) cylinder(r1 = RO - 0.5 * TANF, r2 = RO + ABOVE * TANF, h = ABOVE + 0.5);
    translate([0, 0, B - 1]) cylinder(r1 = RO - PT_WALL - TANF, r2 = RO - PT_WALL + ABOVE * TANF, h = ABOVE + 2);
}
// Project a silhouette (x across at RO, y = height above B) through the wall as a
// wedge from the axis, so it keeps its angular width at every radius.
module wedge(a) rotate(a) rotate([90, 0, 90]) translate([0, 0, RO * 0.5])
    linear_extrude(height = RO * 1.3, scale = [1.8 / 0.5, 1]) scale([0.5, 1])
        translate([0, B]) children();

// Every wedge keeps its shape inside |x| < W so neighbours never share a face; only
// the solid base strip overlaps its neighbours (by 0.5).
module base2d() translate([-W - 0.5, -1]) square([2 * W + 1, VALLEY + 1]);
module clip2d() intersection() { translate([-W + 0.05, -2]) square([2 * W - 0.1, 40]); children(); }
module stem2d(h) polygon([[-2.4, -1], [2.4, -1], [1.3, h], [-1.3, h]]);
module pearl2d() translate([0, VALLEY - 0.3]) circle(r = 2.7, $fn = 32);

function tip_y_princess() = VALLEY - 0.3 + (W - 0.6) + 1.2;
module princess2d() {
    r = W - 0.6;
    base2d();
    // the arcs bite 0.3 into the base so the valley is a short flat, not a cusp
    clip2d() difference() {
        translate([-W, -1]) square([2 * W, VALLEY - 0.3 + r + 1.2 + 1]);
        for (s = [-1, 1]) translate([s * W, VALLEY + r - 0.3]) circle(r = r, $fn = 96);
    }
}

module heart2d() for (m = [0, 1]) mirror([m, 0]) hull() {
    translate([2.0, 0]) circle(r = 2.6, $fn = 48);
    translate([0, -6]) circle(r = 0.3, $fn = 12);
}
HEART_Y = 11.5;
module hearts2d() {
    base2d();
    stem2d(HEART_Y - 5);
    translate([0, HEART_Y]) heart2d();
}

module star2d(r) scale([1, 1.12])
    polygon([for (i = [0 : 9]) let(a = 90 + i * 36, rr = i % 2 == 0 ? r : r * 0.42)
             [rr * cos(a), rr * sin(a)]]);
STAR_Y = 11.5;
module stars2d() {
    base2d();
    stem2d(STAR_Y - 1);
    translate([0, STAR_Y]) star2d(STAR_R);
    // The two lower arm tips are local minima (they would start in mid-air):
    // a V cradle with ~45 deg sides carries them up from the stem.
    tx = STAR_R * cos(306);
    ty = STAR_Y + STAR_R * sin(306) * 1.12;
    polygon([[0, ty - tx - 0.4], [tx + 0.3, ty + 0.15], [-tx - 0.3, ty + 0.15]]);
}

module petal2d(p) hull() {
    translate([-1.2, -1]) square([2.4, 1]);
    translate([0, p[0]]) circle(r = p[1], $fn = 48);
}
module flower2d(i) { base2d(); petal2d(i % 2 == 0 ? PETAL_TALL : PETAL_SHORT); }

module crown() {
    band();
    for (i = [0 : N - 1]) gem(i * 360 / N);
    intersection() {
        shell();
        union() {
            for (i = [0 : N - 1]) wedge(i * 360 / N) {
                if (STYLE == "princess") princess2d();
                else if (STYLE == "hearts") hearts2d();
                else if (STYLE == "stars") stars2d();
                else flower2d(i);
            }
            // pearls sit between the hearts / stars, each in its own wedge
            if (STYLE == "hearts" || STYLE == "stars")
                for (i = [0 : N - 1]) wedge((i + 0.5) * 360 / N) pearl2d();
        }
    }
    if (STYLE == "princess")
        for (i = [0 : N - 1]) drop_ball(i * 360 / N, B + tip_y_princess() + BALL_R * 0.7);
    if (STYLE == "flower")   // a dewdrop in the middle of every tall petal
        for (i = [0 : 2 : N - 1]) drop_ball(i * 360 / N, B + PETAL_TALL[0], 1.3);
}

crown();
