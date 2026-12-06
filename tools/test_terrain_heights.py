"""Regression cases for the Seattle reservoir cliffs in both 3D views."""

import unittest

import numpy as np

from model3d.prep import terrain_heights


class TerrainHeights(unittest.TestCase):
    def test_high_reservoir_does_not_raise_the_valley_or_its_roads(self):
        # A smooth hillside crosses the nearest-water boundary between sea and reservoir.
        land = np.broadcast_to(np.minimum(np.arange(61) * 2.5, 120), (15, 61))
        water = np.zeros_like(land, bool)
        water[:, :2] = True
        water[5:10, 52:57] = True
        built = np.zeros_like(water)
        built[7, 32] = True
        z, level, wet = terrain_heights(land, water, built)

        valley = np.s_[:, 14:44]
        np.testing.assert_allclose(z[valley], land[valley], atol=0.01)
        self.assertFalse(wet[valley].any())
        self.assertTrue((level[valley] + 4 <= z[valley]).all())
        self.assertTrue((np.abs(np.diff(z[valley], axis=1)) < 3).all())
        self.assertEqual(level[7, 0], 0)
        self.assertEqual(level[7, 54], 119.5)
        self.assertEqual(level[4, 51], level[7, 54])  # diagonal bank vertex
        self.assertLess(z[7, 54], level[7, 54])
        self.assertTrue(wet[7, 54])

    def test_smoothing_keeps_dry_banks_and_building_pads_above_water(self):
        land = np.zeros((21, 21))
        water = np.ones_like(land, bool)
        water[10, 10] = False
        built = np.zeros_like(water)
        built[4, 4] = True
        z, level, _ = terrain_heights(land, water, built)
        self.assertGreater(z[10, 10], level[10, 10])
        self.assertGreaterEqual(z[4, 4] - level[4, 4], 1.19)
        self.assertLess(z[6, 6], level[6, 6])

    def test_no_water_has_no_bridge_floor(self):
        land = np.ones((6, 6))
        dry = np.zeros_like(land, bool)
        z, level, wet = terrain_heights(land, dry, dry)
        np.testing.assert_allclose(z, land)
        self.assertFalse(wet.any())
        self.assertTrue((level + 4 <= z).all())
