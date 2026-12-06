"""Replay an emergency hour by hour and let the response agent act on its forecasts.

    uv run python run.py san_francisco [--events 10] [--no-chronos]

The scenario is a real storm from the held-out years (2019 onwards) of the city's gauge with
its surge (the part of the level that is not tide) multiplied by a factor, so that the peak
equals the worst-case level of the city (the still-water level that best reproduces the
toolkit's `flood_coast` zone, impact.py). The factor is an assumption: it turns a storm that
happened into the worst case the brief asks for. The tide and the timing of the storm are
real, and so are the forecasts: at every hour the agent sees only the gauge up to that hour.
Forecast and error margin are multiplied by the same factor, so a forecast error of 3 cm in
the real storm counts as 3 cm times the factor in the scenario.

Writes results/<city>/timeline.json (the largest event, every action), events.json (all
replayed events, four forecast policies compared) and timeline.png.
"""

import argparse
import json
import pickle
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import forecast
import gauge
import impact
import plan
import rules
import tide

HERE = Path(__file__).resolve().parent
BEFORE_H, AFTER_H, SPIN_UP_H = 72, 12, 12
H = len(forecast.HORIZONS)


def pick_events(frame: pd.DataFrame, count: int) -> list[pd.Timestamp]:
    """Largest surges of the test years, at least 7 days apart, with gap-free data around."""
    level = frame["residual"]["2019-01-01":]
    usable = set(forecast.usable_origins(frame, "2019-01-01", "2100-01-01", 1))
    picked: list[pd.Timestamp] = []
    for when in level.dropna().sort_values(ascending=False).index:
        if len(picked) == count:
            break
        if any(abs(when - other) < pd.Timedelta(days=7) for other in picked):
            continue
        window = pd.date_range(when - pd.Timedelta(hours=BEFORE_H), when + pd.Timedelta(hours=AFTER_H), freq="h")
        if window[0] in usable and window[-1] in usable and frame["level"].reindex(window).notna().all():
            picked.append(when)
    return picked


def amplify(tide_now: np.ndarray, residual_now: np.ndarray, worst: float) -> float:
    """The factor on the surge that makes the highest level of the window equal the worst-case level."""
    low, high = 0.0, 200.0
    for _ in range(60):
        mid = (low + high) / 2
        low, high = (mid, high) if (tide_now + mid * residual_now).max() < worst else (low, mid)
    return high


def replay(truth: np.ndarray, upper: np.ndarray, assets: list[rules.Asset]) -> dict:
    """Run the rules over one scenario. truth[i]: level at hour i; upper[i, j]: upper forecast for hour i+j+1."""
    scored = [a for a in assets if a.floods_at_m > truth[: SPIN_UP_H + 1].max()]
    done: set[str] = set()
    actions: list[rules.Action] = []
    cleared = None
    for hour in range(len(truth)):
        new = rules.decide(hour, float(truth[hour]), upper[hour], scored, done)
        actions += new
        if actions and cleared is None and hour > max(a.hour for a in actions):
            lowest = min(a.asset.floods_at_m for a in actions)
            if hour >= int(np.argmax(truth)) and rules.all_clear(float(truth[hour]), upper[hour], lowest):
                cleared = hour
    by_name = {a.asset.name: a for a in actions}
    rows = []
    for asset in scored:
        above = np.nonzero(truth >= asset.floods_at_m)[0]
        crossing = int(above[0]) if len(above) else None
        action = by_name.get(asset.name)
        rows.append(
            {
                "asset": asset, "action": action, "crossing_hour": crossing,
                "outcome": rules.outcome(action.hour if action else None, crossing, asset.lead_h),
                "lead_h": (crossing - action.hour) if action and crossing is not None else None,
            }
        )  # fmt: skip
    return {"rows": rows, "actions": actions, "all_clear_hour": cleared, "already_wet": len(assets) - len(scored)}


