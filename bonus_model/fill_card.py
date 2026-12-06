"""Fill the generated tables of MODEL_CARD.md from the result files, so no number is typed.

Each table sits between `<!--NAME-->` and `<!--/NAME-->`; a bare `<!--NAME-->` is filled the first time.

    uv run --project bonus_model python bonus_model/fill_card.py
"""

from __future__ import annotations

import json
import re

from common import CITIES, HERE, MANIFEST, RESULTS, YEARS

CARD = HERE / "MODEL_CARD.md"
NAMES = {"lisbon": "Lisbon", "hamburg": "Hamburg", "san_francisco": "San Francisco", "new_orleans": "New Orleans",
         "kochi": "Kōchi", "jakarta": "Jakarta", "wellington": "Wellington", "cape_town": "Cape Town"}


def table(header: list[str], rows: list[list]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    return "\n".join(lines + ["| " + " | ".join(str(c) for c in row) + " |" for row in rows])


def scenes() -> str:
    manifest = json.loads(MANIFEST.read_text())
    rows = []
    for city in CITIES:
        e = manifest[city]
        rows.append([NAMES[city], str(e["bbox"])] + [f"{e['scenes'][y]['date']} `{e['scenes'][y]['call_id']}`" for y in YEARS]
                    + [f"`{e['labels']['call_id']}`", f"`{e['hazards']['call_id']}`"])
    return table(["Tile", "Box (west, south, east, north)", "Scene 2018", "Scene 2021", "Scene 2025", "Labels", "Hazards"], rows)


def per_city() -> str:
    folds = json.loads((RESULTS / "metrics.json").read_text())["folds"]
    rows = []
    for city in CITIES:
        for year in YEARS:
            f = folds[city][year]
            u = f["unet"]
            rows.append([NAMES[city], f["scene_date"], f"{u['cells']:,}", f"{u['accuracy']:.3f}", f"{u['iou']['built']:.3f}",
                         f"{u['iou']['green']:.3f}", f"{u['iou']['water']:.3f}", f"{u['built_precision']:.3f}",
                         f"{u['built_recall']:.3f}", f"{u['built_f1']:.3f}", f"{f['baseline']['accuracy']:.3f}",
                         f"{f['ghsl_built_surface_2025']['pearson_r']:.2f}"])
    return table(["Held-out tile", "Scene", "Cells", "Accuracy", "IoU built", "IoU green", "IoU water", "Built precision",
                  "Built recall", "Built F1", "Baseline accuracy", "GHSL r"], rows)


def zone() -> str:
    areas = json.loads((RESULTS / "zone_area.json").read_text())
    rows = []
    for hazard in ["flood_river", "flood_coast", "landslide", "liquefaction", "wildfire"]:
        tiles = [v[hazard] for v in areas.values() if hazard in v]
        total = {k: sum(t[k] for t in tiles) for k in tiles[0]}
        rows.append([f"`{hazard}`", len(tiles), f"{total['zone_km2']:.1f}", f"{total['built_km2_model']:.1f}",
                     f"{total['built_km2_worldcover']:.1f}", f"{total['built_km2_model'] / total['built_km2_worldcover']:.2f}",
                     f"{total['green_km2_model']:.1f}", f"{total['green_km2_worldcover']:.1f}"])
    return table(["Hazard", "Tiles with the zone", "Zone on land, km²", "Built, model, km²", "Built, WorldCover, km²",
                  "Model / WorldCover", "Green, model, km²", "Green, WorldCover, km²"], rows)


def top10() -> str:
    finds = json.loads((RESULTS / "finds.json").read_text())
    picked = []
    for city in CITIES:
        mine = [f for f in finds if f["city"] == city]
        flood = [f for f in mine if f["class"] == "built" and f["hazard"].startswith("flood")]
        picked.append(max(flood, key=lambda f: f["hazard_value"]) if flood else mine[0])
    green = [f for f in finds if f["class"] == "green" and f["hazard"] == "flood_river" and f not in picked]
    picked += sorted(green, key=lambda f: -f["hazard_value"])[:10 - len(picked)]
    rows = [[f["id"], f"![{f['id']}](results/{f['chip']})", f["class"], f"`{f['hazard']}`", f["hazard_value"],
             f"{f['lat']}, {f['lon']}", f["area_m2"], f["worldcover_agrees_share"],
             f"{f['scene_date']} `{f['scene_call_id']}`", f"`{f['hazard_call_id']}`"] for f in picked]
    return (table(["Find", "Chip", "Class", "Hazard", "Hazard value", "Lat, lon", "Area in zone, m²", "WorldCover agrees (share)",
                   "Scene and receipt", "Hazard receipt"], rows)
            + "\n\nHazard value: metres of water for `flood_river` (1-in-500-year flood, mean over the block); "
              "for the other hazards the share of the block inside the zone.")


def failures() -> str:
    rows = [[NAMES[f["city"]], f["scene_date"], f"![{f['city']}](results/{f['chip']})", f"{f['lat']}, {f['lon']}",
             f"{f['wrong_share_in_window']:.2f}", f"{f['wrong_share_in_tile']:.2f}"]
            for f in json.loads((RESULTS / "failures.json").read_text())]
    return table(["Tile", "Scene", "Image, label, prediction", "Centre lat, lon", "Wrong cells in the window (share)",
                  "Wrong cells in the tile (share)"], rows)


def main() -> None:
    text = CARD.read_text()
    for name, make in {"SCENES": scenes, "PER_CITY": per_city, "ZONE": zone, "TOP10": top10, "FAILURES": failures}.items():
        block = f"<!--{name}-->\n{make()}\n<!--/{name}-->"
        pattern = re.compile(rf"<!--{name}-->(.*?<!--/{name}-->)?", re.S)
        if not pattern.search(text):
            raise SystemExit(f"marker {name} missing in {CARD.name}")
        text = pattern.sub(lambda _: block, text, count=1)
    CARD.write_text(text)
    print("filled", CARD)


if __name__ == "__main__":
    main()
