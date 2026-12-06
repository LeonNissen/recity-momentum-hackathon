"""autocity harness commands: what the website's background jobs and the improvement agent run.

Every command prints one JSON object on stdout and nothing else there, so a job and an agent can read it.

  uv run python tools/autocity/cli.py candidates --session <id>            find_place answers of one agent session
  uv run python tools/autocity/cli.py register --session <id> --ref <ref> --name <name> --country <ISO2>
  uv run python tools/autocity/cli.py evaluate --city <key> [--rules '<json>'] [--styles a,b]
  uv run python tools/autocity/cli.py accept --city <key> --rules '<json>' --why '<text>'
  uv run python tools/autocity/cli.py finalize --city <key>

How it fits together: tools/autocity/README.md
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import re
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))

import autocity_registry  # noqa: E402
import calllog  # noqa: E402

# The grids every city of the design chain is loaded from: the four layer sets Seattle was exported with.
GRID_SETS = [
    ["flood_river", "flood_coast", "quake_pga", "liquefaction", "landslide", "wildfire", "hot_days", "population", "built_surface"],
    ["slope", "land_cover"],
    ["solar_pvout", "solar_ghi", "wind_speed_100m", "wind_power_100m", "elevation", "slope", "tree_height", "greenness",
     "biomass", "cooling_degree_days"],
    ["flood_river_rp100", "flood_river_rp10", "land_cover", "water_occurrence"],
]
REQUIRED_LAYERS = {layer for layers in GRID_SETS[:3] for layer in layers}
FEATURE_KINDS = ["protected_areas", "railways", "substations", "roads", "waterways", "power_lines", "power_plants", "buildings"]
# The 3D model's context (tools/model3d/prep.py): the land around the city at 200 m, and the city at 20 m.
SURROUNDINGS_LAYERS = ["elevation", "slope", "tree_height", "land_cover", "water_occurrence"]
SURROUNDINGS_MARGIN_DEG = (0.4, 0.3)  # lon, lat added on each side of the city's box
FINE_LAYERS = ["elevation", "tree_height"]
FINE_MAX_CELLS = 900_000  # export_grid takes up to 1,000,000 cells
MAX_AREA_KM2 = 2500.0  # export_features refuses larger areas (docs/research/pangeai-mcp.md)
COUNTRY_ISO2 = {"usa": "US", "united states": "US", "united states of america": "US", "us": "US",
                "japan": "JP", "jpn": "JP", "jp": "JP", "germany": "DE", "deu": "DE", "de": "DE",
                "portugal": "PT", "prt": "PT", "pt": "PT", "netherlands": "NL", "nld": "NL", "nl": "NL"}
# The constants a country needs before the designer can run there (tools/energy_constants.json).
COUNTRY_CONSTANTS = ("floor_m2_per_person", "electricity_kwh_per_capita")


def out(payload: dict, code: int = 0) -> int:
    print(json.dumps(payload, ensure_ascii=False, default=float))
    return code


def records_of_session(session: str, root: Path = ROOT) -> list[dict]:
    return sorted((r for r in calllog.load_records(root) if r.get("writer") == session), key=lambda r: r.get("time_utc", ""))


def supported_countries() -> set[str]:
    constants = json.loads((TOOLS / "energy_constants.json").read_text())
    sets = [set(constants[name]["value"]) for name in COUNTRY_CONSTANTS if isinstance(constants[name]["value"], dict)]
    return set.intersection(*sets) if sets else set()


def iso2(country: str) -> str | None:
    return COUNTRY_ISO2.get((country or "").strip().lower())


def city_key(name: str) -> str:
    first = name.split(",")[0]
    plain = unicodedata.normalize("NFKD", first).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", plain.lower()).strip("_") or "city"


# --- candidates ------------------------------------------------------------------------


def candidates(session: str, root: Path = ROOT) -> dict:
    """The boundaries find_place offered in one agent session, newest call first, ready for the map."""
    supported = supported_countries()
    found = []
    for record in reversed(records_of_session(session, root)):
        if record.get("tool") != "find_place" or record.get("status") != "finished":
            continue
        for c in (record["response"].get("payload") or {}).get("candidates", []):
            code = iso2(c.get("country", ""))
            problems = []
            if c.get("area_km2", 0) > MAX_AREA_KM2:
                problems.append(f"{c['area_km2']:,.0f} km² is over the {MAX_AREA_KM2:,.0f} km² the building export takes")
            if code not in supported:
                problems.append(f"no energy constants for {c.get('country')} yet (have {', '.join(sorted(supported))})")
            found.append({"ref": c["ref"], "name": c.get("display_name", ""), "key": city_key(c.get("display_name", "")),
                          "country": c.get("country"), "country_iso2": code, "area_km2": c.get("area_km2"),
                          "admin_level": c.get("admin_level"), "bbox": c.get("bbox"), "outline": c.get("preview"),
                          "call_id": record.get("call_id"), "problems": problems})
    return {"candidates": found}


# --- 3D context grids ------------------------------------------------------------------


def context_grids(bbox: list[float]) -> list[dict]:
    """The export_grid arguments of the 3D context of a city box: one 200 m box around it and the city at 20 m,
    cut into east-west strips that stay under the cell limit. Rounded, so the same box gives the same calls."""
    import math

    w, s, e, n = bbox
    dx, dy = SURROUNDINGS_MARGIN_DEG
    calls = [{"area": {"bbox": [round(w - dx, 3), round(s - dy, 3), round(e + dx, 3), round(n + dy, 3)]},
              "layers": SURROUNDINGS_LAYERS, "cell_m": 200}]
    width_m = (e - w) * 111_320 * math.cos(math.radians((s + n) / 2))
    height_m = (n - s) * 111_132
    strips = max(1, math.ceil(width_m / 20 * height_m / 20 / FINE_MAX_CELLS))
    edges = [round(s + (n - s) * i / strips, 4) for i in range(strips + 1)]
    calls += [{"area": {"bbox": [round(w, 4), lo, round(e, 4), hi]}, "layers": FINE_LAYERS, "cell_m": 20}
              for lo, hi in zip(edges, edges[1:])]
    return calls


def missing_context(bbox: list[float], records: list[dict]) -> list[dict]:
    done = [r.get("arguments") for r in records if r.get("tool") == "export_grid" and r.get("status") == "finished"
            and r.get("files") and not any("error" in f for f in r["files"])]
    return [call for call in context_grids(bbox) if call not in done]


# --- register --------------------------------------------------------------------------


def area_ref(record: dict) -> str | None:
    return ((record.get("arguments") or {}).get("area") or {}).get("shapes_ref")


def collect(ref: str, records: list[dict]) -> dict:
    """From the logged calls (any session) of one boundary: the newest finished check_city, the grids covering the
    layers the design chain reads, and the protected areas. Raises ValueError naming what is missing."""
    check = [r for r in records if r.get("tool") == "check_city" and r.get("status") == "finished"
             and (r.get("arguments") or {}).get("boundary_ref") == ref]
    if not check:
        raise ValueError(f"no finished check_city for boundary {ref}")
    grids, covered = [], set()
    for r in reversed(records):  # newest first; keep a grid only when it adds layers
        if r.get("tool") != "export_grid" or r.get("status") != "finished" or area_ref(r) != ref:
            continue
        if not r.get("files") or any("error" in f for f in r["files"]):
            continue
        layers = set((r.get("arguments") or {}).get("layers", []))
        if layers - covered:
            grids.append(r)
            covered |= layers
    missing = REQUIRED_LAYERS - covered
    if missing:
        raise ValueError(f"no finished, downloaded export_grid for layers {sorted(missing)}")
    # The layer sets in the order citybench reads them: population and hazards first.
    grids.sort(key=lambda r: 0 if "population" in r["arguments"]["layers"] else 1)
    protected = [r for r in records if r.get("tool") == "export_features" and r.get("status") == "finished"
                 and area_ref(r) == ref and (r.get("arguments") or {}).get("kind") == "protected_areas"]
    protected_id = None
    if protected and protected[-1].get("files"):
        path = ROOT / protected[-1]["files"][0]["path"]
        if path.is_file() and json.loads(path.read_text()).get("features"):
            protected_id = protected[-1]["call_id"]
    return {"check_city": check[-1]["call_id"], "grids": [r["call_id"] for r in grids], "protected": protected_id}


def register(ref: str, name: str, country: str, country_name: str, key: str | None, bbox: list | None,
             root: Path = ROOT) -> dict:
    if country not in supported_countries():
        raise ValueError(f"country {country} has no energy constants (tools/energy_constants.json)")
    records = sorted(calllog.load_records(root), key=lambda r: r.get("time_utc", ""))
    found = collect(ref, records)
    if bbox is None:
        places = [c for r in records if r.get("tool") == "find_place" and r.get("status") == "finished"
                  for c in (r["response"].get("payload") or {}).get("candidates", []) if c.get("ref") == ref]
        if not places:
            raise ValueError(f"no logged find_place returned boundary {ref}")
        bbox = places[-1]["bbox"]
    key = key or city_key(name)
    import citybench  # after the records: citybench reads data/autocity/ at import

    taken = {c["key"]: c for c in citybench.CITIES}
    path = root / "data" / "autocity" / f"{key}.json"
    if key in taken and not path.is_file():
        key = f"{key}_{country.lower()}"
        path = root / "data" / "autocity" / f"{key}.json"
    if path.is_file() and json.loads(path.read_text())["ref"] != ref:
        raise ValueError(f"{path.relative_to(root)} holds another boundary; pass --key")
    unmodelled = unmodelled_shares({"key": key, "name": name, **found}, root)
    entry = {"key": key, "name": name.split(",")[0].strip(), "display_name": name, "country": country,
             "country_name": country_name, "ref": ref, "bbox": [round(v, 4) for v in bbox],
             "centre": [round((bbox[0] + bbox[2]) / 2, 4), round((bbox[1] + bbox[3]) / 2, 4)], **found,
             "added_by": "tools/autocity/cli.py register"}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(entry, indent=1, ensure_ascii=False) + "\n")
    named = name_receipts(key, ref, records, root)
    return {"named": named, "city": entry, "file": str(path.relative_to(root)), "unmodelled": unmodelled}


def receipt_names(key: str, ref: str, records: list[dict]) -> list[tuple[str, list[str]]]:
    """The keys the twin's city panel reads, as `calllog name` arguments per record: the same keys and units as
    Seattle's, pointing into this city's newest finished check_city and the find_place that returned its boundary."""
    out = []
    check = [r for r in records if r.get("tool") == "check_city" and r.get("status") == "finished"
             and (r.get("arguments") or {}).get("boundary_ref") == ref]
    if check:
        payload = check[-1]["response"].get("payload") or {}
        numbers = []
        for name, pointer, unit in (("residents_2025", "/payload/population_2025", "residents"),
                                    ("hazards_passing", "/payload/hazard_check/count", "hazards"),
                                    ("green_ha", "/payload/land_today/green_ha", "ha"),
                                    ("biomass_carbon_t", "/payload/land_today/biomass_carbon_t", "t C")):
            if calllog_value(check[-1], pointer) is not None:
                numbers.append(f"{key}.{name}={pointer}::{unit}")
        for i, hazard in enumerate(payload.get("hazards", [])):
            for field, what, unit in (("residents_in_zone", "residents", "residents"), ("built_m2_in_zone", "built_m2", "m2")):
                if isinstance(hazard.get(field), (int, float)):
                    numbers.append(f"{key}.{hazard['layer']}.{what}=/payload/hazards/{i}/{field}::{unit}")
        out.append((check[-1]["id"], numbers))
    for r in reversed(records):
        if r.get("tool") == "find_place" and r.get("status") == "finished":
            found = [i for i, c in enumerate((r["response"].get("payload") or {}).get("candidates", [])) if c.get("ref") == ref]
            if found:
                out.append((r["id"], [f"{key}.boundary.area_km2=/payload/candidates/{found[0]}/area_km2::km2"]))
                break
    return out


def calllog_value(record: dict, pointer: str):
    try:
        return calllog.resolve_pointer(record["response"], pointer)
    except Exception:
        return None


def name_receipts(key: str, ref: str, records: list[dict], root: Path = ROOT) -> int:
    count = 0
    for record_id, numbers in receipt_names(key, ref, records):
        if numbers:
            with contextlib.redirect_stdout(io.StringIO()):
                if calllog.main(["name", record_id, *sum((["--number", n] for n in numbers), [])]) != 0:
                    raise RuntimeError(f"calllog name {record_id} failed")
            count += len(numbers)
    return count


def unmodelled_shares(city: dict, root: Path = ROOT) -> dict[str, float]:
    """Per hazard zone, the share of the city's cells the toolkit leaves without a value (not modelled)."""
    import citybench
    import numpy as np

    index = citybench.files_by_call_id(root)
    with contextlib.redirect_stdout(io.StringIO()):
        bands, *_ = citybench.load_city(city, root, index)
    inside = ~np.isnan(bands["population"])
    return {h: round(float(np.isnan(bands[b])[inside].mean()), 4) for h, b in citybench.ZONE_BANDS.items()}


