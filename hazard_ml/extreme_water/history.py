"""Locally pre-2022 Seattle forecast adaptation, selection and immutable year replays."""

from datetime import datetime, timezone
import gc
import hashlib
import json
from pathlib import Path
import random
import shutil
import time

import lightgbm as lgb
import numpy as np
import pandas as pd

from hazard_ml.timeseries import train as old

HERE = Path(__file__).resolve().parent
HORIZONS = (1, 6, 24)
KNOWN = ("tide", "hour_sin", "hour_cos", "doy_sin", "doy_cos")
WEATHER = ("pressure", "wind_u", "wind_v", "wind_speed")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n")


def directory_sha(root):
    entries = [(str(p.relative_to(root)), sha(p)) for p in sorted(Path(root).rglob("*")) if p.is_file()]
    return hashlib.sha256(json.dumps(entries).encode()).hexdigest()


def verify_protocol(root=None):
    protocol = read(HERE / "historical_protocol.json")
    for name, expected in protocol["source_code_sha256"].items():
        if sha(HERE / name) != expected:
            raise ValueError("Source code differs from its frozen protocol")
    if root is not None and sha(Path(root) / "manifest.json") != protocol["data_manifest_sha256"]:
        raise ValueError("Dataset manifest differs from frozen protocol")
    return protocol


def prepare(source, output):
    """Split existing, previously studied raw observations; this stage does not fit a model."""
    source, output = Path(source), Path(output)
    output.mkdir(parents=True, exist_ok=False)
    source_manifest = read(source.parent / "manifest.json")
    if sha(source) != source_manifest["data_sha256"][source.name]:
        raise ValueError("Source differs from its frozen receipt")
    frame = pd.read_csv(source, index_col=0, parse_dates=True)
    frame.index = pd.to_datetime(frame.index, utc=True)
    if frame.index.has_duplicates or not frame.index.is_monotonic_increasing:
        raise ValueError("Unique ordered observations required")
    hashes, counts = {}, {}
    for year in range(2015, 2025):
        part = frame[frame.index.year == year]
        path = output / f"water-{year}.csv.gz"
        part.to_csv(path, compression={"method": "gzip", "mtime": 0})
        hashes[path.name] = sha(path)
        counts[str(year)] = {"hours": len(part), "non_null": part.count().to_dict()}
    day = frame.loc["2022-12-27", "level"]
    write(output / "source_record_check.json", {"hours": len(day), "maximum_m_msl": float(day.max()),
                                               "earliest_maximum_utc": str(day.idxmax())})
    manifest = {"created_utc": datetime.now(timezone.utc).isoformat(), "source": str(source),
                "source_sha256": sha(source), "source_manifest_sha256": sha(source.parent / "manifest.json"),
                "data_sha256": hashes, "year_counts": counts,
                "split": {"tide_warmup": 2015, "train": [2016, 2019], "select": 2020,
                          "calibrate": 2021, "retrospective_local_holdout": [2022, 2024]},
                "reference": "NOAA Seattle9447130 hourly MSL, regionalPortTownsend9444900 observed weather",
                "overlap": "These raw observations have been studied before; only this experiment's local adaptation and selection exclude2022+. Foundation-pretraining overlap is unknown."}
    write(output / "manifest.json", manifest)
    return manifest


def raw_frame(root, last_year):
    if last_year not in (2020, 2021, 2022, 2023, 2024):
        raise ValueError("Undeclared data access")
    root = Path(root)
    manifest, frames = read(root / "manifest.json"), []
    for year in range(2015, last_year + 1):
        name = f"water-{year}.csv.gz"
        if sha(root / name) != manifest["data_sha256"][name]:
            raise ValueError("Year input checksum mismatch")
        frame = pd.read_csv(root / name, index_col=0, parse_dates=True)
        frame.index = pd.to_datetime(frame.index, utc=True)
        if not (frame.index.year == year).all():
            raise ValueError("Year partition contains another year")
        frames.append(frame)
    return pd.concat(frames)


