"""Validation-only LightGBM trials, then one hash-frozen fresh-test evaluation."""

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import time

import lightgbm as lgb
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
TIDE_PATH = HERE.parents[1] / "response_agent" / "tide.py"
SPEC = importlib.util.spec_from_file_location("existing_tide", TIDE_PATH)
tide = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tide)
HORIZONS = (1, 6, 24)
TASKS = tuple((kind, variant, h) for kind, variants in
              (("water", ("gauge_only", "gauge_weather")), ("energy", ("load_mw", "solar_mw")))
              for variant in variants for h in HORIZONS)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text())


def slug(kind, variant, horizon, leaves=None):
    return f"{kind}-{variant}-h{horizon}" + (f"-leaves{leaves}" if leaves is not None else "")


def load_frame(root, kind, final=False):
    """Trials never open the separate fresh-test file."""
    root = Path(root)
    manifest = read_json(root / "manifest.json")
    frames = []
    for split in (("train", "val", "test") if final else ("train", "val")):
        name = f"{kind}_{split}.csv.gz"
        if digest(root / name) != manifest["data_sha256"][name]:
            raise ValueError("Prepared input checksum mismatch")
        frame = pd.read_csv(root / name, index_col=0, parse_dates=True)
        frame.index = pd.to_datetime(frame.index, utc=True)
        frames.append(frame)
    frame = pd.concat(frames).sort_index()
    if frame.index.has_duplicates or not frame.index.is_monotonic_increasing:
        raise ValueError("Data must have unique ordered UTC hours")
    return frame


def calendar(index, horizon):
    target = index + pd.Timedelta(hours=horizon)
    return {"target_hour_sin": np.sin(2 * np.pi * target.hour / 24),
            "target_hour_cos": np.cos(2 * np.pi * target.hour / 24),
            "target_doy_sin": np.sin(2 * np.pi * target.day_of_year / 365.25),
            "target_doy_cos": np.cos(2 * np.pi * target.day_of_year / 365.25),
            "target_weekday": target.day_of_week}


