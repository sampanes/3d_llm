"""Unit tests for the pure mechanism geometry/kinematics layer."""

import math
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.mech import carve, geneva  # noqa: E402
from scripts.mech.gear_math import (  # noqa: E402
    equal_profile_shift_for_center_distance,
    external_gear_ratio,
    gear_metrics,
    internal_gear_ratio,
    planetary_angles,
    planetary_geometry,
    planetary_spacing,
    profile_shift_sum_for_center_distance,
    shifted_center_distance,
    spur_gear_angle,
    spur_train_phases,
    tooth_phase_at,
    zero_shift_center_distance,
)


def _wrapped(angle):
    return (angle + math.pi) % (2.0 * math.pi) - math.pi


class GenevaTests(unittest.TestCase):
    def test_index_geometry_uses_standard_relations(self):
        center = 50.715
        for slots in (3, 4, 6, 8):
            drive = geneva.index(slots, center, land=3.0)
            beta = math.pi / slots
            self.assertAlmostEqual(drive.amp, beta, places=12)
            self.assertAlmostEqual(drive.gamma, math.pi / 2.0 - beta, places=12)
            self.assertAlmostEqual(drive.a, center * math.sin(beta), places=12)
            self.assertAlmostEqual(drive.R, center * math.cos(beta), places=12)
            self.assertAlmostEqual(abs(drive.advance), 2.0 * beta, places=10)

    def test_external_geneva_counter_rotates_and_accumulates_exactly(self):
        for sense in (-1, 1):
            drive = geneva.index(4, 50.715, sense=sense, land=3.0)
            self.assertAlmostEqual(drive.advance, -sense * math.pi / 2.0, places=10)
            self.assertAlmostEqual(drive.star_angle(4.0 * 2.0 * math.pi), -sense * 2.0 * math.pi)

        two_pin = geneva.index(6, 60.0, pins=2)
        self.assertEqual(len(two_pin.windows), 2)
        self.assertAlmostEqual(abs(two_pin.advance), 2.0 * math.pi / 3.0, places=10)

    def test_engaged_pin_stays_on_radial_slot_centerline(self):
        drive = geneva.index(4, 50.715, land=3.0)
        for t_in, t_out, driver, pin, slot in drive.windows:
            for t in np.linspace(t_in, t_out, 21):
                point = drive.pin_world(driver, pin, float(t))
                pin_heading = math.atan2(point[1], point[0])
                slot_heading = slot + drive.star_angle(float(t))
                self.assertAlmostEqual(_wrapped(pin_heading - slot_heading), 0.0, places=10)

    def test_double_geneva_toggle_reciprocates_without_net_advance(self):
        drive = geneva.toggle(90, 72, land=7.8, bore_d=21.9)
        self.assertAlmostEqual(drive.a, 72 / math.sqrt(2.0), places=10)
        self.assertAlmostEqual(drive.R, 72 / math.sqrt(2.0), places=10)
        self.assertAlmostEqual(drive.advance, 0.0, places=10)
        angles = [drive.star_angle(t) for t in np.linspace(0.0, 2.0 * math.pi, 721)]
        self.assertAlmostEqual(max(angles) - min(angles), math.pi / 2.0, places=6)

    def test_toggle_full_cycle_check_reports_clearance_and_both_locks(self):
        drive = geneva.toggle(90, 72, land=7.8, bore_d=21.9)
        report = drive.check(steps=24)
        for name in ("pin_star", "pin_disc", "pin_pin", "disc_disc", "star_disc"):
            self.assertGreaterEqual(report[name], -1e-9, name)
        self.assertEqual(len(report["locks"]), 2)
        for lock in report["locks"]:
            self.assertTrue(all(play is not None for play in lock["play_deg"]))

    def test_invalid_geneva_inputs_fail_early(self):
        for bad in (0, 2, 3.5, math.nan, math.inf):
            with self.subTest(n=bad), self.assertRaises(ValueError):
                geneva.index(bad, 50.0)
        for kwargs in (
            {"c": 0.0},
            {"c": math.inf},
            {"c": 50.0, "pins": 0},
            {"c": 50.0, "sense": 0},
            {"c": 50.0, "gap": math.nan},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                geneva.index(4, **kwargs)

    def test_disc_profile_cache_honors_requested_resolution(self):
        drive = geneva.index(4, 50.715, land=3.0)
        coarse = drive.disc_profiles(rays=32, steps=36)
        fine = drive.disc_profiles(rays=48, steps=36)
        self.assertEqual(len(coarse[0]), 32)
        self.assertEqual(len(fine[0]), 48)
        self.assertIs(coarse, drive.disc_profiles(rays=32, steps=36))

    def test_settings_round_trip_preserves_geometry_resolution(self):
        drive = geneva.index(4, 50.715, land=3.0, seg=31)
        restored = geneva.Drive.from_settings(drive.settings())
        self.assertEqual(restored.seg, 31)
        self.assertEqual(restored.settings(), drive.settings())


class CarveTests(unittest.TestCase):
    def test_polygon_sdf_sign_and_distance(self):
        square = np.array([[-2.0, -2.0], [2.0, -2.0], [2.0, 2.0], [-2.0, 2.0]])
        values = carve.poly_sdf(np.array([[0.0, 0.0], [3.0, 0.0], [2.0, 0.0]]), [square])
        self.assertAlmostEqual(values[0], 2.0, places=12)
        self.assertAlmostEqual(values[1], -1.0, places=12)
        self.assertAlmostEqual(values[2], 0.0, places=12)

    def test_grid_contour_is_closed_ccw_around_positive_region(self):
        grid = carve.Grid(-3.0, -3.0, 3.0, 3.0, h=0.25)
        field = grid.field(carve.circle_sdf(grid.pts, (0.0, 0.0), 2.0))
        loops = grid.contours(field)
        self.assertEqual(len(loops), 1)
        self.assertGreater(carve.area(loops[0]), 0.0)
        self.assertAlmostEqual(carve.area(loops[0]), math.pi * 4.0, delta=0.35)

    def test_cutter_profile_crosses_faces_without_coplanar_rings(self):
        profile = carve.edge_profile(0.0, 8.0, top_round=1.2, bed_chamfer=0.6)
        heights = [z for z, _ in profile]
        self.assertLess(heights[0], 0.0)
        self.assertGreater(heights[-1], 8.0)
        self.assertNotIn(0.0, heights)
        self.assertNotIn(8.0, heights)


class GearMathTests(unittest.TestCase):
    def test_standard_zero_shift_metrics(self):
        metrics = gear_metrics(2.0, 20, 20.0)
        self.assertEqual(metrics.teeth, 20)
        self.assertAlmostEqual(metrics.pitch_radius_mm, 20.0)
        self.assertAlmostEqual(metrics.base_radius_mm, 20.0 * math.cos(math.radians(20.0)))
        self.assertAlmostEqual(metrics.addendum_radius_mm, 22.0)
        self.assertAlmostEqual(metrics.root_radius_mm, 17.5)
        self.assertAlmostEqual(metrics.tooth_thickness_mm, math.pi)
        self.assertAlmostEqual(metrics.undercut_limit_teeth, 17.09726434082606)

    def test_center_distance_and_equal_profile_shift_match_sator_case(self):
        module = 2.25
        target = math.hypot(90.0, 90.0)
        self.assertAlmostEqual(zero_shift_center_distance(module, 56, 56), 126.0)
        shift = equal_profile_shift_for_center_distance(module, 56, 56, target, 25.0)
        self.assertAlmostEqual(shift, 0.2907433206474455, places=12)
        actual = shifted_center_distance(module, 56, 56, shift, shift, 25.0)
        self.assertAlmostEqual(actual, target, places=10)

        self.assertAlmostEqual(
            profile_shift_sum_for_center_distance(module, 56, 56, 126.0, 25.0),
            0.0,
            places=12,
        )
        contracted = 125.0
        negative_shift = profile_shift_sum_for_center_distance(
            module, 56, 56, contracted, 25.0
        )
        self.assertLess(negative_shift, 0.0)
        self.assertAlmostEqual(
            shifted_center_distance(
                module, 56, 56, negative_shift, 0.0, 25.0
            ),
            contracted,
            places=10,
        )

    def test_external_and_internal_ratios_have_correct_direction(self):
        self.assertAlmostEqual(external_gear_ratio(12, 24), -0.5)
        self.assertAlmostEqual(internal_gear_ratio(12, 48), 0.25)
        with self.assertRaises(ValueError):
            internal_gear_ratio(48, 12)

    def test_spur_train_ratio_and_tooth_phase_stay_interlocked(self):
        expected = (0.0, 23.0 * math.pi / 24.0, math.pi, 14.0 * math.pi / 15.0)
        for actual, wanted in zip(spur_train_phases([12, 24, 18, 15]), expected):
            self.assertAlmostEqual(actual, wanted, places=12)

        for teeth in ([12, 24], [13, 17], [12, 25], [12, 24, 18], [20, 11, 30, 15]):
            phases = spur_train_phases(teeth)
            for index in range(len(teeth)):
                angle = spur_gear_angle(index, 1.3, teeth, phases)
                sign = 1.0 if index % 2 == 0 else -1.0
                self.assertAlmostEqual(angle - phases[index], sign * teeth[0] / teeth[index] * 1.3)
            for pair in range(len(teeth) - 1):
                for theta in (0.0, 0.2, 0.75, 1.9, 3.6, 5.5):
                    left = spur_gear_angle(pair, theta, teeth, phases)
                    right = spur_gear_angle(pair + 1, theta, teeth, phases)
                    phase_sum = (
                        tooth_phase_at(left, 0.0, teeth[pair])
                        + tooth_phase_at(right, math.pi, teeth[pair + 1])
                    ) % 1.0
                    self.assertAlmostEqual(phase_sum, 0.5, places=9)

    def test_planetary_geometry_angles_and_spacing(self):
        geometry = planetary_geometry(2.0, 12, 12, planet_count=3)
        self.assertEqual(geometry.ring_teeth, 36)
        self.assertAlmostEqual(geometry.planet_center_radius_mm, 24.0)
        self.assertTrue(geometry.equally_spaced)
        self.assertEqual(planetary_spacing(12, 36, 3), 16.0)
        self.assertEqual(planetary_spacing(12, 36, 4), 12.0)
        self.assertFalse(float(planetary_spacing(12, 36, 5)).is_integer())

        for fixed in ("ring", "carrier", "sun"):
            angles = planetary_angles(1.0, 12, 12, fixed)
            self.assertEqual(angles.ring_teeth, 36)
            self.assertAlmostEqual(getattr(angles, fixed), 0.0)
            train = (angles.sun - angles.carrier) / (angles.ring - angles.carrier)
            planet = (angles.planet_spin - angles.carrier) / (angles.sun - angles.carrier)
            self.assertAlmostEqual(train, -36 / 12)
            self.assertAlmostEqual(planet, -12 / 12)

        reduction = planetary_angles(1.0, 12, 18, "ring")
        self.assertAlmostEqual(reduction.carrier, 0.2)

    def test_invalid_geometry_fails_loudly(self):
        with self.assertRaises(ValueError):
            gear_metrics(0.0, 20)
        with self.assertRaises(ValueError):
            gear_metrics(2.0, 12.5)
        with self.assertRaises(ValueError):
            planetary_angles(1.0, 12, 12, "frame")
        for bad in (math.nan, math.inf, -math.inf):
            with self.subTest(value=bad), self.assertRaises(ValueError):
                shifted_center_distance(2.0, 20, 20, bad, 0.0)
            with self.subTest(value=bad), self.assertRaises(ValueError):
                spur_gear_angle(0, 0.0, [20, 20], [0.0, bad])


if __name__ == "__main__":
    unittest.main()
