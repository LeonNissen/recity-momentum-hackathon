"""Human results must remain honest under incomplete or malformed returns (#i135)."""

import copy
from contextlib import redirect_stdout
import csv
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import random
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("human_review", ROOT / "bonus_model/score_human_review.py")
human = importlib.util.module_from_spec(spec)
spec.loader.exec_module(human)


class HumanReviewTests(unittest.TestCase):
    def setUp(self):
        # Synthetic fixture only; never written into delivered reviewer files.
        self.manifest = {"population": ["a", "b", "c"], "draw": ["a", "b"], "pack_id": "fixture",
                         "protocol": "test-only", "seed": 1}
        self.rows = [{"pack_id": "fixture", "reviewer": "test fixture", "date": "2026-12-06",
                      "outside_team": "yes", "find_id": fid, "verdict": "", "note": ""} for fid in "abc"]

    def test_blank_is_not_review(self):
        with self.assertRaisesRegex(ValueError, "blank template"):
            human.score(self.rows, self.manifest)

    def test_partial_counts_preserve_unexamined(self):
        self.rows[0]["verdict"] = "pass"
        result = human.score(self.rows, self.manifest)
        self.assertEqual(result["counts"]["random_ten"], {"pass": 1, "fail": 0, "unsure": 0, "missing": 1})
        self.assertEqual(result["counts"]["all"]["missing"], 2)
        self.assertFalse(result["random_ten_complete"])

    def test_unsure_is_not_pass(self):
        self.rows[0].update(verdict="fail", note="Wrong cover (synthetic)")
        self.rows[1].update(verdict="unsure", note="Mixed (synthetic)")
        result = human.score(self.rows, self.manifest)
        self.assertEqual(result["counts"]["random_ten"], {"pass": 0, "fail": 1, "unsure": 1, "missing": 0})
        self.assertTrue(result["random_ten_complete"])

    def test_reject_corrupt_identity_population_and_verdicts(self):
        self.rows[0]["verdict"] = "pass"
        mutations = [("pack_id", "wrong"), ("reviewer", ""), ("date", "2026-02-30"),
                     ("outside_team", "no"), ("find_id", "b"), ("verdict", "agree")]
        for key, value in mutations:
            with self.subTest(key=key):
                rows = copy.deepcopy(self.rows)
                rows[0][key] = value
                with self.assertRaises(ValueError):
                    human.score(rows, self.manifest)

    def test_reject_two_reviewers(self):
        self.rows[0]["verdict"] = "pass"
        self.rows[1]["reviewer"] = "another fixture"
        with self.assertRaisesRegex(ValueError, "one reviewer"):
            human.score(self.rows, self.manifest)

    def test_fail_and_unsure_need_notes(self):
        for verdict in ("fail", "unsure"):
            self.rows[0]["verdict"] = verdict
            with self.assertRaisesRegex(ValueError, "note"):
                human.score(self.rows, self.manifest)

    def test_delivered_population_hash_draw_and_blank_template(self):
        folder = ROOT / "docs/bonus-review"
        manifest = json.loads((folder / "manifest.json").read_text())
        source = (ROOT / "bonus_model/results/seattle/finds.json").read_bytes()
        ids = sorted(f["id"] for f in json.loads(source)["finds"])
        self.assertEqual(manifest["population"], ids)
        self.assertEqual(manifest["finds_sha256"], hashlib.sha256(source).hexdigest())
        self.assertEqual(manifest["draw"], random.Random(manifest["seed"]).sample(ids, 10))
        with (folder / "results-template.csv").open(newline="") as file:
            rows = list(csv.DictReader(file))
        self.assertEqual(sorted(r["find_id"] for r in rows), ids)
        self.assertTrue(all(r["pack_id"] == manifest["pack_id"] for r in rows))
        self.assertTrue(all(not r[k] for r in rows for k in ("reviewer", "date", "verdict", "note")))
        self.assertEqual(set(manifest["evidence"]), set(ids))
        for fid in ids:
            aerial = (folder / "aerial" / (fid + ".jpg")).read_bytes()
            self.assertEqual(manifest["evidence"][fid]["aerial"]["sha256"], hashlib.sha256(aerial).hexdigest())

    def test_archive_preserves_bytes_and_refuses_overwrite(self):
        self.rows[0]["verdict"] = "pass"
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            table = folder / "SYNTHETIC-TEST-ONLY.csv"
            with table.open("w", newline="") as file:
                writer = csv.DictWriter(file, self.rows[0].keys())
                writer.writeheader()
                writer.writerows(self.rows)
            manifest = folder / "manifest.json"
            manifest.write_text(json.dumps(self.manifest))
            destination = folder / "results"
            destination.mkdir()
            ai = destination / "codex-blind-score-20261206.json"
            ai.write_text("synthetic AI sentinel")
            argv = ["score", str(table), "--manifest", str(manifest), "--write"]
            with patch.object(human, "DESTINATION", destination), patch.object(human, "ROOT", folder), \
                    patch("sys.argv", argv), redirect_stdout(io.StringIO()):
                human.main()
                with self.assertRaisesRegex(ValueError, "Already archived"):
                    human.main()
            archive = next(destination.glob("human-review-*.csv"))
            report = json.loads(next(destination.glob("human-review-*.json")).read_text())
            self.assertEqual(archive.read_bytes(), table.read_bytes())
            self.assertEqual(report["csv_sha256"], hashlib.sha256(table.read_bytes()).hexdigest())
            self.assertEqual(ai.read_text(), "synthetic AI sentinel")


if __name__ == "__main__":
    unittest.main()