def series_frame(raw):
    decomposition = old.tide.decompose(raw["level"])
    frame = pd.DataFrame(index=raw.index)
    frame["target"] = decomposition["residual"]
    frame["addback"] = decomposition["mean"] + decomposition["tide"]
    frame["actual"] = raw["level"]
    frame["tide"] = decomposition["tide"]
    for name in WEATHER:
        frame[name] = raw[name]
    index = frame.index
    frame["hour_sin"], frame["hour_cos"] = np.sin(2 * np.pi * index.hour / 24), np.cos(2 * np.pi * index.hour / 24)
    frame["doy_sin"], frame["doy_cos"] = np.sin(2 * np.pi * index.day_of_year / 365.25), np.cos(2 * np.pi * index.day_of_year / 365.25)
    return frame


def common_mask(raw, frame, year):
    index = frame.index
    mask = ((index.year == year) & ((index + pd.Timedelta(hours=24)).year == year)
            & (frame["target"].shift(1).rolling(512, min_periods=512).count() >= 461)
            & frame["target"].shift(1).notna() & frame["pressure"].shift(1).notna()
            & frame["wind_speed"].shift(1).notna() & frame["target"].shift(25).notna())
    for horizon in HORIZONS:
        mask &= frame["actual"].shift(-horizon).notna() & frame["addback"].shift(-horizon).notna()
    return mask


def origin_inputs(frame, origins):
    result = []
    for position in frame.index.get_indexer(origins):
        if position < 512 or position + 24 >= len(frame):
            raise ValueError("Incomplete declared context")
        past, future = frame.iloc[position - 512:position], frame.iloc[position:position + 25]
        result.append({"target": past["target"].to_numpy(dtype=np.float32),
                       "past_covariates": {name: past[name].to_numpy(dtype=np.float32) for name in (*WEATHER, *KNOWN)},
                       "future_covariates": {name: future[name].to_numpy(dtype=np.float32) for name in KNOWN}})
    return result


def training_items(frame):
    result = []
    for year in range(2016, 2020):
        part = frame[frame.index.year == year]
        if not len(part):
            raise ValueError("Missing training year")
        result.append({"target": part["target"].to_numpy(dtype=np.float32),
                       "past_covariates": {name: part[name].to_numpy(dtype=np.float32) for name in (*WEATHER, *KNOWN)}})
    return result


def pipeline(path=None, device="cuda"):
    from chronos import Chronos2Pipeline
    config = verify_protocol()["chronos2"]
    kwargs = {} if path else {"revision": config["revision"]}
    return Chronos2Pipeline.from_pretrained(str(path) if path else config["id"], device_map=device, **kwargs)


def infer(model, frame, origins):
    output = {q: [] for q in (.5, .9)}
    for start in range(0, len(origins), 1024):
        batch = origins[start:start + 1024]
        tensors = model.predict(origin_inputs(frame, batch), prediction_length=25, context_length=512,
                                batch_size=256, cross_learning=False)
        for quantile in output:
            qi = model.quantiles.index(quantile)
            output[quantile].append(np.stack([row[0, qi].float().cpu().numpy()[list(HORIZONS)] for row in tensors]))
    positions = frame.index.get_indexer(origins)
    for quantile in output:
        output[quantile] = np.concatenate(output[quantile])
        for column, horizon in enumerate(HORIZONS):
            output[quantile][:, column] += frame["addback"].iloc[positions + horizon].to_numpy()
    return output


def save_prediction(output, name, frame, origins, prediction):
    positions = frame.index.get_indexer(origins)
    rows, scores = pd.DataFrame(index=origins), {}
    rows.index.name = "origin_utc"
    for column, horizon in enumerate(HORIZONS):
        actual = frame["actual"].iloc[positions + horizon].to_numpy()
        rows[f"target_h{horizon}_utc"] = origins + pd.Timedelta(hours=horizon)
        rows[f"actual_h{horizon}"] = actual
        rows[f"prediction_h{horizon}"] = prediction[:, column]
        scores[str(horizon)] = old.metrics(actual, prediction[:, column])
    path = Path(output) / f"{name}.csv.gz"
    rows.to_csv(path, compression={"method": "gzip", "mtime": 0})
    return {"file": path.name, "sha256": sha(path), "origins": len(origins), "horizons": scores,
            "mean_mae": float(np.mean([m["mae"] for m in scores.values()])),
            "origin_ids_sha256": hashlib.sha256("\n".join(map(str, origins)).encode()).hexdigest()}


