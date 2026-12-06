"""Geometry checks for the illustrative Blender layer, in local metres."""

import unittest

import numpy as np
import shapely as sh

from model3d.seismic_fit import fit


def triangles(poly, z=20):
    faces = sh.get_parts(sh.constrained_delaunay_triangles(poly))
    xy = sh.get_coordinates(faces).reshape(-1, 4, 2)[:, :3]
    return np.dstack((xy, np.full(xy.shape[:2], z)))


class SeismicFitTest(unittest.TestCase):
    row = [0, "cell", "Timber row", 12, 400, 0, 0, 8, 4]

    def test_courtyard_and_vertical_clearance(self):
        roof = sh.box(-12, -12, 12, 12).difference(sh.box(-4, -4, 4, 4))
        ((idx, x, y, z, width, depth, height, angle, levels, timber),) = fit([self.row], triangles(roof))
        slab = sh.box(x - width / 2, y - depth / 2, x + width / 2, y + depth / 2)
        self.assertTrue(roof.buffer(-0.2).contains(sh.affinity.rotate(slab, angle, use_radians=True)))
        self.assertGreater(z, 8)
        self.assertLess(z + height, 20)
        self.assertEqual((idx, levels, timber), (0, 4, 1))

    def test_ambiguous_small_and_wrong_elevation_are_skipped(self):
        roof = sh.box(-10, -10, 10, 10)
        self.assertEqual(len(fit([self.row] * 2, triangles(roof))), 0)
        self.assertEqual(len(fit([self.row], triangles(sh.box(-1, -1, 1, 1)))), 0)
        self.assertEqual(len(fit([self.row], triangles(roof, 23))), 0)

    def test_concrete_and_plan_row_identity(self):
        row = self.row.copy()
        row[2] = "Stepped midrise"
        missing = self.row.copy()
        missing[5] = 500
        result = fit([missing, row], triangles(sh.box(-10, -10, 10, 10)))
        self.assertEqual(result.shape, (1, 10))
        self.assertEqual(tuple(result[0, [0, 9]]), (1, 0))
