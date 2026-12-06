"""Seal the larger experiment before any model quality results or final inference."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from spec import CONFIGS, MODEL_PINS, OLD_BASELINES


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    protocol = {
        "frozen": True,
        "frozen_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_manifest_sha256": hashlib.sha256(args.manifest.read_bytes()).hexdigest(),
        "counts": manifest["counts"],
        "configs": CONFIGS,
        "model_pins": MODEL_PINS,
        "seeds": [0, 1],
        "old_baselines": OLD_BASELINES,
        "selection": "max validation four-class macro F1; ties accuracy, config, seed",
        "training": {
            "input_size": 224,
            "batch_size": 64,
            "precision": "bfloat16 autocast, FP32 parameters",
            "max_epochs": 12,
            "max_optimizer_steps": 3000,
            "early_stopping_patience": 5,
            "warmup_head_only_epochs": 2,
            "encoder_lr": 1e-5,
            "head_lr": 3e-4,
            "weight_decay": 0.01,
            "loss": "inverse square root of training class frequency CE",
            "augment": "shared horizontal flip and 0/90/180/270degree rotation",
        },
        "compute": {
            "preferred_gpu": "H200",
            "capacity_fallback": "H100",
            "max_trial_containers": 8,
            "trial_timeout_seconds": 1800,
            "final_timeout_seconds": 600,
            "retries": 0,
            "cpu": 8,
            "memory_mib": 16384,
            "allocated_max_usd_including_failed_attempts": 35,
        },
        "reference": "xBD source damage masks, connected-region crops; external benchmark, no Seattle validation",
        "test_rule": "New tiles only from already-studied Palu/Mexico events; all495baseline tiles and exact source/crop hashes excluded; never test-based reselection",
        "development_disclosure": "Earlier1074test regions are now development evidence and motivated lower encoder LR, head warmup and less aggressive class weights. None is reused in this round.",
        "training_source_sha256": hashlib.sha256((Path(__file__).parent / "train_scale.py").read_bytes()).hexdigest(),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as handle:
        json.dump(protocol, handle, indent=2)
        handle.write("\n")
    print(
        json.dumps(
            {"protocol_sha256": hashlib.sha256(args.output.read_bytes()).hexdigest(), "counts": manifest["counts"]}
        )
    )


if __name__ == "__main__":
    main()
