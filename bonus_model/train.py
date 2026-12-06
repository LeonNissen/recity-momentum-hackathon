"""Train and backtest the land-use model, leave one city out.

For each of the 8 cities: train on the 2021 scenes of the other 7, then predict the held-out
city's 2018, 2021 and 2025 scenes and score them against the WorldCover 2021 label. Two
models get the same folds: a small U-Net and a per-pixel gradient-boosting baseline.

    uv run --project bonus_model python bonus_model/train.py            # all folds
    uv run --project bonus_model python bonus_model/train.py --final    # one model on all 8 cities

Writes results/metrics.json, results/pred/<city>_<year>.tif and, with --final, results/model_all.pt.
"""

from __future__ import annotations

import argparse
import json
import time

import numpy as np
import rasterio
import torch
import torch.nn as nn
import torch.nn.functional as F
from scipy.ndimage import uniform_filter
from sklearn.ensemble import HistGradientBoostingClassifier

from common import (CITIES, CLASSES, IGNORE, LABEL_YEAR, MANIFEST, PRED, REPO, RESULTS, YEARS,
                    band_names, read_labels, read_scene)

SEED = 0
CROP, BATCH, ITERS, LR = 128, 24, 1500, 2e-3
CLASS_WEIGHTS = [1.0, 1.0, 3.0, 1.0]  # bare is under 1% of the cells
BASELINE_SAMPLES = 150_000  # cells per training city


def standardise(rgb: np.ndarray) -> np.ndarray:
    """Per scene and channel: zero mean, unit spread over the cells the scene covers."""
    valid = rgb.sum(0) > 0
    out = np.zeros(rgb.shape, "float32")
    for c in range(3):
        values = rgb[c][valid].astype("float32")
        out[c] = (rgb[c] - values.mean()) / (values.std() + 1e-6)
    out[:, ~valid] = 0
    return out


def block(cin: int, cout: int) -> nn.Sequential:
    return nn.Sequential(
        nn.Conv2d(cin, cout, 3, padding=1, bias=False), nn.BatchNorm2d(cout), nn.ReLU(inplace=True),
        nn.Conv2d(cout, cout, 3, padding=1, bias=False), nn.BatchNorm2d(cout), nn.ReLU(inplace=True))


class UNet(nn.Module):
    def __init__(self, classes: int = len(CLASSES), width: int = 32):
        super().__init__()
        w = [width, width * 2, width * 4, width * 8]
        self.down = nn.ModuleList([block(3, w[0]), block(w[0], w[1]), block(w[1], w[2]), block(w[2], w[3])])
        self.up = nn.ModuleList([nn.ConvTranspose2d(w[i + 1], w[i], 2, stride=2) for i in (2, 1, 0)])
        self.merge = nn.ModuleList([block(w[i] * 2, w[i]) for i in (2, 1, 0)])
        self.head = nn.Conv2d(w[0], classes, 1)

    def forward(self, x):
        skips = []
        for i, layer in enumerate(self.down):
            x = layer(x if i == 0 else F.max_pool2d(x, 2))
            skips.append(x)
        skips.pop()
        for up, merge in zip(self.up, self.merge):
            x = merge(torch.cat([up(x), skips.pop()], 1))
        return self.head(x)


def augment(x: torch.Tensor, y: torch.Tensor, gen: torch.Generator):
    """Flips, quarter turns, and colour changes a different scene date would bring."""
    if torch.rand(1, generator=gen) < 0.5:
        x, y = x.flip(-1), y.flip(-1)
    if torch.rand(1, generator=gen) < 0.5:
        x, y = x.flip(-2), y.flip(-2)
    k = int(torch.randint(0, 4, (1,), generator=gen))
    x, y = x.rot90(k, (-2, -1)), y.rot90(k, (-2, -1))
    gain = 1 + (torch.rand(x.shape[0], 3, 1, 1, generator=gen) - 0.5) * 0.5
    shift = (torch.rand(x.shape[0], 3, 1, 1, generator=gen) - 0.5) * 0.5
    return x * gain + shift, y


