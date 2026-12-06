"""Independent invariants for the PGA-proxy loss estimate; no toolkit downloads."""

import sys
import unittest
from pathlib import Path

import numpy as np
from rasterio.transform import from_origin

sys.path.insert(0, str(Path(__file__).resolve().parent / "hazards"))
import earthquake_loss as quake  # noqa: E402
import hazcommon as common  # noqa: E402


class FragilityTests(unittest.TestCase):
    def test_published_pga_median_is_half_probability(self):
        # W1 moderate-code moderate damage: FEMA Table5-29 median .43g.
        self.assertAlmostEqual(quake.fragility(np.array(.43), quake.MEDIANS["moderate_code"][0])[1], .5)
        # C1M high-code extensive: Table5-28 median .73g.
        self.assertAlmostEqual(quake.fragility(np.array(.73), quake.MEDIANS["high_code"][3])[2], .5)

    def test_exact_states_sum_and_increasing_demand_raises_loss(self):
        pga = np.linspace(0, 3, 80)
        typ = np.arange(80) % len(quake.TYPES)
        shares = np.zeros((80, 5))
        p = quake.damage_probabilities(pga, typ, shares)
        high = quake.damage_probabilities(pga * 1.5, typ, shares)
        self.assertTrue(np.all(p >= 0))
        np.testing.assert_allclose(p.sum(axis=-1), 1, atol=1e-14)
        self.assertTrue(np.all(high[:, 2:].sum(axis=-1) >= p[:, 2:].sum(axis=-1)))
        np.testing.assert_array_equal(p[0], [1, 0, 0, 0, 0])

    def test_hazus_liquefaction_formula_independent_hand_value(self):
        # Very-high at .3g saturates conditional probability1; map share.25.
        magnitude, depth = 7.2, 5
        km = 0.0027 * magnitude**3 - 0.0267 * magnitude**2 - .2055 * magnitude + 2.9188
        self.assertAlmostEqual(quake.liq_probability(np.array(.3))[-1], .25 / (km * (.022 * depth + .93)))
        np.testing.assert_array_equal(quake.liq_probability(np.array(0.0)), np.zeros(5))

    def test_liquefaction_can_only_worsen_and_unknown_class_does_not_invent_failure(self):
        pga = np.array([.3, .3])
        types = np.array([0, 0])
        shares = np.array([[0, 0, 0, 0, 1], [0, 0, 0, 0, 0]])
        probabilities = quake.damage_probabilities(pga, types, shares)
        self.assertGreater(probabilities[0, 3:].sum(), probabilities[1, 3:].sum())
        np.testing.assert_array_equal(quake.ground_failure_exceedance(np.array([.3]), np.zeros((1, 5))), np.zeros((1, 4)))

    def test_settlement_damage_uses_pgd_inches_and_hazus_split(self):
        ground = quake.ground_failure_exceedance(np.array([.4]), np.array([[0, 0, 0, 0, 1]]))
        self.assertAlmostEqual(ground[0, 3] / ground[0, 2], .2)
        self.assertGreater(ground[0, 2], 0)
        self.assertTrue(np.all(quake.ground_failure_exceedance(np.array([.4]), np.array([[0, 0, 0, 0, 1]]), 2) >= ground))

    def test_invalid_inputs_rejected(self):
        with self.assertRaises(ValueError):
            quake.fragility(np.array(-1), np.array([1, 2, 3, 4]))
        with self.assertRaises(ValueError):
            quake.ground_failure_exceedance(np.array([.4]), np.array([[1, 1, 0, 0, 0]]))


class InventoryAndMonteCarloTests(unittest.TestCase):
    def test_geometry_only_types_are_explicit_proxies(self):
        np.testing.assert_array_equal(quake.assumed_types(np.array([6, 6, 9, 15, 27, np.nan]),
                                                        np.array([100, 500, 100, 100, 100, 100])), [0, 1, 2, 3, 4, 0])

    def test_cell_assignment_excludes_outside_and_keeps_north_row(self):
        grid = common.Grid({"population": np.array([[10, np.nan], [20, 30]])}, from_origin(0, 2, 1, 1), [])
        cell, valid = quake.point_cells(grid, np.array([.5, .5, 1.5, 3]), np.array([1.5, .5, 1.5, .5]))
        np.testing.assert_array_equal(cell[:3], [0, 2, 1])
        np.testing.assert_array_equal(valid, [True, True, False, False])

    def test_virtual_resident_proxy_never_adds_a_building(self):
        transform = from_origin(0, 1, 1, 1)
        grid = common.Grid({"population": np.array([[10, 20.]])}, transform, [])
        plan = common.Grid({"population_plan": np.array([[5, 25.]]), "buildings_kept": np.array([[.5, 1.]])}, transform, [])
        buildings = {"lon": np.array([.5]), "lat": np.array([.5]), "height_m": np.array([6]), "footprint_m2": np.array([100.])}
        inventory = quake.group_inventory(grid, buildings, plan)
        self.assertEqual(inventory["counts"].sum(), 1)
        self.assertEqual(inventory["virtual_cells"], 1)
        self.assertAlmostEqual(inventory["residents_today"].sum(), 30)
        self.assertAlmostEqual(inventory["residents_plan"].sum(), 30)
        np.testing.assert_allclose(inventory["counts"] @ inventory["kept"], .5)

    def test_monte_carlo_matches_analytic_and_conserves_every_trial(self):
        inventory = {"counts": np.array([100, 40, 0]), "kept": np.array([.5, 1., 1.]),
                     "residents_today": np.array([50., 80., 10.]), "residents_plan": np.array([30., 90., 20.])}
        probs = np.array([[.2, .3, .2, .2, .1], [.5, .2, .1, .1, .1], [.2, .2, .3, .2, .1]])
        distributions, expectation, check = quake.mc_damage(probs, inventory, 2000, 12)
        for side in ("today", "plan"):
            self.assertAlmostEqual(sum(expectation[side]["residents"].values()), 140)
            self.assertLess(check[f"{side}_residents_max_total_error"], 1e-10)
            self.assertLess(check[f"{side}_buildings_max_total_error"], 1e-10)
            self.assertLess(check[f"{side}_buildings_max_mc_mean_error_se"], 4)
            for state in quake.STATES:
                row = distributions[side]["residents"][state]
                self.assertLessEqual(row["p05"], row["p50"])
                self.assertLessEqual(row["p50"], row["p95"])
        # Same random draw + unchanged input is exactly repeatable.
        _, _, repeated = quake.mc_damage(probs, inventory, 2000, 12)
        np.testing.assert_array_equal(check["values"]["today"]["residents"], repeated["values"]["today"]["residents"])


if __name__ == "__main__":
    unittest.main()
