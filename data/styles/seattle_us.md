# Styles compared: Seattle

Rules v2, new homes outside both floods and within 300 m of today's town; a style's density cap is lowered where the city's floor area per person would push the blocks over the style's height limit. Our own model on toolkit data (`tools/designer.py`); method and assumptions in `docs/research/styles.md`.

| | Today | Garden city | Sponge city | Compact city | Compact sponge city |
|---|---|---|---|---|---|
| Density cap, residents per ha of new homes ground |  | 96 | 160 | 320 | 320 |
| Floors of the new blocks, median (max; limit) |  | 4 (4; 4) | 5 (5; 5) | 8 (8; 8) | 8 (8; 8) |
| New homes ground, ha (trees kept on it, ha) |  | 2,355 (1,009) | 2,130 (237) | 898 (0) | 916 (102) |
| Residents moved | 0 | 132,264 | 220,858 | 220,858 | 220,858 |
| Mean move, km; of the movers within 3 km |  | 2.3; 73% | 0.8; 98% | 0.3; 100% | 0.4; 100% |
| Residents in flood_river | 11,079 | 15 (-100%) | 5 (-100%) | 3 (-100%) | 3 (-100%) |
| Residents in flood_coast | 2,872 | 1 (-100%) | 0 (-100%) | 0 (-100%) | 0 (-100%) |
| Residents in liquefaction | 81,020 | 3,193 (-96%) | 770 (-99%) | 676 (-99%) | 673 (-99%) |
| Residents in landslide | 149,575 | 86,611 (-42%) | 5,788 (-96%) | 6,025 (-96%) | 6,032 (-96%) |
| Residents in wildfire | 15,836 | 67 (-100%) | 22 (-100%) | 17 (-100%) | 17 (-100%) |
| Largest rise of any hazard row, residents or built m² |  | -2,871.2 | -2,871.9 | -2,871.9 | -2,871.9 |
| Rooftop solar outside both flood zones, MWp | 2,997 | 2,706 | 2,390 | 2,267 | 2,270 |
| Battery for a 72 h grid cut, MWh | 3,267 | 3,355 | 4,692 | 5,531 | 5,511 |
| Cooling saved by panels shading roofs, GWh a year | 24.4 | 21.3 | 19.1 | 18.2 | 18.3 |
| Built land given back, ha (of it in a flood zone) |  | 1,000 (215) | 1,580 (215) | 1,579 (215) | 1,579 (215) |
| What emptied land becomes: flood land; dry land |  | forest; forest | wetland; park | park; park | wetland; park |
| Measure per emptied cell by its hazard, ha of built land (#i77) |  | groundwater canals and ponds 406; root forest with terraces 331; wetland and pond chain 140; forest 48; firebreak orchard and meadow 43; tidal marsh 27; salt marsh 5 | root forest with terraces 889; groundwater canals and ponds 413; wetland and pond chain 140; park 63; firebreak orchard and meadow 43; tidal marsh 27; salt marsh 5 | root forest with terraces 886; groundwater canals and ponds 413; wetland and pond chain 140; park 65; firebreak orchard and meadow 43; tidal marsh 27; salt marsh 5 | root forest with terraces 886; groundwater canals and ponds 413; wetland and pond chain 140; park 65; firebreak orchard and meadow 43; tidal marsh 27; salt marsh 5 |
| Residents within 300 m of green | 94% | 96% | 97% | 97% | 97% |
| Residents within 500 m of a railway line | 32% | 32% | 32% | 32% | 32% |
