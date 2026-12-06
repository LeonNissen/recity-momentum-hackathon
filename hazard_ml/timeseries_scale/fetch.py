"""Fetch exact artifacts, verify all cohorts/MAEs, and export full real forecast curves."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import subprocess

import numpy as np
import pandas as pd

from hazard_ml.timeseries_scale import data

HERE = Path(__file__).resolve().parent
VOLUME = "momentum-seattle-timeseries-scale-v1"


def get(remote, local, expected=None):
    local = Path(local)
    if not local.exists():
        local.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["modal", "volume", "get", VOLUME, remote, str(local)], check=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if expected and data.sha(local) != expected:
        raise ValueError(f"Retrieved checksum mismatch: {local.name}")


def export_curves(results):
    results = Path(results)
    selection = data.json_read(results / "selection.json")
    curves = {"studies": {}, "receipt": {"selection_sha256": data.sha(results / "selection.json"),
              "manifest_sha256": selection["dataset_manifest_sha256"], "aux_protocol_sha256": data.sha(HERE / "aux_protocol.json")}}
    total = 0
    for study in data.STUDIES:
        report = data.json_read(results / "final" / study / "metrics.json")
        aux = data.json_read(results / "aux_final" / study / "metrics.json")
        if report["selection_sha256"] != curves["receipt"]["selection_sha256"] or aux["selection_sha256"] != report["selection_sha256"]:
            raise ValueError("Different frozen model selection used for plot data")
        if aux["aux_protocol_sha256"] != curves["receipt"]["aux_protocol_sha256"]:
            raise ValueError("Auxiliary plot source uses another frozen protocol")
        models = {**report["models"], "chronos3_large_zero_shot": aux["model"]}
        reference_index, actual_values = None, None
        by_horizon = {}
        for name, metrics in models.items():
            folder = "aux_final" if name == "chronos3_large_zero_shot" else "final"
            path = results / folder / study / f"{name}-{study}.csv.gz"
            if data.sha(path) != metrics["predictions_sha256"]:
                raise ValueError("Curve source checksum mismatch")
            frame = pd.read_csv(path, index_col=0, parse_dates=True)
            frame.index = pd.to_datetime(frame.index, utc=True)
            if not frame.index.is_monotonic_increasing or frame.index.has_duplicates or (frame.index.year != 2026).any():
                raise ValueError("Curve origins must be unique, ordered2026UTC times")
            if reference_index is None:
                reference_index = frame.index
                actual_values = frame[[f"actual_h{h}" for h in data.HORIZONS]].to_numpy()
            elif not frame.index.equals(reference_index) or not np.array_equal(actual_values, frame[[f"actual_h{h}" for h in data.HORIZONS]].to_numpy()):
                raise ValueError("All five plot models must share exact origins and reference values")
            for h in data.HORIZONS:
                actual = frame[f"actual_h{h}"].to_numpy()
                prediction = frame[f"prediction_h{h}"].to_numpy()
                if not np.isfinite(actual).all() or not np.isfinite(prediction).all():
                    raise ValueError("Nonfinite curve values")
                if len(frame) != metrics["horizons"][str(h)]["samples"] or not np.isclose(np.abs(actual - prediction).mean(), metrics["horizons"][str(h)]["mae"], atol=1e-10):
                    raise ValueError("Curve values do not reproduce the reported held-out MAE")
                expected_ids = hashlib.sha256("\n".join(map(str, frame.index)).encode()).hexdigest()
                if expected_ids != metrics["origin_ids_sha256"]:
                    raise ValueError("Curve cohort identity mismatch")
                if str(h) not in by_horizon:
                    by_horizon[str(h)] = {"origin_utc": [t.isoformat() for t in frame.index],
                                          "target_utc": [(t + pd.Timedelta(hours=h)).isoformat() for t in frame.index],
                                          "actual": actual.tolist(), "models": {}}
                by_horizon[str(h)]["models"][name] = prediction.tolist()
                total += len(frame)
        curves["studies"][study] = {"units": "metres MSL" if study == "water" else "MW", "horizons": by_horizon}
    (results / "curves.json").write_text(json.dumps(curves, separators=(",", ":")) + "\n")
    print(f"Verified {total} model/origin/horizon forecasts and exported complete aligned curves")
    return curves


def fetch(run_id, results):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", run_id):
        raise ValueError("Use a plain run identifier")
    results = Path(results)
    prefix = f"runs/{run_id}"
    jobs = []
    for study in data.STUDIES:
        jobs.extend([(f"{prefix}/final/{study}/metrics.json", results / "final" / study / "metrics.json"),
                     (f"{prefix}/aux_final/{study}/metrics.json", results / "aux_final" / study / "metrics.json"),
                     (f"{prefix}/{study}.final-started.json", results / "final" / study / "once_marker.json"),
                     (f"{prefix}/chronos3_large_{study}.final-started.json", results / "aux_final" / study / "once_marker.json")])
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda job: get(*job), jobs))
    jobs = []
    for study in data.STUDIES:
        report = data.json_read(results / "final" / study / "metrics.json")
        for name, metadata in report["models"].items():
            filename = f"{name}-{study}.csv.gz"
            jobs.append((f"{prefix}/final/{study}/{filename}", results / "final" / study / filename, metadata["predictions_sha256"]))
        aux = data.json_read(results / "aux_final" / study / "metrics.json")
        name = f"chronos3_large_zero_shot-{study}.csv.gz"
        jobs.append((f"{prefix}/aux_final/{study}/{name}", results / "aux_final" / study / name, aux["model"]["predictions_sha256"]))
    for name, checksum in data.json_read(HERE / "data/manifest.json")["data_sha256"].items():
        jobs.append((f"data/{name}", HERE / "data" / name, checksum))
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda job: get(*job), jobs))
    export_curves(results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run_id")
    parser.add_argument("--results", type=Path, default=HERE / "results")
    args = parser.parse_args()
    fetch(args.run_id, args.results)
