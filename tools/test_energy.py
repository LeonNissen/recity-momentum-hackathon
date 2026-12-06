"""Tests of tools/energy.py on small made-up grids; no toolkit file is read."""

import unittest
from pathlib import Path

import numpy as np
from rasterio import Affine

import citybench
import energy


def constants() -> dict:
    return energy.load_constants()


def toy_bands(shape=(6, 6)) -> dict:
    """A city of 36 cells: all grassland, flat, no hazard, no biomass, 10 residents and 1,000 m2 built per cell."""
    zeros, ones = np.zeros(shape), np.ones(shape)
    bands = {"population": ones * 10, "built_surface": ones * 1000, "slope": zeros.copy(), "biomass": zeros.copy(),
             "solar_pvout": ones * 4.0, "wind_speed_100m": ones * 7.0, "cooling_degree_days": ones * 1000.0}
    for band in citybench.ZONE_BANDS.values():
        bands[band] = zeros.copy()
    for name in ("tree cover", "water", "wetland", "mangroves", "built-up", "cropland", "bare", "shrubland"):
        bands[f"land_cover:{name}"] = zeros.copy()
    bands["land_cover:grassland"] = ones.copy()
    return bands


TRANSFORM = Affine(0.001, 0, 10.0, 0, -0.001, 35.0)


class Models(unittest.TestCase):
    def test_constants_have_a_status_and_sourced_ones_a_url(self):
        entries = constants()
        self.assertGreaterEqual(len(entries), 15)
        for name, entry in entries.items():
            self.assertIn(entry["status"], ("sourced", "derived", "assumption", "toolkit"), name)
            self.assertTrue(entry["source"], name)

    def test_solar_shape_sums_to_one_and_is_dark_at_night(self):
        shape = energy.solar_shape(35.0)
        self.assertAlmostEqual(shape.sum(), 1.0, places=9)
        self.assertEqual(shape[0], 0.0)
        self.assertIn(int(np.argmax(shape)), (11, 12))  # the hour before noon and the hour after are equal

    def test_cooling_shape_gives_the_design_degree_days(self):
        shape, degree_days = energy.cooling_shape(31.0, 8.0, 18.0)
        self.assertAlmostEqual(degree_days, 13.0, places=6)
        self.assertAlmostEqual(shape.sum(), 1.0, places=9)
        self.assertIn(int(np.argmax(shape)), (14, 15))  # hours 14 to 15 and 15 to 16 tie

    def test_wind_capacity_factor_rises_with_speed_and_stays_below_one(self):
        factor = energy.wind_capacity_factor(np.array([3.0, 6.0, 9.0]), 4.0, 9.8, 25.0)
        self.assertTrue(factor[0] < factor[1] < factor[2] < 1.0)
        self.assertTrue(0.2 < factor[1] < 0.45, factor[1])

    def test_battery_without_sun_holds_the_whole_load_plus_losses(self):
        load, solar = np.full(10, 2.0), np.zeros(10)
        sized = energy.battery_for_cut(load, solar, round_trip=0.81)  # discharging loses 10%
        self.assertAlmostEqual(sized["energy_mwh"], 20.0 / 0.9, places=4)
        self.assertAlmostEqual(sized["power_mw"], 2.0, places=4)
        self.assertEqual(sized["served_by_solar_directly"], 0.0)

    def test_battery_is_zero_when_the_sun_covers_every_hour(self):
        sized = energy.battery_for_cut(np.full(5, 1.0), np.full(5, 3.0), round_trip=0.85)
        self.assertAlmostEqual(sized["energy_mwh"], 0.0, places=6)

    def test_battery_recharges_from_surplus_sun(self):
        # night, day with surplus, night: the surplus refills what the first night took
        load = np.array([1.0, 1.0, 1.0, 1.0])
        solar = np.array([0.0, 5.0, 5.0, 0.0])
        sized = energy.battery_for_cut(load, solar, round_trip=1.0)
        self.assertAlmostEqual(sized["energy_mwh"], 1.0, places=5)


class Ground(unittest.TestCase):
    def test_each_rule_takes_ground_out(self):
        bands = toy_bands()
        area = np.ones((6, 6))
        bands[citybench.ZONE_BANDS["flood_coast"]][0, :] = 1.0     # a flood row
        bands["slope"][1, :] = 10.0                                 # a steep row
        bands["land_cover:tree cover"][2, :] = 0.5                  # a row with trees
        bands["land_cover:grassland"][2, :] = 0.5
        bands["biomass"][3, :] = 3.0                                # a row with biomass
        bands["biomass"][4, 0] = np.nan                             # one cell with no biomass value
        protected = np.zeros((6, 6), dtype=bool)
        protected[5, :3] = True
        keep, usable, funnel = energy.eligible_ground(bands, area, protected, 1.72, 0.0)
        self.assertEqual(int(keep.sum()), 5 + 3)  # row 4 without its gap, half of row 5
        self.assertAlmostEqual(usable.sum(), 8.0)
        self.assertEqual(funnel["open_ground_in_city_ha"], 33.0)
        keep_loose, _, _ = energy.eligible_ground(bands, area, protected, 1.72, 5.0)
        self.assertEqual(int(keep_loose.sum()), 8 + 6)
        keep_no_flood_rule, _, _ = energy.eligible_ground(bands, area, protected, 1.72, 0.0, hazards=("landslide",))
        self.assertEqual(int(keep_no_flood_rule.sum()), 8 + 6)

    def test_fields_are_grouped_and_small_ones_dropped(self):
        keep = np.zeros((6, 6), dtype=bool)
        keep[0:2, 0:2] = True   # 4 cells
        keep[5, 5] = True       # 1 cell
        labels, count = energy.fields_from_cells(keep, keep * 1.0, min_ha=2.0)
        self.assertEqual(count, 1)
        self.assertEqual(int((labels == 1).sum()), 4)
        self.assertEqual(labels[5, 5], 0)


