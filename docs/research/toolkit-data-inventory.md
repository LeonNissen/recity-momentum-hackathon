# Toolkit data inventory: what we hold per candidate city

> Written before the Seattle decision of 5 December: current Seattle numbers are in [docs/research/seattle-design.md](seattle-design.md) and [README.md](../../README.md)

Ticket #i30, 5 December 2026, 16:01 to 16:10 PT, data version `2026-12-02b`. Felix: "lets download more", and "die frage welche stadt wir nehmen ist welche daten wir von denen haben". **No city is decided (#i2);** all four candidates are treated the same.

Every row is a file under `data/toolkit/<record>/` with its receipt in `data/calls/<record>.json`. Feature counts are the toolkit's own (`payload.count`). Cells are width x height of the raster. Shares of buildings with a height are counted by us in the downloaded files, so they are our numbers from toolkit data ([EVID-1]).

## Summary

| | Hamburg | San Francisco | Lisbon | Kōchi |
|---|---|---|---|---|
| Boundary (`find_place`) | 981 km², ref `f9418c9d27a7b753` | 601 km², ref `f279439ff5347ad0` | 87 km², ref `d9516e3cd18ba3e2` | 576 km², ref `373614c6f34c6fc9` |
| Whole-city buildings | **415,503** in 6 files, 164 MB | 162,986 in 4 files, 90 MB (#i28) | 59,135 in 1 file, 24 MB (#i28) | **120,451** in 1 file, 45 MB |
| Buildings with `height_m` | 157,326 (38%) | 156,772 (96%) | 9,602 (16%) | 257 (0.2%) |
| Buildings with `num_floors` | 209,537 (50%) | 3,197 (2%) | 10,902 (18%) | 158 (0.1%) |
| Roads | 174,594 | 53,920 | 43,315 | 37,885 |
| Railways | 3,443 | 457 | 598 | 91 |
| Waterways | 445 | 4 | 1 | 348 |
| Protected areas | 64 | 16 | 17 | 0 |
| Substations | 391 | 86 | 70 | 12 |
| Power lines | 615 | 389 | 192 | 75 |
| Power plants | 7 | 7 | 0 | 1 |
| Sentinel-2 scene (#i28) | 2025-03-21 | 2025-03-24 | 2026-09-13 | 2025-03-23 |
| Whole-city grid, 100 m | 23 of the 24 raster layers, as a box | 23 of 24, by boundary | 23 of 24, by boundary | 23 of 24, by boundary |
| Fine grid, 10 layers | 50 m, whole box in two halves | 20 m, box over the city's land | 20 m, whole boundary | 50 m, whole boundary (and 20 m for an 87 km² centre box, #i23) |
| Missing | `building_height_100m` | `building_height_100m` | `building_height_100m` | `building_height_100m` |

Bold: downloaded in this ticket. The other feature rows were exported by #i28 for the whole boundary; counts are the toolkit's `payload.count` summed over the files, their receipts are in `data/calls/` (`arguments.kind` and `arguments.area.shapes_ref`). Bold or not, all of it is on `main`.

What this says for the city question, data only: San Francisco is the one city with heights for nearly every building (96%). Hamburg has the most data of every kind (415,503 footprints, 38% with a height, 50% with a floor count; the densest road and power network), Lisbon has a height for one building in six, and Kōchi has footprints but practically no heights (0.2%) and the thinnest infrastructure data (12 substations, 1 power plant). The 1 km samples in [city-candidates.md](city-candidates.md) had Hamburg at 18% and Lisbon at 2% with a height; the whole-city shares are higher than the centre samples. This is one input to #i2, not a recommendation.

Hamburg's grids are a box (9.73 to 10.33 E, 53.39 to 53.74 N, 1,549 km²) and not the boundary: an earlier `export_grid` on the Hamburg ref came back without a result (logged as unfinished in `data/calls/20261205T232743Z-export_grid-f8235e.json`); the reason was not recorded. Checked in #i10: the boundary includes the island of Neuwerk, about 100 km away, so its bounding box is 2,474 x 705 cells at 100 m and `export_grid` refuses it with `too_many_cells`. The six pieces of the boundary export one by one; `tools/citybench.py` uses their population grids to cut the city out of the box ([city-safe-ground.md](city-safe-ground.md)). Sums over the box include land outside Hamburg, so a Hamburg number must come from `check_city` or from cells masked with the boundary.

## Buildings, whole city (`export_features`, kind `buildings`)

| City | Area | Buildings | With `height_m` | File size | `call_id` |
|---|---|---|---|---|---|
| Kōchi | boundary ref `373614c6f34c6fc9` | 120,451 | 257 | 45.1 MB | `8f6e091e364e419c` |
| Hamburg | child `fe750dd3d2339a1b` (233 km²) | 91 | 6 | 0.03 MB | `de553f11fc0f2bb3` |
| Hamburg | child `8ae98ddcfde8a291` (11 km²) | 415 | 225 | 0.2 MB | `544ceebe4bedc99c` |
| Hamburg | child `65a91278b698511d` (162 km²) | 128,784 | 44,068 | 51.8 MB | `097f83514193d212` |
| Hamburg | child `766dd43d5c41e5b5` (165 km²) | 135,340 | 53,128 | 53.0 MB | `bfb3f4bbe0369567` |
| Hamburg | child `0dc673e2f2b543ca` (207 km²) | 76,948 | 28,926 | 30.5 MB | `d459b2e6d114ce88` |
| Hamburg | child `0a2586a10653b60c` (203 km²) | 73,925 | 30,973 | 28.9 MB | `2476c1dc610c4357` |
| **Hamburg, sum of the 6** | whole boundary | **415,503** | **157,326** | 164.4 MB | |

How Hamburg was split: the boundary ref was refused with `too_many_features` ("at least 150,961") and returned 3 children; the third (`5044dbcc325ff7c6`) was refused again ("at least 150,456") and returned 4 children. The server says the children "together hold each feature once". The 415,503 is our sum of the six `payload.count` values; duplicates across the files were not checked. Two children are almost empty (91 and 415 buildings): they are the parts of the state boundary outside the city proper.

San Francisco (162,986 in 4 files, 89.9 MB) and Lisbon (59,135, 24.2 MB, `bbc9d38530bb3598`) whole-city buildings and the seven other feature kinds for all four cities came with #i28; see the summary table. Hamburg's roads are 6 files (59.0 MB), every other export one file.

## Grids, whole city, 100 m (`export_grid`)

New in this ticket: `flood_river_rp100`, `flood_river_rp10`, `land_cover` (11 class-share bands), `water_occurrence`; 14 bands per file.

| City | Area | Cells | File size | `call_id` |
|---|---|---|---|---|
| Hamburg | box 9.73, 53.39, 10.33, 53.74 | 669 x 391 | 1.58 MB | `1d829a948c714933` |
| San Francisco | boundary | 994 x 323 | 0.27 MB | `53f87e5f6aebadad` |
| Lisbon | boundary | 161 x 118 | 0.08 MB | `e14acb6c76ce4d7e` |
| Kōchi | boundary | 357 x 494 | 0.28 MB | `d91ef5339fa92ea0` |

Already on `main` before this ticket, same areas and cell size:

| Layers | Hamburg | San Francisco | Lisbon | Kōchi |
|---|---|---|---|---|
| `flood_river`, `flood_coast`, `quake_pga`, `liquefaction`, `landslide`, `wildfire`, `hot_days`, `population`, `built_surface` (31 bands) | `c252bb972d12d565` | `402e63887ce85145` | `cb6729a7886f1084` | `04bdc27411b7ec2c` |
| `solar_pvout`, `solar_ghi`, `wind_speed_100m`, `wind_power_100m`, `elevation`, `slope`, `tree_height`, `greenness`, `biomass`, `cooling_degree_days` (10 bands) | `eddcbec2b2a72c38` | `bed675c8b833e697` | `13b32c9946aa3def` | `976a2feec34e3c28` |

Together that is every raster layer the toolkit lists as available except `building_height_100m`: 23 of 24 (our count from the layer list in [pangeai-mcp.md](pangeai-mcp.md): 9 hazard rasters, since `sea_level_2100` and `storm_tide_rp1000` are point layers, 2 people, 7 land, 4 energy, 1 climate; the 24th is the building-height grid).

## Fine grids (`export_grid`)

Ten layers whose source is finer than 100 m or that belong with them: `elevation`, `slope`, `flood_coast`, `flood_river` (with its zone band), `flood_river_rp100`, `flood_river_rp10`, `population`, `water_occurrence`, `tree_height`, `land_cover`. 21 bands per file. The cell size is the finest that stays under the limit of 1,000,000 cells per call.

| City | Area | Cell | Cells | File size | `call_id` |
|---|---|---|---|---|---|
| Hamburg, west half | box 9.73, 53.39, 10.03, 53.74 | 50 m | 669 x 781 | 7.66 MB | `bab47978052b7e70` |
| Hamburg, east half | box 10.03, 53.39, 10.33, 53.74 | 50 m | 669 x 781 | 8.12 MB | `0b15ef787cf19524` |
| San Francisco | box -122.52, 37.70, -122.35, 37.84 (the land of the city, 233 km²) | 20 m | 948 x 780 | 3.72 MB | `0dfdc3e2ecf0d499` |
| Lisbon | boundary | 20 m | 800 x 587 | 2.40 MB | `3bd1a2cbb417310a` |
| Kōchi | boundary | 50 m | 712 x 987 | 2.57 MB | `421c71385b863272` |

Limits to keep in mind: the flood depths come from a 90 m source and population from a 100 m source, so a finer cell does not add detail to them; it adds detail to elevation, slope and coastal flood (30 m), and to land cover and tree height (10 m). The toolkit's own caveat on these files: population counts are "value x pixel area / 1 ha; a raw pixel sum overcounts by 1/cos(latitude)", and coarser than 100 m or finer cells can differ from `check_city`; count residents at 100 m. The San Francisco box is our own cut, not a boundary: it leaves out most of the water and the Farallon Islands. Whether it covers every piece of land inside the boundary was not checked.

The data explorer (`twin/`) keeps showing the whole-city 100 m grids: `tools/build_twin_data.py` now lets the grid that covers more ground win over a newer, smaller one. The fine grids are for analysis and simulation scripts, which take a file path.

## What the toolkit refused or does not have

| What | Answer |
|---|---|
| `building_height_100m`, all four cities, asked alone as [simulation-experiments.md](simulation-experiments.md) advises | "waiting on an Earth Engine export, which takes a few minutes": 0 of 7 (Kōchi), 4 (Lisbon), 7 (San Francisco) and 9 (Hamburg) grid pieces built; 12 calls in total, the Lisbon one repeated 6 times over 6 minutes (16:03 to 16:10 PT). An earlier session saw the same over 15 minutes (records `…export_grid-91f0af`, 15:27 to 15:42 PT). **INCONCLUSIVE:** never delivered, never refused. Without it the only heights are the `height_m` and `num_floors` of the building features |
| `sea_level_2100`, `storm_tide_rp1000` in `export_grid` | Refused: "sea_level_2100 is a point layer, which this function cannot read ... point layers are read at your sites with read_sites". `storm_tide_rp1000` was dropped from the call with it and not tried alone; the file sources list both as inputs of `flood_coast`. |
| Whole-city buildings in one call, Hamburg | Refused twice with `too_many_features` (limit 150,000), each time with children to export instead |
| The 5 layers marked as coming (`night_lights`, `travel_time`, `soil_carbon`, `street_heat`, `air_quality`) | Not asked for; `list_layers` marks them as not available |

No rate limit and no "2 slow calls running" answer was seen in the 36 calls of this session, with another session exporting at the same time.

## Still missing

- `building_height_100m` for every city (see above). Worth one retry later with the same arguments; the export may finish on the server in the meantime
- `sea_level_2100` and `storm_tide_rp1000` values, through `read_sites` at chosen sites
- A fine grid of `wildfire` (10 m source, 9 bands) and of the other hazard classes; only the 100 m version is held
- A check that the six Hamburg building files hold no building twice
- Wellington: no boundary from `find_place` ([city-candidates.md](city-candidates.md)), nothing downloaded

## File sizes and how the data reaches teammates

Measured: this ticket adds 236 MB to `data/toolkit/` (209 MB of it building GeoJSON); with #i28 the folder holds 483 MB. The largest single file is 53.0 MB. GitHub refuses files over 100 MB and `calllog check` fails above 95 MB, so no file needed cutting: the toolkit's own split at 150,000 features keeps each building file near 50 MB. GitHub prints a warning for files over 50 MB (two of ours); it still accepts them.

Felix on files that might pass the limit, 5 December: "kann ggf auch lokal sein oder wir splitten in mehrere files auf." Decision for this ticket: **commit the raw files, unchanged, each under 95 MB.** Reasons: the receipt stores each file's SHA-256, so a compressed or re-cut copy would no longer match its receipt; download links die after 5 minutes, so a fetch script cannot rebuild a file from its record; and git compresses GeoJSON itself (gzip of the building files: 51 MB, our measurement), so a clone grows by about a quarter of the raw size. If one export ever passes 95 MB, export its children instead of cutting the file by hand.

To get an export again when a file is lost: repeat the call with the `arguments` stored in its record under `data/calls/`. The toolkit answers a repeated call from its cache with a fresh link.
