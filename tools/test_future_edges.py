"""Geometry, coverage and ambiguity checks for the illustrative Seattle boundaries."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from model3d.future_city import LAND, Surface, grid, terrain  # noqa: E402
from model3d.future_edges import SUB, Edges, compact_segments, read_edges, reconstruct, segments  # noqa: E402
from model3d.future_glb import rgb, triangles  # noqa: E402


def model(n=5):
    row, col = np.indices((4 * n, 4 * n))
    xy = np.stack([17 * (col + 0.5), -25 * (row + 0.5)], axis=-1)
    z = (row % 3 + col * 0.3).astype("f4")
    zeros = np.zeros_like(z)
    return dict(
        xy=xy,
        z=z,
        water_level=zeros - 10,
        wet=zeros.astype(bool),
        lc_tree=zeros,
        lc_built=zeros,
        sur_xy=xy,
        sur_z=z,
        sur_snow=zeros,
        sur_tree=zeros,
    )


def action(r, c, hazard="flood_river"):
    return dict(id=f"r{r}c{c}", kind="wetland", measure="tidal marsh", hazard=hazard)


class FractionalCuts(unittest.TestCase):
    def test_diagonal_from_square_areas_crosses_cell_seams_without_steps(self):
        r, c = np.indices((10, 10))
        d = r + c - 9 + 0.2
        fraction = np.where(d >= 0, 1 - 0.5 * np.clip(1 - d, 0, 1) ** 2, 0.5 * np.clip(1 + d, 0, 1) ** 2)
        lines = segments(*reconstruct(fraction)) / SUB
        # Exclude cuts influenced by the outer row, where no two-sided gradient is available.
        interior = lines[(lines.min(axis=(1, 2)) > 2) & (lines.max(axis=(1, 2)) < 8)]
        self.assertGreater(len(interior), 20)
        np.testing.assert_allclose(interior.sum(axis=2), 9.8, atol=0.01)
        self.assertTrue(np.all(np.abs(interior[:, 1] - interior[:, 0]) > 0.001))

    def test_partial_edge_and_thin_ridge_survive_below_half_share(self):
        edge = np.tile([0, 0, 0.2, 1, 1], (5, 1))
        lines = segments(*reconstruct(edge)) / SUB
        np.testing.assert_allclose(lines[:, :, 1], 2.8, atol=0.01)
        strip = np.tile([0, 0, 0.04, 0, 0], (5, 1))
        lines = segments(*reconstruct(strip)) / SUB
        np.testing.assert_allclose([lines[:, :, 1].min(), lines[:, :, 1].max()], [2.48, 2.52], atol=0.001)

    def test_uniform_partial_is_a_tint_unknown_is_a_gap(self):
        flat = np.full((5, 5), 0.3)
        self.assertEqual(len(segments(*reconstruct(flat))), 0)
        t = model()
        s = Surface(t, [action(2, 2)], 4, edges=Edges({"flood_river": flat}))
        self.assertAlmostEqual(float(s.restoration(170, -250)), 0.3, places=5)
        self.assertEqual(s.boundaries()["flood_river"], [])
        missing = np.tile([0, 0, np.nan, 1, 1], (5, 1))
        self.assertEqual(len(segments(*reconstruct(missing))), 0)
        with self.assertRaises(ValueError):
            reconstruct(np.full((2, 2), 1.1))

    def test_compact_preserves_branch_and_elevation_break(self):
        segments_xyz = np.array(
            [
                [0, 0, 0],
                [1, 0, 0],
                [1, 0, 0],
                [2, 0, 0],
                [2, 0, 0],
                [3, 0, 2],
                [3, 0, 2],
                [4, 0, 0],
                [2, 0, 0],
                [2, 1, 0],
                [2, 1, 0],
                [2, 1.01, 0],
            ]
        )
        lines = np.array(compact_segments(segments_xyz)).reshape(-1, 2, 3)
        self.assertEqual(len(lines), 4)
        self.assertEqual(np.count_nonzero(np.all(lines == [2, 0, 0], axis=2)), 3)
        self.assertEqual(lines[:, :, 2].max(), 2)


class TerrainEdges(unittest.TestCase):
    def test_surface_activation_keeps_discrete_masks_and_hazard_free_land(self):
        t = model()
        shares = np.tile([0, 0, 0.6, 1, 1], (5, 1))
        cells = [action(2, 2), action(1, 1, ""), dict(id="r3c3", kind="new homes", measure="")]
        s = Surface(t, cells, 4, edges=Edges({"flood_river": shares}))
        np.testing.assert_array_equal(s.paint[2, 2], rgb(LAND["tidal marsh"]))
        xy = np.array([[145, -250], [181, -250]])
        self.assertTrue(s.changed(xy).all())
        a, b = s.restoration(*xy.T)
        self.assertLess(a, 0.5)
        self.assertGreater(b, 0.5)
        self.assertAlmostEqual(float(s.restoration(102, -150)), 1)
        self.assertEqual(float(s.restoration(238, -350)), 0)
        self.assertEqual(float(s.restoration(-100, -350)), 0)
        lines = np.array(s.boundaries()["flood_river"]).reshape(-1, 3)
        np.testing.assert_allclose(lines[:, 0], 2.4 * 68, atol=0.5)

    def test_today_triangles_and_ground_coverage_unchanged(self):
        t = model()
        s = Surface(t, [action(2, 2)], 4, edges=Edges({"flood_river": np.tile([0, 0, 0.6, 1, 1], (5, 1))}))
        layers = {}

        def emit(name, v, f, c, **kw):
            layers[name] = (np.asarray(v), np.asarray(f), np.asarray(c))

        terrain(t, s, emit, emit, emit)
        v, q = grid(t["xy"], t["z"])
        shared, original, proposed = (layers[k] for k in ("Ground", "Original ground", "Plan ground"))
        np.testing.assert_array_equal(original[0], v)
        combined = np.vstack([shared[1], original[1]])
        self.assertEqual(set(map(tuple, combined)), set(map(tuple, triangles(q))))

        def area(layer):
            xyz = layer[0][layer[1]]
            normal = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])
            return np.linalg.norm(normal, axis=1).sum() / 2

        self.assertAlmostEqual(area(original), area(proposed), places=5)
        colors = np.unique(proposed[2].astype(int), axis=0)
        self.assertGreater(len(colors), 5)
        self.assertTrue(np.any(np.all(colors == rgb(0x95A17B), axis=1)))
        # Every fully treated sample uses the marsh palette with bounded
        # landscape variation along a single warm/cool colour axis.
        rc = np.rint(2 * (s.terms(*proposed[0][:, :2].T) @ s.coeff)).astype(int)
        full = s.alpha[tuple(rc.T)] > 0.99999
        self.assertTrue(full.any())
        delta = proposed[2][full].astype(float) - rgb(LAND["tidal marsh"])
        factors = delta / [9, 7, 3]
        self.assertTrue((abs(factors) <= 2.0001).all())
        self.assertLess(np.ptp(factors, axis=1).max(), 0.0001)

    def test_seattle_sources_cover_five_bands_and_preserve_unknowns(self):
        sources = set()
        edges = read_edges(sources=sources)
        self.assertEqual(set(edges.labels), {"flood_river", "flood_coast", "landslide", "liquefaction", "wildfire"})
        self.assertTrue(sources and all(not Path(p).is_absolute() for p in sources))
        self.assertTrue(np.isnan(edges.shares["liquefaction"]).any())
        for field in edges.shares.values():
            self.assertGreater(np.count_nonzero((field > 0) & (field < 1)), 0)
