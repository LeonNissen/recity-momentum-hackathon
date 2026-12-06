"""Weekly drill (#i82): test alerts, orders, shelters, escape routes and power as one system.

Los Angeles 2025: alerts, hydrants and water failed together. A city should prove its systems work, not only
that it has them. The drill reads the response chains as they stand in the repository and asks, for one
scenario, whether each link holds:

  alerts     is the rain record fresh; is there any warning before the shaking
  orders     does every order have somebody to receive it and an asset to act on
  shelters   does every slope have a shelter in reach, on ground outside every zone, with room on record
  routes     do the new blocks have two ways out and a refuge
  power      which substations stand in the scenario's zone, and how many residents go dark with them
  water      hydrants and pumps: not in the toolkit's data, so the drill says it cannot test them

A check ends as pass, fail or untested. "untested" is a finding: the system exists on paper only. Nothing is
simulated here: the drill reads the results of landslide.py, quake.py, tools/siting.py, tools/escape.py and
tools/hazards/grid_outage.py, so it also catches a chain that was never run.

Run:  uv run python drill.py seattle --date 2026-12-05                 # the report on the screen
      uv run python drill.py seattle --date 2026-12-05 --write --log   # results/seattle/drill.json, drill_log.json
Method and the first report: docs/research/drills.md
"""

from __future__ import annotations

import argparse
import datetime
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = Path(__file__).resolve().parent / "results"
FRESH_DAYS = 2  # assumption: a rain record older than this cannot drive a daily tier
SCENARIOS = {"landslide": {"title": "Wet-season storm: the landslide guardian orders an evacuation of the slopes", "zone": "landslide"},
             "quake": {"title": "Deep quake under Puget Sound: early-warning message, then liquefaction", "zone": "liquefaction"}}


def check(system: str, name: str, status: str, measured: str, source: str, failed: list | None = None) -> dict:
    assert status in ("pass", "fail", "untested")
    return {"system": system, "check": name, "status": status, "measured": measured, "source": source, "failed": failed or []}


def rain_fresh(last_day: str, today: datetime.date) -> dict:
    age = (today - datetime.date.fromisoformat(last_day)).days
    return check("alerts", f"the rain record is at most {FRESH_DAYS} days old", "pass" if age <= FRESH_DAYS else "fail",
                 f"last day {last_day}, {age} days before the drill", "response_agent/data/rain_<city>.json")


def warning_before_shaking(seconds: dict) -> dict:
    none = [row["title"] for row in seconds.values() if row["best"]["usable_s"] <= 0]
    return check("alerts", "every quake type leaves usable seconds", "fail" if none else "pass",
                 f"{len(seconds) - len(none)} of {len(seconds)} quake types leave any", "response_agent/results/<city>/quake.json", none)


def actions_have_assets(actions: dict) -> dict:
    without = [name for name, action in actions.items() if action["assets"] is None and name != "announce"]
    return check("orders", "every automated action has its assets listed", "fail" if without else "pass",
                 f"{len(actions) - len(without)} of {len(actions)} actions have a list or need none", "response_agent/quake.py ACTIONS", without)


def stewards_named(slopes: list[dict]) -> dict:
    open_ = [s["id"] for s in slopes if "to be named" in s["steward"]]
    return check("orders", "every slope has a named steward", "fail" if open_ else "pass",
                 f"{len(slopes) - len(open_)} of {len(slopes)} slopes", "response_agent/results/<city>/slopes.geojson", open_)


def inspections_current(slopes: list[dict], today: datetime.date, cycle_days: int) -> dict:
    overdue = [s["id"] for s in slopes if s["last_inspection"] is None
               or (today - datetime.date.fromisoformat(s["last_inspection"])).days > cycle_days]
    return check("orders", f"every slope was inspected within {cycle_days} days", "fail" if overdue else "pass",
                 f"{len(slopes) - len(overdue)} of {len(slopes)} slopes", "response_agent/results/<city>/slopes.geojson", overdue)


