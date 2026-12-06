# Styles compared: Oakland

Rules v2, new homes outside 4 worst-case zones (flood_river, flood_coast, liquefaction, landslide) and within 300 m of today's town; a style's density cap is lowered where the city's floor area per person would push the blocks over the style's height limit. Our own model on toolkit data (`tools/designer.py`); method and assumptions in `docs/research/styles.md`.

| | Today | Garden city | Sponge city | Compact city | Compact sponge city |
|---|---|---|---|---|---|
| Density cap, residents per ha of new homes ground |  | 96 | 160 | 320 | 320 |
| Floors of the new blocks, median (max; limit) |  | 4 (4; 4) | 5 (5; 5) | 8 (8; 8) | 8 (8; 8) |
| New homes ground, ha (trees kept on it, ha) |  | 1,814 (778) | 1,529 (170) | 589 (0) | 599 (67) |
| Residents moved | 0 | 98,403 | 153,591 | 153,591 | 153,591 |
| Mean move, km; of the movers within 3 km |  | 2.5; 57% | 1.6; 81% | 1.3; 87% | 1.3; 87% |
| Residents in flood_river | 495 | 0 (-100%) | 0 (-100%) | 0 (-100%) | 0 (-100%) |
| Residents in flood_coast | 568 | 0 (-100%) | 0 (-100%) | 0 (-100%) | 0 (-100%) |
| Residents in liquefaction | 29,752 | 628 (-98%) | 18 (-100%) | 49 (-100%) | 49 (-100%) |
| Residents in landslide | 72,982 | 6,299 (-91%) | 115 (-100%) | 130 (-100%) | 130 (-100%) |
| Residents in wildfire | 118,325 | 65,347 (-45%) | 5,657 (-95%) | 5,512 (-95%) | 5,513 (-95%) |
| Largest rise of any hazard row, residents or built m² |  | -494.7 | -494.7 | -494.7 | -494.7 |
| Rooftop solar outside both flood zones, MWp | 1,990 | 1,511 | 1,308 | 1,211 | 1,212 |
| Battery for a 72 h grid cut, MWh | 1,887 | 1,961 | 1,998 | 2,032 | 2,032 |
| Cooling saved by panels shading roofs, GWh a year | 14.6 | 11.0 | 9.6 | 8.9 | 8.9 |
| Built land given back, ha (of it in a flood zone) |  | 1,034 (36) | 1,401 (36) | 1,400 (36) | 1,400 (36) |
| What emptied land becomes: flood land; dry land |  | forest; forest | wetland; park | park; park | wetland; park |
| Measure per emptied cell by its hazard, ha of built land (#i77) |  | root forest with terraces 700; groundwater canals and ponds 247; salt marsh 55; firebreak orchard and meadow 14; tidal marsh 10; forest 7; wetland and pond chain 0 | root forest with terraces 748; firebreak orchard and meadow 312; groundwater canals and ponds 250; salt marsh 55; park 26; tidal marsh 10; wetland and pond chain 0 | root forest with terraces 748; firebreak orchard and meadow 313; groundwater canals and ponds 250; salt marsh 55; park 23; tidal marsh 10; wetland and pond chain 0 | root forest with terraces 748; firebreak orchard and meadow 313; groundwater canals and ponds 250; salt marsh 55; park 23; tidal marsh 10; wetland and pond chain 0 |
| Residents within 300 m of green | 41% | 41% | 46% | 48% | 47% |
| Residents within 500 m of a railway line | 28% | 34% | 36% | 32% | 32% |
