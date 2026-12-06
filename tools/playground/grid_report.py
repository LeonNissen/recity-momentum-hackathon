"""Open a toolkit export_grid GeoTIFF, print what each band holds, check it against
check_city, and draw the bands as one PNG.

Run: uv run --with rasterio --with matplotlib python tools/playground/grid_report.py <grid.tif> [out.png]
"""

from __future__ import annotations

import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio


def main() -> None:
    path = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else path.rsplit(".", 1)[0] + ".png"
    with rasterio.open(path) as src:
        names = list(src.descriptions)
        data = src.read(masked=True).astype("float64")
        print(f"size {src.width} x {src.height}, crs {src.crs}, bounds {tuple(round(b, 4) for b in src.bounds)}")
        print(f"nodata {src.nodata}, dtype {src.dtypes[0]}, tags {src.tags()}")
        extent = (src.bounds.left, src.bounds.right, src.bounds.bottom, src.bounds.top)

    bands = {name or f"band{i + 1}": data[i] for i, name in enumerate(names)}
    for name, band in bands.items():
        valid = band.count()
        print(
            f"{name:28s} valid {valid:7d} of {band.size}  "
            f"min {band.min() if valid else float('nan'):10.3f}  max {band.max() if valid else float('nan'):10.3f}  "
            f"sum {band.sum() if valid else float('nan'):14.1f}"
        )

    pop = bands.get("population")
    if pop is not None:
        print(f"\nresidents (sum of population band): {pop.sum():,.0f}")
        safe = np.ma.ones(pop.shape)
        for name, band in bands.items():
            if name.endswith(":in_zone") or name == "flood_coast":
                share = band.filled(0)
                print(f"residents in zone, population x {name}: {(pop.filled(0) * share).sum():,.0f}")
                safe = safe * (1 - share)
        inside = ~np.ma.getmaskarray(pop)
        safe_cells = inside & (safe.filled(0) > 0.999)
        print(f"cells inside the area: {inside.sum():,}  of them outside every exported zone: {safe_cells.sum():,}")
        print(f"residents on cells outside every exported zone: {pop.filled(0)[safe_cells].sum():,.0f}")

    count = len(bands)
    cols = 4
    rows = -(-count // cols)
    fig, axes = plt.subplots(rows, cols, figsize=(4 * cols, 4.4 * rows))
    for ax in np.ravel(axes):
        ax.axis("off")
    for ax, (name, band) in zip(np.ravel(axes), bands.items()):
        shown = np.ma.masked_where(band <= 0, band) if name == "population" else band
        image = ax.imshow(shown, extent=extent, cmap="viridis")
        ax.set_title(name, fontsize=9)
        fig.colorbar(image, ax=ax, shrink=0.6)
    fig.tight_layout()
    fig.savefig(out, dpi=90)
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
