# Seattle: every hazard scenario on today's city against the new city

Written by `tools/hazards/compare.py` from the simulation result files in this folder (#i110). New city: `data/rehousing/seattle-plan-compact_sponge.tif`, the shown plan (our own model). **The scored numbers are the zone read-out at the bottom; every simulation above it is evidence, not score.** Receipts: keys `seattle.compare.*` in `data/calls/`, checked with `calllog check --used data/hazards/seattle/compare.json`.

| Scenario | Measure | Today | New city | Change |
|---|---|---|---|---|
| River flood, 1 in 10 years | residents in water | 5,494 | 1 | -5,493 (-100.0%) |
| River flood, 1 in 10 years | buildings in water | 5,193 | 2,397 | -2,796 (-53.8%) |
| River flood, 1 in 100 years | residents in water | 9,303 | 1 | -9,302 (-100.0%) |
| River flood, 1 in 100 years | buildings in water | 7,635 | 3,267 | -4,368 (-57.2%) |
| River flood, 1 in 500 years | residents in water | 11,872 | 1 | -11,871 (-100.0%) |
| River flood, 1 in 500 years | buildings in water | 8,883 | 3,464 | -5,419 (-61.0%) |
| Coastal flood, +0.976 m (sea-level rise 2100) | residents in water | 954 | 0 | -954 (-100.0%) |
| Coastal flood, +0.976 m (sea-level rise 2100) | buildings in water | 144 | 54 | -90 (-62.5%) |
| Coastal flood, +3.517 m (sea-level rise 2100 plus 1-in-1000-year storm tide) | residents in water | 2,727 | 814 | -1,913 (-70.2%) |
| Coastal flood, +3.517 m (sea-level rise 2100 plus 1-in-1000-year storm tide) | buildings in water | 2,183 | 1,412 | -771 (-35.3%) |
| Physical river, 12-hour forcing | peak residents in water | 5,448.353 | 0.0 | -5,448 (-100.0%) |
| Physical river, 12-hour forcing | buildings in water at 12 hours | 5,548 | 2,611.0 | -2,937 (-52.9%) |
| Physical coast, 12-hour forcing | peak residents in water | 2,126.574 | 2.357 | -2,124 (-99.9%) |
| Physical coast, 12-hour forcing | buildings in water at 12 hours | 1,147 | 557.0 | -590 (-51.4%) |
| Runout r162c87, high mobility | residents reached | 41.9390921741724 | 0.0 | -42 (-100.0%) |
| Runout r162c87, high mobility | buildings reached | 7 | 5.0 | -2 (-28.6%) |
| Runout r255c84, high mobility | residents reached | 79.89754310436547 | 0.0 | -80 (-100.0%) |
| Runout r255c84, high mobility | buildings reached | 63 | 0.0 | -63 (-100.0%) |
| Runout r117c150, high mobility | residents reached | 56.809514194726944 | 0.0 | -57 (-100.0%) |
| Runout r117c150, high mobility | buildings reached | 19 | 6.0 | -13 (-68.4%) |
| Cloudburst, 22.6 mm in 1 h, one 26 km² box | residents in cells over 30 cm after 120 min | 975 | 619 | -356 (-36.5%) |
| Cloudburst, 22.6 mm in 1 h, one 26 km² box | buildings in cells over 30 cm after 120 min | 389 | 171 | -218 (-56.0%) |
| Cloudburst, 22.6 mm in 1 h, one 26 km² box | residents living in the box | 37,547 | 24,316 | -13,231 (-35.2%) |
| Evacuation of the river flood zone, densest box | residents to evacuate | 4,937 | 0 | -4,937 (-100.0%) |
| Evacuation of the river flood zone, densest box | cars on the road | 1,975 | 0 | -1,975 (-100.0%) |
| Evacuation of the river flood zone, densest box | minutes until 95% have arrived, 3 shelters | 62.6 | none | nobody left to evacuate |
| Evacuation of the river flood zone, densest box | minutes until 95% have arrived, 8 shelters | 49.0 | none | nobody left to evacuate |
| Grid loss: worst single loss (1 off) | residents dark | 95,939 | 104,034 | +8,095 (+8.4%) |
| Grid loss: worst single loss (1 off) | residents dark, with microgrids in seven districts | 0 | 0 | 0 |
| Grid loss: worst double loss (2 off) | residents dark | 188,778 | 194,758 | +5,980 (+3.2%) |
| Grid loss: worst double loss (2 off) | residents dark, with microgrids in seven districts | 0 | 0 | 0 |
| Grid loss: all substations in the liquefaction zone lost (5 off) | residents dark | 75,006 | 46,331 | -28,675 (-38.2%) |
| Grid loss: all substations in the liquefaction zone lost (5 off) | residents dark, with microgrids in seven districts | 75,006 | 46,331 | -28,675 (-38.2%) |
| Grid loss: all substations in the landslide zone lost (6 off) | residents dark | 146,005 | 142,487 | -3,518 (-2.4%) |
| Grid loss: all substations in the landslide zone lost (6 off) | residents dark, with microgrids in seven districts | 69,655 | 62,343 | -7,312 (-10.5%) |
| Grid loss: all substations in the flood_river zone lost (2 off) | residents dark | 16,488 | 4,168 | -12,320 (-74.7%) |
| Grid loss: all substations in the flood_river zone lost (2 off) | residents dark, with microgrids in seven districts | 16,488 | 4,168 | -12,320 (-74.7%) |
| Grid loss: all substations in the wildfire zone lost (1 off) | residents dark | 18,013 | 17,870 | -143 (-0.8%) |
| Grid loss: all substations in the wildfire zone lost (1 off) | residents dark, with microgrids in seven districts | 18,013 | 17,870 | -143 (-0.8%) |
| River flood zone, 1 in 500 years | residents in the zone | 11,079 | 0 | -11,079 (-100.0%) |
| River flood zone, 1 in 500 years | buildings in the zone | 8,357 | 3,279 | -5,078 (-60.8%) |
| Coastal flood zone, storm tide 2100 | residents in the zone | 2,872 | 0 | -2,872 (-100.0%) |
| Coastal flood zone, storm tide 2100 | buildings in the zone | 2,022 | 1,108 | -914 (-45.2%) |
| Liquefaction zone | residents in the zone | 81,020 | 0 | -81,020 (-100.0%) |
| Liquefaction zone | buildings in the zone | 30,330 | 3,250 | -27,080 (-89.3%) |
| Landslide zone | residents in the zone | 149,575 | 0 | -149,575 (-100.0%) |
| Landslide zone | buildings in the zone | 70,241 | 2,638 | -67,603 (-96.2%) |
| Wildfire edge | residents in the zone | 15,836 | 0 | -15,836 (-100.0%) |
| Wildfire edge | buildings in the zone | 9,104 | 654 | -8,450 (-92.8%) |

## What is toolkit data and what is our own model, per row

| Scenario | Measure | Basis | File |
|---|---|---|---|
| River flood, 1 in 10 years | residents in water | Water: toolkit depth map (JRC, 90 m source), no model of ours. Residents: toolkit population on 20 m cells; new city: our plan | `river_flood.json` |
| River flood, 1 in 10 years | buildings in water | Water: toolkit depth map. Buildings: toolkit footprints, depth at the centre; new city: buildings of today still standing after the plan (our rule); new buildings are not placed, so not counted | `river_flood.json` |
| River flood, 1 in 100 years | residents in water | Water: toolkit depth map (JRC, 90 m source), no model of ours. Residents: toolkit population on 20 m cells; new city: our plan | `river_flood.json` |
| River flood, 1 in 100 years | buildings in water | Water: toolkit depth map. Buildings: toolkit footprints, depth at the centre; new city: buildings of today still standing after the plan (our rule); new buildings are not placed, so not counted | `river_flood.json` |
| River flood, 1 in 500 years | residents in water | Water: toolkit depth map (JRC, 90 m source), no model of ours. Residents: toolkit population on 20 m cells; new city: our plan | `river_flood.json` |
| River flood, 1 in 500 years | buildings in water | Water: toolkit depth map. Buildings: toolkit footprints, depth at the centre; new city: buildings of today still standing after the plan (our rule); new buildings are not placed, so not counted | `river_flood.json` |
| Coastal flood, +0.976 m (sea-level rise 2100) | residents in water | Water: our bathtub model on toolkit elevation (still water; floods more than the toolkit's zone, overlap 0.714 at the top level). Level: toolkit (check_city) | `coast_flood.json` |
| Coastal flood, +0.976 m (sea-level rise 2100) | buildings in water | Water: our bathtub model on toolkit elevation (still water; floods more than the toolkit's zone, overlap 0.714 at the top level). Level: toolkit (check_city). New city: buildings of today still standing after the plan (our rule); new buildings are not placed, so not counted | `coast_flood.json` |
| Coastal flood, +3.517 m (sea-level rise 2100 plus 1-in-1000-year storm tide) | residents in water | Water: our bathtub model on toolkit elevation (still water; floods more than the toolkit's zone, overlap 0.714 at the top level). Level: toolkit (check_city) | `coast_flood.json` |
| Coastal flood, +3.517 m (sea-level rise 2100 plus 1-in-1000-year storm tide) | buildings in water | Water: our bathtub model on toolkit elevation (still water; floods more than the toolkit's zone, overlap 0.714 at the top level). Level: toolkit (check_city). New city: buildings of today still standing after the plan (our rule); new buildings are not placed, so not counted | `coast_flood.json` |
| Physical river, 12-hour forcing | peak residents in water | Our conservative shallow-water scenario, not toolkit score or a validated prediction; closed-locks boundary for coast. Peak cohorts may occur at different times | `physical_river.json` |
| Physical river, 12-hour forcing | buildings in water at 12 hours | Our conservative shallow-water scenario, not toolkit score or a validated prediction; closed-locks boundary for coast. Peak cohorts may occur at different times | `physical_river.json` |
| Physical coast, 12-hour forcing | peak residents in water | Our conservative shallow-water scenario, not toolkit score or a validated prediction; closed-locks boundary for coast. Peak cohorts may occur at different times | `physical_coast.json` |
| Physical coast, 12-hour forcing | buildings in water at 12 hours | Our conservative shallow-water scenario, not toolkit score or a validated prediction; closed-locks boundary for coast. Peak cohorts may occur at different times | `physical_coast.json` |
| Runout r162c87, high mobility | residents reached | Our local Voellmy scenario with assumed release/friction; not a failure forecast or score. Retained building equivalents only; new buildings not located | `landslide_runout.json` |
| Runout r162c87, high mobility | buildings reached | Our local Voellmy scenario with assumed release/friction; not a failure forecast or score. Retained building equivalents only; new buildings not located | `landslide_runout.json` |
| Runout r255c84, high mobility | residents reached | Our local Voellmy scenario with assumed release/friction; not a failure forecast or score. Retained building equivalents only; new buildings not located | `landslide_runout.json` |
| Runout r255c84, high mobility | buildings reached | Our local Voellmy scenario with assumed release/friction; not a failure forecast or score. Retained building equivalents only; new buildings not located | `landslide_runout.json` |
| Runout r117c150, high mobility | residents reached | Our local Voellmy scenario with assumed release/friction; not a failure forecast or score. Retained building equivalents only; new buildings not located | `landslide_runout.json` |
| Runout r117c150, high mobility | buildings reached | Our local Voellmy scenario with assumed release/friction; not a failure forecast or score. Retained building equivalents only; new buildings not located | `landslide_runout.json` |
| Cloudburst, 22.6 mm in 1 h, one 26 km² box | residents in cells over 30 cm after 120 min | Water: our model (landlab OverlandFlow) on toolkit elevation; rain from a cited source, not toolkit data; no drains. The plan does not change the ground here, so the water is the same on both sides | `cloudburst.json` |
| Cloudburst, 22.6 mm in 1 h, one 26 km² box | buildings in cells over 30 cm after 120 min | Water: our model (landlab OverlandFlow) on toolkit elevation; rain from a cited source, not toolkit data; no drains. The plan does not change the ground here, so the water is the same on both sides. New city: buildings of today still standing after the plan (our rule); new buildings are not placed, so not counted | `cloudburst.json` |
| Cloudburst, 22.6 mm in 1 h, one 26 km² box | residents living in the box | Toolkit population; new city: our plan | `cloudburst.json` |
| Evacuation of the river flood zone, densest box | residents to evacuate | Toolkit zone and population; new city: our plan | `evacuation.json` |
| Evacuation of the river flood zone, densest box | cars on the road | Our assumption: 2.5 residents per car, everyone drives | `evacuation.json` |
| Evacuation of the river flood zone, densest box | minutes until 95% have arrived, 3 shelters | Our model (SUMO, car by car) on toolkit roads; shelter sites assumed. New city: nobody is left to evacuate, so no run | `evacuation.json` |
| Evacuation of the river flood zone, densest box | minutes until 95% have arrived, 8 shelters | Our model (SUMO, car by car) on toolkit roads; shelter sites assumed. New city: nobody is left to evacuate, so no run | `evacuation.json` |
| Grid loss: worst single loss (1 off) | residents dark | Our model (graph of the toolkit's substations and lines; nearest connected substation serves a cell). New city: the same grid, residents where the plan puts them; 41,883 residents on cells empty today are hung on no substation and can never go dark here, so the new-city side is a lower bound | `grid_design.json` |
| Grid loss: worst single loss (1 off) | residents dark, with microgrids in seven districts | Our model (graph of the toolkit's substations and lines; nearest connected substation serves a cell). New city: the same grid, residents where the plan puts them; 41,883 residents on cells empty today are hung on no substation and can never go dark here, so the new-city side is a lower bound. Microgrids: our design (PyPSA sizing), critical load only | `grid_design.json` |
| Grid loss: worst double loss (2 off) | residents dark | Our model (graph of the toolkit's substations and lines; nearest connected substation serves a cell). New city: the same grid, residents where the plan puts them; 41,883 residents on cells empty today are hung on no substation and can never go dark here, so the new-city side is a lower bound | `grid_design.json` |
| Grid loss: worst double loss (2 off) | residents dark, with microgrids in seven districts | Our model (graph of the toolkit's substations and lines; nearest connected substation serves a cell). New city: the same grid, residents where the plan puts them; 41,883 residents on cells empty today are hung on no substation and can never go dark here, so the new-city side is a lower bound. Microgrids: our design (PyPSA sizing), critical load only | `grid_design.json` |
| Grid loss: all substations in the liquefaction zone lost (5 off) | residents dark | Our model (graph of the toolkit's substations and lines; nearest connected substation serves a cell). New city: the same grid, residents where the plan puts them; 41,883 residents on cells empty today are hung on no substation and can never go dark here, so the new-city side is a lower bound | `grid_design.json` |
| Grid loss: all substations in the liquefaction zone lost (5 off) | residents dark, with microgrids in seven districts | Our model (graph of the toolkit's substations and lines; nearest connected substation serves a cell). New city: the same grid, residents where the plan puts them; 41,883 residents on cells empty today are hung on no substation and can never go dark here, so the new-city side is a lower bound. Microgrids: our design (PyPSA sizing), critical load only | `grid_design.json` |
| Grid loss: all substations in the landslide zone lost (6 off) | residents dark | Our model (graph of the toolkit's substations and lines; nearest connected substation serves a cell). New city: the same grid, residents where the plan puts them; 41,883 residents on cells empty today are hung on no substation and can never go dark here, so the new-city side is a lower bound | `grid_design.json` |
| Grid loss: all substations in the landslide zone lost (6 off) | residents dark, with microgrids in seven districts | Our model (graph of the toolkit's substations and lines; nearest connected substation serves a cell). New city: the same grid, residents where the plan puts them; 41,883 residents on cells empty today are hung on no substation and can never go dark here, so the new-city side is a lower bound. Microgrids: our design (PyPSA sizing), critical load only | `grid_design.json` |
| Grid loss: all substations in the flood_river zone lost (2 off) | residents dark | Our model (graph of the toolkit's substations and lines; nearest connected substation serves a cell). New city: the same grid, residents where the plan puts them; 41,883 residents on cells empty today are hung on no substation and can never go dark here, so the new-city side is a lower bound | `grid_design.json` |
| Grid loss: all substations in the flood_river zone lost (2 off) | residents dark, with microgrids in seven districts | Our model (graph of the toolkit's substations and lines; nearest connected substation serves a cell). New city: the same grid, residents where the plan puts them; 41,883 residents on cells empty today are hung on no substation and can never go dark here, so the new-city side is a lower bound. Microgrids: our design (PyPSA sizing), critical load only | `grid_design.json` |
| Grid loss: all substations in the wildfire zone lost (1 off) | residents dark | Our model (graph of the toolkit's substations and lines; nearest connected substation serves a cell). New city: the same grid, residents where the plan puts them; 41,883 residents on cells empty today are hung on no substation and can never go dark here, so the new-city side is a lower bound | `grid_design.json` |
| Grid loss: all substations in the wildfire zone lost (1 off) | residents dark, with microgrids in seven districts | Our model (graph of the toolkit's substations and lines; nearest connected substation serves a cell). New city: the same grid, residents where the plan puts them; 41,883 residents on cells empty today are hung on no substation and can never go dark here, so the new-city side is a lower bound. Microgrids: our design (PyPSA sizing), critical load only | `grid_design.json` |
| River flood zone, 1 in 500 years | residents in the zone | Scored count. Today: toolkit zone and population (check_city). New city: our plan on the toolkit's 100 m zone shares | `results/exposure.csv` |
| River flood zone, 1 in 500 years | buildings in the zone | Our count on toolkit footprints by the zone's share of the cell (the toolkit counts no buildings) | `results/exposure.csv` |
| Coastal flood zone, storm tide 2100 | residents in the zone | Scored count. Today: toolkit zone and population (check_city). New city: our plan on the toolkit's 100 m zone shares | `results/exposure.csv` |
| Coastal flood zone, storm tide 2100 | buildings in the zone | Our count on toolkit footprints by the zone's share of the cell (the toolkit counts no buildings) | `results/exposure.csv` |
| Liquefaction zone | residents in the zone | Scored count. Today: toolkit zone and population (check_city). New city: our plan on the toolkit's 100 m zone shares | `results/exposure.csv` |
| Liquefaction zone | buildings in the zone | Our count on toolkit footprints by the zone's share of the cell (the toolkit counts no buildings) | `results/exposure.csv` |
| Landslide zone | residents in the zone | Scored count. Today: toolkit zone and population (check_city). New city: our plan on the toolkit's 100 m zone shares | `results/exposure.csv` |
| Landslide zone | buildings in the zone | Our count on toolkit footprints by the zone's share of the cell (the toolkit counts no buildings) | `results/exposure.csv` |
| Wildfire edge | residents in the zone | Scored count. Today: toolkit zone and population (check_city). New city: our plan on the toolkit's 100 m zone shares | `results/exposure.csv` |
| Wildfire edge | buildings in the zone | Our count on toolkit footprints by the zone's share of the cell (the toolkit counts no buildings) | `results/exposure.csv` |

## How to read it

- **Floods.** The plan moves homes out of the toolkit's zones and keeps 100 m distance. Water of the toolkit's own river maps therefore meets almost no residents. Our coastal bathtub floods more land than the toolkit's coastal zone, so it still reaches residents in the new city; that is the model being wider than the zone, not the plan failing the zone.
- **Buildings in water fall less than residents** because cells without residents (port, industry) and the historic districts keep their buildings.
- **Cloudburst.** The plan does not move people out of hollows where rain ponds, and no sponge measure is modelled in the water run. The fall comes from the box losing residents.
- **Grid loss can get worse.** The plan concentrates residents; where they move into the district of the substation that is lost, more go dark than today. The microgrid design is what answers this, not the re-housing.
- Scored earthquake shaking, liquefaction, landslide and wildfire remain map read-outs. Separate runout, conditional earthquake loss and wildfire scenarios use our assumptions and do not replace the scored maps (`tools/hazards/README.md`).
