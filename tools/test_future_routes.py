"""Regression fixtures for proposal surface connectivity and terrain fitting."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import shapely as g

sys.path.insert(0, str(Path(__file__).parent))
from model3d import future_routes as routes, prep
from model3d.future_space import Index, Mesh
from model3d.future_landscape import Drape
from model3d.future_parks import crosswalks


def flat(x, y):
    return np.zeros_like(x)


class SurfaceRoutes(unittest.TestCase):
    def test_export_audit_rejects_detached_pavement(self):
        from model3d.check_spatial import street_access
        from model3d.future_glb import CityFile

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            for gap in (0.2, 0):
                city = CityFile()
                self.addCleanup(city.data.close)
                mesh = Mesh()
                mesh.flat("Streets", g.box(0, 0, 20, 6), 0, 0x808080)
                mesh.flat("Greenways", g.box(9, 6 + gap, 11, 30), 0, 0xAAAAAA)
                mesh.flush(lambda *args: city.emit("plan", *args))
                city.save(path / "seattle-2080.glb", dict(planId="test"))
                if gap:
                    with self.assertRaisesRegex(ValueError, "2 rendered street components"):
                        street_access(path)
                else:
                    street_access(path)

    def test_tunnel_flags_follow_each_multiline_part(self):
        features = [
            dict(
                properties={"is_tunnel": True},
                geometry=dict(type="MultiLineString", coordinates=[[[0, 0], [2, 0]], [[2, 0], [3, 0]]]),
            ),
            dict(properties={}, geometry=dict(type="LineString", coordinates=[[3, 0], [4, 0]])),
        ]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "rail.json"
            path.write_text(json.dumps(dict(features=features)))
            flags = []
            lines, _, _ = prep.load_lines([path], None, 1, tunnels=flags)
            self.assertEqual(flags, [True, True, False])
            self.assertEqual([len(line) for line in lines], [3, 2, 2])

    def test_ease_flat_zigzag_but_keep_obstacle_and_grade_detours(self):
        xy = np.array([[0.0, 0], [5, 5], [10, -5], [15, 5], [20, 0]])
        path = routes.gentle_link(xy, 1, Index([]), flat)
        self.assertTrue(path.covers(g.LineString([xy[0], xy[-1]])))
        self.assertIsNone(routes.gentle_link(xy, 1, Index([g.box(9, -2, 11, 2)]), flat))
        self.assertIsNone(routes.gentle_link(xy, 1, Index([]), lambda x, y: x * 0.19))

    def test_forward_t_join_respects_buildings_decks_and_direction(self):
        xy = np.array([[[0.0, 0], [10, 0]], [[17, -10], [17, 10]]])
        shapes = g.buffer(g.linestrings(xy), 1, cap_style="flat")

        def join(fixed=(), deck=(False, False)):
            return routes.approaches(xy, shapes, np.array([False, True]), np.array(deck), Index(fixed), flat)[0]

        self.assertEqual(len(join()), 1)
        self.assertTrue(g.intersects(shapes, join()[0]).all())
        self.assertFalse(join([g.box(12, 0.5, 13, 2)]))
        self.assertFalse(join(deck=(False, True)))
        shapes[1] = g.box(0, 6, 10, 8)
        self.assertFalse(join())

    def test_projected_bridge_crossing_is_not_a_junction(self):
        shapes = np.array([g.box(-8, -2, 8, 2), g.box(-2, -8, 2, 8), g.box(8, -2, 14, 2)])
        labels = routes.components(
            shapes, deck=np.array([True, False, False]), nodes=np.array([[0, 1], [2, 3], [1, 4]])
        )
        self.assertEqual(labels[0], labels[2])
        self.assertNotEqual(labels[0], labels[1])

    def test_wall_bypass_and_terminal_drive(self):
        wall = g.box(-4, -3, 4, 3)
        buildings = Index([wall])
        road = np.array([g.box(-25, -2, 25, 2)])
        routes.clear_buildings(road, buildings)
        self.assertFalse(road[0].intersects(wall))
        links = routes.bypasses(road, Index(road), buildings, buildings, flat)
        self.assertEqual(len(links), 1)
        bypass, drive = links[0]
        self.assertTrue(drive)
        self.assertFalse(bypass.intersects(wall))
        self.assertEqual(len(g.get_parts(road[0].union(bypass))), 1)
        end = g.get_parts(road[0])[:1]
        self.assertFalse(routes.bypasses(end, Index(end), buildings, buildings, flat))

    def test_islands_are_connected_in_order_or_retired(self):
        shapes = np.array([g.box(0, 0, 40, 6), g.box(50, 0, 55, 4), g.box(67, 0, 70, 4), g.box(76, 0, 78, 4)])
        stats = {}
        live, links, _ = routes.reconnect(shapes, np.ones(4, bool), Index([g.box(72, -5, 74, 8)]), flat, stats)
        self.assertEqual(live.tolist(), [True, True, True, False])
        self.assertEqual(len(links), 2)
        self.assertEqual(len(set(routes.components(np.r_[shapes[live], links]))), 1)

    def test_paving_merges_overlaps_and_stops_at_kerbs(self):
        paths = np.array([g.box(-10, -1, 3, 1), g.box(-2, -1, 10, 1)])
        streets = np.array([g.box(-3, -8, 3, 8)])
        pieces = routes.paving_union(paths, streets)
        self.assertAlmostEqual(sum(p.area for p in pieces), 28)
        self.assertTrue(all(p.touches(streets[0]) for p in pieces))

    def test_crossing_needs_two_landings_and_clear_junction(self):
        v = np.array([[0.0, -3, 0], [16, -3, 0], [16, 3, 0], [0, 3, 0]])
        roads = dict(
            road_verts=v,
            road_quads=np.array([[0, 1, 2, 3]]),
            road_width=np.array([6]),
            road_group=np.array([1]),
            green=np.array([False]),
        )
        paths = [g.box(6, -9, 10, -3), g.box(6, 3, 10, 9)]

        def paint(paths, barriers=()):
            return crosswalks(roads, np.array([False]), paths, Index(barriers), Mesh())

        self.assertEqual(len(paint(paths)), 1)
        self.assertFalse(paint(paths[:1]))
        self.assertFalse(paint(paths, [g.box(5, -1, 11, 1)]))

    def test_crossing_stripes_stay_rectangular_across_short_taper(self):
        class Flat:
            coeff = np.eye(2)
            z = np.zeros((3, 3))

            @staticmethod
            def terms(x, y):
                return np.column_stack([y, x])

        q = np.array([[0.0, -3, 0], [1, -3.5, 0], [1, 3.5, 0], [0, 3, 0]])
        roads = dict(
            road_verts=q,
            road_quads=np.array([[0, 1, 2, 3]]),
            road_width=np.array([7]),
            road_group=np.array([1]),
            green=np.array([False]),
        )
        fitted = dict(
            road=np.array([g.box(-4, -3.5, 4, 3.5)]),
            motor=np.array([True]),
            deck=np.array([False]),
            patch=np.array([False]),
            source=np.array([0]),
        )
        mesh = Mesh()
        marked = crosswalks(
            roads,
            np.array([False]),
            [g.box(-1, -7, 2, -3), g.box(-1, 3, 2, 7)],
            Index([]),
            mesh,
            routes=fitted,
            surface=Flat(),
        )
        self.assertEqual(len(marked), 1)
        vertices = mesh.layers["Local crossings"][0][0].reshape(-1, 4, 3)
        np.testing.assert_allclose(g.area(g.polygons(vertices[:, :, :2])), 2.8 * 0.44)

    def test_rotated_grid_keeps_both_sides_of_a_paving_seam(self):
        class Rotated:
            coeff = np.array([[0.5, 0.5], [-0.5, 0.5], [2.0, 0.0]])

            @staticmethod
            def terms(x, y):
                return np.column_stack([x, y, np.ones_like(x)])

        r, c = np.indices((5, 5), dtype=float)
        xy = np.stack([c + r - 2, c - r + 2], axis=2)
        drape = Drape(dict(xy=xy, z=np.zeros_like(r)), Rotated())
        path = g.box(1.1, 1.1, 2.9, 2.9)
        triangles = [g.polygons(xy.reshape(-1, 3, 2)) for xy, _ in drape.triangles([path])]
        self.assertAlmostEqual(g.union_all(np.concatenate(triangles)).area, path.area)

    def test_vacant_lane_continues_across_reversed_source_seam(self):
        nodes = np.array([[0, 1], [2, 1], [3, 2]])
        convert = routes.service_walks(nodes, np.ones(3, bool), np.array([True, True, False]), np.array([20, 20, 20]))
        self.assertEqual(convert.tolist(), [True, True, False])

    def test_trim_only_abandoned_tips(self):
        xy = np.array([[[0.0, 0], [10, 0]], [[10, 0], [20, 0]], [[20, 0], [30, 0]]])
        shapes = g.buffer(g.linestrings(xy), 1, cap_style="flat")
        count = routes.trim_spurs(
            shapes, xy, np.array([[0, 1], [1, 2], [2, 3]]), np.ones(3, bool), Index([g.Point(0, 0)])
        )
        self.assertEqual(count, 2)
        self.assertFalse(shapes[0].is_empty)

    def test_paving_tracks_terrain_ridge_and_preserves_texture(self):
        class Surface:
            coeff = np.eye(2) / 5
            z = np.array([[0.0, 3, 0], [0, 3, 0], [0, 3, 0]])

            @staticmethod
            def terms(x, y):
                return np.column_stack([y, x])

        x, y = np.meshgrid([0.0, 5, 10], [0.0, 5, 10])
        drape = Drape(dict(xy=np.stack([x, y], axis=2), z=Surface.z), Surface())
        q = np.array([[[1.0, 3, 0], [9, 3, 0], [9, 7, 0], [1, 7, 0]]])
        batches = []

        def collect(name, vertices, faces, tint, uv):
            if len(faces):
                batches.append(vertices[faces])
                self.assertTrue(np.isfinite(uv).all())

        routes.textured(drape, collect, "Streets", g.polygons(q[:, :, :2]), q, q[:, :, :2], np.array([False]), 0.16, 0)
        tris = np.concatenate(batches)
        self.assertAlmostEqual(tris[:, :, 2].max(), 3.16)
        self.assertAlmostEqual(g.area(g.polygons(tris[:, :, :2])).sum(), 32)
