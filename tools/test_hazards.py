"""Tests of the pure parts of tools/hazards/ (#i26, #i24): no data files, no simulator needed."""

import importlib.util
import sys
import unittest
from pathlib import Path

import numpy as np
from rasterio.transform import from_origin

sys.path.insert(0, str(Path(__file__).resolve().parent / "hazards"))
import coast_flood  # noqa: E402
import hazcommon as common  # noqa: E402
import evacuation  # noqa: E402
import grid_design  # noqa: E402
import grid_outage  # noqa: E402
import microgrid  # noqa: E402
import river_flood  # noqa: E402

HAS_NETWORKX = importlib.util.find_spec("networkx") is not None


class RiverFlood(unittest.TestCase):
    def test_permanent_water_is_not_flood(self):
        depth = np.array([[1.0, 2.0, np.nan], [0.0, 0.4, 3.0]])
        permanent = np.array([[True, False, False], [False, False, False]])
        wet = river_flood.wet_depth(depth, permanent)
        np.testing.assert_array_equal(wet, [[0.0, 2.0, 0.0], [0.0, 0.4, 3.0]])

    def test_step_numbers_sum_residents_by_depth_class(self):
        depth = np.array([[0.0, 0.4, 1.0, 2.0]])
        residents = np.array([[100.0, 10.0, 20.0, 30.0]])
        numbers = river_flood.step_numbers(depth, residents, np.full(depth.shape, 0.5))
        self.assertEqual(numbers["residents_in_water"], 60)
        self.assertEqual([c["residents"] for c in numbers["by_depth"]], [10, 20, 30])
        self.assertEqual(numbers["wet_km2"], 1.5)


class CoastFlood(unittest.TestCase):
    def setUp(self):
        # Sea on the left, a 1 m plain, a 5 m ridge, and a low hollow behind the ridge.
        self.elevation = np.array([[0.0, 1.0, 5.0, 1.0]] * 3)
        self.water = np.zeros((3, 4), dtype=bool)
        self.water[:, 0] = True

    def test_low_ground_behind_a_ridge_stays_dry(self):
        sea = coast_flood.sea_mask(self.elevation, self.water)
        depth = coast_flood.bathtub(self.elevation, sea, 2.0)
        np.testing.assert_array_equal(depth[0], [0.0, 1.0, 0.0, 0.0])

    def test_water_over_the_ridge_reaches_the_hollow(self):
        sea = coast_flood.sea_mask(self.elevation, self.water)
        depth = coast_flood.bathtub(self.elevation, sea, 6.0)
        np.testing.assert_array_equal(depth[0], [0.0, 5.0, 1.0, 5.0])

    def test_a_lake_above_sea_level_is_not_the_sea(self):
        elevation = np.array([[0.0, 3.0, 6.0, 6.0]])
        water = np.array([[True, False, True, True]])
        np.testing.assert_array_equal(coast_flood.sea_mask(elevation, water), [[True, False, False, False]])


