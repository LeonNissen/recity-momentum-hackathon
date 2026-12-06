"""Package the precomputed twin, without publishing or changing model sources (#i136)."""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import shutil
import subprocess
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIMITS = {"cloudflare_25_mib": 25 * 1024**2, "github_git_100_mib": 100 * 1024**2}


def inventory(folder: Path) -> dict:
    """List every payload file; inventory files themselves are excluded to avoid recursion."""
    rows = [{"path": p.relative_to(folder).as_posix(), "bytes": p.stat().st_size}
            for p in sorted(folder.rglob("*")) if p.is_file() and p.name not in {"assets.csv", "inventory.json"}]
    summary = {"files": len(rows), "total_bytes": sum(r["bytes"] for r in rows),
               "largest": sorted(rows, key=lambda r: r["bytes"], reverse=True)[:20],
               "limits_bytes": LIMITS,
               "exceeds": {key: [r for r in rows if r["bytes"] > limit] for key, limit in LIMITS.items()},
               "github_pages_1gb_fits": sum(r["bytes"] for r in rows) < 1_000_000_000}
    with (folder / "assets.csv").open("w") as handle:
        writer = csv.DictWriter(handle, fieldnames=["path", "bytes", *LIMITS])
        writer.writeheader()
        writer.writerows({**r, **{key: r["bytes"] > limit for key, limit in LIMITS.items()}} for r in rows)
    (folder / "inventory.json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary


def preserve(path: Path) -> None:
    if path.exists():
        path.rename(path.with_name(path.name + ".previous-" + str(time.time_ns())))


def folder_totals(folder: Path) -> dict:
    paths = list(folder.rglob("*"))
    if any(path.is_symlink() for path in paths):
        raise ValueError("Static package must contain files, not links to outside assets")
    files = [path for path in paths if path.is_file()]
    return {"files": len(files), "bytes": sum(path.stat().st_size for path in files),
            "inventory_files": [{"path": name, "bytes": (folder / name).stat().st_size}
                                for name in ["assets.csv", "inventory.json"]]}


def copy_tree(source: Path, target: Path) -> None:
    # APFS copy-on-write, ordinary portable copy elsewhere. Never links into the source assets.
    if shutil.which("sw_vers"):
        subprocess.run(["cp", "-cR", str(source), str(target)], check=True)
    else:
        shutil.copytree(source, target)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "runs/twin-static")
    args = parser.parse_args()
    output = args.output.resolve()
    lite = output.with_name(output.name + "-lite")
    archive = output.with_name(output.name + "-judge.zip")
    public = ROOT / "twin/public"
    for name in ["data/cities.json", "data/seattle/seattle-browser.json", "data/seattle/seattle-today-stream.json",
                 "data/seattle/seattle-hazards.json", "data/seattle/seattle-hazards.bin",
                 "satellite/data.json", "landuse/data.json", "landuse-v2/data.json", "hazard-ml/timeseries.json",
                 "data/waterfront-2080/waterfront-2080.glb", "landmarks/waterfront-2080/manifest.json"]:
        if not (public / name).exists():
            parser.error(f"Missing {name}; run make twin-data first")
    manifests = {name: json.loads((public / "data/seattle" / name).read_text()) for name in
                 ["seattle-browser.json", "seattle-today-stream.json", "seattle-hazards.json"]}
    if len({entry["planId"] for entry in manifests.values()}) != 1:
        parser.error("Proposed, Today and hazard water refer to different plans; rerun make twin-data")
    for path in [output, lite, archive]:
        preserve(path)
    subprocess.run(["node", "static/build.mjs", str(output)], cwd=ROOT / "twin", check=True)
    # Include the asset licences with the downloadable edition.
    licences = output / "licenses"
    licences.mkdir(exist_ok=True)
    for package in (ROOT / "twin/node_modules").iterdir():
        packages = package.iterdir() if package.name.startswith("@") else [package]
        for item in packages:
            if item.is_dir():
                for source in item.glob("[Ll][Ii][Cc][Ee][Nn][Ss]*"):
                    if source.is_file():
                        shutil.copyfile(source, licences / (item.parent.name + "-" + item.name + "-" + source.name))
    tracked_licenses = subprocess.check_output(["git", "ls-files", "*LICENSE*", "*LICENCE*"], cwd=ROOT, text=True)
    for name in tracked_licenses.splitlines():
        source = ROOT / name
        if source.is_file():
            shutil.copyfile(source, licences / source.relative_to(ROOT).as_posix().replace("/", "-"))
    (output / ".nojekyll").touch()
    (output / "START.txt").write_text(
        "Seattle 2080 — prebuilt judge twin\n\n"
        "In this folder run: python3 -m http.server 8000 --bind 127.0.0.1\n"
        "Then open http://127.0.0.1:8000/future.html?path=seattle-pitch-2080\n"
        "Explorer and worst cases: http://127.0.0.1:8000/explorer.html?city=seattle\n"
        "Stop with Ctrl+C. Python 3 is the only runtime; no Node, uv, keys or model rebuild.\n"
        "Use HTTP, not a file:// double click. Bundled imagery supplies the default explorer backdrop.\n"
        "Optional online street basemap: add &basemap=online to the explorer URL (needs internet).\n"
        "Autocity is a saved-city catalog here; it cannot launch agents.\n"
        "The lite edition omits monolithic GLB downloads and redundant GeoJSON/full audit.\n"
        "The default streamed model, Today, all source maps and all ML galleries remain.\n")
    full_summary = inventory(output)
    copy_tree(output, lite)
    city_data = json.loads((lite / "data/cities.json").read_text())
    removed = []
    for city in city_data["cities"]:
        if city.get("buildings_tiles") and city.get("buildings_city"):
            relative = city.pop("buildings_city")["file"]
            path = lite / "data" / relative
            if path.exists():
                removed.append({"path": str(path.relative_to(lite)), "bytes": path.stat().st_size})
                path.unlink()
    (lite / "data/cities.json").write_text(json.dumps(city_data, separators=(",", ":")))
    seattle = lite / "data/seattle"
    for name in ["seattle-2080-browser.glb", "seattle-today-browser.glb"]:
        path = seattle / name
        if path.exists():
            removed.append({"path": str(path.relative_to(lite)), "bytes": path.stat().st_size})
            path.unlink()
    manifest = json.loads((seattle / "seattle-browser.json").read_text())
    # Preserve every inspection cell, omit only the non-browser export audit already excluded by #i114.
    (seattle / "seattle-plan.json").write_bytes(gzip.decompress((seattle / manifest["plan"]).read_bytes()))
    page = lite / "future.html"
    page.write_text(page.read_text().replace("</head>", "<style>.download{display:none!important}</style></head>"))
    lite_summary = inventory(lite)
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as bundle:
        for path in sorted(lite.rglob("*")):
            if path.is_file():
                bundle.write(path, "twin-static-judge/" + path.relative_to(lite).as_posix())
    report = {"source_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "source_tree_dirty": bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True).strip()),
              "model": {name: {key: model.get(key) for key in ["schema", "version", "planId", "modelId", "sourceBytes", "sourceTriangles"]}
                        for name in ["seattle-browser.json", "seattle-today-stream.json"]
                        for model in [json.loads((public / "data/seattle" / name).read_text())]},
              "catalog_sha256": hashlib.sha256((public / "data/cities.json").read_bytes()).hexdigest(),
              "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "full": full_summary, "lite": lite_summary, "removed_from_lite": removed,
              "folder_totals_including_inventories": {"full": folder_totals(output), "lite": folder_totals(lite)},
              "archive": {"bytes": archive.stat().st_size, "sha256": hashlib.file_digest(archive.open("rb"), "sha256").hexdigest()},
              "data_origin": "relative local data/"}
    output.with_name(output.name + "-inventory.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"full_bytes": full_summary["total_bytes"], "lite_bytes": lite_summary["total_bytes"],
                      "zip_bytes": archive.stat().st_size, "output": str(output)}, indent=2))


if __name__ == "__main__":
    main()
