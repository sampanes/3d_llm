// Handheld gear bar v1 (OpenSCAD + BOSL2). Parameters come from output/gen/params.scad
// (written by model.py from params.json). Every part is built in its print pose:
//   frame       bottom on the bed
//   gear_big    bearing ledge on the bed, crank post up
//   gear_small  bearing ledge on the bed
//   knob        bearing (contact) face on the bed, bolt-head pocket open on top
// World assembly (assembly.py): frame at origin; gears at z = GEAR_Z0; knobs at z = GEAR_TOP.
include <BOSL2/std.scad>
include <BOSL2/gears.scad>

$fn = 96;
$gear_steps = 20;
EPS = 0.01;

SEP = MOD * (Z_BIG + Z_SMALL) / 2;          // centre distance, unshifted spur pair
assert(abs(SEP - 2 * GRID) < 1e-6, "gear centres must be two openGrid cells apart");
AX_BIG = [0, 0];
AX_SMALL = [SEP, 0];
GEAR_Z0 = FRAME_T + BOSS_H - LEDGE_T;       // gear bottom (ledge) in the world
GEAR_TOP = GEAR_Z0 + GEAR_T;                // = inner race top = knob contact face
assert(abs(GEAR_TOP - (FRAME_T + BOSS_H + BRG_W)) < 1e-6, "bearing must sit flush with the gear top");
NUT_TIP_Z = NUT_POCKET - NUT_H;             // nut bottom face when pulled up to the pocket ceiling
KNOB_FLOOR = (NUT_TIP_Z + BOLT_LEN) - GEAR_TOP;   // knob material under the bolt head
KNOB_H = KNOB_FLOOR + HEAD_POCKET;
SPIN_BIG = -90;
SPIN_SMALL = 90 - 180 / Z_SMALL;

echo(str("centre distance ", SEP, "  gear z0 ", GEAR_Z0, "  knob height ", KNOB_H));

module hex_pocket(depth) {
    // across-flats HEX_AF; cylinder with $fn=6 takes the circumscribed diameter
    cylinder(d = HEX_AF / cos(30), h = depth, $fn = 6);
}

// ---------------------------------------------------------------- frame
module frame_outline() {
    hull() { translate(AX_BIG) circle(r = HUB_R); translate(AX_SMALL) circle(r = HUB_R); }
    hull() {
        translate(AX_SMALL) circle(r = WAIST_W / 2);
        translate([GRIP_X1, 0]) circle(r = GRIP_R - 1);   // inside the grip: no coincident walls
    }
}

module grip() {
    hull() for (x = [GRIP_X0, GRIP_X1]) {
        translate([x, 0, 0]) cylinder(r = GRIP_R, h = GRIP_H);
        translate([x, 0, GRIP_H]) scale([1, 1, 0.6]) sphere(r = GRIP_R);
    }
}

module frame_part() {
    difference() {
        union() {
            linear_extrude(FRAME_T) frame_outline();
            grip();
            for (a = [AX_BIG, AX_SMALL]) translate([a[0], a[1], FRAME_T - EPS]) {
                cylinder(d = SHOULDER_D, h = BOSS_H + EPS);
                cylinder(d = SPIGOT_D, h = BOSS_H + SPIGOT_H);
            }
        }
        for (a = concat([AX_BIG, AX_SMALL], [for (x = GRIP_HOLES) [x, 0]]))
            translate([a[0], a[1], -1]) {
                cylinder(d = BORE, h = 100);
                hex_pocket(NUT_POCKET + 1);
            }
    }
}

// ---------------------------------------------------------------- gears
module bearing_seat_cut() {
    translate([0, 0, -1]) cylinder(d = LEDGE_ID, h = LEDGE_T + 2);
    translate([0, 0, LEDGE_T]) cylinder(d = SEAT_D, h = SEAT_GRIP + EPS);
    translate([0, 0, LEDGE_T + SEAT_GRIP]) cylinder(d = RELIEF_D, h = GEAR_T);
}

module gear_body(z, spin) {
    spur_gear(mod = MOD, teeth = z, thickness = GEAR_T, pressure_angle = PA,
              profile_shift = 0, backlash = BACKLASH_EACH, gear_spin = spin, anchor = BOTTOM);
}

module gear_big_part() {
    difference() {
        union() {
            gear_body(Z_BIG, SPIN_BIG);
            translate([CRANK_R, 0, GEAR_T - EPS]) {
                cylinder(d = CRANK_D, h = CRANK_H - CRANK_D / 2 + EPS);
                translate([0, 0, CRANK_H - CRANK_D / 2]) sphere(d = CRANK_D);
            }
        }
        bearing_seat_cut();
    }
}

module gear_small_part() {
    difference() { gear_body(Z_SMALL, SPIN_SMALL); bearing_seat_cut(); }
}

// ---------------------------------------------------------------- knob
// Contact face (z=0) presses the inner race only; the spigot centres it in the bore. The bolt
// head drops into the hex pocket on top, so turning the knob turns the bolt into the nut that
// is held in the frame.
module knob_part() {
    flare = (KNOB_D - SHOULDER_D) / 2;   // 45 deg cone, prints without support
    difference() {
        union() {
            translate([0, 0, -SPIGOT_H]) cylinder(d = SPIGOT_D, h = SPIGOT_H + EPS);
            cylinder(d = SHOULDER_D, h = KNOB_NECK_H + EPS);
            translate([0, 0, KNOB_NECK_H]) cylinder(d1 = SHOULDER_D, d2 = KNOB_D, h = flare + EPS);
            translate([0, 0, KNOB_NECK_H + flare]) cylinder(d = KNOB_D, h = KNOB_H - KNOB_NECK_H - flare);
        }
        translate([0, 0, -SPIGOT_H - 1]) cylinder(d = BORE, h = KNOB_H + SPIGOT_H + 2);
        translate([0, 0, KNOB_H - HEAD_POCKET]) hex_pocket(HEAD_POCKET + 1);
        for (i = [0 : KNOB_SCALLOPS - 1]) rotate(i * 360 / KNOB_SCALLOPS)
            translate([KNOB_D / 2 + KNOB_SCALLOP_D * 0.25, 0, KNOB_NECK_H + flare + 1.5])
                cylinder(d = KNOB_SCALLOP_D, h = KNOB_H);
    }
}

// print pose: top face on the bed (no overhangs); world = translate(axis, GEAR_TOP) * this flip
module knob_print() { translate([0, 0, KNOB_H]) rotate([180, 0, 0]) knob_part(); }

module part_by_name(n) {
    if (n == "frame") frame_part();
    else if (n == "gear_big") gear_big_part();
    else if (n == "gear_small") gear_small_part();
    else if (n == "knob") knob_print();
}

if (PART != "none") part_by_name(PART);
