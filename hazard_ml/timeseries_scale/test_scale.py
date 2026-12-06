"""Causal batch inputs, output-hour alignment and final-once guards for larger models."""

import ast
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd
import torch

from hazard_ml.timeseries_scale import data, train


class ScaleIsolationTests(unittest.TestCase):
    def fixture(self):
        index = pd.date_range("2025-01-01", periods=800, freq="h", tz="UTC")
        frame = pd.DataFrame({name: np.arange(800.) for name in ("target", "actual", *data.WEATHER)}, index=index)
        for name in data.KNOWN:
            frame[name] = 0.
        frame["addback"] = 100.
        return frame

    def test_past_target_weather_and_future_known_covariates_only(self):
        frame = self.fixture()
        origins = frame.index[[600]]
        before = data.origin_inputs(frame, origins)[0]
        frame.loc[origins[0]:, ["target", *data.WEATHER]] = 999999.
        after = data.origin_inputs(frame, origins)[0]
        np.testing.assert_array_equal(before["target"], after["target"])
        for name in (*data.WEATHER, *data.KNOWN):
            np.testing.assert_array_equal(before["past_covariates"][name], after["past_covariates"][name])
        self.assertEqual(set(after["future_covariates"]), set(data.KNOWN))
        self.assertTrue(set(data.WEATHER).isdisjoint(after["future_covariates"]))

    def test_output_indices_match_1_6_24h_after_an_origin_with_one_hour_lag(self):
        class FakePipeline:
            quantiles = [.5]
            def predict(self, inputs, **kwargs):
                self.asserted = kwargs
                return [torch.arange(25.).reshape(1, 1, 25) for _ in inputs]
        pipeline = FakePipeline()
        frame = self.fixture()
        values = train.infer(pipeline, frame, frame.index[[600, 603]], model3=True)
        np.testing.assert_array_equal(values, [[101., 106., 124.], [101., 106., 124.]])
        self.assertIs(pipeline.asserted["cross_learning"], False)
        self.assertIs(pipeline.asserted["context_upsampling"], False)

    def test_origins_never_cross_calendar_boundary(self):
        frame = self.fixture()
        frame.index = pd.date_range("2025-12-01", periods=len(frame), freq="h", tz="UTC")
        origins = frame.index[data.common_mask(frame, "val")]
        self.assertTrue(((origins + pd.Timedelta(hours=24)).year == 2025).all())

    def test_training_items_exclude_all2025_validation(self):
        frame = self.fixture()
        parts = []
        for year in range(2016, 2026):
            part = frame.copy()
            part.index = part.index.map(lambda timestamp: timestamp.replace(year=year))
            part["target"] = year
            parts.append(part)
        whole = pd.concat(parts)
        items = data.training_items({study: whole for study in data.STUDIES})
        self.assertEqual(len(items), 13)
        self.assertTrue(all(np.nanmax(item["target"]) <= 2024 for item in items))

    def test_remote_import_has_no_unguarded_repo_parent_lookup(self):
        tree = ast.parse((Path(train.__file__).parent / "modal_job.py").read_text())
        for node in tree.body:
            if isinstance(node, (ast.Assign, ast.AnnAssign)):
                self.assertNotIn("HERE.parents", ast.unparse(node))

    def test_final_once_marker_precedes_fresh_read_and_prevents_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "manifest.json").write_text("{}")
            checkpoint = root / "trials/fake/checkpoint"
            checkpoint.mkdir(parents=True)
            (checkpoint / "fake.txt").write_text("Not a quality result")
            selection = {"frozen": True, "dataset_manifest_sha256": data.sha(root / "manifest.json"),
                         "protocol_sha256": data.sha(train.HERE / "protocol.json"),
                         "selected": {"water": {"neural_trial": "fake", "checkpoint_sha256": train.directory_sha(checkpoint), "baselines": {}}}}
            (root / "selection.json").write_text(json.dumps(selection))
            def before_read(*args, **kwargs):
                self.assertTrue((root / "water.final-started.json").exists())
                raise RuntimeError("Before fresh reference read")
            with patch.object(data, "series_frames", side_effect=before_read) as reader:
                with self.assertRaisesRegex(RuntimeError, "Before fresh"):
                    train.final_study(root, root, "water")
                with self.assertRaises(FileExistsError):
                    train.final_study(root, root, "water")
                self.assertEqual(reader.call_count, 1)


if __name__ == "__main__":
    unittest.main()
