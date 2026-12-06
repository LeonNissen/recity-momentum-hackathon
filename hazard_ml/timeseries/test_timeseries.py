"""Causal feature availability, target-boundary separation and fresh-test isolation."""

import hashlib
import ast
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from hazard_ml.timeseries import train


class ForecastIsolationTests(unittest.TestCase):
    def test_remote_modal_import_has_no_unguarded_repository_parent_lookup(self):
        tree = ast.parse((Path(train.__file__).parent / "modal_job.py").read_text())
        # A flat /root/modal_job.py source has insufficient parents for repo traversal.
        # Only the local-only image construction block may derive a repository root.
        for node in tree.body:
            if isinstance(node, (ast.Assign, ast.AnnAssign)):
                text = ast.unparse(node)
                self.assertNotIn("HERE.parents", text)

    def test_trial_reads_only_training_and_validation_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            hashes = {}
            for split, date in (("train", "2021-01-01"), ("val", "2022-01-01")):
                path = root / f"water_{split}.csv.gz"
                pd.DataFrame({"level": [1.]}, index=pd.date_range(date, periods=1, tz="UTC")).to_csv(path)
                hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
            (root / "manifest.json").write_text(json.dumps({"data_sha256": hashes}))
            frame = train.load_frame(root, "water")
            self.assertEqual(len(frame), 2)
            self.assertFalse((root / "water_test.csv.gz").exists())

    def test_split_never_uses_targets_in_next_year_or_next_split(self):
        index = pd.date_range("2021-12-30", "2022-01-02", freq="h", tz="UTC")
        mask = train.split_mask(index, 24, "water", "train", pd.Series(True, index=index))
        self.assertEqual(int(mask.sum()), 24)
        self.assertTrue(((index[mask] + pd.Timedelta(hours=24)).year == 2021).all())

    def test_energy_features_exclude_origin_and_future_observations(self):
        index = pd.date_range("2023-01-01", periods=250, freq="h", tz="UTC")
        frame = pd.DataFrame({"load_mw": np.arange(250.) + 1000, "solar_mw": np.arange(250.)}, index=index)
        original = train.energy_features(frame, 24, "load_mw")[0]
        frame.loc[index[200]:] = 999999
        changed = train.energy_features(frame, 24, "load_mw")[0]
        pd.testing.assert_series_equal(original.loc[index[200]], changed.loc[index[200]])

    def test_weather_features_exclude_origin_and_future_observations(self):
        index = pd.date_range("2020-01-01", periods=250, freq="h", tz="UTC")
        frame = pd.DataFrame({name: np.arange(250.) for name in ("level", "pressure", "wind_u", "wind_v", "wind_speed")}, index=index)
        def decomposition(level):
            return pd.DataFrame({"level": level, "mean": 0., "tide": 0., "residual": level}, index=level.index)
        with patch.object(train.tide, "decompose", side_effect=decomposition):
            original = train.water_features(frame, 6)[0]["gauge_weather"]
            frame.loc[index[200]:] = 999999
            changed = train.water_features(frame, 6)[0]["gauge_weather"]
        pd.testing.assert_series_equal(original.loc[index[200]], changed.loc[index[200]])

    def test_incomplete_selection_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with self.assertRaisesRegex(ValueError, "36 declared"):
                train.freeze_selection(root, root / "selection.json", root / "manifest.json", root / "protocol.json")

    def test_final_marker_precedes_test_read_and_survives_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            manifest, protocol = root / "manifest.json", root / "protocol.json"
            manifest.write_text("{}")
            protocol.write_text("{}")
            checkpoint_dir = root / "trial"
            checkpoint_dir.mkdir()
            checkpoint = checkpoint_dir / "model.txt"
            checkpoint.write_text("unused in this failure test")
            selection = root / "selection.json"
            selection.write_text(json.dumps({"frozen": True, "protocol_sha256": train.digest(protocol),
                "dataset_manifest_sha256": train.digest(manifest), "selected": [{"selected_trial": "trial",
                    "checkpoint_sha256": train.digest(checkpoint), "kind": "water", "variant": "gauge_only", "horizon_hours": 1}]}))
            def fail_after_marker(*args, **kwargs):
                self.assertTrue((root / "selection.final-started.json").exists())
                raise RuntimeError("Before first test read")
            with patch.object(train, "study_arrays", side_effect=fail_after_marker) as called:
                with self.assertRaisesRegex(RuntimeError, "Before first test"):
                    train.final_evaluate(root, root, selection, root / "out", protocol)
                with self.assertRaises(FileExistsError):
                    train.final_evaluate(root, root, selection, root / "out2", protocol)
                self.assertEqual(called.call_count, 1)


if __name__ == "__main__":
    unittest.main()
