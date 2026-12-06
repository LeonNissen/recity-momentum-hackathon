"""Quake response (#i81): the seconds before the shaking and the days after.

Shaking covers the whole city and cannot be left, so the city has to act. Two parts:

  seconds   An early-warning message (ShakeAlert, USGS) arrives some seconds before strong shaking. How
            many depends on the kind of quake. SCENARIOS holds what USGS Open-File Report 2021-1026
            ("Expected warning times from the ShakeAlert earthquake early warning system for earthquakes
            in the Pacific Northwest") says for Seattle. ACTIONS holds the automated actions the report
            names and the time each needs: those times are our assumptions. The tool says which action
            is finished when the shaking starts, per scenario, and counts the assets the toolkit knows.
  days      Triage: the 100 m cells of the liquefaction zone that keep residents in the plan, with the
            footprints on them, in the order they are inspected. Barge docks: shore cells outside the
            liquefaction and landslide zones, chosen by how many of those residents they reach, so that
            prefabricated housing can come by water (Anna Hinge's safe-to-fail idea).

Run:  uv run python quake.py seattle                 # tables on the screen
      uv run python quake.py seattle --write --log   # results/seattle/quake.json, quake_replay.json, quake_docks.geojson
Method, sources and limits: docs/research/quake-response.md
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
RESULTS = Path(__file__).resolve().parent / "results"
REPORT = "USGS Open-File Report 2021-1026, https://pubs.usgs.gov/of/2021/1026/ofr20211026_v1.1.pdf"

# Warning seconds before strong shaking in Seattle, as the report states them. `best` is the report's upper
# figure, `typical` the figure it gives for most users. Both are before the report's latencies are taken off.
SCENARIOS = {
    "seattle_fault": {
        "title": "Shallow crustal quake under the city (Seattle Fault, about M7)", "best_s": 0.0, "typical_s": 0.0,
        "report": "the regions closest to the fault receive no warning before they experience shaking; the late-alert zone "
                  "can range from a few tens of kilometers around the epicenter for crustal earthquakes"},
    "deep_intraslab": {
        "title": "Deep quake under Puget Sound (like Nisqually 2001, M6.8)", "best_s": 15.0, "typical_s": 10.0,
        "report": "first alert 11 seconds after the rupture begins; the maximum possible warning time in the regions of strong "
                  "shaking would be about 15 seconds, and 50 percent of users would receive 10 seconds or less"},
    "cascadia_m9": {
        "title": "Offshore megathrust (Cascadia, M9)", "best_s": 50.0, "typical_s": 30.0,
        "report": "Seattle and Portland areas receive less than 50 seconds of warning at the lowest alert level; users alerted "
                  "only for light damage and above typically less than 30 seconds even in great M9 earthquakes"},
}
TELEMETRY_S = 2.0  # the report: data telemetry latency usually 1 to 2 seconds
DELIVERY_S = 1.0  # the report: less than 1 second for the fastest machine-to-machine delivery

TRAIN_SPEED_KMH = 80.0  # assumption: line speed of light rail between stations
TRAIN_BRAKE_MS2 = 1.3  # assumption: full service braking
# The report names slowing trains, closing valves, opening firehouse doors and loudspeaker messages as automated
# actions. Seconds each needs once the message is in: our assumptions. `assets`: what the toolkit can list.
ACTIONS = {
    "announce": {"what": "loudspeaker and phone message: drop, cover, hold on", "needs_s": 1.0, "assets": None},
    "open_fire_station_doors": {"what": "open the fire-station doors before the frames warp", "needs_s": 10.0, "assets": None},
    "close_gas_valves": {"what": "shut the gas valves of districts in the liquefaction zone", "needs_s": 10.0, "assets": None},
    "stop_trains": {"what": "brake every train to a stop", "needs_s": TRAIN_SPEED_KMH / 3.6 / TRAIN_BRAKE_MS2, "assets": "rail"},
    "hold_substations": {"what": "block switching at substations in the liquefaction zone, crews stand clear", "needs_s": 2.0,
                         "assets": "substations"},
}
INSPECTION_TEAMS = 50  # assumption
BUILDINGS_PER_TEAM_DAY = 10  # assumption: rapid outside inspections one team does in a day
DOCK_REACH_M = 3000.0  # assumption: a dock serves the residents within this straight line
DOCK_MAX = 6
DOCK_MIN_GAIN = 100.0  # assumption: a further dock must reach this many residents no other dock reaches
WATER_SHARE = 0.5  # a cell at least half water counts as water


def usable_seconds(warning_s: float) -> float:
    return max(0.0, warning_s - TELEMETRY_S - DELIVERY_S)


def train_speed_kmh(seconds: float) -> float:
    """Speed of a train that started braking `seconds` ago."""
    return max(0.0, TRAIN_SPEED_KMH - TRAIN_BRAKE_MS2 * seconds * 3.6)


def seconds_table() -> dict:
    """Per scenario: the seconds an automated system has, and what is finished when the shaking starts."""
    out = {}
    for key, scenario in SCENARIOS.items():
        row = {"title": scenario["title"], "report": scenario["report"]}
        for case in ("best", "typical"):
            usable = usable_seconds(scenario[f"{case}_s"])
            row[case] = {"warning_s": scenario[f"{case}_s"], "usable_s": usable,
                         "finished": [name for name, action in ACTIONS.items() if action["needs_s"] <= usable],
                         "not_finished": [name for name, action in ACTIONS.items() if action["needs_s"] > usable],
                         "train_speed_at_shaking_kmh": train_speed_kmh(usable)}
        out[key] = row
    return out


def replay(scenario: str, case: str = "typical") -> list[dict]:
    """Second by second from the message to the shaking, for the twin's time slider."""
    usable = usable_seconds(SCENARIOS[scenario][f"{case}_s"])
    events = [{"t_s": 0.0, "event": "message in; every action starts"}]
    events += [{"t_s": action["needs_s"], "event": f"{name} finished"} for name, action in ACTIONS.items() if action["needs_s"] <= usable]
    events.append({"t_s": usable, "event": "strong shaking starts", "train_speed_kmh": round(train_speed_kmh(usable), 1),
                   "unfinished": [name for name, action in ACTIONS.items() if action["needs_s"] > usable]})
    return sorted(events, key=lambda e: e["t_s"])


