# Styles compared: Kōchi

Rules v2, new homes outside both floods and within 300 m of today's town; a style's density cap is lowered where the city's floor area per person would push the blocks over the style's height limit. Our own model on toolkit data (`tools/designer.py`); method and assumptions in `docs/research/styles.md`.

| | Today | Garden city | Sponge city | Compact city | Compact sponge city |
|---|---|---|---|---|---|
| Density cap, residents per ha of new homes ground |  | 130 | 200 | 350 | 350 |
| Floors of the new blocks, median (max; limit) |  | 4 (4; 4) | 4 (4; 5) | 6 (6; 8) | 6 (6; 8) |
| New homes ground, ha (trees kept on it, ha) |  | 680 (292) | 741 (82) | 517 (0) | 474 (53) |
| Residents moved | 0 | 47,291 | 106,107 | 156,290 | 140,573 |
| Mean move, km; of the movers within 3 km |  | 2.5; 61% | 2.1; 69% | 2.7; 57% | 2.8; 56% |
| Residents in flood_river | 190,122 | 150,347 (-21%) | 102,213 (-46%) | 72,550 (-62%) | 78,507 (-59%) |
| Residents in flood_coast | 35,446 | 16,723 (-53%) | 6,678 (-81%) | 1,043 (-97%) | 1,562 (-96%) |
| Residents in liquefaction | 190,798 | 164,065 (-14%) | 141,470 (-26%) | 139,307 (-27%) | 137,364 (-28%) |
| Residents in landslide | 127,374 | 122,836 (-4%) | 117,653 (-8%) | 66,213 (-48%) | 77,926 (-39%) |
| Residents in wildfire | 228,003 | 228,003 (+0%) | 228,003 (-0%) | 228,003 (+0%) | 228,003 (-0%) |
| Largest rise of any hazard row, residents or built m² |  | 0.0 | -0.0 | 0.0 | -0.0 |
| Rooftop solar outside both flood zones, MWp | 623 | 627 | 583 | 417 | 478 |
| Battery for a 72 h grid cut, MWh | 991 | 990 | 1,118 | 2,421 | 1,930 |
| Cooling saved by panels shading roofs, GWh a year | 12.2 | 10.1 | 7.8 | 5.4 | 6.1 |
| Built land given back, ha (of it in a flood zone) |  | 567 (473) | 1,126 (917) | 1,637 (1,186) | 1,476 (1,132) |
| What emptied land becomes: flood land; dry land |  | forest; forest | wetland; park | park; park | wetland; park |
| Measure per emptied cell by its hazard, ha of built land (#i77) |  | wetland and pond chain 333; groundwater canals and ponds 101; tidal marsh 60; salt marsh 37; root forest with terraces 33; firebreak orchard and meadow 3 | wetland and pond chain 692; groundwater canals and ponds 164; root forest with terraces 127; tidal marsh 80; salt marsh 60; firebreak orchard and meadow 4 | wetland and pond chain 914; root forest with terraces 330; groundwater canals and ponds 225; tidal marsh 81; salt marsh 77; firebreak orchard and meadow 9; park 0 | wetland and pond chain 872; root forest with terraces 230; groundwater canals and ponds 212; tidal marsh 81; salt marsh 75; firebreak orchard and meadow 7; park 0 |
| Residents within 300 m of green | 62% | 83% | 92% | 93% | 93% |
| Residents within 500 m of a railway line | 38% | 38% | 38% | 38% | 38% |
