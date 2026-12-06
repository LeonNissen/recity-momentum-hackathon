"""Compact the City of Seattle SDOT Trees CSV into the offline viewer's location inventory."""

import argparse
import csv
from pathlib import Path

import numpy as np


def prepare(source, output):
    locations, diameters, genera = [], [], []
    with source.open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            genus = row["GENUS"].strip()
            if row["CURRENT_STATUS"] != "INSVC" or not genus or genus.lower() in {"unknown", "planting", "stump"}:
                continue
            if not row["SHAPE_LNG"] or not row["SHAPE_LAT"]:
                continue
            locations.append([float(row["SHAPE_LNG"]), float(row["SHAPE_LAT"])])
            diameters.append(float(row["DIAM"] or 0))
            genera.append(genus)
    names, indices = np.unique(genera, return_inverse=True)
    np.savez_compressed(
        output,
        lonlat=np.round(np.array(locations) * 1e6).astype("i4"),
        diameter=np.asarray(diameters, dtype="f4"),
        genus=indices.astype("u2"),
        names=names,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    prepare(args.csv, args.out)
