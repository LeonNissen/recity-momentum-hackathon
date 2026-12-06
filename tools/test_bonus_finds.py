"""The shortlist evidence, publication files and twin input must describe the same cut."""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "bonus_model/results/seattle"


class SeattleFinds(unittest.TestCase):
    def test_only_screened_ids_are_published(self):
        audit = json.loads((ROOT / "data/bonus/seattle-finds-check.json").read_text())
        kept = [r["id"] for r in audit["finds"] if r["verdict"] == "kept"]
        self.assertGreaterEqual(len(kept), 10)
        self.assertLess(len(kept), len(audit["finds"]))
        self.assertEqual(len(set(kept)), len(kept))
        report = json.loads((RESULTS / "finds.json").read_text())
        self.assertEqual(report["summary"]["counts"]["reported"], len(kept))
        self.assertEqual([f["id"] for f in report["finds"]], kept)
        features = json.loads((RESULTS / "finds.geojson").read_text())["features"]
        self.assertEqual([f["properties"]["id"] for f in features], kept)
        table = (RESULTS / "finds.md").read_text()
        for row in audit["finds"]:
            self.assertEqual(f"![{row['id']}]" in table, row["verdict"] == "kept")
        for find, feature in zip(report["finds"], features, strict=True):
            self.assertEqual(feature["properties"], {k: v for k, v in find.items() if k != "box"})
            self.assertTrue((RESULTS / find["chip"]).is_file())

    def test_optional_cut_preserves_frozen_review_and_exact_retained_finds(self):
        import hashlib
        from unittest.mock import patch
        from bonus_model import review_seattle as frozen

        receipt = json.loads((RESULTS / "codex-blind-score-20261206.json").read_text())
        population = RESULTS / "frozen-69/finds.geojson"
        self.assertEqual(hashlib.sha256(population.read_bytes()).hexdigest(), receipt["finds_geojson_sha256"])
        labels = RESULTS / "codex-blind-labels-20261206.geojson"
        self.assertEqual(hashlib.sha256(labels.read_bytes()).hexdigest(), receipt["labels_sha256"])
        self.assertEqual(hashlib.sha256((ROOT / "bonus_model/review_seattle.py").read_bytes()).hexdigest(), receipt["scorer_sha256"])
        with patch.object(frozen, "HERE", RESULTS / "frozen-69"):
            self.assertEqual(frozen.score(json.loads(labels.read_text())), receipt["protocol_counts"])
        original = {f["properties"]["id"]: f for f in json.loads(population.read_text())["features"]}
        current = {f["properties"]["id"]: f for f in json.loads((RESULTS / "finds.geojson").read_text())["features"]}
        policy = json.loads((ROOT / "data/bonus/seattle-publication-exclusions.json").read_text())
        self.assertEqual(set(original) - set(current), set(policy["ids"]))
        self.assertEqual(len(original), 69)
        self.assertEqual(len(current), 65)
        for fid, feature in current.items():
            self.assertEqual(feature, original[fid])
