"""Behaviour checks for the wildfire CA: sourced equations, boundaries, fuel and coupled treatments."""

import sys
import unittest
from pathlib import Path

import numpy as np
from rasterio.transform import from_origin

sys.path.insert(0, str(Path(__file__).resolve().parent / "hazards"))
import hazcommon as common  # noqa: E402
import wildfire_spread as fire  # noqa: E402


class WildfireSpread(unittest.TestCase):
    def test_published_reference_probability_and_bounded_extremes(self):
        reference = fire.spread_probability(np.array([0.0]), np.array([0.0]), np.array([0.0]), 1.0, 0.0)
        self.assertAlmostEqual(reference[0], 0.58)
        probability = fire.spread_probability(np.array([0.4, -1.0]), np.array([0.3, 0.3]),
                                              np.array([1.0, 1.0]), 1, 50)
        np.testing.assert_array_equal(probability, [1.0, 0.0])

    def test_east_wind_prefers_west_and_uphill_probability_increases(self):
        z = np.zeros((3, 3))
        fields = fire.transition_fields(z, z, z, (100, 100), wind_m_s=20, wind_from_deg=90)
        west, east = fire.MOORE.index((0, -1)), fire.MOORE.index((0, 1))
        self.assertGreater(fields[west, 1, 1], fields[east, 1, 1])
        uphill = fire.spread_probability(z, z, np.full(z.shape, 0.1), 0, 0)
        downhill = fire.spread_probability(z, z, np.full(z.shape, -0.1), 0, 0)
        self.assertTrue((uphill > downhill).all())

    def test_edges_do_not_wrap_and_a_cell_burns_once(self):
        fuel = np.ones((1, 4), dtype=bool)
        ignition = np.array([[True, False, False, False]])
        probability = np.zeros((8, 1, 4))
        probability[fire.MOORE.index((0, -1))] = 1
        state = fire.run_ca(fuel, ignition, probability, 3)
        np.testing.assert_array_equal(state[-1], [[3, 1, 1, 1]])
        np.testing.assert_array_equal(state[:, 0, 0], [2, 3, 3, 3])

    def test_full_probability_spreads_one_cell_per_step_and_water_stops_it(self):
        fuel = np.array([[True, True, False, True]])
        ignition = np.array([[True, False, False, False]])
        state = fire.run_ca(fuel, ignition, np.ones((8, 1, 4)), 4)
        np.testing.assert_array_equal(state[1], [[3, 2, 0, 1]])
        np.testing.assert_array_equal(state[-1], [[3, 3, 0, 1]])

    def test_treatment_coupling_preserves_subset_despite_arrival_changes(self):
        fuel = np.ones((17, 17), dtype=bool)
        ignition = np.zeros_like(fuel)
        ignition[8, 8] = True
        p = np.full((8, 17, 17), .62)
        reduced = p.copy()
        reduced[:, :, 10] *= .2
        control = fire.run_ca(fuel, ignition, p, 20, 73)
        treated = fire.run_ca(fuel, ignition, reduced, 20, 73)
        self.assertFalse(np.any((treated >= 2) & (control < 2)))
        self.assertGreater((control[-1] >= 2).sum(), (treated[-1] >= 2).sum())
        self.assertTrue((np.diff((control >= 2).astype(int), axis=0) >= 0).all())

    def test_seed_selection_prioritises_wui_share_over_canopy(self):
        fuel = np.ones((1, 4), dtype=bool)
        wui = np.array([[.5, 1., .8, 1.]])
        canopy = np.array([[50., 10., 40., 20.]])
        _, cells = fire.ignition_cells(fuel, wui, canopy, (100, 100), count=1)
        self.assertEqual(cells, [(0, 3)])

    def test_no_fuel_ignition_is_rejected(self):
        with self.assertRaises(ValueError):
            fire.run_ca(np.zeros((1, 1), bool), np.ones((1, 1), bool), np.zeros((8, 1, 1)), 1)

    def test_canopy_density_is_an_explicit_fuel_mapping(self):
        t = from_origin(0, 1, 1, 1)
        land = common.Grid({"land_cover:tree cover": np.array([[.8, .8, .0]]),
                            "land_cover:shrubland": np.zeros((1, 3)), "land_cover:grassland": np.zeros((1, 3)),
                            "land_cover:cropland": np.zeros((1, 3)), "land_cover:water": np.array([[0, 0, 1.]])}, t, [])
        hazard = common.Grid({"population": np.ones((1, 3))}, t, [])
        fuel, _, pden, _ = fire.fuel_parameters(land, np.array([[5., 15., 0.]]), hazard)
        np.testing.assert_array_equal(fuel, [[True, True, False]])
        np.testing.assert_array_equal(pden, [[0., .3, -.3]])

    def test_building_centres_outside_do_not_enter_an_edge_cell(self):
        grid = common.Grid({"population": np.zeros((1, 2))}, from_origin(0, 1, 1, 1), [])
        buildings = {"lon": np.array([.5, 1.5, 2., -.1]), "lat": np.full(4, .5)}
        counts = fire.building_counts(grid, buildings, np.array([1., .25, 10., 10.]))
        np.testing.assert_array_equal(counts, [[1., .25]])

    def test_only_emptied_firebreak_measure_cells_are_treated(self):
        t = from_origin(0, 1, 1, 1)
        hazard = {"built_surface": np.ones((1, 3)), "wildfire:in_zone": np.full((1, 3), .8),
                  "landslide:in_zone": np.array([[0., 1., 0.]]), "flood_coast": np.zeros((1, 3))}
        grid = common.Grid(hazard, t, [])
        land = common.Grid({"slope": np.zeros((1, 3))}, t, [])
        plan = common.Grid({"buildings_kept": np.array([[0., 0., .9]])}, t, [])
        shared = {"measures": {"order": ["landslide", "wildfire", "flood_coast"], "min_share": .5,
                                "by_hazard": {"landslide": {"measure": "root forest with terraces"},
                                              "wildfire": {"measure": "firebreak orchard and meadow"},
                                              "flood_coast": {"measure": "tidal marsh"},
                                              "liquefaction_at_the_water": {"measure": "salt marsh"}}}}
        np.testing.assert_array_equal(fire.firebreak_cells(grid, land, plan, shared), [[True, False, False]])

    def test_planting_covers_freed_footprint_only_not_entire_emptied_cell(self):
        t = from_origin(0, 1, 1, 1)
        grid = common.Grid({"built_surface": np.array([[1000., 4000.]])}, t, [])
        plan = common.Grid({"buildings_kept": np.array([[0., .5]])}, t, [])
        fraction = fire.firebreak_fraction(grid, plan, np.ones((1, 2), bool), np.full((1, 2), .01))
        np.testing.assert_allclose(fraction, [[.1, .2]])
        np.testing.assert_allclose(1 - .8 * fraction, [[.92, .84]])


if __name__ == "__main__":
    unittest.main()
