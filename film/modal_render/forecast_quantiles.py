"""Recover missing native quantiles for one frozen historical film example; no fit."""

import json
from pathlib import Path
import sys

import modal

if modal.is_local():
    ROOT = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(ROOT))
    from hazard_ml.extreme_water.modal_job import image, volume, CACHE
else:
    image = modal.Image.debian_slim()
    volume = modal.Volume.from_name("momentum-seattle-extreme-water-v2")
    CACHE = {"HF_HOME": "/volume/hf-cache", "HF_HUB_CACHE": "/volume/hf-cache/hub"}

app = modal.App("momentum-film-forecast-quantiles-c")


@app.function(image=image, volumes={"/volume": volume}, env=CACHE, gpu="H100", cpu=8,
              memory=16384, timeout=300, retries=0, max_containers=1, scaledown_window=2)
def extract():
    import sys
    import time
    sys.path.insert(0, "/root/project")
    import pandas as pd
    import torch
    from hazard_ml.extreme_water import history

    torch.set_num_threads(8)
    started = time.monotonic()
    volume.reload()
    root = Path("/volume/data")
    run = Path("/volume/runs/historical-pre2022-v1")
    history.verify_protocol(root)
    selection = history.read(run / "selection.json")
    checkpoint = run / "trials" / selection["neural"]["trial"] / "checkpoint"
    assert history.directory_sha(checkpoint) == selection["neural"]["checkpoint_sha256"]
    frame = history.series_frame(history.raw_frame(root, 2022))
    origin = pd.Timestamp("2022-12-27 11:00:00+00:00")
    model = history.pipeline(checkpoint)
    output = model.predict(history.origin_inputs(frame, pd.DatetimeIndex([origin])),
                           prediction_length=25, context_length=512, batch_size=256,
                           cross_learning=False)[0][0]
    rows = []
    for hour in range(25):
        target = origin + pd.Timedelta(hours=hour)
        addback = float(frame.loc[target, "addback"])
        row = {"hour": hour, "target_utc": str(target)}
        for q in (.1, .5, .9):
            row[f"q{q}"] = float(output[model.quantiles.index(q), hour].float().cpu()) + addback
        assert row["q0.1"] <= row["q0.5"] <= row["q0.9"]
        rows.append(row)
    comparisons = []
    for file, key in (("chronos2_finetuned", "q0.5"), ("chronos2_native_q90", "q0.9")):
        saved = pd.read_csv(run / "year-2022" / f"{file}.csv.gz", index_col=0)
        saved.index = pd.to_datetime(saved.index, utc=True)
        for hour in (1, 6, 24):
            value = float(saved.loc[origin, f"prediction_h{hour}"])
            delta = abs(rows[hour][key] - value)
            assert delta < .001, (file, hour, delta)
            comparisons.append({"file": file, "hour": hour, "saved": value,
                                "extracted": rows[hour][key], "absolute_delta_m": delta})
    return {"origin_utc": str(origin), "history_cutoff_utc": str(origin-pd.Timedelta(hours=1)),
            "checkpoint_sha256": selection["neural"]["checkpoint_sha256"],
            "selection_sha256": history.sha(run/"selection.json"),
            "data_manifest_sha256": history.sha(root/"manifest.json"),
            "protocol_sha256": history.sha(history.HERE/"historical_protocol.json"),
            "quantiles": rows, "saved_prediction_checks": comparisons,
            "wall_seconds": time.monotonic()-started,
            "boundary": "Retrospective extraction from unchanged historical checkpoint; no fit, no selection, no live system, no response-agent connection",
            "band": "Native q0.1 to q0.9, not calibrated coverage or an event probability"}


@app.local_entrypoint()
def main(out: str, max_cost: float = .5):
    # Same authorised H100/CPU rate basis as film/modal_render/app.py
    ceiling = 300*(4.29+8*.0473+16*.008)/3600
    if ceiling > max_cost:
        raise ValueError(f"Compute ceiling {ceiling:.4f} exceeds max-cost")
    path = Path(out)
    if path.exists():
        raise FileExistsError(path)
    result = extract.remote()
    result.update(app_id=app.app_id, compute_ceiling_usd=ceiling)
    path.write_text(json.dumps(result, indent=2)+"\n")
    print(path)
