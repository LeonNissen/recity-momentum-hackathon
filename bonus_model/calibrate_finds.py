"""Retrospective WorldCover calibration for the fixed Seattle shortlist (#i88).

Run with uv run python bonus_model/calibrate_finds.py. The screen defines the
population before splitting. This diagnostic never selects the judging list.
"""

import json
import random
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "data/bonus/seattle-finds-check.json"
OUTPUT = ROOT / "bonus_model/results/seattle/calibration.json"
SEED = 88
CALIBRATION_SIZE = 40


def disagrees(row):
    return row["worldcover_same_class_share"] < 0.5


def cutoff(calibration):
    # 90% split conformal. A wrong label scores the prediction confidence,
    # a matching label scores zero. A tie leaves both possibilities open.
    scores = sorted(r["confidence"] if disagrees(r) else 0 for r in calibration)
    rank = (9 * (len(scores) + 1) + 9) // 10
    return scores[rank - 1] if rank <= len(scores) else 1.0


def upper_errors(total, sampled, observed):
    """One-sided 95% upper count for sampling without replacement.

    Invert the lower hypergeometric tail. Bounding *all* errors also bounds
    errors in any retained subset, even after choosing a confidence cutoff.
    """
    for errors in range(total, observed - 1, -1):
        ways = sum(comb(errors, k) * comb(total - errors, sampled - k)
                   for k in range(observed + 1))
        if 20 * ways >= comb(total, sampled):
            return errors
    raise ValueError("Impossible sample counts")


def evaluate(rows):
    pool = sorted((r for r in rows if r["verdict"] == "kept"), key=lambda r: r["id"])
    if len(pool) <= CALIBRATION_SIZE:
        raise ValueError("Need a held-out block after calibration")
    calibration = random.Random(SEED).sample(pool, CALIBRATION_SIZE)
    ids = {r["id"] for r in calibration}
    threshold = cutoff(calibration)
    observed = sum(map(disagrees, calibration))
    upper = upper_errors(len(pool), len(calibration), observed)
    retained = [r for r in pool if r["confidence"] > threshold]
    test = [r for r in retained if r["id"] not in ids]
    decisions = []
    for row in rows:
        eligible = row["verdict"] == "kept"
        split = "calibration" if row["id"] in ids else "held_out"
        decisions.append({"id": row["id"], "split": split if eligible else "screened_out",
                          "status": "supported" if eligible and row["confidence"] > threshold else "inconclusive",
                          "worldcover_agrees": not disagrees(row)})
    return {"reference": "stored WorldCover same-class share >= 0.50",
            "seed": SEED, "population": len(pool), "calibration": len(calibration),
            "calibration_disagreements": observed, "conformal_level": 0.90,
            "confidence_strictly_above": threshold, "held_out_supported": len(test),
            "held_out_supported_disagreements": sum(map(disagrees, test)),
            "supported": len(retained), "supported_disagreements": sum(map(disagrees, retained)),
            "upper_population_errors_95": upper,
            "certifies_at_most_10_percent_on_supported": bool(retained) and 10 * upper <= len(retained),
            "decisions": decisions}


if __name__ == "__main__":
    result = evaluate(json.loads(AUDIT.read_text())["finds"])
    OUTPUT.write_text(json.dumps(result, indent=1) + "\n")
    print({k: v for k, v in result.items() if k != "decisions"})
