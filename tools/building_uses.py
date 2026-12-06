"""Planning uses for retained buildings on resident-free hazard cells (#i134).

Source footprints have heights/IDs but no use classes. Never invent a school,
care facility, port or industrial inventory from population or coordinates.
"""
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

import buildings_after
import calllog
import designer
import exposure

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "seattle.building_uses.compact_sponge"
CLASSES = ("nonoccupied_heritage_preservation", "flood_tolerant_nonoccupied_storage", "nonoccupied_restricted_asset")
RULES = {
    "status": "planning rule, not a measured property or completed conversion of any building",
    "source_use_attributes": "The exported Seattle building features provide ID/height/floors, not use classes. Unknown remains unknown.",
    "nonoccupied_heritage_preservation": "Keep the protected physical building; no residential or regular public/work occupancy in the scored zone. Preservation and event access require a site-specific assessment; no safety credit.",
    "flood_tolerant_nonoccupied_storage": "On resident-free cells touched by floods but no scored ground/fire hazard: designate only flood-tolerant, nonhazardous, nonoccupied storage pending survey and retrofit. No school, care or sleeping use. This is a proposed conversion class, not an identified port/industrial building.",
    "nonoccupied_restricted_asset": "On scored landslide/liquefaction/wildfire cells: closed, mothballed shells or noncritical monitoring/landscape equipment enclosures, with no regular occupancy. Decommission occupied functions and restrict access. Retained physical assets remain exposed; no structural adequacy is inferred.",
    "school_care": "Relocate school, childcare, healthcare and residential-care functions outside all five scored zones. The footprint exports do not identify these uses. The separate #i150 OSM audit identifies school/hospital sites, not a complete care inventory or building-use join; those mapped sites receive a planning rule below, with no destination or completed-relocation credit.",
    "port_industry": "Retain port/industrial functions only after identification and site-specific review, with flood-compatible equipment/storage, no hazardous releases and no vulnerable/sleeping use. No regular occupancy is authorised by this ledger. These exports do not identify which buildings are port or industry.",
    "occupancy_limit": "Zero residents is a census-grid quantity, not measured zero workers or visitors. The nonoccupation rule is a future planning commitment; compliance is unmeasured.",
    "scoring": "No building is removed or made safe in the scored account by assigning a use. All physical retained buildings stay in exposure.csv.",
}


def planned_use(held, shares):
    """One proposed use class from existing preservation and coarse hazard rules."""
    if held:
        return CLASSES[0]
    if any(shares[h] > 0 for h in ("landslide", "liquefaction", "wildfire")):
        return CLASSES[2]
    return CLASSES[1]


def facility_policy(root):
    """Sourced site functions remain distinct from unlabelled building footprints."""
    source = "data/functional-exposure/facilities.geojson"
    policies = []
    classes = ("school", "hospital", "port", "hazmat")
    for feature in json.loads((root / source).read_text())["features"]:
        props = feature["properties"]
        category = props["class"]
        if category not in classes:
            continue
        hazards = props["today"]["hazards"]
        exposed = [h for h, values in hazards.items() if values["exposed"]]
        unknown = [h for h, values in hazards.items() if values["unknown_cells"]]
        if not exposed and not unknown:
            continue
        rule = ("Relocate occupied school/hospital function outside all five zones; destination unassigned" if category in ("school", "hospital") else
                "Only flood-compatible nonoccupied port infrastructure pending site review; ground/fire exposure needs separate engineering; no occupied operating approval" if category == "port" else
                "Relocate fuel/chemical function and remove hazardous storage from scored zones; destination and remediation unassigned")
        if not exposed:
            rule = "Survey unmapped hazard cells before deciding; no safety or relocation credit"
        policies.append({"source_id": props["id"], "source_class": category, "name": props["name"],
                         "exposed_hazards": exposed, "unknown_hazards": unknown, "planning_rule": rule,
                         "destination_assigned": False, "measured_relocation": False,
                         "source_urls": props["source_urls"]})
    rows = [{"hazard": h, "source_class": c,
             "mapped_exposed_sites_subject_to_rule": sum(p["source_class"] == c and h in p["exposed_hazards"] for p in policies),
             "mapped_sites_with_unknown_hazard_cells": sum(p["source_class"] == c and h in p["unknown_hazards"] for p in policies)}
            for h in ("flood_river", "flood_coast", "landslide", "liquefaction", "wildfire") for c in classes]
    return source, policies, rows


