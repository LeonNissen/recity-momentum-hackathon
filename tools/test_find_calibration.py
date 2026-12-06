"""Check the retrospective split, ties, and the finite-list error bound."""

import json
import unittest
from math import comb

from bonus_model import calibrate_finds as calibration


class Calibration(unittest.TestCase):
    def test_rebuild_matches_report_and_published_ids(self):
        rows = json.loads(calibration.AUDIT.read_text())["finds"]
        report = calibration.evaluate(rows)
        self.assertEqual(report, json.loads(calibration.OUTPUT.read_text()))
        published = json.loads(calibration.OUTPUT.with_name("finds.json").read_text())["finds"]
        supported = [r["id"] for r in report["decisions"] if r["status"] == "supported"]
        self.assertEqual(supported, [r["id"] for r in published])
        self.assertTrue(report["certifies_at_most_10_percent_on_supported"])

    def test_confidence_ties_abstain_and_small_samples_are_conservative(self):
        wrong = {"confidence": 0.96, "worldcover_same_class_share": 0.4, "verdict": "kept"}
        self.assertEqual(calibration.cutoff([wrong]), 1.0)
        report = calibration.evaluate([dict(wrong, id=str(i)) for i in range(50)])
        self.assertEqual(report["confidence_strictly_above"], 0.96)
        self.assertEqual(report["supported"], 0)
        self.assertFalse(report["certifies_at_most_10_percent_on_supported"])

    def test_upper_count_covers_at_least_95_percent_for_every_small_population(self):
        total, sampled = 12, 7
        for errors in range(total + 1):
            missed = sum(comb(errors, k) * comb(total - errors, sampled - k)
                         for k in range(sampled + 1)
                         if calibration.upper_errors(total, sampled, k) < errors)
            self.assertLessEqual(20 * missed, comb(total, sampled))
