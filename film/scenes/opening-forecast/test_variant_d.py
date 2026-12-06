"""Prevent another animated viewport regression using the actual screen rasters."""

import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from variant_c import load_evidence_c
from variant_d import display, forecast, load_evidence_d, point


class FixedPlot(unittest.TestCase):
    def test_completed_measured_water_pixels_stay_put_while_forecast_draws(self):
        evidence = load_evidence_d()
        with tempfile.TemporaryDirectory() as folder:
            frames = []
            for t in (1., 2.):
                path = Path(folder) / f"{t}.png"
                display(evidence, t, path)
                frames.append(np.asarray(Image.open(path).crop((115, 500, 580, 915))).astype(int))
            # Actual image check, allowing only one level of phosphor rounding
            self.assertLessEqual(np.abs(frames[0]-frames[1]).max(), 1)
            self.assertGreater((frames[0].max(axis=2) > 100).sum(), 1000)

    def test_same_quantiles_and_first_upper_contact_as_c(self):
        evidence = load_evidence_d()
        original = load_evidence_c()
        self.assertEqual(evidence["fan_anchors"], original["fan_anchors"])
        self.assertEqual(evidence["sources"], original["sources"])
        when = evidence["warning_reveal_seconds"]
        self.assertLess(forecast(evidence, when-.0005)[-1].max(), evidence["threshold"])
        self.assertGreaterEqual(forecast(evidence, when)[-1].max(), evidence["threshold"])

    def test_fixed_view_contains_actual_water_and_all_displayed_quantiles(self):
        evidence = load_evidence_d()
        rows = [r for r in evidence["past"] if r[""].startswith("2022-12-27")][-5:]
        ys = [point(-5+i, float(row["level"]))[1] for i, row in enumerate(rows)]
        ys += [point(a[0], value)[1] for a in evidence["fan_anchors"][1:3] for value in a[1:]]
        self.assertGreater(min(ys), 244)
        self.assertLess(max(ys), 904)
        self.assertLess(point(0, evidence["threshold"])[1], 464)
        self.assertTrue(evidence["viewport"]["fixed_for_all_frames"])


if __name__ == "__main__":
    unittest.main()
