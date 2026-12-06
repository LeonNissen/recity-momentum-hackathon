"""Tests for tools/shapes.py: the pieces on a toy grid, and the checks of #i95 on every committed shapes file."""

from __future__ import annotations

import copy
import unittest

import numpy as np
import rasterio

import autocity_registry
import citybench
import shapes

T = rasterio.Affine(0.001, 0, -122.0, 0, -0.001, 47.0)
H = shapes.HAZARDS


def toy() -> tuple[dict, dict, dict, list[dict], float]:
    """Six cells in a row. Today 100 residents each in cells 0 to 3. The plan empties cell 0 (wholly in the first
    zone) and half-empties cell 1 (40% in it); cell 4 takes the 150 movers; cell 5 keeps a building without residents."""
    rows, cols = np.zeros(6, int), np.arange(6)
    today = np.array([100.0, 100, 100, 100, 0, 0])
    plan = np.array([0.0, 50, 100, 100, 150, 0])
    built_today = np.array([500.0, 500, 500, 500, 0, 300])
    built = np.array([0.0, 250, 500, 500, 750, 300])
    share = {h: np.zeros(6) for h in H}
    share[H[0]] = np.array([1.0, 0.4, 0, 0, 0, 1.0])
    grown = plan > today + 0.5
    feats = shapes.features(rows, cols, T, plan, built, today, built_today, np.full(6, 5.0), grown, share)
    ids = [shapes.cell_id(0, c) for c in cols]
    grid = {"transform": T, "ids": set(ids), "area_m2": dict.fromkeys(ids, 7000.0),
            "share_of": {h: {ids[i]: float(share[h][i]) for i in np.nonzero(share[h])[0]} for h in H}}
    file = {"type": "FeatureCollection", "features": feats,
            "metadata": {"built_m2": float(built.sum()), "built_m2_today": float(built_today.sum())}}
    style_cells = {"r0c0": ("park", 0.0), "r0c4": ("new homes", 150.0)}
    exposure_rows = [{"hazard": H[0], "scored": "yes", "residents_today": "140", "residents_after": "20",
                      "built_m2_today": "1000", "built_m2_after": "400"}]
    return file, grid, style_cells, exposure_rows, 400.0


class Features(unittest.TestCase):
    def test_emptied_cells_are_left_out_and_buildings_without_residents_stay(self):
        file = toy()[0]
        by_id = {f["id"]: f["properties"] for f in file["features"]}
        self.assertEqual(sorted(by_id), ["r0c1", "r0c2", "r0c3", "r0c4", "r0c5"])
        self.assertEqual([by_id[i]["kind"] for i in sorted(by_id)],
                         ["fewer residents", "unchanged", "unchanged", "new homes", "buildings only"])
        self.assertEqual(by_id["r0c5"]["residents"], 0.0)
        self.assertEqual(by_id["r0c5"]["built_m2"], 300.0)
        self.assertEqual(by_id["r0c4"]["floors"], 5)
        self.assertNotIn("floors", by_id["r0c2"])
        self.assertEqual(by_id["r0c1"]["zone_share"], {H[0]: 0.4})

    def test_a_cell_is_a_closed_ring_on_the_grid(self):
        ring = shapes.cell_ring(T, 2, 3)
        self.assertEqual(ring[0], ring[-1])
        self.assertEqual(ring[0], [-121.997, 46.998])
        self.assertEqual(shapes.cell_of_ring(T, ring), "r2c3")