def shelters_in_reach(slopes: list[dict], reach_m: float) -> dict:
    far = [f"{s['id']} ({s['shelter_km']:.2f} km)" for s in slopes if s.get("shelter") is None or s["shelter_km"] * 1000 > reach_m]
    residents = sum(s["residents_plan"] for s in slopes if s.get("shelter") is None or s["shelter_km"] * 1000 > reach_m)
    return check("shelters", f"every slope has a shelter within {reach_m:.0f} m", "fail" if far else "pass",
                 f"{len(slopes) - len(far)} of {len(slopes)} slopes; {residents:,.0f} residents beyond reach",
                 "response_agent/results/<city>/slopes.geojson, data/siting/<city>.json", far)


def shelters_on_safe_ground(sites: list[dict]) -> dict:
    touched = [s["id"] for s in sites if s["zone_share_max"] > 0]
    return check("shelters", "every shelter stands outside all five zones", "fail" if touched else "pass",
                 f"{len(sites) - len(touched)} of {len(sites)} shelters", "data/siting/<city>.json", touched)


def shelters_have_room(sites: list[dict]) -> dict:
    known = [s for s in sites if s.get("capacity") is not None]
    if len(known) < len(sites):
        return check("shelters", "every shelter has room for the residents nearest to it", "untested",
                     f"{len(known)} of {len(sites)} shelters have a capacity on record; the largest load is "
                     f"{max(s['residents_nearest_plan'] for s in sites):,.0f} residents", "data/siting/<city>.json")
    short = [s["id"] for s in sites if s["capacity"] < s["residents_nearest_plan"]]
    return check("shelters", "every shelter has room for the residents nearest to it", "fail" if short else "pass",
                 f"{len(sites) - len(short)} of {len(sites)} shelters", "data/siting/<city>.json", short)


def routes_open(escape_style: dict) -> dict:
    rule, ok = escape_style["rule"], escape_style["two_ways_and_refuge"]
    return check("routes", "every new block has two ways out and a refuge", "fail" if rule["cells_barred"] else "pass",
                 f"{ok['share']:.1%} of arriving residents; {rule['arriving_residents_to_place_elsewhere']:,} residents on "
                 f"{rule['cells_barred']} cells do not", "data/escape/<city>.json", [rule["file"]] if rule["cells_barred"] else [])


def power_holds(compound: dict, zone: str) -> dict:
    case = compound[zone]
    return check("power", f"no substation stands in the {zone} zone", "fail" if case["off"] else "pass",
                 f"{case['substations_in_zone']} substations in the zone; {case['residents_dark_plan']:,} residents dark in the plan "
                 f"({case['residents_dark']:,} today) if they are lost", "data/hazards/<city>/grid_outage.json", case["off"])


