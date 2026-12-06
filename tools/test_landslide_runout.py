"""Conservation and force-law checks for the own runout solver, not event validation."""
import sys
import unittest
import json
import hashlib
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent / "hazards"))
import landslide_runout as runout  # noqa: E402
import hazcommon as common  # noqa: E402
from rasterio.transform import from_origin  # noqa: E402


class RunoutCounts(unittest.TestCase):
    def test_cumulative_counts_preserve_fractional_retained_buildings(self):
        box = common.Grid({"elevation": np.zeros((2, 2))}, from_origin(-123, 48, .001, .001), [])
        state = {"thickness_m": np.array([[[1., 0.], [0., 0.]], [[0., 0.], [0., 1.]]]),
                 "reached": np.array([[[1, 0], [0, 0]], [[1, 0], [0, 1]]], bool),
                 "velocity_east_m_s": np.zeros((2, 2, 2)), "velocity_north_m_s": np.zeros((2, 2, 2)),
                 "peak_pressure_kpa": np.zeros((2, 2, 2))}
        people = np.array([[10., 20.], [30., 40.]])
        after = np.array([[0., 50.], [0., 2.]])
        buildings = {"lon": np.array([-122.9995, -122.9985]), "lat": np.array([47.9995, 47.9985])}
        frames = runout.frame_numbers(box, state, people, after, buildings, np.array([.2, .5]), np.array([0., 2.]), ["a.png", "b.png"])
        self.assertEqual([f["residents_reached_today"] for f in frames], [10, 50])
        self.assertEqual([f["residents_reached_plan"] for f in frames], [0, 2])
        self.assertEqual(frames[1]["residents_in_flow_today"], 40)
        self.assertEqual(frames[1]["buildings_reached_today"], 2)
        self.assertAlmostEqual(frames[1]["buildings_reached_plan"], .7)

    def test_committed_state_contract_and_serialized_mass(self):
        folder = Path(__file__).resolve().parents[1] / "data/hazards/seattle"
        manifest = json.loads((folder / "landslide_runout.json").read_text())
        configured = common.city_config("seattle")["plan"]
        refresh = "Run uv run python tools/hazards/landslide_runout.py --city seattle --log after changing the shown plan"
        self.assertEqual(manifest["inputs"]["plan"], configured, refresh)
        self.assertEqual(manifest["inputs"]["plan_sha256"], hashlib.sha256((common.ROOT / configured).read_bytes()).hexdigest(), refresh)
        self.assertEqual(len(manifest["sites"]), 3)
        self.assertIn("own", manifest["kind"])
        for site in manifest["sites"]:
            self.assertEqual(set(site["variants"]), {"low", "central", "high"})
            for variant in site["variants"].values():
                with np.load(folder / variant["state_stack"]["file"]) as stack:
                    h = stack["thickness_m"]
                    self.assertEqual(h.shape[0], len(variant["frames"]))
                    self.assertGreaterEqual(float(h.min()), 0)
                    np.testing.assert_allclose(stack["bed_m"] + h[0], stack["elevation_m"], atol=2e-5)
                    np.testing.assert_array_equal(stack["deposit_m"] + stack["still_moving_m"], h[-1])
                    np.testing.assert_array_equal(stack["bounds"], site["bounds"])
                    self.assertEqual(stack["easting_m"].shape, h.shape[1:])
                    self.assertEqual(stack["northing_m"].shape, h.shape[1:])
                    volumes = h.sum(axis=(1, 2), dtype="float64") * np.prod(site["grid"]["cell_m"])
                    np.testing.assert_allclose(volumes, variant["check"]["initial_volume_m3"], rtol=1e-6)
                    self.assertTrue(np.all(np.diff(stack["reached"].astype(int), axis=0) >= 0))
                for frame in variant["frames"]:
                    self.assertTrue((folder / frame["overlay"]).is_file())
                    self.assertGreaterEqual(frame["residents_reached_plan"], 0)
import landslide_validation as validation  # noqa: E402


