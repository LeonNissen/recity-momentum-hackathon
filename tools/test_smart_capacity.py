"""Independent edge cases for the fixed-site Smart metrics (#i129)."""

import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

import numpy as np
from shapely.geometry import box, mapping

import smart_capacity as smart


class Capacity(unittest.TestCase):
    def test_clipping_duplicate_exports_and_empty_sites(self):
        # Local rectangles in degree coordinates; known area scale independent of the implementation.
        cells = [box(0, 0, 0.001, 0.001), box(0.001, 0, 0.002, 0.001), box(1, 1, 1.001, 1.001)]
        sites = [{"id": f"S{i}", "geometry": {"coordinates": [0, 0]}} for i in range(3)]
        building = {"type": "Feature", "id": "crosses-boundary", "properties": {"num_floors": 2},
                    "geometry": mapping(box(0.0005, 0.0002, 0.0015, 0.0008))}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "buildings.json"
            path.write_text(json.dumps({"features": [building]}))
            out = smart.capacities(sites, cells, [path, path], root)
        expected_area = 0.0005 * 0.0006 * smart.SCALE.prod()
        self.assertAlmostEqual(out[0]["footprint_m2"], expected_area)
        self.assertAlmostEqual(out[1]["footprint_m2"], expected_area)
        self.assertEqual(len(out[0]["buildings"]), 1)
        self.assertEqual(out[0]["capacity_persons"], int(expected_area * 2 * 0.5 / 4.5))
        self.assertEqual(out[2]["capacity_persons"], 0)
        self.assertIn("no building", out[2]["status"])

    def test_courtyard_is_not_available_floor_space(self):
        outer = box(0, 0, 0.001, 0.001)
        courtyard = box(0.0002, 0.0002, 0.0008, 0.0008)
        building = {"type": "Feature", "id": "courtyard", "properties": {},
                    "geometry": mapping(outer.difference(courtyard))}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "buildings.json"
            path.write_text(json.dumps({"features": [building]}))
            sites = [{"id": "S", "geometry": {"coordinates": [0, 0]}}]
            out = smart.capacities(sites, [outer], [path], root)[0]
        self.assertAlmostEqual(out["footprint_m2"], (0.001**2 - 0.0006**2) * smart.SCALE.prod())
        self.assertEqual(out["buildings"][0]["floors"], 1)

    def test_floor_fields_and_fallback_are_explicit(self):
        self.assertEqual(smart.exposure.floors({"num_floors": 4, "height_m": 99}), 4)
        self.assertEqual(smart.exposure.floors({"height_m": 9}), 3)
        self.assertEqual(smart.exposure.floors({}), 1)


class Movers(unittest.TestCase):
    def test_same_mover_cohort_existing_today_and_proposed_after(self):
        today, plan = np.array([100., 20., 0.]), np.array([50., 20., 50.])
        points = np.array([[0., 0.], [1000., 0.], [2000., 0.]])
        existing, proposed = np.array([[0., 0.]]), np.array([[2500., 0.]])
        out = smart.mover_access(today, plan, points, existing, proposed)
        self.assertEqual(out["movers"], 50)
        self.assertEqual(out["share_old"], 1)
        self.assertEqual(out["share_new"], 1)  # inclusive 500 m
        self.assertEqual(out["new_home_near_existing"], 0)
        # Nonmovers at 1000 m do not enter the numerator or denominator.
        out = smart.mover_access(today, plan, points, existing, np.array([[2600., 0.]]))
        self.assertEqual(out["share_new"], 0)  # retain an unfavourable outcome

    def test_duplicate_stops_do_not_double_count_and_empty_set_is_uncovered(self):
        points = np.array([[0., 0.], [501., 0.]])
        np.testing.assert_array_equal(smart.within(points, np.array([[0., 0.], [0., 0.]]), 500), [True, False])
        self.assertFalse(smart.within(points, np.empty((0, 2)), 500).any())

    def test_calendar_and_exceptions_exclude_future_only_service(self):
        base = {"monday": "1", "tuesday": "0", "wednesday": "0", "thursday": "0", "friday": "0", "saturday": "0", "sunday": "0"}
        calendar = [{**base, "service_id": "now", "start_date": "20260101", "end_date": "20261231"},
                    {**base, "service_id": "future", "start_date": "20270101", "end_date": "20271231"}]
        self.assertEqual(smart.active_services(calendar, [], date(2026, 12, 6)), {"now"})
        exceptions = [{"service_id": "now", "date": "20261130", "exception_type": "2"},
                      {"service_id": "special", "date": "20261206", "exception_type": "1"}]
        self.assertEqual(smart.active_services(calendar, exceptions, date(2026, 12, 6)), {"special"})


class Written(unittest.TestCase):
    @unittest.skipUnless((smart.ROOT / smart.OUTPUT).exists(), "capacity output not written")
    def test_every_fixed_site_once_and_unique_capacity_total(self):
        result = json.loads((smart.ROOT / smart.OUTPUT).read_text())
        source = json.loads((smart.ROOT / smart.SHELTERS).read_text())
        self.assertEqual([s["id"] for s in result["sites"]], [s["id"] for s in source["features"]])
        self.assertEqual(len(result["sites"]), len(source["features"]))
        self.assertEqual(result["shelters"]["capacity_within_800m_of_zone"],
                         sum(s["capacity_persons"] for s in result["sites"] if s["within_800m_of_zone_residents"]))
        shown = json.loads((smart.ROOT / "results/numbers.json").read_text())
        self.assertAlmostEqual(result["transport"]["movers"], shown["moved"]["value"], delta=1)
        self.assertAlmostEqual(result["shelters"]["zone_residents"], shown["shelters"]["stay"]["value"], delta=1)
        if not result["shelters"]["zone_residents"]:
            self.assertIsNone(result["shelters"]["places_per_zone_resident"])


if __name__ == "__main__":
    unittest.main()
