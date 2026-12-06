"""Critical functions in Seattle's five toolkit zones (#i150), without inferring facility moves from residents.

Offline rerun: uv run python tools/functional_exposure.py --write --log
Refresh OSM selection: uv run --with osmium==4.3.0 python tools/functional_exposure.py --extract-pbf FILE
The PBF is BBBike's Seattle OSM export; only selected features are stored in git. No paid services.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import rasterio
from rasterio.features import rasterize
from shapely import make_valid
from shapely.affinity import scale
from shapely.geometry import mapping, shape
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calllog  # noqa: E402
import citybench  # noqa: E402
from hazards import hazcommon  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = Path("data/functional-exposure")
CLASSES = {
    "hospital": "Hospitals",
    "fire": "Fire stations",
    "police": "Police stations",
    "school": "Schools",
    "substation": "Substations",
    "water": "Water-treatment plants (named)",
    "wastewater": "Wastewater-treatment plants (named)",
    "water_aux": "Water pumps / other named auxiliary works",
    "wastewater_aux": "Wastewater pumps / storage / other named auxiliary works",
    "water_unspecified": "Other tagged water works (function unverified)",
    "wastewater_unspecified": "Other tagged wastewater works (function unverified)",
    "bridge": "Arterial bridge groups",
    "port": "Port terminal sites (named)",
    "ferry": "Ferry terminals (separate)",
    "hazmat": "Mapped fuel / chemical sites or tanks (proxy)",
}
TITLES = {"flood_river": "River flood, 1 in 500 years", "flood_coast": "Coastal flood, 2100 worst case",
          "liquefaction": "Earthquake liquefaction", "landslide": "Landslide", "wildfire": "Wildfire"}
PBF_URL = "https://download.bbbike.org/osm/bbbike/Seattle/Seattle.osm.pbf"
OWN_WRITER = "Codex: functional exposure (#i150)"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def candidate_classes(tags: dict) -> list[str]:
    """Broad source selection, including port subfeatures that the final audit filters out."""
    result = []
    amenity = tags.get("amenity")
    for value, category in (("hospital", "hospital"), ("fire_station", "fire"), ("police", "police"),
                            ("school", "school"), ("ferry_terminal", "ferry")):
        if amenity == value or (category == "hospital" and (tags.get("healthcare") == "hospital" or (
                tags.get("beds") not in (None, "", "0") and tags.get("emergency") == "yes" and
                (tags.get("healthcare") == "doctor" or amenity == "doctors")))):
            result.append(category)
    if tags.get("man_made") in ("water_works", "wastewater_plant"):
        result.append("water" if tags["man_made"] == "water_works" else "wastewater")
    if re.fullmatch(r"(motorway|trunk|primary|secondary|tertiary)(_link)?", tags.get("highway", "")) \
            and tags.get("bridge") not in (None, "no"):
        result.append("bridge")
    # Ferry terminals stay separate; generic port/harbour boundaries and marinas are not individual terminals.
    if tags.get("industrial") in ("port", "terminal") or re.match(
            r"^(terminal (5|18|30|46|86|91|115)\b|pier (66|91)\b)", tags.get("name", ""), re.I):
        result.append("port")
    if tags.get("industrial") in ("oil", "refinery", "chemical", "petroleum") or \
            (tags.get("man_made") == "storage_tank" and re.search(
                "oil|fuel|diesel|gasoline|petroleum|chemical", tags.get("substance", ""), re.I)) or \
            tags.get("hazardous_material") in ("yes", "storage"):
        result.append("hazmat")
    return result


def classify(tags: dict) -> list[str]:
    """OSM tags with explicit exclusions; no building-height or population inference."""
    result = candidate_classes(tags)
    name = tags.get("name", "")
    if "port" in result and (not re.match(r"^(terminal \d+\b|pier (66|91)\b)", name, re.I) or
            tags.get("highway") or tags.get("leisure") in ("park", "marina") or
            (tags.get("man_made") == "pier" and not re.fullmatch(r"Pier (66|91)", name, re.I))):
        result.remove("port")
    for cls in ("water", "wastewater"):
        if cls in result and re.search(r"pump|regulator|siphon|storage|discharge", name, re.I):
            result[result.index(cls)] = cls + "_aux"
        elif cls in result and not re.search(r"treatment|purification", name, re.I):
            result[result.index(cls)] = cls + "_unspecified"
    return result


def extract_pbf(path: Path, root: Path) -> None:
    """Use pyosmium's area assembler so relation holes and split outer ways are preserved."""
    import osmium  # optional, only the one-time source refresh needs it

    factory = osmium.geom.GeoJSONFactory()
    selected, errors = {}, []
    checksum_path = root / OUT / "sources/bbbike-CHECKSUM.txt"
    expected_md5 = next(line.split()[0] for line in checksum_path.read_text().splitlines()
                        if line.split()[-1] == "Seattle.osm.pbf")
    actual_md5 = hashlib.md5(path.read_bytes(), usedforsecurity=False).hexdigest()
    if actual_md5 != expected_md5:
        raise ValueError("PBF does not match saved BBBike checksum; refresh both dated source files together")

    class Select(osmium.SimpleHandler):
        def save(self, obj, kind, geometry):
            tags = dict(obj.tags)
            if not candidate_classes(tags):
                return
            key = f"{kind}/{obj.orig_id() if kind == 'relation' else obj.id}"
            selected[key] = {"type": "Feature", "id": key, "geometry": geometry,
                             "properties": {"tags": tags, "version": obj.version,
                                            "timestamp": str(obj.timestamp), "source": f"https://www.openstreetmap.org/{key}"}}

        def node(self, obj):
            if candidate_classes(dict(obj.tags)):
                self.save(obj, "node", {"type": "Point", "coordinates": [obj.lon, obj.lat]})

        def way(self, obj):
            if not candidate_classes(dict(obj.tags)):
                return
            try:
                # Areas are replaced by the assembled multipolygon in area(); bridge ways remain lines.
                self.save(obj, "way", json.loads(factory.create_linestring(obj)))
            except (RuntimeError, osmium.InvalidLocationError) as exc:
                errors.append({"id": f"way/{obj.id}", "error": str(exc)})

        def area(self, obj):
            if not candidate_classes(dict(obj.tags)) or candidate_classes(dict(obj.tags)) == ["bridge"]:
                return
            try:
                kind, ident = ("way" if obj.from_way() else "relation"), obj.orig_id()
                geometry = json.loads(factory.create_multipolygon(obj))
                selected[f"{kind}/{ident}"] = {"type": "Feature", "id": f"{kind}/{ident}", "geometry": geometry,
                    "properties": {"tags": dict(obj.tags), "version": obj.version, "timestamp": str(obj.timestamp),
                                   "source": f"https://www.openstreetmap.org/{kind}/{ident}"}}
            except (RuntimeError, osmium.InvalidLocationError) as exc:
                errors.append({"id": f"area/{obj.id}", "error": str(exc)})

    # SimpleHandler applies this after node-location storage and area-member assembly.
    # Untagged geometry nodes still resolve, without millions of redundant Python callbacks.
    Select().apply_file(str(path), locations=True, filters=[osmium.filter.EmptyTagFilter(), osmium.filter.KeyFilter(
        "amenity", "healthcare", "man_made", "bridge", "industrial", "name", "hazardous_material")])
    folder = root / OUT / "sources"
    folder.mkdir(parents=True, exist_ok=True)
    snapshot = {"type": "FeatureCollection", "attribution": "© OpenStreetMap contributors, ODbL 1.0; BBBike Seattle extract",
                "features": [selected[k] for k in sorted(selected)]}
    (folder / "seattle-osm-selected.geojson").write_text(json.dumps(snapshot, ensure_ascii=False) + "\n")
    manifest = {"url": PBF_URL, "extracted_utc": datetime.now(timezone.utc).isoformat(), "pbf_sha256": digest(path),
                "pbf_bytes": path.stat().st_size, "selected_features": len(selected), "geometry_errors": errors,
                "selection_code": "tools/functional_exposure.py:candidate_classes", "licence": "ODbL 1.0",
                "source_page": "https://download.bbbike.org/osm/bbbike/Seattle/",
                "published_checksum_url": "https://download.bbbike.org/osm/bbbike/Seattle/CHECKSUM.txt",
                "published_pbf_md5": expected_md5, "verified_pbf_md5": actual_md5}
    with osmium.io.Reader(str(path)) as reader:
        header = reader.header()
        manifest["osm_replication_timestamp"] = header.get("osmosis_replication_timestamp")
        manifest["extract_bounds"] = str(header.box())
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest))


