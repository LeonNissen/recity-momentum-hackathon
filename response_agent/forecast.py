"""Water level 1 to 24 hours ahead at a tide gauge, with a backtest on held-out years.

    level(t+h) = mean + tide(t+h) + residual(t+h)        tide and mean are known ahead (tide.py)

Only the residual (the surge) is forecast. Four forecasters, scored on the same origins:

    tide_only     residual = 0: what a tide table alone gives
    persistence   residual stays what it is now
    lightgbm      one gradient-boosted model per lead hour on lagged residuals and the tide
    chronos       amazon/chronos-bolt-small, a pretrained time-series model, zero-shot on the
                  last 512 hours of residual (no training on this gauge)

Split by time, no shuffling: train up to 2015, validation 2016 to 2018 (early stopping and the
error margins the rules use), test 2019 onwards (touched once, for the numbers we report).
Nothing but the gauge's own past enters a forecast: no weather, no future observation.

    uv run python forecast.py san_francisco [--no-chronos]
"""

import argparse
import json
import pickle
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

import gauge
import tide

HERE = Path(__file__).resolve().parent
HORIZONS = list(range(1, 25))
LAGS = [0, 1, 2, 3, 4, 5, 6, 8, 10, 12, 13, 18, 24, 25, 36, 48, 72]
TRAIN_END, VAL_END = "2015-12-31 23:00", "2018-12-31 23:00"
CONTEXT = 512
REPORT = [1, 3, 6, 12, 24]