class Common(unittest.TestCase):
    def test_ring_area_of_a_100_m_square(self):
        d_lat, d_lon = 100 / 110_570.0, 100 / (111_320.0 * np.cos(np.radians(47.6)))
        ring = np.array([[-122.3, 47.6], [-122.3 + d_lon, 47.6], [-122.3 + d_lon, 47.6 + d_lat], [-122.3, 47.6 + d_lat], [-122.3, 47.6]])
        self.assertAlmostEqual(common.ring_area_m2(ring), 10_000, delta=20)

    def test_grid_sample_outside_is_nan(self):
        grid = common.Grid({"x": np.array([[1.0, 2.0], [3.0, 4.0]])}, from_origin(10.0, 50.0, 0.1, 0.1), [])
        values = grid.sample("x", np.array([10.05, 10.15, 11.0]), np.array([49.95, 49.85, 49.95]))
        self.assertEqual(values[0], 1.0)
        self.assertEqual(values[1], 4.0)
        self.assertTrue(np.isnan(values[2]))

    def test_plan_scales_where_people_live_and_spreads_newcomers(self):
        transform_c, transform_f = from_origin(0.0, 1.0, 1.0, 1.0), from_origin(0.0, 1.0, 0.5, 0.5)
        plan = common.Grid({"population_today": np.array([[8.0, 0.0]]), "population_plan": np.array([[4.0, 12.0]])}, transform_c, [])
        fine_people = np.array([[6.0, 2.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0]])
        fine = common.Grid({"population": fine_people}, transform_f, [])
        after = common.plan_on_fine(plan, fine, fine_people)
        np.testing.assert_allclose(after, [[3.0, 1.0, 3.0, 3.0], [0.0, 0.0, 3.0, 3.0]])
        self.assertAlmostEqual(after.sum(), 16.0)

    def test_buildings_kept_reads_the_band_and_keeps_buildings_outside_the_grid(self):
        from rasterio.transform import from_origin
        plan = common.Grid({"buildings_kept": np.array([[0.25, np.nan]])}, from_origin(0, 1, 1, 1), [])
        kept = common.buildings_kept(plan, np.array([0.5, 1.5, 9.0]), np.array([0.5, 0.5, 0.5]))
        np.testing.assert_allclose(kept, [0.25, 1.0, 1.0])
        self.assertIsNone(common.buildings_kept(common.Grid({"population_plan": np.zeros((1, 1))}, from_origin(0, 1, 1, 1), []),
                                                np.array([0.5]), np.array([0.5])))

    def test_compare_change_gives_difference_and_share(self):
        import compare
        self.assertEqual(compare.change(9303, 8), "-9,295 (-99.9%)")
        self.assertEqual(compare.change(0, 0), "0")
        self.assertEqual(compare.change(62.6, None), "nobody left to evacuate")



class FloodWave(unittest.TestCase):
    def test_the_front_is_faster_along_the_channel_and_stops_at_dry_ground(self):
        import flood_wave
        passable = np.array([[True, True, True, False, True]])
        channel = np.array([[True, True, False, False, False]])
        seeds = np.array([[True, False, False, False, False]])
        t = flood_wave.arrival_seconds(passable, channel, seeds, (20.0, 20.0))
        self.assertAlmostEqual(t[0, 1], 20 / flood_wave.CHANNEL_M_S)
        self.assertAlmostEqual(t[0, 2] - t[0, 1], 10 / flood_wave.CHANNEL_M_S + 10 / flood_wave.GROUND_M_S)
        self.assertTrue(np.isinf(t[0, 3]) and np.isinf(t[0, 4]))
        filled = flood_wave.fill_unreached(t, np.array([[False, False, True, False, True]]), (20.0, 20.0))
        self.assertAlmostEqual(filled[0, 4], t[0, 2] + 40 / flood_wave.GROUND_M_S)
        self.assertTrue(np.isinf(filled[0, 3]))

    def test_depth_is_zero_before_the_front_rises_and_ends_on_the_final_map(self):
        import flood_wave
        final = np.array([[6.0, 1.0, 0.0]])
        arrival = np.array([[0.0, 3600.0, np.inf]])
        rise_s = flood_wave.RISE_HOURS * 3600
        np.testing.assert_allclose(flood_wave.depth_at(final, arrival, 0.0), [[0.0, 0.0, 0.0]])
        early = flood_wave.depth_at(final, arrival, 3600.0 + 1.0)
        self.assertGreater(early[0, 0], 6.0 - flood_wave.DRAWDOWN_M)   # deep ground is wet at once
        self.assertEqual(early[0, 1], 0.0)                              # the shallow fringe waits
        np.testing.assert_allclose(flood_wave.depth_at(final, arrival, 3600.0 + rise_s), [[6.0, 1.0, 0.0]])
        later = flood_wave.depth_at(final, arrival, 3600.0 + rise_s / 2)
        self.assertTrue((later >= early).all() and (later <= final).all())


