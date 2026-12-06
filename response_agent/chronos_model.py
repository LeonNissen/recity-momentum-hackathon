"""Zero-shot forecast with amazon/chronos-bolt-small, run in its own process.

LightGBM and PyTorch each bring an OpenMP runtime; loaded into one process on macOS the first
Chronos call hung at 0% CPU (seen 5 December). So forecast.py calls this file as a subprocess:

    python chronos_model.py <contexts.npy> <out.npy> <prediction_length>

contexts.npy: float32, shape (n, context_length). out.npy: the median forecast, shape (n, prediction_length).
"""

import sys

import numpy as np
import torch
from chronos import ChronosBoltPipeline

MODEL = "amazon/chronos-bolt-small"


def main(context_file: str, out_file: str, length: int, batch: int = 256) -> None:
    contexts = np.load(context_file)
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    pipeline = ChronosBoltPipeline.from_pretrained(MODEL, device_map=device)
    out = np.empty((len(contexts), length), dtype="float32")
    for start in range(0, len(contexts), batch):
        chunk = torch.tensor(contexts[start : start + batch])
        _, median = pipeline.predict_quantiles(chunk, prediction_length=length, quantile_levels=[0.5])
        out[start : start + batch] = median.numpy()
    np.save(out_file, out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]))