# --- evaluate, accept ------------------------------------------------------------------


def summary(cards: list[dict]) -> dict:
    """The numbers the improvement agent compares: per style, residents left in each zone and the cost of the move."""
    today = cards[0]
    zones = list(today["hazards"])
    result = {"today": {"residents_in_zones": {h: round(today["hazards"][h]["residents"]) for h in zones},
                        "total": round(sum(today["hazards"][h]["residents"] for h in zones))}, "styles": {}}
    for c in cards[1:]:
        rise = max(max(v["residents"] - today["hazards"][h]["residents"], v["built_m2"] - today["hazards"][h]["built_m2"])
                   for h, v in c["hazards"].items())
        total = sum(c["hazards"][h]["residents"] for h in zones)
        result["styles"][c["design"]] = {
            "residents_in_zones": {h: round(c["hazards"][h]["residents"]) for h in zones},
            "total": round(total),
            "reduction": round(1 - total / result["today"]["total"], 4) if result["today"]["total"] else None,
            "moved": round(c["moved"]),
            "mean_move_km": round(c["mean_move_km"], 2),
            "share_moved_within_3km": c.get("share_moved_within_3km"),
            "cap": c["style"]["cap"],
            "floors_max": c["style"]["floors_max"],
            "max_floors": c["style"]["max_floors"],
            "new_homes_ha": round(c["style"]["receiving_ha"], 1),
            "largest_rise": round(rise, 1),
            "valid": rise <= 0.5 and c["style"]["floors_max"] <= c["style"]["max_floors"],
        }
    return result


