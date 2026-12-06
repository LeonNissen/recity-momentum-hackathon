"""Larger pretrained models, validation-only selection and guarded 2026 comparison."""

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
from hazard_ml.timeseries_scale import data

HERE = Path(__file__).resolve().parent


def directory_sha(root):
    digests = [(str(p.relative_to(root)), data.sha(p)) for p in sorted(Path(root).rglob("*")) if p.is_file()]
    return hashlib.sha256(json.dumps(digests).encode()).hexdigest()


def task_slug(seed, lr):
    return f"chronos2-seed{seed}-lr{lr:g}"


def load_pipeline(which, path=None):
    from chronos import Chronos2Pipeline, Chronos3Pipeline
    config = data.json_read(HERE / "protocol.json")["models"][which]
    cls = Chronos3Pipeline if which == "chronos3_zero_shot" else Chronos2Pipeline
    kwargs = {} if path else {"revision": config["revision"]}
    return cls.from_pretrained(str(path) if path else config["id"], device_map="cuda", **kwargs)


def infer(pipeline, frame, origins, model3=False):
    inputs = data.origin_inputs(frame, origins)
    kwargs = {"context_upsampling": False, "symmetric_averaging": True,
              "clip_nonnegative": False, "snap_integers": False} if model3 else {}
    outputs = pipeline.predict(inputs, prediction_length=25, context_length=512,
                               batch_size=256, cross_learning=False, **kwargs)
    qindex = pipeline.quantiles.index(.5)
    prediction = np.stack([row[0, qindex].float().cpu().numpy()[list(data.HORIZONS)] for row in outputs])
    positions = frame.index.get_indexer(origins)
    for column, horizon in enumerate(data.HORIZONS):
        prediction[:, column] += frame["addback"].iloc[positions + horizon].to_numpy()
    return prediction


def score(frame, origins, prediction, study, output, prefix):
    if study == "solar_mw":
        prediction = np.maximum(prediction, 0)
    positions = frame.index.get_indexer(origins)
    rows = pd.DataFrame(index=origins)
    result = {}
    for column, horizon in enumerate(data.HORIZONS):
        actual = frame["actual"].iloc[positions + horizon].to_numpy()
        rows[f"actual_h{horizon}"] = actual
        rows[f"prediction_h{horizon}"] = prediction[:, column]
        result[str(horizon)] = old.metrics(actual, prediction[:, column])
    path = Path(output) / f"{prefix}-{study}.csv.gz"
    rows.to_csv(path, compression={"method": "gzip", "mtime": 0})
    return {"horizons": result, "mean_mae": float(np.mean([m["mae"] for m in result.values()])),
            "origins": len(origins), "origin_ids_sha256": hashlib.sha256("\n".join(map(str, origins)).encode()).hexdigest(),
            "predictions_sha256": data.sha(path), "units": "metres MSL" if study == "water" else "MW"}


