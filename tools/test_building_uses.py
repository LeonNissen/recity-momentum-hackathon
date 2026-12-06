"""Planning-only use rules reconcile to physical exposure; no invented source use or moves."""
import csv
import hashlib
import json
from pathlib import Path
import unittest

import building_uses as uses

ROOT = Path(__file__).resolve().parents[1]


class PlanningRules(unittest.TestCase):
    def test_heritage_and_ground_hazards_preclude_regular_occupied_use(self):
        shares = {h: 0. for h in ("flood_river", "flood_coast", "landslide", "liquefaction", "wildfire")}
        shares["flood_river"] = 1.
        self.assertEqual(uses.planned_use(False, shares), "flood_tolerant_nonoccupied_storage")
        for hazard in ("landslide", "liquefaction", "wildfire"):
            exposed = {**shares, hazard: .01}
            self.assertEqual(uses.planned_use(False, exposed), "nonoccupied_restricted_asset")
            self.assertEqual(uses.planned_use(True, exposed), "nonoccupied_heritage_preservation")


class WrittenLedger(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.summary = json.loads((ROOT / "data/building-uses/seattle-compact_sponge.json").read_text())
        cls.path = ROOT / cls.summary["ledger"]
        with cls.path.open() as stream:
            cls.rows = list(csv.DictReader(stream))
        cls.exposure = json.loads((ROOT / "data/exposure/seattle--compact_sponge-buildings.json").read_text())

    def test_distinct_ids_no_residents_and_no_invented_existing_uses(self):
        self.assertEqual(len({r["id"] for r in self.rows}), len(self.rows))
        self.assertEqual(len(self.rows), self.summary["unique_retained_footprints_in_scored_cells_without_residents"])
        self.assertEqual(sum(self.summary["planning_use_class_unique_counts"].values()), len(self.rows))
        self.assertEqual(self.summary["source_use_class_counts"], {"unknown": len(self.rows)})
        self.assertIsNone(self.summary["footprints_identified_as_school_or_care"])
        self.assertIsNone(self.summary["footprints_identified_as_port_or_industry"])
        self.assertEqual(hashlib.sha256(self.path.read_bytes()).hexdigest(), self.summary["ledger_sha256"])
        self.assertTrue(all(float(r["residents_after_in_cell"]) <= 1e-6 and 0 < float(r["retained_share"]) <= 1 for r in self.rows))

    def test_all_hazard_class_parts_reconcile_both_independent_counting_methods(self):
        for hazard, expected in self.exposure["rows"].items():
            parts = [r for r in self.summary["rows"] if r["hazard"] == hazard]
            self.assertEqual({r["planning_use_class"] for r in parts}, set(uses.CLASSES))
            for measure, method in (("weighted_buildings", "cell_share"), ("touch_buildings", "touch")):
                total = sum(r[measure] for r in parts)
                self.assertAlmostEqual(total, expected[method]["stay_empty"], delta=.01, msg=hazard)
                self.assertAlmostEqual(total + expected[method]["stay_lived"] + expected[method]["new"], expected[method]["after"], delta=.01, msg=hazard)
            self.assertEqual(self.summary["retained_touch_on_resident_cells_excluded"][hazard], expected["touch"]["stay_lived"])
            for part in parts:
                selected = [r for r in self.rows if r["planning_use_class"] == part["planning_use_class"]]
                self.assertAlmostEqual(sum(float(r[f"{hazard}_weight"]) for r in selected), part["weighted_buildings"], places=6)

    def test_mapped_facilities_have_rules_without_measured_relocation_or_destination(self):
        source = json.loads((ROOT / "data/functional-exposure/facilities.geojson").read_text())
        indexed = {f["properties"]["id"]: f["properties"] for f in source["features"]}
        policies = self.summary["mapped_facility_rules"]
        self.assertTrue(any(p["source_class"] == "school" for p in policies))
        for policy in policies:
            site = indexed[policy["source_id"]]
            self.assertEqual(policy["source_class"], site["class"])
            self.assertFalse(policy["destination_assigned"])
            self.assertFalse(policy["measured_relocation"])
            self.assertEqual(set(policy["exposed_hazards"]), {h for h, v in site["today"]["hazards"].items() if v["exposed"]})
            self.assertEqual(site["today"], site["after"])


if __name__ == "__main__":
    unittest.main()
