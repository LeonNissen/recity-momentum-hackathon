"""Print the coverage matrix (markdown) from data/coverage/<city>.json.

Run: uv run python tools/playground/coverage_matrix.py
The result files were written by three agents and differ a little in field names; this reads all of them.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ORDER = ["kochi", "san_francisco", "lisbon", "hamburg", "rotterdam", "miami", "new_orleans", "charleston_sc", "norfolk_va"]
NAMES = {"kochi": "Kōchi", "san_francisco": "San Francisco", "lisbon": "Lisbon", "hamburg": "Hamburg",
         "rotterdam": "Rotterdam", "miami": "Miami", "new_orleans": "New Orleans",
         "charleston_sc": "Charleston", "norfolk_va": "Norfolk"}


def load() -> dict:
    return {slug: json.loads(Path(f"data/coverage/{slug}.json").read_text()) for slug in ORDER}


def stat(city: dict, layer: str) -> dict:
    entry = city["layers"].get(layer, {})
    value = entry.get("stat")
    return value if isinstance(value, dict) else {}


def num(value, digits=0) -> str:
    if value is None or value == "":
        return "–"
    return f"{value:,.{digits}f}"


def mean(city, layer, digits=1):
    return num(stat(city, layer).get("mean", stat(city, layer).get("value")), digits)


def total(city, layer):
    values = stat(city, layer)
    for key, value in values.items():
        if key.startswith("total"):
            return value
    return values.get("mean")


def in_zone(city, layer):
    return city["layers"].get(layer, {}).get("residents_in_zone")


def share_of_residents(city, layer) -> str:
    residents, people = in_zone(city, layer), total(city, "population")
    if residents is None or not people:
        return "–"
    return f"{num(residents)} ({residents / people:.0%})"


def unmodelled(city, layer) -> str:
    entry = city["layers"].get(layer, {})
    text = " ".join(str(entry.get(key) or "") for key in ("note", "reason"))
    found = re.search(r"not modelled for ([\d.]+)%", text)
    return f"{float(found.group(1)):.0f}% of the area" if found else "all modelled"


def class_share(city, layer, name):
    values = stat(city, layer)
    values = values.get("shares", values)
    value = values.get(name)
    return f"{value:.0%}" if isinstance(value, (int, float)) else "–"


def feature(city, kind) -> str:
    entry = city["features"].get(kind, {})
    if entry.get("count") is not None:
        return num(entry["count"])
    found = re.search(r"at least ([\d,]+)", str(entry.get("note")))
    return f"refused, over 150,000 (at least {found.group(1).rstrip(',')})" if found else "refused"


def heights(city) -> str:
    sample = city["buildings_sample"]
    return f"{num(sample['with_height'])} of {num(sample['count'])} ({sample['with_height'] / sample['count']:.0%})"


def floors(city) -> str:
    sample = city["buildings_sample"]
    return f"{sample['with_floors'] / sample['count']:.0%}"


ROWS = [
    ("**Hazard-proof (30)**", None),
    ("Residents 2025", lambda c: num(total(c, "population"))),
    ("In river flood zone (90 m grid)", lambda c: share_of_residents(c, "flood_river")),
    ("In coastal flood zone (30 m grid)", lambda c: share_of_residents(c, "flood_coast")),
    ("Coastal flood: not modelled", lambda c: unmodelled(c, "flood_coast")),
    ("In liquefaction zone (1 km)", lambda c: share_of_residents(c, "liquefaction")),
    ("Liquefaction: not modelled", lambda c: unmodelled(c, "liquefaction")),
    ("In landslide zone (1 km)", lambda c: share_of_residents(c, "landslide")),
    ("In wildfire zone (10 m)", lambda c: share_of_residents(c, "wildfire")),
    ("Quake shaking, mean g", lambda c: mean(c, "quake_pga", 3)),
    ("Days above 35 °C, mean (zone from 30)", lambda c: mean(c, "hot_days", 0)),
    ("**3D twin and Flair (40)**", None),
    ("Buildings in the city", lambda c: feature(c, "buildings")),
    ("With a height, 2 km around the centre", heights),
    ("With a floor count, same sample", floors),
    ("`building_height_100m` grid", lambda c: "did not finish" if c["layers"]["building_height_100m"]["state"] == "did_not_finish" else c["layers"]["building_height_100m"]["state"]),
    ("Roads", lambda c: feature(c, "roads")),
    ("Railways", lambda c: feature(c, "railways")),
    ("Waterways", lambda c: feature(c, "waterways")),
    ("Elevation, mean m", lambda c: mean(c, "elevation", 0)),
    ("Clearest Sentinel-2 scene since 2025", lambda c: c["scene"]["date"]),
    ("**Smart (15)**", None),
    ("Substations", lambda c: feature(c, "substations")),
    ("Power lines", lambda c: feature(c, "power_lines")),
    ("Power plants (WRI, sparse)", lambda c: feature(c, "power_plants")),
    ("Cooling degree days 2041 to 2060", lambda c: mean(c, "cooling_degree_days", 0)),
    ("**Sustainable (15)**", None),
    ("Solar yield, kWh per kWp a day", lambda c: mean(c, "solar_pvout", 2)),
    ("Wind speed at 100 m, m/s", lambda c: mean(c, "wind_speed_100m", 1)),
    ("Tree cover, share of the area", lambda c: class_share(c, "land_cover", "tree cover")),
    ("Built-up, share of the area", lambda c: class_share(c, "land_cover", "built-up")),
    ("Biomass carbon, t", lambda c: num(total(c, "biomass"))),
    ("Protected areas", lambda c: feature(c, "protected_areas")),
]


def main() -> None:
    cities = load()
    print("| | " + " | ".join(NAMES[slug] for slug in ORDER) + " |")
    print("|---|" + "---|" * len(ORDER))
    for label, cell in ROWS:
        if cell is None:
            print(f"| {label} |" + " |" * len(ORDER))
            continue
        cells = []
        for slug in ORDER:
            try:
                cells.append(cell(cities[slug]))
            except (KeyError, TypeError, ZeroDivisionError) as error:
                cells.append(f"? ({type(error).__name__})")
        print(f"| {label} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
