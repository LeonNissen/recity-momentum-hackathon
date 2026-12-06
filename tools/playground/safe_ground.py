"""Count ground outside the hazard zones in a toolkit export_grid GeoTIFF (100 m cells).

Run: uv run --with rasterio python tools/playground/safe_ground.py <grid.tif>
The grid needs a population band and the hazards' in_zone bands. A cell is outside a zone
when that band's share is 0. Residents are the sum of the population band on those cells.
"""

from __future__ import annotations

import sys

import numpy as np
import rasterio


def main() -> None:
    with rasterio.open(sys.argv[1]) as src:
        data = src.read(masked=True)
        names = list(src.descriptions)
        bands = {name: data[index] for index, name in enumerate(names)}
        population = bands["population"].filled(0)
        inside = ~np.ma.getmaskarray(bands["population"])
        zones = {name: bands[name].filled(0) for name in names if name.endswith(":in_zone") or name == "flood_coast"}

        print(f"cells with a population value: {int(inside.sum()):,}, residents {population[inside].sum():,.0f}")
        for name, share in zones.items():
            out = inside & (share <= 0.001)
            print(f"outside {name}: {int(out.sum()):,} cells, {population[out].sum():,.0f} residents today")

        floods = [share for name, share in zones.items() if name.startswith("flood")]
        if floods:
            out = inside & (np.maximum.reduce(floods) <= 0.001)
            print(f"outside every flood zone: {int(out.sum()):,} cells, {population[out].sum():,.0f} residents today")
        out = inside & (np.maximum.reduce(list(zones.values())) <= 0.001)
        print(f"outside every exported zone: {int(out.sum()):,} cells, {population[out].sum():,.0f} residents today")

        candidates = np.where(out, population, -1)
        row, col = np.unravel_index(candidates.argmax(), candidates.shape)
        print(f"densest cell outside every zone: lon/lat {src.xy(row, col)}, {population[row, col]:.0f} residents")


if __name__ == "__main__":
    main()
