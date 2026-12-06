"""Rain Grove placement and exported geometry contracts."""

import unittest

import numpy as np
import shapely as g

from model3d import future_grove as grove
from model3d.future_glb import CityFile
from model3d.future_space import Index


class GroveTest(unittest.TestCase):
    def setUp(self):
        self.cells = [
            dict(x=x, y=y, width=67, depth=100, measure="wetland and pond chain", after=0, held=False)
            for x, y, *_ in grove.TREES
        ]

    @staticmethod
    def ground(x, y):
        return np.zeros_like(x, dtype=float) + 6

    def test_loop_and_proposal_meshes(self):
        self.assertEqual(len(grove.TREES), 7)
        line = g.LineString(grove.loop())
        self.assertTrue(line.is_ring)
        for x, y, _, radius in grove.TREES:
            self.assertGreater(line.distance(g.Point(x, y)), radius * 0.15 + 1.8)
        city = CityFile()
        self.addCleanup(city.data.close)
        grove.build(self.cells, self.ground, Index([]), lambda *args: city.emit("plan", *args))
        grove.materials(city)
        self.assertEqual(
            {name for phase, name in city.groups if phase == "plan"},
            {"Rain Grove " + n for n in ("timber", "glazing", "lights", "skywalk", "climbers")},
        )
        self.assertEqual(city.doc["materials"][-2]["alphaMode"], "BLEND")
        self.assertIn("emissiveFactor", city.doc["materials"][-1])

    def test_reject_occupied_ground(self):
        self.cells[0]["after"] = 1
        with self.assertRaisesRegex(ValueError, "empty wetland"):
            grove.build(self.cells, self.ground, Index([]), None)

    def test_reject_footing_overlap(self):
        obstacle = g.Point(*grove.TREES[0][:2]).buffer(1)
        with self.assertRaisesRegex(ValueError, "footings"):
            grove.build(self.cells, self.ground, Index([obstacle]), None)
