# Design scorecard: one table per plan across the four criteria

> Written before the Seattle decision of 5 December: current Seattle numbers are in [docs/research/seattle-design.md](seattle-design.md) and [README.md](../../README.md)

Ticket #i51, 5 December 2026, session momentum-resilient-city-03 with Leon. Kōchi is the test city; **no city is decided here (#i2)**.

Re-run: `uv run python tools/scorecard.py` (screen), `--write` for `data/scorecard/kochi.json` and `kochi.md`, `--log` for the receipts (keys `kochi.scorecard.<design>.*`). `--city` takes any city of `tools/citybench.py` that `tools/energy.py` has a country for.

## What it is for

The re-housing solver (#i16, [rehousing-solver.md](rehousing-solver.md)) minimises residents in each hazard zone and nothing else. A plan also has to be smart, sustainable and good to live in, and we have to say why each project sits where it does. The scorecard puts every design through the same table, so a choice between designs is a choice between rows of numbers, not a feeling. It is the measuring step of a harness: a designer (a person, or Claude in a loop) changes the settings, the scorecard answers in about 15 seconds for five designs, the server is asked only about the final plan.

## Result for Kōchi

New homes only outside both flood zones. Our own model on toolkit data; the "Today" column reproduces `check_city` (`6c2976cefa52c228`) for the hazards and [energy-sizing.md](energy-sizing.md) for power, to the decimal.

| | Today | Plan, cap 100/ha | **Plan, cap 150/ha** | Plan, cap 200/ha | Plan, cap 300/ha |
|---|---|---|---|---|---|
| Residents moved | 0 | 84,107 | **105,704** | 128,781 | 171,362 |
| Residents in river flood | 190,122 | 122,396 (−36%) | **103,412 (−46%)** | 81,033 (−57%) | 39,903 (−79%) |
| Residents in coastal flood | 35,446 | 10,724 (−70%) | **4,865 (−86%)** | 1,321 (−96%) | 401 (−99%) |
| Residents in liquefaction | 190,798 | 140,288 (−26%) | **131,939 (−31%)** | 121,133 (−37%) | 99,488 (−48%) |
| Residents in landslide | 127,374 | 127,374 (0%) | **123,930 (−3%)** | 122,913 (−4%) | 111,549 (−12%) |
| Residents in wildfire | 228,003 | 228,003 | **228,003** | 228,003 | 228,003 |
| Built km² in wildfire zone | 20.6 | 20.4 | **20.5** | **20.9** | **21.0** |
| Rooftop solar outside both flood zones, MWp | 622.6 | 1,027.1 | **1,143.8** | 1,277.0 | 1,520.5 |
| Battery for a 72 h grid cut, MWh | 792 | 746 | **735** | 723 | 711 |
| Cooling saved by panels shading roofs, GWh a year | 12.2 | 12.1 | **12.1** | 12.3 | 12.3 |
| The same, share of cooling electricity | 6% | 6% | **6%** | 7% | 7% |
| Built land given back, ha (of it in a flood zone) | 0 | 818 (670) | **1,007 (841)** | 1,186 (1,015) | 1,577 (1,392) |
| Tree cover, ha; biomass, Mg C | 21,855; 1,248,872 | unchanged | **unchanged** | unchanged | unchanged |
| Residents within 300 m of green | 62% | 90% | **92%** | 93% | 95% |
| Residents within 500 m of a railway line | 38% | 29% | **27%** | 22% | 21% |

Full table with every row: `data/scorecard/kochi.md`.

What it says:

1. **Moving people out of the floods also saves the power system.** Rooftop solar that stands outside both flood zones goes from 623 to 1,144 MWp at cap 150, because the new homes and their roofs stand on dry ground. The battery that keeps cooling on through a 72-hour grid cut shrinks from 792 to 735 MWh. Hazard-proof and Smart pull the same way
2. **Rooftop panels shading the roofs save about 6% of the cooling electricity**, 12 GWh a year, on one case study's number (below). Worth a line in the Smart table and a label in the twin; not a headline
3. **Green within reach rises from 62% to 92%**, but mostly by our own rule: a cell that loses half its buildings counts as a new park. It is the plan's promise, not a measurement. Tree cover and biomass do not change, because nothing is built on vegetated ground
4. **Rail access falls from 38% to 27%.** The new districts stand at the foot of the hills, away from the railway lines in the valley. The solver does not know about rail yet: the next step (#i54) gives it that term
5. **Built surface in the wildfire zone rises at caps 200 and 300** (20.6 → 20.9 and 21.0 km²), while residents there stay flat. The solver keeps residents from rising in any zone, not built m²; new homes bring the city's average built m² per resident, which is more than some leaving cells had. At cap 150 it still falls. Fix in #i54: the same "no row goes up" rule for built m²

## With the solver's rules v2 (#i54)

Points 4 and 5 above are fixed in the solver ([rehousing-solver.md](rehousing-solver.md), "Rules v2"). `uv run python tools/scorecard.py` now runs v2 by default and writes `data/scorecard/kochi-v2.{json,md}` (receipts `kochi.scorecard.v2.*`); `--rules v1` reproduces the table above. At cap 150:

| | Today | v1 | v2 |
|---|---|---|---|
| Residents moved | 0 | 105,704 | 98,773 |
| Mean move, of the movers within 3 km | | not measured | 2.2 km, 67% |
| Residents in river flood | 190,122 | 103,412 (−46%) | 108,932 (−43%) |
| Residents in liquefaction | 190,798 | 131,939 (−31%) | 141,954 (−26%) |
| Built km² in wildfire zone (cap 300) | 20.6 | 21.0 | 20.6 |
| Rooftop solar outside both flood zones, MWp | 622.6 | 1,143.8 | 1,258.6 |
| Battery for a 72 h grid cut, MWh | 792 | 735 | 723 |
| Residents within 300 m of green | 62% | 92% | 92% |
| Residents within 500 m of a railway line | 38% | 27% | 38% |

v2 gives up a few points of hazard reduction for a plan with no row up, rail access kept and short moves; on power it is better than v1, because the new homes are built at their cells' own density where that is higher, which adds roof area on dry ground.

## Method

| Row | Calculation | Inputs |
|---|---|---|
| Residents and built m² per zone | `tools/rehousing.py`: plan population times each zone's share per cell; built m² after the plan assumes buildings leave with their residents and new homes bring the city's average built m² per resident | 100 m grids of #i10 |
| Power | `energy.size_city` of #i18, unchanged, run on the design's population and built surface instead of today's | as in [energy-sizing.md](energy-sizing.md) |
| Cooling saved by shading | usable roof m² (all of it carries modules in #i18's model) × 5.91 kWh of cooling a year per m² ÷ the air conditioners' seasonal efficiency of 4.2 | `tools/scorecard_constants.json`, `tools/energy_constants.json` |
| Built land given back | built m² today minus built m² in the plan, where positive; and the part of it weighted by the larger flood share | as above |
| Within 300 m of green | distance from each cell centre to the nearest cell at least half under tree cover (ESA WorldCover), or a cell whose built surface the plan at least halves (new park); share of the design's residents within 300 m | `land_cover:tree cover`; WHO 300 m criterion ([rehousing-verification.md](rehousing-verification.md)) |
| Within 500 m of a railway line | distance to the nearest cell a railway line of `export_features` touches | `railways`, call `aee7daf2c8e8b938` |

Distances are between 100 m cell centres, so they are good to about 100 m.

## Constants

`tools/scorecard_constants.json`, each with its source and scope or the label `assumption`.

| Constant | Value | Status | Source and scope |
|---|---|---|---|
| Cooling saved per m² of PV-covered roof | 5.91 kWh a year | sourced | Dominguez, Kleissl and Luvall, *Solar Energy* 85 (2011), author manuscript p. 25: "Total annual cooling load of the PV covered roof decreased 38% to 9.69 kWh m‐2 from 15.6 kWh m‐2 for the exposed roof ... the annual cooling load reduction of 5.91 kWh m‐2". **Scope:** one uninhabited, unventilated single-storey commercial building in San Diego, 2009 weather, the authors' own roof heat-flux model; the 38% is the load through the roof, not the building's. The authors: "this is a case study and the results for the impact of PV on the building cooling load may not be generally applicable" (p. 25). Not scaled to Kōchi's warmer climate (1,356 cooling degree days against San Diego's fewer), so likely low for Kōchi; that scaling would be a second assumption |
| Green cell | at least half tree cover | assumption | |
| New park | a cell whose built surface the plan at least halves | assumption | The Christchurch red-zone pattern ([city-adaptation.md](city-adaptation.md)) |

## Limits

- **Railway lines, not stations.** Being near a track is not being near a stop; the toolkit has no stations. A transit layer from OpenStreetMap would fix it (sources in [data-sources-smart.md](data-sources-smart.md))
- **Cooling demand follows residents, not buildings.** `energy.py` sizes cooling on floor area per person, so moving people barely changes it (189.4 to 187.4 GWh); the small drop comes from where people live within the 28 km cooling grid
- **Shade from trees is not counted.** Only panels; tree shade and cool roofs need a source for their effect before they get a row
- **Style is not yet a setting.** Heights, block types and the look of the districts come with #i53

## Next

- #i54 (done): the solver learns quality of life: rail access, short moves, and no rise in built m² in any zone
- #i53: style presets (compact, garden, sponge) and a designer loop that runs them through this scorecard
