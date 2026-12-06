"""Check the bonus model's Seattle finds against two sources the model never saw (#i49, #i42).

The by-eye check of the 100 finds was done by the session that wrote the rule, and WorldCover agreement is
agreement with the model's own training reference. Two toolkit layers are neither: the building footprints
(OpenStreetMap and Overture, export_features) and the canopy height (ETH, the tree_height band). Per find:

  inside     the block overlaps the city boundary (the 100 m grid of check_city's boundary)
  built      summed footprint area / modelled in-zone area reaches BUILT_COVER
  green      no footprint centre in the block and mean canopy height at least GREEN_CANOPY_M

A find that passes is "kept"; this is a stricter list, not a proof: no person outside the team has looked.

    uv run python tools/experiments/bonus_finds_check.py            # table on the screen
    uv run python tools/experiments/bonus_finds_check.py --write    # data/bonus/seattle-finds-check.json and .md
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import citybench  # noqa: E402
import exposure  # noqa: E402

BUILT_COVER = 0.15   # assumption: footprints on 15% of a 160 m block is a built block; today's city-wide share is lower
EXCLUSION_FILE = Path(__file__).resolve().parents[2] / 'data/bonus/seattle-publication-exclusions.json'
EXCLUDED_IDS = set(json.loads(EXCLUSION_FILE.read_text())['ids'])

GREEN_CANOPY_M = 10.0  # assumption: a park or wood, not lawn


def check(finds: list[dict], data: dict, buildings: dict) -> list[dict]:
    lon, lat, area = np.asarray(buildings["lon"]), np.asarray(buildings["lat"]), np.asarray(buildings["area_m2"])
    inside, transform, canopy = data["inside"], data["transform"], data["bands"]["tree_height"]
    rows = []
    for f in finds:
        west, south, east, north = f["box"]
        in_box = (lon >= west) & (lon <= east) & (lat >= south) & (lat <= north)
        c0, r0 = ~transform * (west, north)
        c1, r1 = ~transform * (east, south)
        cells = (slice(max(0, int(np.floor(r0))), max(0, int(np.ceil(r1)))), slice(max(0, int(np.floor(c0))), max(0, int(np.ceil(c1)))))
        in_city = bool(inside[cells].any())
        cover = float(area[in_box].sum() / f["area_m2"])
        height = float(np.nanmean(canopy[cells])) if in_city and not np.isnan(canopy[cells]).all() else None
        if not in_city:
            verdict = "outside the city boundary"
        elif f["class"] == "built":
            verdict = "kept" if cover >= BUILT_COVER else f"footprints cover under {BUILT_COVER:.0%}"
        elif f["class"] == "green":
            verdict = "kept" if in_box.sum() == 0 and height is not None and height >= GREEN_CANOPY_M else "a building in the block or low canopy"
        else:
            raise ValueError(f"Unexpected class {f['class']}")
        if verdict == 'kept' and f['id'] in EXCLUDED_IDS:
            verdict = 'excluded: AI-uncertain dominant cover (publication choice)'
        rows.append({"id": f["id"], "box": f["box"], "area_m2": f["area_m2"], "class": f["class"], "lat": f["lat"], "lon": f["lon"], "confidence": f["confidence"],
                     "worldcover_same_class_share": f["worldcover_same_class_share"], "buildings": int(in_box.sum()),
                     "footprint_cover": round(cover, 3), "canopy_height_m": None if height is None else round(height, 1),
                     "inside_boundary": in_city, "verdict": verdict})
    return rows


def markdown(rows: list[dict]) -> str:
    kept = [r for r in rows if r["verdict"] == "kept"]
    by = lambda cls, rs: sum(1 for r in rs if r["class"] == cls)  # noqa: E731
    lines = ["# Seattle bonus finds, checked against footprints and canopy height", "",
             "Candidate audit only. [Reported finds](../../bonus_model/results/seattle/finds.md) retain the original IDs. Footprint ratio sums whole footprints by centre and divides by predicted in-zone class area. The JSON records toolkit calls. The team checked the chips internally and screened candidates against "
             "two toolkit layers the model never saw. Four otherwise-passing built finds are excluded by the separate [publication choice](seattle-publication-exclusions.json), after an AI review found their dominant cover uncertain; no human review and no replacements.", "",
             f"**{len(kept)} of {len(rows)} kept** ({by('built', kept)} built, {by('green', kept)} green). Dropped: "
             + ", ".join(f"{sum(1 for r in rows if r['verdict'] == v)} {v}" for v in sorted({r["verdict"] for r in rows} - {"kept"})) + ".", "",
             "| Find | Class | Lat, lon | Buildings | Footprint ratio | Canopy m | WorldCover same class | Verdict |", "|---|---|---|---|---|---|---|---|"]
    lines += [f"| {r['id']} | {r['class']} | {r['lat']}, {r['lon']} | {r['buildings']} | {r['footprint_cover']:.1%} | "
              f"{'' if r['canopy_height_m'] is None else r['canopy_height_m']} | {r['worldcover_same_class_share']} | {r['verdict']} |" for r in rows]
    return "\n".join(lines) + "\n"


def screen(finds: list[dict], *, write: bool) -> list[dict]:
    root = citybench.repo_root()
    data = exposure.load("seattle", root)
    rows = check(finds, data, exposure.read_buildings(data["building_paths"]))
    if write:
        out = root / "data" / "bonus"
        out.mkdir(parents=True, exist_ok=True)
        audit = {"rule": {"built_cover": BUILT_COVER, "green_canopy_m": GREEN_CANOPY_M},
                 "publication_exclusions": "data/bonus/seattle-publication-exclusions.json",
                 "grid_call_ids": data["city"]["grids"], "building_call_ids": data["building_call_ids"],
                 "finds": rows}
        (out / "seattle-finds-check.json").write_text(json.dumps(audit, indent=1) + "\n")
        (out / "seattle-finds-check.md").write_text(markdown(rows))
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args(argv)
    # Replay the original shortlist, including the candidates excluded from publication.
    audit = citybench.repo_root() / "data/bonus/seattle-finds-check.json"
    rows = screen(json.loads(audit.read_text())["finds"], write=args.write)
    print(markdown(rows).split("| Find |")[0])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
