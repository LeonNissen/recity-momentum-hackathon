"""Capacity at the fixed shelter cells and station access for the fixed plan's movers (#i129).

No solver is run and no plan, site, shape or exposure file is changed. The saved whole-city
shapes supply the after population; the original toolkit grids supply today's population.
Run: uv run python tools/smart_capacity.py --write --log
GTFS acquisition: uv run python tools/smart_capacity.py --fetch-gtfs --write --log
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import subprocess
import sys
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
from shapely import STRtree
from shapely.geometry import box, shape

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calllog  # noqa: E402
import citybench  # noqa: E402
import exposure  # noqa: E402
import protect  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "seattle.smart_capacity.compact_sponge"
REFERENCE_DATE = date(2026, 12, 6)
USABLE_SHARE = 0.50  # our assumption: half gross floor area available, not an occupancy survey
M2_PER_PERSON = 4.5  # Sphere 2018 shelter standard 3, p254: urban/cold-climate minimum
SPHERE = "https://disasterlaw.ifrc.org/sites/default/files/media/disaster_law/2021-01/Sphere-Handbook-2018-EN.pdf#page=288"
FEEDS = {
    "sound-transit": "https://www.soundtransit.org/GTFS-rail/40_gtfs.zip",
    "king-county": "https://www.soundtransit.org/GTFS-KCM/google_transit.zip",
    "monorail": "https://raw.githubusercontent.com/Seattle-Monorail-Services/gtfs/main/96_gtfs.zip",
}
FEED_FOLDER = "data/siting/rail-inputs"
PLAN = "data/shapes/seattle-compact_sponge.geojson"
SHELTERS = "data/siting/seattle-shelters.geojson"
STOPS = "data/siting/seattle-stops.geojson"
OUTPUT = "data/siting/seattle-smart-capacity.json"
# Same metres-per-degree approximation used for building areas in tools/exposure.py,
# at the centre of Seattle. A common local plane keeps station and cell distances comparable.
ORIGIN = np.array([-122.33, 47.60])
SCALE = np.array([111_320.0 * math.cos(math.radians(ORIGIN[1])), 111_132.0])


def xy(lonlat):
    return (np.asarray(lonlat, dtype=float) - ORIGIN) * SCALE


def fetch_gtfs(root: Path) -> None:
    """Keep the unmodified agency feeds and acquisition hashes; later runs are offline."""
    folder = root / FEED_FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    manifest = {"downloaded_utc": datetime.now(timezone.utc).isoformat(), "feeds": {},
                "provider_page": "https://www.soundtransit.org/help-contacts/business-information/open-transit-data-otd/otd-downloads",
                "terms": "https://www.soundtransit.org/help-contacts/business-information/open-transit-data-otd/transit-data-terms-use",
                "notice": "Agency data provided AS IS; users receiving these feeds are subject to the linked Transit Data Terms of Use."}
    for name, url in FEEDS.items():
        path = folder / f"{name}.zip"
        fetched = subprocess.run(["curl", "--fail", "--silent", "--show-error", "--location", "--max-time", "90",
                                  "--output", str(path), "--write-out", "%{url_effective}", url], check=True, capture_output=True, text=True)
        payload = path.read_bytes()
        manifest["feeds"][name] = {"url": url, "final_url": fetched.stdout,
                                    "sha256": hashlib.sha256(payload).hexdigest(), "bytes": len(payload)}
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


def table(archive, name):
    return list(csv.DictReader(io.StringIO(archive.read(name).decode("utf-8-sig")))) if name in archive.namelist() else []


def active_services(calendar, exceptions, when):
    """Any service in the reference week, keeping weekday commuter stations on a Sunday.

    Future-only trips and expired service are excluded. Exceptions override the calendar.
    """
    active = set()
    weekdays = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
    for offset in range(-6, 1):
        day = when + timedelta(days=offset)
        stamp = day.strftime("%Y%m%d")
        current = {r["service_id"] for r in calendar
                   if r["start_date"] <= stamp <= r["end_date"] and r[weekdays[day.weekday()]] == "1"}
        for r in exceptions:
            if r["date"] == stamp:
                if r["exception_type"] == "1":
                    current.add(r["service_id"])
                elif r["exception_type"] == "2":
                    current.discard(r["service_id"])
        active.update(current)
    return active


def rail_stations(root: Path) -> dict:
    """Actual boarding points used by rail trips, including streetcars and monorail, not buses."""
    points, summary = [], {}
    for name in FEEDS:
        with zipfile.ZipFile(root / FEED_FOLDER / f"{name}.zip") as archive:
            routes = {r["route_id"]: r for r in table(archive, "routes.txt") if r["route_type"] in {"0", "1", "2", "12"}}
            services = active_services(table(archive, "calendar.txt"), table(archive, "calendar_dates.txt"), REFERENCE_DATE)
            trips = {r["trip_id"]: r["route_id"] for r in table(archive, "trips.txt")
                     if r["route_id"] in routes and r["service_id"] in services}
            used = {}
            for row in table(archive, "stop_times.txt"):
                if row["trip_id"] in trips and not (row.get("pickup_type") == "1" and row.get("drop_off_type") == "1"):
                    used.setdefault(row["stop_id"], set()).add(trips[row["trip_id"]])
            stops = {r["stop_id"]: r for r in table(archive, "stops.txt")}
            for sid in sorted(used):
                row = stops[sid]
                points.append({"type": "Feature", "id": f"{name}:{sid}",
                               "geometry": {"type": "Point", "coordinates": [float(row["stop_lon"]), float(row["stop_lat"])]},
                               "properties": {"feed": name, "stop_id": sid, "name": row["stop_name"],
                                              "parent_station": row.get("parent_station", ""),
                                              "routes": sorted(used[sid])}})
            summary[name] = {"rail_boarding_points": len(used), "rail_routes": routes,
                             "feed_info": table(archive, "feed_info.txt")}
    return {"type": "FeatureCollection", "reference_date": REFERENCE_DATE.isoformat(),
            "method": "Boarding points of rail trips serving any day in the preceding seven days; platform points retained; union reach counts residents once.",
            "sources": summary, "features": points}


def site_cells(sites, transform):
    cells = []
    for site in sites:
        lon, lat = site["geometry"]["coordinates"]
        col, row = ~transform @ (lon, lat)
        col, row = math.floor(col), math.floor(row)
        west, north = transform @ (col, row)
        east, south = transform @ (col + 1, row + 1)
        cells.append(box(west, south, east, north))
    return cells


def capacities(sites, cells, building_paths, root=ROOT):
    """Clip footprints to each fixed site cell; never borrow a neighbouring building.

    Floor area crossing a cell boundary is split, not counted twice. Export duplicates
    with an ID are counted once; an ID-less feature uses its canonical geometry as key.
    """
    tree, seen = STRtree(cells), set()
    buildings = [[] for _ in sites]
    for path in building_paths:
        for feature in json.loads(path.read_text())["features"]:
            props, geometry = feature.get("properties") or {}, feature.get("geometry")
            if props.get("placeholder") or not geometry or geometry["type"] not in {"Polygon", "MultiPolygon"}:
                continue
            bid = feature.get("id") or props.get("id") or json.dumps(geometry, sort_keys=True)
            if bid in seen:
                continue
            seen.add(bid)
            footprint = shape(geometry)
            if not footprint.is_valid:
                footprint = footprint.buffer(0)
            for i in tree.query(footprint, predicate="intersects"):
                clipped = footprint.intersection(cells[i])
                area = float(clipped.area * SCALE.prod())
                if area <= 0:
                    continue
                floors = exposure.floors(props)
                source = "num_floors" if props.get("num_floors") else "height_m / 3 m rounded, minimum 1" if props.get("height_m") else "missing height: assume 1 floor"
                buildings[i].append({"id": bid, "export": str(path.relative_to(root)), "footprint_in_site_m2": area,
                                     "floors": floors, "floors_source": source, "height_m": props.get("height_m"),
                                     "height_source": props.get("height_source"), "floor_m2": area * floors})
    out = []
    for site, parts in zip(sites, buildings):
        floor = sum(p["floor_m2"] for p in parts)
        out.append({"id": site["id"], "lonlat": site["geometry"]["coordinates"], "buildings": parts,
                    "status": "building floor-area estimate; availability unverified" if parts else "no building in site cell; capacity 0",
                    "footprint_m2": sum(p["footprint_in_site_m2"] for p in parts), "gross_floor_m2": floor,
                    "usable_share": USABLE_SHARE, "m2_per_person": M2_PER_PERSON,
                    "usable_floor_m2": floor * USABLE_SHARE,
                    "capacity_persons": math.floor(floor * USABLE_SHARE / M2_PER_PERSON)})
    return out


def within(points, targets, radius):
    if not len(targets):
        return np.zeros(len(points), dtype=bool)
    return cKDTree(targets).query(points)[0] <= radius


def mover_access(today, plan, points, existing, proposed):
    leaving, arriving = np.maximum(today - plan, 0), np.maximum(plan - today, 0)
    total = float(leaving.sum())
    if abs(total - arriving.sum()) > 0.2:
        raise ValueError("the fixed plan does not conserve mover population within shapes rounding tolerance")
    before = within(points, existing, 500)
    after = within(points, np.concatenate([existing, proposed]), 500)
    old = float(leaving[before].sum())
    new = float(arriving[after].sum())
    # Equal cohorts; shapes are rounded to .001 person, leaving a tiny population mismatch.
    return {"movers": total, "arrivals": float(arriving.sum()), "old_home_near_existing": old,
            "new_home_near_existing_plus_sited": new, "share_old": old / total, "share_new": new / total,
            "old_home_near_existing_plus_sited": float(leaving[after].sum()),
            "new_home_near_existing": float(arriving[before].sum())}


def run(root: Path):
    data = exposure.load("seattle", root)
    inside, transform = data["inside"], data["transform"]
    today = data["bands"]["population"][inside].astype(float)
    saved = json.loads((root / PLAN).read_text())
    full = np.zeros(inside.shape)
    for feature in saved["features"]:
        cell = feature["properties"]["cell"]
        row, col = cell[1:].split("c")
        props = feature["properties"]
        # Saved shapes round population to .001. Copy today's unrounded value on
        # unchanged cells, so ~13k tiny rounding differences do not invent movers.
        full[int(row), int(col)] = (data["bands"]["population"][int(row), int(col)]
                                    if props["residents"] == props["residents_today"] else props["residents"])
    plan = full[inside]
    rows, cols = np.nonzero(inside)
    lon = transform.c + (cols + 0.5) * transform.a
    lat = transform.f + (rows + 0.5) * transform.e
    points = xy(np.column_stack([lon, lat]))
    sites = json.loads((root / SHELTERS).read_text())["features"]
    stops = json.loads((root / STOPS).read_text())["features"]
    capacity = capacities(sites, site_cells(sites, transform), data["building_paths"], root)
    site_xy = xy([s["geometry"]["coordinates"] for s in sites])
    zone = plan * np.maximum.reduce([np.nan_to_num(data["bands"][citybench.ZONE_BANDS[h]])[inside] for h in protect.GROUND_ZONES])
    near_zone = within(site_xy, points[zone > 0], 800)
    for site, near in zip(capacity, near_zone):
        site["within_800m_of_zone_residents"] = bool(near)
    places = sum(s["capacity_persons"] for s, near in zip(capacity, near_zone) if near)
    positive = np.array([s["capacity_persons"] > 0 for s in capacity])
    shelter = {"sites": len(sites), "empty_sites": sum(not s["buildings"] for s in capacity),
               "capacity_all_sites": sum(s["capacity_persons"] for s in capacity),
               "zone_residents": float(zone.sum()), "capacity_within_800m_of_zone": places,
               "places_per_zone_resident": places / float(zone.sum()) if zone.sum() > 0 else None,
               "zone_residents_with_nonzero_capacity_in_reach": float(zone[within(points, site_xy[positive], 800)].sum()),
               "zone_residents_with_any_site_in_reach": float(zone[within(points, site_xy, 800)].sum())}
    stations = rail_stations(root)
    transport = mover_access(today, plan, points, xy([f["geometry"]["coordinates"] for f in stations["features"]]),
                             xy([f["geometry"]["coordinates"] for f in stops]))
    # Compare directly to the saved style, so results.py can run after all producers.
    headline = json.loads((root / "data/styles/seattle.json").read_text())
    shown = next(d for d in headline["designs"] if d["design"] == "compact_sponge")
    if abs(transport["movers"] - shown["moved"]) > 1:
        raise ValueError(f"saved plan does not match published cohorts: movers {transport['movers']}, residual {shelter['zone_residents']}")
    sources = data["sources"] + [str(p.relative_to(root)) for p in data["building_paths"]]
    sources += [PLAN, SHELTERS, STOPS, "tools/smart_capacity.py", "tools/exposure.py", "tools/protect.py"]
    sources += [f"{FEED_FOLDER}/{name}.zip" for name in FEEDS] + [f"{FEED_FOLDER}/manifest.json"]
    return {"city": "seattle", "style": "compact_sponge", "plan_ref": saved["metadata"]["shapes_ref"],
            "method": {"capacity_formula": "floor(sum(clipped footprint m2 * floors) * usable share / m2 per person)",
                       "site": "existing 100 m grid cell containing each shelter point; footprint clipped to cell, no nearby building borrowed",
                       "usable_share": USABLE_SHARE, "usable_share_source": "own unverified assumption: half the gross floor area is available",
                       "m2_per_person": M2_PER_PERSON, "space_source": SPHERE,
                       "space_standard": "Sphere Handbook 2018, shelter and settlement standard 3, printed p254: 4.5–5.5 m2/person urban/cold settings; choose 4.5",
                       "floors": "num_floors, else max(1, round(height_m / 3)); else 1; 3 m and fallback are assumptions from tools/exposure.py",
                       "distance": "straight line from 100 m cell centres on Seattle local flat plane; upper bound on walking access",
                       "zone_cohort": "same as headline: population times maximum share of four ground zones, lower bound on union",
                       "capacity_total": "each site's capacity counted once if any positive zone population cell is within 800 m; no allocation or adequacy claim",
                       "movers": "old=max(today-plan,0), new=max(plan-today,0); saved shapes rounded to .001 person, unchanged cells use original today to avoid artificial movers; total difference <=0.2; not tracked individuals",
                       "rail": f"old homes: existing GTFS rail boarding points; new homes: same plus the {len(stops)} regenerated sited stops; no service/frequency or operating claim",
                       "reference_date": REFERENCE_DATE.isoformat()},
            "sources": list(dict.fromkeys(sources)), "shelters": shelter, "transport": transport,
            "building_toolkit_call_ids": data["building_call_ids"],
            "sites": capacity}, stations


def log_result(root, result):
    numbers = []
    for group in ("shelters", "transport"):
        for key, value in result[group].items():
            unit = "share" if key.startswith("share_") else "places/resident" if key == "places_per_zone_resident" else "persons" if "capacity" in key else "count" if key in {"sites", "empty_sites"} else "residents"
            numbers.append((f"{PREFIX}.{group}.{key}", json.dumps(value), unit))
    for site in result["sites"]:
        numbers.append((f"{PREFIX}.site.{site['id']}.capacity_persons", json.dumps(site["capacity_persons"]), "persons"))
    current = {key for key, _, _ in numbers}
    previous = calllog.number_index(calllog.load_records(root))
    numbers += [(key, "null", entry.get("unit")) for key, entry in previous.items()
                if key.startswith(PREFIX + ".") and key not in current]
    record = calllog.make_own_record(root, step="tools/smart_capacity.py: fixed saved plan and shelter cells; clipped toolkit building footprints x floors x 0.5 / 4.5 m2 (Sphere 2018 standard 3, source URL in output); unique capacity within 800 m of residual-zone cells; GTFS rail boarding points existing today and existing plus sited after; positive population deltas for the same mover cohort. Unverified usable share and building availability, no capacity allocation.",
                                    sources=result["sources"] + [OUTPUT, "data/siting/seattle-existing-rail.geojson"], numbers=numbers,
                                    writer="Codex: shelter capacity and mover transit")
    print(f"own receipt {record['id']}: {len(numbers)} numbers")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch-gtfs", action="store_true")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--log", action="store_true")
    args = parser.parse_args()
    if args.fetch_gtfs:
        fetch_gtfs(ROOT)
    result, stations = run(ROOT)
    if args.write:
        (ROOT / OUTPUT).write_text(json.dumps(result, indent=2) + "\n")
        (ROOT / "data/siting/seattle-existing-rail.geojson").write_text(json.dumps(stations, indent=2) + "\n")
    if args.log:
        if not args.write:
            parser.error("--log requires --write")
        log_result(ROOT, result)
    print(json.dumps({"shelters": result["shelters"], "transport": result["transport"]}, indent=2))


if __name__ == "__main__":
    main()
