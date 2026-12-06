"""The city is an input: which gauge feeds the forecast, and where its toolkit exports are.

No city is decided (#i2). A city here is a candidate with (a) a boundary ref in
tools/build_twin_data.py and (b) a tide gauge in the UHSLC hourly database. The toolkit files
are found through the call log, never by a hard-coded path, so a new export is picked up.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from build_twin_data import CITIES, city_of, ref_owners  # noqa: E402

# UHSLC station per candidate city (ids read from the UHSLC station list on 5 December 2026).
# `distance_note` says how far the gauge is from the city: the series is the gauge's, not the city's.
GAUGES = {
    "san_francisco": {"uhslc_id": 551, "station": "San Francisco", "distance_note": "in the city (Presidio)"},
    "lisbon": {"uhslc_id": 209, "station": "Cascais", "distance_note": "about 25 km west, open coast"},
    "kochi": {
        "uhslc_id": 353,
        "station": "Kushimoto",
        "distance_note": "a stand-in: about 200 km east on the same Pacific coast; no Kōchi gauge is in the UHSLC database",
    },
    "hamburg": {
        "uhslc_id": 825,
        "station": "Cuxhaven, Steubenhoeft",
        "distance_note": "about 100 km down the Elbe; the surge reaches Hamburg hours later and higher",
    },
}

NEEDED_BANDS = {"elevation", "flood_coast", "population", "water_occurrence"}


def records() -> list[dict]:
    return [json.loads(p.read_text()) for p in sorted((ROOT / "data" / "calls").glob("*.json"))]


def city(city_id: str) -> dict:
    for entry in CITIES:
        if entry["id"] == city_id:
            return entry
    raise SystemExit(f"unknown city {city_id!r}; known: {[c['id'] for c in CITIES]}")


def exports(city_id: str) -> dict:
    """The finest grid that holds the flood bands, and every whole-city feature file, with receipts."""
    recs = records()
    owners = ref_owners(recs)
    grids, features = [], {}
    for rec in recs:
        if rec.get("status") != "finished" or not rec.get("files"):
            continue
        args = rec.get("arguments") or {}
        area = args.get("area") or {}
        owner = city_of(area, owners)
        if not owner or owner["id"] != city_id:
            continue
        item = {"path": ROOT / rec["files"][0]["path"], "call_id": rec.get("call_id"), "record": rec["id"]}
        if rec["tool"] == "export_grid" and NEEDED_BANDS <= set(args.get("layers", [])):
            grids.append((args.get("cell_m", 1e9), -rec["files"][0]["bytes"], item))
        elif rec["tool"] == "export_features" and area.get("shapes_ref"):
            features.setdefault(args.get("kind"), []).append(item)
    if not grids:
        raise SystemExit(f"{city_id}: no export_grid with elevation, flood_coast and population in the call log")
    grids.sort(key=lambda g: (g[0], g[1]))
    return {"grid": grids[0][2], "cell_m": grids[0][0], "features": features}