def simple_predictions(raw, origins):
    output = {name: [] for name in ("tide_only", "surge_persistence", "level_persistence")}
    for horizon in HORIZONS:
        _, _, _, _, _, baselines = old.water_features(raw, horizon)
        for name in output:
            output[name].append(baselines.loc[origins, name].to_numpy())
    return {name: np.stack(values, axis=1) for name, values in output.items()}


def trial(root, output, seed, learning_rate, smoke=False):
    import torch
    from chronos.chronos2.preprocess import from_list_of_dicts
    from transformers import TrainerCallback
    protocol = verify_protocol(root)
    if seed not in (0, 1) or learning_rate not in (1e-6, 1e-5):
        raise ValueError("Undeclared trial")
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    raw = raw_frame(root, 2020)
    frame = series_frame(raw)
    class Counter(TrainerCallback):
        steps = 0
        def on_train_end(self, args, state, control, **kwargs):
            self.steps = state.global_step
    counter = Counter()
    steps = 2 if smoke else 1000
    prepared = from_list_of_dicts(training_items(frame), prediction_length=25, known_covariates_names=list(KNOWN))
    trained = pipeline().fit(prepared, prediction_length=25, context_length=512, finetune_mode="full",
                             learning_rate=learning_rate, num_steps=steps, batch_size=256, min_past=512,
                             output_dir=output / "training", callbacks=[counter], remove_printer_callback=True,
                             disable_tqdm=True, logging_steps=steps if smoke else 200, seed=seed, data_seed=seed)
    if counter.steps != steps:
        raise ValueError("Incomplete training is INCONCLUSIVE")
    checkpoint = output / "checkpoint"
    shutil.copytree(output / "training/finetuned-ckpt", checkpoint)
    origins = frame.index[common_mask(raw, frame, 2020)]
    if smoke:
        origins = origins[:100]
    values = infer(trained, frame, origins)
    report = {"smoke": smoke, "quality": "INCONCLUSIVE" if smoke else "validation only", "steps": counter.steps,
              "seed": seed, "learning_rate": learning_rate, "parameters": sum(p.numel() for p in trained.model.parameters()),
              "gpu": torch.cuda.get_device_name(), "protocol_sha256": sha(HERE / "historical_protocol.json"),
              "data_manifest_sha256": sha(Path(root) / "manifest.json"), "checkpoint_sha256": directory_sha(checkpoint),
              "local_training_years": [2016, 2019], "selection_year": 2020, "maximum_opened_year": 2020,
              "test_opened": False, "validation": save_prediction(output, "chronos2_finetuned", frame, origins, values[.5]),
              "native_q90": save_prediction(output, "chronos2_native_q90", frame, origins, values[.9]),
              "foundation_revision": protocol["chronos2"]["revision"]}
    report["wall_seconds_including_checkpoint_hash"] = time.monotonic() - started
    write(output / "validation.json", report)
    return report


def baseline_trial(root, output, horizon, leaves):
    verify_protocol(root)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    raw = raw_frame(root, 2020)
    frame = series_frame(raw)
    matrices, target, offset, actual, valid, _ = old.water_features(raw, horizon)
    train = (valid & (raw.index.year >= 2016) & (raw.index.year <= 2019)
             & ((raw.index + pd.Timedelta(hours=horizon)).year == raw.index.year))
    origins = frame.index[common_mask(raw, frame, 2020)]
    x = matrices["gauge_weather"]
    model = lgb.LGBMRegressor(n_estimators=600, learning_rate=.05, num_leaves=leaves, min_child_samples=80,
                             n_jobs=4, random_state=0, verbosity=-1, deterministic=True, force_col_wise=True, metric="l1")
    model.fit(x[train], target[train], eval_X=(x.loc[origins],), eval_y=(target.loc[origins],),
              callbacks=[lgb.early_stopping(35, verbose=False)])
    values = model.predict(x.loc[origins]) + offset.loc[origins].to_numpy()
    checkpoint = output / "model.txt"
    model.booster_.save_model(str(checkpoint))
    rows = pd.DataFrame({"actual": actual.loc[origins], "prediction": values}, index=origins)
    rows.index.name = "origin_utc"
    path = output / "validation.csv.gz"
    rows.to_csv(path, compression={"method": "gzip", "mtime": 0})
    report = {"horizon": horizon, "leaves": leaves, "validation": old.metrics(actual.loc[origins], values),
              "origins_sha256": hashlib.sha256("\n".join(map(str, origins)).encode()).hexdigest(),
              "checkpoint_sha256": sha(checkpoint), "prediction_sha256": sha(path), "train_samples": int(train.sum()),
              "protocol_sha256": sha(HERE / "historical_protocol.json"), "data_manifest_sha256": sha(Path(root) / "manifest.json"),
              "local_training_years": [2016, 2019], "selection_year": 2020, "maximum_opened_year": 2020,
              "test_opened": False, "smoke": False, "wall_seconds": time.monotonic() - started}
    write(output / "validation.json", report)
    return report


