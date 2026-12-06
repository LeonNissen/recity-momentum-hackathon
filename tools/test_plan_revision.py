"""Acceptance checks of the combined adopted plan and immutable previous variant (#i134)."""
import csv
import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class RevisedPlan(unittest.TestCase):
    def test_shown_plan_keeps_residents_and_clears_every_scored_zone(self):
        rows = list(csv.DictReader((ROOT / "results/exposure.csv").open()))
        scored = [r for r in rows if r["scored"] == "yes"]
        self.assertEqual(len(scored), 5)
        for row in scored:
            self.assertLess(abs(float(row["residents_after"])), 1e-5, row["hazard"])
            self.assertLessEqual(float(row["built_m2_after"]), float(row["built_m2_today"]) + .1)
            self.assertLessEqual(float(row["buildings_after"]), float(row["buildings_today"]) + .1)
        cards = json.loads((ROOT / "data/styles/seattle.json").read_text())["designs"]
        today = next(c for c in cards if c["design"] == "today")
        plan = next(c for c in cards if c["design"] == "compact_sponge")
        self.assertAlmostEqual(plan["residents"], today["residents"], places=4)
        self.assertEqual(plan["style"]["cells_over_height_limit"], 0)
        self.assertLessEqual(plan["style"]["floors_max"], 8)
        self.assertGreaterEqual(plan["life"]["share_within_500m_of_rail"] + 1e-9,
                                today["life"]["share_within_500m_of_rail"])

    def test_receiving_ground_and_carbon_have_same_built_up_only_rule(self):
        land = json.loads((ROOT / "data/landcarbon/seattle.json").read_text())["styles"]["compact_sponge"]
        classes = land["new_homes"]["built_on_by_class_ha"]
        self.assertTrue(all(v == 0. for k, v in classes.items() if k != "built-up"))
        self.assertAlmostEqual(classes["built-up"], land["new_homes"]["built_on_ha"])
        self.assertEqual(land["soil"]["newly_sealed_ha"], 0.)
        self.assertEqual(land["biomass"]["lost_upper_bound_mgc"], 0.)
        self.assertEqual(land["biomass"]["after_mgc"], land["biomass"]["today_mgc"])

    def test_named_previous_variant_is_preserved_with_its_manifest(self):
        folder = ROOT / "data/variants/seattle-before-zero-built-up"
        manifest = json.loads((folder / "manifest.json").read_text())
        self.assertEqual(hashlib.sha256((folder / "plan.tar.gz").read_bytes()).hexdigest(), manifest["sha256"])
        for path in ("data/shapes/seattle-compact_sponge.geojson", "results/exposure.csv", "tools/styles.json"):
            self.assertIn(path, manifest["files"])


if __name__ == "__main__":
    unittest.main()
