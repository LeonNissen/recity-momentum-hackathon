"""Tests for tools/rehousing.py on a hand-made grid of five cells."""

from __future__ import annotations

import unittest

import numpy as np

from rehousing import built_after, solve, solve_full, table

# Cells: 0 deep in the flood zone, 1 half in it, 2 in the landslide zone, 3 and 4 outside every zone.
TODAY = np.array([1000.0, 400.0, 300.0, 100.0, 0.0])
SHARES = {
    "flood_river": np.array([1.0, 0.5, 0.0, 0.0, 0.0]),
    "landslide": np.array([0.0, 0.0, 1.0, 0.0, 0.0]),
}


class Solve(unittest.TestCase):
    def test_zero_exposure_is_binding_even_for_partial_cells(self):
        upper = np.full(5, 2000.0)
        plan = solve_full(TODAY, SHARES, upper, tolerance=0.5, empty_hazard_zones=True)["plan"]
        np.testing.assert_array_equal(plan[:3], 0)
        self.assertAlmostEqual(plan.sum(), TODAY.sum())
        with self.assertRaisesRegex(RuntimeError, "stage 1 failed"):
            solve_full(TODAY, SHARES, TODAY, empty_hazard_zones=True)

    def test_everyone_stays(self):
        plan = solve(TODAY, SHARES, np.array([0, 0, 0, 900, 500.0]))
        self.assertAlmostEqual(plan.sum(), TODAY.sum(), places=3)

    def test_moves_people_out_of_zones_when_there_is_room(self):
        plan = solve(TODAY, SHARES, np.array([0, 0, 0, 1500, 500.0]), tolerance=0.0)
        self.assertAlmostEqual(SHARES["flood_river"] @ plan, 0.0, places=3)
        self.assertAlmostEqual(SHARES["landslide"] @ plan, 0.0, places=3)

    def test_never_raises_a_hazard_row(self):
        # The only free room is in the landslide zone: moving flood residents there is not allowed.
        upper = np.array([0, 0, 5000, 100, 0.0])
        plan = solve(TODAY, SHARES, upper)
        for share in SHARES.values():
            self.assertLessEqual(share @ plan, share @ TODAY + 1e-6)

    def test_respects_the_cap(self):
        upper = np.array([0, 0, 0, 600, 300.0])
        plan = solve(TODAY, SHARES, upper)
        self.assertTrue(np.all(plan <= np.maximum(upper, TODAY) + 1e-6))

    def test_moves_as_few_as_needed(self):
        # Room for exactly the 1,000 of cell 0 plus the rest: cell 3's own 100 residents need not move.
        plan = solve(TODAY, SHARES, np.array([0, 0, 0, 1800, 0.0]), tolerance=0.0)
        self.assertAlmostEqual(plan[3], 1800.0, places=3)
        moved = np.maximum(0, TODAY - plan).sum()
        self.assertAlmostEqual(moved, 1700.0, places=3)

    def test_no_room_keeps_today(self):
        plan = solve(TODAY, SHARES, TODAY.copy())
        np.testing.assert_allclose(plan, TODAY, atol=1e-6)


class RulesV2(unittest.TestCase):
    def test_built_m2_in_a_zone_does_not_rise(self):
        # Cell 0 is in the flood and the landslide zone, cell 1 only in the landslide zone and has room.
        # Moving 0 -> 1 lowers flood residents and keeps landslide residents, but cell 0 has 1 m2 per resident
        # and new homes bring the city average (20 m2): built m2 in the landslide zone would rise.
        today = np.array([100.0, 100.0])
        shares = {"flood": np.array([1.0, 0.0]), "slide": np.array([1.0, 1.0])}
        built = np.array([100.0, 3900.0])
        upper = np.array([100.0, 1000.0])
        residents_only = solve(today, shares, upper, tolerance=0.0)
        self.assertAlmostEqual(residents_only[0], 0.0, places=3)  # everyone leaves the flood cell
        plan = solve(today, shares, upper, tolerance=0.0, built=built)
        after = built_after(today, plan, built)
        self.assertLessEqual(shares["slide"] @ after, shares["slide"] @ built + 1e-6)
        self.assertAlmostEqual(plan[0], 100.0, places=3)  # so nobody may move

    def test_kept_cells_do_not_lose_residents(self):
        # Cell 0 is near rail and in the flood zone; the only room is far from rail.
        today = np.array([500.0, 0.0])
        shares = {"flood": np.array([1.0, 0.0])}
        upper = np.array([500.0, 1000.0])
        plan = solve(today, shares, upper, tolerance=0.0, keep={"rail": np.array([True, False])})
        self.assertAlmostEqual(plan[0], 500.0, places=3)
        plan = solve(today, shares, upper, tolerance=0.0)
        self.assertAlmostEqual(plan[0], 0.0, places=3)

    def test_short_moves_pick_the_nearer_room(self):
        # Cell 0 empties; cells 1 (1 km away) and 2 (10 km away) each have room for all of it.
        today = np.array([300.0, 0.0, 0.0])
        shares = {"flood": np.array([1.0, 0.0, 0.0])}
        upper = np.array([300.0, 300.0, 300.0])
        blocks = np.array([0, 1, 2])
        xy = np.array([[0.0, 0.0], [1.0, 0.0], [10.0, 0.0]])
        result = solve_full(today, shares, upper, tolerance=0.0, blocks=blocks, block_xy_km=xy)
        np.testing.assert_allclose(result["plan"], [0.0, 300.0, 0.0], atol=1e-6)
        self.assertAlmostEqual(result["mean_move_km"], 1.0, places=6)
        self.assertAlmostEqual(result["share_moved_within_3km"], 1.0, places=6)


class BuiltAfter(unittest.TestCase):
    def test_buildings_follow_residents(self):
        today = np.array([100.0, 0.0, 0.0])
        built = np.array([5000.0, 0.0, 800.0])  # the third cell is industry without residents
        plan = np.array([0.0, 100.0, 0.0])
        after = built_after(today, plan, built)
        self.assertAlmostEqual(after[0], 0.0)
        self.assertAlmostEqual(after[1], 5800.0)  # city average: 5,800 m2 / 100 residents
        self.assertAlmostEqual(after[2], 800.0)


class Table(unittest.TestCase):
    RESULT = {"cap_residents_per_ha": 150.0, "moved": 900.0, "union_low_today": 1000.0, "union_low_plan": 100.0,
              "near_rail_today": 400.0, "near_rail_plan": 500.0, "mean_move_km": 1.2,
              "hazards": {"flood_river": {"residents_today": 1000.0, "residents_plan": 100.0},
                          "wildfire": {"residents_today": 0.0, "residents_plan": 0.0}}}

    def test_prints_changes_against_today(self):
        row = table([self.RESULT]).splitlines()[-1]
        self.assertEqual(row, "| 150 | 900 | 100 (-90%) | 0 | 100 (-90%) | 500 (+25%) | 1.2 |")

    def test_city_without_rail_or_residents_in_any_zone(self):
        # #i59: no railway export for the city means 0 residents near rail today; nothing may divide by it.
        result = dict(self.RESULT, near_rail_today=0.0, near_rail_plan=0.0, union_low_today=0.0, union_low_plan=0.0,
                      mean_move_km=None)
        row = table([result]).splitlines()[-1]
        self.assertEqual(row, "| 150 | 900 | 100 (-90%) | 0 | 0 | 0 | |")


if __name__ == "__main__":
    unittest.main()
