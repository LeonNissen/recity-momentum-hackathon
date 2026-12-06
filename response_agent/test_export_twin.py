"""Tests for the twin export (#i38). Synthetic data only, no toolkit files, no weights."""

import unittest

import numpy as np
from rasterio.transform import from_origin

import export_twin
import impact


class EncodeLevels(unittest.TestCase):
    def test_levels_become_tenths_and_the_special_cells_keep_their_codes(self):
        level = np.array([[0.0, 0.3, 2.5, 8.0], [-1.0, impact.NEVER, np.nan, 1.25]], dtype="float32")
        codes = export_twin.encode_levels(level)
        self.assertEqual(codes.dtype, np.uint8)
        self.assertEqual(codes[0].tolist(), [0, 3, 25, 80])
        self.assertEqual(codes[1, 0], export_twin.WATER)
        self.assertEqual(codes[1, 1], export_twin.DRY)
        self.assertEqual(codes[1, 2], export_twin.NO_DATA)
        self.assertIn(int(codes[1, 3]), (12, 13))  # 1.25 m sits between two steps

    def test_mercator_grid_keeps_the_values_and_the_extent(self):
        codes = np.full((40, 60), export_twin.DRY, dtype="uint8")
        codes[10:20, 5:25] = 14
        transform = from_origin(133.50, 33.60, 0.0002, 0.0002)
        warped, bounds = export_twin.to_mercator(codes, transform)
        self.assertEqual(set(np.unique(warped).tolist()) - {export_twin.NO_DATA}, {14, export_twin.DRY})
        # Nearest-cell resampling: the share of wet cells stays the same within a cell row or column.
        self.assertAlmostEqual((warped == 14).mean(), (codes == 14).mean(), delta=0.02)
        west, south, east, north = bounds
        self.assertAlmostEqual(west, 133.50, places=3)
        self.assertAlmostEqual(north, 33.60, places=3)
        self.assertAlmostEqual(east, 133.512, places=3)
        self.assertAlmostEqual(south, 33.592, places=3)


class RoadFeatures(unittest.TestCase):
    def test_only_roads_the_plan_groups_are_exported_with_their_group_level(self):
        xy = np.array([[133.5, 33.5], [133.50012345, 33.5]])
        roads = [
            {"floods_at_m": 1.24, "name": "A", "class": "primary", "xy": xy},
            {"floods_at_m": 3.4, "name": "B", "class": "primary", "xy": xy},
            {"floods_at_m": -1.0, "name": "C", "class": "primary", "xy": xy},
        ]
        out = export_twin.road_features(roads, 3.0)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["properties"]["g"], 1.2)
        self.assertEqual(out[0]["geometry"]["coordinates"][1], [133.50012, 33.5])


if __name__ == "__main__":
    unittest.main()