def best_style(result: dict) -> str | None:
    """Fewest residents left in the zones among valid styles; fewer movers, then shorter moves break ties."""
    valid = {n: s for n, s in result["styles"].items() if s["valid"]}
    if not valid:
        return None
    return min(valid, key=lambda n: (valid[n]["total"], valid[n]["moved"], valid[n]["mean_move_km"]))


def evaluate(key: str, rules: dict | None, styles: list[str] | None, root: Path = ROOT) -> dict:
    import designer

    started = time.time()
    with contextlib.redirect_stdout(io.StringIO()):  # the solvers print progress; stdout carries JSON only
        cards, *_ = designer.run(key, root, styles, rules=rules)
    result = summary(cards)
    result.update(city=key, rules=rules, best=best_style(result), seconds=round(time.time() - started, 1))
    trials = root / "runs" / "autocity" / key / "trials.jsonl"
    trials.parent.mkdir(parents=True, exist_ok=True)
    with trials.open("a") as f:
        f.write(json.dumps(result, default=float) + "\n")
    return result


def accept(key: str, rules: dict, why: str, root: Path = ROOT) -> dict:
    import designer

    _, styles = designer.load_styles()
    clean = autocity_registry.validate_rules(rules, styles)
    path = autocity_registry.rules_path(key, root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({**clean, "why": why}, indent=1, ensure_ascii=False) + "\n")
    return {"accepted": clean, "file": str(path.relative_to(root))}


