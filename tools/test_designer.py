"""Tests for tools/designer.py: style file and building heights, without the toolkit files."""

from __future__ import annotations

import unittest

import numpy as np
import rasterio

from designer import cell_polygon, fit_height_limit, floors_needed, load_styles, measures_for


class Styles(unittest.TestCase):
    def test_every_style_is_complete_and_cites_a_benchmark(self):
        shared, styles = load_styles()
        self.assertEqual(shared["edge_m"], 300)
        for name, style in styles.items():
            for key in ("title", "cap", "site_coverage", "max_floors", "green_reserve", "freed_land_becomes", "freed_dry_land_becomes"):
                self.assertIn(key, style, f"{name}: {key}")
            self.assertTrue(style["sources"], name)
            self.assertTrue(0 <= style["green_reserve"] < 1, name)

    def test_each_style_fits_its_own_height_limit_at_its_cap(self):
        shared, styles = load_styles()
        for name, style in styles.items():
            # one hectare of buildable ground at the cap, with the green reserve taken off
            residents = np.array([style["cap"] * (1 - style["green_reserve"])])
            floors = floors_needed(residents, np.array([1.0]), style, shared, floor_m2=40.0)
            self.assertLessEqual(floors[0], style["max_floors"], name)

    def test_cap_gives_way_to_the_height_limit_where_people_have_more_floor(self):
        shared, styles = load_styles()
        for name, style in styles.items():
            self.assertIs(fit_height_limit(style, shared, 40.0), style, name)  # Japan: the caps of the file stand
            fitted = fit_height_limit(style, shared, 62.4)  # United States
            self.assertLess(fitted["cap"], style["cap"], name)
            self.assertEqual(fitted["cap_of_style"], style["cap"], name)
            residents = np.array([fitted["cap"] * (1 - style["green_reserve"])])
            self.assertLessEqual(floors_needed(residents, np.array([1.0]), fitted, shared, 62.4)[0], style["max_floors"], name)
        self.assertEqual(fit_height_limit(styles["compact"], shared, 62.4)["cap"], 320)  # 8 x 0.5 x 0.5 x 10,000 / 62.4


class Floors(unittest.TestCase):
    def test_eixample_like_block(self):
        style = {"green_reserve": 0.0, "site_coverage": 0.5}
        shared = {"residential_share": 0.5}
        # 350 residents x 40 m2 = 14,000 m2 of floor on 10,000 x 0.5 x 0.5 = 2,500 m2 of footprint: 5.6 -> 6 storeys
        self.assertEqual(floors_needed(np.array([350.0]), np.array([1.0]), style, shared, 40.0)[0], 6)

    def test_no_ground_no_floors(self):
        style = {"green_reserve": 0.0, "site_coverage": 0.5}
        self.assertEqual(floors_needed(np.array([100.0]), np.array([0.0]), style, {"residential_share": 0.5}, 40.0)[0], 0)

    def test_exact_storeys_are_not_rounded_up(self):
        style = {"green_reserve": 0.0, "site_coverage": 0.5}
        # 125 x 40 = 5,000 m2 on 2,500 m2: exactly 2 storeys
        self.assertEqual(floors_needed(np.array([125.0]), np.array([1.0]), style, {"residential_share": 0.5}, 40.0)[0], 2)


class Geometry(unittest.TestCase):
    def test_cell_polygon_is_a_closed_ring_of_one_cell(self):
        transform = rasterio.Affine(0.001, 0, 133.0, 0, -0.001, 34.0)
        ring = cell_polygon(transform, 2, 3)[0]
        self.assertEqual(ring[0], ring[-1])
        self.assertEqual(ring[0], [133.003, 33.998])
        self.assertEqual(ring[2], [133.004, 33.997])


class Measures(unittest.TestCase):
    def test_each_cell_gets_the_measure_of_its_largest_zone(self):
        shared, _ = load_styles()
        zero = np.zeros(6)
        shares = {h: zero.copy() for h in shared["measures"]["order"]}
        shares["flood_river"][0] = 0.9                                   # river flood plain
        shares["flood_coast"][1] = 0.8                                   # storm-tide land
        shares["liquefaction"][2] = 1.0                                  # old fill, inland
        shares["liquefaction"][3], shares["flood_coast"][3] = 1.0, 0.2   # old fill the coastal flood also reaches
        shares["landslide"][4], shares["wildfire"][4] = 0.7, 0.6         # slope: the larger share wins
        shares["wildfire"][5] = 0.3                                      # under min_share: the style's own use
        hazard, measure = measures_for(shares, shared["measures"])
        self.assertEqual(hazard.tolist(), ["flood_river", "flood_coast", "liquefaction", "liquefaction", "landslide", ""])
        self.assertEqual(measure.tolist(), ["wetland and pond chain", "tidal marsh", "groundwater canals and ponds", "salt marsh",
                                            "root forest with terraces", ""])

    def test_equal_shares_go_to_the_earlier_hazard_of_the_order(self):
        shared, _ = load_styles()
        shares = {h: np.zeros(1) for h in shared["measures"]["order"]}
        shares["flood_river"][0] = shares["liquefaction"][0] = 1.0
        self.assertEqual(measures_for(shares, shared["measures"])[0].tolist(), ["flood_river"])

    def test_every_measure_names_its_source(self):
        shared, _ = load_styles()
        for name, entry in shared["measures"]["by_hazard"].items():
            self.assertTrue(entry["measure"] and entry["what"] and entry["source"].startswith("docs/"), name)

if __name__ == "__main__":
    unittest.main()


class BuiltOfPlan(unittest.TestCase):
    """#i98: the footprint after the plan stays physical and never exceeds the solver's own figure."""

    SHARED = {"residential_share": 0.5}
    STYLE = {"green_reserve": 0.1, "site_coverage": 0.5}

    def inputs(self):
        # cell 0 empties; cell 1 is a port cell (2 residents, 2,000 m2) that takes 160; cell 2 stays; cell 3 is
        # industry without residents; cell 4 is open ground that takes 40
        return {"today": np.array([200.0, 2.0, 100.0, 0.0, 0.0]), "built": np.array([8000.0, 2000.0, 4000.0, 9000.0, 0.0]),
                "homes_ha": np.array([0.6, 0.6, 0.6, 0.0, 0.4]), "area_ha": np.full(5, 0.67)}

    def test_new_homes_add_at_most_the_footprint_of_the_styles_blocks(self):
        import rehousing
        from designer import built_of_plan

        inputs = self.inputs()
        plan = np.array([0.0, 162.0, 100.0, 0.0, 40.0])
        after = built_of_plan(inputs, plan, self.STYLE, self.SHARED)
        solver = rehousing.built_after(inputs["today"], plan, inputs["built"], "v2")
        self.assertGreater(solver[1], 20 * 6700)  # the solver's figure: 160 arrivals x 1,000 m2 each
        self.assertAlmostEqual(after[0], 0.0)
        self.assertAlmostEqual(after[1], 2000.0 + 0.6 * 10_000 * 0.9 * 0.5 * 0.5)  # what stays plus one block footprint
        self.assertAlmostEqual(after[2], 4000.0)
        self.assertAlmostEqual(after[3], 9000.0)  # more than the cell today: kept, not cut
        self.assertAlmostEqual(after[4], 0.4 * 10_000 * 0.9 * 0.5 * 0.5)
        self.assertTrue(np.all(after <= solver + 1e-9))
        self.assertTrue(np.all(after <= np.maximum(inputs["built"], inputs["area_ha"] * 10_000) + 1e-9))
