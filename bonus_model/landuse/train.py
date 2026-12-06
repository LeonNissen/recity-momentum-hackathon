"""Train an explicitly labelled fMoW crop classifier with location-held-out evaluation.

This high-resolution experiment does not validate predictions on 10 m Sentinel-2 tiles.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path
import random
import time

import numpy as np
from PIL import Image
import timm
from timm.data import create_transform, resolve_model_data_config
import torch
from torch.utils.data import DataLoader, Dataset

MODEL = "resnet18.a1_in1k"
GROUP_NAMES = ["building", "construction_site", "park", "residential", "other"]


def group_for(category: str) -> str:
    if category in ("office_building", "barn", "hospital", "educational_institution", "factory_or_powerplant"):
        return "building"
    if category in ("single-unit_residential", "multi-unit_residential"):
        return "residential"
    return category if category in ("construction_site", "park") else "other"


def metrics(truth: list[int], predicted: list[int], names: list[str]) -> dict:
    n = len(names)
    cm = np.bincount(np.asarray(truth, dtype=np.int64) * n + np.asarray(predicted, dtype=np.int64),
                     minlength=n * n).reshape(n, n)
    per_class = {}
    for i, name in enumerate(names):
        tp, support, reported = int(cm[i, i]), int(cm[i].sum()), int(cm[:, i].sum())
        precision = tp / reported if reported else 0.0
        recall = tp / support if support else 0.0
        per_class[name] = {"precision": precision, "recall": recall,
                           "f1": 2 * tp / (support + reported) if support + reported else 0.0,
                           "support": support, "predicted_count": reported, "true_positive": tp}
    present = [v["f1"] for v in per_class.values() if v["support"]]
    return {"samples": int(cm.sum()), "accuracy": float(np.trace(cm) / cm.sum()) if cm.sum() else None,
            "macro_f1": float(np.mean(present)) if present else None,
            "per_class": per_class, "confusion_rows_truth_columns_prediction": cm.tolist(), "class_order": names}


def validate_manifest(manifest: dict, root: Path) -> dict:
    classes = manifest["classes"]
    if len(classes) != len(set(classes)) or not classes:
        raise ValueError("Classes must be unique and nonempty")
    locations, ids = {}, set()
    counts = {split: {c: 0 for c in classes} for split in ("train", "val", "test")}
    for row in manifest["samples"]:
        if row["id"] in ids:
            raise ValueError(f"Repeated sample: {row['id']}")
        ids.add(row["id"])
        split, category = row["split"], row["category"]
        if split not in counts or category not in classes:
            raise ValueError("Unexpected split or category")
        group = (row["source_split"], category, row["location_id"])
        if group in locations and locations[group] != split:
            raise ValueError(f"Location leaks across splits: {group}")
        locations[group] = split
        path = (root / row["image"]).resolve(strict=True)
        if not path.is_relative_to(root.resolve()):
            raise ValueError("Image escapes dataset directory")
        if hashlib.sha256(path.read_bytes()).hexdigest() != row["image_sha256"]:
            raise ValueError(f"Image checksum differs: {path}")
        counts[split][category] += 1
    if any(not value for split in counts.values() for value in split.values()):
        raise ValueError("Each category needs examples in train, validation and test")
    return counts


class Crops(Dataset):
    def __init__(self, root: Path, rows: list[dict], names: list[str], transform):
        self.root, self.rows, self.names, self.transform = root, rows, names, transform

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index):
        row = self.rows[index]
        with Image.open(self.root / row["image"]) as image:
            tensor = self.transform(image.convert("RGB"))
        return tensor, self.names.index(group_for(row["category"]))


@torch.no_grad()
def evaluate(model, loader, device):
    model.eval()
    truths, probs = [], []
    loss_sum = 0.0
    for x, y in loader:
        logits = model(x.to(device))
        loss_sum += float(torch.nn.functional.cross_entropy(logits, y.to(device), reduction="sum"))
        truths.extend(y.tolist())
        probs.extend(logits.softmax(1).cpu().tolist())
    return truths, np.asarray(probs), loss_sum / len(truths)


def run(root: Path, out: Path, seed: int, epochs: int = 15, smoke: bool = False, require_cuda: bool = False):
    if not 1 <= epochs <= 15:
        raise ValueError("Epoch budget must be between 1 and 15")
    if (out / "metrics.json").exists():
        raise ValueError(f"Refusing to overwrite completed run {out}")
    manifest_path = root / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    validated_at = time.monotonic()
    counts = validate_manifest(manifest, root)
    validation_seconds = time.monotonic() - validated_at
    print(f"seed {seed}: dataset checksums/splits validated in {validation_seconds:.3f}s", flush=True)
    source_categories = manifest["classes"]
    names = GROUP_NAMES
    rows = {s: [r for r in manifest["samples"] if r["split"] == s] for s in counts}
    if smoke:
        rows = {s: [next(r for r in values if r["category"] == c) for c in source_categories]
                for s, values in rows.items()}
        epochs = 1
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
    if require_cuda and device != "cuda":
        raise RuntimeError("Modal GPU training requires CUDA")
    torch.set_num_threads(4)
    initialised_at = time.monotonic()
    model = timm.create_model(MODEL, pretrained=not smoke, num_classes=len(names)).to(device)
    model_init_seconds = time.monotonic() - initialised_at
    print(f"seed {seed}: model initialised in {model_init_seconds:.3f}s on {device}", flush=True)
    config = resolve_model_data_config(model)
    # Prepared crops already have the annotated target and context. Preserve their full extent.
    config["crop_pct"] = 1.0
    transform = create_transform(**config, is_training=False)
    generator = torch.Generator().manual_seed(seed)
    loaders = {s: DataLoader(Crops(root, values, names, transform), batch_size=32,
                             shuffle=s == "train", generator=generator if s == "train" else None,
                             num_workers=0) for s, values in rows.items()}
    optimiser = torch.optim.AdamW(model.parameters(), lr=1e-4, weight_decay=1e-3)
    group_counts = {s: {name: sum(group_for(row["category"]) == name for row in values)
                        for name in names} for s, values in rows.items()}
    if any(not count for count in group_counts["train"].values()):
        raise ValueError("All five target groups need training examples")
    class_weights = torch.tensor([len(rows["train"]) / (len(names) * group_counts["train"][name])
                                  for name in names], device=device)
    start = time.monotonic()
    history, best_state = [], None
    best_loss, best_epoch, stale = float("inf"), 0, 0
    out.mkdir(parents=True, exist_ok=True)
    for epoch in range(1, epochs + 1):
        model.train()
        train_loss, seen = 0.0, 0
        for x, y in loaders["train"]:
            if torch.rand(()) < 0.5:
                x = x.flip(-1)
            if torch.rand(()) < 0.5:
                x = x.flip(-2)
            x, y = x.to(device), y.to(device)
            optimiser.zero_grad()
            loss = torch.nn.functional.cross_entropy(model(x), y, weight=class_weights)
            loss.backward()
            optimiser.step()
            train_loss += float(loss.detach()) * len(y)
            seen += len(y)
        val_truth, val_probs, val_loss = evaluate(model, loaders["val"], device)
        validation = metrics(val_truth, val_probs.argmax(1).tolist(), names)
        history.append({"epoch": epoch, "train_loss": train_loss / seen, "val_loss": val_loss,
                        "val_accuracy": validation["accuracy"], "val_macro_f1": validation["macro_f1"]})
        print(f"seed {seed} epoch {epoch}: train loss {train_loss / seen:.4f}, "
              f"val loss {val_loss:.4f}, val macro F1 {validation['macro_f1']:.3f}", flush=True)
        if val_loss < best_loss:
            best_loss, best_epoch, stale = val_loss, epoch, 0
            best_state = copy.deepcopy({k: v.detach().cpu() for k, v in model.state_dict().items()})
        else:
            stale += 1
        if stale >= 4:
            break
    model.load_state_dict(best_state)
    torch.save({"state_dict": best_state, "model": MODEL, "classes": names,
                "preprocessing": config, "seed": seed, "best_epoch": best_epoch}, out / "model.pt")
    # Test data is evaluated only after validation has selected the epoch.
    truth, probabilities, test_loss = evaluate(model, loaders["test"], device)
    predicted = probabilities.argmax(1).tolist()
    examples = []
    for row, actual, pred, probs in zip(rows["test"], truth, predicted, probabilities):
        examples.append({"id": row["id"], "image": row["image"], "truth": names[actual],
                         "prediction": names[pred], "probabilities": dict(zip(names, map(float, probs))),
                         "confidence": float(probs[pred]), "source_category": row["category"],
                         "target_box_in_crop": row.get("target_box_in_crop"),
                         "target_annotation_id": row.get("target_annotation_id"),
                         "split": "test", "location_id": row["location_id"],
                         "source_key": row.get("source_image_key", row.get("source_image_url", row["id"]))})
    source_metrics = {}
    for category in source_categories:
        indices = [i for i, row in enumerate(rows["test"]) if row["category"] == category]
        source_metrics[category] = metrics([truth[i] for i in indices], [predicted[i] for i in indices], names)
    report = {
        "setup": {"model": MODEL, "seed": seed, "epochs_budget": epochs, "best_epoch": best_epoch,
                  "epochs_completed": len(history), "batch": 32, "learning_rate": 1e-4,
                  "device": device, "gpu": torch.cuda.get_device_name(0) if device == "cuda" else None,
                  "smoke": smoke, "pretrained": not smoke, "parameters": sum(p.numel() for p in model.parameters()),
                  "dataset_manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
                  "split_counts_full_dataset": counts, "split_counts_evaluated": {s: len(v) for s, v in rows.items()},
                  "group_counts": group_counts, "class_weights": class_weights.cpu().tolist(),
                  "selection_rule": "minimum validation cross-entropy, patience 4, test evaluated once afterwards",
                  "preprocessing": config, "seconds": round(time.monotonic() - start, 2)},
        "classes": names, "test_loss": test_loss, "test_metrics": metrics(truth, predicted, names),
        "source_category_metrics": source_metrics,
        "history": history, "examples": examples,
        "limitations": ["High-resolution fMoW crop classification, not 10 m Sentinel-2 map validation",
                        "Building group covers office, barn, hospital, educational and industrial sites; not exhaustive building detection",
                        "Building/residential outputs are scene functional categories, not footprints or per-pixel labels",
                        "Official source location partitions; no independent geographic buffer audit",
                        "Residential class describes land use, not verified habitability",
                        "Small balanced subset does not represent real-world class prevalence"],
    }
    report["setup"]["dataset_validation_seconds"] = round(validation_seconds, 3)
    report["setup"]["model_initialisation_seconds"] = round(model_init_seconds, 3)
    (out / "metrics.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--epochs", type=int, default=15)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    result = run(args.data, args.out, args.seed, args.epochs, args.smoke)
    print(json.dumps({"setup": result["setup"], "test_metrics": result["test_metrics"]}))


if __name__ == "__main__":
    main()