def triage_queue(residents: np.ndarray, buildings: np.ndarray, per_day: int) -> dict:
    """Cells in the order they are inspected (most residents first) and the day each is cleared."""
    order = np.argsort(-residents, kind="stable")
    order = order[residents[order] > 0]
    done_day = np.ceil(np.cumsum(buildings[order]) / per_day)
    half = float(residents[order].sum()) / 2
    return {"cells": int(order.size), "residents": float(residents[order].sum()), "buildings": int(buildings[order].sum()),
            "buildings_per_day": per_day, "days_to_inspect_all": float(done_day[-1]) if order.size else 0.0,
            "days_until_half_the_residents_are_cleared": float(done_day[np.searchsorted(np.cumsum(residents[order]), half)]) if order.size else 0.0,
            "order": order, "done_day": done_day}


def shore_cells(water: np.ndarray, inside: np.ndarray) -> np.ndarray:
    """Land cells inside the city that touch a water cell (8 neighbours)."""
    wet = water >= WATER_SHARE
    return inside & ~wet & ndimage.binary_dilation(wet, structure=np.ones((3, 3)))


def city(key: str, style: str) -> dict:
    """Toolkit grids, the plan, rail, substations and footprints of a city. Needs tools/ on the path."""
    sys.path.insert(0, str(ROOT / "tools"))
    import citybench
    import designer
    import siting
    from rasterio import features

    cards, styles, _, bench, _ = designer.run(key, ROOT, [style])
    inputs = bench["inputs"]
    inside, shape, transform = inputs["inside"], inputs["shape"], inputs["profile"]["transform"]
    plan, today = cards[1]["_plan"], inputs["today"]
    liquefaction, landslide = inputs["shares"]["liquefaction"], inputs["shares"]["landslide"]
    index = citybench.files_by_call_id(ROOT)
    shapes_ref = (index[inputs["city"]["grids"][0]].get("arguments", {}).get("area") or {}).get("shapes_ref")
    files = list(bench["sources"])

    def feature_file(kind: str) -> list[dict]:
        for record in index.values():
            args = record.get("arguments", {})
            if record.get("tool") == "export_features" and args.get("kind") == kind and record.get("files") \
                    and (args.get("area") or {}).get("shapes_ref") == shapes_ref:
                files.append(record["files"][0]["path"])
                return json.loads((ROOT / record["files"][0]["path"]).read_text())["features"]
        return []

    def cell_of(lon: float, lat: float) -> tuple[int, int]:
        return int((lat - transform.f) / transform.e), int((lon - transform.c) / transform.a)

    full = np.zeros(shape)
    full[inside] = liquefaction
    rail_lines = [f["geometry"] for f in feature_file("railways")
                  if (f.get("properties") or {}).get("class") in siting.PASSENGER_CLASSES and f.get("geometry")]
    rail = features.rasterize(rail_lines, out_shape=shape, transform=transform, fill=0, all_touched=True, dtype="uint8").astype(bool) \
        if rail_lines else np.zeros(shape, bool)
    substations = []
    for feature in feature_file("substations"):
        geometry = feature.get("geometry") or {}
        points = np.array(geometry["coordinates"]).reshape(-1, 2) if geometry.get("coordinates") else np.zeros((0, 2))
        if len(points):
            lon, lat = points.mean(axis=0)
            row, col = cell_of(lon, lat)
            if 0 <= row < shape[0] and 0 <= col < shape[1] and inside[row, col]:
                substations.append({"lon": float(lon), "lat": float(lat), "liquefaction_share": float(full[row, col])})

    footprints = np.zeros(shape)
    flags = ROOT / "data" / "exposure" / f"{key}-building-flags.csv"
    if flags.exists():
        files.append(str(flags.relative_to(ROOT)))
        with flags.open() as handle:
            for line in csv.DictReader(handle):
                if line["liquefaction_touch"] == "1":
                    row, col = cell_of(float(line["lon"]), float(line["lat"]))
                    if 0 <= row < shape[0] and 0 <= col < shape[1]:
                        footprints[row, col] += 1

    rows, cols = np.indices(shape)
    lon, lat = transform.c + (cols + 0.5) * transform.a, transform.f + (rows + 0.5) * transform.e
    in_zone = plan * liquefaction
    queue = triage_queue(in_zone, footprints[inside], INSPECTION_TEAMS * BUILDINGS_PER_TEAM_DAY)
    queue_today = triage_queue(today * liquefaction, footprints[inside], INSPECTION_TEAMS * BUILDINGS_PER_TEAM_DAY)

    # docks: shore cells on firm ground, by the residents of the liquefaction zone they reach
    xy = siting.cell_xy_m(inside, inputs["area_ha"])
    water = np.nan_to_num(bench["bands"]["land_cover:water"])
    firm = (liquefaction <= citybench.TOUCHED) & (landslide <= citybench.TOUCHED) & (inputs["homes_ha"] > 0)
    candidates = np.flatnonzero(shore_cells(water, inside)[inside] & firm)
    docks, covered, coverable = [], 0.0, 0.0
    if candidates.size:
        reach = siting.reach_matrix(xy[candidates], xy, DOCK_REACH_M)
        coverable = float(in_zone[np.asarray(reach.sum(axis=0)).ravel() > 0].sum())
        for order, pick in enumerate(siting.greedy_cover(reach, in_zone, DOCK_MAX, 1.0, DOCK_MIN_GAIN)):
            cell = int(candidates[pick["candidate"]])
            covered += pick["adds"]
            docks.append({"id": f"D{order + 1:02d}", "lon": float(lon[inside][cell]), "lat": float(lat[inside][cell]),
                          "residents_within_reach": pick["within_reach"], "residents_added": pick["adds"], "covered_so_far": covered,
                          "flood_coast_share": float(inputs["shares"]["flood_coast"][cell])})
    by_path = {f["path"]: call_id for call_id, record in index.items() for f in record.get("files", [])}
    files = list(dict.fromkeys(files + ["tools/styles.json"]))
    pga = np.nan_to_num(bench["bands"]["quake_pga:in_zone"])[inside] if "quake_pga:in_zone" in bench["bands"] else None
    return {
        "city": bench["name"], "style_title": styles[style]["title"], "sources": files, "call_ids": [by_path[p] for p in files if p in by_path],
        "shaking": {"residents": float(plan.sum()),
                    "residents_in_the_quake_zone": float((plan * pga).sum()) if pga is not None else None},
        "assets": {"rail": {"cells_under_passenger_rail": int(rail[inside].sum()),
                            "of_them_in_liquefaction_zone": int((rail[inside] & (liquefaction > citybench.TOUCHED)).sum())},
                   "substations": {"count": len(substations),
                                   "in_liquefaction_zone": sum(s["liquefaction_share"] > citybench.TOUCHED for s in substations)}},
        "liquefaction": {"residents_in_zone_plan": float(in_zone.sum()), "residents_in_zone_today": float((today * liquefaction).sum())},
        "triage": {k: v for k, v in queue.items() if k not in ("order", "done_day")}
        | {"first_cells": [{"lon": float(lon[inside][c]), "lat": float(lat[inside][c]), "residents": float(in_zone[c]),
                            "buildings": int(footprints[inside][c]), "cleared_on_day": float(d)}
                           for c, d in zip(queue["order"][:10], queue["done_day"][:10])]},
        "triage_today": {k: v for k, v in queue_today.items() if k not in ("order", "done_day")},
        "docks": {"candidate_cells": int(candidates.size), "sites": docks, "residents_covered": covered,
                  "residents_coverable_with_every_candidate": coverable},
    }


