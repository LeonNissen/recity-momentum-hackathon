"""Score one returned outside review CSV, separately from the frozen AI review (#i135).

uv run python bonus_model/score_human_review.py path/to/returned.csv --write
Only the stdlib is required. Blank templates are rejected, never counted as human reviews.
"""

import argparse
import csv
from datetime import date
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "docs/bonus-review/manifest.json"
DESTINATION = ROOT / "bonus_model/results/seattle"
FIELDS = {"pack_id", "reviewer", "date", "outside_team", "find_id", "verdict", "note"}


def score(rows, manifest):
    expected = set(manifest["population"])
    if len(expected) != len(manifest["population"]) or not set(manifest["draw"]) <= expected:
        raise ValueError("Invalid pack manifest")
    if len(rows) != len(expected) or {r.get("find_id") for r in rows} != expected:
        raise ValueError("Keep every row exactly once; unknown, missing or duplicate find ID")
    identities = set()
    counts = {g: dict.fromkeys(("pass", "fail", "unsure", "missing"), 0) for g in ("random_ten", "all")}
    verdicts = []
    for row in rows:
        if set(row) != FIELDS or any(v is None for v in row.values()):
            raise ValueError("Unexpected CSV columns or malformed row")
        if row["pack_id"] != manifest["pack_id"]:
            raise ValueError("Wrong pack_id; do not mix versions or 69/65-find populations")
        verdict = row["verdict"].strip().lower()
        if verdict not in ("", "pass", "fail", "unsure"):
            raise ValueError("Verdict must be pass, fail, unsure or blank")
        identity = tuple(row[k].strip() for k in ("reviewer", "date", "outside_team"))
        if any(identity):
            identities.add(identity)
        if verdict:
            if not all(identity) or identity[2].lower() != "yes":
                raise ValueError("Every answered row requires reviewer, date and outside_team=yes")
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", identity[1]):
                raise ValueError("Date must be YYYY-MM-DD")
            date.fromisoformat(identity[1])
            if verdict in ("fail", "unsure") and not row["note"].strip():
                raise ValueError("Explain every fail/unsure in the note column")
        outcome = verdict or "missing"
        groups = ["all"] + (["random_ten"] if row["find_id"] in manifest["draw"] else [])
        for group in groups:
            counts[group][outcome] += 1
        verdicts.append({"find_id": row["find_id"], "verdict": outcome, "note": row["note"]})
    if counts["all"]["missing"] == len(expected):
        raise ValueError("No human verdicts: a blank template is not a review")
    if len(identities) != 1:
        raise ValueError("Use one reviewer identity and review date per file")
    reviewer, reviewed, outside = identities.pop()
    return {"protocol": manifest["protocol"], "pack_id": manifest["pack_id"],
            "reviewer_type": "human (self-attested outside team; identity not authenticated by script)",
            "reviewer": reviewer, "date": reviewed, "outside_team": outside,
            "seed": manifest["seed"], "draw": manifest["draw"], "counts": counts,
            "random_ten_complete": counts["random_ten"]["missing"] == 0,
            "interpretation": "Pass/fail includes visible class and supplied-zone overlap; unsure and missing are not passes. Not a judge score or independent hazard validation.",
            "verdicts": verdicts}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("csv", type=Path)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--write", action="store_true", help="archive CSV and result next to AI review, without overwriting")
    args = parser.parse_args()
    raw = args.csv.read_bytes()
    with args.csv.open(newline="", encoding="utf-8-sig") as file:
        rows = list(csv.DictReader(file))
    result = score(rows, json.loads(args.manifest.read_text()))
    result["csv_sha256"] = hashlib.sha256(raw).hexdigest()
    result["manifest_sha256"] = hashlib.sha256(args.manifest.read_bytes()).hexdigest()
    if args.write:
        stem = f"human-review-{result['date']}-{result['csv_sha256'][:12]}"
        # Exclusive creation preserves original returns and prevents replacing the AI file.
        output = DESTINATION / (stem + ".json")
        archive = DESTINATION / (stem + ".csv")
        if output.exists() or archive.exists():
            raise ValueError("Already archived; inspect existing result instead of overwriting")
        with archive.open("xb") as file:
            file.write(raw)
        output.write_text(json.dumps(result, indent=2) + "\n")
        print(f"Archived {archive.relative_to(ROOT)} and {output.relative_to(ROOT)}")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
