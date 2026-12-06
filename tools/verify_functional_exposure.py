"""Independently check saved non-bridge exposure by geometry/cell intersection, without rasterizing sites.

Run: uv run python tools/verify_functional_exposure.py
This checks spatial flags, not inventory completeness, facility damage or the bridge grouping assumption.
"""

import json
import sys
from pathlib import Path

import numpy as np
import rasterio
from shapely.geometry import shape, box

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "tools"))
import citybench  # noqa: E402

idx = citybench.files_by_call_id(root)
city = next(c for c in citybench.CITIES if c["key"] == "seattle")
bands, _, _, _, _ = citybench.load_city(city, root, idx)
with rasterio.open(root / idx[city["grids"][0]]["files"][0]["path"]) as src:
    t = src.transform
inside = np.isfinite(bands["population"])
facilities = json.loads((root / "data/functional-exposure/facilities.geojson").read_text())["features"]
checked, mismatches = 0, []
for feature in facilities:
    p = feature["properties"]
    if p["class"] == "bridge":
        continue
    g = shape(feature["geometry"])
    west, south, east, north = g.bounds
    c0, c1 = max(0, int(np.floor((west-t.c)/t.a))), min(inside.shape[1], int(np.floor((east-t.c)/t.a))+1)
    r0, r1 = max(0, int(np.floor((t.f-north)/-t.e))), min(inside.shape[0], int(np.floor((t.f-south)/-t.e))+1)
    for h, b in citybench.ZONE_BANDS.items():
        hit = False
        for row in range(r0, r1):
            for col in range(c0, c1):
                if inside[row, col] and bands[b][row, col] > citybench.TOUCHED:
                    x0, y0 = t * (col, row)
                    x1, y1 = t * (col+1, row+1)
                    hit |= g.intersects(box(x0, y1, x1, y0))
        checked += 1
        if bool(hit) != p["today"]["hazards"][h]["exposed"]:
            mismatches.append((feature["id"], h))
print(json.dumps({"independent_shapely_cell_intersections": checked, "mismatches": mismatches}))
assert not mismatches
