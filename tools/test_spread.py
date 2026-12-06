"""Regression checks for the separate Seattle comparison."""

import json
import unittest
from pathlib import Path

import numpy as np

import spread


class Allocation(unittest.TestCase):
    def test_fewest_cells_then_equalise_with_capacity_and_land_tie_break(self):
        room = np.array([8.0, 5.0, 5.0, 1.0])
        ground = np.array([1.0, 2.0, 1.0, 1.0])
        np.testing.assert_allclose(spread.allocate(room, ground, 12), [7, 0, 5, 0])
        np.testing.assert_allclose(spread.allocate(room, ground, 8), [8, 0, 0, 0])
        with self.assertRaises(ValueError):
            spread.allocate(room, ground, 20)

    def test_rail_floor_forces_a_longer_trip_and_infeasibility_is_visible(self):
        args = (
            np.array([6.0, 0.0, 0.0]),
            np.array([0.0, 6.0, 4.0]),
            np.ones(3),
            np.array([0, 0, 1]),
            np.array([[0.0, 0.0], [4.0, 0.0]]),
            np.array([False, False, True]),
        )
        arrivals, mean, nearby = spread.transport(*args, rail_min=3, block_limit=6)
        np.testing.assert_allclose(arrivals, [0, 3, 3])
        self.assertAlmostEqual(mean, 2)
        self.assertAlmostEqual(nearby, 0.5)
        with self.assertRaises(ValueError):
            spread.transport(*args, rail_min=5, block_limit=6)

    def test_block_limit_combines_both_rail_groups(self):
        arrivals, _, _ = spread.transport(
            np.array([8.0, 0.0, 0.0, 0.0]),
            np.array([0.0, 5.0, 5.0, 5.0]),
            np.ones(4),
            np.array([0, 0, 0, 1]),
            np.array([[0.0, 0.0], [1.0, 0.0]]),
            np.array([False, True, False, False]),
            rail_min=2,
            block_limit=5,
        )
        self.assertAlmostEqual(arrivals[1] + arrivals[2], 5)
        self.assertAlmostEqual(arrivals[3], 3)


class Export(unittest.TestCase):
    def test_variant_matches_comparison_and_preserves_heritage(self):
        folder = Path(__file__).resolve().parents[1] / "data/spread"
        report = json.loads((folder / "seattle.json").read_text())
        layer = json.loads((folder / "seattle.geojson").read_text())
        cap = layer["metadata"]["arrival_cap"]
        variant = report["variants"][str(cap)]
        base = report["baseline"]
        self.assertEqual(cap, report["selected_cap"])
        self.assertLess(variant["hhi"], base["hhi"])
        self.assertLess(variant["block_hhi"], base["block_hhi"])
        self.assertLessEqual(variant["peak_block"], report["block_limit"] + 1e-6)
        self.assertLess(variant["top_100_share"], base["top_100_share"] / 2)
        self.assertEqual(variant["hazards"], base["hazards"])
        cells = [feature["properties"] for feature in layer["features"]]
        self.assertEqual(len({c["cell"] for c in cells}), len(cells))
        self.assertAlmostEqual(sum(c["residents"] for c in cells), base["residents"], places=5)
        self.assertAlmostEqual(sum(c["arrivals"] for c in cells), base["moved"], places=5)
        self.assertEqual(sum(c["arrivals"] > 0 for c in cells), variant["receiving_cells"])
        for cell in cells:
            if cell["heritage"]:
                self.assertEqual(cell["arrivals"], 0)
                self.assertAlmostEqual(cell["built_m2"], cell["built_m2_today"], delta=0.051)
            if cell["arrivals"] > 0:
                self.assertFalse(cell["zone_share"])
                self.assertLessEqual(cell["arrivals"], cap + 1e-6)
                self.assertEqual(cell["kind"], "new homes")
                self.assertTrue(1 <= cell["floors"] <= 8)
