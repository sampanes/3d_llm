"""Tests for the flat-profile tools: profile2d (bend), nut_slot, photo_fit.

All geometry is synthetic: an L-shaped bracket with an arm and a knob.
"""

import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import trimesh
from click.testing import CliRunner
from PIL import Image, ImageDraw
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts import nut_slot, photo_fit, profile2d  # noqa: E402

H = 12.0


def bracket() -> Polygon:
    # strip along the bottom (y 0..9), wall up the left, an arm and a knob on top
    return unary_union([
        box(0, 0, 80, 9), box(0, 0, 10, 70), box(0, 62, 35, 70), Point(35, 66).buffer(6, 64),
    ])


def bracket_mesh() -> trimesh.Trimesh:
    return profile2d.extrude(bracket(), H)


def bent():
    # strip turned 10 deg away from the arm, pivoting on the wall's outer face
    return profile2d.bend_profile(bracket(), (0, 9), 0.0, (40, 4), -10.0)


class LoadProfileTest(unittest.TestCase):
    def test_extrusion_round_trips(self):
        prof = profile2d.load_profile(bracket_mesh())
        self.assertAlmostEqual(prof.height, H, places=6)
        self.assertLess(prof.polygon.symmetric_difference(bracket()).area, 0.5)
        self.assertFalse(prof.edges_differ)

    def test_chamfered_edges_are_reported_not_rejected(self):
        core = profile2d.extrude(bracket(), H - 2, 1.0)
        skin = profile2d.extrude(bracket().buffer(-0.8), H)
        prof = profile2d.load_profile(trimesh.boolean.union([core, skin], engine="manifold"))
        self.assertTrue(prof.edges_differ)

    def test_not_an_extrusion(self):
        with self.assertRaises(profile2d.ProfileError):
            profile2d.load_profile(trimesh.creation.cone(radius=10, height=20))


class BendTest(unittest.TestCase):
    def test_moved_piece_lands_where_the_matrix_says(self):
        res = bent()
        self.assertEqual(res.polygon.geom_type, "Polygon")
        self.assertEqual(res.joints, 1)          # through the wall only; the strip's top edge is no joint
        far = res.matrix @ [80, 0, 1]
        self.assertLess(res.polygon.exterior.distance(Point(far[0], far[1])), 1e-3)
        self.assertLess(far[1], -12)             # 80 mm out, 10 deg down
        # the fixed side did not move
        self.assertTrue(res.polygon.buffer(1e-6).contains(Point(34, 69)))

    def test_cut_that_misses(self):
        with self.assertRaises(profile2d.ProfileError):
            profile2d.bend_profile(bracket(), (0, 200), 0.0, (0, 300), 5.0)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            src, out = Path(d) / "a.stl", Path(d) / "b.stl"
            bracket_mesh().export(src)
            r = CliRunner().invoke(profile2d.cli, ["bend", str(src), str(out), "--cut", "0,9",
                                                   "--move-side", "40,4", "--deg", "-10"])
            self.assertEqual(r.exit_code, 0, r.output)
            self.assertTrue(trimesh.load(out).is_watertight)
            self.assertIn("--frame-deg -10.0", r.output)


