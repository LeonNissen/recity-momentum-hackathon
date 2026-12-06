"""Event-disjoint damage-region classification, with a separately frozen final test."""

import hashlib
import json
from pathlib import Path
import random
import tarfile
import time

import numpy as np
from PIL import Image
import timm
import torch
from torch import nn
from torch.utils.data import DataLoader, Dataset

CLASSES = ["no-damage", "minor-damage", "major-damage", "destroyed"]
MODEL = "resnet18.a1_in1k"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def checked_manifest(root, digest):
    path = Path(root) / "manifest.json"
    if sha(path) != digest:
        raise ValueError("Frozen manifest hash mismatch")
    manifest = json.loads(path.read_text())
    if manifest["classes"] != CLASSES:
        raise ValueError("Unexpected damage taxonomy")
    events, tiles, ids, hashes = {}, {}, set(), {}
    for row in manifest["samples"]:
        if row["id"] in ids or row["split"] not in ("train", "val", "test") or row["class"] not in range(4):
            raise ValueError("Duplicate observation or unexpected label/split")
        ids.add(row["id"])
        for value, mapping in ((row["event"], events), (row["tile"], tiles)):
            if value in mapping and mapping[value] != row["split"]:
                raise ValueError("Event or source tile crosses splits")
            mapping[value] = row["split"]
        for value in row["image_sha256"].values():
            if value in hashes and hashes[value] != row["split"]:
                raise ValueError("Exact crop image crosses splits")
            hashes[value] = row["split"]
    return manifest


def unpack(archive, root, digest, final=False):
    root = Path(root)
    with tarfile.open(archive, "r:gz") as source:
        raw = source.extractfile("manifest.json").read()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("Archive manifest hash differs")
        manifest = json.loads(raw)
        allowed = {"manifest.json"}
        for row in manifest["samples"]:
            if final or row["split"] in ("train", "val"):
                allowed.update(row["images"].values())
        for member in source:
            if member.name not in allowed:
                continue
            target = (root / member.name).resolve()
            if not target.is_relative_to(root.resolve()) or not member.isfile():
                raise ValueError("Unsafe archive member")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source.extractfile(member).read())
    return sum(row["split"] == "test" for row in manifest["samples"]) if final else 0


class Crops(Dataset):
    def __init__(self, root, manifest, split, augment=False):
        self.root, self.augment = Path(root), augment
        self.rows = [row for row in manifest["samples"] if row["split"] == split]
        self.mean = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1)
        self.std = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)
        for row in self.rows:
            for phase, relative in row["images"].items():
                path = (self.root / relative).resolve()
                if not path.is_relative_to(self.root.resolve()) or sha(path) != row["image_sha256"][phase]:
                    raise ValueError("Prepared crop missing, unsafe or corrupted")

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index):
        row = self.rows[index]
        flip = self.augment and random.random() < 0.5
        images = []
        for phase in ("pre", "post"):
            with Image.open(self.root / row["images"][phase]) as handle:
                array = np.asarray(handle.convert("RGB"), dtype=np.float32).copy() / 255
            image = torch.from_numpy(array).permute(2, 0, 1)
            if flip:
                image = image.flip(2)
            images.append((image - self.mean) / self.std)
        return torch.stack(images), row["class"], index


class DamageNet(nn.Module):
    def __init__(self, method, pretrained=True):
        super().__init__()
        if method not in ("post", "paired"):
            raise ValueError("Undeclared input method")
        self.method = method
        self.encoder = timm.create_model(MODEL, pretrained=pretrained, num_classes=0)
        features = self.encoder.num_features * (3 if method == "paired" else 1)
        self.head = nn.Sequential(nn.Linear(features, 128), nn.ReLU(), nn.Dropout(0.2), nn.Linear(128, 4))

    def forward(self, images):
        if self.method == "post":
            features = self.encoder(images[:, 1])
        else:
            b, _, c, h, w = images.shape
            before, after = self.encoder(images.reshape(b * 2, c, h, w)).reshape(b, 2, -1).unbind(1)
            features = torch.cat((before, after, (after - before).abs()), dim=1)
        return self.head(features)