def freeze(root, run):
    root, run = Path(root), Path(run)
    verify_protocol(root)
    if (run / "selection.json").exists():
        raise FileExistsError("Refusing to replace selection")
    neural = [(p, read(p)) for p in (run / "trials").glob("chronos*/validation.json")]
    baselines = [(p, read(p)) for p in (run / "trials").glob("gbm*/validation.json")]
    if len(neural) != 4 or len(baselines) != 9:
        raise ValueError("Require all four neural and nine GBM validations")
    if {(r["seed"], r["learning_rate"]) for _, r in neural} != {(s, lr) for s in (0, 1) for lr in (1e-6, 1e-5)}:
        raise ValueError("Neural matrix mismatch")
    if {(r["horizon"], r["leaves"]) for _, r in baselines} != {(h, leaves) for h in HORIZONS for leaves in (15, 31, 63)}:
        raise ValueError("GBM matrix mismatch")
    raw = raw_frame(root, 2020)
    frame = series_frame(raw)
    origins = frame.index[common_mask(raw, frame, 2020)]
    identity = hashlib.sha256("\n".join(map(str, origins)).encode()).hexdigest()
    for report_path, report in neural + baselines:
        if (report["smoke"] or report["test_opened"] or report["maximum_opened_year"] != 2020
                or report["protocol_sha256"] != sha(HERE / "historical_protocol.json")
                or report["data_manifest_sha256"] != sha(root / "manifest.json")):
            raise ValueError("Invalid, incomplete or exposed validation")
        if "seed" in report:
            if report["steps"] != 1000 or report["validation"]["origin_ids_sha256"] != identity:
                raise ValueError("Incomplete neural fit/cohort")
            if sha(report_path.parent / "chronos2_finetuned.csv.gz") != report["validation"]["sha256"]:
                raise ValueError("Neural validation predictions changed")
        elif report["origins_sha256"] != identity:
            raise ValueError("Mismatched GBM cohort")
        elif sha(report_path.parent / "validation.csv.gz") != report["prediction_sha256"]:
            raise ValueError("GBM validation predictions changed")
    p, report = min(neural, key=lambda pair: (pair[1]["validation"]["mean_mae"], pair[1]["learning_rate"], pair[1]["seed"]))
    chosen = {"trial": p.parent.name, "checkpoint_sha256": report["checkpoint_sha256"],
              "validation_report_sha256": sha(p), "validation": report["validation"]}
    gbm = {}
    for horizon in HORIZONS:
        p, r = min(((p, r) for p, r in baselines if r["horizon"] == horizon), key=lambda pair: (pair[1]["validation"]["mae"], pair[1]["leaves"]))
        gbm[str(horizon)] = {"trial": p.parent.name, "checkpoint_sha256": r["checkpoint_sha256"], "validation": r["validation"]}
    result = {"frozen_utc": datetime.now(timezone.utc).isoformat(), "frozen": True,
              "protocol_sha256": sha(HERE / "historical_protocol.json"), "data_manifest_sha256": sha(root / "manifest.json"),
              "neural": chosen, "lightgbm": gbm, "selection_year": 2020,
              "rule": "Mean2020MAEover1/6/24h;tieslowerLRthenSeed; GBM2020MAEperh,tiesfewerleaves", "maximum_opened_year": 2020}
    write(run / "selection.json", result)
    output = run / "selection_2020"
    output.mkdir(exist_ok=False)
    for name in ("chronos2_finetuned", "chronos2_native_q90"):
        shutil.copy2(run / "trials" / chosen["trial"] / f"{name}.csv.gz", output / f"{name}.csv.gz")
    values = np.empty((len(origins), 3))
    for column, h in enumerate(HORIZONS):
        rows = pd.read_csv(run / "trials" / gbm[str(h)]["trial"] / "validation.csv.gz", index_col=0)
        values[:, column] = rows["prediction"].to_numpy()
    reports = {"lightgbm_weather": save_prediction(output, "lightgbm_weather", frame, origins, values)}
    for name, values in simple_predictions(raw, origins).items():
        reports[name] = save_prediction(output, name, frame, origins, values)
    write(output / "metrics.json", {"year": 2020, "models": reports, "selection_sha256": sha(run / "selection.json")})
    return result


