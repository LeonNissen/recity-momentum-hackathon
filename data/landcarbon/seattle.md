# Seattle: land cover and land carbon of each style against today

Written by `tools/landcarbon.py`; method and limits in [docs/research/land-carbon.md](../../docs/research/land-carbon.md). Our own model on toolkit grids. Hectares unless a row says otherwise.

The city today: 36,754.6 ha, of it tree cover 9,735.2, grassland 960.5, cropland 12.5, built-up 10,918.5, bare 148.5, water 14,977.5, wetland 1.8. `check_city` (91365d9e4bb2bf67): biomass 823,118 t C, green land 10,665.6 ha, soil carbon not served.

## New-home cells: what is there today, and what the homes are built on

| | Garden city | Sponge city | Compact city | Compact sponge city |
|---|---|---|---|---|
| Cells | 5,912 | 5,811 | 2,340 | 2,859 |
| Area of those cells | 3,977.4 | 3,911.0 | 1,574.9 | 1,924.2 |
| Today: tree cover | 1,092.4 | 1,338.4 | 628.5 | 748.0 |
| Today: grassland | 131.6 | 92.1 | 34.9 | 46.4 |
| Today: cropland | 1.9 | 0.5 | 0.1 | 0.2 |
| Today: built-up | 2,723.5 | 2,459.4 | 906.6 | 1,124.2 |
| Today: bare | 8.3 | 4.2 | 1.4 | 1.8 |
| Today: water | 19.7 | 16.4 | 3.5 | 3.5 |
| Buildable ground (built-up and open classes) | 2,723.5 | 2,459.4 | 906.6 | 1,124.2 |
| **Built on** | 1,906.5 | 2,213.5 | 906.6 | 1,011.8 |
| Built on: built-up | 1,906.5 | 2,213.5 | 906.6 | 1,011.8 |
| Built on: tree cover, water, wetland | 0.0 | 0.0 | 0.0 | 0.0 |
| Reserved for trees inside the new districts | 817.1 | 245.9 | 0.0 | 112.4 |

## Emptied cells: what is there today, and what the freed built land becomes

| | Garden city | Sponge city | Compact city | Compact sponge city |
|---|---|---|---|---|
| Cells | 5,671 | 10,490 | 10,494 | 11,259 |
| Area of those cells | 3,816.7 | 7,060.8 | 7,063.5 | 7,578.5 |
| Today: tree cover | 1,858.8 | 3,690.5 | 3,690.5 | 3,954.9 |
| Today: grassland | 217.4 | 305.5 | 303.6 | 317.8 |
| Today: cropland | 2.4 | 3.0 | 3.0 | 3.1 |
| Today: built-up | 1,488.6 | 2,787.1 | 2,791.6 | 3,025.5 |
| Today: bare | 14.4 | 15.6 | 15.6 | 16.0 |
| Today: water | 235.1 | 259.1 | 259.2 | 261.1 |
| **Built surface freed** | 774.4 | 1,546.3 | 1,550.1 | 1,680.8 |
| Becomes forest | 774.4 | 0.0 | 0.0 | 0.0 |
| Becomes park | 0.0 | 1,332.6 | 1,550.1 | 1,467.0 |
| Becomes wetland | 0.0 | 213.7 | 0.0 | 213.7 |

## Tree cover and biomass, net

| | Garden city | Sponge city | Compact city | Compact sponge city |
|---|---|---|---|---|
| Tree cover today | 9,735.2 | 9,735.2 | 9,735.2 | 9,735.2 |
| Cleared by the plan (rule: no home on tree cover) | 0.0 | 0.0 | 0.0 | 0.0 |
| **Tree cover after** | 9,735.2 | 9,735.2 | 9,735.2 | 9,735.2 |
| Planted, potential at maturity (assumption) | 1,591.4 | 645.7 | 465.0 | 552.5 |
| Tree cover with the planting grown | 11,326.6 | 10,380.9 | 10,200.2 | 10,287.7 |
| Biomass today, Mg C | 823,118 | 823,118 | 823,118 | 823,118 |
| Vegetated open ground built on | 0.0 | 0.0 | 0.0 | 0.0 |
| Lost on that ground, upper bound, Mg C | 0 | 0 | 0 | 0 |
| **Biomass after, Mg C** | 823,118 | 823,118 | 823,118 | 823,118 |
| Planting, potential at maturity (assumption), Mg C | 133,061 | 53,990 | 38,881 | 46,198 |
| Biomass with the planting grown, Mg C | 956,179 | 877,108 | 861,999 | 869,316 |

## Soil

| | Garden city | Sponge city | Compact city | Compact sponge city |
|---|---|---|---|---|
| Soil carbon | not computed | not computed | not computed | not computed |
| Open ground newly sealed (grassland, cropland, bare) | 0.0 | 0.0 | 0.0 | 0.0 |
| Built on ground that is built-up already | 1,906.5 | 2,213.5 | 906.6 | 1,011.8 |
| Built surface unsealed | 774.4 | 1,546.3 | 1,550.1 | 1,680.8 |
