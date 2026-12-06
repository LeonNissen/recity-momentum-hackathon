"""The checker (#i115): code, not a language model. It decides whether a proposal may enter the plan.

A proposal is refused when it
  - touches a setting or a project kind outside its agent's domain (roles.py), or sets a value out of bounds
  - places a project on a cell its kind may not stand on (harness.CityHarness.allowed), or names no reason
    and no principle (organisers, 19:08: every added feature needs a stated reason)
  - breaks a lock: not everyone housed (challenge brief, "Everyone stays")
  - lets any hazard row rise against today, residents or built m2 (organisers, 18:21: "if your changes make
    any hazard exposure greater elsewhere, that would impact your score")
  - lets any hazard row rise against the current plan: the loop never trades one zone for another

The score proxy below is our own weighting to rank proposals; it is not the judges' score and leaves Flair out,
which no code can measure. Its parts follow the brief's criteria and weights (30 / 15 / 15).
"""

from __future__ import annotations

from dataclasses import dataclass, field

ZONES = ("flood_river", "flood_coast", "liquefaction", "landslide", "wildfire")
HOUSED_TOLERANCE = 0.001  # the solver's own tolerance is 1% of moved residents; 0.1% of the city is stricter
ROW_SLACK = 0.5  # residents or m2: rounding noise of sums over cells (tools/README.md, "What a rerun changes")
BOUNDS = {
    "cap": (60.0, 600.0),
    "site_coverage": (0.2, 0.7),
    "max_floors": (2, 20),
    "green_reserve": (0.0, 0.5),
    "margin_cells": (0, 3),
    "edge_m": (100.0, 3000.0),
}
FREED_USES = ("wetland", "park", "forest")


@dataclass
class Verdict:
    ok: bool
    reasons: list[str] = field(default_factory=list)

    def refuse(self, reason: str) -> None:
        self.ok = False
        self.reasons.append(reason)


def check_form(proposal: dict, domain: dict) -> Verdict:
    """What can be decided without running the plan: domain ({"may_change", "projects"}), bounds, reasons."""
    v = Verdict(True)
    for section in ("style", "rules"):
        for k, val in (proposal.get(section) or {}).items():
            if k not in domain["may_change"]:
                v.refuse(f"this agent may not change {k}")
                continue
            if k in BOUNDS and val is not None:
                lo, hi = BOUNDS[k]
                if not lo <= float(val) <= hi:
                    v.refuse(f"{k}={val} outside [{lo}, {hi}]")
            if k in ("freed_land_becomes", "freed_dry_land_becomes") and val not in FREED_USES:
                v.refuse(f"{k}={val} not one of {FREED_USES}")
            if k == "receive_outside":
                if not set(val) <= set(ZONES):
                    v.refuse(f"receive_outside names an unknown zone: {sorted(set(val) - set(ZONES))}")
                if not {"flood_river", "flood_coast"} <= set(val):
                    v.refuse("receive_outside must keep both floods: new homes never go into a flood zone (H1)")
    for p in proposal.get("add_projects") or []:
        kind = (p.get("candidate") or "").split(":")[0]
        if kind not in domain["projects"]:
            v.refuse(f"this agent may not place a {kind or 'project'}")
        if not (p.get("why") or "").strip() or not p.get("principles"):
            v.refuse(f"project {p.get('candidate')} has no reason or no principle")
    if (proposal.get("style") or proposal.get("rules") or proposal.get("add_projects") or proposal.get("remove_projects")) \
            and not proposal.get("principles"):
        v.refuse("the proposal cites no principle from docs/research/city-design-principles.md")
    return v


def check_plan(metrics: dict, current: dict | None, state: dict, allowed) -> Verdict:
    """What needs the evaluated plan: locks, hazard rows, project cells. `allowed(kind, plan)` is a cell mask."""
    v = Verdict(True)
    if abs(metrics["housed_share"] - 1.0) > HOUSED_TOLERANCE:
        v.refuse(f"lock broken: {metrics['residents_plan']:,.0f} housed of {metrics['residents_today']:,.0f}")
    for h in ZONES:
        row = metrics["hazards"][h]
        if row["residents"] > row["residents_today"] + ROW_SLACK:
            v.refuse(f"{h}: residents rise against today ({row['residents_today']:,.0f} to {row['residents']:,.0f})")
        if row["built_m2"] > row["built_m2_today"] + ROW_SLACK:
            v.refuse(f"{h}: built m2 rises against today")
        if current is not None:
            was = current["hazards"][h]
            if row["residents"] > was["residents"] + ROW_SLACK:
                v.refuse(f"{h}: residents rise against the current plan ({was['residents']:,.0f} to {row['residents']:,.0f})")
            if row["built_m2"] > was["built_m2"] + ROW_SLACK:
                v.refuse(f"{h}: built m2 rises against the current plan")
    if metrics["cells_over_height_limit"] > 0:
        v.refuse(f"{metrics['cells_over_height_limit']} cells need more floors than the style allows")
    plan = metrics["_plan"]
    masks = {}
    for p in state["projects"]:
        kind = p["kind"]
        if kind not in masks:
            masks[kind] = allowed(kind, plan)
        if not masks[kind][p["cell"]]:
            v.refuse(f"{p['id']} ({kind}) stands on a cell its kind may not use in this plan")
    return v


def proxy(m: dict) -> dict:
    """Our own ranking of a plan, 0 to 60 (Flair's 40 left out). Not the judges' score."""
    cut = []
    for h in ZONES:
        row = m["hazards"][h]
        for now, then in ((row["residents"], row["residents_today"]), (row["built_m2"], row["built_m2_today"])):
            cut.append(1.0 - now / then if then > 0 else 0.0)
    hazard = 30.0 * sum(cut) / len(cut)
    clean = min(1.0, m["power"]["clean_over_cooling"] or 0.0)
    smart = 15.0 * (m["shelter_share"] + m["stop_share"] + m["green_300m_share"] + clean) / 4
    solar = m["power"]["rooftop_gwh_outside_flood_zones"] + m["solar_field_gwh"]
    solar_share = min(1.0, solar / max(m["power"]["cooling_electricity_gwh_per_year"], 1e-9))
    # land kept green against today: 1.0 means as much as today; gains count, uncapped (so the agents see them)
    trees = m["green"]["tree_cover_ha"] / max(m["today"]["tree_cover_ha"], 1e-9)
    biomass = m["green"]["biomass_mgc"] / max(m["today"]["biomass_mgc"], 1e-9)
    sustain = 15.0 * (solar_share + trees + biomass) / 3
    # Everyone stays is a lock; within it, shorter moves keep communities together (R5)
    stays = -min(5.0, max(0.0, (m["mean_move_km"] or 0.0) - 1.0))
    return {"hazard": hazard, "smart": smart, "sustainable": sustain, "stays_penalty": stays,
            "total": hazard + smart + sustain + stays}
