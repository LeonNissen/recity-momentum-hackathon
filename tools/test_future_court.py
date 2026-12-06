import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from model3d.future import removal_mask  # noqa: E402
from model3d.future_court import clearance, court  # noqa: E402


class Court(unittest.TestCase):
    def setUp(self):
        self.ring = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]], float)
        self.study = dict(candidate="F", compare_shelter="S", offset_m=[0, 0], radius_m=14)
        self.sites = [
            dict(kind="flair", name="Candidate", details="", id="F", verdict="pass", x=0, y=0),
            dict(kind="shelter", id="S", x=135, y=0),
        ]
        self.b = dict(xy=self.ring + 50, start=np.array([0, 4]))
        self.roads = dict(road_group=np.array([0]))
        for kind in ("road", "rail"):
            self.roads[kind + "_verts"] = self.ring + 55
            self.roads[kind + "_quads"] = np.array([[0, 1, 2, 3]])
        self.meshes = []

    def build(self):
        return court(
            self.study, self.sites, self.b, self.roads, lambda x, y: np.zeros_like(x), lambda *m: self.meshes.append(m)
        )

    def test_filled_ring_and_edge(self):
        self.assertEqual(clearance([0, 0], self.ring, np.array([0, 4])), 0)
        self.assertEqual(clearance([3, 0], self.ring, np.array([0, 4])), 2)

    def test_separate_shelter_and_study(self):
        result = self.build()
        self.assertEqual(result["shelterDistanceM"], 135)
        self.assertEqual(result["target"][:2], [0, 0])
        self.assertTrue(self.meshes)

    def test_rejected_candidate_is_never_drawn(self):
        self.sites[0]["verdict"] = "fail"
        self.assertIsNone(self.build())
        self.assertFalse(self.meshes)

    def test_refuse_building_or_road_overlap(self):
        self.b["xy"] = self.ring
        with self.assertRaisesRegex(ValueError, "building"):
            self.build()
        self.b["xy"] = self.ring + 50
        self.roads["road_verts"] = self.ring
        with self.assertRaisesRegex(ValueError, "street"):
            self.build()

    def test_keep_protected_rings_but_detect_stale_masks_elsewhere(self):
        yes, no = np.array([True]), np.array([False])
        self.assertFalse(removal_mask(yes, yes, no).any())
        with self.assertRaisesRegex(ValueError, "Stale"):
            removal_mask(yes, no, no)
