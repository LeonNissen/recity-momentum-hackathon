"""Integrity, full-validation selection and final-once checks for the scale round."""

import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from freeze import choose
from source import download_shard
from spec import CONFIGS, OLD_BASELINES
from train_scale import final


class Response(io.BytesIO):
    def __init__(self, body, status=200, content_range=None, declared_length=None):
        super().__init__(body)
        self.status = status
        self.headers = {"Content-Length": str(declared_length if declared_length is not None else len(body))}
        if content_range:
            self.headers["Content-Range"] = content_range


class ScaleGuards(unittest.TestCase):
    def test_truncated_body_is_resumed_at_exact_offset_and_full_sha_verified(self):
        body = b"abcdef"
        item = {"path": "test.parquet", "size": len(body), "declared_lfs_sha256": hashlib.sha256(body).hexdigest()}
        with (
            tempfile.TemporaryDirectory() as directory,
            patch(
                "source.urlopen",
                side_effect=[Response(b"abc", declared_length=6), Response(b"def", 206, "bytes 3-5/6")],
            ) as request,
        ):
            path = download_shard(item, Path(directory))
            self.assertEqual(path.read_bytes(), body)
            self.assertEqual(request.call_args_list[1].args[0].get_header("Range"), "bytes=3-5")
            self.assertEqual(len(json.loads(path.with_suffix(".transfer.json").read_text())), 2)

    def test_resume_must_not_accept_ignored_range_or_corrupt_full_body(self):
        item = {"path": "test.parquet", "size": 6, "declared_lfs_sha256": hashlib.sha256(b"abcdef").hexdigest()}
        for responses in ([Response(b"abc", declared_length=6), Response(b"abcdef")], [Response(b"xxxxxx")]):
            with (
                self.subTest(),
                tempfile.TemporaryDirectory() as directory,
                patch("source.urlopen", side_effect=responses),
            ):
                with self.assertRaises(ValueError):
                    download_shard(item, Path(directory))
                self.assertFalse((Path(directory) / "test.parquet").exists())

    def test_download_resume_has_a_fixed_four_request_bound(self):
        item = {"path": "test.parquet", "size": 6, "declared_lfs_sha256": hashlib.sha256(b"abcdef").hexdigest()}
        responses = [Response(b"a", declared_length=6)] + [
            Response(bytes([98 + i]), 206, f"bytes {i + 1}-5/6") for i in range(3)
        ]
        with tempfile.TemporaryDirectory() as directory, patch("source.urlopen", side_effect=responses) as requests:
            with self.assertRaises(ValueError):
                download_shard(item, Path(directory))
            self.assertEqual(requests.call_count, 4)

    def reports(self):
        return [
            {
                "setup": {
                    "config": config,
                    "seed": seed,
                    "smoke": False,
                    "dataset_manifest_sha256": "fixed",
                    "fresh_test_evaluated": False,
                    "test_images_opened": 0,
                },
                "validation_metrics": {"samples": 1, "macro_f1": 0.2, "accuracy": 0.5},
                "validation_examples": [{"id": "val", "split": "val"}],
            }
            for config in CONFIGS
            for seed in (0, 1)
        ]

    def test_selection_requires_eight_full_trials_without_smoke_or_test(self):
        self.assertIn(choose(self.reports(), "fixed", {"val"})["setup"]["config"], CONFIGS)
        for field, value in (("smoke", True), ("test_images_opened", 1)):
            reports = self.reports()
            reports[0]["setup"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                choose(reports, "fixed", {"val"})
        for reports, ids in ((self.reports()[:7], {"val"}), (self.reports(), {"val", "missing"})):
            with self.assertRaises(ValueError):
                choose(reports, "fixed", ids)

    def test_final_once_marker_is_written_before_any_test_pixels(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            selection = root / "selection.json"
            selection.write_text(
                json.dumps(
                    {
                        "frozen": True,
                        "dataset_manifest_sha256": "data",
                        "checkpoint_sha256": "selected",
                        "old_baselines": OLD_BASELINES,
                        "config": "resnet50-paired",
                    }
                )
            )

            def digest(path):
                path = Path(path)
                if path.name == "selected":
                    return "selected"
                for value in OLD_BASELINES.values():
                    if value["trial"] in str(path):
                        return value["sha256"]
                return "selection"

            def test_images(*args, **kwargs):
                self.assertTrue((root / "final/once_marker.json").exists())
                raise RuntimeError("Stopped before images")

            with (
                patch("train_scale.checked_manifest", return_value={}),
                patch("train_scale.sha", side_effect=digest),
                patch("train_scale.Crops", side_effect=test_images) as pixels,
            ):
                with self.assertRaises(RuntimeError):
                    final(root, root / "final", selection, root / "selected", root / "baseline")
                with self.assertRaises(FileExistsError):
                    final(root, root / "final", selection, root / "selected", root / "baseline")
                self.assertEqual(pixels.call_count, 1)


if __name__ == "__main__":
    unittest.main()
