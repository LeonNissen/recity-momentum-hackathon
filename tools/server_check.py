"""Server check of a plan: what the toolkit's `read_sites` says about the plan's new-home cells (#i63).

The claim "no one moved into new danger" comes from our own solver on exported grids. This tool picks
new-home cells of a style by a fixed rule, and turns the logged `read_sites` answers for exactly those
cells into a table with one receipt per cell.

    uv run python tools/server_check.py --city seattle --style compact_sponge --sites   # the sites to send
    uv run python tools/server_check.py --city seattle --style compact_sponge           # write the table

Step by step: print the sites, call `read_sites` with them in a Claude Code session (layers `LAYERS`,
the city's boundary ref; the server answers about 8 polygons per call, carry on with `offset`), log the
session's calls (`tools/log_session_calls.py`), then write the table. Python standard library only.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAYERS = ["flood_river", "flood_coast", "landslide", "liquefaction", "wildfire"]
LARGEST, DRAWN, SEED = 10, 10, 63


def pick(style_file: Path) -> list[dict]:
    """The LARGEST new-home cells by residents (ties by file order) and DRAWN more by a seeded draw."""
    features = json.loads(style_file.read_text())["features"]
    new = [(i, f) for i, f in enumerate(f for f in features if f["properties"]["kind"] == "new homes")]
    big = sorted(new, key=lambda x: (-x[1]["properties"]["residents"], x[0]))[:LARGEST]
    rest = [x for x in new if x not in big]
    drawn = random.Random(SEED).sample(rest, min(DRAWN, len(rest)))
    sites = []
    for tag, group in (("L", big), ("R", drawn)):
        for n, (index, f) in enumerate(group, 1):
            ring = [[round(x, 6), round(y, 6)] for x, y in f["geometry"]["coordinates"][0]]
            sites.append({"id": f"{tag}{n:02d}", "type": "Feature",
                          "geometry": {"type": "Polygon", "coordinates": [ring]},
                          "properties": {"residents": f["properties"]["residents"], "cell_index": index}})
    return sites


def answers(sites: list[dict]) -> dict[str, dict]:
    """Per site id the newest logged read_sites answer for exactly this polygon and these layers."""
    want = {s["id"]: s["geometry"] for s in sites}
    found: dict[str, dict] = {}
    for path in sorted((ROOT / "data" / "calls").glob("*-read_sites-*.json")):
        rec = json.loads(path.read_text())
        if rec.get("status") != "finished" or rec["arguments"].get("layers") != LAYERS:
            continue
        sent = {s["id"]: s["geometry"] for s in rec["arguments"].get("sites") or []}
        for site in rec["response"]["payload"]["sites"]:
            if site["id"] in want and sent.get(site["id"]) == want[site["id"]]:
                found[site["id"]] = {"call_id": rec["call_id"], "record": rec["id"],
                                     "data_version": rec.get("data_version"), "site": site}
    return found


def table(city: str, style: str, sites: list[dict], found: dict[str, dict]) -> tuple[dict, str]:
    rows, flagged, limits = [], [], []
    for s in sites:
        a = found[s["id"]]
        site = a["site"]
        ring = s["geometry"]["coordinates"][0]
        lon = round(sum(p[0] for p in ring[:4]) / 4, 5)
        lat = round(sum(p[1] for p in ring[:4]) / 4, 5)
        exposure = {hz: site["exposure"][hz] for hz in LAYERS}
        in_zone = {hz: e["zone_share"] for hz, e in exposure.items() if e["zone_share"]}
        for hz, e in exposure.items():
            if not e["modelled"] or e.get("reason"):
                limits.append(f"`{s['id']}` {hz}: {e.get('reason') or 'not modelled'}")
        row = {"id": s["id"], "picked": "largest" if s["id"].startswith("L") else f"random draw, seed {SEED}",
               "cell_index": s["properties"]["cell_index"], "lon": lon, "lat": lat,
               "residents_plan": s["properties"]["residents"], "outside_boundary": site["outside_boundary"],
               "zone_share": {hz: exposure[hz]["zone_share"] for hz in LAYERS},
               "flood_river_max_m": site["values"]["flood_river"]["max"],
               "landslide_classes": site["values"]["landslide"]["shares"],
               "liquefaction_classes": site["values"]["liquefaction"]["shares"],
               "wildfire_classes": site["values"]["wildfire"]["shares"],
               "call_id": a["call_id"], "record": a["record"], "data_version": a["data_version"]}
        rows.append(row)
        if in_zone or site["outside_boundary"]:
            flagged.append(row)
    data = {"city": city, "style": style, "layers": LAYERS,
            "rule": {"largest": LARGEST, "drawn": DRAWN, "seed": SEED,
                     "note": "largest by residents, ties by order in the style file; the draw is from the other new-home cells"},
            "cells_checked": len(rows), "cells_in_any_zone": len(flagged), "limits": limits, "cells": rows}

    def classes(shares):
        return ", ".join(f"{k} {v:.0%}" for k, v in (shares or {}).items()) or "none"

    lines = [f"# Server check: {city}, style `{style}`", "",
             f"Made by `tools/server_check.py` (#i63). The plan's claim \"no one moved into new danger\" is our own model on "
             f"exported grids. Here the toolkit itself is asked: `read_sites` on {len(rows)} of the plan's new-home cells "
             f"(100 m polygons from `data/styles/{city}-{style}.geojson`), the {LARGEST} with the most residents and "
             f"{DRAWN} drawn at random with seed {SEED}. Zone share is the server's `exposure.<hazard>.zone_share`, "
             "the measure `check_city` uses.", "",
             f"**Result: {len(flagged)} of {len(rows)} cells lie in a flood, landslide, liquefaction or wildfire zone, by the server's answer.**",
             "", "This is a sample of the new-home cells, not all of them, and it checks where the cells stand, "
             "not the residents the plan puts there (those are our model). Shaking (0.1 g or more) covers the whole city and is not in the table.", "",
             "| Cell | Picked | Lat, lon | Residents in the plan | River flood | Coastal flood | Landslide | Liquefaction | Wildfire | Landslide class | Liquefaction class | Receipt |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        z = r["zone_share"]
        lines.append(f"| {r['id']} | {r['picked']} | {r['lat']}, {r['lon']} | {r['residents_plan']:g} | "
                     + " | ".join(f"{z[hz]:.0%}" for hz in LAYERS)
                     + f" | {classes(r['landslide_classes'])} | {classes(r['liquefaction_classes'])} | `{r['call_id']}` |")
    lines += ["", "The five percent columns are the share of the cell inside each zone."]
    if limits:
        lines += ["", "Limits the server named:", ""] + [f"- {x}" for x in limits]
    lines += ["", f"Full answers: `data/calls/` (records {', '.join(sorted({'`' + r['record'] + '`' for r in rows}))}); "
              f"numbers per cell: `data/server-check/{city}-{style}.json`.", ""]
    return data, "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--city", required=True)
    parser.add_argument("--style", required=True)
    parser.add_argument("--sites", action="store_true", help="print the sites to send to read_sites and stop")
    args = parser.parse_args(argv)
    sites = pick(ROOT / "data" / "styles" / f"{args.city}-{args.style}.geojson")
    if args.sites:
        print(json.dumps(sites, separators=(",", ":")))
        return 0
    found = answers(sites)
    missing = [s["id"] for s in sites if s["id"] not in found]
    if missing:
        print(f"no logged read_sites answer for {missing}", file=sys.stderr)
        return 1
    data, text = table(args.city, args.style, sites, found)
    out = ROOT / "data" / "server-check" / f"{args.city}-{args.style}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=1) + "\n")
    (ROOT / "docs" / "design" / args.city / "server-check.md").write_text(text)
    print(f"{args.city} {args.style}: {data['cells_checked']} cells checked, {data['cells_in_any_zone']} in a zone, "
          f"{len(data['limits'])} limits")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
