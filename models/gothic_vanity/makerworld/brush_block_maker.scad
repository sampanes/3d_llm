// Brush block maker -- drop-in brush holders for the Gothic vanity organizer.
// The organizer has two steps, and a block with the brush holes drops into each one.  Every block has the same
// outside, so new brushes need a new block, not a new organizer.
// Type one size per hole; the holes are spaced and centred for you.  Prints upright, no supports, one colour change.
// If the holes cannot fit you get a sign that says so instead of a block.

/* [Front block (lower step)] */
// Hole sizes in mm, left to right. One size = a round hole, 14x8 = an oval 14 wide and 8 deep
front_holes = "10, 10, 10";
// Second row behind it, for thin brushes (leave empty for one row)
front_second_row = "";

/* [Rear block (upper step)] */
// Hole sizes in mm, left to right
rear_holes = "10, 10, 10, 10";
// Second row behind it (leave empty for one row)
rear_second_row = "";

/* [Fit] */
// Room between the holes (mm); gets smaller by itself when the row is full
hole_spacing = 7; // [1.5:0.5:20]
// Added to every hole, because printed holes come out a little small (mm)
extra_hole_size = 0.2; // [0:0.05:0.6]

/* [Colours] */
// Block
block_colour = "#161618"; // color
// Rims round the holes
rim_colour = "#F5307C"; // color

/* [Hidden] */
$fn = 128;
LAYER = 0.2;
N = 246;                        // layers of the block, the rims go on top
FLOOR = 6;                      // layers under the brushes
HX = 34; HY = 13.55;            // half size of the lid
LIP = 1.6;                      // the plug below the lid is this much smaller, 45 degrees between them
LID = 8;                        // layers of the lid
POST = [33.6, 14.55]; POST_R = 9.3;       // corner that clears the organizer's rear post
NOSE = [-28.97, 28.93]; REACH = 3.15;     // the front edge reaches over the carved panel and holds it down
WALL = 1.0;                     // least plastic round a hole
RIM = [2.2, 2.35, 2.5, 2.5, 2.45, 2.4, 2.25, 2.05, 1.8, 1.3];    // flare of a rim, layer by layer
E = 0.01;

// ---------------------------------------------------------------- reading the sizes
DIGITS = "0123456789";
function digit(c) = let(k = search(c, DIGITS)) len(k) == 1 ? k[0] : -1;
function number(s, i = 0, v = 0, f = 0) =          // "12.5" -> 12.5; anything else -> undef
    i >= len(s) ? (len(s) > 0 && s != "." ? v : undef) :
    s[i] == "." && f == 0 ? number(s, i + 1, v, 0.1) :
    digit(s[i]) < 0 ? undef :
    f == 0 ? number(s, i + 1, v * 10 + digit(s[i]), 0) : number(s, i + 1, v + digit(s[i]) * f, f / 10);
function join(v, i = 0) = i >= len(v) ? "" : str(v[i], join(v, i + 1));
function cut(s, seps) = let(at = [-1, for (i = [0:1:len(s) - 1]) if (len(search(s[i], seps)) > 0) i, len(s)])
    [for (k = [0:len(at) - 2]) join([for (i = [at[k] + 1:1:at[k + 1] - 1]) s[i]])];
// blanks round an x are dropped; a comma, semicolon or blank ends a hole
function tight(s) = join([for (i = [0:1:len(s) - 1]) if (!(s[i] == " " && (near_x(s, i, 1) || near_x(s, i, -1)))) s[i]]);
function near_x(s, i, d) = i < 0 || i >= len(s) ? false : s[i] == " " ? near_x(s, i + d, d) : is_x(s[i]);
function is_x(c) = c == "x" || c == "X" || c == "*";
function sizes(text) = [for (w = cut(tight(str(text)), ",; ")) if (len(w) > 0)
    let(p = [for (q = cut(w, "xX*")) number(q)]) len(p) == 1 ? [p[0], p[0]] : len(p) == 2 ? p : [undef, undef]];
function readable(row) = len([for (h = row) if (is_undef(h[0]) || is_undef(h[1]) || h[0] < 3 || h[1] < 3) 1]) == 0;

// ---------------------------------------------------------------- placing the holes: [x, y, width, depth]
function total(v, i = 0) = i >= len(v) ? 0 : v[i] + total(v, i + 1);
function wide(row) = total([for (h = row) h[0]]);
function deep(row) = len(row) == 0 ? 0 : max([for (h = row) h[1]]);
function row_at(row, gap, cx, y) = let(x0 = cx - (wide(row) + gap * (len(row) - 1)) / 2)
    [for (k = [0:1:len(row) - 1]) [x0 + total([for (i = [0:1:k - 1]) row[i][0] + gap]) + row[k][0] / 2, y, row[k][0], row[k][1]]];
function pitch(row, gap) = wide(row) / len(row) + gap;
function layout(a, b, gap, cx, y) = len(b) == 0 ? row_at(a, gap, cx, y) :
    let(between = max(1.2, min(5, 0.9 * (21.7 - deep(a) - deep(b)))), y0 = -(deep(a) + deep(b) + between) / 2,
        s = min(pitch(a, gap), pitch(b, gap)) / 4)               // rows staggered, the rear one away from the post
    concat(row_at(a, gap, cx + s, y0 + deep(a) / 2), row_at(b, gap, cx - s, y0 + deep(a) + between + deep(b) / 2));

function edge(h, grow = 0) = let(a = h[2] / 2 + extra_hole_size / 2 + grow, b = h[3] / 2 + extra_hole_size / 2 + grow)
    [for (t = [0:7.5:352.5]) [h[0] + a * cos(t), h[1] + b * sin(t)]];
