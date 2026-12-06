"""Independent conservation, equilibrium, wet/dry and boundary tests (#i139)."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent / "hazards"))
from shallow_water import simulate  # noqa: E402


class ShallowWater(unittest.TestCase):
    def assert_balanced(self, result, tolerance=1e-10):
        self.assertGreaterEqual(float(result["depth_m"].min()), 0)
        self.assertLess(result["diagnostics"]["relative_mass_residual"], tolerance)

    def test_dam_break_routes_water_and_preserves_mass_without_a_film(self):
        z = np.zeros((12, 32))
        h = np.zeros_like(z)
        h[:, :5] = 2
        result = simulate(z, 10, 10, [0, .2, 1, 3], initial_depth=h, max_dt=.5)
        self.assert_balanced(result)
        self.assertGreater(result["depth_m"][-1, :, 10:].sum(), 0)
        self.assertLess(result["depth_m"][-1, :, :5].sum(), h.sum())
        self.assertEqual(float(result["depth_m"][1, :, -1].sum()), 0)
        self.assertGreater(result["arrival_min"][0, -1], result["arrival_min"][0, 5])
        self.assertGreater(result["velocity_x_m_s"].max(), 0)

    def test_lake_at_rest_above_stepped_bed_and_dry_island(self):
        z = np.tile(np.array([0., .5, 1., 1.5, 3., 2., 1., 0.]), (8, 1))
        h = np.maximum(2 - z, 0)
        result = simulate(z, 10, 15, [0, 2], initial_depth=h)
        self.assert_balanced(result)
        np.testing.assert_array_equal(result["depth_m"][-1], h)
        self.assertEqual(float(np.abs(result["velocity_x_m_s"]).max()), 0)

    def test_large_point_inflow_on_dry_ground_is_positive_and_balanced(self):
        z = np.zeros((20, 20))
        weights = np.zeros_like(z)
        weights[10, 10] = 1
        result = simulate(z, 20, 20, [0, 1, 5], source_weights=weights, discharge=300, max_dt=5)
        self.assert_balanced(result)
        self.assertAlmostEqual(result["balance"][-1]["surface_m3"], 90_000, places=5)
        self.assertGreater(result["diagnostics"]["steps"], 60)

    def test_stage_rise_and_recession_have_signed_external_water_ledger(self):
        z = np.zeros((6, 12))
        mask = np.zeros_like(z, dtype=bool)
        mask[:, 0] = True
        result = simulate(z, 10, 10, [0, 1, 3, 8], stage_mask=mask,
                          stage=lambda t: max(0, 2 * (1 - abs(t - 60) / 60)), max_dt=.5)
        self.assert_balanced(result)
        self.assertGreater(result["balance"][1]["boundary_m3"], 0)
        self.assertLess(result["balance"][-1]["boundary_m3"], result["balance"][2]["boundary_m3"])
        self.assertGreater(result["depth_m"][-1, :, 1:].sum(), 0)

    def test_closed_wall_stops_a_wet_front(self):
        z = np.zeros((9, 20))
        h = np.zeros_like(z)
        h[:, :4] = 3
        wall = np.zeros_like(z, dtype=bool)
        wall[:, 8] = True
        result = simulate(z, 10, 10, [0, 5], initial_depth=h, closed=wall, max_dt=.5)
        self.assert_balanced(result)
        self.assertEqual(float(result["depth_m"][-1, :, 8:].sum()), 0)
        self.assertTrue(np.isnan(result["arrival_min"][:, 8:]).all())

    def test_finite_storage_is_accounted_and_cannot_capture_beyond_capacity(self):
        z = np.zeros((5, 5))
        weights = np.zeros_like(z)
        weights[2, 2] = 1
        result = simulate(z, 10, 10, [0, 1, 4], source_weights=weights, discharge=10, capacity=.2)
        self.assert_balanced(result)
        self.assertLessEqual(float(result["storage_m"].max()), .20000001)
        end = result["balance"][-1]
        self.assertGreater(end["stored_m3"], 0)
        self.assertAlmostEqual(end["surface_m3"] + end["stored_m3"], 2400, places=7)

    def test_output_cadence_does_not_set_the_integration_timestep(self):
        z = np.zeros((3, 8))
        mask = np.zeros_like(z, dtype=bool)
        mask[:, 0] = True
        coarse = simulate(z, 10, 10, [0, 2], stage_mask=mask, stage=1, max_dt=.25)
        fine = simulate(z, 10, 10, [0, .5, 1, 1.5, 2], stage_mask=mask, stage=1, max_dt=.25)
        np.testing.assert_array_equal(coarse["depth_m"][-1], fine["depth_m"][-1])
        self.assertEqual(coarse["depth_m"].shape, (2, 3, 8))

    def test_uniform_sloped_channel_converges_to_manning_equilibrium(self):
        # Independent manufactured solution: h=1 m, bed slope=.001, n=.04;
        # v=h**(2/3) sqrt(slope)/n. Both end columns maintain the initial stage.
        slope, depth, n = .001, 1., .04
        z = np.tile(np.linspace(3, .1, 30), (5, 1))
        reservoir = np.zeros_like(z, dtype=bool)
        reservoir[:, [0, -1]] = True
        result = simulate(z, 100, 100, [0, 30], initial_depth=np.full_like(z, depth),
                          stage_mask=reservoir, stage=z + depth, roughness=n, max_dt=3)
        expected_speed = depth ** (2 / 3) * np.sqrt(slope) / n
        self.assert_balanced(result)
        np.testing.assert_allclose(result["depth_m"][-1, :, 1:-1], depth, atol=1e-6)
        np.testing.assert_allclose(result["velocity_x_m_s"][-1, :, 1:-1], expected_speed, rtol=1e-5)
        np.testing.assert_array_equal(result["velocity_y_m_s"], 0)

    def test_wet_threshold_changes_arrival_without_changing_hydraulics(self):
        z = np.zeros((3, 8))
        source = np.zeros_like(z)
        source[:, 0] = 1
        arguments = dict(source_weights=source, discharge=3, max_dt=.5)
        shallow = simulate(z, 10, 10, [0, .5, 1], wet_threshold_m=.01, **arguments)
        deep = simulate(z, 10, 10, [0, .5, 1], wet_threshold_m=.1, **arguments)
        np.testing.assert_array_equal(shallow["depth_m"], deep["depth_m"])
        reached = np.isfinite(deep["arrival_min"])
        self.assertTrue(reached.any())
        self.assertTrue((deep["arrival_min"][reached] >= shallow["arrival_min"][reached]).all())

    def test_rejects_unaccounted_inputs_and_overlapping_boundary_source(self):
        z = np.zeros((2, 2))
        for options in ({"initial_depth": -1}, {"capacity": -1}, {"roughness": -1}, {"discharge": 2},
                        {"stage_mask": np.ones_like(z, bool)}, {"cfl": 1}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                simulate(z, 10, 10, [0, 1], **options)


if __name__ == "__main__":
    unittest.main()
