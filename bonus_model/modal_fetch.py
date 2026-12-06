"""Download one isolated Modal seed without overwriting any local prediction."""

import argparse
import os
from pathlib import Path
import re
import subprocess

from common import CITIES, YEARS


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run_id")
    parser.add_argument("seed", type=int)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", args.run_id) or args.seed < 0:
        parser.error("Invalid run ID or seed")
    if args.destination.exists():
        parser.error("Destination already exists; choose a new isolated directory")
    args.destination.mkdir(parents=True)
    (args.destination / "pred").mkdir()
    root = f"runs/{args.run_id}/seed{args.seed}"
    volume = os.environ.get("MOMENTUM_MODAL_VOLUME", "momentum-bonus-model-v1")
    subprocess.run(["modal", "volume", "get", volume, f"{root}/metrics.json",
                    str(args.destination / "metrics.json")], check=True)
    cities = ["hamburg"] if args.smoke else CITIES
    years = ["2021"] if args.smoke else YEARS
    for city in cities:
        for year in years:
            name = f"{city}_{year}.tif"
            subprocess.run(["modal", "volume", "get", volume, f"{root}/pred/{name}",
                            str(args.destination / "pred" / name)], check=True)
    print(f"Downloaded {len(cities) * len(years)} prediction rasters and metrics to {args.destination}")


if __name__ == "__main__":
    main()
