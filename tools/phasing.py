"""A dated, risk-first staging of the unchanged shown plan (#i70). Own planning model."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import numpy as np

import designer

ROOT = Path(__file__).resolve().parents[1]
HAZARDS = ("flood_river", "flood_coast", "landslide", "liquefaction", "wildfire")
# Illustrative dates/capacity milestones, not a construction forecast.
MILESTONES = ((2026, 0.0), (2030, 0.0), (2036, 0.25), (2050, 0.5), (2065, 0.75), (2080, 1.0))


def stage(today, plan, shares, districts, milestones=MILESTONES):
    """Finish highest mean exposure per moving resident first; fill built receivers proportionally."""
    leave, arrive = np.maximum(today - plan, 0), np.maximum(plan - today, 0)
    total = float(leave.sum())
    if not np.isclose(total, arrive.sum(), atol=0.01, rtol=0):
        raise ValueError("Plan does not conserve residents")
    weight = sum((shares[h] / float(shares[h] @ today) for h in HAZARDS if shares[h] @ today > 0), np.zeros_like(today))
    ids = sorted(set(districts[leave > 0].tolist()))
    ranks = sorted(ids, key=lambda d: (-float((leave * weight)[districts == d].sum() / leave[districts == d].sum()), d))
    schedule, prior = [], 0.0
    for rank, d in enumerate(ranks, 1):
        count = float(leave[districts == d].sum())
        schedule.append({"district": int(d), "rank": rank, "residents_moving": count,
                         "risk_per_mover": float((leave * weight)[districts == d].sum() / count),
                         "start_moved": prior, "end_moved": prior + count})
        prior += count
    rows = []
    for year, fraction in milestones:
        remaining, moved = total * fraction, np.zeros_like(today)
        for s in schedule:
            mask = districts == s["district"]
            take = min(max(remaining, 0.0), s["residents_moving"])
            moved[mask] = leave[mask] * take / s["residents_moving"]
            remaining -= take
        population = today - moved + arrive * fraction
        if fraction == 1:
            population = plan.copy()
        assert np.isclose(population.sum(), today.sum(), atol=0.01, rtol=0)
        rows.append({"year": year, "phase": "today" if year == 2026 else "receivers built" if year == 2030 else "move",
                     "moved_cumulative": round(total * fraction, 1), "residents_city": round(float(population.sum()), 1),
                     **{h: round(float(shares[h] @ population), 1) for h in HAZARDS}})
    return rows, schedule


def main():
    cards, styles, shared, city, _ = designer.run("seattle", ROOT, ["compact_sponge"])
    card, inputs = cards[1], city["inputs"]
    source = ROOT / "data/styles/seattle-compact_sponge.geojson"
    # Refuse a rerun whose result differs from what the twin actually shows.
    generated = designer.geojson(card, styles["compact_sponge"], shared, inputs, inputs["profile"]["transform"])
    if generated != json.loads(source.read_text()):
        raise ValueError("Recomputed plan differs from saved shown plan; do not publish a different scenario")
    rows, districts = stage(inputs["today"], card["_plan"], inputs["shares"], inputs["blocks"])
    cell_rows, cell_cols = np.nonzero(inputs["inside"])
    for district in districts:
        mask = inputs["blocks"] == district["district"]
        lon, lat = inputs["profile"]["transform"] * (float(cell_cols[mask].mean()) + .5, float(cell_rows[mask].mean()) + .5)
        district["centre_lon_lat"] = [round(lon, 6), round(lat, 6)]
    with (ROOT / "results/exposure.csv").open() as source_csv:
        exposure = list(csv.DictReader(source_csv))
    for h in HAZARDS:
        row = next(r for r in exposure if r["city"] == "seattle" and r["design"] == "compact_sponge" and r["hazard"] == h)
        if abs(rows[-1][h] - float(row["residents_after"])) > 0.11:
            raise ValueError(f"Final phase disagrees with results/exposure.csv: {h}")
    folder = ROOT / "data/phasing"
    folder.mkdir(exist_ok=True)
    result = {"kind": "own planning model, unchanged compact_sponge end state", "shown_plan": str(source.relative_to(ROOT)),
              "shown_plan_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
              "rule": "Receiving capacity built by 2030, then solver districts ordered by mean sum of hazard shares divided by today's city hazard totals per moving resident; ties by district ID. Partial district at phase boundary. Arrivals proportional to final capacity.",
              "phases": rows, "districts": districts}
    (folder / "seattle.json").write_text(json.dumps(result, indent=2) + "\n")
    with (folder / "seattle.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    table = "| Year | Cumulative moved | River | Coast | Landslide | Liquefaction | Wildfire |\n|---|---:|---:|---:|---:|---:|---:|\n"
    table += "\n".join("| " + " | ".join([str(r["year"]), f"{r['moved_cumulative']:,.1f}"] + [f"{r[h]:,.1f}" for h in HAZARDS]) + " |" for r in rows)
    (folder / "seattle-table.md").write_text(table + "\n")
    print(table)
    print(f"{len(districts)} districts; first five: {[d['district'] for d in districts[:5]]}; endpoints match shown plan and exposure.csv")


if __name__ == "__main__":
    main()
