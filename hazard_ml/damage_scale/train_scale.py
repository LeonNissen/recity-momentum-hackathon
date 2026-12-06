"""Larger pretrained models, new source tiles, validation selection and one final test."""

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

from base import CLASSES, DamageNet as LegacyNet, binary_damage, checked_manifest, metrics, sha

from spec import CONFIGS, MODEL_PINS, OLD_BASELINES


def extract_data(volume_root, destination, digest, splits=("train", "val")):
    volume_root, destination = Path(volume_root), Path(destination)
    manifest_path = volume_root / "data/manifest.json"
    if sha(manifest_path) != digest:
        raise ValueError("Frozen scale manifest differs")
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "manifest.json").write_bytes(manifest_path.read_bytes())
    manifest = checked_manifest(destination, digest)
    allowed = {name for row in manifest["samples"] if row["split"] in splits for name in row["images"].values()}
    materialised = set()
    for archive in manifest["shard_archives"]:
        path = volume_root / "data/shards" / archive["archive"]
        if sha(path) != archive["archive_sha256"]:
            raise ValueError("Prepared source archive changed")
        with tarfile.open(path, "r:gz") as source:
            for member in source:
                if member.name not in allowed:
                    continue
                target = (destination / member.name).resolve()
                if (
                    not member.isfile()
                    or not target.is_relative_to(destination.resolve())
                    or member.name in materialised
                ):
                    raise ValueError("Unsafe or duplicate archive image")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(source.extractfile(member).read())
                materialised.add(member.name)
    if materialised != allowed:
        raise ValueError("Missing image in frozen archive set")
    return manifest


class Crops(Dataset):
    def __init__(self, root, manifest, split, augment=False, size=224):
        self.root, self.augment, self.size = Path(root), augment, size
        self.rows = [row for row in manifest["samples"] if row["split"] == split]
        self.mean = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1)
        self.std = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)
        for row in self.rows:
            for phase, relative in row["images"].items():
                path = (self.root / relative).resolve()
                if not path.is_relative_to(self.root.resolve()) or sha(path) != row["image_sha256"][phase]:
                    raise ValueError("Prepared observation corrupted or unsafe")

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index):
        row = self.rows[index]
        flip = self.augment and random.random() < 0.5
        turn = random.randrange(4) if self.augment else 0
        values = []
        for phase in ("pre", "post"):
            with Image.open(self.root / row["images"][phase]) as handle:
                image = handle.convert("RGB")
                if image.size != (self.size, self.size):
                    image = image.resize((self.size, self.size), Image.Resampling.BICUBIC)
                array = np.asarray(image, dtype=np.float32).copy() / 255
            tensor = torch.from_numpy(array).permute(2, 0, 1)
            if flip:
                tensor = tensor.flip(2)
            if turn:
                tensor = torch.rot90(tensor, turn, (1, 2))
            values.append((tensor - self.mean) / self.std)
        return torch.stack(values), row["class"], index


class ScaleNet(nn.Module):
    def __init__(self, config, weights=None):
        super().__init__()
        values = CONFIGS[config]
        self.method = values["method"]
        options = {"pretrained_cfg_overlay": {"file": str(weights)}} if weights else {}
        self.encoder = timm.create_model(values["model"], pretrained=bool(weights), num_classes=0, **options)
        width = self.encoder.num_features * (3 if self.method == "paired" else 1)
        self.head = nn.Sequential(nn.Linear(width, 256), nn.ReLU(), nn.Dropout(0.2), nn.Linear(256, 4))

    def forward(self, images):
        if self.method == "post":
            features = self.encoder(images[:, 1])
        else:
            batch, _, channels, height, width = images.shape
            before, after = (
                self.encoder(images.reshape(batch * 2, channels, height, width)).reshape(batch, 2, -1).unbind(1)
            )
            features = torch.cat((before, after, (after - before).abs()), dim=1)
        return self.head(features)


