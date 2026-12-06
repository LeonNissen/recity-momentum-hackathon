"""Tests for tools/rationale.py that need no toolkit files: number format, camera targets, written files."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

import numpy as np
import rasterio

from rationale import MAX_CAPTION_WORDS, biggest_cluster, number

ROOT = Path(__file__).resolve().parent.parent


class Numbers(unittest.TestCase):
    def test_residents_are_whole_and_carry_their_receipt(self):
        self.assertEqual(number("k.x", 1234.6, "residents"), {"value": 1235, "unit": "residents", "receipt": "k.x"})

    def test_shares_keep_four_digits_and_none_stays_none(self):
        self.assertEqual(number("k.y", 0.378412, "share")["value"], 0.3784)
        self.assertIsNone(number("k.z", None, "share"))


class Camera(unittest.TestCase):
    def test_camera_goes_to_the_heaviest_group_not_the_largest(self):
        mask = np.zeros((10, 10), bool)
        weight = np.zeros((10, 10))
        mask[0:2, 0:5] = True  # ten light cells
        weight[0:2, 0:5] = 1.0
        mask[7, 7] = True  # one heavy cell
        weight[7, 7] = 100.0
        transform = rasterio.Affine(0.01, 0, 133.0, 0, -0.01, 34.0)
        cam = biggest_cluster(mask, weight, transform)
        self.assertEqual(cam["cells"], 1)
        self.assertAlmostEqual(cam["lon"], 133.075)
        self.assertAlmostEqual(cam["lat"], 33.925)

    def test_no_cells_no_camera(self):
        self.assertIsNone(biggest_cluster(np.zeros((3, 3), bool), np.zeros((3, 3)), rasterio.Affine.identity()))


class WrittenFiles(unittest.TestCase):
    def test_every_written_rationale_has_short_captions_and_receipted_numbers(self):
        files = sorted((ROOT / "data" / "design").glob("*/*.json"))
        for f in files:
            doc = json.loads(f.read_text())
            self.assertTrue((ROOT / doc["doc"]).exists(), f)
            for d in doc["decisions"]:
                self.assertLessEqual(len(d["caption"].split()), MAX_CAPTION_WORDS, f"{f.name}: {d['id']}")
                self.assertTrue(d["why"] and d["sources"], f"{f.name}: {d['id']}")
                for n in d["numbers"]:
                    for which in ("today", "plan", "without"):
                        if n[which]:
                            self.assertTrue(n[which]["receipt"].endswith(f".{n['metric']}.{which}"))


if __name__ == "__main__":
    unittest.main()
