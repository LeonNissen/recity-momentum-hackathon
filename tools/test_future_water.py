"""Regression checks for subcell clipping and joined illustrative waterways."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from model3d.future_design import design  # noqa: E402
from model3d.future_water import clip_positive  # noqa: E402


class Water(unittest.TestCase):
    def test_diagonal_cut_preserves_area_and_single_shared_intersection(self):
        xy = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float)
        points, faces = clip_positive(xy, xy[:, 0] - 0.3, np.array([[0, 1, 2], [0, 2, 3]]))
        self.assertTrue((points[:, 0] >= 0.3 - 1e-12).all())
        self.assertEqual(np.isclose(points, [0.3, 0.3]).all(1).sum(), 1)
        a, b, c = points[faces].transpose(1, 0, 2)
        area = ((b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0]) / 2
        self.assertTrue((area > 0).all())
        self.assertAlmostEqual(area.sum(), 0.7)

    def test_channel_crosses_shared_edge_and_stops_at_reconstructed_limit(self):
        cells = [
            dict(
                id=str(i),
                x=0,
                y=y,
                width=68,
                depth=100,
                angle=0,
                kind="wetland",
                measure="groundwater canals and ponds",
            )
            for i, y in enumerate([-50, 50])
        ]
        layers = {}
        design(
            cells,
            lambda x, y: np.zeros_like(x),
            lambda name, v, f, c: layers.update({name: v}),
            restoration=lambda x, y: np.clip(0.5 + y / 100 + 0.32, 0, 1),
        )
        v = layers["Canals"]
        self.assertGreaterEqual(v[:, 1].min(), -32.001)
        self.assertLess(v[:, 1].min(), 0)
        self.assertGreater(v[:, 1].max(), 0)
        x = v[np.isclose(v[:, 1], 0), 0]
        self.assertGreater(len(x), 0)
        self.assertTrue((np.unique(x, return_counts=True)[1] == 2).all())
