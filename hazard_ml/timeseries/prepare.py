"""Freeze measured Seattle water/weather and regional BPA energy data, with source hashes."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
NOAA_API = "https://api.tidesandcurrents.noaa.gov/api/prod/datagetter"
BPA_BASE = "https://transmission.bpa.gov/Business/Operations/Wind/OPITabularReports/"
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def fetch(url, path, limit=30_000_000):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        for attempt in range(3):
            try:
                request = urllib.request.Request(url, headers={"User-Agent": "momentum-research/1.0"})
                with urllib.request.urlopen(request, timeout=90) as response:
                    data = response.read(limit + 1)
                if len(data) > limit:
                    raise ValueError("Source exceeds bounded download size")
                path.write_bytes(data)
                break
            except Exception:
                if attempt == 2:
                    raise
                time.sleep(attempt + 1)
    return {"url": url, "path": "raw/" + path.name, "bytes": path.stat().st_size,
            "sha256": sha(path)}


def noaa_task(task):
    station, product, year, raw = task
    params = {"station": station, "product": product, "begin_date": f"{year}0101",
              "end_date": f"{year}1231", "datum": "MSL", "units": "metric",
              "time_zone": "gmt", "interval": "h", "format": "json", "application": "momentum_research"}
    path = raw / f"noaa_{station}_{product}_{year}.json"
    receipt = fetch(NOAA_API + "?" + urllib.parse.urlencode(params), path)
    payload = json.loads(path.read_text())
    if "error" in payload or not payload.get("data"):
        raise ValueError(f"NOAA source unavailable {station}/{product}/{year}: {payload.get('error')}")
    frame = pd.DataFrame(payload["data"])
    frame.index = pd.to_datetime(frame.pop("t"), utc=True)
    if product == "wind":
        direction = pd.to_numeric(frame["d"], errors="coerce")
        speed = pd.to_numeric(frame["s"], errors="coerce")
        values = pd.DataFrame({"wind_u": -speed * np.sin(np.deg2rad(direction)),
                               "wind_v": -speed * np.cos(np.deg2rad(direction)), "wind_speed": speed})
    else:
        values = pd.DataFrame({"level" if product == "hourly_height" else "pressure":
                               pd.to_numeric(frame["v"], errors="coerce")})
    receipt["metadata"] = payload.get("metadata", {})
    receipt["rows"] = len(values)
    print(f"Prepared NOAA {station} {product} {year}: {len(values)} hours", flush=True)
    return product, values, receipt


def parse_bpa(path):
    """Read only measured columns and the explicitly supplied UTC time, never forecast columns."""
    with zipfile.ZipFile(path) as archive:
        strings = ["".join(node.itertext()) for node in ET.fromstring(archive.read("xl/sharedStrings.xml"))]
        rows = ET.fromstring(archive.read("xl/worksheets/sheet1.xml")).findall("m:sheetData/m:row", NS)
        decoded = []
        for row in rows:
            values = {}
            for cell in row:
                node = cell.find("m:v", NS)
                if node is not None:
                    values["".join(c for c in cell.get("r", "") if c.isalpha())] = (
                        strings[int(node.text)] if cell.get("t") == "s" else node.text)
            decoded.append(values)
    header = decoded[1]
    columns = {}
    for key, label in header.items():
        if label.strip() == "Date/Time (UTC)":
            columns["utc"] = key
        elif "TOTAL BPA CONTROL AREA LOAD" in label:
            columns["load_mw"] = key
        elif "TOTAL SOLAR GENERATION" in label:
            columns["solar_mw"] = key
    if set(columns) != {"utc", "load_mw", "solar_mw"}:
        raise ValueError(f"Unrecognised BPA measured schema: {header}")
    frame = pd.DataFrame([{name: row.get(key) for name, key in columns.items()} for row in decoded[2:]])
    frame.index = pd.to_datetime(frame.pop("utc"), format="%m/%d/%y %H:%M", utc=True, errors="coerce")
    frame = frame[frame.index.notna()].apply(pd.to_numeric, errors="coerce")
    frame.loc[frame["load_mw"] <= 0, "load_mw"] = np.nan
    frame.loc[frame["solar_mw"] < 0, "solar_mw"] = np.nan
    # At origin t, use only the mean of the preceding closed hour [t-1h,t).
    count = frame.resample("h", closed="left", label="right").count()
    hourly = frame.resample("h", closed="left", label="right").mean().where(count >= 10)
    return hourly, {"measured_columns": columns, "raw_rows": len(frame), "header": header,
                    "aggregation": "hourly mean labelled at end of closed hour; require >=10/12 readings"}


def prepare(output):
    output.mkdir(parents=True, exist_ok=True)
    manifest_path = output / "manifest.json"
    if manifest_path.exists():
        raise FileExistsError("Refusing to replace the frozen data manifest")
    raw = output / "raw"
    tasks = [(station, product, year, raw)
             for station, product in (("9447130", "hourly_height"), ("9444900", "wind"),
                                      ("9444900", "air_pressure"))
             for year in range(2015, 2026)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(noaa_task, tasks))
    receipts = [r for _, _, r in results]
    noaa = pd.concat([pd.concat([frame for p, frame, _ in results if p == product]).sort_index()
                      for product in ("hourly_height", "wind", "air_pressure")], axis=1)
    if noaa.index.has_duplicates:
        raise ValueError("Repeated NOAA observation timestamp")
    noaa = noaa.reindex(pd.date_range("2015-01-01", "2025-12-31 23:00", freq="h", tz="UTC"))
    noaa.to_csv(output / "seattle_water_weather.csv.gz", compression={"method": "gzip", "mtime": 0})
    energy, bpa_audits = [], []
    for year in (2023, 2024, 2025):
        path = raw / f"bpa_{year}.xlsx"
        receipts.append(fetch(BPA_BASE + f"WindGenTotalLoadYTD_{year}.xlsx", path))
        frame, audit = parse_bpa(path)
        energy.append(frame)
        bpa_audits.append({"year": year, **audit})
    bpa = pd.concat(energy).sort_index()
    # Adjacent annual files can repeat boundary readings; require identical aggregates.
    if bpa.index.has_duplicates:
        for _, group in bpa[bpa.index.duplicated(keep=False)].groupby(level=0):
            if any(group[col].dropna().nunique() > 1 for col in bpa):
                raise ValueError("Conflicting BPA boundary observations")
        bpa = bpa[~bpa.index.duplicated()]
    bpa = bpa.reindex(pd.date_range("2023-01-01", "2025-12-31 23:00", freq="h", tz="UTC"))
    bpa.to_csv(output / "bpa_load_solar.csv.gz", compression={"method": "gzip", "mtime": 0})
    split_files = {}
    for prefix, frame, ranges in (
        ("water", noaa, {"train": (2015, 2021), "val": (2022, 2023), "test": (2024, 2025)}),
        ("energy", bpa, {"train": (2023, 2023), "val": (2024, 2024), "test": (2025, 2025)}),
    ):
        for split, (first, last) in ranges.items():
            path = output / f"{prefix}_{split}.csv.gz"
            frame[(frame.index.year >= first) & (frame.index.year <= last)].to_csv(
                path, compression={"method": "gzip", "mtime": 0})
            split_files[path.name] = sha(path)
    manifest = {"created_utc": datetime.now(timezone.utc).isoformat(), "sources": receipts,
                "data_sha256": split_files,
                "source_bytes": sum(r["bytes"] for r in receipts),
                "seattle": {"water_station": "9447130 Seattle", "water_datum": "MSL", "unit": "metres",
                            "weather_station": "9444900 Port Townsend", "weather_note": "regional coastal observations, not Seattle-local; future weather never used",
                            "rows": len(noaa), "non_null": noaa.count().to_dict(),
                            "latitude_longitude": [47.60264, -122.3393], "weather_latitude_longitude": [48.11122, -122.759674]},
                "bpa": {"geography": "BPA balancing authority region, NOT Seattle City Light or Seattle district load",
                        "units": "MW measured SCADA load and solar generation", "rows": len(bpa),
                        "non_null": bpa.count().to_dict(), "annual_audits": bpa_audits},
                "upstream": {"model_repo": "https://github.com/lightgbm-org/LightGBM", "model_license": "MIT",
                             "NOAA_api": "https://api.tidesandcurrents.noaa.gov/api/prod/",
                             "BPA_archive": "https://transmission.bpa.gov/Business/Operations/Wind/",
                             "data_terms": "Public US federal agency factual observations; no separate dataset licence text located on API/archive page. Preserve source attribution and provenance; no private data."}}
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({"source_bytes": manifest["source_bytes"], "water_rows": len(noaa), "energy_rows": len(bpa),
                      "manifest_sha256": sha(manifest_path)}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=HERE / "data")
    prepare(parser.parse_args().output)
