"""Reject geographically mismatched review panels and verify exported class colors."""

import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
import rasterio
from rasterio.transform import from_origin

from build_satellite_review import COLORS, build, class_rgba


class SatelliteReviewTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.model = self.root / "bonus_model"
        (self.model / "data").mkdir(parents=True)
        (self.model / "results/pred").mkdir(parents=True)
        self.profile = {"driver": "GTiff", "height": 2, "width": 2, "crs": "EPSG:4326",
                        "transform": from_origin(10, 50, .001, .001)}
        label_file = self.root / "labels.tif"
        with rasterio.open(label_file, "w", count=4, dtype="float32", **self.profile) as dst:
            dst.write(np.eye(4, dtype="float32").reshape(4, 2, 2))
            dst.descriptions = ("land_cover:grassland", "land_cover:built-up", "land_cover:bare", "land_cover:water")
        with rasterio.open(self.model / "data/scene.tif", "w", count=3, dtype="uint8", **self.profile) as dst:
            dst.write(np.full((3, 2, 2), 90, dtype="uint8"))
        with rasterio.open(self.model / "results/pred/demo_2021.tif", "w", count=1, dtype="uint8", **self.profile) as dst:
            dst.write(np.arange(4, dtype="uint8").reshape(1, 2, 2))
        manifest = {"demo": {"bbox": [10, 49, 11, 50], "labels": {"file": "labels.tif"}, "scenes": {
            "2021": {"file": "bonus_model/data/scene.tif", "date": "2021-05-01", "call_id": "test-receipt"}}}}
        metrics = {"folds": {"demo": {"2021": {"unet": {"cells": 4, "accuracy": 1., "built_f1": 1.}}}}}
        (self.model / "data/manifest.json").write_text(json.dumps(manifest))
        (self.model / "results/metrics.json").write_text(json.dumps(metrics))

    def test_exports_same_grid_and_class_palette_for_prediction_and_reference(self):
        output = self.root / "public"
        data = build(self.root, output)
        year = data["cities"][0]["years"][0]
        self.assertEqual((year["width"], year["height"], year["cells"]), (2, 2, 4))
        self.assertEqual(year["scene_call_id"], "test-receipt")
        with rasterio.open(output / year["prediction"]) as src:
            pred = src.read()
        with rasterio.open(output / year["reference"]) as src:
            reference = src.read()
        np.testing.assert_array_equal(pred, reference)
        np.testing.assert_array_equal(pred[:, 0, 1], [*COLORS[1], 255])
        with rasterio.open(output / year["rgb"]) as src:
            self.assertEqual((src.count, src.width, src.height), (3, 2, 2))

    def test_rejects_shifted_prediction_grid(self):
        path = self.model / "results/pred/demo_2021.tif"
        with rasterio.open(path, "r+") as dst:
            dst.transform = from_origin(11, 50, .001, .001)
        with self.assertRaisesRegex(ValueError, "reference grid"):
            build(self.root, self.root / "public")

    def test_rejects_mismatched_metric_mask(self):
        path = self.model / "results/metrics.json"
        metrics = json.loads(path.read_text())
        metrics["folds"]["demo"]["2021"]["unet"]["cells"] = 3
        path.write_text(json.dumps(metrics))
        with self.assertRaisesRegex(ValueError, "Metric mask"):
            build(self.root, self.root / "public")

    def test_nodata_is_transparent(self):
        image = class_rgba(np.array([[0, 255, 7]], dtype="uint8"))
        np.testing.assert_array_equal(image[3], [[255, 0, 0]])


if __name__ == "__main__":
    unittest.main()