def evaluate(model, loader, device="cuda", amp=True):
    model.eval()
    truth, probabilities, indices = [], [], []
    with torch.inference_mode():
        for images, labels, row_indices in loader:
            with torch.autocast(device_type=device, dtype=torch.bfloat16, enabled=amp):
                logits = model(images.to(device, non_blocking=True))
            values = logits.float().softmax(dim=1).cpu().tolist()
            truth.extend(labels.tolist())
            probabilities.extend(values)
            indices.extend(row_indices.tolist())
    predicted = np.argmax(probabilities, axis=1).tolist()
    examples = [
        {
            **loader.dataset.rows[i],
            "truth": CLASSES[actual],
            "prediction": CLASSES[guess],
            "confidence": max(values),
            "probabilities": values,
        }
        for i, actual, guess, values in zip(indices, truth, predicted, probabilities)
    ]
    score = metrics(truth, predicted)
    score["binary_any_damage"] = binary_damage(score)
    return score, examples


def train(root, output, config, seed, manifest_sha, weights, smoke=False):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.set_num_threads(8)
    if not smoke and not torch.cuda.is_available():
        raise ValueError("Full trial requires CUDA")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    manifest = checked_manifest(root, manifest_sha)
    output = Path(output)
    if (output / "validation.json").exists() or (output / "model.pt").exists():
        raise ValueError("Completed trial cannot be replaced")
    output.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    trainset, valset = Crops(root, manifest, "train", True), Crops(root, manifest, "val")
    if smoke:
        trainset.rows = trainset.rows[:4]
        valset.rows = valset.rows[:4]
    workers = 0 if smoke else 4
    loader = DataLoader(
        trainset,
        batch_size=64,
        shuffle=True,
        num_workers=workers,
        generator=torch.Generator().manual_seed(seed),
        pin_memory=not smoke,
        persistent_workers=bool(workers),
    )
    val_loader = DataLoader(
        valset, batch_size=64, num_workers=workers, pin_memory=not smoke, persistent_workers=bool(workers)
    )
    model = ScaleNet(config, weights=None if smoke else weights).to(device)
    parameters = sum(p.numel() for p in model.parameters())
    optimizer = torch.optim.AdamW(
        [{"params": model.encoder.parameters(), "lr": 1e-5}, {"params": model.head.parameters(), "lr": 3e-4}],
        weight_decay=0.01,
    )
    counts = np.bincount([row["class"] for row in trainset.rows], minlength=4)
    class_weights = torch.tensor(1 / np.sqrt(np.maximum(counts, 1)), dtype=torch.float32, device=device)
    class_weights /= class_weights.mean()
    criterion = nn.CrossEntropyLoss(weight=class_weights)
    history, best_f1, best_epoch, best_state, steps = [], -1.0, -1, None, 0
    for epoch in range(1 if smoke else 12):
        model.train()
        warmup = epoch < 2
        for parameter in model.encoder.parameters():
            parameter.requires_grad_(not warmup)
        if warmup:
            model.encoder.eval()
        loss_sum, seen = 0.0, 0
        for images, labels, _ in loader:
            optimizer.zero_grad(set_to_none=True)
            with torch.autocast(device_type=device, dtype=torch.bfloat16, enabled=not smoke):
                loss = criterion(model(images.to(device, non_blocking=True)), labels.to(device, non_blocking=True))
            if not bool(torch.isfinite(loss)):
                raise ValueError("Non-finite training loss")
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            steps += 1
            seen += len(labels)
            loss_sum += float(loss.item()) * len(labels)
            if steps >= (1 if smoke else 3000):
                break
        score, _ = evaluate(model, val_loader, device, amp=not smoke)
        history.append(
            {
                "epoch": epoch + 1,
                "optimizer_steps": steps,
                "train_loss": loss_sum / seen,
                "validation_macro_f1": score["macro_f1"],
                "validation_accuracy": score["accuracy"],
                "head_only_warmup": warmup,
            }
        )
        print(f"{config} seed{seed} epoch{epoch + 1} step{steps}: valF1={score['macro_f1']:.4f}", flush=True)
        if score["macro_f1"] > best_f1:
            best_f1, best_epoch = score["macro_f1"], epoch + 1
            best_state = {name: value.detach().cpu().clone() for name, value in model.state_dict().items()}
        if epoch + 1 - best_epoch >= 5 or steps >= (1 if smoke else 3000):
            break
    model.load_state_dict(best_state)
    score, examples = evaluate(model, val_loader, device, amp=not smoke)
    checkpoint = output / "model.pt"
    torch.save(
        {"state_dict": best_state, "config": config, "seed": seed, "manifest_sha256": manifest_sha, "classes": CLASSES},
        checkpoint,
    )
    report = {
        "setup": {
            "config": config,
            "seed": seed,
            "smoke": smoke,
            **CONFIGS[config],
            "dataset_manifest_sha256": manifest_sha,
            "fresh_test_evaluated": False,
            "test_images_opened": 0,
            "train_examples": len(trainset),
            "validation_examples": len(valset),
            "gpu": torch.cuda.get_device_name(0) if device == "cuda" else None,
            "gpu_memory_bytes": torch.cuda.get_device_properties(0).total_memory if device == "cuda" else None,
            "parameters": parameters,
            "precision": "bfloat16 autocast, float32 parameters",
            "epochs_completed": len(history),
            "best_epoch": best_epoch,
            "optimizer_steps": steps,
            "seconds": round(time.monotonic() - started, 3),
            "batch_size": 64,
            "encoder_lr": 1e-5,
            "head_lr": 3e-4,
            "weight_decay": 0.01,
            "warmup_epochs": 2,
            "class_weights": class_weights.cpu().tolist(),
            "loss": "inverse-square-root train-frequency CE",
            "torch_version": str(torch.__version__),
            "timm_version": str(timm.__version__),
            "pretrained_weight_sha256": sha(weights) if not smoke else None,
            "pretrained": MODEL_PINS[CONFIGS[config]["model"]],
        },
        "validation_metrics": score,
        "validation_examples": examples,
        "history": history,
        "checkpoint_sha256": sha(checkpoint),
    }
    (output / "validation.json").write_text(json.dumps(report, indent=1) + "\n")
    return report


