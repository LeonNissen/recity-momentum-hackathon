"""Make a constellation of actual benchmark grid masks, with no invented scores."""

import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PRIMARY = ROOT.parents[2] if ROOT.parent.name == "worktrees" else ROOT
sys.path.insert(0, str(ROOT / "tools"))
from citybench import CITIES, files_by_call_id, read_grid  # noqa: E402


def main():
    roster = json.loads((ROOT / "data/citybench/cities.json").read_text())["cities"]
    configs = {city["key"]: city for city in CITIES}
    index = files_by_call_id(ROOT)
    canvas = np.zeros((1080, 1920, 3), dtype=np.uint8)
    canvas[:] = [7, 25, 31]
    for i, city in enumerate(roster):
        config = configs[city["key"]]
        source = ROOT / index[config["grids"][0]]["files"][0]["path"]
        bands, transform, _ = read_grid(source)
        mask = np.isfinite(bands["population"]) & (bands["population"] > 0)
        yy, xx = np.where(mask)
        mask = mask[yy.min() : yy.max() + 1, xx.min() : xx.max() + 1]
        latitude = transform.f + (yy.min() + yy.max()) / 2 * transform.e
        aspect = mask.shape[1] / mask.shape[0] * abs(transform.a / transform.e) * math.cos(math.radians(latitude))
        height = min(100, int(240 / aspect))
        width = min(240, int(height * aspect))
        sample = mask[
            np.linspace(0, mask.shape[0] - 1, height).astype(int)[:, None],
            np.linspace(0, mask.shape[1] - 1, width).astype(int)[None, :],
        ]
        x, y = 100 + i % 5 * 365 + (240 - width) // 2, 85 + i // 5 * 165
        tile = canvas[y : y + height, x : x + width]
        tile[sample] = [55, 225, 251]
    out = PRIMARY / "runs/film/v2-cities.png"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgb24",
            "-video_size",
            "1920x1080",
            "-i",
            "-",
            "-frames:v",
            "1",
            str(out),
        ],
        input=canvas.tobytes(),
        check=True,
    )
    print(out)


if __name__ == "__main__":
    main()
