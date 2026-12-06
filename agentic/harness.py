"""The design environment the agents act on (#i115): a state in, every number of the scoring out.

A state is the plan rules and the projects:

    {"style":    {cap, site_coverage, max_floors, green_reserve, freed_land_becomes, freed_dry_land_becomes},
     "rules":    {receive_outside, margin_cells, edge_m},
     "projects": [{"id", "kind", "cell", "by", "why", "principles"}, ...]}

`evaluate(state)` runs the existing chain without changing it: tools/designer.py `design()` (the re-housing
solver, built m2 per cell, tools/scorecard.py), then counts what the projects add (shelter and stop coverage,
residents within reach of green, ground-mounted solar). About 5 s per state for Seattle, no server calls.

`candidates(state, kind)` lists the cells a project of that kind may go on, ranked by what it would add, so an
agent picks among real cells instead of guessing coordinates. Every number is our own model on toolkit data,
the same files tools/designer.py and tools/siting.py read.
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

ZONES = ("flood_river", "flood_coast", "liquefaction", "landslide", "wildfire")
KINDS = ("shelter", "transit_stop", "park", "solar_field")
FREED_USES = ("wetland", "park", "forest")
STYLE_KEYS = ("cap", "site_coverage", "max_floors", "green_reserve", "freed_land_becomes", "freed_dry_land_becomes")
RULE_KEYS = ("receive_outside", "margin_cells", "edge_m")
PARK_MAX_TREE_SHARE = 0.2  # assumption: a park project goes on ground that is not already green
SOLAR_MIN_FIELD_SHARE = 0.5  # assumption: a solar field cell is at least half open ground (energy.FIELD_COVER)
SOLAR_MAX_TREE_SHARE = 0.2  # assumption: no field on wooded ground (keeps biomass, Sustainable)
CANDIDATE_SPACING_M = 300.0  # solar candidates offered to an agent lie at least this far apart


def flat_lonlat(inputs: dict) -> np.ndarray:
    transform = inputs["profile"]["transform"]
    rows, cols = np.nonzero(inputs["inside"])
    return np.column_stack((transform.c + (cols + 0.5) * transform.a, transform.f + (rows + 0.5) * transform.e))


class CityHarness:
    """Loads one city once; every evaluation after that reuses the loaded grids."""

    def __init__(self, key: str = "seattle", style: str = "compact_sponge"):
        import citybench
        import designer
        import energy
        import scorecard
        import siting

        self._designer, self._scorecard, self._siting, self._energy = designer, scorecard, siting, energy
        self.key, self.root = key, citybench.repo_root()
        shared, styles = designer.load_styles()
        self.shared = designer.rules_of_city(shared, key)
        self.city, self.context = scorecard.city_context(key, self.root)
        self.inputs = self.city["inputs"]
        self.floor_m2 = energy.value(self.context["energy_constants"], "floor_m2_per_person", self.context["country"])
        self.base_style_name = style
        self.base_style = styles[style]
        inputs, bands, inside = self.inputs, self.city["bands"], self.inputs["inside"]
        self.xy = siting.cell_xy_m(inside, inputs["area_ha"])
        self.lonlat = flat_lonlat(inputs)
        self.zone_max = np.maximum.reduce([inputs["shares"][z] for z in ZONES])
        self.outside_all = self.zone_max <= citybench.TOUCHED
        self.tree = np.nan_to_num(bands["land_cover:tree cover"])[inside]
        self.open_share = np.add.reduce([np.nan_to_num(bands[f"land_cover:{c}"]) for c in energy.FIELD_COVER])[inside]
        self.pvout = np.nan_to_num(bands["solar_pvout"])[inside]  # kWh per kWp a day
        self.slope = np.nan_to_num(bands["slope"], nan=90.0)[inside]
        rail, _, _ = siting.passenger_rail(self.root, inputs)
        self.rail_cell = rail[inside]
        self.mwp_per_km2 = energy.value(self.context["energy_constants"], "ground_pv_mwp_per_km2", self.context["country"])
        self.today_card = scorecard.score("today", bands, bands["population"], np.nan_to_num(bands["built_surface"]), self.context)
        self.baseline_projects = self._baseline_projects()
        self._cache: dict[str, dict] = {}

    # --- states ------------------------------------------------------------------------

    def initial_state(self) -> dict:
        """The plan on main: the style tools/designer.py shows for the city, its rules, and the siting of #i17."""
        style = {k: self.base_style[k] for k in STYLE_KEYS}
        rules = {"receive_outside": list(self.shared.get("receive_outside", [])),
                 "margin_cells": int(self.shared.get("margin_cells", 0)), "edge_m": self.shared.get("edge_m")}
        return {"style": style, "rules": rules, "projects": copy.deepcopy(self.baseline_projects)}

    def _baseline_projects(self) -> list[dict]:
        projects = []
        tree = cKDTree(self.lonlat)
        for kind, name in (("shelter", "shelters"), ("transit_stop", "stops")):
            path = self.root / "data" / "siting" / f"{self.key}-{name}.geojson"
            if not path.exists():
                continue
            for f in json.loads(path.read_text())["features"]:
                cell = int(tree.query(f["geometry"]["coordinates"])[1])
                projects.append({"id": f["id"], "kind": kind, "cell": cell, "by": "siting.py (#i17)",
                                 "why": f["properties"].get("placed_for", "greedy maximal coverage"), "principles": []})
        return projects

    # --- evaluation --------------------------------------------------------------------

    def evaluate(self, state: dict) -> dict:
        key = json.dumps(state, sort_keys=True, default=str)
        if key in self._cache:
            return self._cache[key]
        designer = self._designer
        shared = dict(self.shared, receive_outside=list(state["rules"]["receive_outside"]),
                      margin_cells=int(state["rules"]["margin_cells"]), edge_m=state["rules"]["edge_m"])
        style = dict(self.base_style, **state["style"])
        style = designer.fit_height_limit(style, shared, self.floor_m2)
        card = designer.design("agentic", style, shared, self.city, self.context, self.floor_m2)
        plan = card["_plan"]
        metrics = self._metrics(card, plan, state, style)
        self._cache[key] = metrics
        return metrics

    def _metrics(self, card: dict, plan: np.ndarray, state: dict, style: dict) -> dict:
        today = self.inputs["today"]
        hazards = {h: card["hazards"][h] for h in ZONES}
        projects = state["projects"]
        cells = {k: np.array([p["cell"] for p in projects if p["kind"] == k], int) for k in KINDS}
        total = float(plan.sum())

        def covered(kind: str, reach_m: float, residents: np.ndarray) -> float:
            if not cells[kind].size:
                return 0.0
            d = cKDTree(self.xy[cells[kind]]).query(self.xy)[0]
            return float(residents[d <= reach_m].sum())

        zone_people = plan * np.maximum(self.inputs["shares"]["landslide"], self.inputs["shares"]["liquefaction"])
        # green within 300 m: the scorecard's green cells (tree cover, emptied cells) plus park projects
        constants = self.context["constants"]
        green = (self.tree >= constants["green_cell_tree_share"]) | card["_emptied"]
        if cells["park"].size:
            green = green.copy()
            green[cells["park"]] = True
        to_green = cKDTree(self.xy[green]).query(self.xy)[0] if green.any() else np.full(today.size, np.inf)
        solar = [self.solar_field(c) for c in cells["solar_field"]]
        s = card["style"]
        return {
            "residents_today": float(today.sum()),
            "residents_plan": total,
            "housed_share": total / float(today.sum()),
            "moved": card["moved"],
            "mean_move_km": card["mean_move_km"],
            "share_moved_within_3km": card["share_moved_within_3km"],
            "hazards": hazards,
            "cap_used": style["cap"],
            "floors_median": s["floors_median"],
            "floors_max": s["floors_max"],
            "cells_over_height_limit": s["cells_over_height_limit"],
            "new_homes_ha": s["receiving_ha"],
            "trees_kept_on_new_ground_ha": s["trees_kept_on_new_ground_ha"],
            "freed_built_ha": s["freed_built_ha"],
            "freed_cells": s["freed_cells"],
            "measures": {m["measure"]: m["cells"] for m in s["measures"]},
            "power": card["power"],
            "green": card["green"],
            "shelter_share": covered("shelter", self._siting.SHELTER_REACH_M, plan) / total,
            "zone_residents_shelter_share": covered("shelter", self._siting.SHELTER_REACH_M, zone_people) / max(zone_people.sum(), 1.0),
            "stop_share": covered("transit_stop", self._siting.STOP_REACH_M, plan) / total,
            "green_300m_share": float(plan[to_green <= 300.0].sum()) / total,
            "rail_500m_share": card["life"]["share_within_500m_of_rail"],
            "solar_field_gwh": float(sum(f["gwh_per_year"] for f in solar)),
            "solar_field_ha": float(sum(f["ha"] for f in solar)),
            "projects": {k: int(cells[k].size) for k in KINDS},
            "today": {"tree_cover_ha": self.today_card["green"]["tree_cover_ha"],
                      "biomass_mgc": self.today_card["green"]["biomass_mgc"]},
            "_plan": plan,
        }

    # --- projects ----------------------------------------------------------------------

    def solar_field(self, cell: int) -> dict:
        ha = float(self.inputs["area_ha"][cell] * self.open_share[cell])
        mwp = ha / 100.0 * self.mwp_per_km2
        return {"ha": ha, "mwp": mwp, "gwh_per_year": mwp * float(self.pvout[cell]) * 365 / 1000}

    def allowed(self, kind: str, plan: np.ndarray) -> np.ndarray:
        """Cells a project of `kind` may stand on in this plan. The checker uses the same masks."""
        empty = plan < 1.0
        if kind == "shelter":
            return self.outside_all & (self.inputs["homes_ha"] > 0)
        if kind == "transit_stop":
            return self.outside_all & self.rail_cell
        if kind == "park":
            return empty & (self.tree < PARK_MAX_TREE_SHARE) & (self.inputs["homes_ha"] > 0)
        if kind == "solar_field":
            return (self.outside_all & empty & (self.open_share >= SOLAR_MIN_FIELD_SHARE)
                    & (self.tree < SOLAR_MAX_TREE_SHARE) & (self.slope <= 15.0))
        raise ValueError(kind)

    def candidates(self, state: dict, metrics: dict, kind: str, n: int = 12) -> list[dict]:
        """The best `n` cells for one more project of `kind`, by what it adds to the current state."""
        plan = metrics["_plan"]
        ok = np.flatnonzero(self.allowed(kind, plan))
        taken = {p["cell"] for p in state["projects"]}
        ok = np.array([c for c in ok if c not in taken], int)
        if not ok.size:
            return []
        if kind in ("shelter", "transit_stop", "park"):
            reach = {"shelter": self._siting.SHELTER_REACH_M, "transit_stop": self._siting.STOP_REACH_M, "park": 300.0}[kind]
            same = np.array([p["cell"] for p in state["projects"] if p["kind"] == kind], int)
            if kind == "park":
                constants = self.context["constants"]
                green = (self.tree >= constants["green_cell_tree_share"]) | (plan < self.inputs["today"] - 0.5)
                same = np.union1d(same, np.flatnonzero(green))
            done = cKDTree(self.xy[same]).query(self.xy)[0] <= reach if same.size else np.zeros(plan.size, bool)
            open_people = np.where(done, 0.0, plan)
            tree = cKDTree(self.xy)
            gains = np.array([open_people[tree.query_ball_point(self.xy[c], reach)].sum() for c in ok])
            picks = self._spread([int(ok[i]) for i in np.argsort(-gains) if gains[i] > 0], reach / 2, n)
            gain_of = dict(zip(ok.tolist(), gains.tolist()))
            return [self._describe(kind, c, adds_residents=float(gain_of[c])) for c in picks]
        fields = {int(c): self.solar_field(int(c)) for c in ok}
        picks = self._spread(sorted(fields, key=lambda c: -fields[c]["gwh_per_year"]), CANDIDATE_SPACING_M, n)
        return [self._describe(kind, c, **{f"adds_{k}": round(v, 3) for k, v in fields[c].items()}) for c in picks]

    def _spread(self, ranked: list[int], spacing_m: float, n: int) -> list[int]:
        """The first n cells of a ranking, no two closer than spacing_m: real alternatives, not one block's cells."""
        picks: list[int] = []
        for c in ranked:
            if all(np.hypot(*(self.xy[c] - self.xy[p])) >= spacing_m for p in picks):
                picks.append(c)
                if len(picks) == n:
                    break
        return picks

    def _describe(self, kind: str, cell: int, **adds) -> dict:
        lon, lat = self.lonlat[cell]
        return {"candidate": f"{kind}:{cell}", "kind": kind, "cell": cell, "lon": round(float(lon), 5),
                "lat": round(float(lat), 5), "zone_share_max": round(float(self.zone_max[cell]), 3),
                "tree_share": round(float(self.tree[cell]), 2), **{k: round(v, 1) for k, v in adds.items()}}
