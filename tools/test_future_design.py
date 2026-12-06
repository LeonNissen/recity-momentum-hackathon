"""Geometry checks independent of the renderer and city data files."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from model3d.future_design import design  # noqa: E402


def cell(key="a", **overrides):
    base = dict(
        id=key,
        x=100,
        y=200,
        angle=0.39,
        width=67,
        depth=99,
        kind="new homes",
        built=2800,
        floors=7,
        height=21,
        measure="",
    )
    return {**base, **overrides}


def build(rows, ground=lambda x, y: np.full_like(x, 12.0)):
    meshes = {}

    def emit(name, vertices, faces, colors):
        meshes[name] = vertices, faces, colors

    return design(rows, ground, emit), meshes


class FutureDesign(unittest.TestCase):
    def test_roofs_match_projected_lot_area_and_planned_height(self):
        # Check the exported triangles, independently of the area returned by design().
        for target in (15.1, 890, 2350, 4100, 67 * 99 * 0.998):
            with self.subTest(target=target):
                lot = cell(built=target)
                areas, meshes = build([lot])
                self.assertAlmostEqual(areas["a"], target)
                v, f, _ = meshes["Homes"]
                angle = lot["angle"]
                c, s = np.cos(angle), np.sin(angle)
                local = (v[:, :2] - [lot["x"], lot["y"]]) @ [[c, -s], [s, c]]
                self.assertTrue((np.abs(local) <= np.array([33.5, 49.5]) + 1e-8).all())
                a, b, d = v[f].transpose(1, 0, 2)
                signed = np.cross(b - a, d - a)[:, 2] / 2
                self.assertAlmostEqual(signed[signed > 0].sum(), target)
                np.testing.assert_allclose(a[signed > 0, 2], 12 + lot["height"])

    def test_empty_lot_never_silently_drops_planned_housing(self):
        for bad in (dict(built=0), dict(built=67 * 99 + 1), dict(height=0), dict(floors=0)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                build([cell(**bad)])

    def test_all_measures_make_valid_geometry_on_slopes(self):
        measures = [
            "root forest with terraces",
            "groundwater canals and ponds",
            "tidal marsh",
            "salt marsh",
            "wetland and pond chain",
            "firebreak orchard and meadow",
            "park",
        ]
        lots = [cell(str(i), x=i * 100, kind="park", measure=m) for i, m in enumerate(measures)]
        areas, meshes = build(lots, lambda x, y: x * 0.15 - y * 0.06)
        self.assertEqual(areas, {})
        self.assertEqual(set(meshes), {"Planting", "Paths", "Canals", "Marsh", "Ponds"})
        for name, (v, f, c) in meshes.items():
            with self.subTest(layer=name):
                self.assertEqual(c.dtype, np.uint8)
                self.assertEqual(v.shape, c.shape)
                self.assertTrue(np.isfinite(v).all())
                self.assertTrue(((f >= 0) & (f < len(v))).all())
                a, b, d = v[f].transpose(1, 0, 2)
                normals = np.cross(b - a, d - a)
                self.assertTrue((np.linalg.norm(normals, axis=1) > 0).all())
                if name != "Planting":
                    self.assertTrue((normals[:, 2] > 0).all())

    def test_order_independent_and_unchanged_cells_stay_untouched(self):
        rows = [cell(), cell("b", kind="unchanged"), cell("c", x=500, kind="wetland", measure="salt marsh")]
        areas, first = build(rows)
        _, second = build(rows[::-1])
        self.assertEqual(set(areas), {"a"})
        self.assertEqual(set(first), set(second))
        for name, arrays in first.items():
            for a, b in zip(arrays, second[name], strict=True):
                np.testing.assert_array_equal(a, b)

    def test_unknown_intervention_fails_loudly(self):
        with self.assertRaisesRegex(ValueError, "Unknown landscape measure"):
            build([cell(kind="park", measure="unknown")])