def final(root, output, selection_path, selected_checkpoint, baseline_root):
    selection = json.loads(Path(selection_path).read_text())
    if not selection.get("frozen") or selection["old_baselines"] != OLD_BASELINES:
        raise ValueError("Final requires frozen selected model and fixed old baselines")
    manifest = checked_manifest(root, selection["dataset_manifest_sha256"])
    if sha(selected_checkpoint) != selection["checkpoint_sha256"]:
        raise ValueError("Selected checkpoint differs")
    paths = {
        name: Path(baseline_root) / "runs/xbd-cross-event-20261205" / values["trial"] / "model.pt"
        for name, values in OLD_BASELINES.items()
    }
    if any(sha(paths[name]) != values["sha256"] for name, values in OLD_BASELINES.items()):
        raise ValueError("Old baseline checkpoint changed")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    with (output / "once_marker.json").open("x") as handle:
        json.dump({"selection_sha256": sha(selection_path)}, handle)
    torch.set_num_threads(8)
    started = time.monotonic()
    dataset = Crops(root, manifest, "test")
    loader = DataLoader(dataset, batch_size=64, num_workers=4)
    state = torch.load(selected_checkpoint, map_location="cpu", weights_only=True)
    if state["manifest_sha256"] != selection["dataset_manifest_sha256"] or state["config"] != selection["config"]:
        raise ValueError("Selected checkpoint identity changed")
    model = ScaleNet(selection["config"]).cuda()
    model.load_state_dict(state["state_dict"])
    score, examples = evaluate(model, loader)
    results = {"selected": {"test_metrics": score, "examples": examples}}
    del model, state
    legacy_loader = DataLoader(Crops(root, manifest, "test", size=160), batch_size=128, num_workers=4)
    for name, path in paths.items():
        state = torch.load(path, map_location="cpu", weights_only=True)
        model = LegacyNet(state["method"], pretrained=False).cuda()
        model.load_state_dict(state["state_dict"])
        score, examples = evaluate(model, legacy_loader, amp=False)
        results[name] = {"test_metrics": score, "examples": examples}
        del model, state
    majority = int(
        np.argmax(np.bincount([r["class"] for r in manifest["samples"] if r["split"] == "train"], minlength=4))
    )
    results["majority"] = metrics([r["class"] for r in dataset.rows], [majority] * len(dataset))
    results["majority"]["binary_any_damage"] = binary_damage(results["majority"])
    results["setup"] = {
        "selection_sha256": sha(selection_path),
        "dataset_manifest_sha256": selection["dataset_manifest_sha256"],
        "gpu": torch.cuda.get_device_name(0),
        "test_examples": len(dataset),
        "test_events": ["palu-tsunami", "mexico-earthquake"],
        "seconds": round(time.monotonic() - started, 3),
        "evaluation": "Once-only frozen model; fresh source tiles, already-studied events; no Seattle validation",
    }
    (output / "metrics.json").write_text(json.dumps(results, indent=1) + "\n")
    return results
