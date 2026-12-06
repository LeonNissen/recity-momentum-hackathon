"""Tests for citybench.py: the count on small hand-made grids, and one check against real toolkit files."""

import sys
import unittest
from pathlib import Path

import numpy as np
from rasterio.transform import from_origin

sys.path.insert(0, str(Path(__file__).parent))
import citybench  # noqa: E402

NAN = np.nan


def grid(**overrides):
    """Four cells in a row, 100 residents each, flat built-up land, every hazard modelled and absent."""
    bands = {name: np.zeros((1, 4)) for name in list(citybench.ZONE_BANDS.values()) + list(citybench.APART_BANDS.values())}
    bands["population"] = np.full((1, 4), 100.0)
    bands["built_surface"] = np.full((1, 4), 1000.0)
    bands["slope"] = np.zeros((1, 4))
    for name in ("built-up", "tree cover", *citybench.WET_CLASSES, *citybench.OPEN_CLASSES):
        bands[f"land_cover:{name}"] = np.zeros((1, 4))
    bands["land_cover:built-up"] = np.ones((1, 4))
    for name, values in overrides.items():
        bands[name] = np.array([values], dtype="float64")
    return bands


AREA = np.ones((1, 4))


class Count(unittest.TestCase):
    def test_per_hazard_is_population_times_share(self):
        result = citybench.bench(grid(**{"flood_river:in_zone": [1, 0.5, 0, 0]}), AREA)
        river = result["hazards"]["flood_river"]
        self.assertEqual(river["residents_in_zone"], 150)
        self.assertEqual(river["built_m2_in_zone"], 1500)
        self.assertEqual(result["residents"], 400)

    def test_a_resident_in_two_zones_counts_once(self):
        result = citybench.bench(grid(**{"flood_river:in_zone": [1, 0.5, 0, 0], "wildfire:in_zone": [1, 0.5, 0.2, 0]}), AREA)
        union = result["union"]
        self.assertEqual(union["residents_low"], 100 + 50 + 20)  # largest share per cell
        self.assertEqual(union["residents_high"], 100 + 100 + 20)  # shares added, capped at the cell
        self.assertEqual(union["residents_on_touched_cells"], 300)
        self.assertEqual(result["clear"]["residents"], 100)
        self.assertEqual(result["clear"]["ha"], 1)

    def test_not_modelled_is_never_clear(self):
        result = citybench.bench(grid(**{"flood_coast": [NAN, NAN, 0, 1]}), AREA)
        self.assertEqual(result["clear"]["residents"], 100)  # only the third cell is known to be outside
        self.assertEqual(result["not_modelled"]["residents"], 200)
        self.assertEqual(result["not_modelled"]["hazards"], ["flood_coast"])
        self.assertEqual(result["hazards"]["flood_coast"]["not_modelled_residents"], 200)
        self.assertEqual(result["per_hazard_room"]["flood_coast"]["outside_ha"], 1)

    def test_a_zone_wins_over_a_gap_in_another_hazard(self):
        result = citybench.bench(grid(**{"flood_coast": [NAN, 0, 0, 0], "landslide:in_zone": [1, 0, 0, 0]}), AREA)
        self.assertEqual(result["union"]["residents_on_touched_cells"], 100)
        self.assertEqual(result["not_modelled"]["residents"], 0)

    def test_cells_outside_the_boundary_do_not_count(self):
        result = citybench.bench(grid(population=[100, 100, NAN, NAN]), AREA)
        self.assertEqual(result["residents"], 200)
        self.assertEqual(result["area_ha"], 2)

    def test_heat_and_shaking_stay_out_of_the_union(self):
        result = citybench.bench(grid(**{"hot_days:in_zone": [1, 1, 1, 1], "quake_pga:in_zone": [1, 1, 1, 1]}), AREA)
        self.assertEqual(result["apart"]["hot_days"]["residents_in_zone"], 400)
        self.assertEqual(result["union"]["residents_high"], 0)
        self.assertEqual(result["clear"]["residents"], 400)


