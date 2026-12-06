"""New chronological experiment inputs; 2026 references are physically separate from development."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.parse

import numpy as np
import pandas as pd

from hazard_ml.timeseries import prepare as source
from hazard_ml.timeseries import train as baseline

HERE = Path(__file__).resolve().parent
STUDIES = ("water", "load_mw", "solar_mw")
HORIZONS = (1, 6, 24)
KNOWN = ("tide", "hour_sin", "hour_cos", "doy_sin", "doy_cos")
WEATHER = ("pressure", "wind_u", "wind_v", "wind_speed")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def json_read(path):
    return json.loads(Path(path).read_text())


def prepare_remote(base, output):
    base, output = Path(base), Path(output)
    output.mkdir(parents=True, exist_ok=True)
    manifest = output / "manifest.json"
    if manifest.exists():
        raise FileExistsError("Refusing to replace frozen scale data")
    water = baseline.load_frame(base, "water", final=True)  # Original2024/25 test is now development.
    energy = baseline.load_frame(base, "energy", final=True)
    receipts, fresh_parts = [], []
    for station, product in (("9447130", "hourly_height"), ("9444900", "wind"), ("9444900", "air_pressure")):
        params = {"station": station, "product": product, "begin_date": "20260101", "end_date": "20261031",
                  "datum": "MSL", "units": "metric", "time_zone": "gmt", "interval": "h",
                  "format": "json", "application": "momentum_research"}
        path = output / "raw" / f"noaa_{station}_{product}_2026.json"
        receipt = source.fetch(source.NOAA_API + "?" + urllib.parse.urlencode(params), path)
        payload = json_read(path)
        if payload.get("error") or not payload.get("data"):
            raise ValueError(f"Fresh source unavailable: {payload.get('error')}")
        frame = pd.DataFrame(payload["data"])
        frame.index = pd.to_datetime(frame.pop("t"), utc=True)
        if product == "wind":
            speed, direction = pd.to_numeric(frame["s"], errors="coerce"), pd.to_numeric(frame["d"], errors="coerce")
            values = pd.DataFrame({"wind_speed": speed, "wind_u": -speed * np.sin(np.deg2rad(direction)),
                                   "wind_v": -speed * np.cos(np.deg2rad(direction))})
        else:
            values = pd.DataFrame({"level" if product == "hourly_height" else "pressure": pd.to_numeric(frame["v"], errors="coerce")})
        receipt["metadata"] = payload.get("metadata")
        receipt["rows"] = len(values)
        receipt["flag_counts"] = frame["f"].fillna("").value_counts().to_dict()
        receipts.append(receipt)
        fresh_parts.append(values)
    new_index = pd.date_range("2026-01-01", "2026-10-31 23:00", freq="h", tz="UTC")
    new_water = pd.concat(fresh_parts, axis=1).reindex(new_index)
    bpa_path = output / "raw/bpa_2026.xlsx"
    receipts.append(source.fetch(source.BPA_BASE + "WindGenTotalLoadYTD_2026.xlsx", bpa_path))
    new_energy, energy_audit = source.parse_bpa(bpa_path)
    new_energy = new_energy.reindex(new_index)
    full = {"water": pd.concat([water, new_water]), "energy": pd.concat([energy, new_energy])}
    hashes, counts = {}, {}
    for name, frame in full.items():
        if frame.index.has_duplicates:
            raise ValueError("Duplicate reference timestamps")
        for split, mask in (("train", frame.index.year <= 2024), ("val", frame.index.year == 2025),
                            ("test", frame.index.year == 2026)):
            path = output / f"{name}_{split}.csv.gz"
            subset = frame[mask]
            subset.to_csv(path, compression={"method": "gzip", "mtime": 0})
            hashes[path.name] = sha(path)
            counts[f"{name}_{split}"] = {"rows": len(subset), "non_null": subset.count().to_dict()}
    result = {"created_utc": datetime.now(timezone.utc).isoformat(), "baseline_manifest_sha256": sha(base / "manifest.json"),
              "data_sha256": hashes, "counts": counts, "fresh_sources": receipts, "energy_audit": energy_audit,
              "fresh_source_bytes": sum(r["bytes"] for r in receipts),
              "policy": "2026 reference reserved for one final test;2024/25 original tests are now development; NOAA flags retained, BPAforecast columns excluded",
              "reference_scope": "Seattle NOAAwater+regionalPortTownsendweather; BPAregional MW, not SeattleCityLight"}
    manifest.write_text(json.dumps(result, indent=2) + "\n")
    return result


def frames(root, final=False):
    water = baseline.load_frame(root, "water", final=final)
    energy = baseline.load_frame(root, "energy", final=final)
    return water, energy, baseline.tide.decompose(water["level"])


def series_frames(root, final=False):
    water, energy, decomposition = frames(root, final)
    output = {}
    for study in STUDIES:
        index = water.index if study == "water" else energy.index
        frame = pd.DataFrame(index=index)
        frame["target"] = decomposition["residual"] if study == "water" else energy[study]
        frame["addback"] = decomposition["mean"] + decomposition["tide"] if study == "water" else 0.
        frame["actual"] = water["level"] if study == "water" else energy[study]
        for name in WEATHER:
            frame[name] = water[name].reindex(index)
        frame["tide"] = decomposition["tide"].reindex(index) if study == "water" else 0.
        frame["hour_sin"], frame["hour_cos"] = np.sin(2 * np.pi * index.hour / 24), np.cos(2 * np.pi * index.hour / 24)
        frame["doy_sin"], frame["doy_cos"] = np.sin(2 * np.pi * index.day_of_year / 365.25), np.cos(2 * np.pi * index.day_of_year / 365.25)
        output[study] = frame
    return water, energy, output


def common_mask(frame, split):
    year = 2025 if split == "val" else 2026
    index = frame.index
    end = index + pd.Timedelta(hours=24)
    valid = ((index.year == year) & (end.year == year) & (index.hour % 3 == 0)
             & (frame["target"].shift(1).rolling(512, min_periods=512).count() >= 461)
             & frame["target"].shift(1).notna())
    for h in HORIZONS:
        valid &= frame["actual"].shift(-h).notna() & frame["addback"].shift(-h).notna()
        valid &= frame["actual"].shift(24 - h if h < 24 else 48 - h).notna()
        valid &= frame["actual"].shift(168 - h).notna()
    return valid


def origin_inputs(frame, origins):
    """History stops before origin; future mapping contains only analytically known covariates."""
    output = []
    for position in frame.index.get_indexer(origins):
        if position < 512 or position + 24 >= len(frame):
            raise ValueError("Origin cannot provide declared context/horizon")
        past = frame.iloc[position - 512:position]
        future = frame.iloc[position:position + 25]
        output.append({"target": past["target"].to_numpy(dtype=np.float32),
                       "past_covariates": {name: past[name].to_numpy(dtype=np.float32) for name in (*WEATHER, *KNOWN)},
                       "future_covariates": {name: future[name].to_numpy(dtype=np.float32) for name in KNOWN}})
    return output


def training_items(studies):
    output = []
    for name, frame in studies.items():
        first = 2016 if name == "water" else 2023
        for year in range(first, 2025):
            part = frame[frame.index.year == year]
            output.append({"target": part["target"].to_numpy(dtype=np.float32),
                           "past_covariates": {column: part[column].to_numpy(dtype=np.float32) for column in (*WEATHER, *KNOWN)}})
    return output
