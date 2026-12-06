"""Checks on label cropping, source integrity and leakage controls, with no network."""

from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import prepare


class PrepareTests(unittest.TestCase):
    def test_crop_requires_visible_correct_category(self):
        metadata = {"bounding_boxes": [{"category": "park", "visible": "False", "box": [10, 10, 20, 20]}]}
        with self.assertRaisesRegex(ValueError, "No visible"):
            prepare.crop_box(metadata, "park", 100, 100)
        metadata["bounding_boxes"][0]["visible"] = "True"
        with self.assertRaises(ValueError):
            prepare.crop_box(metadata, "construction_site", 100, 100)

    def test_crop_context_and_image_edges(self):
        metadata = {"bounding_boxes": [{"category": "park", "visible": True, "box": [0, 0, 100, 50]}]}
        self.assertEqual(prepare.crop_box(metadata, "park", 100, 100), (0, 0, 100, 85))

    def test_target_annotation_matches_transformed_crop(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            (output / "meta.json").write_text(json.dumps({"bounding_boxes": [
                {"category": "park", "visible": True, "box": [20, 30, 40, 20]}]}))
            record = {"category": "park", "metadata": "meta.json", "crop_box": [10, 10, 90, 90]}
            result = prepare.add_target_annotation(record, output)
            self.assertEqual(result["target_box"], [20, 30, 40, 20])
            self.assertEqual(result["target_box_in_crop"], [0.125, 0.25, 0.5, 0.25])

    def test_official_validation_is_test_only(self):
        records = [{"id": f"{source}/park/{i}", "source_split": source, "category": "park",
                    "source_sha256": f"{source}-{i}"} for source in ("train", "val") for i in range(5)]
        with patch.object(prepare, "CLASSES", ["park"]):
            samples = prepare.assign_splits(records, 3, 1, 2)
        self.assertEqual(len(samples), 6)
        for sample in samples:
            self.assertEqual(sample["source_split"], "val" if sample["split"] == "test" else "train")
        self.assertEqual(len({sample["id"] for sample in samples}), len(samples))

    def test_duplicate_bytes_across_locations_rejected(self):
        records = [{"id": f"train/park/{i}", "source_split": "train", "category": "park",
                    "source_sha256": "same"} for i in range(3)]
        records.append({"id": "val/park/0", "source_split": "val", "category": "park", "source_sha256": "other"})
        with patch.object(prepare, "CLASSES", ["park"]):
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                prepare.assign_splits(records, 1, 1, 1)

    def test_reused_annotation_across_partitions_rejected(self):
        records = [{"id": f"train/park/{i}", "source_split": "train", "category": "park",
                    "source_sha256": f"train-{i}", "target_annotation_id": 42} for i in range(2)]
        records.append({"id": "val/park/0", "source_split": "val", "category": "park",
                        "source_sha256": "val-0", "target_annotation_id": 45})
        with patch.object(prepare, "CLASSES", ["park"]):
            with self.assertRaisesRegex(ValueError, "annotation"):
                prepare.assign_splits(records, 1, 1, 1)

    def test_response_cap_and_total_budget(self):
        def response(*args, **kwargs):
            stream = BytesIO(b"12345")
            stream.headers = {"Content-Length": "5"}
            return stream
        with patch("urllib.request.urlopen", response):
            with self.assertRaisesRegex(ValueError, "per-file"):
                prepare.Downloader(100).get("https://example.org/x", 4)
            download = prepare.Downloader(9)
            self.assertEqual(download.get("https://example.org/x"), b"12345")
            with self.assertRaisesRegex(RuntimeError, "budget"):
                download.get("https://example.org/x")


if __name__ == "__main__":
    unittest.main()
