"""Isolation and once-only-final-evaluation checks for the parallel experiment."""

import hashlib
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from parallel_train import (GROUP_NAMES, MODELS, contained_path, evaluate_frozen_selection, selected_rows,
                            threshold_metrics, unpack_archive)


class ParallelIsolationTests(unittest.TestCase):
    def test_checkpoint_guard_handles_symlinked_mount_and_rejects_escape(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            actual = root / "actual"
            actual.mkdir()
            mounted = root / "volume"
            mounted.symlink_to(actual, target_is_directory=True)
            (actual / "model.pt").write_bytes(b"model")
            self.assertEqual(contained_path(mounted, "model.pt"), actual.resolve() / "model.pt")
            with self.assertRaisesRegex(ValueError, "escapes volume"):
                contained_path(mounted, "../elsewhere.pt")

    def fixture(self, root):
        categories = ["office_building", "construction_site", "park", "single-unit_residential", "crop_field"]
        samples = []
        for split in ("train", "val", "test"):
            for i, category in enumerate(categories):
                image = f"{split}_{i}.jpg"
                data = f"{split}-{category}".encode()
                if split != "test":
                    (root / image).write_bytes(data)
                samples.append({"id": f"{split}/{category}", "category": category, "split": split,
                                "source_split": "val" if split == "test" else "train",
                                "location_id": f"{split}-{i}", "image": image,
                                "image_sha256": hashlib.sha256(data).hexdigest()})
        return {"classes": categories, "samples": samples}

    def test_validation_only_does_not_require_fresh_test_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = self.fixture(root)
            rows, counts = selected_rows(manifest, root)
            self.assertEqual(set(rows), {"train", "val"})
            self.assertEqual(sum(counts["val"].values()), 5)
            self.assertFalse((root / "test_0.jpg").exists())

    def test_trial_rejects_reused_previous_test_observation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = self.fixture(root)
            manifest["forbidden_previous_test"] = {"ids": [manifest["samples"][0]["id"]]}
            with self.assertRaisesRegex(ValueError, "Previous v1 test"):
                selected_rows(manifest, root)

    def test_archive_extraction_never_materialises_test_for_trial(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            data = root / "source"
            data.mkdir()
            manifest = self.fixture(data)
            for row in manifest["samples"]:
                if row["split"] == "test":
                    (data / row["image"]).write_bytes(b"must not materialise")
            (data / "manifest.json").write_text(json.dumps(manifest))
            digest = hashlib.sha256((data / "manifest.json").read_bytes()).hexdigest()
            archive = root / "data.tar.gz"
            with tarfile.open(archive, "w:gz") as target:
                for path in data.iterdir():
                    target.add(path, arcname=path.name)
            destination = root / "trial"
            result = unpack_archive(archive, destination, digest)
            self.assertEqual(result["materialised_images"], 10)
            self.assertEqual(result["fresh_test_images_materialised"], 0)
            self.assertFalse((destination / "test_0.jpg").exists())
            self.assertTrue((destination / "train_0.jpg").exists())

    def test_null_threshold_abstains_without_fallback(self):
        probabilities = np.asarray([[.99, .002, .002, .003, .003], [.01, .96, .01, .01, .01]])
        thresholds = {name: .9 for name in GROUP_NAMES}
        thresholds["building"] = None
        report, accepted = threshold_metrics([0, 1], probabilities, thresholds)
        self.assertEqual(accepted, [None, "construction_site"])
        self.assertEqual(report["accepted"], 1)
        self.assertIsNone(report["per_class"]["building"]["precision"])
        self.assertEqual(report["per_class"]["building"]["recall"], 0)

    def test_final_marker_survives_failure_and_prevents_second_attempt(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            selection = root / "selection.json"
            selection.write_text(json.dumps({"frozen": True, "model": MODELS[0], "seed": 0,
                                             "classes": GROUP_NAMES, "dataset_manifest_sha256": "fixed",
                                             "checkpoint_sha256": "checkpoint"}))
            def before_images(*args, **kwargs):
                self.assertTrue((root / "selection.json.final-started.json").exists())
                raise RuntimeError("Stopped before test images")
            with patch("parallel_train.manifest_at", return_value={}), \
                    patch("parallel_train._load_frozen", return_value=(None, {"dataset_manifest_sha256": "fixed"})), \
                    patch("parallel_train.selected_rows", side_effect=before_images) as read_images:
                with self.assertRaisesRegex(RuntimeError, "before test"):
                    evaluate_frozen_selection(root, selection, root / "model.pt", root / "out")
                with self.assertRaises(FileExistsError):
                    evaluate_frozen_selection(root, selection, root / "model.pt", root / "out")
                self.assertEqual(read_images.call_count, 1)


if __name__ == "__main__":
    unittest.main()
