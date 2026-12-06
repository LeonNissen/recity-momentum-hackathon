"""Package georeferenced public aerial imagery on retained surfaces only."""

import hashlib
from pathlib import Path
from io import BytesIO
import json

import numpy as np
from PIL import Image


class Aerial:
    def __init__(self, source, origin):
        region = Path(__file__).resolve().parents[2] / "data/model3d/seattle-region"
        self.landscape = json.loads(region.with_suffix(".json").read_text())
        image = region.with_suffix(".jpg").read_bytes()
        self.landscape["sha256"] = hashlib.sha256(image).hexdigest()
        self.region = np.subtract(self.landscape["bounds"], list(origin) * 2), image
        details = {}
        self.tiles = {}
        record = source / "imagery.json"
        if not record.exists():
            return
        data = json.loads(record.read_text())
        for name in ("centre", "city"):
            layer = data["layers"].get(name)
            if not layer:
                continue
            with Image.open(source / layer["file"]) as photo:
                photo.thumbnail((4096, 4096), Image.Resampling.LANCZOS)
                buffer = BytesIO()
                photo.save(buffer, format="JPEG", quality=93)
                details[name] = dict(
                    pixels=photo.size,
                    bounds=layer["extent_model_m"],
                    sha256=hashlib.sha256(buffer.getvalue()).hexdigest(),
                )
            self.tiles[name] = layer["extent_model_m"], buffer.getvalue()
        self.credit = dict(source=data["source"], dates=data["flight_dates"], layers=details)

    def apply(self, emit, name, v, f, color):
        # Use the sharper image wherever all three vertices are covered;
        # triangles crossing that boundary use the enclosing city photograph.
        f = np.asarray(f).reshape(-1, 3)
        for region, (bounds, _) in self.tiles.items():
            if not len(f):
                return
            x0, y0, x1, y1 = bounds
            valid = (v[:, 0] >= x0) & (v[:, 0] <= x1) & (v[:, 1] >= y0) & (v[:, 1] <= y1)
            keep = valid[f].all(1)
            uv = np.c_[(v[:, 0] - x0) / (x1 - x0), (y1 - v[:, 1]) / (y1 - y0)]
            emit(name, v, f[keep], 0xFFFFFF, uv=uv, photo=region)
            f = f[~keep]
        if len(f):
            emit(name, v, f, color)