function room(p, inset) = min(HX - inset - abs(p[0]), HY - inset - abs(p[1]), norm(p - POST) - POST_R - inset);
function apart(p, q) = min([for (a = p) for (b = q) norm(a - b)]);
function inside(holes) = min([for (h = holes) for (p = edge(h, WALL)) room(p, LIP)]) > -0.02;
// 0.05: distances are taken between points on the edges, so they read a little long
function clear_of_others(holes) = len([for (i = [0:1:len(holes) - 1]) for (j = [0:1:i - 1])
    let(d = holes[i] - holes[j], r = (max(holes[i][2], holes[i][3]) + max(holes[j][2], holes[j][3])) / 2 + 2)
    if (norm([d[0], d[1]]) < r && apart(edge(holes[i]), edge(holes[j])) < WALL + 0.05) 1]) == 0;
function overlapping(holes) = len([for (i = [0:1:len(holes) - 1]) for (j = [0:1:i - 1])
    let(d = holes[i] - holes[j]) if (abs(d[0]) * 2 < min(holes[i][2], holes[j][2]) && abs(d[1]) * 2 < min(holes[i][3], holes[j][3])) 1]) > 0;
function fits(holes) = inside(holes) && !overlapping(holes) && clear_of_others(holes);

GAPS = [for (g = [hole_spacing:-0.5:1.2]) g, 1.2];
SPOTS = [for (cx = [-0.7, 0, -2, -4, -6]) for (y = [-0.7, 0]) [cx, y]];
// the widest spacing that fits, as near the middle as possible; [] = does not fit
function place(a, b, k = 0) = k >= len(GAPS) * len(SPOTS) ? [] :
    let(g = GAPS[floor(k / len(SPOTS))], s = SPOTS[k % len(SPOTS)], holes = layout(a, b, g, s[0], s[1]))
    fits(holes) ? holes : place(a, b, k + 1);
function solve(text_a, text_b) = let(a0 = sizes(text_a), b0 = sizes(text_b), a = len(a0) == 0 ? b0 : a0, b = len(a0) == 0 ? [] : b0)
    !readable(a) || !readable(b) ? "sizes: use 10 or 14x8" :
    len(a) == 0 ? "no holes given" :
    len(a) + len(b) > 24 ? "too many holes" :
    let(h = place(a, b)) len(h) == 0 ? "holes do not fit" : h;

// ---------------------------------------------------------------- the block
module lid2d(inset = 0) offset(r = -inset) offset(r = 1.2) offset(r = -1.2) difference() {
    square([2 * HX, 2 * HY], center = true);
    translate(POST) circle(POST_R);
}
function neat(v) = round(v * 200) / 200;           // corners on a 0.005 grid: no paper-thin leftovers where shapes meet
module hole2d(h, grow = 0) let(a = h[2] / 2 + extra_hole_size / 2 + grow, b = h[3] / 2 + extra_hole_size / 2 + grow)
    polygon([for (t = [0:1:127]) [neat(h[0] + a * cos(t * 360 / 128)), neat(h[1] + b * sin(t * 360 / 128))]]);
module layers(a, b) translate([0, 0, a * LAYER]) linear_extrude((b - a) * LAYER) children();
LEDGE = N - LID - 8;                               // first layer of the 45 degree part
function inset_at(k) = k < LEDGE ? LIP : max(0, LIP - LAYER * (k - LEDGE + 1));
function reach_at(k) = REACH - LAYER * max(0, N - LID - 1 - k);
module outside2d(k) {
    lid2d(inset_at(k));
    if (reach_at(k) > 0.05 - LIP) translate([NOSE[0], -HY - reach_at(k)]) square([NOSE[1] - NOSE[0], HY + reach_at(k)]);
}
module block(holes) {
    color(block_colour) difference() {
        union() {
            low = N - LID - 1 - floor((REACH + LIP - 0.05) / LAYER) - 1;      // below this layer nothing changes
            layers(0, low) lid2d(LIP);
            for (k = [low:N - LID - 1]) layers(k, k + 1) outside2d(k);
            layers(N - LID, N) outside2d(N);
        }
        translate([0, 0, FLOOR * LAYER]) linear_extrude(N * LAYER) for (h = holes) hole2d(h);
    }
    color(rim_colour) for (i = [0:len(holes) - 1]) {
        p = edge(holes[i]);
        near = min([for (j = [0:len(holes) - 1]) j == i ? 99 : apart(p, edge(holes[j])) / 2 - 0.2]);
        flare = max(0.3, min(RIM[2], near, min([for (q = p) room(q, 0)]) - 0.1));
        for (k = [0:len(RIM) - 1]) layers(N + k, N + k + 1) difference() {
            hole2d(holes[i], RIM[k] * flare / RIM[2]);
            hole2d(holes[i], k == len(RIM) - 1 ? min(0.3, flare / 3) : 0);
        }
    }
}
module sign(which, why) color("red") linear_extrude(1) {
    translate([0, 6]) text(which, size = 8, halign = "center", valign = "center");
    translate([0, -6]) text(why, size = 6, halign = "center", valign = "center");
    translate([0, -13]) square([90, 2], center = true);
}
module make(which, holes) {
    if (is_string(holes)) { echo(str("PROBLEM ", which, ": ", holes)); sign(which, holes); }
    else { echo(which, holes); block(holes); }
}
FRONT = solve(front_holes, front_second_row);
REAR = solve(rear_holes, rear_second_row);

// both blocks change colour on the same layer, so they share a plate
module mw_plate_1() {
    translate([0, -20, 0]) make("Front block", FRONT);
    // a sign lies flat: further back, or the front block hides it
    translate([0, is_string(REAR) ? 75 : 20, 0]) make("Rear block", REAR);
}
module mw_assembly_view() mw_plate_1();
mw_plate_1();