def evaluate_year(root, run, year):
    import torch
    root, run = Path(root), Path(run)
    verify_protocol(root)
    if year not in (2021, 2022, 2023, 2024):
        raise ValueError("Undeclared evaluation year")
    selection = read(run / "selection.json")
    if (not selection["frozen"] or selection["protocol_sha256"] != sha(HERE / "historical_protocol.json")
            or selection["data_manifest_sha256"] != sha(root / "manifest.json")):
        raise ValueError("Frozen protocol/data mismatch")
    if year >= 2022:
        release = read(run / "final_release.json")
        if (release["selection_sha256"] != sha(run / "selection.json")
                or release["analysis_protocol_sha256"] != sha(run / "release-analysis-protocol.json")
                or release["calibration_sha256"] != sha(run / "release-calibration.json")):
            raise ValueError("Final release analysis/calibration/selection hash mismatch")
    checkpoint = run / "trials" / selection["neural"]["trial"] / "checkpoint"
    if directory_sha(checkpoint) != selection["neural"]["checkpoint_sha256"]:
        raise ValueError("Selected neural checkpoint mismatch")
    for item in selection["lightgbm"].values():
        if sha(run / "trials" / item["trial"] / "model.txt") != item["checkpoint_sha256"]:
            raise ValueError("Selected GBM checkpoint mismatch")
    marker = run / f"year-{year}.started.json"
    with marker.open("x") as handle:
        json.dump({"started_utc": datetime.now(timezone.utc).isoformat(), "selection_sha256": sha(run / "selection.json"),
                   "before_first_evaluation_year_read": True, "year": year}, handle)
    started = time.monotonic()
    raw = raw_frame(root, year)
    frame = series_frame(raw)
    origins = frame.index[common_mask(raw, frame, year)]
    output = run / f"year-{year}"
    output.mkdir(parents=True, exist_ok=False)
    model = pipeline(checkpoint)
    inferred = infer(model, frame, origins)
    models = {"chronos2_finetuned": save_prediction(output, "chronos2_finetuned", frame, origins, inferred[.5]),
              "chronos2_native_q90": save_prediction(output, "chronos2_native_q90", frame, origins, inferred[.9])}
    del model
    gc.collect()
    torch.cuda.empty_cache()
    values = np.empty((len(origins), 3))
    for column, h in enumerate(HORIZONS):
        matrices, _, offset, _, _, _ = old.water_features(raw, h)
        gbm = lgb.Booster(model_file=str(run / "trials" / selection["lightgbm"][str(h)]["trial"] / "model.txt"))
        values[:, column] = gbm.predict(matrices["gauge_weather"].loc[origins]) + offset.loc[origins].to_numpy()
    models["lightgbm_weather"] = save_prediction(output, "lightgbm_weather", frame, origins, values)
    for name, values in simple_predictions(raw, origins).items():
        models[name] = save_prediction(output, name, frame, origins, values)
    report = {"year": year, "split": "calibration" if year == 2021 else "retrospective_local_holdout",
              "models": models, "gpu": torch.cuda.get_device_name(), "origins": len(origins),
              "selection_sha256": sha(run / "selection.json"), "protocol_sha256": sha(HERE / "historical_protocol.json"),
              "wall_seconds_excludes_initial_integrity_reads": time.monotonic() - started,
              "pretraining_overlap": "Unknown; this is locally time-separated historical evaluation, not unseen foundation data"}
    write(output / "metrics.json", report)
    return report