class City(unittest.TestCase):
    def test_numbers_of_a_toy_city(self):
        bands, area = toy_bands(), np.ones((6, 6))
        result = energy.size_city(bands, area, TRANSFORM, None, constants(), "US", substations=[(10.003, 34.997)])
        c = constants()
        residents = 360.0
        cooling_gwh = residents * 62.4 * 1000 * c["cooling_kwh_th_per_m2_cdd"]["value"] / c["ac_seasonal_cop"]["value"] / 1e6
        self.assertAlmostEqual(result["demand"]["cooling_electricity_gwh_per_year"], cooling_gwh, places=9)
        roof_mwp = 36 * 1000 * 0.32 * 0.2 / 1000
        self.assertAlmostEqual(result["rooftop"]["mwp"], roof_mwp, places=9)
        self.assertAlmostEqual(result["rooftop"]["gwh_per_year"], roof_mwp * 4.0 * 365 / 1000, places=9)
        self.assertEqual(result["rooftop"]["mwp_outside_flood_zones"], result["rooftop"]["mwp"])
        self.assertEqual(result["ground_solar"]["fields"], 1)
        self.assertAlmostEqual(result["ground_solar"]["ha"], 36.0)
        self.assertAlmostEqual(result["ground_solar"]["mwp"], 36 * 0.86, places=6)
        self.assertLess(result["field_list"][0]["substation_km"], 0.1)
        self.assertEqual(result["wind"]["mw"], 0.0)  # people live in every cell, so the setback takes all of it
        self.assertEqual(result["green"]["biomass_after_mgc"], result["green"]["biomass_today_mgc"])
        self.assertGreater(result["storage"]["energy_mwh"], 0.0)

    def test_roofs_in_a_flood_zone_do_not_feed_the_battery_case(self):
        bands, area = toy_bands(), np.ones((6, 6))
        bands["flood_river:in_zone"][:3, :] = 1.0
        result = energy.size_city(bands, area, TRANSFORM, None, constants(), "US")
        self.assertAlmostEqual(result["rooftop"]["mwp_outside_flood_zones"], result["rooftop"]["mwp"] / 2, places=9)

    def test_wind_is_sited_where_nobody_lives(self):
        bands = toy_bands((30, 30))
        bands["population"][:] = 0.0
        bands["population"][0, 0] = 5.0
        result = energy.size_city(bands, np.ones((30, 30)), TRANSFORM, None, constants(), "US")
        self.assertGreater(result["wind"]["mw"], 0.0)
        self.assertLess(result["wind"]["of_it_outside_setback_ha"], 900.0)
        self.assertTrue(0.2 < result["wind"]["capacity_factor"] < 0.6)

    def test_receipts_carry_every_headline_once(self):
        bands, area = toy_bands(), np.ones((6, 6))
        result = energy.size_city(bands, area, TRANSFORM, None, constants(), "US")
        result["key"] = "toy"
        shown, to_log, fields = energy.receipts(result)
        keys = [key for key, _, _ in to_log]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(shown["rooftop_mwp"]["receipt"], "toy.energy.rooftop_mwp")
        self.assertEqual(fields[0]["mwp"]["receipt"], "toy.energy.field1.mwp")

    def test_unknown_country_is_an_error_not_a_guess(self):
        bands, area = toy_bands(), np.ones((6, 6))
        with self.assertRaises(KeyError):
            energy.size_city(bands, area, TRANSFORM, None, constants(), "XX")


class Files(unittest.TestCase):
    def test_footprint_area_of_a_square_with_a_hole(self):
        import json
        import tempfile

        d = 0.001  # degrees
        outer = [[0, 0], [d, 0], [d, d], [0, d], [0, 0]]
        hole = [[0, 0], [d / 2, 0], [d / 2, d / 2], [0, d / 2], [0, 0]]
        doc = {"features": [{"geometry": {"type": "Polygon", "coordinates": [outer, hole]}}]}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "b.geojson"
            path.write_text(json.dumps(doc))
            area = energy.footprint_area_m2(path)
        self.assertAlmostEqual(area, 0.75 * 111.320 * 111.132, delta=0.01)


if __name__ == "__main__":
    unittest.main()
