"""The skyline is a display substitution on existing parcels."""

import unittest

import shapely

from model3d.future_cascade import PAIR, sites


class CascadeTest(unittest.TestCase):
    def setUp(self):
        self.buildings = []
        self.rows = []
        for source, x, y in PAIR:
            self.add(source, x, y, 42, 24)
        for source in range(11, 17):
            self.add(source, source * 100, 0, 160, 20)
        self.add(18, 1800, 0, 160, 6)
        self.add(19, 1900, 0, 95, 20)

    def add(self, source, x, y, height, radius):
        footprint = shapely.box(x - radius, y - radius, x + radius, y + radius)
        tiers = [(footprint, 0, 20), (footprint.buffer(-1), 20, height)]
        self.buildings.append((tiers, 12, height, "Point tower", source))
        self.rows.append([source])

    def test_replace_only_shafts_and_keep_original_ledger(self):
        display, layout = sites(self.buildings, self.rows)
        self.assertEqual(layout["eligible"], 7)
        self.assertEqual(layout["roofs"], [54, 54])
        self.assertEqual({t["source"] for t in layout["towers"]}, {11, 12, 13, 14, 16})
        self.assertEqual({t["variant"] for t in layout["towers"]}, {0, 1, 2})
        for tower in layout["towers"]:
            i = self.rows.index([tower["source"]])
            self.assertEqual(len(self.buildings[i][0]), 2)
            self.assertEqual(display[i][0], self.buildings[i][0][:1])
            self.assertEqual(tower["base"] + tower["height"], 172)
            self.assertTrue(display[i][0][0][0].covers(shapely.Point(tower["x"], tower["y"]).buffer(tower["radius"])))
        for i in (0, 1, -1, -2):
            self.assertEqual(display[i], self.buildings[i])

    def test_missing_or_displaced_support_fails(self):
        with self.assertRaises(ValueError):
            sites(self.buildings[1:], self.rows[1:])
        self.buildings[0] = self.buildings[1]
        with self.assertRaisesRegex(ValueError, "lost podium"):
            sites(self.buildings, self.rows)