def run(key: str, style: str = "compact_sponge") -> dict:
    return {"key": key, "style": style, "report": REPORT,
            "settings": {"telemetry_s": TELEMETRY_S, "delivery_s": DELIVERY_S, "train_speed_kmh": TRAIN_SPEED_KMH,
                         "train_brake_ms2": TRAIN_BRAKE_MS2, "actions": ACTIONS, "inspection_teams": INSPECTION_TEAMS,
                         "buildings_per_team_day": BUILDINGS_PER_TEAM_DAY, "dock_reach_m": DOCK_REACH_M, "dock_min_gain": DOCK_MIN_GAIN},
            "seconds": seconds_table(), **city(key, style)}


def markdown(result: dict) -> str:
    lines = [f"### {result['city']}: quake response, {result['style_title']}", "",
             "| Quake | Warning (typical, best) | Usable seconds | Finished in time (typical) | Train speed at shaking (typical, best) |", "|---|---|---|---|---|"]
    for row in result["seconds"].values():
        t, b = row["typical"], row["best"]
        lines.append(f"| {row['title']} | {t['warning_s']:.0f} s, {b['warning_s']:.0f} s | {t['usable_s']:.0f}, {b['usable_s']:.0f} | "
                     f"{', '.join(t['finished']) or 'nothing'} | {t['train_speed_at_shaking_kmh']:.0f} km/h, {b['train_speed_at_shaking_kmh']:.0f} km/h |")
    a, q, d, lq = result["assets"], result["triage"], result["docks"], result["liquefaction"]
    lines += ["", f"**Assets the toolkit lists**: {a['rail']['cells_under_passenger_rail']} cells under passenger rail "
                  f"({a['rail']['of_them_in_liquefaction_zone']} in the liquefaction zone), {a['substations']['count']} substations "
                  f"({a['substations']['in_liquefaction_zone']} in the zone). Fire stations, gas valves: not in the toolkit data.", "",
              f"**Triage**: {lq['residents_in_zone_plan']:,.0f} residents stay in the liquefaction zone in the plan ({lq['residents_in_zone_today']:,.0f} today) "
              f"on {q['cells']:,} cells with {q['buildings']:,} footprints. At {q['buildings_per_day']} inspections a day: all in "
              f"{q['days_to_inspect_all']:.0f} days, the cells of half the residents in {q['days_until_half_the_residents_are_cleared']:.0f}. "
              f"Today's city: {result['triage_today']['buildings']:,} footprints on {result['triage_today']['cells']:,} cells, "
              f"{result['triage_today']['days_to_inspect_all']:.0f} days.", "",
              f"**Barge docks**: {len(d['sites'])} docks on firm shore reach {d['residents_covered']:,.0f} of those residents within "
              f"{result['settings']['dock_reach_m'] / 1000:.0f} km ({d['candidate_cells']} candidate cells; all of them together reach "
              f"{d['residents_coverable_with_every_candidate']:,.0f}).", "", "| Dock | Lon, lat | Residents within reach | Added | Coastal flood share |", "|---|---|---|---|---|"]
    for site in d["sites"]:
        lines.append(f"| {site['id']} | {site['lon']:.5f}, {site['lat']:.5f} | {site['residents_within_reach']:,.0f} | {site['residents_added']:,.0f} | {site['flood_coast_share']:.2f} |")
    return "\n".join(lines)


