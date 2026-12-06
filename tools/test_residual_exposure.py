"""Clearance feasibility, partial-cell accounting and the saved experiment's locks."""
import csv
import hashlib
import json
import unittest

import numpy as np

from residual_exposure import FOLDER, ROOT, aggregate, capacities, clear_with_solver, split_residual


class Clearance(unittest.TestCase):
    def test_partial_exposure_requires_moving_whole_cell_residents(self):
        baseline = np.array([100., 20., 0.])
        share = np.array([.02, 0., 0.])
        result = clear_with_solver(baseline, share > 0, np.array([100., 20., 100.]), np.zeros(3, bool))
        np.testing.assert_allclose(result["plan"], [0., 20., 100.], atol=1e-6)
        self.assertAlmostEqual(result["moved"], 100.)
        self.assertAlmostEqual(share @ baseline, 2.)

    def test_no_safe_capacity_is_reported_infeasible(self):
        with self.assertRaisesRegex(ValueError, "infeasible"):
            clear_with_solver(np.array([100., 0.]), np.array([True, False]),
                              np.array([100., 0.]), np.zeros(2, bool))

    def test_heritage_buildings_do_not_hold_residents(self):
        result = clear_with_solver(np.array([100., 0.]), np.array([True, False]),
                                   np.array([100., 100.]), np.ones(2, bool),
                                   built=np.array([200., 0.]), held=np.array([True, False]))
        np.testing.assert_allclose(result["plan"], [0., 100.], atol=1e-6)

    def test_rail_rule_can_block_clearance(self):
        with self.assertRaisesRegex(ValueError, "infeasible"):
            clear_with_solver(np.array([100., 0.]), np.array([True, False]),
                              np.array([100., 100.]), np.array([True, False]))

    def test_barred_original_population_is_not_reopened_as_room(self):
        inputs = {"today": np.array([100., 0.]), "shares": {"flood": np.array([1., 0.])},
                  "to_settled_m": np.zeros(2), "_held": np.zeros(2, bool), "homes_ha": np.ones(2)}
        style = {"cap": 200., "green_reserve": 0.}
        shared = {"receive_outside": ["flood"], "margin_cells": 0, "edge_m": 300.}
        upper = capacities(inputs, style, shared, existing=np.array([0., 0.]))
        np.testing.assert_allclose(upper, [0., 200.])

    def test_fine_aggregation_ignores_nodata_and_outside_cells(self):
        ids = np.array([[0., 0., np.nan], [1., -1., 2.]])
        out = aggregate(ids, np.ones_like(ids, bool), np.ones_like(ids), 3)
        np.testing.assert_allclose(out, [2., 1., 1.])

    def test_full_partial_and_heritage_split(self):
        out = split_residual({"h": np.array([1., .1, 0.])}, np.array([10., 100., 100.]), np.array([False, True, False]))["h"]
        self.assertEqual(out["residents_in_zone"], 20.)
        self.assertEqual(out["residents_in_touched_cells"], 110.)
        self.assertEqual(out["exposure_full_cells"], 10.)
        self.assertEqual(out["exposure_partial_cells"], 10.)
        self.assertEqual(out["exposure_heritage"], 10.)


class SavedBaselineFreshness(unittest.TestCase):
    def test_saved_baseline_matches_active_or_explicitly_frozen_plan(self):
        result = json.loads((FOLDER / "analysis.json").read_text())
        source = "data/rehousing/seattle-plan-compact_sponge.tif"
        if "baseline_status" in result:
            self.assertEqual(result["baseline_status"], "historical before #i134; not the active shown plan")
            source = "data/variants/seattle-before-zero-built-up/frozen-inputs/" + source
        self.assertEqual(result["baseline_plan"], source)
        self.assertEqual(result["baseline_sha256"], hashlib.sha256((ROOT / source).read_bytes()).hexdigest(),
                         "stale residual exposure: replay on the active plan or pin verified historical inputs")


@unittest.skipUnless((FOLDER / "analysis.json").exists(), "separate Seattle experiments not generated")
class SavedExperiments(unittest.TestCase):
    def test_every_intervention_conserves_population_and_never_raises_scored_rows(self):
        result = json.loads((FOLDER / "analysis.json").read_text())
        shown = result["variants"]["shown"]
        for name, row in result["variants"].items():
            with self.subTest(name=name):
                self.assertAlmostEqual(row["residents_city"], shown["residents_city"], places=2)
                self.assertEqual(row["receiving_cells_above_eight_floors"], 0)
                for h, value in row["residents_in_zones"].items():
                    self.assertLessEqual(value, shown["residents_in_zones"][h] + .01)
                    self.assertLessEqual(row["built_m2_in_zones"][h], shown["built_m2_in_zones"][h] + .1)

    def test_cell_district_and_scenario_totals_reconcile(self):
        result = json.loads((FOLDER / "analysis.json").read_text())
        with (FOLDER / "coastal-cells.csv").open() as f:
            cells = list(csv.DictReader(f))
        with (FOLDER / "coastal-districts.csv").open() as f:
            districts = list(csv.DictReader(f))
        total = result["coast"]["plan_water_residents"]
        self.assertEqual(len(cells), result["coast"]["affected_cells"])
        self.assertAlmostEqual(sum(float(c["coast_water_residents"]) for c in cells), total, places=6)
        self.assertAlmostEqual(sum(float(d["coast_water_residents"]) for d in districts), total, places=6)
        self.assertEqual(round(total), 934)

    def test_zero_residual_and_targeted_clearance_are_actual_plans(self):
        result = json.loads((FOLDER / "analysis.json").read_text())
        plans = np.load(FOLDER / "plans.npz")
        for name, row in result["variants"].items():
            np.testing.assert_allclose(plans[name].sum(), row["residents_city"], atol=.01, rtol=0)
        for value in result["variants"]["zones_and_water_clearance"]["residents_in_zones"].values():
            self.assertLess(abs(value), .01)
        for value in result["variants"]["zones_and_water_clearance"]["fine_water_residents"].values():
            self.assertLess(abs(value), .01)
        self.assertLess(abs(result["variants"]["coastal_setback"]["fine_water_residents"]["coast_bathtub"]), .01)

    def test_residual_uses_the_permitted_objective_budget(self):
        result = json.loads((FOLDER / "analysis.json").read_text())
        self.assertAlmostEqual(result["normalised_residual_objective"], result["allowed_objective_loss"], places=6)

    def test_lake_exposure_depends_on_omitted_lock_connectivity(self):
        result = json.loads((FOLDER / "analysis.json").read_text())
        cut = result["lock_connectivity_sensitivity"]
        self.assertAlmostEqual(cut["water_residents_after_cut"], 0., places=6)
        lakes = [p for p in cut["probes"] if p["name"] in ("Lake Union", "Lake Washington")]
        self.assertEqual(len(lakes), 2)
        for p in lakes:
            self.assertGreater(p["depth_before_cut"], 0)
            self.assertEqual(p["connected_after_cut"], 0.)


if __name__ == "__main__":
    unittest.main()
