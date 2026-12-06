"""Tests of the autocity harness (tools/autocity/), without the toolkit, an agent or the solver."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import autocity_registry  # noqa: E402
from autocity import cli  # noqa: E402

STYLES = {"compact_sponge": {"cap": 150}, "garden": {"cap": 80}}


def grid(call_id, layers, time_utc="20261206T000000Z", ref="aaaaaaaaaaaaaaaa", files=True):
    return {"tool": "export_grid", "status": "finished", "call_id": call_id, "time_utc": time_utc,
            "arguments": {"area": {"shapes_ref": ref}, "layers": layers, "cell_m": 100},
            "files": [{"path": f"data/toolkit/{call_id}/grid.tif"}] if files else []}


def card(design, residents, moved=0, rise=0.0, floors=(4, 8)):
    hazards = {h: {"residents": r, "built_m2": 1000.0 + (rise if h == "flood_river" else 0)} for h, r in residents.items()}
    return {"design": design, "hazards": hazards, "moved": moved, "mean_move_km": 0.5, "share_moved_within_3km": 1.0,
            "style": {"cap": 100, "floors_max": floors[0], "max_floors": floors[1], "receiving_ha": 10.0}}


class RulesTest(unittest.TestCase):
    def test_valid_rules_pass_and_are_normalised(self):
        rules = autocity_registry.validate_rules(
            {"shared": {"margin_cells": 1, "receive_outside": ["flood_river", "flood_coast", "landslide"]},
             "caps": {"garden": 120}}, STYLES)
        self.assertEqual(rules["caps"], {"garden": 120.0})

    def test_rules_outside_the_allowed_set_are_refused(self):
        bad = [{"shared": {"storey_m": 5}}, {"shared": {"margin_cells": 5}},
               {"shared": {"receive_outside": ["landslide"]}}, {"caps": {"nope": 100}}, {"caps": {"garden": 5000}},
               {"other": 1}]
        for rules in bad:
            with self.subTest(rules=rules), self.assertRaises(ValueError):
                autocity_registry.validate_rules(rules, STYLES)

    def test_overlay_lays_caps_and_shared_over_the_styles(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shared, styles, path = autocity_registry.overlay("x", {"edge_m": 300}, STYLES, root)
            self.assertIsNone(path)
            self.assertEqual(styles, STYLES)
            shared, styles, _ = autocity_registry.overlay("x", {"edge_m": 300}, STYLES, root,
                                                          {"shared": {"edge_m": 500}, "caps": {"garden": 90}})
            self.assertEqual((shared["edge_m"], styles["garden"]["cap"], styles["compact_sponge"]["cap"]), (500, 90.0, 150))
            file = autocity_registry.rules_path("x", root)
            file.parent.mkdir(parents=True)
            file.write_text(json.dumps({"caps": {"garden": 70}}))
            _, styles, path = autocity_registry.overlay("x", {}, STYLES, root)
            self.assertEqual((styles["garden"]["cap"], path), (70.0, file))


class RegisterTest(unittest.TestCase):
    def test_city_key(self):
        self.assertEqual(cli.city_key("Tacoma, Pierce County, Washington, USA"), "tacoma")
        self.assertEqual(cli.city_key("Kōchi, Japan"), "kochi")
        self.assertEqual(cli.city_key("St. Louis"), "st_louis")

    def test_collect_takes_newest_grids_that_add_layers(self):
        sets = cli.GRID_SETS
        records = [
            {"tool": "check_city", "status": "finished", "call_id": "c1", "arguments": {"boundary_ref": "aaaaaaaaaaaaaaaa"}},
            grid("old", sets[0], "20261206T000000Z"),
            grid("g0", sets[0], "20261206T010000Z"),
            grid("g1", sets[1], "20261206T010100Z"),
            grid("g2", sets[2], "20261206T010200Z"),
            grid("other", sets[0], "20261206T010300Z", ref="bbbbbbbbbbbbbbbb"),
        ]
        found = cli.collect("aaaaaaaaaaaaaaaa", records)
        self.assertEqual(found["check_city"], "c1")
        self.assertEqual(found["grids"][0], "g0")  # population first
        self.assertEqual(sorted(found["grids"]), ["g0", "g1", "g2"])
        self.assertIsNone(found["protected"])

    def test_collect_names_what_is_missing(self):
        records = [{"tool": "check_city", "status": "finished", "call_id": "c1", "arguments": {"boundary_ref": "aaaaaaaaaaaaaaaa"}},
                   grid("g0", cli.GRID_SETS[0]), grid("g1", cli.GRID_SETS[1], files=False)]
        with self.assertRaisesRegex(ValueError, "slope"):
            cli.collect("aaaaaaaaaaaaaaaa", records)
        with self.assertRaisesRegex(ValueError, "check_city"):
            cli.collect("aaaaaaaaaaaaaaaa", records[1:])

    def test_candidates_flag_unsupported_countries_and_large_areas(self):
        with tempfile.TemporaryDirectory() as tmp:
            calls = Path(tmp) / "data" / "calls"
            calls.mkdir(parents=True)
            payload = {"candidates": [
                {"ref": "a" * 16, "display_name": "Tacoma, USA", "country": "USA", "area_km2": 160, "bbox": [0, 0, 1, 1]},
                {"ref": "b" * 16, "display_name": "Lagos, Nigeria", "country": "Nigeria", "area_km2": 3000, "bbox": [0, 0, 1, 1]}]}
            (calls / "r.json").write_text(json.dumps({
                "kind": "toolkit", "id": "r", "tool": "find_place", "status": "finished", "call_id": "f1",
                "time_utc": "20261206T000000Z", "writer": "s1", "arguments": {"name": "x"},
                "response": {"ok": True, "call_id": "f1", "payload": payload}, "files": [], "numbers": []}))
            found = cli.candidates("s1", Path(tmp))["candidates"]
            self.assertEqual([c["key"] for c in found], ["tacoma", "lagos"])
            self.assertEqual(found[0]["problems"], [])
            self.assertEqual(found[0]["country_iso2"], "US")
            self.assertEqual(len(found[1]["problems"]), 2)
            self.assertEqual(cli.candidates("other", Path(tmp))["candidates"], [])


class ReceiptNamesTest(unittest.TestCase):
    def test_keys_follow_the_layers_of_check_city_and_the_boundary_candidate(self):
        check = {"id": "c", "tool": "check_city", "status": "finished", "arguments": {"boundary_ref": "r"},
                 "response": {"payload": {"population_2025": 10, "hazard_check": {"count": 2},
                                          "hazards": [{"layer": "flood_coast", "residents_in_zone": 1, "built_m2_in_zone": None},
                                                      {"layer": "landslide", "residents_in_zone": 2, "built_m2_in_zone": 3}]}}}
        place = {"id": "f", "tool": "find_place", "status": "finished",
                 "response": {"payload": {"candidates": [{"ref": "x"}, {"ref": "r", "area_km2": 5}]}}}
        names = dict(cli.receipt_names("oak", "r", [place, check]))
        self.assertIn("oak.residents_2025=/payload/population_2025::residents", names["c"])
        self.assertIn("oak.landslide.built_m2=/payload/hazards/1/built_m2_in_zone::m2", names["c"])
        self.assertFalse(any("flood_coast.built_m2" in n for n in names["c"]))  # no value, no receipt
        self.assertFalse(any("green_ha" in n for n in names["c"]))
        self.assertEqual(names["f"], ["oak.boundary.area_km2=/payload/candidates/1/area_km2::km2"])


class ContextGridsTest(unittest.TestCase):
    def test_strips_stay_under_the_cell_limit_and_cover_the_box(self):
        import math

        box = [-122.36, 37.63, -122.11, 37.89]  # Oakland
        calls = cli.context_grids(box)
        around, fine = calls[0], calls[1:]
        self.assertEqual((around["cell_m"], around["area"]["bbox"]), (200, [-122.76, 37.33, -121.71, 38.19]))
        self.assertEqual(fine[0]["area"]["bbox"][1], 37.63)
        self.assertEqual(fine[-1]["area"]["bbox"][3], 37.89)
        for call in fine:
            w, s, e, n = call["area"]["bbox"]
            cells = (e - w) * 111_320 * math.cos(math.radians((s + n) / 2)) / 20 * (n - s) * 111_132 / 20
            self.assertLessEqual(cells, cli.FINE_MAX_CELLS * 1.001)

    def test_missing_context_skips_finished_identical_calls(self):
        box = [-122.36, 37.63, -122.11, 37.89]
        calls = cli.context_grids(box)
        done = {"tool": "export_grid", "status": "finished", "arguments": calls[0], "files": [{"path": "x.tif"}]}
        failed = {"tool": "export_grid", "status": "finished", "arguments": calls[1], "files": [{"path": "y", "error": "gone"}]}
        self.assertEqual(cli.missing_context(box, [done, failed]), calls[1:])


class CameraViewsTest(unittest.TestCase):
    def test_four_stops_aim_at_new_homes_and_restored_land(self):
        from model3d.future_any import camera_views

        cells = [dict(id=f"r0c{i}", x=100.0 * i, y=0.0, z=5.0, floors=8 if i < 3 else 0,
                      kind="new homes" if i < 3 else ("park" if i < 5 else "unchanged"), measure="tidal marsh" if 3 <= i < 5 else "")
                 for i in range(10)]
        views = camera_views(cells)
        self.assertEqual(len(views), 4)
        self.assertEqual([v["name"] for v in views], ["New district", "New homes", "Restored land", "Whole city"])
        self.assertIn(views[1]["cell"], {"r0c0", "r0c1", "r0c2"})
        self.assertIn(views[2]["cell"], {"r0c3", "r0c4"})
        self.assertGreater(views[3]["eye"][2], 1000)  # the whole city from above


class ScoreTest(unittest.TestCase):
    def test_summary_and_best_style(self):
        today = card("today", {"flood_river": 100, "landslide": 50})
        cards = [today,
                 card("a", {"flood_river": 10, "landslide": 10}, moved=200),
                 card("b", {"flood_river": 5, "landslide": 5}, moved=300, rise=10.0),   # a hazard row rises
                 card("c", {"flood_river": 10, "landslide": 10}, moved=150),
                 card("d", {"flood_river": 0, "landslide": 0}, floors=(12, 8))]          # over its height limit
        result = cli.summary(cards)
        self.assertEqual(result["today"]["total"], 150)
        self.assertFalse(result["styles"]["b"]["valid"])
        self.assertFalse(result["styles"]["d"]["valid"])
        self.assertAlmostEqual(result["styles"]["a"]["reduction"], 1 - 20 / 150, places=4)
        self.assertEqual(cli.best_style(result), "c")  # same total as a, fewer moved

    def test_no_valid_style(self):
        result = cli.summary([card("today", {"flood_river": 1}), card("a", {"flood_river": 0}, rise=5.0)])
        self.assertIsNone(cli.best_style(result))

    def test_result_reads_plan_rules_and_baseline(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "data" / "styles").mkdir(parents=True)
            today = card("today", {"flood_river": 100})
            designs = [today, card("a", {"flood_river": 10}, moved=90)]
            (root / "data" / "styles" / "x.json").write_text(json.dumps({"designs": designs}))
            rules = autocity_registry.rules_path("x", root)
            rules.parent.mkdir(parents=True)
            rules.write_text(json.dumps({"caps": {"a": 150}, "why": "more room"}))
            trials = root / "runs" / "autocity" / "x" / "trials.jsonl"
            trials.parent.mkdir(parents=True)
            trials.write_text(json.dumps({"rules": None, "best": "a", "styles": {"a": {"total": 30}}}) + "\n"
                              + json.dumps({"rules": {"caps": {"a": 150}}, "best": "a", "styles": {"a": {"total": 10}}}) + "\n")
            out = cli.result("x", root)
            self.assertEqual(out["style"], "a")
            self.assertEqual(out["twin_url"], "/future.html?city=x")
            self.assertEqual(out["map_url"], "/explorer.html?city=x&style=a&view=plan")
            self.assertEqual(out["rules"]["why"], "more room")
            self.assertEqual(out["baseline"], {"style": "a", "total": 30})
            self.assertEqual(out["trials"], 2)
            with self.assertRaises(KeyError):
                cli.result("missing", root)


class ActivityLineTest(unittest.TestCase):
    """#i172: each agent tool call becomes one plain line for the page."""

    def test_toolkit_calls_read_as_plain_words(self):
        from autocity import jobs

        self.assertEqual(jobs.describe("mcp__pangeai__export_grid", {"layers": ["flood_river", "flood_coast"], "cell_m": 100}),
                         "Exporting the flood_river, flood_coast grid at 100 m")
        self.assertEqual(jobs.describe("mcp__pangeai__export_features", {"kind": "buildings"}), "Exporting buildings features")
        self.assertEqual(jobs.describe("Bash", {"command": "sleep 15"}), "Waiting for the toolkit to finish an export")
        line = jobs.describe("Bash", {"command": "uv run python tools/autocity/cli.py evaluate --city x --rules '{\"margin_cells\": 2}'"})
        self.assertEqual(line, 'Trying solver settings {"margin_cells": 2}')
        self.assertEqual(jobs.describe("mcp__pangeai__unknown_tool", None), "Calling unknown_tool")


if __name__ == "__main__":
    unittest.main()