class RunoutPhysics(unittest.TestCase):
    def test_transport_conserves_mass_and_momentum(self):
        rng = np.random.default_rng(137)
        h = rng.uniform(0.1, 3, (12, 15))
        state = np.array([h, h * rng.uniform(-2, 2, h.shape), h * rng.uniform(-2, 2, h.shape)])
        result = runout.advect(state, 0.01, (10, 8))
        np.testing.assert_allclose(result.sum(axis=(1, 2)), state.sum(axis=(1, 2)), atol=1e-12)
        self.assertGreater(result[0].min(), 0)

    def test_subcritical_incline_does_not_creep_or_reverse(self):
        bed = np.tile(-0.1 * np.arange(8) * 10, (8, 1))
        release = np.full((8, 8), 2.0)
        result = runout.solve(bed + release, release, (10, 10), 0.2, 200, np.array([0., 1., 5.]))
        np.testing.assert_array_equal(result["thickness_m"][0], result["thickness_m"][-1])
        np.testing.assert_array_equal(result["velocity_east_m_s"], 0)

    def test_friction_stops_without_reversal(self):
        h = np.ones((5, 5))
        state = np.array([h, h * 0.1, np.zeros_like(h)])
        result = runout.force(state, h * 0, 1, (10, 10), 0.2, 200)
        np.testing.assert_array_equal(result[1:], 0)

    def test_uniform_incline_terminal_speed_against_analytic_voellmy(self):
        slope, mu, xi, depth = 0.5, 0.2, 200., 2.
        bed = np.tile(-slope * np.arange(5) * 10, (5, 1))
        h = np.full(bed.shape, depth)
        state = np.array([h, np.zeros_like(h), np.zeros_like(h)])
        for _ in range(20000):
            state = runout.force(state, bed, .005, (10, 10), mu, xi)
        expected = np.sqrt(xi * depth * (slope - mu) / np.sqrt(1 + slope**2))
        np.testing.assert_allclose(state[1] / h, expected, rtol=0.002)

    def test_release_on_slope_moves_downhill_and_keeps_volume(self):
        bed = np.tile(-.6 * np.arange(41) * 5, (31, 1))
        release = np.zeros_like(bed)
        release[12:19, 10:17] = 2
        result = runout.solve(bed + release, release, (5, 5), .2, 200, np.array([0., 5., 15.]))
        self.assertLess(result["check"]["relative_mass_error"], 1e-12)
        self.assertGreaterEqual(result["thickness_m"].min(), 0)
        self.assertGreater(result["velocity_east_m_s"].max(), 1)
        x = np.arange(41)[None, :]
        self.assertGreater(np.sum(result["thickness_m"][-1] * x), np.sum(release * x))
        self.assertTrue(np.all(np.diff(result["reached"].astype(int), axis=0) >= 0))

    def test_incline_transient_converges_at_first_order_to_analytic_speed(self):
        errors = [check["absolute_error_m_s"] for check in validation.incline_transient()]
        self.assertLess(errors[1], .01)
        self.assertGreater(errors[0] / errors[1], 1.95)
        self.assertLess(errors[0] / errors[1], 2.05)

    def test_synthetic_spatial_refinement_conserves_volume_and_stabilises_center_of_mass(self):
        coarse, middle, fine = validation.resolution_study()
        for result in (coarse, middle, fine):
            self.assertEqual(result["initial_volume_m3"], 9600)
            self.assertLess(result["relative_mass_error"], 1e-12)
            self.assertFalse(result["boundary_reached"])
        coarse_change = abs(coarse["center_of_mass_x_m"] - middle["center_of_mass_x_m"])
        fine_change = abs(middle["center_of_mass_x_m"] - fine["center_of_mass_x_m"])
        self.assertLess(fine_change, 1)
        self.assertLess(fine_change, coarse_change / 2)
        # A thickness-threshold outline remains grid dependent, rather than certified convergence.
        self.assertLess(abs(coarse["area_reached_m2"] / fine["area_reached_m2"] - 1), .1)

    def test_diverging_transport_respects_positivity_at_source_courant_bound(self):
        rng = np.random.default_rng(137)
        for _ in range(30):
            h = rng.uniform(.01, 5, (11, 13))
            u, v = rng.uniform(-100, 100, (2, *h.shape))
            state = np.array([h, h * u, h * v])
            dt = .4 / np.max(np.abs(u) / 8 + np.abs(v) / 10)
            transported = runout.advect(state, float(dt), (10, 8))
            self.assertGreaterEqual(float(transported[0].min()), 0)
            np.testing.assert_allclose(transported[0].sum(), h.sum(), rtol=1e-14)

    def test_friction_sensitivity_changes_reach(self):
        bed = np.tile(-.45 * np.arange(61) * 5, (21, 1))
        release = np.zeros_like(bed)
        release[7:14, 10:15] = 2
        low = runout.solve(bed + release, release, (5, 5), .3, 100, np.array([0., 10.]))
        high = runout.solve(bed + release, release, (5, 5), .1, 400, np.array([0., 10.]))
        self.assertGreater(high["max_speed_m_s"].max(), low["max_speed_m_s"].max())
        self.assertGreater(np.flatnonzero(high["reached"][-1].any(axis=0)).max(),
                           np.flatnonzero(low["reached"][-1].any(axis=0)).max())

    def test_invalid_inputs_raise_instead_of_silently_repairing(self):
        with self.assertRaises(ValueError):
            runout.solve(np.full((3, 3), np.nan), np.ones((3, 3)), (5, 5), .2, 200, np.array([0., 1.]))

    def test_shapes_and_nonfinite_parameters_are_rejected(self):
        terrain, release = np.zeros((3, 3)), np.ones((3, 3))
        for bad_release in [np.ones((3, 1)), np.ones((1, 3)), np.ones(3)]:
            with self.subTest(shape=bad_release.shape), self.assertRaises(ValueError):
                runout.solve(terrain, bad_release, (5, 5), .2, 200, np.array([0., 1.]))
        for times in [np.array([]), np.array([0., np.nan]), np.array([0., np.inf]), np.array([[0., 1.]])]:
            with self.subTest(times=times), self.assertRaises(ValueError):
                runout.solve(terrain, release, (5, 5), .2, 200, times)
        for cells, mu, xi in [((np.inf, 5), .2, 200), ((5, 5), np.nan, 200), ((5, 5), .2, np.inf)]:
            with self.subTest(cells=cells, mu=mu, xi=xi), self.assertRaises(ValueError):
                runout.solve(terrain, release, cells, mu, xi, np.array([0., 1.]))

    def test_integer_inputs_are_promoted_before_velocity_division(self):
        result = runout.solve(np.full((3, 3), 2), np.full((3, 3), 1), (5, 5), .2, 200, np.array([0, 1]))
        self.assertEqual(result["check"]["relative_mass_error"], 0)
        np.testing.assert_array_equal(result["velocity_east_m_s"], 0)

    def test_boundary_contact_is_cumulative_even_when_final_flow_retreats(self):
        release = np.zeros((7, 15))
        release[3, 0] = 0.11
        result = runout.solve(release, release, (1, 1), 0, 1e9, np.array([0., 5.]))
        self.assertLess(result["check"]["max_boundary_thickness_m"], runout.REACHED_M)
        self.assertTrue(result["check"]["boundary_reached"])
        self.assertAlmostEqual(result["check"]["peak_boundary_thickness_m"], 0.11)


if __name__ == "__main__":
    unittest.main()
