"""Read-only judge sample replay (#i216); never calls the toolkit or writes receipts.

Run with `uv run --with networkx python tools/receipt_replay.py`.
The uniformly sampled pool is every receipt-backed value in results/numbers.json.
Own computations run again from the committed inputs, except the explicitly
labelled building-use aggregate, which is recounted from its hashed ledger.
"""

from __future__ import annotations

import csv
import gzip
import json
import math
import statistics
import sys
from collections import Counter
from pathlib import Path

import audit
import calllog

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/audit/receipts-20261206"
SEED = 202612061045


def recalculate(root: Path) -> tuple[dict, dict]:
    """Return key -> value and key -> exact read-only reproduction route."""
    import buildings_after
    import designer
    import energy
    import exposure
    import landcarbon
    import landcarbon_commitments
    import protect
    import rationale
    import rehousing
    import siting
    import smart_capacity
    import stress

    values, commands = {}, {}

    def add(numbers, command):
        for key, value, _ in numbers:
            values[key] = json.loads(value)
            commands[key] = command

    print("replay: designer and rationale", flush=True)
    cards, styles, shared, city, _ = designer.run("seattle", root, ["compact_sponge"])
    card, inputs, style = cards[1], city["inputs"], styles["compact_sponge"]
    add(designer.own_numbers("seattle", card), "uv run python tools/designer.py --city seattle --styles compact_sponge")
    wild = protect.wild_share(inputs, root)
    plan_result = rehousing.evaluate(inputs, style["cap"], rules="v2", **designer.plan_settings(style, shared, inputs))
    items = rationale.decisions(
        "seattle", "compact_sponge", card, cards[0], style, shared, plan_result,
        rationale.counterfactuals(inputs, style, shared), inputs,
        protect.measure(inputs, inputs["today"], wild), protect.measure(inputs, card["_plan"], wild),
        stress.check(inputs["today"], card["_plan"], stress.tier_shares(city["bands"], inputs["inside"])),
    )
    add(rationale.own_numbers(items), "uv run python tools/rationale.py --city seattle --styles compact_sponge")
    print("replay: energy", flush=True)
    _, numbers, _ = energy.receipts(energy.run_city("seattle", root, energy.load_constants()))
    add(numbers, "uv run python tools/energy.py --city seattle")
    print("replay: exposure and retained buildings", flush=True)
    result = exposure.run(exposure.load("seattle", root))
    add(exposure.own_numbers("seattle", None, result), "uv run python tools/exposure.py --city seattle")
    add(buildings_after.own_numbers(buildings_after.run("seattle", "compact_sponge", root)),
        "uv run python tools/buildings_after.py --city seattle --style compact_sponge")
    print("replay: land/carbon", flush=True)
    land, _ = landcarbon.run("seattle", root, ["compact_sponge"])
    add(landcarbon.own_numbers("seattle", "compact_sponge", land["compact_sponge"]),
        "uv run python tools/landcarbon.py --city seattle --styles compact_sponge")
    summary, _, _ = landcarbon_commitments.run(root, "seattle", "compact_sponge")
    add(landcarbon_commitments.own_numbers(summary),
        "uv run python tools/landcarbon_commitments.py --city seattle --style compact_sponge")
    print("replay: siting and smart capacity", flush=True)
    add(siting.own_numbers(siting.run("seattle", root, "compact_sponge")),
        "uv run python tools/siting.py --city seattle --style compact_sponge")
    smart, _ = smart_capacity.run(root)
    for group in ("shelters", "transport"):
        for key, value in smart[group].items():
            receipt = f"{smart_capacity.PREFIX}.{group}.{key}"
            values[receipt] = value
            commands[receipt] = "uv run python tools/smart_capacity.py"

    print("replay: count proposed uses from hashed footprint ledger", flush=True)
    with (root / "data/building-uses/seattle-compact_sponge.csv").open() as stream:
        counts = Counter(row["planning_use_class"] for row in csv.DictReader(stream))
    for name, count in counts.items():
        key = f"seattle.building_uses.compact_sponge.{name}.unique_footprints"
        values[key] = count
        commands[key] = "uv run --with networkx python tools/receipt_replay.py (Counter of planning_use_class in receipt-hashed data/building-uses/seattle-compact_sponge.csv; aggregate replay, not full ledger regeneration)"

    print("replay: microgrid outage state from toolkit network/population", flush=True)
    sys.path.insert(0, str(root / "tools/hazards"))
    import grid_design
    import hazcommon
    import numpy as np
    from grid_outage import dark_substations, study

    s = study(hazcommon.city_config("seattle"))
    singles = {(i,): set(dark_substations(s.graph, s.sources, len(s.names), (i,))) for i in range(len(s.names))}
    loss, _ = grid_design.worst(singles, set(), s.served)
    chosen = set(int(i) for i in np.flatnonzero(s.served / s.total >= grid_design.MICROGRID_MIN_SHARE))
    state = grid_design.states(singles[loss], chosen, s.served)
    for measure in ("residents_dark", "residents_on_critical_supply_only"):
        key = f"seattle.sim.grid_design.n1_today.design.{measure}"
        values[key] = state[measure]
        commands[key] = "uv run --with networkx python tools/receipt_replay.py (grid_outage.study -> all N-1 graph outages -> grid_design.worst/states; no battery solve/output writes)"
    return values, commands