def run(key: str, today: datetime.date, scenario: str, style: str = "compact_sponge") -> dict:
    def load(path: str) -> dict | None:
        file = ROOT / path
        return json.loads(file.read_text()) if file.exists() else None

    files = {"landslide": f"response_agent/results/{key}/landslide.json", "slopes": f"response_agent/results/{key}/slopes.geojson",
             "quake": f"response_agent/results/{key}/quake.json", "siting": f"data/siting/{key}.json", "escape": f"data/escape/{key}.json",
             "grid": f"data/hazards/{key}/grid_outage.json"}
    data = {name: load(path) for name, path in files.items()}
    checks = [check("data", f"the chain has been run: {path}", "pass" if data[name] else "fail", "file present" if data[name] else "file missing", path)
              for name, path in files.items()]
    zone = SCENARIOS[scenario]["zone"]
    slopes = [f["properties"] for f in data["slopes"]["features"]] if data["slopes"] else []
    if scenario == "landslide" and data["landslide"]:
        checks.append(rain_fresh(data["landslide"]["rain"]["last"], today))
        checks += [stewards_named(slopes), inspections_current(slopes, today, data["landslide"]["settings"]["inspection_cycle_days"])]
        if data["siting"]:
            checks.append(shelters_in_reach(slopes, data["siting"]["settings"]["shelter_reach_m"]))
    if scenario == "quake" and data["quake"]:
        checks += [warning_before_shaking(data["quake"]["seconds"]), actions_have_assets(data["quake"]["settings"]["actions"])]
    if data["siting"]:
        checks += [shelters_on_safe_ground(data["siting"]["shelters"]["sites"]), shelters_have_room(data["siting"]["shelters"]["sites"])]
    if data["escape"] and style in data["escape"]["styles"]:
        checks.append(routes_open(data["escape"]["styles"][style]))
    if data["grid"]:
        checks.append(power_holds(data["grid"]["hazard_compound"], zone))
    checks.append(check("power", "the substations the pumps need stay on", "untested", "no pump or pump-to-substation data in the toolkit", "none"))
    checks.append(check("water", "hydrants and water pressure hold", "untested", "no hydrant or water-network data in the toolkit", "none"))
    count = {status: sum(c["status"] == status for c in checks) for status in ("pass", "fail", "untested")}
    return {"city": key, "date": today.isoformat(), "next_drill": (today + datetime.timedelta(days=7)).isoformat(), "scenario": scenario,
            "scenario_title": SCENARIOS[scenario]["title"], "style": style, "summary": count, "checks": checks,
            "sources": [p for name, p in files.items() if data[name]]}


def markdown(result: dict) -> str:
    s = result["summary"]
    lines = [f"### Drill {result['date']}, {result['city']}: {result['scenario_title']}", "",
             f"{s['pass']} pass, {s['fail']} fail, {s['untested']} untested. Next drill {result['next_drill']}.", "",
             "| System | Check | Result | Measured |", "|---|---|---|---|"]
    for c in sorted(result["checks"], key=lambda c: ("fail", "untested", "pass").index(c["status"])):
        lines.append(f"| {c['system']} | {c['check']} | **{c['status']}** | {c['measured']} |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("city")
    parser.add_argument("--date", required=True, help="the day of the drill, YYYY-MM-DD")
    parser.add_argument("--scenario", choices=sorted(SCENARIOS), action="append", help="default: every scenario")
    parser.add_argument("--style", default="compact_sponge")
    parser.add_argument("--write", action="store_true", help="results/<city>/drill.json and a line per drill in drill_log.json")
    parser.add_argument("--log", action="store_true", help="log the counts as own numbers (tools/calllog.py)")
    args = parser.parse_args(argv)
    today = datetime.date.fromisoformat(args.date)
    results = [run(args.city, today, scenario, args.style) for scenario in (args.scenario or sorted(SCENARIOS))]
    print("\n\n".join(markdown(r) for r in results))
    if args.write:
        out = RESULTS / args.city
        out.mkdir(parents=True, exist_ok=True)
        (out / "drill.json").write_text(json.dumps(results, indent=1, ensure_ascii=False) + "\n")
        log_path = out / "drill_log.json"
        log = [e for e in (json.loads(log_path.read_text()) if log_path.exists() else []) if e["date"] != args.date]
        log += [{"date": r["date"], "scenario": r["scenario"], **r["summary"]} for r in results]
        log_path.write_text(json.dumps(sorted(log, key=lambda e: (e["date"], e["scenario"])), indent=1) + "\n")
        print(f"\nwrote results/{args.city}/drill.json and drill_log.json")
    if args.log:
        sys.path.insert(0, str(ROOT / "tools"))
        import calllog

        numbers = [(f"{args.city}.drill.{r['date']}.{r['scenario']}.{status}", json.dumps(r["summary"][status]), "checks")
                   for r in results for status in ("pass", "fail", "untested")]
        calllog.make_own_record(ROOT, step="response_agent/drill.py: counts of checks that pass, fail or cannot be tested, read from the result "
                                           "files of the response chains as they stand on the day of the drill",
                                sources=sorted({p for r in results for p in r["sources"]}), numbers=numbers, writer="response_agent/drill.py")
        print(f"logged {len(numbers)} numbers under {args.city}.drill.*")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
