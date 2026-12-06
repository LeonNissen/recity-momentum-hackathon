"""Accounting checks for relocation proof; synthetic cases do not depend on a frozen Seattle plan."""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

import relocation_proof as proof


class RelocationProofTests(unittest.TestCase):
    def test_resident_weighted_quantiles_include_zero_and_fractional_long_move(self):
        stats = proof.weighted_stats([0, 2, 20], [80, 19.9, .1])
        self.assertEqual(stats["median"], 0)
        self.assertEqual(stats["p90"], 2)
        self.assertEqual(stats["max"], 20)
        self.assertAlmostEqual(stats["mean"], .418)
        self.assertEqual(stats, proof.weighted_stats([20, 0, 2], [1, 800, 199]))

    def test_empty_and_invalid_distribution(self):
        self.assertIsNone(proof.weighted_stats([0], [0])["median"])
        with self.assertRaises(ValueError):
            proof.weighted_stats([2], [-1])
        with self.assertRaises(ValueError):
            proof.weighted_stats([np.nan], [1])

    def test_floor_budget_includes_incumbents_and_exposes_cell_shortage(self):
        # One hectare, 10% reserve, 50% residential plots, 50% footprint, 8 floors.
        budget = proof.receiving_budget(np.array([100., 0.]), np.array([300., 100.]),
            np.ones(2), np.ones(2), {"green_reserve": .1, "site_coverage": .5, "max_floors": 8},
            {"residential_share": .5}, 62.4)
        np.testing.assert_allclose(budget["arrivals"], [200, 100])
        np.testing.assert_allclose(budget["floor_area_needed_m2"], [18720, 6240])
        np.testing.assert_allclose(budget["eight_storey_capacity_m2"], [18000, 18000])
        self.assertEqual(budget["floor_area_spare_m2"][0], -720)
        # Aggregate surplus cannot hide the first cell's shortage.
        self.assertGreater(budget["floor_area_spare_m2"].sum(), 0)
        np.testing.assert_allclose(budget["buildable_ha"], budget["reserve_ha"] +
            budget["residential_plot_ha"] + budget["streets_schools_services_ha_assumed"])
        np.testing.assert_allclose(budget["residential_plot_ha"], budget["residential_open_ha"] +
            budget["building_footprint_m2"] / 10000)

    def test_retained_building_or_residents_block_full_conversion(self):
        for residents, footprint in ((2, 0), (0, 10)):
            use, classification, blockers = proof.classify("wetland", "tidal marsh", False,
                                                          residents, footprint, [], [])
            self.assertEqual(use, "wetland")
            self.assertIn("infeasible", classification)
            self.assertIn("hydrology", blockers)

    def test_historic_and_cleanup_are_separate_from_proposed_use(self):
        use, classification, blockers = proof.classify("park", "root forest", True, 0, 100, ["Duwamish"], [{}])
        self.assertEqual(use, "park")
        self.assertEqual(classification, "historic retained")
        self.assertIn("industrial center", blockers)
        self.assertIn("point", blockers)

    def test_changed_saved_plan_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "plan.json"
            original = {"features": [{"properties": {"residents": 10}}]}
            path.write_text(json.dumps(original))
            proof.validate_saved(original, path)
            with self.assertRaisesRegex(ValueError, "saved style differs"):
                proof.validate_saved({"features": []}, path)

    def test_wetland_flood_overlap_is_bounded_not_added(self):
        stats = proof.wetland_stats([
            {"built_m2_freed": 100, "elevation_m": 2, "flood_coast_share": .8, "flood_river_share": .7},
            {"built_m2_freed": 300, "elevation_m": 20, "flood_coast_share": 0, "flood_river_share": 0}])
        self.assertAlmostEqual(stats["flood_union_share_lower"], .2)
        self.assertAlmostEqual(stats["flood_union_share_upper"], .25)
        self.assertEqual(stats["elevation_m_freed_footprint_weighted"]["median"], 20)


if __name__ == "__main__":
    unittest.main()
