"""Frozen evidence for the historical CRT forecast insert."""

import csv
import gzip
import hashlib
import json
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PRIMARY = ROOT.parents[2] if ROOT.parent.name == "worktrees" else ROOT
BASE = ROOT / "hazard_ml/extreme_water"
FPS = 60


def read_csv(path):
    with gzip.open(path, "rt") as handle:
        return list(csv.DictReader(handle))


def load_evidence(origin_utc="2022-12-27 10:00:00+00:00"):
    paths = [
        BASE / "historical_data/water-2022.csv.gz",
        BASE / "historical_results/year-2022/chronos2_finetuned.csv.gz",
        BASE / "historical_results/warning_calibration.json",
        BASE / "results/review/data.json",
        BASE / "historical_protocol.json",
        ROOT / "film/edit-v3.json",
        BASE / "historical_data/manifest.json",
        BASE / "historical_results/year-2022/metrics.json",
    ]
    hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    source_manifest = json.loads(paths[6].read_text())
    forecast_metrics = json.loads(paths[7].read_text())
    assert hashes[str(paths[0].relative_to(ROOT))] == source_manifest["data_sha256"][paths[0].name]
    assert hashes[str(paths[1].relative_to(ROOT))] == forecast_metrics["models"]["chronos2_finetuned"]["sha256"]
    protocol = json.loads(paths[4].read_text())
    assert protocol["local_training_years"] == [2016, 2019]
    assert protocol["past_observation_lag_hours"] == 1
    assert json.loads(paths[5].read_text())["fps"] == FPS
    origin = datetime.fromisoformat(origin_utc)
    rows = read_csv(paths[0])
    past = [r for r in rows if origin - timedelta(hours=24) <= datetime.fromisoformat(r[""]) < origin]
    assert len(past) == 24
    forecast = next(r for r in read_csv(paths[1]) if datetime.fromisoformat(r["origin_utc"]) == origin)
    calibration = json.loads(paths[2].read_text())["models"]["chronos2_finetuned"]
    threshold = json.loads(paths[3].read_text())["thresholds"]["minor"]["value_msl_m"]
    anchors = [(-1, float(past[-1]["level"]), 0)]
    for hour in (1, 6):
        assert datetime.fromisoformat(forecast[f"target_h{hour}_utc"]) == origin + timedelta(hours=hour)
        anchors.append((hour, float(forecast[f"prediction_h{hour}"]), calibration[str(hour)]["margin_m"]))
    assert anchors[0][1] < threshold < anchors[-1][1]
    assert 0 < anchors[1][2] < anchors[2][2]
    return {
        "past": past, "anchors": anchors, "threshold": threshold,
        "training_years": protocol["local_training_years"],
        "origin_utc": origin.isoformat(), "history_cutoff_utc": past[-1][""],
        "sources": hashes,
        "boundary": "Historical gauge forecast only; no Seattle response-agent connection or sent warning",
        "band": "One-sided 2021-calibrated upper error margin; not an event-probability interval",
        "interpolation": "Straight joins between last observed hour and saved +1/+6 h forecast anchors; no new forecast inference",
    }


def load_evidence_b():
    evidence = load_evidence("2022-12-27 11:00:00+00:00")
    path = BASE / "historical_results/year-2022/chronos2_native_q90.csv.gz"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    metrics = json.loads((path.parent / "metrics.json").read_text())
    assert digest == metrics["models"]["chronos2_native_q90"]["sha256"]
    row = next(r for r in read_csv(path) if datetime.fromisoformat(r["origin_utc"]).isoformat() == evidence["origin_utc"])
    evidence["anchors"] = [list(a) for a in evidence["anchors"]]
    for anchor in evidence["anchors"][1:]:
        hour = anchor[0]
        anchor[2] = float(row[f"prediction_h{hour}"]) - anchor[1]
        assert anchor[2] > 0
    assert evidence["anchors"][1][2] < evidence["anchors"][2][2]
    evidence["sources"][str(path.relative_to(ROOT))] = digest
    evidence["band"] = "One-sided saved native Chronos-2 q0.9 above median; not an empirical calibration margin or guaranteed event-probability interval"
    evidence["measurement_channels"] = {
        "level": {"station": "NOAA 9447130 Seattle", "units": "m MSL"},
        "wind_speed": {"station": "NOAA 9444900 Port Townsend", "units": "m/s"},
        "pressure": {"station": "NOAA 9444900 Port Townsend", "units": "hPa"},
    }
    evidence["display_history"] = "2022-12-27 00:00–10:00 UTC; all channels stop one hour before issue"
    evidence["illustration"] = "Recorded inputs replayed together, each channel independently scaled; no live instrument or Seattle-local weather sensor claimed"
    return evidence
