"""The landmark substitution must never consume a neighbouring parcel."""

import unittest

import numpy as np

from model3d.future_harbour import wheel_source


class HarbourTest(unittest.TestCase):
    def setUp(self):
        self.ring = np.array([[-32.9, -142.8], [-49.6, -150.5], [-41.25, -168.4], [-24.55, -160.7]])

    def source(self, *rings):
        return wheel_source(dict(xy=np.vstack(rings), start=np.arange(len(rings) + 1) * 4))

    def test_identity_is_spatial(self):
        neighbour = self.ring + [29, 0]
        self.assertEqual(self.source(neighbour, self.ring), 1)
        self.assertEqual(self.source(self.ring, neighbour), 0)
        self.assertIsNone(self.source(neighbour))

    def test_ambiguous_or_changed_survey_fails(self):
        with self.assertRaises(ValueError):
            self.source(self.ring, self.ring)
        with self.assertRaises(ValueError):
            self.source((self.ring - self.ring.mean(axis=0)) / 2 + self.ring.mean(axis=0))