def features(frame: pd.DataFrame) -> pd.DataFrame:
    """One row per origin hour t, from values at t and before (plus the tide, which is known ahead)."""
    r = frame["residual"]
    out = {f"r_lag{k}": r.shift(k) for k in LAGS}
    for window in (6, 24, 72):
        out[f"r_mean{window}"] = r.rolling(window, min_periods=window // 2).mean()
    out["r_std24"] = r.rolling(24, min_periods=12).std()
    out["r_d1"], out["r_d3"], out["r_d6"] = r - r.shift(1), r - r.shift(3), r - r.shift(6)
    out["tide_now"] = frame["tide"]
    out["tide_range24"] = frame["tide"].rolling(24).max() - frame["tide"].rolling(24).min()
    day = frame.index.day_of_year.to_numpy() * 2 * np.pi / 365.25
    out["doy_sin"], out["doy_cos"] = np.sin(day), np.cos(day)
    return pd.DataFrame(out, index=frame.index)


def with_horizon(base: pd.DataFrame, frame: pd.DataFrame, h: int) -> pd.DataFrame:
    x = base.copy()
    x["tide_ahead"] = frame["tide"].shift(-h)
    x["tide_change"] = x["tide_ahead"] - x["tide_now"]
    return x


def train(frame: pd.DataFrame) -> dict:
    """One model per lead hour. The target is the change of the residual, so 0 is persistence."""
    base, r = features(frame), frame["residual"]
    ok_now = r.notna() & base["r_lag24"].notna()
    models, rounds = {}, {}
    for h in HORIZONS:
        x, y = with_horizon(base, frame, h), r.shift(-h) - r
        ok = ok_now & y.notna()
        tr, va = ok & (frame.index <= TRAIN_END), ok & (frame.index > TRAIN_END) & (frame.index <= VAL_END)
        model = lgb.LGBMRegressor(
            n_estimators=600, learning_rate=0.05, num_leaves=31, min_child_samples=100,
            subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=0, verbose=-1,
        )  # fmt: skip
        model.fit(x[tr], y[tr], eval_X=(x[va],), eval_y=(y[va],), callbacks=[lgb.early_stopping(40, verbose=False)])
        models[h], rounds[h] = model, int(model.best_iteration_)
    return {"models": models, "rounds": rounds, "columns": list(with_horizon(base, frame, 1).columns)}


def predict_lightgbm(bundle: dict, frame: pd.DataFrame, origins: pd.DatetimeIndex) -> np.ndarray:
    """Residual forecasts, shape (origins, 24)."""
    base = features(frame)
    out = np.full((len(origins), len(HORIZONS)), np.nan)
    now = frame["residual"].reindex(origins).to_numpy()
    for j, h in enumerate(HORIZONS):
        x = with_horizon(base, frame, h).reindex(origins)
        out[:, j] = now + bundle["models"][h].predict(x[bundle["columns"]])
    return out


def predict_chronos(frame: pd.DataFrame, origins: pd.DatetimeIndex) -> np.ndarray:
    """Zero-shot median forecast of the residual from the 512 hours before each origin (chronos_model.py)."""
    values = frame["residual"].to_numpy(dtype="float32")
    position = frame.index.get_indexer(origins)
    contexts = np.stack([values[p - CONTEXT + 1 : p + 1] for p in position])
    with tempfile.TemporaryDirectory() as tmp:
        np.save(f"{tmp}/in.npy", contexts)
        command = [sys.executable, str(HERE / "chronos_model.py"), f"{tmp}/in.npy", f"{tmp}/out.npy", str(len(HORIZONS))]
        subprocess.run(command, check=True, timeout=1800)
        return np.load(f"{tmp}/out.npy").astype("float64")


def truth(frame: pd.DataFrame, origins: pd.DatetimeIndex) -> np.ndarray:
    r = frame["residual"]
    return np.stack([r.shift(-h).reindex(origins).to_numpy() for h in HORIZONS], axis=1)


def usable_origins(frame: pd.DataFrame, start: str, end: str, step: int) -> pd.DatetimeIndex:
    """Origins with a gap-free context of 512 hours and a gap-free next 24 hours."""
    valid = frame["residual"].notna().astype(int)
    back = valid.rolling(CONTEXT).sum() == CONTEXT
    ahead = valid[::-1].rolling(len(HORIZONS) + 1).sum()[::-1] == len(HORIZONS) + 1
    ok = (back & ahead)[start:end]
    return ok.index[ok.to_numpy()][::step]


def score(pred: np.ndarray, obs: np.ndarray) -> dict:
    err = pred - obs
    return {
        "mae_m": [round(float(np.mean(np.abs(err[:, h - 1]))), 4) for h in REPORT],
        "rmse_m": [round(float(np.sqrt(np.mean(err[:, h - 1] ** 2))), 4) for h in REPORT],
    }


def backtest(city_id: str, use_chronos: bool = True) -> dict:
    started = time.time()
    frame = tide.decompose(gauge.load(city_id))
    bundle = train(frame)
    out_dir = HERE / "results" / city_id
    out_dir.mkdir(parents=True, exist_ok=True)

    # Error margins from the validation years: how far the observed level lay above the forecast.
    val = usable_origins(frame, "2016-01-01", VAL_END, 1)
    val_err = truth(frame, val) - predict_lightgbm(bundle, frame, val)
    margins = {q: np.quantile(val_err, q, axis=0).round(4).tolist() for q in (0.5, 0.9, 0.99)}
    bundle["margin_q90"], bundle["margin_q99"] = margins[0.9], margins[0.99]
    with open(out_dir / "model.pkl", "wb") as handle:
        pickle.dump(bundle, handle)

    test = usable_origins(frame, "2019-01-01", "2100-01-01", 3)
    obs = truth(frame, test)
    preds = {
        "tide_only": np.zeros_like(obs),
        "persistence": np.repeat(frame["residual"].reindex(test).to_numpy()[:, None], len(HORIZONS), axis=1),
        "lightgbm": predict_lightgbm(bundle, frame, test),
    }
    if use_chronos:
        t0 = time.time()
        preds["chronos_bolt_small"] = predict_chronos(frame, test)
        chronos_seconds = round(time.time() - t0, 1)

    # The hours that matter: the observed level at t+h is in the top 1% of the training years.
    level_ahead = np.stack(
        [(frame["level"] - frame["mean"]).shift(-h).reindex(test).to_numpy() for h in HORIZONS], axis=1
    )
    train_level = (frame["level"] - frame["mean"])[:TRAIN_END].dropna()
    high = float(train_level.quantile(0.99))
    result = {
        "city": city_id,
        "gauge": json.loads((gauge.DATA / f"gauge_{city_id}.json").read_text()),
        "split": {"train": f"up to {TRAIN_END[:4]}", "validation": "2016 to 2018", "test": "2019 onwards"},
        "train_hours": int((frame["residual"][:TRAIN_END].notna()).sum()),
        "test_origins": int(len(test)),
        "test_origin_step_hours": 3,
        "test_span": [str(test[0]), str(test[-1])],
        "lead_hours": REPORT,
        "residual_std_test_m": round(float(np.nanstd(obs[:, 0])), 4),
        "all_hours": {name: score(p, obs) for name, p in preds.items()},
        "high_water_threshold_m": round(high, 3),
        "high_water": {},
        "lightgbm_rounds": {h: bundle["rounds"][h] for h in REPORT},
        "margin_validation_m": {str(q): [m[h - 1] for h in REPORT] for q, m in margins.items()},
    }
    for name, p in preds.items():
        rows = {}
        for h in REPORT:
            mask = level_ahead[:, h - 1] >= high
            err = (p - obs)[mask, h - 1]
            rows[h] = {"n": int(mask.sum()), "mae_m": round(float(np.abs(err).mean()), 4), "bias_m": round(float(err.mean()), 4)}
        result["high_water"][name] = rows
    base = np.array(result["all_hours"]["persistence"]["rmse_m"])
    for name in preds:
        rmse = np.array(result["all_hours"][name]["rmse_m"])
        result["all_hours"][name]["skill_vs_persistence"] = (1 - rmse / base).round(3).tolist()
    # Does the validation margin hold on the test years? Share of test hours below forecast + q90 margin.
    lgbm_err = obs - preds["lightgbm"]
    result["margin_q90_coverage_test"] = [
        round(float((lgbm_err[:, h - 1] <= margins[0.9][h - 1]).mean()), 3) for h in REPORT
    ]
    result["alerts"] = alert_skill(frame, test, preds, obs, bundle, float(train_level.quantile(0.999)))
    if use_chronos:
        result["chronos_seconds"] = chronos_seconds
    result["seconds"] = round(time.time() - started, 1)
    (out_dir / "backtest.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def alert_skill(frame, origins, preds, obs, bundle, threshold: float) -> dict:
    """Would a warning 'the level passes the threshold in h hours' have been right?

    Threshold: the level only 0.1% of training hours exceeded. A warning is issued when
    forecast + q90 margin reaches it. Counted per (origin, lead) pair on the test years.
    """
    tide_ahead = np.stack(
        [frame["tide"].shift(-h).reindex(origins).to_numpy() for h in HORIZONS], axis=1
    )
    observed = tide_ahead + obs
    margin = np.array(bundle["margin_q90"])
    out = {"threshold_m_above_mean": round(threshold, 3), "rule": "warn when forecast + q90 validation margin >= threshold"}
    for name, p in preds.items():
        rows = {}
        for h in REPORT:
            warned = tide_ahead[:, h - 1] + p[:, h - 1] + margin[h - 1] >= threshold
            happened = observed[:, h - 1] >= threshold
            hits, misses = int((warned & happened).sum()), int((~warned & happened).sum())
            false = int((warned & ~happened).sum())
            rows[h] = {
                "events": hits + misses, "hits": hits, "misses": misses, "false_alarms": false,
                "hit_rate": round(hits / max(hits + misses, 1), 3),
                "false_alarm_ratio": round(false / max(hits + false, 1), 3),
            }  # fmt: skip
        out[name] = rows
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("city")
    parser.add_argument("--no-chronos", action="store_true")
    args = parser.parse_args()
    res = backtest(args.city, use_chronos=not args.no_chronos)
    print(json.dumps({k: res[k] for k in ("test_origins", "all_hours", "high_water", "margin_q90_coverage_test", "alerts", "seconds")}, indent=1))
