"""Street admission tests independent of Seattle's fixed cell identifiers."""

import sys
import unittest
from pathlib import Path

import numpy as np
import shapely as g

sys.path.insert(0, str(Path(__file__).parent))
from model3d.future_architecture import _InfillAccess


def roads():
    # One motorway separates a large free left component from a smaller site
    # that actually faces the public street on the right.
    quads = np.array(
        [
            [[-6.5, -500], [-6.5, 500], [6.5, 500], [6.5, -500]],
            [[28, -500], [28, 500], [32, 500], [32, -500]],
        ],
        float,
    )
    return dict(
        road_verts=np.dstack([quads, np.zeros(quads.shape[:2])]).reshape(-1, 3),
        road_quads=np.arange(8).reshape(2, 4),
        road_group=np.array([0, 1]),
        road_width=np.array([13, 4]),
        rail_verts=np.empty((0, 3)),
        rail_quads=np.empty((0, 4), int),
    )


class InfillAccess(unittest.TestCase):
    def test_rejects_motorway_interstice_and_accepts_street_side(self):
        access = _InfillAccess(roads(), np.array([], dtype=object), [])
        self.assertIsNone(access.route(g.box(-20, -5, -10, 5)))
        self.assertIsNotNone(access.route(g.box(15, -5, 23, 5)))

    def test_fallback_chooses_reachable_component_not_largest(self):
        access = _InfillAccess(roads(), np.array([], dtype=object), [])
        free = g.MultiPolygon([g.box(-35, -35, -7, 35), g.box(15, -10, 25, 10)])
        patch, route = next(access.street_side(free, 8))
        self.assertGreater(patch.bounds[0], 6.5)
        self.assertTrue(free.covers(patch))
        self.assertGreater(route.length, 0)

    def test_rail_and_water_remain_route_barriers(self):
        for rail in (False, True):
            source = roads()
            wall = g.box(23.5, -500, 25.5, 500)
            exclusions = [wall] if not rail else []
            if rail:
                ring = np.asarray(wall.exterior.coords)[:4]
                source.update(rail_verts=np.c_[ring, np.zeros(4)], rail_quads=np.arange(4)[None])
            access = _InfillAccess(source, np.array([], dtype=object), exclusions)
            self.assertIsNone(access.route(g.box(15, -5, 20, 5)))

    def test_new_parcel_cannot_sever_an_accepted_entrance(self):
        access = _InfillAccess(roads(), np.array([], dtype=object), [])
        plate = g.box(15, -5, 20, 5)
        route = access.route(plate)
        self.assertIsNotNone(route)
        access.accept(plate, route)
        midpoint = route.interpolate(0.5, normalized=True)
        self.assertFalse(access.clear(midpoint.buffer(0.3)))