def own_numbers(result: dict) -> list[tuple[str, str, str]]:
    base, q, d = f"{result['key']}.quake", result["triage"], result["docks"]
    numbers = [(f"{base}.liquefaction.residents_in_zone_plan", json.dumps(round(result["liquefaction"]["residents_in_zone_plan"], 1)), "residents"),
               (f"{base}.liquefaction.residents_in_zone_today", json.dumps(round(result["liquefaction"]["residents_in_zone_today"], 1)), "residents"),
               (f"{base}.triage.cells", json.dumps(q["cells"]), "cells"), (f"{base}.triage.buildings", json.dumps(q["buildings"]), "footprints"),
               (f"{base}.triage.days_to_inspect_all", json.dumps(q["days_to_inspect_all"]), "days"),
               (f"{base}.triage.days_until_half_the_residents_are_cleared", json.dumps(q["days_until_half_the_residents_are_cleared"]), "days"),
               (f"{base}.triage_today.cells", json.dumps(result["triage_today"]["cells"]), "cells"),
               (f"{base}.triage_today.buildings", json.dumps(result["triage_today"]["buildings"]), "footprints"),
               (f"{base}.triage_today.days_to_inspect_all", json.dumps(result["triage_today"]["days_to_inspect_all"]), "days"),
               (f"{base}.docks.count", json.dumps(len(d["sites"])), "docks"),
               (f"{base}.docks.residents_covered", json.dumps(round(d["residents_covered"], 1)), "residents"),
               (f"{base}.assets.rail_cells", json.dumps(result["assets"]["rail"]["cells_under_passenger_rail"]), "cells"),
               (f"{base}.assets.rail_cells_in_liquefaction_zone", json.dumps(result["assets"]["rail"]["of_them_in_liquefaction_zone"]), "cells"),
               (f"{base}.assets.substations", json.dumps(result["assets"]["substations"]["count"]), "substations"),
               (f"{base}.assets.substations_in_liquefaction_zone", json.dumps(result["assets"]["substations"]["in_liquefaction_zone"]), "substations")]
    numbers += [(f"{base}.docks.{s['id']}.residents_within_reach", json.dumps(round(s["residents_within_reach"], 1)), "residents") for s in d["sites"]]
    return numbers


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("city")
    parser.add_argument("--style", default="compact_sponge")
    parser.add_argument("--write", action="store_true", help="results/<city>/quake.json, quake_replay.json, quake_docks.geojson")
    parser.add_argument("--log", action="store_true", help="log the toolkit-derived numbers as own numbers (tools/calllog.py)")
    args = parser.parse_args(argv)
    result = run(args.city, args.style)
    print(markdown(result))
    if args.write:
        out = RESULTS / args.city
        out.mkdir(parents=True, exist_ok=True)
        (out / "quake.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")
        (out / "quake_replay.json").write_text(json.dumps({key: {case: replay(key, case) for case in ("typical", "best")} for key in SCENARIOS}, indent=1) + "\n")
        (out / "quake_docks.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": [
            {"type": "Feature", "id": s["id"], "geometry": {"type": "Point", "coordinates": [round(s["lon"], 6), round(s["lat"], 6)]},
             "properties": {k: (round(v, 2) if isinstance(v, float) else v) for k, v in s.items() if k not in ("lon", "lat")}
             | {"kind": "barge_dock", "call_ids": result["call_ids"]}} for s in result["docks"]["sites"]]}) + "\n")
        print(f"\nwrote results/{args.city}/quake.json, quake_replay.json and quake_docks.geojson")
    if args.log:
        import calllog

        numbers = own_numbers(result)
        calllog.make_own_record(
            ROOT, step=f"response_agent/quake.py on the plan of style {result['style']}: residents in the liquefaction zone = plan residents times the "
                       f"zone share of the 100 m cell; triage by residents at {INSPECTION_TEAMS * BUILDINGS_PER_TEAM_DAY} footprints a day; docks = shore "
                       f"cells outside the liquefaction and landslide zones by greedy coverage within {DOCK_REACH_M:.0f} m; rail and substations counted on the grid",
            sources=result["sources"], numbers=numbers, writer="response_agent/quake.py")
        print(f"logged {len(numbers)} numbers under {args.city}.quake.*")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
