"""Prepare anonymous Seattle boxes or score one locked reviewer file (#i42)."""

import argparse
import hashlib
import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent / "results/seattle"
PACKET = HERE / "blind-review.geojson"


def cases():
    features = json.loads((HERE / "finds.geojson").read_text())["features"]
    random.Random(42).shuffle(features)
    for feature in features:
        geometry = feature["geometry"]
        # Bind each anonymous ID to the box, even if a GIS reorders the rows.
        case = hashlib.sha256(json.dumps(geometry["coordinates"]).encode()).hexdigest()[:12]
        yield case, geometry, feature["properties"]


def packet():
    return {"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": geometry,
         "properties": {"case": case, "target_date": find["scene_date"], "label": "",
                        "image_source": "", "image_date": "", "notes": ""}}
        for case, geometry, find in cases()]}


def score(review):
    expected = {case: find for case, _, find in cases()}
    seen = set()
    counts = {}
    for feature in review["features"]:
        row = feature["properties"]
        case = row["case"]
        if case in seen or case not in expected:
            raise ValueError(f"Duplicate or unknown case {case}")
        seen.add(case)
        find = expected[case]
        label = (row["label"] or "").strip().lower()
        if label not in ("", "uncertain", "built", "green", "other"):
            raise ValueError(f"Unknown label for {case}")
        outcome = label or "missing"
        if label in ("built", "green", "other"):
            if not all(str(row.get(key) or "").strip() for key in ("image_source", "image_date")):
                raise ValueError(f"Missing imagery source or acquisition date for {case}")
            outcome = "agree" if label == find["class"] else "disagree"
        groups = ["all", find["class"]]
        for hazard in find["hazards"]:
            groups.extend([hazard, f"{find['class']}/{hazard}"])
        for group in groups:
            tally = counts.setdefault(group, dict.fromkeys(("agree", "disagree", "uncertain", "missing"), 0))
            tally[outcome] += 1
    if seen != expected.keys():
        raise ValueError("Keep every case, leaving unreviewed labels blank")
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--write", action="store_true", help="regenerate the blank packet")
    action.add_argument("--score", type=Path, help="one completed copy of the packet")
    args = parser.parse_args()
    if args.write:
        PACKET.write_text(json.dumps(packet(), indent=1) + "\n")
    else:
        print(json.dumps(score(json.loads(args.score.read_text())), indent=2))