def main():
    cards, _, _, city, _ = designer.run("seattle", ROOT, ["compact_sponge"])
    inputs, card = city["inputs"], cards[1]
    full_shape, inside = inputs["shape"], inputs["inside"]

    def full(values):
        out = np.zeros(full_shape)
        out[inside] = values
        return out.ravel()

    today, plan = full(inputs["today"]), full(card["_plan"])
    held = full(inputs["_held"]).astype(bool)
    kept = np.where(held, 1., buildings_after.kept_share(today, plan))
    shares = {h: full(s) for h, s in inputs["shares"].items()}
    data = exposure.load("seattle", ROOT)
    if data["inside"].shape != inside.shape or not np.array_equal(data["inside"], inside):
        raise ValueError("Building and shown-plan grids differ")
    buildings = exposure.read_buildings(data["building_paths"])
    cells = exposure.cells_of_buildings(data, buildings)["index"]
    flags_path = ROOT / "data/exposure/seattle-building-flags.csv"
    with flags_path.open() as stream:
        touch = {row["id"]: row for row in csv.DictReader(stream)}
    ledger = []
    for i, feature in enumerate(buildings["features"]):
        cell = int(cells[i])
        if cell < 0 or plan[cell] > 1e-6 or kept[cell] <= 1e-6:
            continue
        props = feature.get("properties") or {}
        identifier = str(feature.get("id") or props.get("id"))
        weights = {h: float(s[cell]) for h, s in shares.items()}
        touches = {h: int(touch.get(identifier, {}).get(f"{h}_touch", 0)) for h in shares}
        if not any(weights.values()) and not any(touches.values()):
            continue
        row, col = divmod(cell, full_shape[1])
        source_class = props.get("class") or props.get("subtype") or "unknown"
        ledger.append({"id": identifier, "cell": f"r{row}c{col}", "lon": float(buildings["lon"][i]),
                       "lat": float(buildings["lat"][i]), "source_use_class": source_class,
                       "planning_use_class": planned_use(bool(held[cell]), {h: max(weights[h], touches[h]) for h in shares}),
                       "retained_share": float(kept[cell]),
                       "residents_after_in_cell": float(plan[cell]), "heritage": bool(held[cell]),
                       **{f"{h}_weight": w * kept[cell] for h, w in weights.items()},
                       **{f"{h}_touch": touches[h] for h in shares}})
    rows = []
    for hazard in shares:
        for use in CLASSES:
            selected = [r for r in ledger if r["planning_use_class"] == use]
            rows.append({"hazard": hazard, "planning_use_class": use,
                         "weighted_buildings": sum(r[f"{hazard}_weight"] for r in selected),
                         "touch_buildings": sum(r[f"{hazard}_touch"] * r["retained_share"] for r in selected)})
    expected = json.loads((ROOT / "data/exposure/seattle--compact_sponge-buildings.json").read_text())
    for hazard in shares:
        total = sum(r["weighted_buildings"] for r in rows if r["hazard"] == hazard)
        if abs(total - expected["rows"][hazard]["cell_share"]["stay_empty"]) > .01:
            raise ValueError(f"Use ledger does not reconcile with retained resident-free buildings: {hazard}: {total}")
        touched = sum(r["touch_buildings"] for r in rows if r["hazard"] == hazard)
        if abs(touched - expected["rows"][hazard]["touch"]["stay_empty"]) > .01:
            raise ValueError(f"Footprint-touch use ledger does not reconcile: {hazard}: {touched}")
    facility_source, policies, facility_rows = facility_policy(ROOT)
    folder = ROOT / "data/building-uses"
    folder.mkdir(exist_ok=True)
    base = folder / "seattle-compact_sponge"
    with base.with_suffix(".csv").open("w") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(ledger[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(ledger)
    result = {"city": "seattle", "style": "compact_sponge", "rules": RULES, "rows": rows,
              "unique_retained_footprints_in_scored_cells_without_residents": len(ledger),
              "source_use_class_counts": {c: sum(r["source_use_class"] == c for r in ledger) for c in sorted({r["source_use_class"] for r in ledger})},
              "planning_use_class_unique_counts": {c: sum(r["planning_use_class"] == c for r in ledger) for c in CLASSES},
              "retained_touch_on_resident_cells_excluded": {h: expected["rows"][h]["touch"]["stay_lived"] for h in shares},
              "footprints_identified_as_school_or_care": None, "footprints_identified_as_port_or_industry": None,
              "mapped_facility_rules": policies, "mapped_facility_rows": facility_rows,
              "facility_scope": "#i150 OSM site/campus groups, not footprint-use assignments or complete care/industrial inventories. Existing-site exposure stays unchanged until sourced destinations exist. Function relocation costs and service continuity are outside the residential mover/floor budget.",
              "ledger": str(base.with_suffix(".csv").relative_to(ROOT)),
              "ledger_sha256": hashlib.sha256(base.with_suffix(".csv").read_bytes()).hexdigest(),
              "method": "Original footprint ID on its exported 100 m cell; keep share from population change, heritage retained; resident-free after <=1e-6. Weighted counts use scored cell shares, touch counts reuse original fine footprint flags. Hazards overlap; do not sum hazards into unique buildings. Planned use is assigned from heritage/hazard class only, not inferred existing use."}
    base.with_suffix(".json").write_text(json.dumps(result, indent=1) + "\n")
    table = "| Hazard | Proposed use class (planning rule) | Weighted buildings | Footprint-touch buildings |\n|---|---|---:|---:|\n"
    table += "\n".join(f"| {r['hazard']} | {r['planning_use_class']} | {r['weighted_buildings']:,.2f} | {r['touch_buildings']:,.2f} |" for r in rows) + "\n"
    table += "\nThe fine footprint-touch count also retains assets on cells with after-plan residents. They are outside this resident-free ledger and receive no nonoccupation label. Zero scored grid residents is not a household/building-occupancy safety claim\n\n"
    table += "| Hazard | Retained footprint-touch buildings on resident cells, excluded |\n|---|---:|\n"
    table += "\n".join(f"| {h} | {v:,.2f} |" for h, v in result["retained_touch_on_resident_cells_excluded"].items()) + "\n"
    table += "\nMapped function rules use separate site units, not the footprint counts above. No destination is assigned and no relocation or exposure reduction is credited\n\n"
    table += "| Hazard | Source function | Exposed mapped sites subject to rule | Sites with unknown hazard cells |\n|---|---|---:|---:|\n"
    table += "\n".join(f"| {r['hazard']} | {r['source_class']} | {r['mapped_exposed_sites_subject_to_rule']} | {r['mapped_sites_with_unknown_hazard_cells']} |" for r in facility_rows) + "\n"
    base.with_suffix(".md").write_text(table)
    numbers = [(f"{PREFIX}.{r['hazard']}.{r['planning_use_class']}.{measure}", json.dumps(r[measure]), "buildings")
               for r in rows for measure in ("weighted_buildings", "touch_buildings")]
    numbers += [(f"{PREFIX}.unique_retained_footprints", str(len(ledger)), "buildings")]
    numbers += [(f"{PREFIX}.{c}.unique_footprints", str(v), "buildings") for c, v in result["planning_use_class_unique_counts"].items()]
    numbers += [(f"{PREFIX}.{h}.occupied_cell_touch_excluded", json.dumps(v), "buildings") for h, v in result["retained_touch_on_resident_cells_excluded"].items()]
    numbers += [(f"{PREFIX}.facility.{r['hazard']}.{r['source_class']}.{key}", str(r[key]), "sites")
                for r in facility_rows for key in ("mapped_exposed_sites_subject_to_rule", "mapped_sites_with_unknown_hazard_cells")]
    sources = list(dict.fromkeys(city["sources"] + data["sources"] + [str(p.relative_to(ROOT)) for p in data["building_paths"]] +
              ["data/heritage/seattle-districts.geojson", str(flags_path.relative_to(ROOT)),
               "data/styles/seattle-compact_sponge.geojson", "data/exposure/seattle--compact_sponge-buildings.json",
               str(base.with_suffix(".csv").relative_to(ROOT)), str(base.with_suffix(".json").relative_to(ROOT)), facility_source, "tools/building_uses.py"]))
    calllog.make_own_record(ROOT, "tools/building_uses.py: retained original footprints on resident-free scored cells; "
                           "planning-only uses from heritage/hazard classes; unknown original use stays unknown; no building exposure credit", sources, numbers,
                           "Codex: adopt revised plan")
    print(table)
    print(f"{len(ledger)} distinct original footprints; source use classes: {result['source_use_class_counts']}")


if __name__ == "__main__":
    main()
