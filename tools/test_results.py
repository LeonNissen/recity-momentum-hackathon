"""Tests of the submission page (#i37): the written files match the call log and the README block is current."""

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calllog  # noqa: E402
import results  # noqa: E402

ROOT = results.ROOT


class Format(unittest.TestCase):
    def test_zero_ground_zones_reject_stale_nonzero_shelter_cohort(self):
        hazards = [{"hazard": key, "residents_after": {"value": 0}} for key in
                   ("flood_river", "flood_coast", "landslide", "liquefaction", "wildfire")]
        with self.assertRaisesRegex(SystemExit, "contradicts the shelter receipt"):
            results.check_shelter_cohort(hazards, {"value": 6703})
        results.check_shelter_cohort(hazards, {"value": 0})
        hazards[2]["residents_after"]["value"] = 6052
        results.check_shelter_cohort(hazards, {"value": 6703})

    def test_sponge_receipts_and_shapes_metadata_drive_the_block(self):
        counts = {"control": 821, "storage": 412, "full": 820}

        def receipt(key, unit=None):
            value = next((count for mode, count in counts.items()
                          if key == f"seattle.sim.sponge_{mode}.residents_over_30cm_plan"), 1)
            return {"value": value, "receipt": key, "unit": unit, "call_id": None, "ours": True}

        with tempfile.TemporaryDirectory() as folder, patch.object(results, "Log") as log:
            log.return_value.get.side_effect = receipt
            log.return_value.boundary.return_value = None
            root = Path(folder)
            source = root / "data/shapes/seattle-compact_sponge.geojson"
            source.parent.mkdir(parents=True)
            for ref in ("a-new-saved-ref", None):
                with self.subTest(ref=ref):
                    source.write_text(json.dumps({"metadata": {"shapes_ref": ref}}))
                    data = results.collect("seattle", "compact_sponge", root)
                    self.assertEqual(data["shapes"], {"ref": ref, "source": str(source.relative_to(root))})
                    for mode, count in counts.items():
                        self.assertEqual(data["sponge"][mode]["value"], count)
                        self.assertEqual(data["sponge"][mode]["receipt"], f"seattle.sim.sponge_{mode}.residents_over_30cm_plan")
                    block = results.readme_block(data, {})
                    self.assertIn("821 residents in cells over 30 cm", block)
                    self.assertIn("412 with empty finite storage", block)
                    self.assertIn("full stores leave 820", block)
                    self.assertIn(f"saved shapes `{ref}`" if ref else "Revised exposure comes from the local grid model", block)
                    self.assertNotIn("saved shapes `None`", block)

    def test_change_is_cut_not_rounded_and_blank_rows_say_so(self):
        self.assertEqual(results.change({"value": 11079}, {"value": 3}), "-99.9%")
        self.assertEqual(results.change({"value": 100}, {"value": 0}), "-100.0%")
        self.assertEqual(results.change({"value": 0}, {"value": 0}), "0")
        self.assertEqual(results.change({"value": 5}, None), "not counted")

    def test_block_replaces_itself_and_lands_before_the_deadlines(self):
        first = results.with_block("# Title\n\n## Deadlines\nx\n", f"{results.START}\nA\n{results.END}")
        self.assertLess(first.index("A"), first.index("## Deadlines"))
        second = results.with_block(first, f"{results.START}\nB\n{results.END}")
        self.assertNotIn("\nA\n", second)
        self.assertEqual(second.count(results.START), 1)


@unittest.skipUnless((ROOT / "results" / "numbers.json").exists(), "results/ not written")
class WrittenFiles(unittest.TestCase):
    def setUp(self):
        self.numbers = json.loads((ROOT / "results" / "numbers.json").read_text())
        self.data = results.collect(self.numbers["city"], self.numbers["style"], ROOT)

    def test_every_number_matches_its_receipt_in_the_log(self):
        index = calllog.number_index(calllog.load_records(ROOT))
        used = list(calllog.used_numbers(self.numbers))
        self.assertGreater(len(used), 60)
        for where, item in used:
            self.assertIn(item["receipt"], index, where)
            self.assertTrue(calllog.same_value(item["value"], index[item["receipt"]]["value"]), where)

    def test_readme_block_and_csv_are_what_the_tool_writes_now(self):
        plan = json.loads((ROOT / "results" / "projects.geojson").read_text())
        block = results.readme_block(self.data, plan["metadata"]["counts"])
        self.assertIn(block, (ROOT / "README.md").read_text(), "rerun tools/results.py --write")
        self.assertEqual((ROOT / "results" / "exposure.csv").read_text(), results.exposure_csv(self.data))

    def test_saved_sponge_numbers_and_shapes_ref_are_current(self):
        for key in ("sponge", "shapes"):
            self.assertIn(key, self.numbers, "rerun tools/results.py --write")
            self.assertEqual(self.numbers[key], self.data[key], "rerun tools/results.py --write")

    def test_csv_has_a_row_per_hazard_and_a_toolkit_call_id(self):
        with (ROOT / "results" / "exposure.csv").open() as source:
            rows = list(csv.DictReader(source))
        self.assertEqual(len(rows), 7)
        self.assertEqual(sum(r["scored"] == "yes" for r in rows), 5)
        self.assertTrue(all(r["call_id_today"] for r in rows))


if __name__ == "__main__":
    unittest.main()