def preflight(root, output, original_development=False):
    import torch
    from chronos.chronos2.preprocess import from_list_of_dicts
    from transformers import TrainerCallback
    # The old 2024/25 holdout is development now; this path cannot contain 2026.
    _, _, studies = data.series_frames(root, final=original_development)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    pipeline = load_pipeline("chronos2_finetune")
    inputs = from_list_of_dicts(data.training_items(studies), prediction_length=25,
                                known_covariates_names=list(data.KNOWN))
    class StepCounter(TrainerCallback):
        steps = 0
        def on_train_end(self, args, state, control, **kwargs):
            self.steps = state.global_step
    counter = StepCounter()
    started = time.monotonic()
    tuned = pipeline.fit(inputs, prediction_length=25, finetune_mode="full", context_length=512,
                         learning_rate=1e-6, num_steps=2, batch_size=256, min_past=512,
                         output_dir=output / "smoke", callbacks=[counter], remove_printer_callback=True,
                         disable_tqdm=True, logging_steps=2, seed=0, data_seed=0)
    if counter.steps != 2:
        raise ValueError("Smoke training did not complete its declared steps")
    report = {"smoke": True, "quality": "INCONCLUSIVE", "test_opened": False,
              "gpu": torch.cuda.get_device_name(), "steps": counter.steps,
              "parameters": sum(p.numel() for p in tuned.model.parameters()),
              "training_2steps_seconds": time.monotonic() - started, "throughput": {},
              "development_source": "previous experiment files through2025" if original_development else "new train/validation files"}
    del tuned, pipeline
    gc.collect()
    torch.cuda.empty_cache()
    for which in ("chronos2_zero_shot", "chronos3_zero_shot"):
        pipeline = load_pipeline(which)
        report["throughput"][which] = {}
        for study, frame in studies.items():
            origins = frame.index[data.common_mask(frame, "val")][:100]
            started = time.monotonic()
            values = infer(pipeline, frame, origins, which == "chronos3_zero_shot")
            torch.cuda.synchronize()
            if values.shape != (len(origins), 3) or not np.isfinite(values).all():
                raise ValueError("Preflight inference failed shape/finite checks")
            report["throughput"][which][study] = {"origins": len(origins), "seconds": time.monotonic() - started}
        del pipeline
        gc.collect()
        torch.cuda.empty_cache()
    (output / "preflight.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def neural_trial(root, output, seed, lr):
    import torch
    from chronos.chronos2.preprocess import from_list_of_dicts
    from transformers import TrainerCallback
    protocol = data.json_read(HERE / "protocol.json")
    config = protocol["models"]["chronos2_finetune"]
    if seed not in config["seeds"] or lr not in config["learning_rates"]:
        raise ValueError("Undeclared trial")
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    _, _, studies = data.series_frames(root)
    inputs = from_list_of_dicts(data.training_items(studies), prediction_length=25,
                                known_covariates_names=list(data.KNOWN))
    pipeline = load_pipeline("chronos2_finetune")
    class StepCounter(TrainerCallback):
        steps = 0
        def on_train_end(self, args, state, control, **kwargs):
            self.steps = state.global_step
    counter = StepCounter()
    trained = pipeline.fit(inputs, prediction_length=25, finetune_mode="full", context_length=512,
                           learning_rate=lr, num_steps=1000, batch_size=256, min_past=512,
                           output_dir=output / "training", callbacks=[counter], remove_printer_callback=True,
                           disable_tqdm=True, logging_steps=200, seed=seed, data_seed=seed)
    if counter.steps != 1000:
        raise ValueError("Incomplete training is INCONCLUSIVE and cannot enter model selection")
    checkpoint = output / "checkpoint"
    shutil.copytree(output / "training/finetuned-ckpt", checkpoint)
    result = {"seed": seed, "learning_rate": lr, "steps": counter.steps, "smoke": False,
              "fresh_test_opened": False, "parameters": sum(p.numel() for p in trained.model.parameters()),
              "gpu": torch.cuda.get_device_name(), "checkpoint_sha256": directory_sha(checkpoint),
              "protocol_sha256": data.sha(HERE / "protocol.json"), "dataset_manifest_sha256": data.sha(Path(root) / "manifest.json"),
              "validation": {}}
    for study, frame in studies.items():
        origins = frame.index[data.common_mask(frame, "val")]
        result["validation"][study] = score(frame, origins, infer(trained, frame, origins), study, output, "validation")
    result["seconds"] = time.monotonic() - started
    (output / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def baseline_arrays(root, study, horizon, final=False):
    water, energy, studies = data.series_frames(root, final)
    if study == "water":
        matrices, y, offset, actual, valid, baselines = old.water_features(water, horizon)
        x, raw = matrices["gauge_weather"], water
    else:
        x, y, offset, actual, valid, baselines = old.energy_features(energy, horizon, study)
        raw = energy
    return raw, x, y, offset, actual, valid, baselines, studies[study]


def baseline_trial(root, output, study, horizon, leaves):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    raw, x, y, offset, actual, valid, _, frame = baseline_arrays(root, study, horizon)
    first = 2016 if study == "water" else 2023
    train = valid & (raw.index.year >= first) & (raw.index.year <= 2024)
    train &= (raw.index + pd.Timedelta(hours=horizon)).year == raw.index.year
    val = data.common_mask(frame, "val")
    model = lgb.LGBMRegressor(n_estimators=600, learning_rate=.05, num_leaves=leaves, min_child_samples=80,
                             n_jobs=4, random_state=0, verbosity=-1, deterministic=True, force_col_wise=True, metric="l1")
    model.fit(x[train], y[train], eval_X=(x[val],), eval_y=(y[val],),
              callbacks=[lgb.early_stopping(35, verbose=False)])
    prediction = model.predict(x[val]) + offset[val].to_numpy()
    if study == "solar_mw":
        prediction = np.maximum(prediction, 0)
    model.booster_.save_model(str(output / "model.txt"))
    report = {"study": study, "horizon": horizon, "leaves": leaves, "smoke": False, "fresh_test_opened": False,
              "train_samples": int(train.sum()), "validation": old.metrics(actual[val], prediction),
              "origin_ids_sha256": hashlib.sha256("\n".join(map(str, frame.index[val])).encode()).hexdigest(),
              "checkpoint_sha256": data.sha(output / "model.txt"), "protocol_sha256": data.sha(HERE / "protocol.json"),
              "dataset_manifest_sha256": data.sha(Path(root) / "manifest.json"), "seconds": time.monotonic() - started}
    (output / "validation.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def select(root, trials, output):
    output = Path(output)
    if output.exists():
        raise FileExistsError("Refusing to replace a frozen selection")
    reports = [(p, data.json_read(p)) for p in Path(trials).glob("*/validation.json")]
    neural = [(p, r) for p, r in reports if "seed" in r]
    gbm = [(p, r) for p, r in reports if "leaves" in r]
    if len(neural) != 4 or len(gbm) != 27:
        raise ValueError("All4full neural fits and27baseline fits must complete")
    if {(r["study"], r["horizon"], r["leaves"]) for _, r in gbm} != {
            (s, h, leaves) for s in data.STUDIES for h in data.HORIZONS for leaves in (15, 31, 63)}:
        raise ValueError("Wrong baseline matrix")
    if {(r["seed"], r["learning_rate"]) for _, r in neural} != {(s, lr) for s in (0, 1) for lr in (1e-6, 1e-5)}:
        raise ValueError("Wrong neural matrix")
    _, _, frames = data.series_frames(root)
    selected = {}
    for p, r in reports:
        if r["smoke"] is not False or r["fresh_test_opened"] is not False or ("steps" in r and r["steps"] != 1000):
            raise ValueError("Incomplete or test-exposed trial")
        if r["protocol_sha256"] != data.sha(HERE / "protocol.json") or r["dataset_manifest_sha256"] != data.sha(Path(root) / "manifest.json"):
            raise ValueError("Trial data/protocol mismatch")
    for study, frame in frames.items():
        origins = frame.index[data.common_mask(frame, "val")]
        identity = hashlib.sha256("\n".join(map(str, origins)).encode()).hexdigest()
        if any(r["validation"][study]["origin_ids_sha256"] != identity or r["validation"][study]["origins"] != len(origins) for _, r in neural):
            raise ValueError("Neural validation must cover the complete frozen cohort")
        p, r = min(neural, key=lambda item: (item[1]["validation"][study]["mean_mae"], item[1]["learning_rate"], item[1]["seed"]))
        chosen = {"neural_trial": p.parent.name, "checkpoint_sha256": r["checkpoint_sha256"], "seed": r["seed"],
                  "learning_rate": r["learning_rate"], "validation": r["validation"][study], "baselines": {}}
        for h in data.HORIZONS:
            matches = [(p, r) for p, r in gbm if r["study"] == study and r["horizon"] == h]
            if len(matches) != 3 or any(r["origin_ids_sha256"] != identity or r["validation"]["samples"] != len(origins) for _, r in matches):
                raise ValueError("Baseline validation cohort mismatch")
            p, r = min(matches, key=lambda item: (item[1]["validation"]["mae"], item[1]["leaves"]))
            chosen["baselines"][str(h)] = {"trial": p.parent.name, "checkpoint_sha256": r["checkpoint_sha256"], "validation": r["validation"]}
        selected[study] = chosen
    result = {"frozen": True, "protocol_sha256": data.sha(HERE / "protocol.json"),
              "dataset_manifest_sha256": data.sha(Path(root) / "manifest.json"), "selected": selected}
    output.write_text(json.dumps(result, indent=2) + "\n")
    return result


def final_study(root, run, study):
    import torch
    run = Path(run)
    selection_path = run / "selection.json"
    selection = data.json_read(selection_path)
    if not selection.get("frozen") or selection["dataset_manifest_sha256"] != data.sha(Path(root) / "manifest.json") or selection["protocol_sha256"] != data.sha(HERE / "protocol.json"):
        raise ValueError("Frozen final data/protocol mismatch")
    chosen = selection["selected"][study]
    checkpoint = run / "trials" / chosen["neural_trial"] / "checkpoint"
    if directory_sha(checkpoint) != chosen["checkpoint_sha256"]:
        raise ValueError("Final neural checkpoint mismatch")
    for item in chosen["baselines"].values():
        if data.sha(run / "trials" / item["trial"] / "model.txt") != item["checkpoint_sha256"]:
            raise ValueError("Final baseline checkpoint mismatch")
    marker = run / f"{study}.final-started.json"
    with marker.open("x") as handle:
        json.dump({"selection_sha256": data.sha(selection_path), "study": study, "before_fresh_test_read": True}, handle)
    started = time.monotonic()
    _, _, frames = data.series_frames(root, final=True)
    frame = frames[study]
    origins = frame.index[data.common_mask(frame, "test")]
    output = run / "final" / study
    output.mkdir(parents=True, exist_ok=False)
    result = {"study": study, "origins": len(origins), "selection_sha256": data.sha(selection_path), "models": {},
              "gpu": torch.cuda.get_device_name(), "fresh_period": [str(origins.min()), str(origins.max())]}
    for name, path in (("chronos2_finetuned", checkpoint), ("chronos2_zero_shot", None), ("chronos3_zero_shot", None)):
        which = "chronos2_finetune" if path else name
        pipeline = load_pipeline(which, path)
        prediction = infer(pipeline, frame, origins, name == "chronos3_zero_shot")
        result["models"][name] = score(frame, origins, prediction, study, output, name)
        del pipeline
        gc.collect()
        torch.cuda.empty_cache()
    predictions = np.empty((len(origins), 3))
    for column, h in enumerate(data.HORIZONS):
        _, x, _, offset, _, _, _, _ = baseline_arrays(root, study, h, final=True)
        model = lgb.Booster(model_file=str(run / "trials" / chosen["baselines"][str(h)]["trial"] / "model.txt"))
        predictions[:, column] = model.predict(x.loc[origins]) + offset.loc[origins].to_numpy()
    result["models"]["lightgbm_refit"] = score(frame, origins, predictions, study, output, "lightgbm_refit")
    result["seconds"] = time.monotonic() - started
    (output / "metrics.json").write_text(json.dumps(result, indent=2) + "\n")
    return result
