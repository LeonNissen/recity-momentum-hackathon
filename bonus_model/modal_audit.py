"""Retrieve and check the metadata of every full Modal leave-one-city-out fold."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from common import CITIES


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run_id")
    parser.add_argument("output", type=Path)
    parser.add_argument("--seeds", type=int, default=3)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", args.run_id) or args.seeds not in (3, 4, 5):
        parser.error("Invalid run ID or seed count")
    if args.output.exists():
        parser.error("Output exists; choose a new path")
    rows = []
    volume = os.environ.get("MOMENTUM_MODAL_VOLUME", "momentum-bonus-model-v1")
    with tempfile.TemporaryDirectory() as temp:
        for city in CITIES:
            for seed in range(args.seeds):
                dst = Path(temp) / f"{city}-{seed}.json"
                path = f"runs/{args.run_id}/{city}-seed{seed}/fold.json"
                subprocess.run(["modal", "volume", "get", volume, path, str(dst)],
                               check=True, stdout=subprocess.DEVNULL)
                row = json.loads(dst.read_text())
                if (row["city"], row["seed"], row["steps"], row["device"], row["gpu"], row["batch"]) != (
                    city, seed, 1500, "cuda", "Tesla T4", 24
                ) or set(row["training_cities"]) != set(CITIES) - {city} or set(row["years"]) != {
                    "2018", "2021", "2025"
                }:
                    raise ValueError(f"Unexpected fold configuration: {city} seed {seed}")
                rows.append({key: row[key] for key in ("city", "seed", "steps", "device", "gpu", "batch",
                                                        "training_cities", "seconds")})
    args.output.write_text(json.dumps(rows, indent=2) + "\n")
    print(f"Audited {len(rows)} held-out city/seed folds: 1,500 steps, seven other training cities, T4 and batch 24")


if __name__ == "__main__":
    main()
