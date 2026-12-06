### Kōchi: energy sizing (tools/energy.py, our model on toolkit grids)

| Number | Value |
|---|---|
| Residents (toolkit grid) | 293,207 |
| Cooling degree days 2041 to 2060 where people live | 1,356.2 |
| Cooling electricity a year | 229.1 GWh |
| Peak cooling load on the design day | 119.4 MW |
| Electricity today, per-capita figure times residents | 2,453 GWh |
| Rooftop solar | 1,739.4 MWp, 2,509.2 GWh a year, PVOUT 3.95 |
| Of it on roofs outside both flood zones | 622.6 MWp, 893.4 GWh a year |
| Low case: the same on the mapped building footprints | 950.0 MWp on 14,843,048 m2 |
| Ground solar | 0 fields, 0.0 ha, 0.0 MWp, 0.0 GWh a year |
| Wind | 0.0 MW on 0.0 ha, 0.0 GWh a year; city median 3.90 m/s, best eligible ground n/a m/s; 1.3 ha of open ground has enough wind, 0.0 ha of it passes the ground rules |
| Clean power over cooling demand | 10.95 times |
| Clean power over electricity today | 102.3% |
| Battery for a 72 h grid cut on design hot days | 991 MWh, 102.3 MW; without it these roofs serve 58.4% of cooling in the cut |
| Substations (toolkit features), and how many stand on a cell touched by a flood zone | 12 and 8 |
| Biomass today and after | 1,248,872 and 1,248,872 Mg C |
| Tree cover today and after | 21,855.3 and 21,855.3 ha |

Ground that passes each rule, in order (ha of grassland, cropland, bare and shrubland):

- open ground in city: 2,763.5
- after has open ground: 2,763.5
- after clear of the hazard zones: 1.8
- after not protected: 1.8
- after not steep: 1.4
- after no trees water wetland: 0.8
- after biomass known and within limit: 0.0

| Biomass limit (Mg C per ha) | Ground | MWp | Biomass on that ground (Mg C) |
|---|---|---|---|
| 0 | 0.0 ha | 0.0 | 0.0 |
| 2 | 0.6 ha | 0.5 | 0.9 |
| 5 | 0.8 ha | 0.7 | 4.1 |
