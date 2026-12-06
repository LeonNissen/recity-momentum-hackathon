"""Preregistered 1.5B zero-shot comparison, separate from immutable primary fine-tunes."""

import json
from pathlib import Path
import time

import numpy as np

from hazard_ml.timeseries_scale import data, train

HERE = Path(__file__).resolve().parent


def pipeline():
    from chronos import Chronos3Pipeline
    model = data.json_read(HERE / "aux_protocol.json")["model"]
    return Chronos3Pipeline.from_pretrained(model["id"], revision=model["revision"], device_map="cuda")


def preflight(base, output):
    import torch
    _, _, frames = data.series_frames(base, final=True)  # Prior files stop in2025: development only.
    model = pipeline()
    report = {"smoke": True, "quality": "INCONCLUSIVE", "fresh_test_opened": False,
              "aux_protocol_sha256": data.sha(HERE / "aux_protocol.json"), "parameters": sum(p.numel() for p in model.model.parameters()),
              "gpu": torch.cuda.get_device_name(), "throughput": {}}
    for study, frame in frames.items():
        origins = frame.index[data.common_mask(frame, "val")][:100]
        started = time.monotonic()
        predictions = train.infer(model, frame, origins, model3=True)
        torch.cuda.synchronize()
        if not np.isfinite(predictions).all():
            raise ValueError("Nonfinite large-model smoke predictions")
        report["throughput"][study] = {"origins": len(origins), "seconds": time.monotonic() - started}
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    (output / "preflight.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def final_study(root, run, study):
    import torch
    root, run = Path(root), Path(run)
    protocol = data.json_read(HERE / "aux_protocol.json")
    selection = data.json_read(run / "selection.json")
    if (not selection.get("frozen") or selection["protocol_sha256"] != protocol["primary_protocol_sha256"]
            or selection["dataset_manifest_sha256"] != protocol["dataset_manifest_sha256"]
            or data.sha(root / "manifest.json") != protocol["dataset_manifest_sha256"]):
        raise ValueError("Auxiliary evaluation requires matching frozen primary selection/data")
    marker = run / f"chronos3_large_{study}.final-started.json"
    with marker.open("x") as handle:
        json.dump({"aux_protocol_sha256": data.sha(HERE / "aux_protocol.json"),
                   "selection_sha256": data.sha(run / "selection.json"), "before_fresh_test_read": True}, handle)
    started = time.monotonic()
    _, _, frames = data.series_frames(root, final=True)
    frame = frames[study]
    origins = frame.index[data.common_mask(frame, "test")]
    output = run / "aux_final" / study
    output.mkdir(parents=True, exist_ok=False)
    model = pipeline()
    result = {"study": study, "aux_protocol_sha256": data.sha(HERE / "aux_protocol.json"),
              "selection_sha256": data.sha(run / "selection.json"), "gpu": torch.cuda.get_device_name(),
              "parameters": sum(p.numel() for p in model.model.parameters()), "trained_here": False,
              "model": train.score(frame, origins, train.infer(model, frame, origins, model3=True), study, output, "chronos3_large_zero_shot")}
    result["seconds"] = time.monotonic() - started
    (output / "metrics.json").write_text(json.dumps(result, indent=2) + "\n")
    return result
