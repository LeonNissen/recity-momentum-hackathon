# Seattle's surroundings: terrain, tree height, land cover and water (#i74)

Felix, 5 December about 19:15 PT: "lass uns auch die Umgebung herunterladen also Hügel etc." The 3D model (#i62) and the cinematic shots need ground beyond the city boundary, or the horizon of a shot is empty. Four `export_grid` calls of 5 December (data version 2026-12-02b), all inside the toolkit; every call is in `data/calls/` with its file under `data/toolkit/<record id>/`.

## What is on disk

| Area | Box (west, south, east, north) | Cell | Cells | Bands | File | Receipt |
|---|---|---|---|---|---|---|
| Wide: Olympic foothills to the Cascades, with Mount Rainier | -123.0, 46.7, -121.5, 48.0 (16,380 km²) | 200 m | 836 × 724 | 15 | `data/toolkit/20261206T030845Z-export_grid-f56445/grid_200m_9aef08b6.tif`, 8.8 MB | `7ec287a918bd176a` |
| Near: Puget Sound, Lake Washington, Lake Sammamish, the Issaquah Alps | -122.87, 47.25, -121.80, 47.97 (6,440 km²) | 100 m | 1,192 × 802 | 15 | `data/toolkit/20261206T030606Z-export_grid-d31a14/grid_100m_e8cea5f8.tif`, 11.0 MB | `16698d28de654a2e` |
| City, north half | -122.46, 47.61, -122.22, 47.74 (260 km²) | 20 m | 1,337 × 724 | 2 | `data/toolkit/20261206T030532Z-export_grid-1d87be/grid_20m_079aef35.tif`, 1.2 MB | `7b7040bc77afd3dd` |
| City, south half | -122.46, 47.48, -122.22, 47.61 (261 km²) | 20 m | 1,337 × 725 | 2 | `data/toolkit/20261206T030535Z-export_grid-48ce96/grid_20m_92418aff.tif`, 1.2 MB | `11daae6c2d3cb0ae` |

- **15 bands** (wide and near), in this order: `elevation` (m), `slope` (degrees), `tree_height` (m), the 11 class shares of `land_cover` (tree cover, shrubland, grassland, cropland, built-up, bare, snow and ice, water, wetland, mangroves, moss and lichen), `water_occurrence` (% of months with water, 1984 to 2021)
- **2 bands** (city halves): `elevation`, `tree_height`. The two halves share the row at 47.61 and together cover the box of the city boundary
- All rasters are EPSG:4326 GeoTIFF with square cells in degrees, so a cell is narrower east to west than north to south at this latitude (factor 0.67): reproject to UTM 10N (EPSG:32610) before building a mesh
- Sources as the server names them: Copernicus DEM GLO-30 (elevation, slope), ETH global canopy height 2020 (tree height), ESA WorldCover 2021 v200 (land cover), JRC Global Surface Water v1.4 (water occurrence)

## Checked in the files

Read with rasterio on 5 December, our reading of the exported files:

| | Lowest | Highest | Cells with a value |
|---|---|---|---|
| Wide, 200 m | -2.0 m | 4,379.7 m at 121.760° W, 46.853° N (Mount Rainier; the summit is 4,392 m, a 200 m cell is a mean) | 100% |
| Near, 100 m | -2.8 m | 1,192.2 m | 100% |
| City north, 20 m | -3.0 m | 180.0 m | 99.9% |
| City south, 20 m | -5.0 m | 165.0 m | 99.8% |

## Limits

- **The elevation is a surface model.** The server's own caveat: it includes buildings and trees, heights on EGM2008. In the city the 20 m grid therefore carries roofs and canopy; a mesh under extruded buildings counts their height twice unless it is smoothed or the ground is taken from the lowest cells around each building
- **Water has no depth.** Puget Sound and the lakes are flat cells near 0 m; the toolkit has no bathymetry. Find water with `land_cover:water` or `water_occurrence`
- **30 m is the source grain.** The 20 m city grids are the finest step the export offers near that grain, not more detail than GLO-30 has
- **Limits of the tool met on the way:** a box of 2° by 1.6° (26,855 km²) was refused with `area_too_large` (65 grid tiles, 64 allowed); the wide box is the largest that passed. The wide and near boxes came back with pending parts and were resumed by calling again with the same arguments (two and four calls), all logged as unfinished records
- **Not in the explorer.** `tools/build_twin_data.py` keeps the grids over the city boundary for the twin; these boxes are for the 3D model
- Outside the toolkit nothing was fetched. If the shots need finer ground than 30 m, the open source would be the USGS 3DEP lidar terrain (1 m, public domain); numbers from it would need their own label and Felix's go