# --- finalize --------------------------------------------------------------------------


def run_step(args: list[str], root: Path) -> str:
    done = subprocess.run(args, cwd=root, capture_output=True, text=True)
    if done.returncode != 0:
        raise RuntimeError(f"{' '.join(args)} failed ({done.returncode}): {(done.stderr or done.stdout)[-1500:]}")
    return done.stdout


def finalize(key: str, root: Path = ROOT) -> dict:
    """Write the city's styles with receipts, drop the receipts they replace, check the log, rebuild the twin data."""
    py = ["uv", "run", "python"]
    run_step(py + ["tools/designer.py", "--city", key, "--write", "--log"], root)
    run_step(py + ["tools/calllog.py", "prune"], root)
    check = run_step(py + ["tools/calllog.py", "check", "--used", f"data/styles/{key}.json"], root)
    run_step(py + ["tools/build_twin_data.py", "--city", key], root)  # only this city; the others stay as they are
    out = result(key, root)
    out["log_check"] = check.strip().splitlines()[-1:]
    if out["style"]:
        model3d(key, out["style"], root)
    return out


def result(key: str, root: Path = ROOT) -> dict:
    """What the result view shows for a finished city (#i173), read from its files: the styles, the best one, the
    rules the agent accepted with its reason, and the default-rules baseline the improvement started from."""
    styles = root / "data" / "styles" / f"{key}.json"
    if not styles.is_file():
        raise KeyError(f"no finished plan for {key}")
    data = summary(json.loads(styles.read_text())["designs"])
    style = best_style(data)
    out = {"city": key, "style": style, "summary": data,
           "map_url": f"/explorer.html?city={key}" + (f"&style={style}&view=plan" if style else "")}
    out["twin_url"] = f"/future.html?city={key}" if style else out["map_url"]
    rules = autocity_registry.rules_path(key, root)
    out["rules"] = json.loads(rules.read_text()) if rules.is_file() else None
    trials = root / "runs" / "autocity" / key / "trials.jsonl"
    rows = [json.loads(line) for line in trials.read_text().splitlines() if line.strip()] if trials.is_file() else []
    base = next((r for r in rows if not r.get("rules") and r.get("best")), None)
    out["baseline"] = {"style": base["best"], "total": base["styles"][base["best"]]["total"]} if base else None
    out["trials"] = len(rows)
    return out