def metrics(truth, predictions):
    cm = np.zeros((4, 4), dtype=int)
    for actual, predicted in zip(truth, predictions):
        cm[int(actual), int(predicted)] += 1
    per_class = {}
    for i, name in enumerate(CLASSES):
        tp, support, called = int(cm[i, i]), int(cm[i].sum()), int(cm[:, i].sum())
        precision, recall = tp / called if called else 0.0, tp / support if support else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_class[name] = {
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "support": support,
            "predicted_count": called,
            "true_positive": tp,
        }
    return {
        "samples": int(cm.sum()),
        "accuracy": float(np.trace(cm) / cm.sum()),
        "macro_f1": float(np.mean([row["f1"] for row in per_class.values()])),
        "per_class": per_class,
        "confusion_rows_truth_columns_prediction": cm.tolist(),
        "classes": CLASSES,
    }


def evaluate(model, loader, device):
    model.eval()
    truth, probabilities, indices = [], [], []
    with torch.inference_mode():
        for images, labels, row_indices in loader:
            values = model(images.to(device)).softmax(dim=1).cpu().numpy()
            truth.extend(labels.tolist())
            probabilities.extend(values.tolist())
            indices.extend(row_indices.tolist())
    predicted = np.argmax(probabilities, axis=1).tolist()
    examples = [
        {
            **loader.dataset.rows[i],
            "truth": CLASSES[t],
            "prediction": CLASSES[p],
            "confidence": float(max(values)),
            "probabilities": values,
        }
        for i, t, p, values in zip(indices, truth, predicted, probabilities)
    ]
    return metrics(truth, predicted), examples


def binary_damage(score):
    """Predeclared collapse: every non-no-damage class is damage; no fitted cutoff."""
    matrix = np.asarray(score["confusion_rows_truth_columns_prediction"])
    tn, fp = int(matrix[0, 0]), int(matrix[0, 1:].sum())
    fn, tp = int(matrix[1:, 0].sum()), int(matrix[1:, 1:].sum())
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return {
        "damage_support": tp + fn,
        "undamaged_support": tn + fp,
        "precision": precision,
        "recall": recall,
        "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0.0,
        "accuracy": (tp + tn) / (tp + tn + fp + fn),
        "balanced_accuracy": (recall + (tn / (tn + fp) if tn + fp else 0.0)) / 2,
        "true_positive": tp,
        "false_positive": fp,
        "false_negative": fn,
        "true_negative": tn,
        "rule": "Any non-no-damage argmax class; no fitted threshold",
    }


