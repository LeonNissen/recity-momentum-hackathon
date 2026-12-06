"""Tests of the agentic design loop (#i115) on a fake city: no data, no Claude calls."""

from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import agents  # noqa: E402
import checker  # noqa: E402
import loop  # noqa: E402
from roles import ROLES, known_ids, principles_section  # noqa: E402

ZONES = checker.ZONES


class FakeHarness:
    """Ten cells. Cells 0-4 are in every zone with 100 residents each; 5-9 are safe. The cap decides how many of
    the zone residents fit on safe ground; a green_reserve above 0.12 sends 50 residents back into the landslide
    zone, so the checker has something to refuse."""

    key = "fake"
    today_card = {"power": {}}

    def initial_state(self):
        return {"style": {"cap": 100.0, "site_coverage": 0.5, "max_floors": 8, "green_reserve": 0.1,
                          "freed_land_becomes": "wetland", "freed_dry_land_becomes": "park"},
                "rules": {"receive_outside": list(ZONES), "margin_cells": 1, "edge_m": 300.0},
                "projects": []}

    def evaluate(self, state):
        cap = state["style"]["cap"]
        out_of_zone = min(500.0, 2.5 * cap)
        in_landslide = 500.0 - out_of_zone + (50.0 if state["style"]["green_reserve"] > 0.12 else 0.0)
        plan = np.array([in_landslide / 5] * 5 + [100.0 + out_of_zone / 5] * 5)
        hz = {h: {"residents_today": 500.0, "residents": float(plan[:5].sum()) if h == "landslide" else 500.0 - out_of_zone,
                  "built_m2_today": 5000.0, "built_m2": 10 * float(plan[:5].sum()) if h == "landslide" else 10 * (500.0 - out_of_zone)}
              for h in ZONES}
        n = {k: sum(p["kind"] == k for p in state["projects"]) for k in ("shelter", "transit_stop", "park", "solar_field")}
        return {"residents_today": 1000.0, "residents_plan": float(plan.sum()) if state["style"]["green_reserve"] <= 0.12 else 1000.0,
                "housed_share": 1.0, "moved": out_of_zone, "mean_move_km": 0.8, "share_moved_within_3km": 1.0,
                "hazards": hz, "cap_used": cap, "floors_median": 6, "floors_max": 8, "cells_over_height_limit": 0,
                "new_homes_ha": 10.0, "trees_kept_on_new_ground_ha": 1.0, "freed_built_ha": 2.0, "freed_cells": 5,
                "measures": {}, "power": {"clean_over_cooling": 1.0, "rooftop_gwh_outside_flood_zones": 10.0,
                                          "cooling_electricity_gwh_per_year": 10.0},
                "green": {"tree_cover_ha": 100.0, "biomass_mgc": 1000.0},
                "today": {"tree_cover_ha": 100.0, "biomass_mgc": 1000.0},
                "shelter_share": min(1.0, 0.5 + 0.1 * n["shelter"]), "zone_residents_shelter_share": 0.5,
                "stop_share": min(1.0, 0.3 + 0.1 * n["transit_stop"]), "green_300m_share": min(1.0, 0.9 + 0.02 * n["park"]),
                "rail_500m_share": 0.3, "solar_field_gwh": 0.0, "solar_field_ha": 0.0, "projects": n, "_plan": plan}

    def allowed(self, kind, plan):
        mask = np.zeros(10, bool)
        mask[5:] = True  # projects only on safe cells
        return mask

    def candidates(self, state, metrics, kind, n=12):
        taken = {p["cell"] for p in state["projects"]}
        return [{"candidate": f"{kind}:{c}", "kind": kind, "cell": c} for c in range(5, 10) if c not in taken][:n]