def model3d(key: str, style: str, root: Path = ROOT) -> None:
    """The 3D model of today and the plan (tools/model3d/future_any.py): the whole-city shapes of the style first,
    which the model's plan reader joins with the style's cells."""
    py = ["uv", "run", "python"]
    run_step(py + ["tools/shapes.py", "--city", key, "--style", style, "--write"], root)
    run_step(py + ["tools/model3d/future_any.py", "--city", key, "--style", style], root)


# --- command line ----------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="autocity", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    c = sub.add_parser("candidates")
    c.add_argument("--session", required=True)
    r = sub.add_parser("register")
    r.add_argument("--ref", required=True)
    r.add_argument("--name", required=True)
    r.add_argument("--country", required=True, help="ISO 3166 alpha-2")
    r.add_argument("--country-name", default="")
    r.add_argument("--key")
    e = sub.add_parser("evaluate")
    e.add_argument("--city", required=True)
    e.add_argument("--rules", help="JSON: {\"shared\": {...}, \"caps\": {style: cap}}")
    e.add_argument("--styles", default="")
    a = sub.add_parser("accept")
    a.add_argument("--city", required=True)
    a.add_argument("--rules", required=True)
    a.add_argument("--why", required=True)
    f = sub.add_parser("finalize")
    f.add_argument("--city", required=True)
    m = sub.add_parser("model3d", help="only the 3D model of an accepted city")
    m.add_argument("--city", required=True)
    m.add_argument("--style", required=True)
    x = sub.add_parser("context", help="the 3D context grids of a box that are not logged yet")
    x.add_argument("--bbox", nargs=4, type=float, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "candidates":
            return out(candidates(args.session))
        if args.command == "register":
            return out(register(args.ref, args.name, args.country, args.country_name, args.key, None))
        if args.command == "evaluate":
            rules = json.loads(args.rules) if args.rules else None
            return out(evaluate(args.city, rules, [s for s in args.styles.split(",") if s] or None))
        if args.command == "accept":
            return out(accept(args.city, json.loads(args.rules), args.why))
        if args.command == "finalize":
            return out(finalize(args.city))
        if args.command == "model3d":
            model3d(args.city, args.style)
            return out({"city": args.city, "twin_url": f"/future.html?city={args.city}"})
        if args.command == "context":
            return out({"missing": missing_context(args.bbox, calllog.load_records(ROOT))})
    except (ValueError, KeyError, RuntimeError) as error:
        return out({"error": f"{type(error).__name__}: {error}"}, 1)
    return 2


if __name__ == "__main__":
    sys.exit(main())