class Evacuation(unittest.TestCase):
    def test_far_apart_starts_at_the_centre_then_spreads(self):
        points = np.array([[0.0, 0.0], [1.0, 0.0], [10.0, 0.0], [10.0, 10.0]])
        self.assertEqual(evacuation.far_apart(points, np.array([0.9, 0.0]), 3), [1, 3, 2])

    def test_densest_box_holds_the_peak(self):
        grid = common.Grid({"x": np.zeros((200, 200))}, from_origin(-122.4, 47.7, 0.0002, 0.0002), [])
        weight = np.zeros((200, 200))
        weight[150, 40] = 5.0
        west, south, east, north = evacuation.densest_box(weight, grid, 0.5)
        lon, lat = grid.transform * (40.5, 150.5)
        self.assertTrue(west < lon < east and south < lat < north)


class Microgrid(unittest.TestCase):
    def test_profiles_keep_the_daily_energy(self):
        load, solar = microgrid.hourly_profiles(10.0, 50.0, 3.0, 24, 18)
        self.assertAlmostEqual(load.sum(), 240.0, places=6)
        self.assertAlmostEqual(solar.sum(), 150.0, places=6)  # 50 MWp x 3 kWh per kWp a day
        self.assertAlmostEqual(solar[0], 0.0)  # the cut starts at 18:00, after sunset in the half-sine shape


class GridOutage(unittest.TestCase):
    def test_densify_adds_points_no_further_apart_than_the_step(self):
        line = grid_outage.densify(np.array([[0.0, 0.0], [120.0, 0.0]]), 50.0)
        self.assertEqual(len(line), 4)
        self.assertLessEqual(np.diff(line[:, 0]).max(), 50.0)

    @unittest.skipUnless(HAS_NETWORKX, "networkx is installed only for the simulation runs")
    def test_a_substation_behind_a_lost_one_goes_dark(self):
        # source line -- A -- line -- B ; C stands alone
        subs = np.array([[1000.0, 0.0], [3000.0, 0.0], [9000.0, 9000.0]])
        lines = [np.array([[-5000.0, 0.0], [1000.0, 0.0]]), np.array([[1000.0, -1000.0], [1000.0, 250.0], [3000.0, 250.0]])]
        graph = grid_outage.build_graph(subs, lines, snap_m=300.0)
        sources = {("line", 0)}
        self.assertEqual(grid_outage.dark_substations(graph, sources, 3), [2])
        self.assertEqual(grid_outage.dark_substations(graph, sources, 3, removed=(0,)), [0, 1, 2])


class GridDesign(unittest.TestCase):
    served = np.array([50.0, 0.0, 30.0, 20.0])

    def test_microgrids_go_to_the_largest_districts_first_and_skip_empty_ones(self):
        self.assertEqual(grid_design.microgrid_order(self.served), [0, 2, 3])

    def test_a_dark_district_with_a_microgrid_is_on_critical_supply_not_dark(self):
        today = grid_design.states({0, 2}, set(), self.served)
        design = grid_design.states({0, 2}, {0}, self.served)
        self.assertEqual((today["residents_dark"], today["residents_on_critical_supply_only"]), (80, 0))
        self.assertEqual((design["residents_dark"], design["residents_on_critical_supply_only"]), (30, 50))
        self.assertEqual((design["dark_index"], design["critical_only_index"]), ([2], [0]))

    def test_the_attacker_picks_the_worst_loss_left(self):
        singles = {(0,): {0}, (2,): {2}, (3,): {3}}
        self.assertEqual(grid_design.worst(singles, set(), self.served), ((0,), 50.0))
        self.assertEqual(grid_design.worst(singles, {0}, self.served), ((2,), 30.0))


if __name__ == "__main__":
    unittest.main()