class CheckerTest(unittest.TestCase):
    def setUp(self):
        self.h = FakeHarness()
        self.state = self.h.initial_state()
        self.m = self.h.evaluate(self.state)

    def test_domain_is_enforced(self):
        v = checker.check_form({"style": {"green_reserve": 0.2}, "principles": ["R1"]}, loop.domain_of(["housing"]))
        self.assertFalse(v.ok)
        self.assertIn("may not change green_reserve", v.reasons[0])

    def test_bounds_and_floods_kept(self):
        v = checker.check_form({"style": {"cap": 5000}, "rules": {"receive_outside": ["landslide"]}, "principles": ["H1"]},
                               loop.domain_of(["hazard"]))
        self.assertFalse(v.ok)
        self.assertTrue(any("outside" in r for r in v.reasons))
        self.assertTrue(any("both floods" in r for r in v.reasons))

    def test_reasons_and_principles_required(self):
        v = checker.check_form({"add_projects": [{"candidate": "park:5", "why": "", "principles": []}]}, loop.domain_of(["smart"]))
        self.assertFalse(v.ok)
        self.assertEqual(len(v.reasons), 2)

    def test_hazard_row_rise_refused(self):
        worse = copy.deepcopy(self.state)
        worse["style"]["green_reserve"] = 0.4
        v = checker.check_plan(self.h.evaluate(worse), self.m, worse, self.h.allowed)
        self.assertFalse(v.ok)
        self.assertTrue(any("landslide: residents rise against the current plan" in r for r in v.reasons))

    def test_lock_everyone_housed(self):
        m = dict(self.m, housed_share=0.98, residents_plan=980.0)
        v = checker.check_plan(m, None, self.state, self.h.allowed)
        self.assertFalse(v.ok)
        self.assertIn("lock broken", v.reasons[0])

    def test_project_on_forbidden_cell(self):
        s = copy.deepcopy(self.state)
        s["projects"].append({"id": "x", "kind": "shelter", "cell": 0, "by": "t", "why": "w", "principles": ["H10"]})
        self.assertFalse(checker.check_plan(self.h.evaluate(s), self.m, s, self.h.allowed).ok)

    def test_proxy_rewards_fewer_in_zones(self):
        better = copy.deepcopy(self.state)
        better["style"]["cap"] = 150.0
        self.assertGreater(checker.proxy(self.h.evaluate(better))["hazard"], checker.proxy(self.m)["hazard"])


class LoopTest(unittest.TestCase):
    def test_apply_refuses_uninvented_candidates(self):
        state = FakeHarness().initial_state()
        _, problems = loop.apply(state, {"add_projects": [{"candidate": "park:99", "why": "w", "principles": ["F1"]}]},
                                 "smart", {}, "t")
        self.assertIn("was not offered", problems[0])

    def test_mock_run_improves_and_logs_refusals(self):
        h = FakeHarness()
        roles = list(ROLES)
        result = loop.run(h, {r: agents.MockAgent(r) for r in roles}, agents.MockAgent("integrator"), rounds=2,
                          log=lambda *_: None)
        self.assertEqual(len(result["rounds"]), 2)
        self.assertGreater(result["end"]["proxy"]["total"], result["start"]["proxy"]["total"])
        refused = [e for r in result["rounds"] for e in r["entries"] if not e["ok"]]
        self.assertTrue(any(e["role"] == "sustainable" for e in refused), "the green_reserve step must be refused")
        self.assertEqual(result["end"]["metrics"]["housed_share"], 1.0)

    def test_failing_agent_does_not_stop_the_loop(self):
        class Broken(agents.MockAgent):
            def propose(self, b):
                raise RuntimeError("boom")
        h = FakeHarness()
        result = loop.run(h, {"hazard": Broken("hazard"), "smart": agents.MockAgent("smart")},
                          agents.MockAgent("integrator"), rounds=1, log=lambda *_: None)
        entry = next(e for e in result["rounds"][0]["entries"] if e["role"] == "hazard")
        self.assertFalse(entry["ok"])
        self.assertIn("agent failed", entry["refused_because"][0])


class PromptTest(unittest.TestCase):
    def test_every_role_has_its_principles(self):
        ids = known_ids()
        self.assertTrue({"H1", "R5", "S1", "F1"} <= ids)
        for role, spec in ROLES.items():
            self.assertTrue(principles_section(spec["section"]).strip(), role)
            self.assertIn(spec["title"], agents.system_prompt(role))

    def test_schema_names_every_setting(self):
        names = set(agents.PROPOSAL_SCHEMA["properties"]["style"]["properties"]) | set(
            agents.PROPOSAL_SCHEMA["properties"]["rules"]["properties"])
        for spec in ROLES.values():
            self.assertTrue(set(spec["may_change"]) <= names)


if __name__ == "__main__":
    unittest.main()
