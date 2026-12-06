"""Small adversarial GIS cases for the functional exposure audit (#i150)."""

import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import rasterio
from shapely.geometry import Point, box, mapping

sys.path.insert(0, str(Path(__file__).resolve().parent))
import functional_exposure as audit  # noqa: E402


def feature(ident, geometry, **tags):
    return {"id": ident, "geometry": mapping(geometry), "properties": {"tags": tags, "source": ident}}


class FunctionalExposure(unittest.TestCase):
    def test_changed_source_rerun_retires_only_its_own_superseded_receipt(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "source.txt"
            source.write_text("old plan")
            result = {"style": "compact_sponge", "rows": {"river": {"school": {"inventory": 1}}},
                      "sources": ["source.txt"], "plan": {"residents": 10, "moved": 1, "residents_in_zones": {}},
                      "outside_city_groups_excluded": 0}
            first = audit.log_result(root, result)
            foreign = audit.calllog.make_own_record(root, step="another tool", sources=["source.txt"],
                numbers=audit.own_numbers(result), writer="another session")
            source.write_text("revised plan")
            result["rows"]["river"]["school"]["inventory"] = 2
            latest = audit.log_result(root, result)
            self.assertFalse((root / "data/calls" / f"{first['id']}.json").exists())
            self.assertTrue((root / "data/calls" / f"{latest['id']}.json").is_file())
            self.assertTrue((root / "data/calls" / f"{foreign['id']}.json").is_file())

    def test_classifier_excludes_clinics_marinas_bus_terminals_and_nonarterial_bridges(self):
        for tags in ({"healthcare": "clinic"}, {"leisure": "marina"}, {"name": "Bus Terminal"},
                     {"name": "Terminal 18 Park", "leisure": "park"},
                     {"industrial": "port", "leisure": "marina"},
                     {"industrial": "port", "man_made": "pier"},
                     {"name": "Terminal 5 Access Ramp", "highway": "primary_link"},
                     {"bridge": "yes", "highway": "residential"}):
            self.assertEqual(audit.classify(tags), [])
        self.assertEqual(audit.classify({"amenity": "hospital", "healthcare": "hospital"}), ["hospital"])
        self.assertEqual(audit.classify({"amenity": "doctors", "healthcare": "doctor", "beds": "413", "emergency": "yes"}), ["hospital"])
        self.assertEqual(audit.classify({"name": "Terminal 18"}), ["port"])
        self.assertEqual(audit.classify({"man_made": "storage_tank", "substance": "water"}), [])

    def test_auxiliary_water_works_are_not_counted_as_treatment_plants(self):
        self.assertEqual(audit.classify({"man_made": "wastewater_plant", "name": "North Beach Pump Station"}), ["wastewater_aux"])
        self.assertEqual(audit.classify({"man_made": "wastewater_plant", "name": "West Point Treatment Plant"}), ["wastewater"])
        self.assertEqual(audit.classify({"man_made": "water_works", "name": "Interbay Pump Station"}), ["water_aux"])
        self.assertEqual(audit.classify({"man_made": "wastewater_plant", "name": "CSO Control Facility"}), ["wastewater_unspecified"])

    def test_toolkit_null_name_and_numeric_id_do_not_invoke_osm_classifier(self):
        f = feature(123, Point(1, 1), name=None)
        f["properties"]["classes"] = ["substation"]
        result = audit.inventory([f])
        self.assertEqual(result[0]["class"], "substation")
        self.assertEqual(result[0]["name"], "")

    def test_campus_node_is_not_a_second_hospital_but_distinct_named_school_survives(self):
        features = [feature("way/1", box(0, 0, 2, 2), amenity="school", name="One"),
                    feature("node/1", Point(1, 1), amenity="school", name="One"),
                    feature("node/2", Point(1.1, 1.1), amenity="school", name="Two")]
        result = audit.inventory(features)
        self.assertEqual(len(result), 2)
        self.assertEqual(sorted(len(s["ids"]) for s in result), [1, 2])

    def test_bridge_segments_group_only_nearby_matching_name(self):
        from shapely.geometry import LineString
        ways = [feature("way/1", LineString([(0, 0), (0.001, 0)]), highway="primary", bridge="yes", name="A"),
                feature("way/2", LineString([(0.001, 0), (0.002, 0)]), highway="primary", bridge="yes", name="A"),
                feature("way/3", LineString([(0.01, 0), (0.011, 0)]), highway="primary", bridge="yes", name="A"),
                feature("way/4", LineString([(0.001, 0), (0.002, 0)]), highway="primary", bridge="yes", name="B")]
        result = audit.inventory(ways)
        self.assertEqual(len(result), 3)
        self.assertEqual(sorted(len(s["ids"]) for s in result), [1, 1, 2])

    def test_any_touch_preserves_partial_zone_and_unknown_is_not_safe(self):
        transform = rasterio.Affine(1, 0, 0, 0, -1, 3)
        bands = {b: np.zeros((3, 3)) for b in audit.citybench.ZONE_BANDS.values()}
        bands["landslide:in_zone"][0, 0] = 0.01
        bands["landslide:in_zone"][0, 1] = np.nan
        inside = np.ones((3, 3), bool)
        result = audit.measure(box(0.1, 2.1, 1.9, 2.9), bands, transform, inside)
        self.assertTrue(result["hazards"]["landslide"]["exposed"])
        self.assertEqual(result["hazards"]["landslide"]["unknown_cells"], 1)
        self.assertEqual(result["city_cells"], 2)
        self.assertEqual(audit.measure(Point(8, 8), bands, transform, inside)["city_cells"], 0)

    def test_points_small_polygons_and_city_clip(self):
        transform = rasterio.Affine(1, 0, 0, 0, -1, 3)
        bands = {b: np.ones((3, 3)) for b in audit.citybench.ZONE_BANDS.values()}
        inside = np.ones((3, 3), bool)
        inside[0, 0] = False
        for geom in [Point(1.5, 2.5), box(1.4, 2.4, 1.6, 2.6)]:
            self.assertEqual(audit.measure(geom, bands, transform, inside)["city_cells"], 1)
        self.assertEqual(audit.measure(Point(.5, 2.5), bands, transform, inside)["city_cells"], 0)

    def test_empty_residential_cell_never_moves_a_facility(self):
        site = {"id": "hospital:way/1", "geometry": Point(1, 1)}
        status, geom = audit.disposition(site, {})
        self.assertEqual(status, "undecided")
        self.assertTrue(geom.equals(site["geometry"]))
        with self.assertRaisesRegex(ValueError, "explicit destination"):
            audit.disposition(site, {site["id"]: {"status": "moved with residents", "source": "plan"}})
        with self.assertRaisesRegex(ValueError, "source"):
            audit.disposition(site, {site["id"]: {"status": "stays"}})
        status, geom = audit.disposition(site, {site["id"]: {"status": "moved with residents", "source": "plan",
                                                          "after_geometry": mapping(Point(2, 2))}})
        self.assertEqual(status, "moved with residents")
        self.assertTrue(geom.equals(Point(2, 2)))


if __name__ == "__main__":
    unittest.main()