def train_unet(train: list[tuple[np.ndarray, np.ndarray]], device: str, iters: int = ITERS) -> UNet:
    torch.manual_seed(SEED)
    gen = torch.Generator().manual_seed(SEED)
    model = UNet().to(device)
    optim = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.OneCycleLR(optim, LR, total_steps=iters)
    weights = torch.tensor(CLASS_WEIGHTS, device=device)
    images = [torch.from_numpy(x) for x, _ in train]
    labels = [torch.from_numpy(y.astype("int64")) for _, y in train]
    model.train()
    for step in range(iters):
        xs, ys = [], []
        for _ in range(BATCH):
            i = int(torch.randint(0, len(images), (1,), generator=gen))
            h, w = labels[i].shape
            r = int(torch.randint(0, h - CROP, (1,), generator=gen))
            c = int(torch.randint(0, w - CROP, (1,), generator=gen))
            xs.append(images[i][:, r:r + CROP, c:c + CROP])
            ys.append(labels[i][r:r + CROP, c:c + CROP])
        x, y = augment(torch.stack(xs), torch.stack(ys), gen)
        loss = F.cross_entropy(model(x.to(device)), y.to(device), weight=weights, ignore_index=IGNORE)
        optim.zero_grad()
        loss.backward()
        optim.step()
        sched.step()
        if step % 300 == 0 or step == iters - 1:
            print(f"    step {step:5d} loss {loss.item():.3f}", flush=True)
    return model


@torch.no_grad()
def predict_unet(model: UNet, x: np.ndarray, device: str) -> np.ndarray:
    """Class probabilities (4, H, W) for a whole tile, averaged over a flip."""
    model.eval()
    h, w = x.shape[1:]
    ph, pw = (-h) % 8, (-w) % 8
    t = F.pad(torch.from_numpy(x)[None], (0, pw, 0, ph), mode="reflect").to(device)
    probs = (model(t).softmax(1) + model(t.flip(-1)).softmax(1).flip(-1)) / 2
    return probs[0, :, :h, :w].cpu().numpy()


def pixel_features(x: np.ndarray) -> np.ndarray:
    """Baseline input per cell: its colour, and mean and spread of the 5 x 5 cells around it."""
    mean = np.stack([uniform_filter(c, 5) for c in x])
    spread = np.sqrt(np.maximum(np.stack([uniform_filter(c * c, 5) for c in x]) - mean ** 2, 0))
    return np.concatenate([x, mean, spread]).reshape(9, -1).T


def train_baseline(train: list[tuple[np.ndarray, np.ndarray]]) -> HistGradientBoostingClassifier:
    rng = np.random.default_rng(SEED)
    xs, ys = [], []
    for x, y in train:
        feats, flat = pixel_features(x), y.ravel()
        pick = rng.choice(np.flatnonzero(flat != IGNORE), BASELINE_SAMPLES, replace=False)
        xs.append(feats[pick])
        ys.append(flat[pick])
    model = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1, random_state=SEED)
    return model.fit(np.concatenate(xs), np.concatenate(ys))


def predict_baseline(model, x: np.ndarray) -> np.ndarray:
    probs = np.zeros((len(CLASSES), x.shape[1] * x.shape[2]), "float32")
    probs[model.classes_] = model.predict_proba(pixel_features(x)).T
    return probs.reshape(len(CLASSES), *x.shape[1:])


def score(pred: np.ndarray, label: np.ndarray, valid: np.ndarray) -> dict:
    keep = valid & (label != IGNORE)
    n = len(CLASSES)
    cm = np.bincount(label[keep].astype(int) * n + pred[keep], minlength=n * n).reshape(n, n)
    tp, fp, fn = np.diag(cm), cm.sum(0) - np.diag(cm), cm.sum(1) - np.diag(cm)
    iou = tp / np.maximum(tp + fp + fn, 1)
    b = CLASSES.index("built")
    return {
        "cells": int(keep.sum()),
        "accuracy": float(tp.sum() / cm.sum()),
        "mean_iou": float(iou[cm.sum(1) > 0].mean()),
        "iou": {c: float(v) for c, v in zip(CLASSES, iou)},
        "built_precision": float(tp[b] / max(tp[b] + fp[b], 1)),
        "built_recall": float(tp[b] / max(tp[b] + fn[b], 1)),
        "built_f1": float(2 * tp[b] / max(2 * tp[b] + fp[b] + fn[b], 1)),
        "confusion_rows_label_cols_pred": cm.tolist(),
    }


