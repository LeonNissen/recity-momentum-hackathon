# /// script
# requires-python = ">=3.12"
# dependencies = ["lightgbm>=4.5,<5", "numpy>=2,<3", "pandas>=2.2,<4"]
# ///
"""Issue a real-time Seattle gauge forecast with the frozen #i75 CPU models."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import lightgbm as lgb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hazard_ml.timeseries import train as trained  # noqa: E402

HERE = ROOT / "hazard_ml"
API = "https://api.tidesandcurrents.noaa.gov/api/prod/datagetter"
HORIZONS = (1, 6, 24)
THRESHOLD = 2.078
OUTPUT = HERE / "live/latest.json"
PUBLIC = ROOT / "twin/public/hazard-ml/live.json"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def api_url(station, product, begin, end):
    params = {"station": station, "product": product,
              "begin_date": begin.strftime("%Y%m%d %H:%M"), "end_date": end.strftime("%Y%m%d %H:%M"),
              "units": "metric", "time_zone": "gmt", "format": "json", "application": "momentum_live_forecast"}
    if product in ("water_level", "hourly_height"):
        params["datum"] = "MSL"
    else:
        params["interval"] = "h"
    return API + "?" + urlencode(params)


def fetch_json(url):
    request = Request(url, headers={"User-Agent": "momentum-live-forecast/1.0"})
    with urlopen(request, timeout=30) as response:
        raw = response.read(5_000_001)
    if len(raw) > 5_000_000:
        raise ValueError("NOAA response exceeded 5 MB limit")
    return json.loads(raw)


def parse_response(payload, product, station):
    if payload.get("error") or not payload.get("data"):
        raise ValueError(f"NOAA {station}/{product}: {payload.get('error', 'no data')}")
    if str(payload.get("metadata", {}).get("id")) != station:
        raise ValueError("NOAA station metadata mismatch")
    frame = pd.DataFrame(payload["data"])
    frame.index = pd.to_datetime(frame.pop("t"), utc=True, errors="raise")
    if frame.index.has_duplicates or not frame.index.is_monotonic_increasing:
        raise ValueError("NOAA timestamps must be unique and increasing")
    if product == "wind":
        speed = pd.to_numeric(frame["s"], errors="coerce")
        direction = pd.to_numeric(frame["d"], errors="coerce")
        values = pd.DataFrame({"wind_u": -speed * np.sin(np.deg2rad(direction)),
                               "wind_v": -speed * np.cos(np.deg2rad(direction)), "wind_speed": speed})
    else:
        values = pd.DataFrame({"level" if product in ("water_level", "hourly_height") else "pressure":
                               pd.to_numeric(frame["v"], errors="coerce")})
    # The training reference is a height at the hour, not a mean over the hour.
    return values.loc[values.index == values.index.floor("h")].replace([np.inf, -np.inf], np.nan)


def warmup(year, transport=fetch_json):
    """Exactly the preceding 366 days required by the existing annual tide fit."""
    start = pd.Timestamp(f"{year}-01-01", tz="UTC")
    first, last = start - pd.Timedelta(days=366), start - pd.Timedelta(hours=1)
    if year == 2026:
        folder = HERE / "timeseries_scale/data"
        manifest = json.loads((folder / "manifest.json").read_text())
        parts, sources = [], []
        for name in ("water_train.csv.gz", "water_val.csv.gz"):
            path = folder / name
            if sha(path) != manifest["data_sha256"][name]:
                raise ValueError("Frozen tide warm-up checksum mismatch")
            part = pd.read_csv(path, index_col=0, parse_dates=True)
            part.index = pd.to_datetime(part.index, utc=True)
            parts.append(part.loc[first:last, ["level"]])
            sources.append({"file": str(path.relative_to(ROOT)), "sha256": sha(path)})
        frame = pd.concat(parts).sort_index()
        return frame, {"method": "Frozen verified training-source heights", "sources": sources,
                       "source_url": "https://api.tidesandcurrents.noaa.gov/api/prod/"}
    # A future calendar year needs a new verified annual tide fit, never a 512-hour fit.
    parts, sources = [], []
    for begin, end in ((first, first + pd.Timedelta(days=183) - pd.Timedelta(hours=1)),
                       (first + pd.Timedelta(days=183), last)):
        url = api_url("9447130", "hourly_height", begin, end)
        payload = transport(url)
        parts.append(parse_response(payload, "hourly_height", "9447130"))
        sources.append({"url": url})
    return pd.concat(parts), {"method": "NOAA verified annual heights", "sources": sources}


def atomic_write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = json.dumps(data, indent=2, allow_nan=False) + "\n"
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, prefix=".live-", delete=False) as handle:
        handle.write(encoded)
        temporary = Path(handle.name)
    temporary.chmod(0o644)
    temporary.replace(path)


def forecast(issued=None, transport=fetch_json, record=None):
    started = time.monotonic()
    issued = pd.Timestamp(issued or datetime.now(timezone.utc))
    if issued.tzinfo is None:
        raise ValueError("Issue time must include a timezone")
    issued = issued.tz_convert("UTC")
    origin = issued.floor("h")
    history_index = pd.date_range(origin - pd.Timedelta(hours=512), origin - pd.Timedelta(hours=1), freq="h")
    specs = (("9447130", "water_level"), ("9444900", "wind"), ("9444900", "air_pressure"))
    urls = [api_url(station, product, history_index[0], issued.floor("min")) for station, product in specs]
    with ThreadPoolExecutor(max_workers=3) as pool:
        payloads = list(pool.map(transport, urls))
    parts = [parse_response(payload, product, station) for payload, (station, product) in zip(payloads, specs)]
    observed = parts[0].loc[:issued, "level"].dropna()
    if observed.empty or issued - observed.index[-1] > pd.Timedelta(hours=3):
        raise ValueError("Latest hourly water level is older than 3 hours")
    recent = pd.concat(parts, axis=1).reindex(history_index)
    # Preserve genuine gaps for LightGBM, but never manufacture the anchor or accept poor context.
    if recent["level"].notna().mean() < .9 or recent.iloc[-1].isna().any():
        raise ValueError("Need >=90% of 512 hourly levels and complete origin-minus-1h gauge/weather anchor")
    if any(recent[name].notna().mean() < .9 for name in ("pressure", "wind_speed", "wind_u", "wind_v")):
        raise ValueError("Need >=90% observed meteorology in the 512-hour context")
    future_index = pd.date_range(origin, origin + pd.Timedelta(hours=24), freq="h")
    tide_parts, tide_sources = [], []
    for year in sorted(set(history_index.year) | set(future_index.year)):
        frame, source = warmup(year, transport)
        tide_parts.append(frame)
        tide_sources.append({"year": year, **source})
    frame = pd.concat([*tide_parts, recent, pd.DataFrame(index=future_index)]).sort_index()
    # Recent preliminary measurements take priority over overlapping historical warm-up.
    frame = frame.loc[~frame.index.duplicated(keep="last")]
    selection_path = HERE / "timeseries_scale/results/selection.json"
    selected = json.loads(selection_path.read_text())["selected"]["water"]["baselines"]
    development_path = HERE / "extreme_water/posthoc_data/development-2025.json.gz"
    receipt = json.loads((development_path.parent / "receipt.json").read_text())
    if receipt["selection_sha256"] != sha(selection_path) or receipt["development_sha256"] != sha(development_path):
        raise ValueError("Frozen development-error source checksum mismatch")
    with gzip.open(development_path, "rt") as handle:
        development = json.load(handle)["lightgbm_refit"]
    rows, models = [], []
    for horizon in HORIZONS:
        checkpoint = HERE / f"live/models/h{horizon}.txt"
        if sha(checkpoint) != selected[str(horizon)]["checkpoint_sha256"]:
            raise ValueError("Live LightGBM checkpoint differs from frozen selection")
        matrices, _, offset, _, _, _ = trained.water_features(frame, horizon)
        x = matrices["gauge_weather"].loc[[origin]]
        booster = lgb.Booster(model_file=str(checkpoint))
        if list(x) != booster.feature_name() or not np.isfinite(offset.loc[origin]):
            raise ValueError("Live training-feature/tide mismatch")
        prediction = float(booster.predict(x, num_threads=1)[0] + offset.loc[origin])
        errors = np.array([row["actual"] - row["prediction"] for row in development[str(horizon)]])
        lower_error, upper_error = np.quantile(errors, [.1, .9])
        low, high = prediction + min(0., lower_error), prediction + max(0., upper_error)
        rows.append({"horizon_hours": horizon, "target_utc": (origin + pd.Timedelta(hours=horizon)).isoformat(),
                     "level_m": prediction, "lower_m": low, "upper_m": high,
                     "warning": bool(high >= THRESHOLD)})
        models.append({"name": "LightGBM + past weather", "horizon_hours": horizon,
                       "checkpoint_sha256": sha(checkpoint), "features": len(x.columns)})
    result = {"schema_version": 1, "issued_utc": issued.isoformat(), "origin_utc": origin.isoformat(),
              "last_observation_utc": observed.index[-1].isoformat(), "last_input_utc": history_index[-1].isoformat(),
              "history_hours": 512, "history_observed_hours": int(recent["level"].notna().sum()),
              "station": "9447130 Seattle", "weather_station": "9444900 Port Townsend", "units": "m MSL",
              "observed": [{"time_utc": t.isoformat(), "level_m": float(v)} for t, v in observed.iloc[-49:].items()],
              "forecasts": rows, "threshold_m": THRESHOLD, "threshold_name": "NOS minor gauge threshold",
              "warning": any(row["warning"] for row in rows), "warning_policy": "Upper range meets threshold at any of the three target hours only",
              "range": {"label": "Empirical 10–90% development-error range", "period": "2025",
                        "samples_per_horizon": len(development["1"]),
                        "source_sha256": sha(HERE / "extreme_water/posthoc_data/development-2025.json.gz"),
                        "caveat": "2025 also selected models and had no minor-threshold hours; no live or extreme-tail coverage guarantee"},
              "models": models, "excluded_models": [{"name": "Fine-tuned Chronos-2", "reason": "Fine-tuned weights remain in the training Volume, unavailable locally; not included"}],
              "data_sources": [{"url": url, "station": station, "product": product,
                                "response_sha256": hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()}
                               for url, payload, (station, product) in zip(urls, payloads, specs)],
              "tide_sources": tide_sources, "selection_sha256": sha(selection_path),
              "caveats": ["Preliminary real-time NOAA levels can be revised and differ from verified hourly training data",
                          "Water level at one gauge, not flooding in the city; not connected to the response agent",
                          "Only +1/+6/+24 target hours are forecast; an intervening high tide can be missed",
                          "Past Port Townsend weather only; no future weather forecast"],
              "runtime_seconds": round(time.monotonic() - started, 3)}
    # Validate every value before replacing a known-good public snapshot.
    json.dumps(result, allow_nan=False)
    if record:
        record = Path(record)
        record.mkdir(parents=True, exist_ok=True)
        for payload, (_, product) in zip(payloads, specs):
            with gzip.GzipFile(filename=str(record / f"{product}.json.gz"), mode="wb", mtime=0) as handle:
                handle.write(json.dumps(payload).encode())
        atomic_write(record / "receipt.json", {"issued_utc": issued.isoformat(), "urls": urls,
                                               "recorded_from": "Public NOAA CO-OPS API, unmodified decoded responses"})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Atomically update tracked snapshot and public JSON")
    parser.add_argument("--record-responses", type=Path, help="Save public API responses for offline regression tests")
    args = parser.parse_args()
    try:
        result = forecast(record=args.record_responses)
        if args.write:
            atomic_write(OUTPUT, result)
            atomic_write(PUBLIC, result)
        print(json.dumps(result, indent=2, allow_nan=False))
    except Exception as error:
        print(f"Live forecast unavailable; previous snapshot retained: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
