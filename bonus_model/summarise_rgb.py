"""Pool matching held-out confusion matrices by seed and verify the comparison mask size."""

import argparse
import json
from pathlib import Path
import numpy as np

from common import CITIES, RESULTS, YEARS


def metrics(cm):
    tp = np.diag(cm)
    union = cm.sum(0) + cm.sum(1) - tp
    built = 1
    return {
        "cells": int(cm.sum()),
        "accuracy": float(tp.sum() / cm.sum()),
        "built_precision": float(tp[built] / cm[:, built].sum()),
        "built_recall": float(tp[built] / cm[built, :].sum()),
        "built_f1": float(2 * tp[built] / (cm[:, built].sum() + cm[built, :].sum())),
        "bare_iou": float(tp[2] / union[2]),
        "water_iou": float(tp[3] / union[3]),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", type=Path, default=RESULTS / "experiment_rgb")
    path = parser.parse_args().dir
    original = json.loads((RESULTS / "metrics.json").read_text())
    result = {}
    for seed in (0, 1, 2):
        new_cm = np.zeros((4, 4), dtype=np.int64)
        old_cm = np.zeros((4, 4), dtype=np.int64)
        for city in CITIES:
            run = json.loads((path / f"{city}_seed{seed}.json").read_text())
            if (run["city"], run["seed"], run["steps"], run["batch"]) != (city, seed, 1500, 8):
                raise ValueError(f"Unexpected experiment settings: {city} seed {seed}")
            for year in YEARS:
                new = run["years"][year]
                old = original["folds"][city][year]["unet"]
                if new["cells"] != old["cells"]:
                    raise ValueError(f"Unequal cell counts: {city} {year}")
                new_cm += np.asarray(new["confusion_rows_label_cols_pred"], dtype=np.int64)
                old_cm += np.asarray(old["confusion_rows_label_cols_pred"], dtype=np.int64)
        result[str(seed)] = {"pretrained_rgb": metrics(new_cm), "original_unet": metrics(old_cm)}
    (path / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
