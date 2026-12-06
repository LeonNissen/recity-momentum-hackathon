"""Tests of the heritage rule (#i76): held cells keep their buildings and take no new homes, their residents may
move, and the measure follows the zones."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import heritage  # noqa: E402
import rehousing  # noqa: E402


class HeldCells(unittest.TestCase):
    def setUp(self):
        # four cells: two in the flood zone, two dry with room for everyone
        self.today = np.array([100.0, 60.0, 10.0, 0.0])
        self.shares = {"flood_river": np.array([1.0, 1.0, 0.0, 0.0])}
        self.upper = np.array([100.0, 60.0, 300.0, 300.0])  # solved with tolerance 0: the default gives up 1% of the gain

    def test_without_the_rule_the_zone_is_emptied(self):
        plan = rehousing.solve_full(self.today, self.shares, self.upper, 0.0)["plan"]
        self.assertAlmostEqual(float(plan[:2].sum()), 0.0, places=3)

    def test_residents_of_a_held_cell_in_a_zone_move_like_everyone_else(self):
        result = rehousing.solve_full(self.today, self.shares, self.upper, 0.0, held=np.array([True, False, False, False]))
        plan = result["plan"]
        self.assertAlmostEqual(float(plan[:2].sum()), 0.0, places=3)
        self.assertAlmostEqual(float(plan.sum()), 170.0, places=3)
        self.assertAlmostEqual(result["moved"], 160.0, places=3)

    def test_the_buildings_of_a_held_cell_stay_and_stay_in_the_zone(self):
        held, built = np.array([True, False, False, False]), np.array([5000.0, 3000.0, 500.0, 0.0])
        plan = rehousing.solve_full(self.today, self.shares, self.upper, 0.0, built=built, held=held)["plan"]
        after = rehousing.built_after(self.today, plan, built, "v2", held)
        self.assertAlmostEqual(float(plan[0]), 0.0, places=3)
        self.assertAlmostEqual(float(after[0]), 5000.0, places=3)  # the building stands, empty of residents
        self.assertAlmostEqual(float(after[1]), 0.0, places=3)  # the cell next to it is not held: its building goes
        self.assertLess(float(rehousing.built_after(self.today, plan, built, "v2")[0]), 1.0)  # without the rule it would go too

    def test_a_cell_counts_as_emptied_by_its_buildings_not_its_residents(self):
        inputs = {"today": self.today, "area_ha": np.ones(4), "built": np.array([5000.0, 3000.0, 500.0, 0.0]),
                  "shares": {z: np.zeros(4) for z in heritage.ZONES}}
        district = [{"name": "Old town", "code": "OT", "share": np.array([1.0, 1.0, 0.0, 0.0])}]
        plan = np.array([0.0, 0.0, 170.0, 0.0])
        kept = heritage.report(inputs, district, plan, np.array([5000.0, 3000.0, 9000.0, 0.0]))[0]
        gone = heritage.report(inputs, district, plan, np.array([5000.0, 0.0, 9000.0, 0.0]))[0]
        self.assertEqual((kept["cells_emptied"], kept["residents_plan"]), (0, 0.0))
        self.assertEqual(gone["cells_emptied"], 1)

    def test_a_held_dry_cell_takes_no_new_homes(self):
        plan = rehousing.solve_full(self.today, self.shares, self.upper, 0.0, held=np.array([False, False, True, False]))["plan"]
        self.assertAlmostEqual(float(plan[2]), 10.0, places=3)
        self.assertAlmostEqual(float(plan[3]), 160.0, places=3)


class Measure(unittest.TestCase):
    def zones(self, **given):
        return {**dict.fromkeys(heritage.ZONES, 0.0), **given}

    def test_flood_means_raise_ground_means_retrofit_nothing_means_keep(self):
        self.assertEqual(heritage.measure(self.zones(flood_river=0.26, liquefaction=0.55))[0], "raise")
        self.assertEqual(heritage.measure(self.zones(liquefaction=1.0))[0], "keep and retrofit")
        self.assertNotIn("slope", heritage.measure(self.zones(liquefaction=1.0))[1])
        self.assertEqual(heritage.measure(self.zones(landslide=0.05))[0], "keep")


if __name__ == "__main__":
    unittest.main()
