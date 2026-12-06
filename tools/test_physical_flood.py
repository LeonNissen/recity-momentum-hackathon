"""Physical flood integration/format checks on synthetic data, no city runs (#i139)."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from rasterio.transform import from_origin

sys.path.insert(0, str(Path(__file__).parent / "hazards"))
import hazcommon as common  # noqa: E402
import physical_flood as flood  # noqa: E402
from shallow_water import simulate  # noqa: E402


def solved(depth):
    """A small state fixture with a separately computed, exactly closed volume ledger."""
    depth = np.asarray(depth, dtype=np.float32)
    arrival = np.full(depth.shape[1:], np.nan, dtype=np.float32)
    balances = []
    for i, frame in enumerate(depth):
        arrival[np.isnan(arrival) & (frame >= flood.WET_M)] = i * 10
        volume = float(frame.astype(np.float64).sum() * 10_000)
        balances.append({"minute": i * 10., "initial_m3": 0., "inflow_m3": volume,
                         "boundary_m3": 0., "surface_m3": volume, "stored_m3": 0., "residual_m3": 0.})
    return {"depth_m": depth, "storage_m": np.zeros_like(depth), "arrival_min": arrival,
            "velocity_x_m_s": np.zeros_like(depth), "velocity_y_m_s": np.zeros_like(depth),
            "balance": balances, "diagnostics": {"steps": 2}}


class PhysicalFlood(unittest.TestCase):
    def context(self, root):
        transform = from_origin(-122.5, 47.7, .001, .001)
        grid = common.Grid({"elevation": np.zeros((2, 3)), "inside": np.ones((2, 3)),
                            "flood_river": np.array([[0., .4, 0.], [0., .4, 0.]])}, transform, [])
        city = {"key": "synthetic", "plan": "plan.tif", "plan_style": "test", "grids_20m": [], "check_city": "synthetic-check"}
        (root / "plan.tif").write_bytes(b"synthetic-plan-fingerprint-only")
        style = root / "data/styles/synthetic-test.geojson"
        style.parent.mkdir(parents=True)
        style.write_text('{"type":"FeatureCollection","features":[]}')
        return {"city": city, "grid": grid, "z": np.zeros((2, 3)), "permanent": np.zeros((2, 3), bool),
                "capacity": np.zeros((2, 3)), "storage_note": {}, "dx": 100., "dy": 100.,
                "people": {"today": np.array([[10., 20., 30.], [40., 50., 60.]]),
                           "plan": np.array([[0., 0., 100.], [0., 0., 5.]])},
                "building_r": np.array([0, 0, 1]), "building_c": np.array([0, 1, 2]), "kept": np.array([0., .5, 1.]),
                "plan": common.Grid({"population_plan": np.full((2, 3), 17.5)}, transform, [])}

    def fixture(self, root):
        root = root.resolve()
        p = self.context(root)
        today_depth = np.zeros((3, 2, 3))
        today_depth[1, 0, 0] = .3
        today_depth[2, 0, :2] = [.6, .2]
        plan_depth = np.zeros((3, 2, 3))
        plan_depth[2, 1, 2] = .1
        today, planned = solved(today_depth), solved(plan_depth)
        with patch.object(common, "ROOT", root), patch("builtins.print"):
            result = flood.save(p, "river", [0., 10., 20.], today, planned, None, {}, [], .1)
        path = root / "data/hazards/synthetic/physical_river.json"
        return p, today, planned, result, path

    def rewrite_arrays(self, path, change):
        data = json.loads(path.read_text())
        stack = path.parent / data["depth_stack"]["file"]
        with np.load(stack) as original:
            arrays = {name: original[name].copy() for name in original.files}
        change(arrays)
        np.savez_compressed(stack, **arrays)

    def test_each_side_counts_its_own_water_and_retained_buildings(self):
        with tempfile.TemporaryDirectory() as folder:
            p = self.context(Path(folder))
            today = np.array([[.3, .1, 0], [0, 0, 0.]])
            planned = np.array([[0., 0., 0.], [0., 0., .1]])
            self.assertEqual(flood.exposure(p, today, "today")["residents"], 30)
            self.assertEqual(flood.exposure(p, planned, "plan")["residents"], 5)
            self.assertEqual(flood.exposure(p, today, "today")["buildings"], 2)
            self.assertEqual(flood.exposure(p, planned, "plan")["buildings"], 1)
            self.assertEqual(flood.exposure(p, today, "plan")["buildings"], .5)

    def test_save_roundtrip_water_surfaces_and_legacy_film_arrays(self):
        with tempfile.TemporaryDirectory() as folder:
            p, today, plan, result, path = self.fixture(Path(folder))
            self.assertEqual(len(result["frames"]), 3)
            self.assertIn("outer faces impermeable", result["model"]["boundaries"])
            self.assertEqual(result["frames"][-1]["residents_in_water_today"], 30)
            self.assertEqual(result["frames"][-1]["residents_in_water_plan"], 5)
            with np.load(path.with_suffix(".npz")) as arrays:
                for key in ("depth_cm", "depth_cm_plan", "elevation_m", "arrival_min", "arrival_min_plan", "minutes", "bounds"):
                    self.assertIn(key, arrays)
                self.assertEqual(arrays["depth_cm"].dtype, np.uint16)
                for suffix, run in (("", today), ("_plan", plan)):
                    wet = run["depth_m"] >= flood.WET_M
                    surface = arrays[f"surface_m{suffix}"]
                    np.testing.assert_allclose(surface[wet], (run["depth_m"] + p["z"])[wet])
                    self.assertTrue(np.isnan(surface[~wet]).all())
                np.testing.assert_array_equal(arrays["toolkit_rp500_depth_m"], p["grid"]["flood_river"].astype(np.float32))
                self.assertFalse(np.array_equal(arrays["depth_m"][-1], arrays["toolkit_rp500_depth_m"]))
            flood.validate_manifest(path)

    def test_balance_survives_json_float_precision_without_using_float32_stack_as_ledger(self):
        z = np.zeros((3, 4))
        source = np.zeros_like(z)
        source[1, 1] = 1
        run = simulate(z, 10, 10, [0., .5, 1.], source_weights=source, discharge=.123456789, max_dt=.7)
        decoded = {"balance": json.loads(json.dumps(run["balance"]))}
        check = flood.balance_check(decoded)
        self.assertTrue(check["passed"])
        self.assertLess(check["max_relative_residual"], 1e-12)
        self.assertAlmostEqual(decoded["balance"][-1]["inflow_m3"], .123456789 * 60, places=10)
        self.assertAlmostEqual(float(run["depth_m"][-1].astype(np.float64).sum() * 100), .123456789 * 60, places=5)

    def test_balance_check_serializes_numpy_cell_dimensions(self):
        z = np.zeros((3, 4))
        source = np.zeros_like(z)
        source[1, 1] = 1
        run = simulate(z, np.float64(67.5), np.float64(99.3), [0., 1.], source_weights=source, discharge=2.)
        check = flood.balance_check(run)
        decoded = json.loads(json.dumps(check))
        self.assertIs(decoded["passed"], True)

    def test_warning_is_exposure_clock_and_missing_population_has_no_false_warning(self):
        frames = [{"minute": 0, "residents_in_water_today": 0, "residents_in_water_plan": 0},
                  {"minute": 10, "residents_in_water_today": 2, "residents_in_water_plan": 0},
                  {"minute": 20, "residents_in_water_today": 8, "residents_in_water_plan": 0},
                  {"minute": 30, "residents_in_water_today": 8, "residents_in_water_plan": 0}]
        for frame, area, depth in zip(frames, (0., .01, .03, .03), (0., .3, .5, .6)):
            frame.update(wet_km2=area, wet_km2_plan=0., max_depth_m=depth, max_depth_m_plan=0.)
        today = flood.warning(frames, "today")
        self.assertEqual(today["first_residents_in_water_minute"], 10)
        self.assertEqual(today["peak_minute"], 20)
        self.assertEqual(today["first_to_peak_minutes"], 10)
        self.assertEqual(today["forecast_horizon_minutes"], 360)
        self.assertEqual(today["first_land_water_minute"], 10)
        self.assertEqual(today["first_water_to_peak_area_minutes"], 10)
        self.assertEqual(today["first_water_to_peak_depth_minutes"], 20)
        plan = flood.warning(frames, "plan")
        self.assertIsNone(plan["first_residents_in_water_minute"])
        self.assertIsNone(plan["first_to_peak_minutes"])

    def test_calibration_selects_a_solve_without_imposing_target_depth(self):
        with tempfile.TemporaryDirectory() as folder:
            p = self.context(Path(folder))
            target_before = p["grid"]["flood_river"].copy()
            calls = []

            def fake_run(p, setup, minutes, *, q):
                calls.append(q)
                return {"depth_m": np.full((2, *p["grid"].shape), q / 10000, dtype=np.float32)}

            with patch.object(flood, "run", side_effect=fake_run), patch("builtins.print"):
                q, selected, calibration = flood.calibrate(p, {}, [0, 10], Path(folder))
            self.assertEqual(len(calls), 7)
            np.testing.assert_array_equal(selected["depth_m"][-1], np.float32(q / 10000))
            np.testing.assert_array_equal(p["grid"]["flood_river"], target_before)
            self.assertFalse(np.array_equal(selected["depth_m"][-1], target_before))
            self.assertEqual(calibration["selected"]["peak_discharge_m3_s"], q)

    def test_coarsening_conserves_local_population_in_partial_edge_blocks(self):
        transform = from_origin(-122.5, 47.7, .001, .001)
        fine = common.Grid({"elevation": np.ones((3, 5)), "water_occurrence": np.zeros((3, 5)),
                            "population": np.ones((3, 5)), "flood_river": np.zeros((3, 5))}, transform, [])
        plan = common.Grid({"population_plan": np.full((3, 5), 2)}, transform, [])
        city = {"key": "synthetic", "grids_20m": []}
        with patch.object(common, "read_mosaic", return_value=fine), \
                patch.object(common, "inside_boundary", return_value=np.ones((3, 5), bool)), \
                patch.object(common, "read_plan", return_value=plan), \
                patch.object(common, "plan_on_fine", return_value=np.full((3, 5), 2.)), \
                patch.object(common, "building_points", return_value={"lon": np.array([]), "lat": np.array([])}), \
                patch.object(common, "buildings_kept", return_value=np.array([])), \
                patch.object(flood, "retention", return_value=(np.zeros((2, 3)), np.full((2, 3), .04), {})):
            prepared = flood.prepare(city, "coast", factor=2)
        expected = np.array([[4., 4., 2.], [2., 2., 1.]])
        np.testing.assert_allclose(prepared["people"]["today"], expected)
        np.testing.assert_allclose(prepared["people"]["plan"], 2 * expected)

    def test_rejects_nonfinite_depth_and_plan_velocity(self):
        for key, value in (("depth_m", np.nan), ("depth_m_plan", np.inf), ("velocity_y_m_s_plan", np.nan)):
            with self.subTest(key=key), tempfile.TemporaryDirectory() as folder:
                _, _, _, _, path = self.fixture(Path(folder))
                self.rewrite_arrays(path, lambda a: a[key].__setitem__((0, 0, 0), value))
                with self.assertRaises(ValueError):
                    flood.validate_manifest(path)

    def test_rejects_inconsistent_surface_and_clock(self):
        for key in ("surface_m", "minutes"):
            with self.subTest(key=key), tempfile.TemporaryDirectory() as folder:
                _, _, _, _, path = self.fixture(Path(folder))
                def change(arrays):
                    if key == "surface_m":
                        arrays[key][2, 0, 0] += 1
                    else:
                        arrays[key][-1] += 1
                self.rewrite_arrays(path, change)
                with self.assertRaises(ValueError):
                    flood.validate_manifest(path)

    def test_rejects_missing_plan_state_or_wrong_arrival_shape(self):
        for key in ("storage_m_plan", "arrival_min_plan"):
            with self.subTest(key=key), tempfile.TemporaryDirectory() as folder:
                _, _, _, _, path = self.fixture(Path(folder))
                def change(arrays):
                    if key == "storage_m_plan":
                        arrays.pop(key)
                    else:
                        arrays[key] = arrays[key][0]
                self.rewrite_arrays(path, change)
                with self.assertRaises(ValueError):
                    flood.validate_manifest(path)

    def test_rejects_broken_png_or_wrong_geographic_corners(self):
        for defect in ("empty_png", "wrong_size_png", "reversed_bounds"):
            with self.subTest(defect=defect), tempfile.TemporaryDirectory() as folder:
                _, _, _, data, path = self.fixture(Path(folder))
                if defect == "empty_png":
                    (path.parent / data["frames"][0]["overlay_plan"]).write_bytes(b"")
                elif defect == "wrong_size_png":
                    from flood_wave import frame_png
                    frame_png(path.parent / data["frames"][0]["overlay_plan"], np.zeros((3, 3)))
                else:
                    data["bounds"][0], data["bounds"][2] = data["bounds"][2], data["bounds"][0]
                    path.write_text(json.dumps(data))
                    self.rewrite_arrays(path, lambda a: a.__setitem__("bounds", np.array(data["bounds"])))
                with self.assertRaises(ValueError):
                    flood.validate_manifest(path)

    def test_rejects_infinite_arrival_and_negative_storage(self):
        for key, value in (("arrival_min_plan", np.inf), ("storage_m_plan", -.1)):
            with self.subTest(key=key), tempfile.TemporaryDirectory() as folder:
                _, _, _, _, path = self.fixture(Path(folder))
                def change(arrays):
                    arrays[key].flat[0] = value
                self.rewrite_arrays(path, change)
                with self.assertRaises(ValueError):
                    flood.validate_manifest(path)


if __name__ == "__main__":
    unittest.main()
