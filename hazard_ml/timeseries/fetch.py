"""Retrieve the completed test, marker and selected checkpoints without overwriting files."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
VOLUME = "momentum-seattle-timeseries-v1"


def get(remote, local, expected=None):
    local = Path(local)
    if not local.exists():
        local.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["modal", "volume", "get", VOLUME, remote, str(local)], check=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if expected and hashlib.sha256(local.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Retrieved artifact checksum mismatch: {local.name}")


def fetch(run_id, results):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", run_id):
        raise ValueError("Use a plain run identifier")
    results = Path(results)
    selection = json.loads((results / "selection.json").read_text())
    prefix = f"runs/{run_id}"
    get(prefix + "/final/metrics.json", results / "final/metrics.json")
    get(prefix + "/selection.final-started.json", results / "final/once_marker.json")
    final = json.loads((results / "final/metrics.json").read_text())
    jobs = [(f"{prefix}/final/{item['task']}.csv.gz", results / "final" / f"{item['task']}.csv.gz",
             item["predictions_sha256"]) for item in final["results"]]
    for item in selection["selected"]:
        jobs.append((f"{prefix}/trials/{item['selected_trial']}/model.txt",
                     results / "checkpoints" / f"{item['task']}.txt", item["checkpoint_sha256"]))
        jobs.append((f"{prefix}/trials/{item['selected_trial']}/validation_predictions.csv.gz",
                     results / "validation" / f"{item['task']}.csv.gz", item["validation_predictions_sha256"]))
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda job: get(*job), jobs))
    if final["selection_sha256"] != hashlib.sha256((results / "selection.json").read_bytes()).hexdigest():
        raise ValueError("Final test used another model selection")
    for item in final["results"]:
        if hashlib.sha256((results / "final" / f"{item['task']}.csv.gz").read_bytes()).hexdigest() != item["predictions_sha256"]:
            raise ValueError("Final prediction artifact checksum mismatch")
    print(f"Retrieved {len(final['results'])} complete held-out prediction sets and hash-verified checkpoints")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run_id")
    parser.add_argument("--results", type=Path, default=HERE / "results")
    args = parser.parse_args()
    fetch(args.run_id, args.results)
