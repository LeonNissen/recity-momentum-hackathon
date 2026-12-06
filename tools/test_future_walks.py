"""Frontage search must reach clear streets beyond blocked nearby segments."""

import unittest
import sys
from pathlib import Path

import numpy as np
import shapely as g

sys.path.insert(0, str(Path(__file__).parent))
from model3d.future_space import Index  # noqa: E402
from model3d.future_walks import frontage  # noqa: E402


class FrontageSearch(unittest.TestCase):
    def test_blocked_nearby_streets_do_not_hide_farther_clear_street(self):
        home = g.box(0, 0, 6, 6)
        motorway = g.box(10, -100, 30, 100)
        nearby = [g.box(40, y, 42, y + 0.5) for y in np.linspace(-15, 15, 45)]
        reachable = g.box(-180, -10, -178, 10)
        streets = Index([*nearby, reachable])
        stats = {}
        walks = frontage(np.array([home], dtype=object), streets, Index([motorway]), stats)
        self.assertEqual(stats["unlinkedPlates"], [])
        self.assertEqual(len(walks), 1)
        self.assertLess(walks[0].distance(reachable), 0.001)
        self.assertFalse(walks[0].intersects(motorway))

    def test_detour_includes_corners_beyond_the_old_110_metre_disk(self):
        home = g.box(0, 0, 6, 6)
        street = g.box(180, 0, 184, 6)
        motorway = g.box(80, -150, 100, 150)
        stats = {}
        walks = frontage(np.array([home], dtype=object), Index([street]), Index([motorway]), stats)
        self.assertEqual(stats["unlinkedPlates"], [])
        self.assertEqual(len(walks), 1)
        self.assertFalse(walks[0].intersects(motorway))
        self.assertGreater(max(abs(walks[0].bounds[1]), abs(walks[0].bounds[3])), 150)


if __name__ == "__main__":
    unittest.main()