class Ground(unittest.TestCase):
    def test_buildable_leaves_out_steep_protected_and_water(self):
        bands = grid(slope=[0, 20, 0, 0], **{"land_cover:water": [0, 0, 0.25, 0], "land_cover:built-up": [1, 1, 0.75, 0],
                                             "land_cover:tree cover": [0, 0, 0, 1]})
        protected = np.array([[False, False, False, True]])
        clear = citybench.bench(bands, AREA, protected)["clear"]
        self.assertEqual(clear["steep_ha"], 1)
        self.assertEqual(clear["protected_ha"], 1)
        self.assertEqual(clear["water_ha"], 0.25)
        self.assertEqual(clear["buildable_ha"], 1.75)
        self.assertEqual(clear["built_up_ha"], 1.75)
        self.assertEqual(clear["tree_ha"], 0)

    def test_needed_density(self):
        bands = grid(**{"flood_river:in_zone": [1, 1, 0, 0], "land_cover:built-up": [1, 1, 1, 0], "land_cover:tree cover": [0, 0, 0, 1]})
        density = citybench.bench(bands, AREA)["density"]
        self.assertEqual(density["needed_without_trees"], 400)  # 400 residents on the one clear built-up hectare
        self.assertEqual(density["needed_on_buildable"], 200)
        self.assertAlmostEqual(density["today_on_built_up"], 400 / 3)

    def test_no_clear_ground_gives_no_density(self):
        bands = grid(**{"wildfire:in_zone": [1, 1, 1, 1]})
        self.assertIsNone(citybench.bench(bands, AREA)["density"]["needed_without_trees"])


class Grids(unittest.TestCase):
    def test_cell_area_shrinks_with_latitude(self):
        res = 0.0008983152841195216
        equator = citybench.cell_hectares(from_origin(0, res, res, res), 1, 1)[0, 0]
        north = citybench.cell_hectares(from_origin(0, 60 + res, res, res), 1, 1)[0, 0]
        self.assertAlmostEqual(equator, 1.0, places=2)
        self.assertAlmostEqual(north / equator, 0.5, places=2)

    def test_pieces_are_pasted_where_they_lie(self):
        big = from_origin(10.0, 50.0, 0.1, 0.1)
        piece = (np.array([[1.0, NAN], [2.0, 3.0]]), from_origin(10.1, 49.9, 0.1, 0.1))
        far = (np.array([[9.0]]), from_origin(0.0, 50.0, 0.1, 0.1))
        out = citybench.paste_pieces([piece, far], big, (4, 4))
        self.assertEqual(np.nansum(out), 6)
        self.assertEqual(out[1, 1], 1)
        self.assertEqual(out[2, 2], 3)
        self.assertTrue(np.isnan(out[1, 2]))

    def test_two_pieces_sharing_an_edge_cell_add_up(self):
        big = from_origin(10.0, 50.0, 0.1, 0.1)
        left = (np.array([[4.0]]), from_origin(10.0, 50.0, 0.1, 0.1))
        out = citybench.paste_pieces([left, left], big, (1, 1))
        self.assertEqual(out[0, 0], 8)


class RealFiles(unittest.TestCase):
    """The grid count must give check_city's own numbers (logged calls, files in data/toolkit/)."""

    @classmethod
    def setUpClass(cls):
        cls.rows = {row["key"]: row for row in citybench.run_all(citybench.repo_root())}

    def test_every_city_matches_check_city(self):
        for key, row in self.rows.items():
            reference = row["check_city"]
            outside = row.get("residents_outside_grid", 0)
            self.assertAlmostEqual(row["residents"] + outside, reference["residents"], delta=1, msg=key)
            for hazard in ("flood_river", "liquefaction", "landslide"):
                self.assertAlmostEqual(row["hazards"][hazard]["residents_in_zone"],
                                       reference["hazards"][hazard]["residents_in_zone"], delta=2, msg=f"{key} {hazard}")

    def test_kochi(self):
        kochi = self.rows["kochi"]
        self.assertEqual(round(kochi["residents"]), 293207)
        self.assertEqual(round(kochi["hazards"]["flood_river"]["residents_in_zone"]), 190122)

    def test_classes_add_up_to_the_city(self):
        for key, row in self.rows.items():
            total = row["union"]["residents_on_touched_cells"] + row["clear"]["residents"] + row["not_modelled"]["residents"]
            self.assertAlmostEqual(total, row["residents"], delta=1, msg=key)
            self.assertLessEqual(row["union"]["residents_low"], row["union"]["residents_high"] + 1e-6, msg=key)


if __name__ == "__main__":
    unittest.main()