def tally(rows: list[dict]) -> dict:
    out = {}
    for kind in ("zone", "substation", "roads"):
        mine = [r for r in rows if r["asset"].kind == kind]
        counts = {}
        for r in mine:
            counts[r["outcome"]] = counts.get(r["outcome"], 0) + 1
        out[kind] = counts
    zones = [r for r in rows if r["asset"].kind == "zone"]
    out["residents"] = {}
    for r in zones:
        key = r["outcome"]
        out["residents"][key] = out["residents"].get(key, 0) + r["asset"].facts["residents"]
    leads = [r["lead_h"] for r in zones if r["lead_h"] is not None]
    out["zone_lead_h_mean"] = round(float(np.mean(leads)), 1) if leads else None
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("city")
    parser.add_argument("--events", type=int, default=10)
    parser.add_argument("--no-chronos", action="store_true")
    parser.add_argument("--level", type=float, help="worst-case level in m, for a city without a toolkit flood_coast zone")
    args = parser.parse_args()
    out_dir = HERE / "results" / args.city
    model_file = out_dir / "model.pkl"
    if not model_file.exists():
        raise SystemExit(f"{model_file} is missing: run `uv run python forecast.py {args.city}` first")
    with open(model_file, "rb") as handle:
        bundle = pickle.load(handle)
    backtest = json.loads((out_dir / "backtest.json").read_text())
    frame = tide.decompose(gauge.load(args.city))
    hit = impact.build(args.city)
    worst = args.level if args.level is not None else hit["worst_case_level_m"]
    if worst is None:
        raise SystemExit(f"{args.city}: the toolkit grid has no flood_coast zone; pass --level")
    standing = plan.build(hit, worst)
    assets = standing["assets"]
    margin = np.array(bundle["margin_q90"])

    def window(peak_time):
        return pd.date_range(peak_time - pd.Timedelta(hours=BEFORE_H), peak_time + pd.Timedelta(hours=AFTER_H), freq="h")

    peaks = pick_events(frame, args.events)
    chronos = None
    if peaks and not args.no_chronos:
        chronos = forecast.predict_chronos(frame, pd.DatetimeIndex(np.concatenate([window(p) for p in peaks])))
    events, detail = [], None
    for number, peak_time in enumerate(peaks):
        hours = window(peak_time)
        tide_now = frame["tide"].reindex(hours).to_numpy()
        residual_now = frame["residual"].reindex(hours).to_numpy()
        observed = tide_now + residual_now
        factor = amplify(tide_now, residual_now, worst)
        truth = tide_now + factor * residual_now
        tide_ahead = np.stack([frame["tide"].shift(-h).reindex(hours).to_numpy() for h in forecast.HORIZONS], axis=1)
        ours = forecast.predict_lightgbm(bundle, frame, hours)
        median = {
            "lightgbm": ours,
            "lightgbm_q99": ours,  # the same forecast with the wider margin: fewer late orders, more false alarms
            "tide_table": np.zeros((len(hours), H)),
            "persistence": np.repeat(residual_now[:, None], H, axis=1),
            "perfect": forecast.truth(frame, hours),
        }
        if chronos is not None:
            median["chronos_bolt_small"] = chronos[number * len(hours) : (number + 1) * len(hours)]
        add = {"lightgbm": margin, "lightgbm_q99": np.array(bundle["margin_q99"]), "persistence": margin, "chronos_bolt_small": margin, "tide_table": 0.0, "perfect": 0.0}
        upper = {name: tide_ahead + factor * (m + add[name]) for name, m in median.items()}
        runs = {name: replay(truth, u, assets) for name, u in upper.items()}
        events.append(
            {
                "peak_time_utc": str(peak_time), "observed_peak_m": round(float(observed.max()), 3),
                "observed_surge_peak_m": round(float(residual_now[BEFORE_H]), 3), "surge_factor": round(factor, 2),
                "assets_already_wet_at_start": runs["lightgbm"]["already_wet"],
                "policies": {name: tally(run["rows"]) for name, run in runs.items()},
            }
        )  # fmt: skip
        if number == 0:
            detail = {"hours": hours, "truth": truth, "upper": upper, "median": median, "tide_ahead": tide_ahead,
                      "factor": factor, "run": runs["lightgbm"], "observed": observed}  # fmt: skip

    if detail is None:
        raise SystemExit("no usable event in the test years")
    totals = {}
    for event in events:
        for name, t in event["policies"].items():
            for key, value in t["residents"].items():
                totals.setdefault(name, {}).setdefault(key, 0)
                totals[name][key] += value
    summary = {
        "city": args.city, "events": len(events), "worst_case_level_m": worst,
        "what": "residents of evacuation zones by outcome of their order, summed over the replayed events",
        "residents_by_policy": totals, "per_event": events,
    }  # fmt: skip
    (out_dir / "events.json").write_text(json.dumps(summary, indent=2) + "\n")

    # The largest event in full.
    run, hours, truth = detail["run"], detail["hours"], detail["truth"]
    upper, med = detail["upper"]["lightgbm"], detail["factor"] * detail["median"]["lightgbm"] + detail["tide_ahead"]
    row_of = {r["asset"].name: r for r in run["rows"]}
    actions = []
    for act in run["actions"]:
        row = row_of[act.asset.name]
        verb = {"zone": "order evacuation and open its shelters", "roads": "close roads", "substation": "de-energise substation, island its microgrids"}[act.asset.kind]
        actions.append(
            {
                "hour": act.hour, "time_utc": str(hours[act.hour]), "action": verb, "target": act.asset.name,
                "kind": act.asset.kind, "floods_at_m": act.asset.floods_at_m, "needs_lead_h": round(act.asset.lead_h, 2),
                "trigger": act.reason, "forecast_water_in_h": act.expected_in_h, "upper_forecast_m": round(act.upper_m, 3),
                "water_arrived_hour": row["crossing_hour"], "lead_achieved_h": row["lead_h"], "outcome": row["outcome"],
                "facts": act.asset.facts,
            }
        )  # fmt: skip
    if run["all_clear_hour"] is not None:
        actions.append({"hour": run["all_clear_hour"], "time_utc": str(hours[run["all_clear_hour"]]), "action": "all clear", "kind": "all_clear", "target": "city"})
    busts = [int(i) for i in range(1, len(truth)) if truth[i] > upper[i - 1, 0]]
    open_cases = []
    for asset in assets:
        for shelter in asset.facts.get("shelters", []):
            if shelter["over_capacity"]:
                open_cases.append({"case": "shelter over capacity", "target": f"{shelter['name']} of {asset.name}", "facts": shelter, "rule_default": "open it anyway and report the overflow"})
        if asset.kind == "zone" and asset.facts["residents_without_route"] > 0:
            open_cases.append({"case": "residents without a walking route on the mapped roads", "target": asset.name, "residents": asset.facts["residents_without_route"], "rule_default": "order the zone anyway; flag for transport"})
    if busts:
        open_cases.append({"case": "observed level above the upper forecast made one hour before", "hours": busts, "rule_default": "none: the rules act on the observed level the same hour"})
    if "chronos_bolt_small" in detail["median"]:
        gap = detail["factor"] * np.abs(detail["median"]["chronos_bolt_small"][:, 5] - detail["median"]["lightgbm"][:, 5])
        split = [int(i) for i in np.nonzero(gap > 2 * detail["factor"] * margin[5])[0]]
        if split:
            open_cases.append({"case": "the two forecast models disagree at 6 hours by more than twice the q90 margin", "hours": split, "max_gap_m": round(float(gap.max()), 3), "rule_default": "follow LightGBM (the better backtest)"})

    timeline = {
        "city": args.city,
        "scenario": {
            "kind": "storm-surge flood, a real storm with its surge amplified to the city's worst case",
            "storm_peak_utc": events[0]["peak_time_utc"], "observed_peak_m_above_mean": events[0]["observed_peak_m"],
            "observed_surge_peak_m": events[0]["observed_surge_peak_m"], "surge_factor": events[0]["surge_factor"],
            "worst_case_level_m": worst,
            "start_utc": str(hours[0]), "hours": len(hours), "spin_up_hours": SPIN_UP_H,
        },  # fmt: skip
        "sources": {
            "toolkit, with receipts": {"call_ids": hit["receipts"], "grid_file": hit["grid_file"], "cell_m": hit["cell_m"],
                                       "what": "elevation, population, flood_coast, water_occurrence, roads, buildings, substations"},
            "gauge, own data": backtest["gauge"],
            "forecast, own model": {
                "model": "LightGBM, one model per lead hour, on the gauge's own past", "trained_on": backtest["split"],
                "lead_hours": backtest["lead_hours"], "mae_m_test": backtest["all_hours"]["lightgbm"]["mae_m"],
                "q90_margin_m_validation": backtest["margin_validation_m"]["0.9"],
                "q90_coverage_test": backtest["margin_q90_coverage_test"],
            },  # fmt: skip
            "assumptions": {
                **standing["assumptions"], "slack_h": rules.SLACK_H,
                "flood_model": "bathtub on the toolkit elevation: no flow, no defences, no drainage",
                "worst_case_level": f"{worst} m reproduces the toolkit flood_coast zone best (overlap {hit['worst_case_match_iou']})" if args.level is None else "given by hand",
                "surge_factor": "the surge of a real storm is multiplied so the peak equals the worst-case level; forecast and margin are multiplied alike",
                "datum": "gauge level above its mean of the year before is taken as height above the elevation model's zero",
            },  # fmt: skip
        },
        "plan": {
            "candidate_shelters": standing["candidate_shelters"], "road_nodes": standing["road_nodes"],
            "assets": {kind: sum(a.kind == kind for a in assets) for kind in ("zone", "substation", "roads")},
            "shelters": sum(len(a.facts["shelters"]) for a in assets if a.kind == "zone"),
            "already_wet_at_start": run["already_wet"],
        },  # fmt: skip
        "series": [
            {
                "hour": i, "time_utc": str(hours[i]), "level_m": round(float(truth[i]), 3),
                "forecast_m": [round(float(v), 3) for v in med[i]], "upper_m": [round(float(v), 3) for v in upper[i]],
                "residents_under_water": hit["curve"][int(np.clip(np.floor(truth[i] * 10 + 1e-6), 0, len(hit["curve"]) - 1))]["residents"] if truth[i] >= 0 else 0,
            }
            for i in range(len(hours))
        ],  # fmt: skip
        "actions": actions,
        "outcome": tally(run["rows"]),
        "open_cases_for_the_agent": open_cases,
        "facts_for_the_agent": {
            "q90_margin_m_scaled": [round(float(v), 3) for v in detail["factor"] * margin],
            "q99_margin_m_scaled": [round(float(v), 3) for v in detail["factor"] * np.array(bundle["margin_q99"])],
            "hours_checked": len(truth) - 1,
            "mae_m_test": {name: backtest["all_hours"][name]["mae_m"] for name in ("lightgbm", "chronos_bolt_small") if name in backtest["all_hours"]},
        },
    }
    (out_dir / "timeline.json").write_text(json.dumps(timeline, indent=1, ensure_ascii=False) + "\n")

    fig, ax = plt.subplots(figsize=(11, 5.5))
    x = np.arange(len(hours))
    ax.plot(x, truth, color="#1f4e79", lw=2, label="water level (real storm, surge amplified)")
    for i in range(0, len(hours) - 1, 6):
        ax.plot(np.arange(i + 1, i + 1 + H), upper[i], color="#c0504d", lw=0.7, alpha=0.5, label="upper forecast, every 6 h" if i == 0 else None)
    colours = {"zone": "#d62728", "substation": "#ff7f0e", "roads": "#7f7f7f", "all_clear": "#1f77b4"}
    seen = set()
    for act in actions:
        kind = act["kind"]
        y = act.get("floods_at_m", truth[act["hour"]])
        ax.scatter(act["hour"], y, color=colours[kind], s=28 if kind != "roads" else 8, zorder=3, label=act["action"] if kind not in seen else None)
        seen.add(kind)
    ax.axhline(worst, color="k", ls=":", lw=0.8)
    ax.set_xlabel(f"hours from {hours[0]:%Y-%m-%d %H:%M} UTC")
    ax.set_ylabel("level above mean sea level, m")
    ax.set_title(f"{args.city}: actions placed at the hour they are ordered and the level they protect against")
    ax.legend(fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(out_dir / "timeline.png", dpi=110)

    print(json.dumps({"scenario": timeline["scenario"], "plan": timeline["plan"], "outcome": timeline["outcome"],
                      "open_cases": [c["case"] for c in open_cases], "residents_by_policy": totals}, indent=1))  # fmt: skip


if __name__ == "__main__":
    main()