def run(root: Path = ROOT) -> dict:
    files = [Path("results/numbers.json")]
    drawn = audit.draw(root, 25, SEED, "all", "seattle", [str(f) for f in files], "20261206T184205Z")
    records = calllog.load_records(root)
    by_id = {r["id"]: r for r in records}
    index = calllog.number_index(records)
    values, commands = recalculate(root)
    rows = []
    for item in drawn["items"]:
        row = dict(item)
        row["source_integrity"] = audit.own_verdict(item) if item["kind"] == "own" else None
        if item["kind"] == "toolkit":
            record = by_id[item["record"]]
            actual = calllog.resolve_pointer(record["response"], item["pointer"])
            row.update(actual=actual, command=f"Read response{item['pointer']} in data/calls/{record['id']}.json", replay="stored toolkit response; no new server call")
        else:
            row.update(actual=values.get(item["key"]), command=commands.get(item["key"]), replay="own computation rerun")
            if ".building_uses." in item["key"]:
                row["replay"] = "aggregate recounted from receipt-hashed per-footprint ledger"
        row["matches"] = (calllog.same_value(row["actual"], item["shown"]["value"])
                          and calllog.same_value(row["actual"], item["logged_value"])
                          and (row["source_integrity"] is None or row["source_integrity"][0] == "traced"))
        rows.append(row)
    shown = audit.shown_numbers(root, files)
    recomputed_shown = [k for k in shown if k in values]
    mismatches = [{"key": k, "shown": shown[k]["value"], "actual": values[k], "logged": index[k]["value"]}
                  for k in recomputed_shown if not calllog.same_value(values[k], shown[k]["value"]) or not calllog.same_value(values[k], index[k]["value"])]
    own_records = [r for r in records if r.get("kind") == "own"]
    toolkit = [r for r in records if r.get("kind") == "toolkit"]
    return {
        "seed": SEED, "sample_size": len(rows), "pool_size": drawn["pool_size"],
        "sample_matches": sum(r["matches"] for r in rows), "sample_misses": [r for r in rows if not r["matches"]],
        "broader_replay": {"rederived_keys": len(values), "shown_keys_rederived": len(recomputed_shown), "mismatches": mismatches,
                           "own_shown_not_rederived": sorted(k for k in shown if index[k]["kind"] == "own" and k not in values)},
        "storage": {"records": len(records), "own": len(own_records), "toolkit": len(toolkit),
                    "tool_counts": dict(Counter(r["tool"] for r in records)),
                    "finished_toolkit_without_call_id": [r["id"] for r in toolkit if r.get("status") == "finished" and not r.get("call_id")],
                    "unfinished_toolkit": [r["id"] for r in toolkit if r.get("status") != "finished"],
                    "own_without_call_id": sum(not r.get("call_id") for r in own_records)},
        "limits": ["No toolkit call was repeated externally; toolkit values were independently resolved from stored responses",
                   "One sample is an aggregate recounted from a hashed ledger, not a full footprint-ledger regeneration",
                   "Existing tools/audit.py own_verdict only traces hashes and a stated step; it does not re-execute calculations",
                   "Broader replay covers supported own keys shown by results/numbers.json, not every prose/twin/forecast number",
                   "Receipt agreement proves reproducibility, not correctness of physical assumptions or organiser acceptance"],
        "items": rows,
    }


