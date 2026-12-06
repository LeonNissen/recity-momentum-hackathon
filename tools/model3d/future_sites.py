"""Seattle project sites in the main model's local east/north metres.

Only source points get x/y. A slope point represents a population-weighted centre,
a grid point its district's reference substation. Neither locates a new facility.
Flair outlines describe candidate study areas. Their checks are not approvals.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESPONSE = "response_agent/results/seattle"
GRID = "data/hazards/seattle"


def _index(rows, key):
    result = {r[key]: r for r in rows}
    if len(result) != len(rows):
        raise ValueError(f"Duplicate site {key}")
    return result


def _xy(project, point):
    x, y = project(*point)
    return [float(x), float(y)]


def _point(project, point):
    x, y = _xy(project, point)
    return dict(lon=point[0], lat=point[1], x=x, y=y)


def _grid_sites(project, read):
    source = f"{GRID}/grid_design.json"
    locations = f"{GRID}/grid_outage.json"
    study, outage = read(source), read(locations)
    if study["inputs"]["substations"] != outage["inputs"]["substations"]:
        raise ValueError("Grid studies use different substation exports")
    stations = _index(outage["substations_table"], "index")
    districts = _index(study["districts"], "index")
    design = study["design"]
    for i, name in zip(design["microgrid_index"], design["microgrids"], strict=True):
        station, district = stations[i], districts[i]
        if station["name"] != name or district["name"] != name:
            raise ValueError(f"Grid district {i} disagrees with reference substation")
        yield dict(
            kind="grid",
            id=f"G{i}",
            name=name,
            source=source,
            location_source=locations,
            **_point(project, [station["lon"], station["lat"]]),
            index=i,
            battery_mwh=district["battery_mwh"],
            critical_load_mw=district["critical_load_mw"],
            cut_hours=design["cut_hours"],
            zones=district["zones"],
            details=(
                f"District reference substation · {district['battery_mwh']:,.1f} MWh modelled for "
                f"{design['cut_hours']} h of critical load using today's population"
            ),
        )


def _flair_sites(project, read, scenario):
    source = "data/flair/seattle-sites.json"
    checks = "data/flair/seattle.json"
    assessed = _index(scenario(checks)["sites"], "id")
    for site in read(source)["sites"]:
        key = site["id"]
        row = assessed.pop(key)
        if (row["concept"], row["use"]) != (site["concept"], site["use"]):
            raise ValueError(f"Stale Flair assessment for {key}")
        # Match tools/flair_sites.py's published table. The raw pass field for
        # aerial and retrofit means no rule was applied, not a successful check.
        verdict = "reported" if site["use"] in ("aerial", "retrofit") else row["verdict"]
        label = {"reported": "reported only", "pass": "passed site check", "fail": "failed site check"}[verdict]
        if row["cells"] == 1:
            scope = ", ".join(row["touches"]) or "no overlap reported for the five screened zones"
        elif not row["cells"]:
            scope = "no eligible cells in the study area"
        else:
            scope = f"{row['cells_clear']:,} of {row['cells']:,} cells clear under the concept rules"
        record = dict(
            kind="flair",
            id=key,
            name=site["concept"],
            source=source,
            assessment_source=checks,
            verdict=verdict,
            use=site["use"],
            reasons=row["reasons"],
            touches=row["touches"],
            cells=row["cells"],
            cells_clear=row["cells_clear"],
            details=f"Candidate {key} · {label} · {scope.replace('_', ' ')}",
        )
        if "point" in site:
            record.update(_point(project, site["point"]))
        for geometry in ("line", "polygon"):
            if geometry in site:
                record[geometry] = [_xy(project, p) for p in site[geometry]]
        for field in ("derive", "heritage", "zone", "empty_only"):
            if field in site:
                record[field] = site[field]
        if "bbox" in site:
            record["bbox_lonlat"] = site["bbox"]
        yield record
    if assessed:
        raise ValueError(f"Flair assessments without sites: {sorted(assessed)}")


def read_sites(project, root=ROOT, *, sources=None):
    """Read the checked-in compact sponge proposals, retaining their distinct IDs even at a shared location."""

    def read(path):
        if sources is not None:
            sources.add(path)
        return json.loads((root / path).read_text())

    def scenario(path):
        data = read(path)
        if data["key"] != "seattle" or data["style"] != "compact_sponge":
            raise ValueError(f"Expected Seattle compact sponge results in {path}")
        return data

    settings = scenario("data/siting/seattle.json")["settings"]
    dock_reach = scenario(f"{RESPONSE}/quake.json")["settings"]["dock_reach_m"]
    scenario(f"{RESPONSE}/landslide.json")
    sites = []
    for kind, source, title, radius in (
        ("shelter", "data/siting/seattle-shelters.geojson", "Proposed shelter", settings["shelter_reach_m"]),
        ("stop", "data/siting/seattle-stops.geojson", "Proposed rail stop", settings["stop_reach_m"]),
        ("dock", f"{RESPONSE}/quake_docks.geojson", "Proposed barge dock", dock_reach),
        ("slope", f"{RESPONSE}/slopes.geojson", "Inhabited slope", None),
    ):
        for feature in read(source)["features"]:
            p, geometry = feature["properties"], feature["geometry"]
            key = feature["id"]
            if geometry["type"] != "Point" or p["id"] != key or p.get("style", "compact_sponge") != "compact_sponge":
                raise ValueError(f"Unexpected site {key} in {source}")
            record = dict(
                kind=kind, id=key, name=f"{title} {key}", source=source, **_point(project, geometry["coordinates"])
            )
            if kind == "slope":
                record.update(
                    shelter=p["shelter"],
                    shelter_km=p["shelter_km"],
                    residents_plan=p["residents_plan"],
                    cells=p["cells"],
                    residents_today=p["residents_today"],
                )
                record["details"] = (
                    f"Slope centre · {p['residents_plan']:,.0f} planned residents in the zone · "
                    f"nearest proposed shelter {p['shelter']} at {p['shelter_km']:.2f} km straight line"
                )
            else:
                group = "residents in the liquefaction zone" if kind == "dock" else "planned residents"
                record.update(reach_m=radius, residents_within_reach=p["residents_within_reach"])
                record["details"] = (
                    f"About {p['residents_within_reach']:,.0f} {group} within {radius:,.0f} m straight line"
                )
                if kind == "dock":
                    record["flood_coast_share"] = p["flood_coast_share"]
            sites.append(record)

    sites.extend(_grid_sites(project, read))
    sites.extend(_flair_sites(project, read, scenario))
    by_id = _index(sites, "id")
    for site in sites:
        if site["kind"] == "slope" and by_id.get(site["shelter"], {}).get("kind") != "shelter":
            raise ValueError(f"Unknown shelter for {site['id']}")
    return sites
