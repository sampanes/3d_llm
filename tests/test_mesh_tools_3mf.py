"""Tests for the stdlib 3MF reader in mesh_tools (trimesh's needs lxml)."""

import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.mesh_tools import load_3mf, load_mesh  # noqa: E402

NS = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"


def _cube_xml(oid):
    v = [(x, y, z) for z in (0, 1) for y in (0, 1) for x in (0, 1)]
    tris = [(0, 2, 1), (1, 2, 3), (4, 5, 6), (5, 7, 6), (0, 1, 4), (1, 5, 4),
            (2, 6, 3), (3, 6, 7), (0, 4, 2), (2, 4, 6), (1, 3, 5), (3, 7, 5)]
    vs = "".join(f'<vertex x="{a}" y="{b}" z="{c}"/>' for a, b, c in v)
    ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in tris)
    return (f'<object id="{oid}" type="model"><mesh><vertices>{vs}</vertices>'
            f'<triangles>{ts}</triangles></mesh></object>')


def _write(path, unit, body):
    xml = (f'<?xml version="1.0"?><model xmlns="{NS}" unit="{unit}">{body}</model>')
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("3D/3dmodel.model", xml)


class Load3mfTests(unittest.TestCase):
    def test_components_transforms_and_units(self):
        body = (
            "<resources>" + _cube_xml(1)
            # component: cube moved +10 in x; build item: scaled x2 then moved +5 in z
            + '<object id="2" type="model"><components>'
              '<component objectid="1" transform="1 0 0 0 1 0 0 0 1 10 0 0"/>'
              "</components></object></resources>"
            '<build><item objectid="2" transform="2 0 0 0 2 0 0 0 2 0 0 5"/></build>'
        )
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "t.3mf"
            _write(p, "centimeter", body)
            m = load_3mf(p)
            # (10..11)*2 cm = 20..22 cm -> 200..220 mm; z (0..1)*2+5 = 5..7 cm -> 50..70 mm
            np.testing.assert_allclose(m.bounds, [[200, 0, 50], [220, 20, 70]])
            self.assertTrue(m.is_watertight)
            self.assertAlmostEqual(m.volume, 20 ** 3)
            self.assertEqual(len(load_mesh(p).faces), 12)


if __name__ == "__main__":
    unittest.main()