def normalized(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def inventory(features: list[dict]) -> list[dict]:
    """Campus duplicates collapse only on containment plus matching identity, or an unnamed point/tank.

    Arterial bridge ways form components within 30 m with the same bridge name / road name / ref.
    This is a reproducible crossing proxy, not an official bridge asset register.
    """
    sites = []
    for f in features:
        tags = f["properties"].get("tags", {})
        classes = f["properties"]["classes"] if "classes" in f["properties"] else classify(tags)
        for cls in classes:
            geom = make_valid(shape(f["geometry"]))
            if geom.is_empty:
                continue
            sites.append({"class": cls, "name": tags.get("name") or "", "tags": tags, "geometry": geom,
                          "ids": [str(f["id"])], "urls": [f["properties"]["source"]]})
    # Larger mapped campuses before buildings/points. Preserve separate named facilities inside a campus.
    sites.sort(key=lambda s: (-s["geometry"].area, s["ids"][0]))
    kept = []
    for site in sites:
        parent = None
        for other in kept:
            if site["class"] != other["class"] or site["class"] == "bridge":
                continue
            same_name = bool(site["name"] and normalized(site["name"]) == normalized(other["name"]))
            same_wiki = bool(site["tags"].get("wikidata") and site["tags"].get("wikidata") == other["tags"].get("wikidata"))
            unnamed_child = not site["name"] and (site["geometry"].geom_type == "Point" or site["class"] == "hazmat")
            if other["geometry"].covers(site["geometry"]) and (same_name or same_wiki or unnamed_child):
                parent = other
                break
        if parent:
            parent["ids"].extend(site["ids"])
            parent["urls"].extend(site["urls"])
        else:
            kept.append(site)
    bridges = [s for s in kept if s["class"] == "bridge"]
    kept = [s for s in kept if s["class"] != "bridge"]

    def key(s):
        return s["tags"].get("bridge:name") or s["tags"].get("name") or s["tags"].get("ref") or s["ids"][0]

    while bridges:
        group = bridges.pop(0)
        changed = True
        while changed:
            changed = False
            for candidate in list(bridges):
                if normalized(key(group)) == normalized(key(candidate)) and scale(group["geometry"], 75000, 111132, origin=(0, 0)).distance(
                        scale(candidate["geometry"], 75000, 111132, origin=(0, 0))) <= 30:
                    group["geometry"] = unary_union([group["geometry"], candidate["geometry"]])
                    group["ids"].extend(candidate["ids"])
                    group["urls"].extend(candidate["urls"])
                    bridges.remove(candidate)
                    changed = True
        kept.append(group)
    for site in kept:
        site["id"] = site["class"] + ":" + min(site["ids"])
    return sorted(kept, key=lambda s: s["id"])


def cells(geom, transform, grid_shape):
    """All touched cells in a clipped window, including point and sub-cell polygon geometries."""
    west, south, east, north = geom.bounds
    col0 = max(0, int(np.floor((west - transform.c) / transform.a)))
    col1 = min(grid_shape[1], int(np.floor((east - transform.c) / transform.a)) + 1)
    row0 = max(0, int(np.floor((transform.f - north) / -transform.e)))
    row1 = min(grid_shape[0], int(np.floor((transform.f - south) / -transform.e)) + 1)
    if row0 >= row1 or col0 >= col1:
        return (slice(0, 0), slice(0, 0)), np.zeros((0, 0), bool)
    mask = rasterize([mapping(geom)], out_shape=(row1 - row0, col1 - col0), all_touched=True,
                     transform=transform * rasterio.Affine.translation(col0, row0), dtype="uint8").astype(bool)
    return (slice(row0, row1), slice(col0, col1)), mask


def measure(geom, bands, transform, inside):
    window, drawn = cells(geom, transform, inside.shape)
    drawn &= inside[window]
    result = {"city_cells": int(drawn.sum()), "hazards": {}}
    for h, band in citybench.ZONE_BANDS.items():
        values = bands[band][window][drawn]
        result["hazards"][h] = {"exposed": bool(np.any(values > citybench.TOUCHED)),
            "zone_cells": int(np.sum(values > citybench.TOUCHED)), "unknown_cells": int(np.isnan(values).sum()),
            "max_zone_share": float(np.nanmax(values)) if np.any(np.isfinite(values)) else None}
    return result


def disposition(site, actions):
    action = actions.get(site["id"], {"status": "undecided"})
    status = action.get("status")
    if status not in ("stays", "undecided", "moved with residents"):
        raise ValueError(f"invalid facility disposition {site['id']}: {status}")
    if status != "undecided" and not action.get("source"):
        raise ValueError("a decided facility action needs a source")
    if status == "moved with residents" and not action.get("after_geometry"):
        raise ValueError("a facility move needs an explicit destination, not a resident decline")
    return status, make_valid(shape(action["after_geometry"])) if status == "moved with residents" else site["geometry"]


def run(root: Path, style: str, actions: dict | None = None) -> dict:
    actions = actions or {}
    index = citybench.files_by_call_id(root)
    city = next(c for c in citybench.CITIES if c["key"] == "seattle")
    bands, _, _, sources, _ = citybench.load_city(city, root, index)
    grid_path = root / index[city["grids"][0]]["files"][0]["path"]
    with rasterio.open(grid_path) as src:
        transform = src.transform
    inside = np.isfinite(bands["population"])
    osm_path = root / OUT / "sources/seattle-osm-selected.geojson"
    source_features = json.loads(osm_path.read_text())["features"]
    if not source_features:
        raise ValueError("empty OSM selection cannot establish zero facility exposure")
    config = hazcommon.city_config("seattle")
    sub_record = index[config["substations"]]
    sub_path = sub_record["files"][0]["path"]
    for feature in json.loads((root / sub_path).read_text())["features"]:
        feature["id"] = "toolkit/" + str(feature["id"])
        feature["properties"] = {"classes": ["substation"], "tags": feature.get("properties", {}),
                                 "source": sub_path + "#" + str(feature["id"])}
        source_features.append(feature)
    sources += [sub_path, str(OUT / "sources/seattle-osm-selected.geojson"), str(OUT / "sources/manifest.json"),
                str(OUT / "sources/bbbike-CHECKSUM.txt")]
    toolkit_receipts = []
    for ident in city["grids"] + [config["substations"]]:
        record = index[ident]
        record_path = f"data/calls/{record['id']}.json"
        sources.append(record_path)
        toolkit_receipts.append({"call_id": ident, "record": record_path, "data_version": record.get("data_version"),
                                 "sources": record.get("response", {}).get("sources", [])})
    # Read committed style outputs; never run/rewrite the concurrently revised solver or downstream data.
    style_path = root / f"data/styles/seattle-{style}.geojson"
    summary_path = root / "data/styles/seattle.json"
    style_features = json.loads(style_path.read_text())["features"]
    card = next(c for c in json.loads(summary_path.read_text())["designs"] if c["design"] == style)
    kinds = sorted({f["properties"]["kind"] for f in style_features})
    kind_masks = {}
    for kind in kinds:
        geometries = [f["geometry"] for f in style_features if f["properties"]["kind"] == kind]
        kind_masks[kind] = rasterize(geometries, out_shape=inside.shape, transform=transform, all_touched=False,
                                     dtype="uint8").astype(bool)
    sites, outside = [], 0
    for site in inventory(source_features):
        today = measure(site["geometry"], bands, transform, inside)
        if not today["city_cells"]:
            outside += 1
            continue
        status, after_geometry = disposition(site, actions)
        after = measure(after_geometry, bands, transform, inside)
        if status == "moved with residents" and not after["city_cells"]:
            raise ValueError("moved facility destination outside city coverage; cannot count it as safe")
        window, mask = cells(site["geometry"], transform, inside.shape)
        overlaps = {kind: int((mask & kind_masks[kind][window] & inside[window]).sum()) for kind in kinds}
        sites.append({"id": site["id"], "class": site["class"], "name": site["name"], "source_ids": site["ids"],
            "source_urls": site["urls"], "tags": site["tags"], "geometry": mapping(site["geometry"]),
            "status": status, "action_source": actions.get(site["id"], {}).get("source"),
            "after_geometry": mapping(after_geometry), "today": today, "after": after,
            "style_kind_cells_at_existing_site": overlaps})
    unknown_actions = set(actions) - {s["id"] for s in sites}
    if unknown_actions:
        raise ValueError(f"actions reference missing facilities: {sorted(unknown_actions)}")
    rows = {}
    for h in citybench.ZONE_BANDS:
        rows[h] = {}
        for cls in CLASSES:
            relevant = [s for s in sites if s["class"] == cls]
            rows[h][cls] = {"inventory": len(relevant), "today": sum(s["today"]["hazards"][h]["exposed"] for s in relevant),
                "after": sum(s["after"]["hazards"][h]["exposed"] for s in relevant),
                "unknown_today": sum(s["today"]["hazards"][h]["unknown_cells"] > 0 for s in relevant),
                "unknown_after": sum(s["after"]["hazards"][h]["unknown_cells"] > 0 for s in relevant),
                "moved": sum(s["status"] == "moved with residents" for s in relevant),
                "stays": sum(s["status"] == "stays" for s in relevant),
                "undecided": sum(s["status"] == "undecided" for s in relevant)}
    sources += [str(style_path.relative_to(root)), str(summary_path.relative_to(root)), "tools/functional_exposure.py"]
    sources = list(dict.fromkeys(sources))
    return {"city": "Seattle", "style": style, "sources": sources,
        "toolkit_receipts": toolkit_receipts,
        "source_sha256": {p: digest(root / p) for p in sources},
        "method": "Any mapped geometry touches a city 100 m cell with toolkit zone share > 0.001; unknown reported separately",
        "after_rule": "Existing facility remains exposed unless an explicit sourced facility destination is provided",
        "plan": {"residents": card["residents"], "moved": card["moved"], "residents_in_zones": {
            h: card["hazards"][h]["residents"] for h in citybench.ZONE_BANDS}},
        "outside_city_groups_excluded": outside, "rows": rows, "facilities": sites}


def markdown(result: dict) -> str:
    lines = ["# Seattle functional exposure", "", "Generated by `tools/functional_exposure.py`; our own counts on OSM and toolkit data", "",
        "The residential plan has no sourced facility relocation schedule. **After is the conservative existing-site baseline**, "
        "not proof that a retained function survives. An undecided site is not removed because residents leave its cell", "",
        f"Plan: `{result['style']}`; {result['plan']['moved']:,.0f} residents moved. "
        "Exact inputs and SHA-256 hashes are in `analysis.json`. Facility IDs, geometries, tags, per-zone cells, "
        "and overlap with current style land uses are in `facilities.geojson` and `facilities.csv`", "",
        "Counts below are mapped sites / campus groups, not beds, pupils, workers, service capacity or expected damage. "
        "The bridge row counts same-name/ref components within 30 m; raw OSM ways are retained for inspection. "
        "Hazmat is a partial fuel/chemical tagging proxy, not a hazardous-material inventory. Zero means none found in this source", ""]
    for h, title in TITLES.items():
        lines += [f"## {title}", "", f"Residential zone-weighted exposure after plan: {result['plan']['residents_in_zones'][h]:,.3f}", "",
            "Zone source: S3. Facility sources: S1 (OSM), S2 (toolkit substations)", "",
            "| Class / source | Mapped city total | Today exposed | After exposed | Unknown today / after | Plan disposition (moved / stays / undecided) |",
            "|---|---:|---:|---:|---:|---|"]
        for cls, label in CLASSES.items():
            r = result["rows"][h][cls]
            source = "S2" if cls == "substation" else "S1"
            lines.append(f"| {label} ({source}) | {r['inventory']} | {r['today']} | {r['after']} | {r['unknown_today']} / {r['unknown_after']} | "
                         f"{r['moved']} / {r['stays']} / {r['undecided']} |")
        lines.append("")
    return "\n".join(lines)


def own_numbers(result):
    numbers = []
    for h, classes in result["rows"].items():
        for cls, row in classes.items():
            numbers += [(f"seattle.functional.{result['style']}.{h}.{cls}.{key}", json.dumps(value), "sites") for key, value in row.items()]
    base = f"seattle.functional.{result['style']}"
    numbers += [(f"{base}.plan.{key}", json.dumps(result["plan"][key]), "residents") for key in ("residents", "moved")]
    numbers += [(f"{base}.plan.{h}", json.dumps(value), "residents") for h, value in result["plan"]["residents_in_zones"].items()]
    numbers.append((f"{base}.outside_city_groups_excluded", json.dumps(result["outside_city_groups_excluded"]), "sites"))
    return numbers


def log_result(root: Path, result: dict) -> dict:
    numbers = own_numbers(result)
    record = calllog.make_own_record(root, step="tools/functional_exposure.py: OSM campus containment and 30m bridge grouping; "
        "any geometry touch of current city 100m toolkit zone >0.001; separate unknown coverage; "
        "after retains functions without a sourced destination, never infers moves from residential change",
        sources=result["sources"], numbers=numbers, writer=OWN_WRITER)
    # A changed style/source makes old receipts stale. Retire only this audit's fully superseded snapshots.
    current_keys = {key for key, _, _ in numbers}
    for old_path in (root / "data/calls").glob("*-own-*.json"):
        old = json.loads(old_path.read_text())
        if old.get("writer") != OWN_WRITER or old["id"] == record["id"] or not old.get("numbers"):
            continue
        fully_replaced = all(n["key"] in current_keys for n in old["numbers"])
        stale = any(not (root / s["path"]).is_file() or digest(root / s["path"]) != s["sha256"]
                    for s in old.get("sources", []))
        if fully_replaced and stale:
            old_path.unlink()
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--style", default="compact_sponge")
    parser.add_argument("--extract-pbf", type=Path)
    parser.add_argument("--actions", type=Path, help="optional sourced facility actions keyed by audit facility ID")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--log", action="store_true")
    args = parser.parse_args()
    if args.extract_pbf:
        extract_pbf(args.extract_pbf, ROOT)
        return
    result = run(ROOT, args.style, json.loads(args.actions.read_text()) if args.actions else None)
    if args.actions:
        source = str(args.actions.resolve().relative_to(ROOT))
        result["sources"].append(source)
        result["source_sha256"][source] = digest(args.actions)
    print(markdown(result))
    if args.write:
        out = ROOT / OUT
        out.mkdir(parents=True, exist_ok=True)
        summary = {k: v for k, v in result.items() if k != "facilities"}
        summary["used_numbers"] = [{"receipt": key, "value": json.loads(value), "unit": unit} for key, value, unit in own_numbers(result)]
        (out / "analysis.json").write_text(json.dumps(summary, indent=2) + "\n")
        (out / "tables.md").write_text(markdown(result).rstrip() + "\n")
        features = [{"type": "Feature", "id": s["id"], "geometry": s["geometry"],
                     "properties": {k: v for k, v in s.items() if k != "geometry"}} for s in result["facilities"]]
        (out / "facilities.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": features}, ensure_ascii=False) + "\n")
        with (out / "facilities.csv").open("w") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(["id", "class", "name", "status", "source_ids", "style_kind_cells"] +
                            [f"{h}_{k}" for h in TITLES for k in ("today", "after", "unknown_cells", "max_zone_share")])
            for s in result["facilities"]:
                values = []
                for h in TITLES:
                    t, a = s["today"]["hazards"][h], s["after"]["hazards"][h]
                    values += [int(t["exposed"]), int(a["exposed"]), t["unknown_cells"], t["max_zone_share"]]
                writer.writerow([s["id"], s["class"], s["name"], s["status"], ";".join(s["source_ids"]),
                                 json.dumps(s["style_kind_cells_at_existing_site"])] + values)
        doc = ROOT / "docs/research/seattle-functional-exposure.md"
        if doc.exists():
            begin, end = "<!-- BEGIN FUNCTIONAL TABLES -->", "<!-- END FUNCTIONAL TABLES -->"
            text = doc.read_text()
            if begin not in text or end not in text:
                raise ValueError("research doc lacks generated-table markers; refusing to replace manual prose")
            doc.write_text(text.split(begin)[0] + begin + "\n" + markdown(result) + "\n" + end + text.split(end)[1])
    if args.log:
        log_result(ROOT, result)


if __name__ == "__main__":
    main()
