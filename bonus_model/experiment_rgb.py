"""RGB-only pretrained encoder experiment; does not change the production model outputs."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import segmentation_models_pytorch as smp
import torch
import torch.nn.functional as F

from common import CITIES, CLASSES, IGNORE, LABEL_YEAR, MANIFEST, REPO, YEARS, read_labels, read_scene
from train import CLASS_WEIGHTS, CROP, LR, augment, score, standardise


def fit(train, device, seed, steps, batch):
    torch.manual_seed(seed)
    gen = torch.Generator().manual_seed(seed)
    model = smp.Unet(encoder_name="tu-resnet18.a1_in1k", encoder_weights="imagenet", classes=len(CLASSES)).to(device)
    optimiser = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.OneCycleLR(optimiser, LR, total_steps=steps)
    weights = torch.tensor(CLASS_WEIGHTS, device=device)
    images = [torch.from_numpy(x) for x, _ in train]
    labels = [torch.from_numpy(y.astype("int64")) for _, y in train]
    model.train()
    for step in range(steps):
        xs, ys = [], []
        for _ in range(batch):
            i = int(torch.randint(0, len(images), (1,), generator=gen))
            h, w = labels[i].shape
            r = int(torch.randint(0, h - CROP, (1,), generator=gen))
            c = int(torch.randint(0, w - CROP, (1,), generator=gen))
            xs.append(images[i][:, r:r + CROP, c:c + CROP])
            ys.append(labels[i][r:r + CROP, c:c + CROP])
        x, y = augment(torch.stack(xs), torch.stack(ys), gen)
        loss = F.cross_entropy(model(x.to(device)), y.to(device), weight=weights, ignore_index=IGNORE)
        optimiser.zero_grad()
        loss.backward()
        optimiser.step()
        scheduler.step()
        if step % 300 == 0 or step == steps - 1:
            print(f"  step {step} loss {loss.item():.4f}", flush=True)
    return model


@torch.no_grad()
def predict(model, x, device):
    model.eval()
    h, w = x.shape[1:]
    t = F.pad(torch.from_numpy(x)[None], (0, (-w) % 32, 0, (-h) % 32), mode="reflect").to(device)
    probs = (model(t).softmax(1) + model(t.flip(-1)).softmax(1).flip(-1)) / 2
    return probs[0, :, :h, :w].cpu().numpy().argmax(0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cities", nargs="+", choices=list(CITIES), default=list(CITIES))
    parser.add_argument("--seeds", nargs="+", type=int, default=[0, 1, 2])
    parser.add_argument("--steps", type=int, default=1500)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    device = "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu"
    manifest = json.loads(MANIFEST.read_text())
    labels = {c: read_labels(REPO / manifest[c]["labels"]["file"])[0] for c in CITIES}
    images = {c: standardise(read_scene(c, LABEL_YEAR)) for c in CITIES}
    args.out.mkdir(parents=True, exist_ok=True)
    for city in args.cities:
        for seed in args.seeds:
            target = args.out / f"{city}_seed{seed}.json"
            if target.exists():
                raise SystemExit(f"Refusing to overwrite {target}")
            start = time.time()
            print(f"{city} seed {seed}", flush=True)
            model = fit([(images[c], labels[c]) for c in CITIES if c != city], device, seed, args.steps, args.batch)
            years = {}
            for year in YEARS:
                rgb = read_scene(city, year)
                pred = predict(model, standardise(rgb), device)
                years[year] = score(pred, labels[city], rgb.sum(0) > 0)
                print(f"  {year} accuracy {years[year]['accuracy']:.3f}, built F1 {years[year]['built_f1']:.3f}", flush=True)
            result = {"city": city, "seed": seed, "device": device, "steps": args.steps, "batch": args.batch,
                      "encoder": "timm/resnet18.a1_in1k", "input": "RGB", "seconds": round(time.time() - start),
                      "years": years}
            target.write_text(json.dumps(result, indent=1) + "\n")


if __name__ == "__main__":
    main()
