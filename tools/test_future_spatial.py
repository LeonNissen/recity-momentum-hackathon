"""Small physical fixtures independent of the Seattle snapshot."""

import sys
import unittest
import json
import tempfile
from pathlib import Path
import numpy as np
import shapely as g

sys.path.insert(0, str(Path(__file__).parent))
from model3d.future_blocks import blocks
from model3d.future_landscape import drainage, terrain_footprint
from model3d.future_network import connected_subset, ribbons
from model3d.future_space import Index
from model3d.future_walks import frontage


class Spatial(unittest.TestCase):
    def test_regional_relief_meets_city_edge_and_preserves_today_faces(self):
        from model3d.future_city import regional_edge

        xy = np.array([[[0, 4], [2, 3], [4, 4]], [[0, 0], [2, 0], [4, 0]]], dtype=float)
        z = xy[:, :, 0] + 2 * xy[:, :, 1]
        city = terrain_footprint(xy)
        # A coarse ridge covers the city and extends beyond it. A distant
        # triangle should remain shared between scenarios.
        far = np.array([[-5, -5, 50], [9, -5, 50], [9, 9, 50], [-5, 9, 50], [15, 9, 50]], float)
        faces = np.array([[0, 1, 2], [0, 2, 3], [1, 4, 2]])
        layers = {}

        def capture(phase):
            def emit(name, vertices, indices, colors, **kwargs):
                layers[phase] = vertices[indices]

            return emit

        regional_edge(dict(xy=xy, z=z), far, faces, far, capture("shared"), capture("today"), capture("plan"))
        np.testing.assert_array_equal(layers["shared"], far[faces[2:]])
        np.testing.assert_array_equal(layers["today"], far[faces[:2]])
        replacement = g.union_all(g.polygons(layers["plan"][:, :, :2]))
        self.assertAlmostEqual(replacement.intersection(city).area, 0)
        self.assertAlmostEqual(replacement.area + city.area, 14 * 14)
        vertices = layers["plan"].reshape(-1, 3)
        seam = vertices[g.intersects(city.boundary, g.points(vertices[:, :2]))]
        self.assertGreater(len(seam), 0)
        np.testing.assert_allclose(seam[:, 2], seam[:, 0] + 2 * seam[:, 1])

    def test_frontage_stays_on_rendered_side_of_curved_grid_edge(self):
        # Both the house and street cross the north edge. The shortest
        # unconstrained connection would disappear when clipped to terrain.
        xy = np.array([[[0, 40], [30, 38], [60, 42]], [[0, 0], [30, 0], [60, 0]]], dtype=float)
        terrain = terrain_footprint(xy)
        self.assertFalse(terrain.covers(g.Point(30, 39)))
        house = g.Polygon([(40, 45), (50, 45), (52, 24), (42, 24)])
        road = g.box(3, 4, 9, 50)
        self.assertFalse(terrain.covers(g.shortest_line(house, road)))
        outside = g.box(-100, -100, 100, 100).difference(terrain)
        stats = {}
        walks = frontage(np.array([house]), Index([road]), Index([outside]), stats)
        self.assertEqual(stats["unlinkedPlates"], [])
        self.assertTrue(terrain.covers(walks[0]))
        self.assertTrue(walks[0].intersects(road))
        self.assertLess(walks[0].distance(house), 0.001)

    def test_inherited_review_never_exempts_new_infill_or_landscape(self):
        from model3d.check_spatial import classify_inherited

        cuts = np.array([g.box(0, 0, 2, 2), g.box(12, 0, 14, 2)])
        infill = g.STRtree([g.box(10, -1, 15, 3)])
        strict, review = classify_inherited("housing/transport", cuts, infill)
        self.assertEqual(len(strict), 1)
        self.assertTrue(strict[0].equals(cuts[1]))
        self.assertTrue(review[0].equals(cuts[0]))
        for kind in ("housing/retained", "housing/water", "walk/housing", "canopy/transport"):
            strict, review = classify_inherited(kind, cuts, infill)
            self.assertEqual(len(strict), 2)
            self.assertEqual(len(review), 0)

    def test_infill_sidecar_uses_exported_south_axis(self):
        from model3d.check_spatial import infill_footprints

        plan = {
            "architecture": {
                "fields": ["source"],
                "buildings": [[4], [None]],
                "infillFootprints": {"1": [[[10, 20], [15, 20], [15, 24], [10, 24], [10, 20]]]},
            }
        }
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            (path / "seattle-plan.json").write_text(json.dumps(plan))
            shapes = infill_footprints(path)
        self.assertEqual(len(shapes), 1)
        np.testing.assert_allclose(shapes[0].bounds, [10, -24, 15, -20])

    def test_keep_access_cut_redundancy_and_peel_branch(self):
        edges = np.array([[0, 1], [1, 2], [2, 3], [3, 4], [1, 3], [2, 5]])
        keep = connected_subset(edges, np.array([1, 0, 0, 1, 0, 0], bool), np.array([1, 2, 2, 1, 9, 1]))
        np.testing.assert_array_equal(keep, [1, 1, 1, 1, 0, 0])

    def test_disconnected_source_networks_stay_independent(self):
        edges = np.array([[0, 1], [1, 2], [2, 3], [4, 5], [5, 6]])
        keep = connected_subset(edges, np.array([1, 0, 1, 1, 0], bool), np.ones(5))
        np.testing.assert_array_equal(keep, [1, 1, 1, 1, 0])

    def test_full_strip_and_crown_clearance(self):
        strips, lines = ribbons(
            dict(road_verts=np.array([[0, -4], [10, -4], [10, 4], [0, 4]]), road_quads=np.arange(4)[None]), "road"
        )
        np.testing.assert_allclose(lines, [[[0, 0], [10, 0]]])
        np.testing.assert_array_equal(Index(strips).clear(g.points([[5, 6], [5, 8]]), [3, 3]), [False, True])

    def test_constrained_site_preserves_floor_ledger(self):
        cells = [dict(id=str(i), x=70 * i, y=0, width=68, depth=100, angle=0, built=3000.0, floors=8) for i in range(2)]
        obstacles = Index([g.box(-40, -55, 23, 55)])
        stats = {}
        plates, _ = blocks(cells, obstacles, g.STRtree([g.LineString([(-60, -60), (130, -60)])]), stats)
        self.assertTrue(obstacles.clear(plates, 1.9).all())
        self.assertTrue(stats["transfers"])
        self.assertAlmostEqual(sum(c["modelFootprint"] * c["modelFloors"] for c in cells), 48000, delta=0.1)
        self.assertEqual([c["built"] for c in cells], [3000, 3000])

    def test_walk_avoids_intervening_wall(self):
        street = Index([g.box(30, -20, 34, 20)])
        wall = Index([g.box(11, -5, 15, 5)])
        stats = {}
        paths = frontage(np.array([g.box(0, -2, 5, 2)]), street, wall, stats)
        self.assertEqual(len(paths), 1)
        self.assertTrue(wall.clear(paths)[0])
        self.assertFalse(street.clear(paths)[0])

    def test_landlocked_site_is_flagged(self):
        stats = {}
        paths = frontage(np.array([g.box(0, 0, 8, 8)]), Index([]), Index([]), stats)
        self.assertFalse(paths)
        self.assertEqual(stats["unlinkedPlates"], [0])

    def test_valley_switches_sides_with_terrain(self):
        mask = np.zeros((64, 42), bool)
        mask[3:-3, 3:-3] = True
        y, x = np.indices(mask.shape)
        z = np.abs(x - 10) * 1.2 + y * 0.04
        a = drainage(mask, z, np.zeros_like(z))
        b = drainage(mask, z[:, ::-1], np.zeros_like(z))
        self.assertFalse((a[~mask] > 0).any())
        self.assertLess(x[a > 0].mean(), x[b > 0].mean())
        self.assertTrue((a > 0).any(axis=1)[8:-8].all())

    def test_crossing_keeps_open_water_clear_and_connects_below_grade(self):
        from model3d.future_landscape import crossings
        from model3d.future_space import Mesh

        road = Index([g.box(-3, -40, 3, 40)])
        mesh, stats = Mesh(), {}
        beds = crossings(
            [g.box(-60, -10, 60, 10), g.box(-1, 22, 1, 30)], road, lambda x, y: np.zeros_like(x), mesh, stats
        )
        self.assertEqual(len(beds), 2)
        self.assertTrue(road.clear(beds, 3).all())
        self.assertEqual(len(stats["drains"]), 1)
        self.assertLess(mesh.layers["Storm drains"][0][0][:, 2].min(), -2)

    def test_gap_requires_facing_ends_and_clear_space(self):
        from model3d.future_network import close_gaps
        from model3d.future_space import Mesh

        q = np.array([[[x, -1, 0], [x + 10, -1, 0], [x + 10, 1, 0], [x, 1, 0]] for x in [0, 15]], float)
        data = dict(
            road_verts=q.reshape(-1, 3),
            road_quads=np.arange(8).reshape(2, 4),
            road_group=np.ones(2, int),
            road_width=np.full(2, 2.0),
            rail_verts=np.empty((0, 3)),
            rail_quads=np.empty((0, 4), int),
        )
        for obstacles, count in [([], 1), ([g.box(11, -3, 13, 3)], 0)]:
            added = close_gaps(data, np.zeros(2, bool), dict(road=Index(obstacles), rail=Index([])), Mesh(), {})
            self.assertEqual(len(added), count)

    def test_continuation_does_not_create_stub_at_junction(self):
        from model3d.future_network import finish_links

        links = np.array([[0, 1], [1, 2], [1, 3], [3, 4]])
        keep = finish_links(links, np.array([1, 0, 0, 0], bool), np.array([1, 5, 1, 1]), 5)
        np.testing.assert_array_equal(keep, [1, 0, 1, 1])