def water_features(frame, horizon):
    decomposed = tide.decompose(frame["level"])
    residual = decomposed["residual"]
    values = {f"residual_lag{k}": residual.shift(k) for k in (1, 2, 3, 4, 6, 7, 12, 13, 24, 25, 48, 72)}
    for window in (6, 24, 72):
        values[f"residual_mean{window}"] = residual.shift(1).rolling(window, min_periods=window // 2).mean()
    values.update({"residual_d1": residual.shift(1) - residual.shift(2),
                   "residual_d6": residual.shift(1) - residual.shift(7),
                   "tide_at_origin": decomposed["tide"], "tide_at_target": decomposed["tide"].shift(-horizon),
                   **calendar(frame.index, horizon)})
    base = pd.DataFrame(values, index=frame.index)
    weather = {}
    for name in ("pressure", "wind_u", "wind_v", "wind_speed"):
        for lag in (1, 3, 6, 12, 24):
            weather[f"{name}_lag{lag}"] = frame[name].shift(lag)
        weather[f"{name}_mean6"] = frame[name].shift(1).rolling(6, min_periods=3).mean()
        weather[f"{name}_mean24"] = frame[name].shift(1).rolling(24, min_periods=12).mean()
        weather[f"{name}_d3"] = frame[name].shift(1) - frame[name].shift(4)
    x_weather = pd.concat([base, pd.DataFrame(weather, index=frame.index)], axis=1)
    anchor = residual.shift(1)
    offset = decomposed["mean"] + decomposed["tide"].shift(-horizon) + anchor
    actual = frame["level"].shift(-horizon)
    y = actual - offset
    # Same common observation cohort for the gauge-only/weather ablation.
    valid = (anchor.notna() & residual.shift(25).notna() & actual.notna() & offset.notna()
             & frame["pressure"].shift(1).notna() & frame["wind_speed"].shift(1).notna())
    baselines = pd.DataFrame({"tide_only": decomposed["mean"] + decomposed["tide"].shift(-horizon),
                              "surge_persistence": offset,
                              "level_persistence": frame["level"].shift(1)}, index=frame.index)
    return {"gauge_only": base, "gauge_weather": x_weather}, y, offset, actual, valid, baselines


def energy_features(frame, horizon, target):
    values = calendar(frame.index, horizon)
    for name in ("load_mw", "solar_mw"):
        for lag in (1, 2, 3, 6, 12, 24, 25, 48, 72, 168, 169):
            values[f"{name}_lag{lag}"] = frame[name].shift(lag)
        for window in (6, 24, 168):
            values[f"{name}_mean{window}"] = frame[name].shift(1).rolling(window, min_periods=window // 2).mean()
    x = pd.DataFrame(values, index=frame.index)
    anchor = frame[target].shift(1)
    actual = frame[target].shift(-horizon)
    y = actual - anchor
    # For a 24h horizon, previous-day-at-target equals time t (unavailable under our
    # conservative one-hour observation lag), so use the latest complete weekly period.
    seasonal_day_lag = 24 - horizon if horizon < 24 else 48 - horizon
    baselines = pd.DataFrame({"persistence": anchor,
                             "seasonal_day": frame[target].shift(seasonal_day_lag),
                             "seasonal_week": frame[target].shift(168 - horizon)}, index=frame.index)
    valid = (actual.notna() & anchor.notna() & frame[target].shift(169).notna()
             & baselines.notna().all(axis=1))
    return x, y, anchor, actual, valid, baselines


def split_mask(index, horizon, kind, split, valid, every_three=False):
    bounds = {"water": {"train": (2016, 2021), "val": (2022, 2023), "test": (2024, 2025)},
              "energy": {"train": (2023, 2023), "val": (2024, 2024), "test": (2025, 2025)}}
    first, last = bounds[kind][split]
    target = index + pd.Timedelta(hours=horizon)
    mask = (valid & (index.year >= first) & (index.year <= last)
            & (target.year >= first) & (target.year <= last) & (target.year == index.year))
    if every_three:
        mask &= index.hour % 3 == 0
    return mask


def study_arrays(root, kind, variant, horizon, final=False):
    frame = load_frame(root, kind, final=final)
    if kind == "water":
        matrices, y, offset, actual, valid, baselines = water_features(frame, horizon)
        x = matrices[variant]
    else:
        x, y, offset, actual, valid, baselines = energy_features(frame, horizon, variant)
    return frame, x, y, offset, actual, valid, baselines


def metrics(actual, predicted, threshold=None):
    actual, predicted = np.asarray(actual, float), np.asarray(predicted, float)
    if not len(actual) or not np.isfinite(actual).all() or not np.isfinite(predicted).all():
        raise ValueError("Metrics require a nonempty finite cohort")
    error = predicted - actual
    result = {"samples": len(actual), "mae": float(np.abs(error).mean()),
              "rmse": float(np.sqrt(np.square(error).mean())), "bias": float(error.mean())}
    if threshold is not None:
        truth, positive = actual > threshold, predicted > threshold
        tp, fp, fn = int((truth & positive).sum()), int((~truth & positive).sum()), int((truth & ~positive).sum())
        result["extreme"] = {"threshold": float(threshold), "reference_pairs": int(truth.sum()),
                             "predicted_pairs": int(positive.sum()), "true_positive": tp,
                             "false_positive": fp, "false_negative": fn,
                             "precision": tp / (tp + fp) if tp + fp else None,
                             "recall": tp / (tp + fn) if tp + fn else None,
                             "mae_on_extremes": float(np.abs(error[truth]).mean()) if truth.any() else None}
    return result


def run_trial(root, output, kind, variant, horizon, leaves, protocol_path):
    if (kind, variant, horizon) not in TASKS or leaves not in (15, 31, 63):
        raise ValueError("Undeclared trial")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    frame, x, y, offset, actual, valid, _ = study_arrays(root, kind, variant, horizon)
    tr = split_mask(frame.index, horizon, kind, "train", valid)
    va = split_mask(frame.index, horizon, kind, "val", valid, every_three=True)
    config = read_json(protocol_path)["lightgbm"]
    model = lgb.LGBMRegressor(n_estimators=config["n_estimators"], learning_rate=config["learning_rate"],
                             num_leaves=leaves, min_child_samples=config["min_child_samples"],
                             random_state=config["random_state"], n_jobs=config["n_jobs"], verbosity=-1,
                             deterministic=True, force_col_wise=True, metric="l1")
    model.fit(x[tr], y[tr], eval_X=(x[va],), eval_y=(y[va],), eval_metric="l1",
              callbacks=[lgb.early_stopping(config["early_stopping_rounds"], first_metric_only=True, verbose=False)])
    prediction = model.predict(x[va]) + offset[va].to_numpy()
    if kind == "energy" and variant == "solar_mw":
        prediction = np.maximum(prediction, 0)
    checkpoint = output / "model.txt"
    model.booster_.save_model(str(checkpoint))
    predictions = pd.DataFrame({"actual": actual[va], "prediction": prediction})
    predictions.to_csv(output / "validation_predictions.csv.gz", compression={"method": "gzip", "mtime": 0})
    report = {"task": slug(kind, variant, horizon), "kind": kind, "variant": variant,
              "horizon_hours": horizon, "num_leaves": leaves,
              "train_samples": int(tr.sum()), "validation_metrics": metrics(actual[va], prediction),
              "best_iteration": model.best_iteration_, "columns": list(x),
              "checkpoint_sha256": digest(checkpoint), "protocol_sha256": digest(protocol_path),
              "dataset_manifest_sha256": digest(Path(root) / "manifest.json"),
              "fresh_test_opened": False, "smoke": False,
              "validation_predictions_sha256": digest(output / "validation_predictions.csv.gz"),
              "validation_origin_ids_sha256": hashlib.sha256("\n".join(str(t) for t in frame.index[va]).encode()).hexdigest(),
              "train_last_target": str((frame.index[tr] + pd.Timedelta(hours=horizon)).max()),
              "validation_first_origin": str(frame.index[va].min()),
              "seconds": round(time.monotonic() - started, 3), "lightgbm_version": str(lgb.__version__)}
    (output / "validation.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def freeze_selection(trials, output, manifest_path, protocol_path):
    output = Path(output)
    if output.exists():
        raise FileExistsError("Refusing to replace frozen model selection")
    reports = [(path, read_json(path)) for path in Path(trials).rglob("validation.json")]
    expected = {(slug(k, v, h), leaves) for k, v, h in TASKS for leaves in (15, 31, 63)}
    if len(reports) != len(expected) or {(r["task"], r["num_leaves"]) for _, r in reports} != expected:
        raise ValueError("All 36 declared trials must finish before model selection")
    selected = []
    for kind, variant, horizon in TASKS:
        matches = [(path, r) for path, r in reports if r["task"] == slug(kind, variant, horizon)]
        frame, _, _, _, _, valid, _ = study_arrays(Path(manifest_path).parent, kind, variant, horizon)
        expected_val = split_mask(frame.index, horizon, kind, "val", valid, every_three=True)
        expected_ids = hashlib.sha256("\n".join(str(t) for t in frame.index[expected_val]).encode()).hexdigest()
        if len({r["validation_origin_ids_sha256"] for _, r in matches}) != 1:
            raise ValueError("Parameter trials used different validation origins")
        for _, r in matches:
            if (r.get("fresh_test_opened") is not False or r.get("smoke") is not False
                    or r["protocol_sha256"] != digest(protocol_path)
                    or r["dataset_manifest_sha256"] != digest(manifest_path)
                    or r["validation_origin_ids_sha256"] != expected_ids
                    or r["validation_metrics"]["samples"] != int(expected_val.sum())):
                raise ValueError("Invalid/leaky trial report")
        path, report = min(matches, key=lambda pair: (pair[1]["validation_metrics"]["mae"], pair[1]["num_leaves"]))
        selected.append({**report, "selected_trial": str(path.parent.relative_to(trials)),
                         "validation_report_sha256": digest(path)})
    selection = {"frozen": True, "protocol_sha256": digest(protocol_path),
                 "dataset_manifest_sha256": digest(manifest_path), "selected": selected,
                 "rule": "validation MAE, ties smaller num_leaves; no final-test results used"}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(selection, indent=2) + "\n")
    return selection


def final_evaluate(root, trials, selection_path, output, protocol_path):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    selection = read_json(selection_path)
    if not selection.get("frozen") or selection["protocol_sha256"] != digest(protocol_path):
        raise ValueError("Final evaluation requires the frozen protocol")
    if selection["dataset_manifest_sha256"] != digest(Path(root) / "manifest.json"):
        raise ValueError("Frozen data manifest mismatch")
    for item in selection["selected"]:
        checkpoint = Path(trials) / item["selected_trial"] / "model.txt"
        if digest(checkpoint) != item["checkpoint_sha256"]:
            raise ValueError("Frozen checkpoint mismatch")
    marker = Path(selection_path).with_suffix(".final-started.json")
    with marker.open("x") as handle:
        json.dump({"selection_sha256": digest(selection_path), "status": "started before first fresh-test read"}, handle)
    started = time.monotonic()
    results = []
    for item in selection["selected"]:
        kind, variant, horizon = item["kind"], item["variant"], item["horizon_hours"]
        frame, x, _, offset, actual, valid, baselines = study_arrays(root, kind, variant, horizon, final=True)
        test = split_mask(frame.index, horizon, kind, "test", valid, every_three=True)
        train = split_mask(frame.index, horizon, kind, "train", valid)
        threshold = float(frame.loc[frame.index.year <= 2021, "level"].dropna().quantile(.99)) if kind == "water" else None
        model = lgb.Booster(model_file=str(Path(trials) / item["selected_trial"] / "model.txt"))
        if model.feature_name() != list(x):
            raise ValueError("Final inference features differ from frozen trial")
        prediction = model.predict(x[test]) + offset[test].to_numpy()
        if kind == "energy" and variant == "solar_mw":
            prediction = np.maximum(prediction, 0)
        report = {"task": item["task"], "kind": kind, "variant": variant, "horizon_hours": horizon,
                  "units": "metres MSL" if kind == "water" else "MW", "num_leaves": item["num_leaves"],
                  "model": metrics(actual[test], prediction, threshold),
                  "baselines": {name: metrics(actual[test], column[test], threshold) for name, column in baselines.items()},
                  "test_first_origin": str(frame.index[test].min()), "test_last_target": str((frame.index[test] + pd.Timedelta(hours=horizon)).max()),
                  "checkpoint_sha256": item["checkpoint_sha256"], "training_samples": int(train.sum())}
        if kind == "energy" and variant == "solar_mw":
            daylight = actual[test].to_numpy() > 5
            report["daylight_actual_gt5MW"] = metrics(actual[test].to_numpy()[daylight], prediction[daylight])
        rows = pd.DataFrame({"actual": actual[test], "prediction": prediction,
                             **{name: values[test] for name, values in baselines.items()}})
        rows["target_utc"] = rows.index + pd.Timedelta(hours=horizon)
        rows.to_csv(output / f"{item['task']}.csv.gz", compression={"method": "gzip", "mtime": 0})
        report["predictions_sha256"] = digest(output / f"{item['task']}.csv.gz")
        results.append(report)
        print(json.dumps(report), flush=True)
    report = {"selection_sha256": digest(selection_path), "protocol_sha256": digest(protocol_path),
              "dataset_manifest_sha256": digest(Path(root) / "manifest.json"), "results": results,
              "seconds": round(time.monotonic() - started, 3), "device": "CPU",
              "test_evaluation": "one frozen evaluation; fixed variants/horizons retained regardless of final score"}
    (output / "metrics.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=HERE / "data-v2")
    parser.add_argument("--select", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.select:
        print(json.dumps(freeze_selection(args.select, args.output, args.data / "manifest.json", HERE / "protocol.json"), indent=2))
