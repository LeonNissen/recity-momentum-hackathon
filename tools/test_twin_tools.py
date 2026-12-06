"""Tests for build_twin_data.py and log_session_calls.py (no toolkit, no network)."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import build_twin_data as build  # noqa: E402
import log_session_calls as session  # noqa: E402


class CityOfArea(unittest.TestCase):
    def test_building_use_export_copies_planning_data_and_rejects_a_changed_ledger(self):
        import hashlib

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            folder = root / "data/building-uses"
            folder.mkdir(parents=True)
            output = root / "public"
            output.mkdir()
            ledger = folder / "seattle-compact_sponge.csv"
            ledger.write_text("id,planning_use_class\na,nonoccupied_restricted_asset\n")
            source = folder / "seattle-compact_sponge.json"
            source.write_text(json.dumps({"style": "compact_sponge", "ledger": str(ledger.relative_to(root)),
                "ledger_sha256": hashlib.sha256(ledger.read_bytes()).hexdigest()}))
            exported = build.build_building_uses(root, {"id": "seattle"}, output)
            self.assertTrue(exported["planning_only"])
            self.assertEqual((output / "building-uses.csv").read_bytes(), ledger.read_bytes())
            self.assertEqual((output / "building-uses.json").read_bytes(), source.read_bytes())
            ledger.write_text("changed")
            with self.assertRaisesRegex(ValueError, "ledger differs"):
                build.build_building_uses(root, {"id": "seattle"}, output)

    def test_boundary_ref(self):
        self.assertEqual(build.city_of({"shapes_ref": "373614c6f34c6fc9"})["id"], "kochi")

    def test_seattle_is_a_city_of_the_twin(self):
        self.assertEqual(build.city_of({"shapes_ref": "c5eb1ec14f218590"})["id"], "seattle")
        self.assertEqual(build.city_of({"point": [-122.3321, 47.6062], "buffer_km": 2})["id"], "seattle")

    def test_a_boundary_grid_beats_a_wider_box(self):
        def grid(area, cells):
            return {"tool": "export_grid", "arguments": {"area": area},
                    "response": {"call_id": "x", "payload": {"cell_m": 100, "width": cells, "height": cells}}}
        box = grid({"bbox": [-123.0, 46.7, -121.5, 48.0]}, 800)
        city = grid({"shapes_ref": "c5eb1ec14f218590"}, 200)
        features = {"tool": "export_features", "arguments": {"area": {"shapes_ref": "c5eb1ec14f218590"}}}
        self.assertEqual(sorted([city, box, features], key=build.twin_grid_order), [features, box, city])

    def test_a_whole_city_model_run_becomes_one_picture_with_its_finds(self):
        import rasterio
        from rasterio.transform import from_bounds
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "bonus_model/results/testcity"
            (folder / "pred").mkdir(parents=True)
            (folder / "finds").mkdir()
            for column, code in enumerate([0, 3]):  # a green tile west, a water tile east
                west = 10.0 + 0.1 * column
                for year in ("2021", "2025"):
                    with rasterio.open(folder / f"pred/testcity_r0c{column}_{year}.tif", "w", driver="GTiff", width=10,
                                       height=10, count=1, dtype="uint8", crs="EPSG:4326", nodata=255,
                                       transform=from_bounds(west, 50.0, west + 0.1, 50.1, 10, 10)) as dst:
                        dst.write(np.full((1, 10, 10), code, dtype=np.uint8))
            (folder / "metrics.json").write_text(json.dumps({"pooled": {
                "2021": {"scene_date": "2021-09-24", "scene_call_id": "abc", "accuracy": 0.83, "precision": {"green": 0.9591}}}}))
            (folder / "finds/testcity_001.jpg").write_bytes(b"jpg")
            (folder / "finds.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": [
                {"type": "Feature", "geometry": None, "properties": {"id": "testcity-001", "class": "green", "chip": "finds/testcity_001.jpg"}}]}))
            out = root / "out"
            out.mkdir()
            model = build.build_model(root, {"id": "testcity"}, out)
            self.assertEqual(model["tiles"], 2)
            self.assertEqual(model["default_year"], "2021")
            self.assertEqual([year["year"] for year in model["years"]], ["2021", "2025"])
            first = model["years"][0]
            self.assertEqual((first["cells"], first["shares"]["green"], first["shares"]["water"]), (200, 0.5, 0.5))
            self.assertEqual((first["scene_call_id"], first["accuracy"], first["precision"]), ("abc", 0.83, {"green": 0.959}))
            self.assertAlmostEqual(model["bbox"][0], 10.0)
            self.assertAlmostEqual(model["bbox"][2], 10.2)
            self.assertEqual(model["finds"]["count"], 1)
            self.assertEqual(model["finds"]["by_class"], {"green": 1})
            self.assertTrue((out / "model_2021.png").is_file())
            self.assertTrue((out / "finds/testcity_001.jpg").is_file())
            copied = json.loads((out / "model_finds.geojson").read_text())
            self.assertEqual(copied["features"][0]["properties"]["chip"], "testcity/finds/testcity_001.jpg")

    def test_styles_of_a_city_are_listed_with_their_cells(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "data/styles"
            folder.mkdir(parents=True)
            (folder / "testcity.json").write_text(json.dumps({
                "styles": {"sponge": {"title": "Sponge city", "idea": "wet"}, "ghost": {"title": "No file"}},
                "designs": [{"design": "sponge", "moved": 12.0, "mean_move_km": 0.8,
                             "hazards": {"flood_river": {"residents_today": 9.0, "residents": 1.0, "built_m2": 5}}}]}))
            cell = {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 0]]]}
            (folder / "testcity-sponge.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": [
                {"type": "Feature", "geometry": cell, "properties": {"kind": "new homes", "residents": 57.4, "floors": 5, "height_m": 15.0}},
                {"type": "Feature", "geometry": cell, "properties": {"kind": "new homes", "residents": 10.0, "floors": 3, "height_m": 9.0}},
                {"type": "Feature", "geometry": cell, "properties": {"kind": "wetland", "flood_share": 0.7}}]}))
            out = root / "out"
            out.mkdir()
            styles = build.build_styles(root, {"id": "testcity"}, out)
            self.assertEqual([style["id"] for style in styles], ["sponge"])
            style = styles[0]
            self.assertEqual(style["cells"], {"new homes": 2, "wetland": 1})
            self.assertEqual((style["max_floors"], style["residents_in_new_homes"], style["moved"]), (5, 67, 12.0))
            self.assertEqual(style["hazards"], {"flood_river": {"residents_today": 9.0, "residents": 1.0}})
            self.assertTrue((out / "style_sponge.geojson").is_file())
            self.assertEqual(build.build_styles(root, {"id": "nowhere"}, out), [])

    def test_roof_picture_is_one_colour_with_more_alpha_for_more_kwp(self):
        picture = build.roof_picture(np.array([[0.0, 50.0, 100.0, 400.0, np.nan]]), 100.0)
        self.assertEqual(picture[3].tolist(), [[0, 147, 255, 255, 0]])
        self.assertEqual(picture[:3, 0, 2].tolist(), build.ROOF_COLOR)
        self.assertEqual(picture[:3, 0, 0].tolist(), [0, 0, 0])

    def test_a_city_without_energy_sizing_has_no_energy_layer(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(build.build_energy(Path(tmp), {"id": "seattle"}, Path(tmp)))

    def test_frame_models_export_both_sides_and_reject_missing_overlays(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "data/hazards/scenario"
            (folder / "frames").mkdir(parents=True)
            (folder / "frames/today.png").write_bytes(b"png")
            (folder / "frames/plan.png").write_bytes(b"png")
            manifest = {"label": "Own loss proxy, no wave propagation", "kind": "own model",
                        "assumptions": ["unknown building types"], "check": {"mass": "not applicable"},
                        "frames": [{"label": "1x map", "overlay": "frames/today.png", "overlay_plan": "frames/plan.png",
                                    "residents_affected_today": 5, "residents_affected_plan": 3}], "bounds": [1, 2, 3, 4]}
            (folder / "earthquake_loss.json").write_text(json.dumps(manifest))
            out = root / "out"
            out.mkdir()
            sim = build.build_sims(root, {"id": "scenario"}, out)["earthquake_loss"]
            self.assertEqual(sim["frames"][0]["file_plan"], "scenario/sim/plan.png")
            self.assertEqual(sim["frames"][0]["residents_affected_plan"], 3)
            self.assertEqual(sim["assumptions"], manifest["assumptions"])
            self.assertTrue((out / "sim/today.png").is_file())
            manifest["frames"][0]["overlay_plan"] = "frames/missing.png"
            (folder / "earthquake_loss.json").write_text(json.dumps(manifest))
            with self.assertRaises(FileNotFoundError):
                build.build_sims(root, {"id": "scenario"}, out)

    def test_simulations_are_listed_with_their_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "data/hazards/testcity"
            (folder / "img").mkdir(parents=True)
            (folder / "img/river_rp10.png").write_bytes(b"png")
            (folder / "river_flood.json").write_text(json.dumps({
                "kind": "toolkit maps", "receipt_record": "rec1", "bounds": [1, 2, 3, 4],
                "steps": [{"key": "rp10", "return_period_years": 10, "overlay": "img/river_rp10.png",
                           "residents_in_water": 5, "wet_km2": 1.5, "buildings_in_water": 2, "max_depth_m": 3.0}]}))
            (folder / "evacuation_trips_3.json").write_text("{}")
            (folder / "evacuation.json").write_text(json.dumps({
                "kind": "own model", "box": [1, 2, 3, 4], "demand": {"residents_in_zone_in_box": 10, "residents_per_car": 2.5},
                "runs": [{"shelters": 3, "cars": 4, "minutes_until_50_percent_arrived": 1.0, "minutes_until_95_percent_arrived": 2.0,
                          "last_arrival_minutes": 3.0, "shelter_sites": [[1, 2]]},
                         {"shelters": 8, "cars": 4, "minutes_until_50_percent_arrived": 1.0, "minutes_until_95_percent_arrived": 2.0,
                          "last_arrival_minutes": 3.0, "shelter_sites": []}]}))
            out = root / "out"
            out.mkdir()
            sims = build.build_sims(root, {"id": "testcity"}, out)
            self.assertEqual(sorted(sims), ["evacuation", "river"])
            self.assertEqual(sims["river"]["steps"][0]["file"], "testcity/sim/river_rp10.png")
            self.assertEqual((sims["river"]["steps"][0]["label"], sims["river"]["receipt_record"]), ("1 in 10 years", "rec1"))
            self.assertEqual([run["shelters"] for run in sims["evacuation"]["runs"]], [3])  # the 8-shelter paths are missing
            self.assertTrue((out / "sim/river_rp10.png").is_file())
            self.assertIsNone(build.build_sims(root, {"id": "nowhere"}, out))
            agent = root / "response_agent/results/slopecity"
            agent.mkdir(parents=True)
            (agent / "slopes.geojson").write_text('{"type": "FeatureCollection", "features": []}')
            day = {"date": "1997-01-01", "rain_mm": 10.9, "p3_mm": 60.9, "p15_mm": 119.9, "margin_mm": 52.3, "tier": "evacuate",
                   "landslides_recorded": 187, "orders": [], "escalations": 68}
            (agent / "landslide_replay.json").write_text(json.dumps({"event": "1997-01-01", "days": [day]}))
            guardian = build.build_sims(root, {"id": "slopecity"}, out)["guardian"]
            self.assertEqual((guardian["event"], guardian["days"][0]["tier"], "escalations" in guardian["days"][0]),
                             ("1997-01-01", "evacuate", False))
            self.assertTrue((out / "sim/guardian_slopes.geojson").is_file())
            case = {"warning_s": 10.0, "usable_s": 7.0, "finished": ["announce"], "not_finished": ["stop_trains"], "train_speed_at_shaking_kmh": 47.2}
            (agent / "quake.json").write_text(json.dumps({
                "seconds": {"deep": {"title": "Deep quake (like Nisqually)", "report": "quote", "typical": case, "best": case}},
                "docks": {"sites": [{"id": "D01", "lon": 1.0, "lat": 2.0, "residents_within_reach": 5.0, "residents_added": 5.0,
                                     "covered_so_far": 5.0, "flood_coast_share": 0.0}]},
                "liquefaction": {"residents_in_zone_plan": 6.0, "residents_in_zone_today": 81.0}, "report": "USGS",
                "triage": {"cells": 1, "buildings": 2, "buildings_per_day": 500, "days_to_inspect_all": 1.0, "first_cells": []},
                "triage_today": {"cells": 3, "buildings": 4, "buildings_per_day": 500, "days_to_inspect_all": 2.0}}))
            (root / "data/siting").mkdir(parents=True)
            site = {"id": "S01", "lon": 1.0, "lat": 2.0, "residents_within_reach": 9.0, "residents_added": 9.0, "residents_nearest_plan": 4.0}
            (root / "data/siting/slopecity.json").write_text(json.dumps({
                "style": "compact", "residents": 10.0, "settings": {"shelter_reach_m": 800.0, "stop_reach_m": 500.0},
                "shelters": {"sites": [site], "residents_covered_plan": 9.0},
                "stops": {"sites": [{**site, "id": "T01"}], "residents_within_reach_plan": 3.0}}))
            sims = build.build_sims(root, {"id": "slopecity"}, out)
            self.assertEqual([step["label"] for step in sims["quake"]["steps"]], ["Deep quake, typical case", "Deep quake, best case"])
            self.assertEqual((sims["quake"]["steps"][0]["usable_s"], sims["quake"]["triage"]["today"]["buildings"], "first_cells" in sims["quake"]["triage"]["plan"]),
                             (7.0, 4, False))
            self.assertEqual((sims["siting"]["shelters"]["sites"], sims["siting"]["stops"]["sites"], sims["siting"]["shelters"]["zone_residents"]), (1, 1, None))
            points = json.loads((out / "sim/siting_points.json").read_text())["points"]
            self.assertEqual([(p["kind"], p["id"]) for p in points], [("shelter", "S01"), ("stop", "T01")])

    def test_hydraulic_simulations_export_both_water_fields_without_filename_collisions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "data/hazards/testcity"
            out = root / "out"
            out.mkdir()
            for simulation_id in ("physical_river", "physical_coast"):
                for side in ("today", "plan"):
                    image = folder / simulation_id / side / "frame_000.png"
                    image.parent.mkdir(parents=True)
                    image.write_bytes(f"{simulation_id} {side}".encode())
                manifest = {"kind": "own model", "label": "Hydraulic scenario, not a forecast", "bounds": [1, 2, 3, 4],
                            "return_period_years": 500, "assumptions": {"inflow": "assumed"},
                            "check": {"mass_error_fraction": 0.0}, "summary": {"peak_minute_today": 10},
                            "frames": [{"minute": 10, "overlay": f"{simulation_id}/today/frame_000.png",
                                        "overlay_plan": f"{simulation_id}/plan/frame_000.png",
                                        "residents_in_water_today": 20, "residents_in_water_plan": 1}]}
                (folder / f"{simulation_id}.json").write_text(json.dumps(manifest))
            sims = build.build_sims(root, {"id": "testcity"}, out)
            self.assertEqual(sorted(sims), ["physical_coast", "physical_river"])
            for simulation_id, sim in sims.items():
                self.assertEqual(sim["assumptions"], {"inflow": "assumed"})
                self.assertEqual(sim["check"]["mass_error_fraction"], 0.0)
                self.assertEqual(sim["summary"]["peak_minute_today"], 10)
                frame = sim["frames"][0]
                self.assertEqual(frame["residents_in_water_plan"], 1)
                for key, side in (("file", "today"), ("file_plan", "plan")):
                    name = f"{simulation_id}_{side}_000.png"
                    self.assertEqual(frame[key], f"testcity/sim/{name}")
                    self.assertEqual((out / "sim" / name).read_bytes(), f"{simulation_id} {side}".encode())
            (folder / "physical_river/plan/frame_000.png").unlink()
            with self.assertRaises(FileNotFoundError):
                build.build_sims(root, {"id": "testcity"}, out)

    def test_runout_exports_frames_and_evidence_without_changing_source_zone_simulations(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "data/hazards/slides/landslide"
            folder.mkdir(parents=True)
            (folder / "site_central_000.png").write_bytes(b"soil-png")
            frame = {"second": 2, "overlay": "landslide/site_central_000.png", "max_depth_m": 3.5,
                     "max_velocity_m_s": 5.2, "residents_reached_today": 14.7, "residents_reached_plan": 0.1,
                     "buildings_reached_today": 3, "buildings_reached_plan": 0.2, "max_pressure_at_today_buildings_kpa": 54.08}
            manifest = {"label": "Own granular model", "kind": "own model", "bounds": [1, 2, 3, 4],
                        "assumptions": ["Assumed release"], "check": {"mass_error_fraction": 1e-12},
                        "frames": [frame], "state_stack": {"file": "landslide.npz"}, "display_variant": "high"}
            (folder.parent / "landslide_runout.json").write_text(json.dumps(manifest))
            out = root / "out"
            out.mkdir()
            runout = build.build_sims(root, {"id": "slides"}, out)["runout"]
            self.assertEqual(runout["frames"][0]["file"], "slides/sim/site_central_000.png")
            self.assertEqual(runout["frames"][0]["residents_reached_plan"], 0.1)
            self.assertEqual(runout["frames"][0]["buildings_reached_plan"], 0.2)
            self.assertEqual(runout["frames"][0]["max_pressure_at_today_buildings_kpa"], 54.08)
            self.assertEqual(runout["display_variant"], "high")
            self.assertEqual(runout["assumptions"], manifest["assumptions"])
            self.assertEqual(runout["check"], manifest["check"])
            self.assertEqual((out / "sim/site_central_000.png").read_bytes(), b"soil-png")
            self.assertEqual(runout["source"], "data/hazards/slides/landslide_runout.json")
            (folder / "site_central_000.png").unlink()
            with self.assertRaisesRegex(FileNotFoundError, "Runout overlay is missing"):
                build.build_sims(root, {"id": "slides"}, out)
            manifest["frames"] = []
            (folder.parent / "landslide_runout.json").write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, "no runout frames"):
                build.build_sims(root, {"id": "slides"}, out)

    def test_style_cells_say_which_buildings_a_style_replaces(self):
        def cell(west, south, kind):
            east, north = round(west + 0.000898, 6), round(south + 0.000898, 6)
            ring = [[west, north], [east, north], [east, south], [west, south], [west, north]]
            return {"type": "Feature", "geometry": {"type": "Polygon", "coordinates": [ring]}, "properties": {"kind": kind}}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "data/styles").mkdir(parents=True)
            cells = [cell(-122.3, 47.5, "park"), cell(-122.299102, 47.5, "new homes"), cell(-122.291018, 47.508982, "wetland")]
            (root / "data/styles/testcity-compact_sponge.geojson").write_text(json.dumps({"features": cells}))
            styles = build.style_cells(root, {"id": "testcity"})
            style = styles["compact_sponge"]
            self.assertEqual(build.cell_kind(style, -122.2995, 47.5004), 1)
            self.assertEqual(build.cell_kind(style, -122.2986, 47.5004), 2)
            self.assertEqual(build.cell_kind(style, -122.2906, 47.5094), 1)
            self.assertIsNone(build.cell_kind(style, -122.2970, 47.5004))
            self.assertEqual(build.style_cells(root, {"id": "nowhere"}), {})

    def test_box_around_a_centre(self):
        self.assertEqual(build.city_of({"bbox": [9.73, 53.39, 10.33, 53.74]})["id"], "hamburg")

    def test_point_near_a_centre(self):
        self.assertEqual(build.city_of({"point": [-9.14, 38.72], "buffer_km": 2})["id"], "lisbon")

    def test_unknown_places_belong_to_no_city(self):
        self.assertIsNone(build.city_of({"point": [0, 0], "buffer_km": 2}))
        self.assertIsNone(build.city_of({"shapes_ref": "0000000000000000"}))
        self.assertIsNone(build.city_of(None))

    def test_area_kind(self):
        self.assertEqual(build.area_kind({"shapes_ref": "x"}), "boundary")
        self.assertEqual(build.area_kind({"bbox": [0, 0, 1, 1]}), "box")
        self.assertEqual(build.area_kind({"point": [0, 0], "buffer_km": 2}), "circle of 2 km")


class GridOrder(unittest.TestCase):
    @staticmethod
    def grid(time_utc, cell_m, width, height):
        return {"tool": "export_grid", "time_utc": time_utc,
                "response": {"ok": True, "call_id": "c", "payload": {"cell_m": cell_m, "width": width, "height": height}}}

    def test_a_newer_fine_box_does_not_replace_the_whole_city(self):
        whole = self.grid("1", 100, 600, 400)   # 2,400 km2
        box = self.grid("2", 20, 900, 800)      # 288 km2, newer
        other = {"tool": "export_features", "time_utc": "3"}
        ordered = sorted([whole, box, other], key=build.grid_extent_km2)
        self.assertEqual(ordered, [other, box, whole])

    def test_same_extent_keeps_time_order(self):
        old, new = self.grid("1", 100, 10, 10), self.grid("2", 100, 10, 10)
        self.assertEqual(sorted([old, new], key=build.grid_extent_km2), [old, new])


class Bands(unittest.TestCase):
    def test_band_file_has_no_colon(self):
        self.assertEqual(build.band_file("wildfire:in_zone"), "wildfire__in_zone.f32")

    def test_stats_leave_empty_cells_out(self):
        stats = build.band_stats(np.array([[0.0, 2.0], [np.nan, 4.0]], dtype=np.float32))
        self.assertEqual(stats["cells"], 4)
        self.assertEqual(stats["valid_cells"], 3)
        self.assertEqual(stats["valid_share"], 0.75)
        self.assertAlmostEqual(stats["nonzero_share"], 0.6667, places=4)
        self.assertEqual((stats["min"], stats["max"], stats["sum"]), (0.0, 4.0, 6.0))
        self.assertEqual(sum(stats["histogram"]), 3)

    def test_stats_of_an_empty_band(self):
        stats = build.band_stats(np.full((2, 2), np.nan, dtype=np.float32))
        self.assertEqual(stats, {"cells": 4, "valid_cells": 0, "valid_share": 0.0})


class Buildings(unittest.TestCase):
    def test_counts_and_centre(self):
        square = [[[0, 0], [0, 2], [2, 2], [2, 0], [0, 0]]]
        features = [
            {"type": "Feature", "geometry": {"type": "Polygon", "coordinates": square},
             "properties": {"height_m": 9.5, "height_source": "overture", "num_floors": 3}},
            {"type": "Feature", "geometry": {"type": "Polygon", "coordinates": square},
             "properties": {"height_m": None, "num_floors": 2}},
            {"type": "Feature", "geometry": {"type": "Polygon", "coordinates": square},
             "properties": {"height_m": None, "num_floors": None}},
            {"type": "Feature", "geometry": {"type": "Point", "coordinates": [0, 0]}, "properties": {}},
        ]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "in.geojson").write_text(json.dumps({"features": features}))
            record = {"id": "r1", "call_id": "abc", "files": [{"path": "in.geojson"}],
                      "arguments": {"area": {"point": [1, 1], "buffer_km": 2}}}
            facts = build.build_buildings(root, [record], {"id": "x"}, root / "out.geojson", "out.geojson")
            out = json.loads((root / "out.geojson").read_text())
        self.assertEqual(facts["count"], 3)
        self.assertEqual(facts["with_height_m"], 1)
        self.assertEqual(facts["with_num_floors"], 2)
        self.assertEqual(facts["with_height_or_floors"], 2)
        self.assertEqual(facts["height_sources"], {"overture": 1})
        self.assertEqual(out["features"][0]["properties"]["c"], [1, 1])
        self.assertNotIn("height_m", out["features"][2]["properties"])


class SplitExports(unittest.TestCase):
    """An export over the feature limit is refused with parts; the parts belong to the same city."""

    RECORDS = [
        {"time_utc": "1", "arguments": {"area": {"shapes_ref": "f9418c9d27a7b753"}, "kind": "roads"},
         "response": {"code": "too_many_features", "extras": {"children": [{"shapes_ref": "aaaa"}, {"shapes_ref": "bbbb"}]}}},
        {"time_utc": "2", "arguments": {"area": {"shapes_ref": "bbbb"}, "kind": "roads"},
         "response": {"extras": {"children": [{"shapes_ref": "cccc"}]}}},
        {"time_utc": "3", "arguments": {"area": {"shapes_ref": "zzzz"}, "kind": "roads"},
         "response": {"extras": {"children": [{"shapes_ref": "dddd"}]}}},
    ]

    def test_parts_and_parts_of_parts_belong_to_the_city(self):
        owners = build.ref_owners(self.RECORDS)
        self.assertEqual(owners["aaaa"], "hamburg")
        self.assertEqual(owners["cccc"], "hamburg")
        self.assertNotIn("dddd", owners)
        self.assertEqual(build.city_of({"shapes_ref": "cccc"}, owners)["id"], "hamburg")
        self.assertIsNone(build.city_of({"shapes_ref": "cccc"}))

    def test_a_built_in_city_keeps_a_ref_an_autocity_duplicate_shares(self):
        # Autocity's seattle_us uses Seattle's boundary ref; Seattle's split building exports stay Seattle's
        duplicate = {"id": "seattle_us", "name": "Seattle", "ref": "c5eb1ec14f218590", "centre": [-122.33, 47.61]}
        records = [{"time_utc": "1", "arguments": {"area": {"shapes_ref": "c5eb1ec14f218590"}, "kind": "buildings"},
                    "response": {"code": "too_many_features", "extras": {"children": [{"shapes_ref": "part"}]}}}]
        saved = list(build.CITIES)
        try:
            build.CITIES[:] = [c for c in saved if c["id"] != "seattle_us"] + [duplicate]
            owners = build.ref_owners(records)
        finally:
            build.CITIES[:] = saved
        self.assertEqual(owners["c5eb1ec14f218590"], "seattle")
        self.assertEqual(owners["part"], "seattle")

    def test_parts_are_merged_and_a_feature_counts_once(self):
        line = {"type": "LineString", "coordinates": [[0, 0], [0, 1]]}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "a.geojson").write_text(json.dumps({"features": [
                {"geometry": line, "properties": {"id": "1", "class": "motorway", "name": "A7"}},
                {"geometry": line, "properties": {"id": "2", "class": "footway", "name": None}}]}))
            (root / "b.geojson").write_text(json.dumps({"features": [
                {"geometry": line, "properties": {"id": "2", "class": "footway", "name": None}},
                {"geometry": line, "properties": {"id": "3", "class": "residential", "name": None}}]}))
            records = [{"id": "r1", "call_id": "c1", "files": [{"path": "a.geojson"}]},
                       {"id": "r2", "call_id": "c2", "files": [{"path": "b.geojson"}]}]
            facts = build.build_features(root, records, {"id": "x"}, "roads", root / "roads.geojson")
            out = json.loads((root / "roads.geojson").read_text())["features"]
        self.assertEqual(facts["count"], 3)
        self.assertEqual([part["call_id"] for part in facts["parts"]], ["c1", "c2"])
        self.assertEqual(facts["with_name"], 1)
        self.assertAlmostEqual(facts["km"], 3 * 111.2, delta=0.5)  # three lines of one degree of latitude
        self.assertEqual([f["properties"]["r"] for f in out], [0, 3, 2])
        self.assertEqual(out[0]["properties"], {"class": "motorway", "name": "A7", "r": 0})


class Features(unittest.TestCase):
    def test_road_rank(self):
        self.assertEqual([build.road_rank(c) for c in ("trunk", "tertiary", "residential", "steps", None)],
                         [0, 1, 2, 3, 3])

    def test_line_length(self):
        equator = {"type": "LineString", "coordinates": [[0, 0], [1, 0]]}
        self.assertAlmostEqual(build.line_km(equator), 111.19, delta=0.05)
        both = {"type": "MultiLineString", "coordinates": [[[0, 0], [1, 0]], [[0, 0], [0, 1]]]}
        self.assertAlmostEqual(build.line_km(both), 222.39, delta=0.1)

    def test_power_plants_sum_their_capacity(self):
        point = {"type": "Point", "coordinates": [9.123456789, 53.5]}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "p.geojson").write_text(json.dumps({"features": [
                {"geometry": point, "properties": {"name": "A", "primary_fuel": "Gas", "capacity_mw": 20.5}},
                {"geometry": point, "properties": {"name": "B", "primary_fuel": "Gas", "capacity_mw": 4}},
                {"geometry": point, "properties": {"name": "C", "primary_fuel": None, "capacity_mw": None}}]}))
            facts = build.build_features(root, [{"id": "r", "call_id": "c", "files": [{"path": "p.geojson"}]}],
                                         {"id": "x"}, "power_plants", root / "out.geojson")
            out = json.loads((root / "out.geojson").read_text())["features"]
        self.assertEqual(facts["capacity_mw"], 24.5)
        self.assertEqual(facts["groups"], [{"name": "Gas", "count": 2}, {"name": "unknown", "count": 1}])
        self.assertNotIn("km", facts)
        self.assertEqual(out[0]["geometry"]["coordinates"], [9.12346, 53.5])


class Scenes(unittest.TestCase):
    def test_newest_scene_call_per_city(self):
        import fetch_scenes

        def call(time, point, date):
            return {"tool": "find_scenes", "status": "finished", "time_utc": time, "id": time,
                    "arguments": {"point": point}, "response": {"ok": True, "call_id": "x", "payload": {"scene": {"date": date}}}}
        records = [call("2", [9.99, 53.55], "2025-03-21"), call("1", [9.99, 53.55], "2021-01-01"),
                   call("3", [0, 0], "2020-01-01"), {**call("4", [133.53, 33.56], "2025-03-23"), "status": "unfinished"}]
        found = fetch_scenes.scene_records(records)
        self.assertEqual(list(found), ["hamburg"])
        self.assertEqual(fetch_scenes.scene_of(found["hamburg"])["date"], "2025-03-21")

    def test_thinning_keeps_the_longer_side_under_the_limit(self):
        import fetch_scenes
        self.assertEqual(fetch_scenes.thinning(4030, 3951), 1)
        self.assertEqual(fetch_scenes.thinning(5000, 3000), 2)
        self.assertEqual(fetch_scenes.thinning(10980, 10980), 4)


class OwnModel(unittest.TestCase):
    def test_class_picture_leaves_cells_without_image_clear(self):
        picture = build.class_picture(np.array([[0, 1], [3, 255]], dtype=np.uint8))
        self.assertEqual(picture.shape, (4, 2, 2))
        self.assertEqual(picture[:, 0, 1].tolist(), [*build.MODEL_CLASSES[1]["color"], 255])
        self.assertEqual(picture[:, 1, 1].tolist(), [0, 0, 0, 0])

    def test_backtest_is_pooled_by_cells(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "bonus_model/results").mkdir(parents=True)
            (root / "bonus_model/results/metrics.json").write_text(json.dumps({"folds": {
                "a": {"2021": {"unet": {"cells": 300, "accuracy": 0.9}}, "seconds": 3},
                "b": {"2021": {"unet": {"cells": 100, "accuracy": 0.5}}}}}))
            pooled = build.model_backtest(root)
            self.assertIsNone(build.model_backtest(root / "nowhere"))
        self.assertEqual(pooled["accuracy"], 0.8)
        self.assertEqual((pooled["cells"], pooled["tiles"]), (400, 2))


class Numbers(unittest.TestCase):
    def test_numbers_keep_their_receipt(self):
        records = [{"id": "r1", "call_id": "abc", "kind": "toolkit", "numbers": [
            {"key": "kochi.residents_2025", "value": 293207.5, "unit": "residents"},
            {"key": "lisbon.residents_2025", "value": 1, "unit": "residents"},
        ]}]
        self.assertEqual(build.receipt_numbers(records, "kochi"), {"residents_2025": {
            "value": 293207.5, "unit": "residents", "receipt": "kochi.residents_2025", "call_id": "abc"}})


class Transcript(unittest.TestCase):
    def test_reads_each_toolkit_call_once(self):
        use = {"type": "tool_use", "id": "t1", "name": "mcp__pangeai__health", "input": {}}
        other = {"type": "tool_use", "id": "t2", "name": "Bash", "input": {}}
        result = {"type": "tool_result", "tool_use_id": "t1", "content": [{"type": "text", "text": "{}"}]}
        lines = [
            {"message": {"content": [use, other]}},
            {"timestamp": "2026-12-05T23:28:50.969Z", "message": {"content": [result]}},
            {"message": {"content": [use]}},  # a transcript can repeat a call
            {"timestamp": "2026-12-05T23:30:02.000Z", "message": {"content": [result]}},
            {"message": {"content": "plain text"}},
        ]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "session.jsonl"
            path.write_text("\n".join(json.dumps(line) for line in lines) + "\nnot json\n")
            calls = session.read_calls(path)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["tool"], "mcp__pangeai__health")
        self.assertEqual(session.to_time_utc(calls[0]["timestamp"]), "20261205T232850Z")

    def test_time_without_a_timestamp(self):
        self.assertIsNone(session.to_time_utc(""))


if __name__ == "__main__":
    unittest.main()
