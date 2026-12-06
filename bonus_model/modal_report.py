"""Summarise the three separately trained Modal seeds against the original U-Net."""

import argparse
import json
from pathlib import Path

import numpy as np

from common import CITIES, RESULTS, YEARS


def scores(cm):
    tp = np.diag(cm)
    union = cm.sum(0) + cm.sum(1) - tp
    return {"cells": int(cm.sum()), "accuracy": float(tp.sum() / cm.sum()),
            "built_precision": float(tp[1] / cm[:, 1].sum()), "built_recall": float(tp[1] / cm[1, :].sum()),
            "built_f1": float(2 * tp[1] / (cm[:, 1].sum() + cm[1, :].sum())),
            "bare_iou": float(tp[2] / union[2]) if union[2] else None,
            "water_iou": float(tp[3] / union[3]) if union[3] else None}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path, help="directory containing seed0/metrics.json etc")
    parser.add_argument("--seeds", type=int, default=3)
    args = parser.parse_args()
    baseline = json.loads((RESULTS / "metrics.json").read_text())
    output = {}
    for seed in range(args.seeds):
        new = json.loads((args.directory / f"seed{seed}" / "metrics.json").read_text())
        if new["setup"].get("smoke") or new["setup"].get("seed") != seed:
            raise ValueError(f"Invalid full-run seed {seed}")
        cm_new = np.zeros((4, 4), dtype=np.int64)
        cm_old = np.zeros((4, 4), dtype=np.int64)
        by_city = {}
        for city in CITIES:
            city_cm = np.zeros((4, 4), dtype=np.int64)
            for year in YEARS:
                a = new["folds"][city][year]["unet"]
                b = baseline["folds"][city][year]["unet"]
                if a["cells"] != b["cells"]:
                    raise ValueError(f"Cell counts differ: {city} {year}")
                acm = np.asarray(a["confusion_rows_label_cols_pred"], dtype=np.int64)
                city_cm += acm
                cm_new += acm
                cm_old += np.asarray(b["confusion_rows_label_cols_pred"], dtype=np.int64)
            by_city[city] = scores(city_cm)
        output[str(seed)] = {"modal": scores(cm_new), "original": scores(cm_old), "by_city": by_city}
    (args.directory / "summary.json").write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