def ghsl_check(built_prob: np.ndarray, hazard_file, valid: np.ndarray) -> dict:
    """Independent check: predicted built share per 100 m block against GHSL built surface 2025."""
    with rasterio.open(hazard_file) as src:
        ghsl = src.read(band_names(src).index("built_surface") + 1).astype("float32")
    ghsl = np.nan_to_num(ghsl, nan=0.0)
    rows, cols = min(ghsl.shape[0] // 5, built_prob.shape[0] // 10), min(ghsl.shape[1] // 5, built_prob.shape[1] // 10)
    g = ghsl[:rows * 5, :cols * 5].reshape(rows, 5, cols, 5).sum((1, 3))
    p = (built_prob > 0.5)[:rows * 10, :cols * 10].reshape(rows, 10, cols, 10).mean((1, 3))
    v = valid[:rows * 10, :cols * 10].reshape(rows, 10, cols, 10).all((1, 3))
    return {"blocks_100m": int(v.sum()), "pearson_r": float(np.corrcoef(g[v], p[v])[0, 1])}


def save_prediction(probs: np.ndarray, valid: np.ndarray, profile: dict, city: str, year: str) -> None:
    PRED.mkdir(parents=True, exist_ok=True)
    cls = probs.argmax(0).astype("uint8")
    cls[~valid] = IGNORE
    # probabilities in steps of 8/255: the files compress to a fraction, the finds do not change
    out = np.stack([cls, (probs.max(0) * 255).astype("uint8") & 0xF8,
                    (probs[CLASSES.index("built")] * 255).astype("uint8") & 0xF8])
    with rasterio.open(PRED / f"{city}_{year}.tif", "w", driver="GTiff", dtype="uint8", count=3,
                       compress="deflate", nodata=None, **profile) as dst:
        dst.write(out)
        dst.descriptions = ("class (0 green, 1 built, 2 bare, 3 water, 255 no image)",
                            "confidence of that class x 255", "probability built x 255")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--final", action="store_true", help="train one model on all cities and save it")
    parser.add_argument("--iters", type=int, default=ITERS)
    parser.add_argument("--cities", nargs="*", default=list(CITIES), help="held-out cities to run")
    args = parser.parse_args()
    device = "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu"
    manifest = json.loads(MANIFEST.read_text())
    labels, profiles, train_x = {}, {}, {}
    for city in CITIES:
        labels[city], profiles[city] = read_labels(REPO / manifest[city]["labels"]["file"])
        train_x[city] = standardise(read_scene(city, LABEL_YEAR))
    RESULTS.mkdir(exist_ok=True)

    if args.final:
        start = time.time()
        model = train_unet([(train_x[c], labels[c]) for c in CITIES], device, args.iters)
        torch.save(model.state_dict(), RESULTS / "model_all.pt")
        print(f"final model on {len(CITIES)} cities, {time.time() - start:.0f} s on {device}")
        return

    metrics_file = RESULTS / "metrics.json"
    metrics = json.loads(metrics_file.read_text()) if metrics_file.exists() else {"folds": {}}
    metrics["setup"] = {
        "device": device, "seed": SEED, "crop": CROP, "batch": BATCH, "iters": args.iters, "lr": LR,
        "class_weights": CLASS_WEIGHTS, "unet_parameters": sum(p.numel() for p in UNet().parameters()),
        "baseline": f"HistGradientBoosting, 9 features, {BASELINE_SAMPLES} cells per training city",
        "train_year": LABEL_YEAR, "label": "ESA WorldCover 2021 through export_grid land_cover",
    }
    for held_out in args.cities:
        start = time.time()
        train = [(train_x[c], labels[c]) for c in CITIES if c != held_out]
        print(f"fold {held_out}: train on {len(train)} cities", flush=True)
        unet = train_unet(train, device, args.iters)
        baseline = train_baseline(train)
        fold = {}
        for year in YEARS:
            rgb = read_scene(held_out, year)
            valid, x = rgb.sum(0) > 0, standardise(rgb)
            probs = predict_unet(unet, x, device)
            base = predict_baseline(baseline, x)
            save_prediction(probs, valid, profiles[held_out], held_out, year)
            fold[year] = {
                "scene_date": manifest[held_out]["scenes"][year]["date"],
                "scene_call_id": manifest[held_out]["scenes"][year]["call_id"],
                "unet": score(probs.argmax(0), labels[held_out], valid),
                "baseline": score(base.argmax(0), labels[held_out], valid),
                "ghsl_built_surface_2025": ghsl_check(
                    probs[CLASSES.index("built")], REPO / manifest[held_out]["hazards"]["file"], valid),
            }
            u, b = fold[year]["unet"], fold[year]["baseline"]
            print(f"  {held_out} {year}: unet acc {u['accuracy']:.3f} mIoU {u['mean_iou']:.3f} built F1 {u['built_f1']:.3f}"
                  f" | baseline acc {b['accuracy']:.3f} built F1 {b['built_f1']:.3f}"
                  f" | GHSL r {fold[year]['ghsl_built_surface_2025']['pearson_r']:.3f}", flush=True)
        fold["seconds"] = round(time.time() - start)
        metrics["folds"][held_out] = fold
        metrics_file.write_text(json.dumps(metrics, indent=1) + "\n")


if __name__ == "__main__":
    main()
