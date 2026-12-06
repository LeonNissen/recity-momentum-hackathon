"""Bake the whole-city buildings of the explorer into PMTiles vector tiles (#i14).

`make twin-data` writes `twin/public/data/<city>/buildings_city.geojson`, one plain
GeoJSON per city: 110 MB for Seattle's 300,581 buildings, over GitHub's 100 MB file
limit and slow to fetch. This script runs tippecanoe over that file and writes

    twin/public/data/<city>/buildings_city.pmtiles      one archive, read by HTTP range requests
    twin/public/data/<city>/buildings_city.tiles.json   count, bytes, zooms and the tippecanoe call

`build_twin_data.py` lists the tiles in `cities.json` as `buildings_tiles` as long as
they match the GeoJSON, and calls `build()` here itself when a bake is missing or stale
and tippecanoe is installed. Run this script by hand to force a new bake. Nothing here
calls the toolkit and no number changes: the tiles hold the same footprints with
`height_m`, `num_floors` and `height_source`.

Needs tippecanoe 2.17 or newer on the PATH (`brew install tippecanoe`). A machine
without it still passes `make check` and shows the GeoJSON.

    uv run python tools/build_twin_tiles.py [city ...]
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calllog  # noqa: E402

DATA = Path("twin/public/data")
LAYER = "buildings"
MIN_ZOOM = 9  # a whole city fits one screen between zoom 9 and 11
MAX_ZOOM = 15  # full detail; the map overzooms from here


def available() -> bool:
    return bool(shutil.which("tippecanoe") and shutil.which("tippecanoe-decode"))


def tippecanoe_call(source: Path, out: Path) -> list[str]:
    """The tippecanoe command for one city.

    No tile size or feature limit: with the default 500 KB limit Seattle keeps 34,187 of
    300,581 buildings at zoom 10 and 207,213 at zoom 13, so the whole-city view looks
    empty. Without it a footprint leaves a tile only where it is smaller than one tile
    unit there (166,089 at zoom 10, 287,311 at zoom 12, all but one at zoom 15)."""
    return [
        "tippecanoe", "-o", str(out), "--force", "--quiet",
        "-l", LAYER, f"-Z{MIN_ZOOM}", f"-z{MAX_ZOOM}",
        "--no-tile-size-limit", "--no-feature-limit",
        # A footprint thinner than a tile unit (0.3 m at zoom 15) would otherwise vanish there.
        "--no-tiny-polygon-reduction-at-maximum-zoom",
        "--exclude", "c",  # the centre point is only for the GeoJSON layer
        str(source),
    ]


def top_zoom_count(archive: Path) -> int:
    """How many distinct buildings the top zoom holds, counted with tippecanoe-decode."""
    decode = subprocess.run(
        ["tippecanoe-decode", "-c", "-Z", str(MAX_ZOOM), "-z", str(MAX_ZOOM), str(archive)],
        check=True, capture_output=True, text=True,
    )
    seen = set()
    for line in decode.stdout.splitlines():
        line = line.strip().rstrip(",")
        if not line.startswith('{ "type": "Feature"') and not line.startswith('{"type":"Feature"'):
            continue
        try:
            feature = json.loads(line)
        except ValueError:
            continue
        seen.add((feature.get("properties") or {}).get("n"))
    return len(seen)


def numbered_copy(source: Path, out: Path) -> int:
    """A copy of the GeoJSON with a running number `n` per building, so that a building cut by a
    tile edge is still counted once."""
    data = json.loads(source.read_text())
    for index, feature in enumerate(data["features"]):
        feature["properties"]["n"] = index
    out.write_text(json.dumps(data, separators=(",", ":")))
    return len(data["features"])


def build(city_dir: Path) -> dict | None:
    source = city_dir / "buildings_city.geojson"
    if not source.is_file():
        return None
    out = city_dir / "buildings_city.pmtiles"
    numbered = city_dir / "buildings_city.numbered.geojson"
    count = numbered_copy(source, numbered)
    call = tippecanoe_call(numbered, out)
    start = time.monotonic()
    try:
        subprocess.run(call, check=True)
        seconds = round(time.monotonic() - start, 1)
        at_top = top_zoom_count(out)
    finally:
        numbered.unlink(missing_ok=True)
    info = {
        "file": f"{city_dir.name}/{out.name}",
        "bytes": out.stat().st_size,
        "layer": LAYER,
        "minzoom": MIN_ZOOM,
        "maxzoom": MAX_ZOOM,
        "count": count,
        "count_at_maxzoom": at_top,
        "source_file": f"{city_dir.name}/{source.name}",
        "source_bytes": source.stat().st_size,
        "seconds": seconds,
        "tippecanoe": " ".join(call[:1] + call[4:-1]),
    }
    (city_dir / "buildings_city.tiles.json").write_text(json.dumps(info, indent=1) + "\n")
    return info


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("cities", nargs="*", help="city ids; default: every city with whole-city buildings")
    args = parser.parse_args(argv)
    if not available():
        print("tippecanoe is not installed (brew install tippecanoe); the explorer keeps the GeoJSON")
        return 2
    root = calllog.repo_root(Path.cwd()) / DATA
    dirs = [root / city for city in args.cities] if args.cities else sorted(p for p in root.iterdir() if p.is_dir())
    failed = 0
    for city_dir in dirs:
        info = build(city_dir)
        if info is None:
            if args.cities:
                print(f"{city_dir.name}: no buildings_city.geojson; run make twin-data first")
                failed += 1
            continue
        # A footprint that is thinner than the tile grid everywhere (Seattle has one of 0.1 m)
        # has no area left in a tile. More than 1 in 10,000 missing is a failed bake.
        missing = info["count"] - info["count_at_maxzoom"]
        failed += missing > info["count"] / 10000
        print(f"{city_dir.name}: {info['count']} buildings, {info['count_at_maxzoom']} at zoom {MAX_ZOOM}"
              f"{f' ({missing} missing)' if missing else ''}, {info['source_bytes'] / 1e6:.1f} MB GeoJSON -> "
              f"{info['bytes'] / 1e6:.1f} MB PMTiles in {info['seconds']} s")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
