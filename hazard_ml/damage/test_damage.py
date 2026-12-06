"""Leakage, completeness and final-once guards, independently of pretrained weights."""

import hashlib
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from freeze import choose
from train import binary_damage, checked_manifest, final, metrics, unpack


class DamageAuditTests(unittest.TestCase):
    def manifest(self):
        return {
            "classes": ["no-damage", "minor-damage", "major-damage", "destroyed"],
            "samples": [
                {
                    "id": split,
                    "split": split,
                    "event": split,
                    "tile": split,
                    "class": 0,
                    "images": {"pre": f"{split}-pre", "post": f"{split}-post"},
                    "image_sha256": {"pre": split + "-pre", "post": split + "-post"},
                }
                for split in ("train", "val", "test")
            ],
        }

    def test_event_or_exact_image_cannot_cross_splits(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "manifest.json"
            for collision in ("event", "image_sha256"):
                manifest = self.manifest()
                manifest["samples"][1][collision] = manifest["samples"][0][collision]
                path.write_text(json.dumps(manifest))
                with self.subTest(collision=collision), self.assertRaises(ValueError):
                    checked_manifest(Path(directory), hashlib.sha256(path.read_bytes()).hexdigest())

    def test_trial_archive_does_not_materialise_any_test_image(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = self.manifest()
            path = root / "manifest.json"
            path.write_text(json.dumps(manifest))
            with tarfile.open(root / "data.tar.gz", "w:gz") as target:
                target.add(path, arcname="manifest.json")
                for row in manifest["samples"]:
                    for relative in row["images"].values():
                        image = root / relative
                        image.write_bytes(b"test fixture")
                        target.add(image, arcname=relative)
            destination = root / "trial"
            destination.mkdir()
            self.assertEqual(
                unpack(root / "data.tar.gz", destination, hashlib.sha256(path.read_bytes()).hexdigest()), 0
            )
            self.assertTrue((destination / "train-pre").exists())
            self.assertFalse((destination / "test-pre").exists())

    def reports(self):
        return [
            {
                "setup": {
                    "method": method,
                    "seed": seed,
                    "smoke": False,
                    "dataset_manifest_sha256": "fixed",
                    "fresh_test_evaluated": False,
                    "test_images_opened": 0,
                },
                "validation_metrics": {"samples": 1, "macro_f1": 0.3 + seed / 10, "accuracy": 0.5},
                "validation_examples": [{"id": "val", "split": "val"}],
            }
            for method in ("post", "paired")
            for seed in (0, 1)
        ]

    def test_selection_rejects_smoke_missing_sites_and_test_exposure(self):
        self.assertEqual(choose(self.reports(), "fixed", {"val"})["setup"]["method"], "paired")
        for field, value in (("smoke", True), ("test_images_opened", 1)):
            reports = self.reports()
            reports[0]["setup"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                choose(reports, "fixed", {"val"})
        with self.assertRaises(ValueError):
            choose(self.reports(), "fixed", {"val", "missing"})

    def test_final_marker_precedes_test_open_and_survives_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            selection = root / "selection.json"
            selection.write_text(
                json.dumps(
                    {
                        "frozen": True,
                        "dataset_manifest_sha256": "fixed",
                        "checkpoint_sha256": "fixed",
                        "baseline_checkpoint_sha256": "fixed",
                    }
                )
            )
            output = root / "final"

            def fail_before_test(*args, **kwargs):
                self.assertTrue((output / "once_marker.json").exists())
                raise RuntimeError("no test images opened")

            with (
                patch("train.checked_manifest", return_value={}),
                patch("train.sha", return_value="fixed"),
                patch("train.Crops", side_effect=fail_before_test) as images,
            ):
                with self.assertRaises(RuntimeError):
                    final(root, output, selection, root / "selected", root / "baseline")
                with self.assertRaises(FileExistsError):
                    final(root, output, selection, root / "selected", root / "baseline")
                self.assertEqual(images.call_count, 1)

    def test_confusion_and_macro_f1_include_damage_classes(self):
        result = metrics([0, 1, 2, 3], [0, 0, 2, 3])
        self.assertEqual(result["samples"], 4)
        self.assertEqual(result["accuracy"], 0.75)
        self.assertEqual(result["per_class"]["minor-damage"]["recall"], 0)
        self.assertAlmostEqual(result["macro_f1"], 2 / 3)

    def test_binary_damage_collapses_severity_without_a_fitted_threshold(self):
        score = metrics([0, 0, 1, 2, 3], [0, 1, 0, 3, 2])
        result = binary_damage(score)
        self.assertEqual(result["damage_support"], 3)
        self.assertEqual(result["undamaged_support"], 2)
        self.assertEqual(result["true_positive"], 2)
        self.assertAlmostEqual(result["f1"], 2 / 3)


if __name__ == "__main__":
    unittest.main()