class NutSlotTest(unittest.TestCase):
    def setUp(self):
        self.res = bent()
        self.mesh = profile2d.extrude(self.res.polygon, H)
        self.centre = nut_slot.frame_point(40, 4.5, -10.0, (0, 9))

    def test_slot_and_hole(self):
        out = nut_slot.cut_slots(self.mesh, [self.centre], 90 - 10.0, "#8")
        self.assertTrue(out.mesh.is_watertight)
        self.assertLess(out.mesh.volume, self.mesh.volume - 100)
        self.assertAlmostEqual(out.slot_top / 0.2, round(out.slot_top / 0.2), places=6)
        self.assertAlmostEqual(out.pause_z, out.slot_top + 0.2)
        lo, hi = out.slots[0].walls
        self.assertAlmostEqual(lo, (9 - 3.6) / 2, delta=0.05)
        self.assertAlmostEqual(hi, (9 - 3.6) / 2, delta=0.05)
        # the hole stops just past the strip: the knob above is not drilled
        self.assertLess(abs(out.slots[0].hole_span[1]), 6.0)
        # nut seat: just below the seat flat is plastic, just above it is the open slot
        c = np.array(self.centre)
        af = 8.73 + 0.3
        self.assertTrue(out.mesh.contains([[c[0], c[1], H / 2 - af / 2 - 0.3]])[0])
        self.assertFalse(out.mesh.contains([[c[0], c[1], H / 2 - af / 2 + 0.3]])[0])

    def test_too_thin(self):
        thin = profile2d.extrude(self.res.polygon, 8.0)
        with self.assertRaises(nut_slot.NutSlotError):
            nut_slot.cut_slots(thin, [self.centre], 80.0, "#8")

    def test_outside(self):
        with self.assertRaises(nut_slot.NutSlotError):
            nut_slot.cut_slots(self.mesh, [(60, 30)], 80.0, "#8")

    def test_cli_frame_options(self):
        with tempfile.TemporaryDirectory() as d:
            src, out = Path(d) / "a.stl", Path(d) / "b.stl"
            self.mesh.export(src)
            r = CliRunner().invoke(nut_slot.cli, [str(src), str(out), "--at", "40,4.5", "--axis-deg", "90",
                                                  "--frame-deg=-10", "--frame-pivot", "0,9"])
            self.assertEqual(r.exit_code, 0, r.output)
            self.assertIn("--pause", r.output)


def synthetic_photo(poly: Polygon, px_per_mm, deg, rgb, mirror=False, size=(1800, 1500)):
    img = Image.new("RGB", size, (128, 120, 110))
    a = np.radians(deg)
    R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    pts = np.asarray(poly.exterior.coords) - np.asarray(poly.centroid.coords[0])
    if mirror:
        pts = pts * [-1, 1]
    pts = pts @ R.T * px_per_mm
    pix = [(size[0] / 2 + x, size[1] / 2 - y) for x, y in pts]
    ImageDraw.Draw(img).polygon(pix, fill=rgb)
    return img


class PhotoFitTest(unittest.TestCase):
    def fit(self, img, try_mirror):
        model = photo_fit.model_outline(bracket_mesh())
        # spool colour #96D8AF, photo drawn bluer, as warm/cool light shifts it
        mask = photo_fit.color_mask(img, photo_fit.parse_color("#96D8AF"))
        return photo_fit.fit_photo(model, photo_fit.photo_outline(mask),
                                   rigid=(-5, 14, 50, 75), measure=[(12, -1, 82, 9.5)],
                                   try_mirror=try_mirror, angle_step=30)

    def test_measures_a_bend(self):
        img = synthetic_photo(bent().polygon, 12.0, 25.0, (110, 215, 205))
        res = self.fit(img, try_mirror=False)
        self.assertLess(res.residual, 0.3)
        self.assertAlmostEqual(res.px_per_mm, 12.0, delta=0.2)
        self.assertAlmostEqual(res.regions[0].deg, -10.0, delta=0.5)

    def test_symmetric_rigid_region_is_flagged(self):
        # a plain L with equal legs is symmetric about its diagonal
        L = unary_union([box(0, 0, 60, 10), box(0, 0, 10, 60)])
        img = synthetic_photo(L, 10.0, 15.0, (110, 215, 205))
        model = photo_fit.model_outline(profile2d.extrude(L, H))
        mask = photo_fit.color_mask(img, photo_fit.parse_color("#96D8AF"))
        res = photo_fit.fit_photo(model, photo_fit.photo_outline(mask), angle_step=30)
        self.assertTrue(res.mirror_ambiguous)

    def test_mirrored_photo(self):
        img = synthetic_photo(bent().polygon, 12.0, -40.0, (110, 215, 205), mirror=True)
        res = self.fit(img, try_mirror=True)
        self.assertTrue(res.mirrored)
        self.assertFalse(res.mirror_ambiguous)
        self.assertAlmostEqual(res.regions[0].deg, -10.0, delta=0.5)

    def test_wrong_colour(self):
        img = synthetic_photo(bracket(), 12.0, 0.0, (110, 215, 205))
        with self.assertRaises(photo_fit.PhotoFitError):
            photo_fit.color_mask(img, (220, 40, 40))


if __name__ == "__main__":
    unittest.main()
