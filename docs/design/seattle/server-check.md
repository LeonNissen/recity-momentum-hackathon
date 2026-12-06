# Server check: seattle, style `compact_sponge`

**Historical sample of the previous plan, preserved before #i134. The revised plan has not received a new server check.** Original sampled geometry is frozen under data/variants/seattle-before-zero-built-up/frozen-inputs/data/styles/; the table below is not validation of the new shown plan

Made by `tools/server_check.py` (#i63). The plan's claim "no one moved into new danger" is our own model on exported grids. Here the toolkit itself is asked: `read_sites` on 20 of the plan's new-home cells (100 m polygons from `data/styles/seattle-compact_sponge.geojson`), the 10 with the most residents and 10 drawn at random with seed 63. Zone share is the server's `exposure.<hazard>.zone_share`, the measure `check_city` uses.

**Result: 0 of 20 cells lie in a flood, landslide, liquefaction or wildfire zone, by the server's answer.**

This is a sample of the new-home cells, not all of them, and it checks where the cells stand, not the residents the plan puts there (those are our model). Shaking (0.1 g or more) covers the whole city and is not in the table.

| Cell | Picked | Lat, lon | Residents in the plan | River flood | Coastal flood | Landslide | Liquefaction | Wildfire | Landslide class | Liquefaction class | Receipt |
|---|---|---|---|---|---|---|---|---|---|---|---|
| L01 | largest | 47.51953, -122.35638 | 194.2 | 0% | 0% | 0% | 0% | 0% | low 100% | moderate 100% | `cf46bebdcc4e9bb6` |
| L02 | largest | 47.55097, -122.30428 | 194.1 | 0% | 0% | 0% | 0% | 0% | low 100% | very low 100% | `cf46bebdcc4e9bb6` |
| L03 | largest | 47.54019, -122.37345 | 194.1 | 0% | 0% | 0% | 0% | 0% | low 100% | moderate 100% | `cf46bebdcc4e9bb6` |
| L04 | largest | 47.54019, -122.37255 | 194.1 | 0% | 0% | 0% | 0% | 0% | low 100% | moderate 100% | `cf46bebdcc4e9bb6` |
| L05 | largest | 47.5384, -122.28092 | 194.1 | 0% | 0% | 0% | 0% | 0% | low 100% | low 100% | `cf46bebdcc4e9bb6` |
| L06 | largest | 47.5375, -122.28362 | 194.1 | 0% | 0% | 0% | 0% | 0% | low 100% | low 100% | `cf46bebdcc4e9bb6` |
| L07 | largest | 47.5375, -122.28272 | 194.1 | 0% | 0% | 0% | 0% | 0% | low 100% | low 100% | `cf46bebdcc4e9bb6` |
| L08 | largest | 47.5375, -122.28182 | 194.1 | 0% | 0% | 0% | 0% | 0% | low 100% | low 100% | `cf46bebdcc4e9bb6` |
| L09 | largest | 47.5375, -122.27014 | 194.1 | 0% | 0% | 0% | 0% | 0% | low 100% | very low 100% | `a6f793231680e4c5` |
| L10 | largest | 47.5366, -122.28182 | 194.1 | 0% | 0% | 0% | 0% | 0% | low 100% | low 100% | `a6f793231680e4c5` |
| R01 | random draw, seed 63 | 47.55816, -122.38063 | 153.3 | 0% | 0% | 0% | 0% | 0% | low 100% | moderate 100% | `a6f793231680e4c5` |
| R02 | random draw, seed 63 | 47.55816, -122.38423 | 69.9 | 0% | 0% | 0% | 0% | 0% | low 100% | moderate 100% | `a6f793231680e4c5` |
| R03 | random draw, seed 63 | 47.62014, -122.31506 | 193.8 | 0% | 0% | 0% | 0% | 0% | low 100% | moderate 100% | `a6f793231680e4c5` |
| R04 | random draw, seed 63 | 47.63452, -122.28272 | 77.5 | 0% | 0% | 0% | 0% | 0% | low 100% | moderate 100% | `a6f793231680e4c5` |
| R05 | random draw, seed 63 | 47.55187, -122.30607 | 159.1 | 0% | 0% | 0% | 0% | 0% | low 100% | very low 100% | `a6f793231680e4c5` |
| R06 | random draw, seed 63 | 47.68123, -122.26475 | 120 | 0% | 0% | 0% | 0% | 0% | low 100% | moderate 100% | `a6f793231680e4c5` |
| R07 | random draw, seed 63 | 47.57972, -122.31057 | 168.7 | 0% | 0% | 0% | 0% | 0% | low 100% | moderate 100% | `e07d51160be37124` |
| R08 | random draw, seed 63 | 47.68213, -122.39591 | 135.5 | 0% | 0% | 0% | 0% | 0% | very low 100% | moderate 100% | `e07d51160be37124` |
| R09 | random draw, seed 63 | 47.68482, -122.39052 | 92.9 | 0% | 0% | 0% | 0% | 0% | very low 100% | moderate 100% | `e07d51160be37124` |
| R10 | random draw, seed 63 | 47.64619, -122.35369 | 71.7 | 0% | 0% | 0% | 0% | 0% | low 100% | moderate 100% | `e07d51160be37124` |

The five percent columns are the share of the cell inside each zone.

Full answers: `data/calls/` (records `20261206T052623Z-read_sites-8078d9`, `20261206T052646Z-read_sites-a9f07d`, `20261206T052653Z-read_sites-c5a4e8`); numbers per cell: `data/server-check/seattle-compact_sponge.json`.
