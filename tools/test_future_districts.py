"""The varied districts of website cities (tools/model3d/future_districts.py): off the streets, within the height
limit, and holding exactly the planned floor area."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from model3d import future_districts as fb  # noqa: E402

FLOOR_M2, TOP = 62.4, 8


def cell(key="r10c10", x=0.0, y=0.0, after=150.0, **kw):
    return dict(id=key, x=x, y=y, angle=0.0, width=100.0, depth=100.0, kind="new homes", after=after, floors=8,
                built=3000.0, height=24, measure="", **kw)


def road(x0, x1, y, width=10.0):
    """One straight east-west road ribbon of 5 m quads."""
    xs = np.arange(x0, x1 + 0.1, 5.0)
    verts = np.array([(x, y + s * width / 2, 0.0) for x in xs for s in (-1, 1)], np.float32)
    quads = np.array([[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1] for i in range(len(xs) - 1)], np.int32)
    return dict(road_verts=verts, road_quads=quads)


FAR = dict(start=np.array([0, 4]), xy=np.array([[5000, 5000], [5010, 5000], [5010, 5010], [5000, 5010]], np.float32))


def site(rows, roads=None, buildings=FAR):
    return fb.Site(roads or road(-200, 200, 0.0), buildings, np.zeros(len(buildings["start"]) - 1, bool), rows)


class Districts(unittest.TestCase):
    def test_pieces_keep_off_the_road_and_hold_the_floor_area(self):
        rows = [cell()]
        pieces, _, areas, report = fb.plan(rows, site(rows), FLOOR_M2, TOP)
        self.assertAlmostEqual(areas["r10c10"], 150 * FLOOR_M2, delta=0.5)
        self.assertEqual(report["unhousedResidents"], 0)
        for x, y, theta, w, d, f, *_ in pieces:
            self.assertLessEqual(f, TOP)
            self.assertGreaterEqual(f, 2)
            c, s = np.cos(theta), np.sin(theta)
            corners = [(x + c * u - s * v, y + s * u + c * v) for u in (-w / 2, w / 2) for v in (-d / 2, d / 2)]
            # The road covers |y| <= 5; every piece stays on one side of it, clear of the edge.
            ys = np.array([p[1] for p in corners])
            self.assertTrue((ys > 5 + fb.STREET_SETBACK - 0.5).all() or (ys < -5 - fb.STREET_SETBACK + 0.5).all(), ys)
            self.assertTrue(all(abs(px) <= 50 and abs(py) <= 50 for px, py in corners))

    def test_kept_buildings_are_avoided(self):
        ring = np.array([[-30, 15], [30, 15], [30, 45], [-30, 45]], np.float32)
        kept = dict(start=np.array([0, 4]), xy=ring)
        rows = [cell(after=60)]
        pieces, *_ = fb.plan(rows, site(rows, buildings=kept), FLOOR_M2, TOP)
        for x, y, _, w, d, *_ in pieces:
            overlap_x = min(x + w / 2, 30) - max(x - w / 2, -30)
            overlap_y = min(y + d / 2, 45) - max(y - d / 2, 15)
            self.assertFalse(overlap_x > 0 and overlap_y > 0, (x, y, w, d))

    def test_a_cell_short_of_ground_hands_over_to_a_neighbour_then_reports_the_rest(self):
        rows = [cell(after=1500), cell("r10c11", x=100.0, after=20)]
        _, _, areas, report = fb.plan(rows, site(rows), FLOOR_M2, TOP)
        self.assertGreater(report["handedOverResidents"], 0)
        self.assertGreater(areas["r10c11"], 20 * FLOOR_M2)
        self.assertGreater(report["unhousedResidents"], 0)
        need = 1520 * FLOOR_M2
        self.assertAlmostEqual(sum(areas.values()) + report["unhousedResidents"] * FLOOR_M2, need, delta=FLOOR_M2)

    def test_same_input_same_city(self):
        rows = [cell()]
        a = fb.plan(rows, site(rows), FLOOR_M2, TOP)[0]
        b = fb.plan(rows, site(rows), FLOOR_M2, TOP)[0]
        self.assertEqual(a, b)

    def test_draw_emits_homes_and_trees(self):
        rows = [cell()]
        meshes = {}
        area, _ = fb.draw(rows, site(rows), FLOOR_M2, TOP, lambda x, y: np.zeros_like(x, dtype=float),
                          lambda n, v, f, c: meshes.setdefault(n, v), np.random.default_rng(1))
        self.assertAlmostEqual(area["r10c10"], 150 * FLOOR_M2, delta=0.5)
        self.assertIn("Homes", meshes)
        self.assertIn("Planting", meshes)


if __name__ == "__main__":
    unittest.main()
