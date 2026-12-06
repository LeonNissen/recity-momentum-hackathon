"""Bounded synthetic ResNet-18 training-throughput comparison; no quality evaluation."""

from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import tempfile
import time

import modal

HERE = Path(__file__).resolve().parent
GPUS = ("T4", "L4", "H100")
RATES = {"T4": 0.54, "L4": 0.74, "H100": 4.29}
CPU_HOURLY = 4 * 0.0473
MEMORY_HOURLY = 8 * 0.008
app = modal.App("momentum-landuse-gpu-benchmark")
image = modal.Image.debian_slim(python_version="3.12")
if modal.is_local():
    requirements = subprocess.check_output(
        ["uv", "export", "--project", str(HERE.parent), "--frozen", "--no-hashes", "--no-header"], text=True)
    path = Path(tempfile.gettempdir()) / "momentum-gpu-benchmark-requirements.txt"
    path.write_text(requirements)
    image = image.pip_install_from_requirements(str(path))


@app.function(image=image, cpu=4, memory=8192, timeout=180, retries=0, max_containers=1)
def benchmark(requested_gpu: str):
    import timm
    import torch

    total_start = time.monotonic()
    torch.set_num_threads(4)
    torch.manual_seed(0)
    if not torch.cuda.is_available():
        raise RuntimeError("Requested GPU has no CUDA device")
    model = timm.create_model("resnet18.a1_in1k", pretrained=False, num_classes=5).cuda().train()
    optimiser = torch.optim.AdamW(model.parameters(), lr=1e-4, weight_decay=1e-3)
    x = torch.randn(32, 3, 224, 224, device="cuda")
    y = torch.arange(32, device="cuda") % 5

    def step():
        optimiser.zero_grad()
        loss = torch.nn.functional.cross_entropy(model(x), y)
        loss.backward()
        optimiser.step()

    for _ in range(20):
        step()
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    began = time.monotonic()
    for _ in range(100):
        step()
    torch.cuda.synchronize()
    seconds = time.monotonic() - began
    hourly = RATES[requested_gpu] + CPU_HOURLY + MEMORY_HOURLY
    return {"requested_gpu": requested_gpu, "actual_gpu": torch.cuda.get_device_name(0),
            "torch_version": str(torch.__version__), "timm_version": str(timm.__version__),
            "model": "resnet18.a1_in1k", "pretrained": False, "precision": "float32",
            "parameters": sum(p.numel() for p in model.parameters()), "batch": 32, "input_shape": [32, 3, 224, 224],
            "warmup_steps": 20, "timed_steps": 100, "timed_seconds": seconds,
            "steps_per_second": 100 / seconds, "images_per_second": 3200 / seconds,
            "function_seconds": time.monotonic() - total_start,
            "peak_allocated_bytes": torch.cuda.max_memory_allocated(),
            "peak_reserved_bytes": torch.cuda.max_memory_reserved(),
            "tf32_matmul_allowed": torch.backends.cuda.matmul.allow_tf32,
            "tf32_cudnn_allowed": torch.backends.cudnn.allow_tf32,
            "gpu_hourly_usd": RATES[requested_gpu], "estimated_total_hourly_usd": hourly,
            "estimated_compute_usd_per_1000_steps": seconds * 10 * hourly / 3600,
            "status": "complete"}


@app.local_entrypoint()
def main():
    destination = HERE / "results/parallel/gpu_benchmark.json"
    previous = json.loads(destination.read_text()) if destination.exists() else None
    if previous and any(row["status"] == "complete" for row in previous["results"]):
        raise ValueError("Completed benchmark result exists; do not overwrite it")
    began = time.monotonic()
    calls, results = [], []
    for gpu in GPUS:
        try:
            calls.append((gpu, benchmark.with_options(gpu=gpu).spawn(gpu)))
        except Exception as error:
            results.append({"requested_gpu": gpu, "status": "unavailable", "error": str(error)})
    for gpu, call in calls:
        try:
            results.append(call.get())
        except Exception as error:
            results.append({"requested_gpu": gpu, "status": "inconclusive", "error": str(error)})
    report = {"app_id": app.app_id, "observed_utc": datetime.now(timezone.utc).isoformat(),
              "end_to_end_seconds": time.monotonic() - began,
              "protocol": "Synthetic on-device FP32 data; training forward/backward/AdamW; no loading or quality measurement",
              "limits": {"gpu_types": list(GPUS), "calls_per_type": 1, "timeout_seconds": 180, "retries": 0,
                         "max_containers_per_type": 1,
                         "specified_execution_compute_upper_bound_usd": sum(RATES[g] + CPU_HOURLY + MEMORY_HOURLY for g in GPUS) * 180 / 3600},
              "rates_source": "modal billing rates, 5 December 2026; estimates exclude image builds/storage/egress",
              "quality": "NOT EVALUATED: synthetic throughput only",
              "previous_inconclusive_attempt": previous,
              "results": results}
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    raise SystemExit("Use modal run bonus_model/landuse/gpu_benchmark.py")
