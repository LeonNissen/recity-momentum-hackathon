"""Accounting and adversarial boundaries, not a test of literature transfer assumptions."""

import copy
import json
import tempfile
import unittest
from pathlib import Path

try:
    from . import lifecycle_carbon as lc
except ImportError:
    import lifecycle_carbon as lc


class LifecycleCarbonTest(unittest.TestCase):
    def setUp(self):
        self.factors = json.loads((lc.ROOT / lc.FACTORS).read_text())
        self.inputs = {
            "new_floor_m2": [1000.0, 2000.0], "freed_footprint_m2": 200.0,
            "receiving_existing_residential_floor_m2": 100.0, "biomass_stock_loss_upper_tc": 12.0,
            "dry_roof_potential_gwh_year": 1.0, "dry_roof_potential_mwp": 1.0,
            "today_all_roof_reference_gwh_year": 2.0,
        }

    def test_energy_units_and_degradation(self):
        self.assertEqual(lc.avoided_t(1, 1, 1, 0, 0.007), 1000)
        self.assertAlmostEqual(lc.avoided_t(1, 0.5, 0.1, 10, 0.007), 46.5)

    def test_pv_cost_uses_reference_lifetime_yield_not_seattle_output(self):
        debt = lc.pv_debt_t(1.0, 1.0, 35.8, self.factors)
        self.assertAlmostEqual(debt, 976 * 30 * 35.8 / 1000)
        self.assertAlmostEqual(lc.pv_debt_t(1.0, 0.5, 35.8, self.factors), debt / 2)

    def test_zero_grid_and_zero_deployment_never_repay(self):
        self.assertIsNone(lc.payback(1, 1000, 1, 0, self.factors))
        self.assertIsNone(lc.payback(1, 1000, 0, 0.437, self.factors))

    def test_payback_full_year_boundary_and_panel_lifetime(self):
        self.assertEqual(lc.payback(1000, 1, 1, 1, self.factors), 2030)
        self.assertEqual(lc.payback(1001, 1, 1, 1, self.factors), 2031)
        self.assertIsNone(lc.payback(30000, 1, 1, 1, self.factors))

    def test_demolition_is_floor_not_footprint_and_biomass_molecular_mass(self):
        result = lc.estimate(self.inputs, self.factors)
        self.assertEqual(result["demolition_floor_m2"], [300, 700])
        self.assertEqual(result["demolition_tco2e"], [5.25, 36.75])
        self.assertEqual(result["biomass_release_tco2"], [0, 44])

    def test_life_cycle_factor_replaces_upfront_not_added_to_it(self):
        result = lc.estimate(self.inputs, self.factors)
        self.assertEqual(result["construction"]["a_c.concrete"]["construction_tco2e"], [307, 1236])
        self.assertEqual(result["construction"]["a1_a5.concrete"]["construction_tco2e"], [226, 562.8])

    def test_negative_results_are_preserved_and_none_is_not_a_fake_year(self):
        result = lc.estimate(self.inputs, self.factors)
        for row in result["solar"]["zero_carbon_supply"]["payback"].values():
            self.assertIsNone(row["earliest_year"])
            self.assertIsNone(row["latest_year_if_all_corners_repay"])
            self.assertEqual(row["corners_without_payback"], row["corners"])
            self.assertGreater(row["remaining_debt_after_pv_life_tco2e"][0], 0)
        pb = result["solar"]["unspecified_supply_sensitivity"]["payback"]["a1_a5.mass_timber"]
        self.assertLess(pb["remaining_debt_after_pv_life_tco2e"][0], 0)

    def test_more_solar_cannot_create_negative_pv_cost(self):
        result = lc.estimate(self.inputs, self.factors)
        self.assertGreater(result["pv_lifecycle_debt_tco2e"][0], 0)
        high = copy.deepcopy(self.inputs)
        high["dry_roof_potential_gwh_year"] *= 2
        brighter = lc.estimate(high, self.factors)
        for name, row in result["solar"]["unspecified_supply_sensitivity"]["payback"].items():
            self.assertLessEqual(brighter["solar"]["unspecified_supply_sensitivity"]["payback"][name]["earliest_year"], row["earliest_year"])

    def test_todays_potential_is_not_credited_to_plan_payback(self):
        result = lc.estimate(self.inputs, self.factors)
        larger = copy.deepcopy(self.inputs)
        larger["today_all_roof_reference_gwh_year"] *= 10
        changed = lc.estimate(larger, self.factors)
        self.assertEqual(result["solar"], changed["solar"])
        self.assertNotEqual(result["today_roof_reference_gross_avoided_tco2e_year"],
                            changed["today_roof_reference_gross_avoided_tco2e_year"])

    def fixture(self, root):
        (root / "data/styles").mkdir(parents=True)
        (root / "data/landcarbon").mkdir(parents=True)
        (root / "data/energy").mkdir(parents=True)
        style = {"receiving_cells": 1, "receiving_ha": 1, "max_floors": 8,
                 "freed_built_ha": 2, "floor_m2_per_person": 50}
        card = {"design": "compact_sponge", "style": style, "moved": 20,
                "power": {"rooftop_gwh_outside_flood_zones": 1, "rooftop_mwp_outside_flood_zones": 1}}
        raw = {"designs": [card], "shared": {"residential_share": 0.5},
               "styles": {"compact_sponge": {"site_coverage": 0.5}}}
        geo = {"features": [{"properties": {"kind": "new homes", "residents": 40,
                                           "residents_today": 20, "floors": 1}}]}
        land = {"styles": {"compact_sponge": {"new_homes": {"built_on_ha": 1},
                                              "emptied": {"freed_built_ha": 2},
                                              "biomass": {"lost_upper_bound_mgc": 0}}}}
        energy = {"numbers": {"rooftop_gwh": {"value": 2}, "rooftop_mwp": {"value": 2}}}
        for p, obj in (("data/styles/seattle.json", raw), ("data/energy/seattle.json", energy),
                       ("data/styles/seattle-compact_sponge.geojson", geo),
                       ("data/landcarbon/seattle.json", land)):
            (root / p).write_text(json.dumps(obj))
        return land

    def test_receiving_floor_counts_incumbents_and_reads_current_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.fixture(root)
            result = lc.read_inputs(root, "seattle", "compact_sponge")
            self.assertEqual(result["new_floor_m2"], [2000, 20000])
            self.assertEqual(result["receiving_existing_residential_floor_m2"], 1000)
            self.assertEqual(len(result["input_sha256"]), 4)

    def test_mixed_plan_outputs_fail_instead_of_silently_using_old_biomass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            land = self.fixture(root)
            land["styles"]["compact_sponge"]["new_homes"]["built_on_ha"] = 2
            (root / "data/landcarbon/seattle.json").write_text(json.dumps(land))
            with self.assertRaisesRegex(ValueError, "different plans"):
                lc.read_inputs(root, "seattle", "compact_sponge")


if __name__ == "__main__":
    unittest.main()
