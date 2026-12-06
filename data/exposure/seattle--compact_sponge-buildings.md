# Seattle, Compact sponge city: buildings in each worst-case zone after the plan

Written by `tools/buildings_after.py`; rules in [docs/research/exposure-counter.md](../../docs/research/exposure-counter.md). Our own count on toolkit data: the toolkit counts no buildings.

## By the zone's share of the building's 100 m cell (the count the results page shows)

| Hazard | Today | Leave with their residents | Stay, lived in | Stay, no residents | New | **After** |
|---|---|---|---|---|---|---|
| River flood, 1 in 500 years | 8,357 | 5,078 | 0 | 3,279 | 0 | **3,279** |
| Coastal flood, storm tide 2100 | 2,022 | 913 | 0 | 1,108 | 0 | **1,108** |
| Liquefaction | 30,330 | 27,080 | 0 | 3,250 | 0 | **3,250** |
| Landslide | 70,241 | 67,602 | 0 | 2,638 | 0 | **2,638** |
| Wildfire edge | 9,104 | 8,450 | 0 | 654 | 0 | **654** |

## By footprint: the building itself touches the zone (#i48)

| Hazard | Today | Leave with their residents | Stay, lived in | Stay, no residents | New | **After** |
|---|---|---|---|---|---|---|
| River flood, 1 in 500 years | 9,101 | 5,524 | 21 | 3,556 | 0 | **3,577** |
| Coastal flood, storm tide 2100 | 2,231 | 903 | 3 | 1,325 | 0 | **1,328** |
| Liquefaction | 30,518 | 27,259 | 0 | 3,259 | 0 | **3,259** |
| Landslide | 70,879 | 68,204 | 0 | 2,675 | 0 | **2,675** |
| Wildfire edge | 9,936 | 9,234 | 6 | 696 | 0 | **702** |

Whole city: 300,577 buildings today, 101,680 leave, 188,367 stay lived in, 10,530 stay on cells without residents, 17,607 new (the plan's 251.4 ha of new footprint on 2,863 cells, in buildings of today's mean footprint of 143 m², an assumption), 216,504 after. Built m² after the plan: designer card.

The buildings on the 378 cells of historic districts all stay, whether or not their residents move (heritage rule, `tools/heritage.py`); "Stay, lived in" versus "Stay, no residents" follows the after-plan population. These labels describe residential census cells, not measured workers or visitors. Proposed uses are separate planning rules in `data/building-uses/`.