def forecast_gaps(root: Path) -> dict:
    """Check cited forecast values while keeping missing own receipts explicit."""
    folder = root / "hazard_ml/timeseries_scale/results/final/water"
    metrics = json.loads((folder / "metrics.json").read_text())
    rows = []
    expected = {"chronos2_finetuned": [1.881, 2.866, 4.496], "lightgbm_refit": [2.040, 3.965, 4.746]}
    for model, shown in expected.items():
        path = folder / f"{model}-water.csv.gz"
        with gzip.open(path, "rt") as stream:
            predictions = list(csv.DictReader(stream))
        for horizon, display in zip((1, 6, 24), shown):
            actual = statistics.fmean(abs(float(r[f"prediction_h{horizon}"]) - float(r[f"actual_h{horizon}"])) for r in predictions)
            stored = metrics["models"][model]["horizons"][str(horizon)]["mae"]
            rows.append({"claim": f"{model} MAE h{horizon}", "pitch_cm": display, "rederived_cm": actual * 100,
                         "stored_m": stored, "samples": len(predictions), "matches": round(actual * 100, 3) == display and math.isclose(actual, stored, rel_tol=1e-6),
                         "sources": [str(path.relative_to(root)), str((folder / "metrics.json").relative_to(root))]})
    records = [r for r in calllog.load_records(root) if r.get("kind") == "own"]
    matching = [r["id"] for r in records if any(term in json.dumps(r).lower() for term in ("chronos", "extreme_water", "timeseries_scale"))]
    return {"MAE_replay": rows, "relevant_own_receipts": matching,
            "gap": "The pitch's Seattle forecast/Chronos/warning experiment values have committed source reports and this MAE replay, but no own call-log receipt naming those experiments or hashing their files",
            "missing_receipt_groups": [
                "6 main water MAEs and 2,424 origins/horizon: hazard_ml/timeseries_scale/results/final/water/metrics.json and saved predictions",
                "119,477,664 and 1,507,479,406 parameter counts; 4 fine-tunes x 1,000 steps: preflight.json, aux_preflight.json, trials/*/validation.json",
                "26,208 origins, 8/9 and 5/9 warnings, false-positive pairs, false/alert episodes, warning-hours and 24h/moderate/major counts: hazard_ml/extreme_water/results/review/data.json",
                "7/9 follow-up and its false-positive/warning-hour counts: hazard_ml/extreme_water/iteration_results/replay.json",
                "2.078 m threshold and temporal split/grouping constants: hazard_ml/extreme_water/analysis_protocol.json and review/data.json"],
            "reproduction": "uv run --with networkx python tools/receipt_replay.py (forecast_gaps recomputes MAEs from prediction CSVs; no training or cloud call)",
            "limits": "Only six MAEs independently rederived here; warning reports/protocols are sourced but not re-executed by this supplement. No missing receipt was invented."}


def markdown(report: dict) -> str:
    lines = ["# Independent stored-receipt replay, 6 December 2026", "",
             f"Seed {report['seed']}; uniform sample {report['sample_size']} of {report['pool_size']} README/results keys. "
             f"{report['sample_matches']} match, {len(report['sample_misses'])} misses", "",
             "| # | Key | Kind | Shown / rederived | Receipt | Reproduction |", "|---|---|---|---|---|---|"]
    for n, row in enumerate(report["items"], 1):
        receipt = row.get("call_id") or row["record"]
        lines.append(f"| {n} | `{row['key']}` | {row['kind']} | {row['shown']['value']} / {row['actual']} | `{receipt}` | {row['command']} |")
    broad = report["broader_replay"]
    lines += ["", f"Broader replay: {broad['rederived_keys']} own keys rederived, including {broad['shown_keys_rederived']} of the displayed README/results keys; {len(broad['mismatches'])} mismatches", "", "## Every miss", "", json.dumps(report["sample_misses"] + broad["mismatches"], indent=2), "", "## Limits", ""]
    lines += [f"- {limit}" for limit in report["limits"]]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    report = run()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "sample.json").write_text(json.dumps(report, indent=2) + "\n")
    (OUT / "sample.md").write_text(markdown(report))
    forecasts = forecast_gaps(ROOT)
    (OUT / "forecast-gaps.json").write_text(json.dumps(forecasts, indent=2) + "\n")
    print(json.dumps({k: v for k, v in report.items() if k not in {"items", "storage"}}, indent=2))
    raise SystemExit(bool(report["sample_misses"] or report["broader_replay"]["mismatches"]
                          or any(not row["matches"] for row in forecasts["MAE_replay"])))
