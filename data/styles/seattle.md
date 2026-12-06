# Styles compared: Seattle

Rules v2, new homes outside 5 worst-case zones (flood_river, flood_coast, liquefaction, landslide, wildfire), 100 m away from the flood and wildfire zones, receiving ground restricted to built-up and within 300 m of today's town; a style's density cap is lowered where the city's floor area per person would push the blocks over the style's height limit. Our own model on toolkit data (`tools/designer.py`); method and assumptions in `docs/research/styles.md`.

| | Today | Garden city | Sponge city | Compact city | Compact sponge city |
|---|---|---|---|---|---|
| Density cap, residents per ha of new homes ground |  | 96 | 160 | 320 | 320 |
| Floors of the new blocks, median (max; limit) |  | 4 (4; 4) | 5 (5; 5) | 8 (8; 8) | 8 (8; 8) |
| New homes ground, ha (trees kept on it, ha) |  | 1,906 (817) | 2,213 (246) | 907 (0) | 1,012 (112) |
| Residents moved | 0 | 100,833 | 220,858 | 220,858 | 240,212 |
| Mean move, km; of the movers within 3 km |  | 2.9; 62% | 0.9; 97% | 0.4; 99% | 0.5; 99% |
| Residents in flood_river | 11,079 | 37 (-100%) | 2 (-100%) | 3 (-100%) | 0 (-100%) |
| Residents in flood_coast | 2,872 | 2 (-100%) | 0 (-100%) | 0 (-100%) | 0 (-100%) |
| Residents in liquefaction | 81,020 | 14,335 (-82%) | 628 (-99%) | 654 (-99%) | 0 (-100%) |
| Residents in landslide | 149,575 | 105,588 (-29%) | 6,163 (-96%) | 6,060 (-96%) | 0 (-100%) |
| Residents in wildfire | 15,836 | 88 (-99%) | 14 (-100%) | 18 (-100%) | 0 (-100%) |
| Largest rise of any hazard row, residents or built m² |  | -2,869.5 | -2,871.9 | -2,871.9 | -2,871.9 |
| Rooftop solar outside both flood zones, MWp | 2,997 | 2,807 | 2,420 | 2,286 | 2,219 |
| Battery for a 72 h grid cut, MWh | 3,267 | 3,319 | 4,494 | 5,404 | 5,859 |
| Cooling saved by panels shading roofs, GWh a year | 24.4 | 22.1 | 19.3 | 18.4 | 17.9 |
| Built land given back, ha (of it in a flood zone) |  | 774 (212) | 1,546 (212) | 1,550 (212) | 1,681 (213) |
| What emptied land becomes: flood land; dry land |  | forest; forest | wetland; park | park; park | wetland; park |
| Measure per emptied cell by its hazard, ha of built land (#i77) |  | groundwater canals and ponds 331; root forest with terraces 190; wetland and pond chain 139; firebreak orchard and meadow 42; forest 40; tidal marsh 27; salt marsh 5 | root forest with terraces 870; groundwater canals and ponds 398; wetland and pond chain 139; park 65; firebreak orchard and meadow 42; tidal marsh 27; salt marsh 5 | root forest with terraces 881; groundwater canals and ponds 398; wetland and pond chain 139; park 58; firebreak orchard and meadow 42; tidal marsh 27; salt marsh 5 | root forest with terraces 907; groundwater canals and ponds 398; park 163; wetland and pond chain 139; firebreak orchard and meadow 42; tidal marsh 27; salt marsh 5 |
| Residents within 300 m of green | 94% | 96% | 96% | 97% | 97% |
| Residents within 500 m of a railway line | 32% | 32% | 32% | 32% | 32% |