def trial(root, output, method, seed, manifest_sha, smoke=False):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.set_num_threads(8)
    if not smoke and not torch.cuda.is_available():
        raise ValueError("Full training requires CUDA")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    manifest = checked_manifest(root, manifest_sha)
    output = Path(output)
    if (output / "validation.json").exists() or (output / "model.pt").exists():
        raise ValueError("Refusing to replace completed trial")
    output.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    train = Crops(root, manifest, "train", augment=True)
    val = Crops(root, manifest, "val")
    if smoke:
        train.rows = train.rows[:8]
        val.rows = val.rows[:8]
    generator = torch.Generator().manual_seed(seed)
    loader = DataLoader(train, batch_size=64, shuffle=True, num_workers=4 if not smoke else 0, generator=generator)
    val_loader = DataLoader(val, batch_size=128, num_workers=4 if not smoke else 0)
    model = DamageNet(method, pretrained=not smoke).to(device)
    counts = np.bincount([row["class"] for row in train.rows], minlength=4)
    weights = torch.tensor(1 / np.maximum(counts, 1), dtype=torch.float32, device=device)
    weights /= weights.mean()
    criterion = nn.CrossEntropyLoss(weight=weights)
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-4, weight_decay=1e-3)
    history, best_state, best_f1, best_epoch = [], None, -1.0, -1
    for epoch in range(1 if smoke else 20):
        model.train()
        loss_sum, seen = 0.0, 0
        for images, labels, _ in loader:
            optimizer.zero_grad(set_to_none=True)
            loss = criterion(model(images.to(device)), labels.to(device))
            loss.backward()
            optimizer.step()
            loss_sum += float(loss.item()) * len(labels)
            seen += len(labels)
        score, _ = evaluate(model, val_loader, device)
        history.append(
            {
                "epoch": epoch + 1,
                "train_loss": loss_sum / seen,
                "validation_accuracy": score["accuracy"],
                "validation_macro_f1": score["macro_f1"],
            }
        )
        print(f"{method} seed{seed} epoch{epoch + 1}: valF1={score['macro_f1']:.4f}", flush=True)
        if score["macro_f1"] > best_f1:
            best_f1, best_epoch = score["macro_f1"], epoch + 1
            best_state = {name: value.detach().cpu().clone() for name, value in model.state_dict().items()}
        if epoch + 1 - best_epoch >= 5:
            break
    model.load_state_dict(best_state)
    score, examples = evaluate(model, val_loader, device)
    checkpoint = output / "model.pt"
    torch.save(
        {"state_dict": best_state, "method": method, "seed": seed, "classes": CLASSES, "manifest_sha256": manifest_sha},
        checkpoint,
    )
    majority = int(np.argmax(counts))
    baseline = metrics([row["class"] for row in val.rows], [majority] * len(val))
    report = {
        "setup": {
            "method": method,
            "seed": seed,
            "smoke": smoke,
            "dataset_manifest_sha256": manifest_sha,
            "fresh_test_evaluated": False,
            "test_images_opened": 0,
            "model": MODEL,
            "gpu": torch.cuda.get_device_name(0) if device == "cuda" else None,
            "device": device,
            "seconds": round(time.monotonic() - started, 3),
            "best_epoch": best_epoch,
            "epochs_completed": len(history),
            "batch_size": 64,
            "precision": "float32",
            "torch_version": str(torch.__version__),
            "timm_version": str(timm.__version__),
            "loss": "train inverse-frequency cross entropy",
            "selection": "validation macro F1, patience5",
            "train_examples": len(train),
            "validation_examples": len(val),
            "train_counts": counts.tolist(),
        },
        "validation_metrics": score,
        "validation_examples": examples,
        "history": history,
        "majority_validation": baseline,
        "checkpoint_sha256": sha(checkpoint),
    }
    (output / "validation.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def final(root, output, selection_path, selected_checkpoint, baseline_checkpoint):
    selection = json.loads(Path(selection_path).read_text())
    if not selection.get("frozen"):
        raise ValueError("Final requires frozen selection")
    manifest = checked_manifest(root, selection["dataset_manifest_sha256"])
    for path, digest in (
        (selected_checkpoint, selection["checkpoint_sha256"]),
        (baseline_checkpoint, selection["baseline_checkpoint_sha256"]),
    ):
        if sha(path) != digest:
            raise ValueError("Frozen checkpoint mismatch")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    marker = output / "once_marker.json"
    with marker.open("x") as handle:
        json.dump({"selection_sha256": sha(selection_path)}, handle)
    started = time.monotonic()
    dataset = Crops(root, manifest, "test")
    loader = DataLoader(dataset, batch_size=128, num_workers=4)
    results = {}
    for label, path in (("selected", selected_checkpoint), ("post_baseline", baseline_checkpoint)):
        checkpoint = torch.load(path, map_location="cpu", weights_only=True)
        if checkpoint["manifest_sha256"] != selection["dataset_manifest_sha256"]:
            raise ValueError("Model trained on another manifest")
        model = DamageNet(checkpoint["method"], pretrained=False).cuda()
        model.load_state_dict(checkpoint["state_dict"])
        score, examples = evaluate(model, loader, "cuda")
        score["binary_any_damage"] = binary_damage(score)
        results[label] = {"test_metrics": score, "examples": examples}
        del model
    train_labels = [row["class"] for row in manifest["samples"] if row["split"] == "train"]
    majority = int(np.argmax(np.bincount(train_labels, minlength=4)))
    results["majority"] = metrics([row["class"] for row in dataset.rows], [majority] * len(dataset))
    results["majority"]["binary_any_damage"] = binary_damage(results["majority"])
    results["setup"] = {
        "selection_sha256": sha(selection_path),
        "dataset_manifest_sha256": selection["dataset_manifest_sha256"],
        "gpu": torch.cuda.get_device_name(0),
        "seconds": round(time.monotonic() - started, 3),
        "test_events": ["palu-tsunami", "mexico-earthquake"],
        "test_images_opened": len(dataset) * 2,
        "test_examples": len(dataset),
        "evaluation": "once-only frozen selection and predeclared post-only seed0 baseline",
    }
    (output / "metrics.json").write_text(json.dumps(results, indent=2) + "\n")
    return results