class Checks(unittest.TestCase):
    def test_a_sound_file_passes_with_its_numbers(self):
        lines, bad = shapes.verify(*toy())
        self.assertEqual(bad, [], "\n".join(lines))
        self.assertTrue(any("residents sum to 400.0" in line for line in lines))

    def test_old_residents_on_an_emptied_cell_fail(self):
        file, grid, style_cells, rows, residents = toy()
        stale = copy.deepcopy(file["features"][0])
        stale["id"] = stale["properties"]["cell"] = "r0c0"
        stale["properties"]["residents"] = 100.0
        file["features"].append(stale)
        bad = shapes.verify(file, grid, style_cells, rows, residents)[1]
        self.assertTrue(any("old residents" in b for b in bad), bad)
        self.assertTrue(any("residents sum" in b for b in bad), bad)

    def test_a_hazard_count_that_differs_from_the_results_table_fails(self):
        file, grid, style_cells, rows, residents = toy()
        rows[0]["residents_after"] = "5"
        bad = shapes.verify(file, grid, style_cells, rows, residents)[1]
        self.assertEqual(len(bad), 1, bad)
        self.assertIn(f"{H[0]} residents: shapes 20.0", bad[0])

    def test_negative_values_and_double_ids_fail(self):
        file, grid, style_cells, rows, residents = toy()
        file["features"][0]["properties"]["built_m2"] = -1.0
        file["features"][1]["id"] = file["features"][1]["properties"]["cell"] = "r0c3"
        bad = shapes.verify(file, grid, style_cells, rows, residents)[1]
        self.assertTrue(any("negative" in b for b in bad), bad)
        self.assertTrue(any("each id once" in b for b in bad), bad)


class SavePlan(unittest.TestCase):
    def test_rectangles_cover_each_cell_once(self):
        cells = [(0, 0), (0, 1), (1, 0), (1, 1), (2, 1), (4, 4)]
        rects = shapes.rectangles(cells)
        covered = sorted((r + dr, c + dc) for r, c, h, w in rects for dr in range(h) for dc in range(w))
        self.assertEqual(covered, sorted(cells))
        self.assertEqual(len(rects), 3)

    def test_merging_keeps_the_sums_and_the_count_per_hazard(self):
        file, grid, *_ = toy()
        calls = shapes.save_plan(file, grid)
        feats = [f for call in calls for f in call]
        self.assertEqual([f["id"] for f in feats], ["r0c1", "zones-00000-1", f"zones-1{'0' * (len(H) - 1)}-1"])
        self.assertAlmostEqual(sum(f["properties"]["residents"] for f in feats), 400.0)
        self.assertAlmostEqual(sum(f["properties"]["built_m2"] for f in feats), 2300.0)
        # residents times the share of the shape in the zone: 50 x 0.4 from the single cell, 0 x 1 from the merged one
        in_zone = 50 * 0.4 + feats[2]["properties"]["residents"] * 1.0
        self.assertAlmostEqual(in_zone, shapes.tally(file["features"], grid["share_of"])["hazards"][H[0]]["residents"])
        for call in calls:
            self.assertLessEqual(len(call), shapes.MAX_FEATURES)

    def test_per_cell_plan_holds_every_shape(self):
        file, grid, *_ = toy()
        calls = shapes.save_plan(file, grid, per_cell=True)
        self.assertEqual(sorted(f["id"] for call in calls for f in call), sorted(f["id"] for f in file["features"]))


class CommittedFiles(unittest.TestCase):
    """Every shapes file in data/shapes/ passes the checks against the style's GeoJSON and results/exposure.csv.
    A failure after the plan changed means: uv run python tools/shapes.py --city <city> --style <style> --write"""

    def test_each_file_passes_the_checks(self):
        root = citybench.repo_root()
        files = sorted((root / "data" / "shapes").glob("*.geojson"))
        self.assertTrue(files, "no shapes file in data/shapes/")
        website = {c["key"] for c in autocity_registry.cities(root)}  # not the hand-in; shapes feed their 3D model
        for path in files:
            city, style = path.stem.split("-", 1)
            if city in website:
                continue
            lines, bad = shapes.verify(*shapes.load_checks(city, style, root))
            self.assertEqual(bad, [], f"{path.name} is not the plan on main; rebuild it with "
                                      f"`uv run python tools/shapes.py --city {city} --style {style} --write`\n" + "\n".join(lines))


if __name__ == "__main__":
    unittest.main()
