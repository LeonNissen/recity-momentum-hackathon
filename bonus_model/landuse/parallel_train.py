"""Validation-only model trials and a separately guarded frozen-selection final test (#i55)."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path, PurePosixPath
import random
import tarfile
import time

import numpy as np
import timm
from timm.data import create_transform, resolve_model_data_config
import torch
from torch.utils.data import DataLoader

from train import Crops, GROUP_NAMES, evaluate, group_for, metrics

MODELS = ("resnet18.a1_in1k", "resnet50.a1_in1k", "convnext_tiny.in12k_ft_in1k")
MODEL_SOURCES = {name: {"license": "Apache-2.0", "model_card": f"https://huggingface.co/timm/{name}",
                        "model_card_checked": "2026-12-05"}
                 for name in MODELS}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def contained_path(root: Path, value: str) -> Path:
    """Canonicalise mount roots as well as children, while rejecting escapes."""
    resolved_root = root.resolve()
    path = (resolved_root / value).resolve()
    if not path.is_relative_to(resolved_root):
        raise ValueError("Checkpoint path escapes volume")
    return path


def manifest_at(root: Path, expected_sha: str) -> dict:
    if not expected_sha or digest(root / "manifest.json") != expected_sha:
        raise ValueError("Dataset manifest SHA-256 does not match the frozen experiment")
    return json.loads((root / "manifest.json").read_text())


def selected_rows(manifest: dict, root: Path, splits=("train", "val")) -> tuple[dict, dict]:
    """Only access images in explicitly selected splits; trials never access fresh test images."""
    source_classes = manifest["classes"]
    if not source_classes or len(source_classes) != len(set(source_classes)):
        raise ValueError("Source classes must be unique")
    rows = {split: [] for split in splits}
    ids, locations, annotations, image_hashes = set(), {}, {}, {}
    forbidden = manifest.get("forbidden_previous_test", {})
    forbidden_sets = {key: {str(value) for value in values} for key, values in forbidden.items()}
    for row in manifest["samples"]:
        if row["split"] not in rows:
            continue
        if row["category"] not in source_classes or row["id"] in ids:
            raise ValueError("Duplicate sample or unexpected source class")
        ids.add(row["id"])
        group = (row["source_split"], row["category"], row["location_id"])
        if group in locations and locations[group] != row["split"]:
            raise ValueError("Source location crosses selected splits")
        locations[group] = row["split"]
        for field in ("source_sha256", "image_sha256"):
            if row.get(field):
                fingerprint = (field, row[field])
                if fingerprint in image_hashes and image_hashes[fingerprint] != row["split"]:
                    raise ValueError("Image fingerprint crosses selected splits")
                image_hashes[fingerprint] = row["split"]
        annotation = row.get("target_annotation_id")
        if annotation is not None:
            annotation = str(annotation)
            if annotation in annotations and annotations[annotation] != row["split"]:
                raise ValueError("Annotation crosses selected splits")
            annotations[annotation] = row["split"]
        for field, forbidden_key in (("id", "ids"), ("target_annotation_id", "annotation_ids"),
                                     ("source_sha256", "source_sha256"), ("image_sha256", "image_sha256")):
            if str(row.get(field)) in forbidden_sets.get(forbidden_key, set()):
                raise ValueError("Previous v1 test observation reused in expanded experiment")
        path = (root / row["image"]).resolve(strict=True)
        if not path.is_relative_to(root.resolve()) or digest(path) != row["image_sha256"]:
            raise ValueError(f"Image path/checksum invalid: {row['id']}")
        rows[row["split"]].append(row)
    counts = {split: {name: sum(group_for(row["category"]) == name for row in values)
                      for name in GROUP_NAMES} for split, values in rows.items()}
    if any(not n for group in counts.values() for n in group.values()):
        raise ValueError("Every selected split needs examples of all five target classes")
    return rows, counts


def unpack_archive(archive: Path, destination: Path, expected_sha: str, include_test: bool = False) -> dict:
    """Materialise only train/validation images for trials, with safe regular-file extraction."""
    with tarfile.open(archive, "r:gz") as source:
        members = source.getmembers()
        manifest_members = [m for m in members if str(PurePosixPath(m.name)) == "manifest.json"]
        if len(manifest_members) != 1 or not manifest_members[0].isfile():
            raise ValueError("Exactly one regular manifest.json is required")
        with source.extractfile(manifest_members[0]) as handle:
            raw = handle.read()
        if hashlib.sha256(raw).hexdigest() != expected_sha:
            raise ValueError("Archive manifest does not match the frozen SHA-256")
        manifest = json.loads(raw)
        wanted = {"manifest.json"}
        wanted.update(row["image"] for row in manifest["samples"] if include_test or row["split"] in ("train", "val"))
        selected = []
        for member in members:
            path = PurePosixPath(member.name)
            if str(path) not in wanted:
                continue
            if path.is_absolute() or ".." in path.parts or not member.isfile():
                raise ValueError("Unsafe archive member")
            selected.append(member)
        if {str(PurePosixPath(m.name)) for m in selected} != wanted:
            raise ValueError("Some selected images are missing from the archive")
        destination.mkdir(parents=True, exist_ok=True)
        source.extractall(destination, members=selected, filter="data")
    return {"materialised_images": len(wanted) - 1, "fresh_test_images_materialised":
            sum(row["split"] == "test" for row in manifest["samples"]) if include_test else 0}


def examples(rows, truth, prediction, probabilities, split):
    return [{"id": row["id"], "image": row["image"], "truth": GROUP_NAMES[actual],
             "prediction": GROUP_NAMES[pred], "probabilities": dict(zip(GROUP_NAMES, map(float, probs))),
             "confidence": float(probs[pred]), "source_category": row["category"],
             "target_box_in_crop": row.get("target_box_in_crop"),
             "target_annotation_id": row.get("target_annotation_id"),
             "split": split, "location_id": row["location_id"],
             "source_key": row.get("source_image_url", row["id"])}
            for row, actual, pred, probs in zip(rows, truth, prediction, probabilities)]


def run_trial(root: Path, out: Path, model_name: str, seed: int, expected_sha: str,
              epochs: int = 20, smoke: bool = False, require_cuda: bool = False, workers: int = 4):
    if model_name not in MODELS or not 1 <= epochs <= 20 or seed not in (0, 1):
        raise ValueError("Outside the predeclared three-model/two-seed/20-epoch matrix")
    if not 0 <= workers <= 4:
        raise ValueError("Use at most four local data-loader workers")
    if (out / "validation.json").exists():
        raise ValueError("Refusing to replace a completed trial")
    start = time.monotonic()
    manifest = manifest_at(root, expected_sha)
    rows, counts = selected_rows(manifest, root)
    validation_seconds = time.monotonic() - start
    if smoke:
        rows = {s: [next(row for row in values if group_for(row["category"]) == name)
                    for name in GROUP_NAMES] for s, values in rows.items()}
        counts = {s: {name: 1 for name in GROUP_NAMES} for s in rows}
        epochs = 1
        workers = 0
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.set_num_threads(8)
    device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
    if require_cuda and device != "cuda":
        raise RuntimeError("A CUDA GPU is required for full Modal trials")
    initialised = time.monotonic()
    model = timm.create_model(model_name, pretrained=not smoke, num_classes=len(GROUP_NAMES)).to(device)
    init_seconds = time.monotonic() - initialised
    config = resolve_model_data_config(model)
    config["crop_pct"] = 1.0  # preserve the labelled target and context
    transform = create_transform(**config, is_training=False)
    generator = torch.Generator().manual_seed(seed)
    loaders = {s: DataLoader(Crops(root, values, GROUP_NAMES, transform), batch_size=32,
                             shuffle=s == "train", generator=generator if s == "train" else None,
                             num_workers=workers, persistent_workers=workers > 0,
                             pin_memory=device == "cuda") for s, values in rows.items()}
    optimiser = torch.optim.AdamW(model.parameters(), lr=1e-4, weight_decay=1e-3)
    weights = torch.tensor([len(rows["train"]) / (len(GROUP_NAMES) * counts["train"][name])
                            for name in GROUP_NAMES], device=device)
    history, best_state = [], None
    best_f1, best_loss, best_epoch, stale = -1.0, float("inf"), 0, 0
    train_start = time.monotonic()
    for epoch in range(1, epochs + 1):
        model.train()
        loss_sum, seen = 0.0, 0
        for x, y in loaders["train"]:
            if torch.rand(()) < 0.5:
                x = x.flip(-1)
            if torch.rand(()) < 0.5:
                x = x.flip(-2)
            x, y = x.to(device), y.to(device)
            optimiser.zero_grad()
            loss = torch.nn.functional.cross_entropy(model(x), y, weight=weights)
            loss.backward()
            optimiser.step()
            loss_sum += float(loss.detach()) * len(y)
            seen += len(y)
        truth, probs, val_loss = evaluate(model, loaders["val"], device)
        val_metrics = metrics(truth, probs.argmax(1).tolist(), GROUP_NAMES)
        score = val_metrics["macro_f1"]
        history.append({"epoch": epoch, "train_loss": loss_sum / seen, "val_loss": val_loss,
                        "validation_metrics": val_metrics})
        print(f"{model_name} seed {seed} epoch {epoch}: val macro F1 {score:.4f}, val loss {val_loss:.4f}", flush=True)
        if score > best_f1 + 1e-12 or (abs(score - best_f1) <= 1e-12 and val_loss < best_loss):
            best_f1, best_loss, best_epoch, stale = score, val_loss, epoch, 0
            best_state = copy.deepcopy({k: v.detach().cpu() for k, v in model.state_dict().items()})
        else:
            stale += 1
        if stale >= 5:
            break
    model.load_state_dict(best_state)
    truth, probabilities, val_loss = evaluate(model, loaders["val"], device)
    predicted = probabilities.argmax(1).tolist()
    out.mkdir(parents=True, exist_ok=True)
    checkpoint = out / "model.pt"
    torch.save({"state_dict": best_state, "model": model_name, "classes": GROUP_NAMES,
                "preprocessing": config, "seed": seed, "best_epoch": best_epoch,
                "dataset_manifest_sha256": expected_sha}, checkpoint)
    report = {
        "setup": {"model": model_name, "seed": seed, "epochs_budget": epochs, "epochs_completed": len(history),
                  "best_epoch": best_epoch, "smoke": smoke, "pretrained": not smoke, "batch": 32,
                  "lr": 1e-4, "weight_decay": 1e-3, "precision": "float32", "dataset_manifest_sha256": expected_sha,
                  "data_loader_workers": workers, "cpu_threads": 8,
                  "device": device, "gpu": torch.cuda.get_device_name(0) if device == "cuda" else None,
                  "parameters": sum(p.numel() for p in model.parameters()), "timm_version": timm.__version__,
                  "pretrained_source": MODEL_SOURCES[model_name], "preprocessing": config,
                  "class_weights": weights.cpu().tolist(), "group_counts": counts,
                  "dataset_validation_seconds": round(validation_seconds, 3), "model_initialisation_seconds": round(init_seconds, 3),
                  "training_validation_seconds": round(time.monotonic() - train_start, 3),
                  "seconds": round(time.monotonic() - start, 3), "fresh_test_evaluated": False,
                  "test_images_opened": 0, "selection_rule": "maximum validation macro-F1, tie lower validation loss, patience 5"},
        "classes": GROUP_NAMES, "checkpoint_sha256": digest(checkpoint), "validation_loss": val_loss,
        "validation_metrics": metrics(truth, predicted, GROUP_NAMES),
        "validation_examples": examples(rows["val"], truth, predicted, probabilities, "val"), "history": history,
    }
    (out / "validation.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def validate_thresholds(thresholds):
    if set(thresholds) != set(GROUP_NAMES):
        raise ValueError("Frozen thresholds must specify all target classes")
    for threshold in thresholds.values():
        if threshold is not None and not 0 <= threshold <= 1:
            raise ValueError("Threshold must be null (always abstain) or in [0,1]")


def threshold_metrics(truth, probabilities, thresholds):
    validate_thresholds(thresholds)
    predicted = probabilities.argmax(1)
    confusion = np.zeros((len(GROUP_NAMES), len(GROUP_NAMES) + 1), dtype=np.int64)
    accepted_predictions, per_class = [], {}
    for actual, pred, probs in zip(truth, predicted, probabilities):
        cutoff = thresholds[GROUP_NAMES[pred]]
        accepted = cutoff is not None and probs[pred] >= cutoff
        confusion[actual, pred if accepted else len(GROUP_NAMES)] += 1
        accepted_predictions.append(GROUP_NAMES[pred] if accepted else None)
    for i, name in enumerate(GROUP_NAMES):
        tp, support, reported = int(confusion[i, i]), int(confusion[i].sum()), int(confusion[:, i].sum())
        per_class[name] = {"precision": tp / reported if reported else None, "recall": tp / support if support else None,
                           "f1": 2 * tp / (support + reported) if support + reported else None,
                           "support": support, "predicted_count": reported, "true_positive": tp}
    accepted_count = int(confusion[:, :-1].sum())
    correct = int(np.trace(confusion[:, :-1]))
    return {"samples": len(truth), "accepted": accepted_count, "abstained": len(truth) - accepted_count,
            "coverage": accepted_count / len(truth), "accepted_accuracy": correct / accepted_count if accepted_count else None,
            "per_class": per_class, "confusion_rows_truth_columns_prediction_plus_abstain": confusion.tolist()}, accepted_predictions


def _load_frozen(checkpoint: Path, model_name: str, seed: int, expected_checkpoint_sha: str, device: str):
    if digest(checkpoint) != expected_checkpoint_sha:
        raise ValueError("Checkpoint SHA-256 differs from the frozen selection")
    state = torch.load(checkpoint, map_location="cpu", weights_only=True)
    if state["model"] != model_name or state["seed"] != seed or state["classes"] != GROUP_NAMES:
        raise ValueError("Checkpoint taxonomy/model/seed differs from frozen selection")
    model = timm.create_model(model_name, pretrained=False, num_classes=len(GROUP_NAMES)).to(device)
    model.load_state_dict(state["state_dict"])
    return model, state


def evaluate_frozen_selection(root: Path, selection_path: Path, checkpoint: Path, out: Path,
                              baseline_checkpoint: Path | None = None, require_cuda: bool = False):
    selection = json.loads(selection_path.read_text())
    if not selection.get("frozen") or selection["model"] not in MODELS or selection["classes"] != GROUP_NAMES:
        raise ValueError("A frozen, compatible selection is required")
    if (out / "metrics.json").exists():
        raise ValueError("Final result already exists")
    if selection.get("thresholds") is not None:
        validate_thresholds(selection["thresholds"])
    manifest = manifest_at(root, selection["dataset_manifest_sha256"])
    device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
    if require_cuda and device != "cuda":
        raise ValueError("Final Modal evaluation requires CUDA")
    model, state = _load_frozen(checkpoint, selection["model"], selection["seed"], selection["checkpoint_sha256"], device)
    if state.get("dataset_manifest_sha256") != selection["dataset_manifest_sha256"]:
        raise ValueError("Selected checkpoint was trained on a different dataset manifest")
    baseline = None
    if baseline_checkpoint is not None:
        if not selection.get("baseline_checkpoint_sha256"):
            raise ValueError("Baseline must be predeclared before final test")
        baseline = _load_frozen(baseline_checkpoint, "resnet18.a1_in1k", 0,
                                selection["baseline_checkpoint_sha256"], device)
    # Exclusive marker is created BEFORE the first access to any final test image.
    marker = selection_path.with_name(selection_path.name + ".final-started.json")
    with marker.open("x") as handle:
        json.dump({"selection_sha256": digest(selection_path), "dataset_manifest_sha256": selection["dataset_manifest_sha256"]}, handle)
    rows, counts = selected_rows(manifest, root, splits=("test",))

    def score_frozen(frozen_model, frozen_state):
        transform = create_transform(**frozen_state["preprocessing"], is_training=False)
        loader = DataLoader(Crops(root, rows["test"], GROUP_NAMES, transform), batch_size=32, shuffle=False, num_workers=0)
        truth, probs, loss = evaluate(frozen_model, loader, device)
        predicted = probs.argmax(1).tolist()
        return {"test_metrics": metrics(truth, predicted, GROUP_NAMES), "test_loss": loss,
                "examples": examples(rows["test"], truth, predicted, probs, "test")}, truth, probs

    result, truth, probabilities = score_frozen(model, state)
    if selection.get("thresholds") is not None:
        result["thresholded_metrics"], accepted = threshold_metrics(truth, probabilities, selection["thresholds"])
        for row, value in zip(result["examples"], accepted):
            row["accepted_prediction"] = value
    if baseline is not None:
        result["baseline"], _, _ = score_frozen(*baseline)
    result["setup"] = {"selection_sha256": digest(selection_path), "dataset_manifest_sha256": selection["dataset_manifest_sha256"],
                       "checkpoint_sha256": selection["checkpoint_sha256"],
                       "baseline_checkpoint_sha256": selection.get("baseline_checkpoint_sha256"),
                       "model": selection["model"], "seed": selection["seed"], "classes": GROUP_NAMES,
                       "device": device, "gpu": torch.cuda.get_device_name(0) if device == "cuda" else None,
                       "test_counts": counts["test"], "evaluation_rule": "single frozen selection; no test-based reselection"}
    out.mkdir(parents=True, exist_ok=True)
    (out / "metrics.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--manifest-sha", required=True)
    parser.add_argument("--model", choices=MODELS, default=MODELS[0])
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--workers", type=int, default=0)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--selection", type=Path)
    parser.add_argument("--checkpoint", type=Path)
    parser.add_argument("--baseline-checkpoint", type=Path)
    args = parser.parse_args()
    if args.selection:
        if not args.checkpoint:
            parser.error("Final evaluation requires --checkpoint")
        selection = json.loads(args.selection.read_text())
        if selection["dataset_manifest_sha256"] != args.manifest_sha:
            parser.error("Selection and manifest hash differ")
        result = evaluate_frozen_selection(args.data, args.selection, args.checkpoint, args.out, args.baseline_checkpoint)
        print(json.dumps(result["test_metrics"]))
    else:
        result = run_trial(args.data, args.out, args.model, args.seed, args.manifest_sha, args.epochs, args.smoke,
                           workers=args.workers)
        print(json.dumps(result["validation_metrics"]))


if __name__ == "__main__":
    main()
