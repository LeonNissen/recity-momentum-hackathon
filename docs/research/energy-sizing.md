# Energy sizing: cooling demand, solar, wind and storage for any toolkit city

> Written before the Seattle decision of 5 December: current Seattle numbers are in [docs/research/seattle-design.md](seattle-design.md) and [README.md](../../README.md)

Ticket #i18, 5 December 2026. Earns: Smart 15 (power "sized for the hottest projected cooling demand") and Sustainable 15 ("clean power sited on the solar and wind atlases, and land kept green").

**No city is decided (#i2).** `tools/energy.py --city <key>` runs for every city in `tools/citybench.py` whose country has constants. San Francisco and Kōchi below are examples, picked because their data is complete, not a recommendation.

## How to read the numbers ([EVID-1], [CHK-2])

- **Toolkit inputs** are the logged 100 m grids and feature files of each city; their `call_id`s are in `data/energy/<city>.json` under `detail.call_ids`
- **Every result is our own model on toolkit data**, logged with `calllog own` (source files and step). Keys read `<city>.energy.<name>`; `calllog check --used data/energy/<city>.json` passes with 81 used numbers, 0 errors
- **Constants** are in [`tools/energy_constants.json`](../../tools/energy_constants.json), each with its source, the sentence it was read from and its scope, or the label `assumption`. Four are assumptions; the cooling demand rests on one of them, the Japanese floor area (the cooling constant is derived from EIA tables since #i47) (table below)
- Residents are the toolkit's population grid inside the boundary

## Results for two example cities

Seattle, the team's city, is in [seattle-design.md](seattle-design.md) (`data/energy/seattle.md`): 3,462 MWp on the roofs, 8.85 times the cooling demand, no solar field and no wind under the default rules.

| | San Francisco | Kōchi |
|---|---|---|
| Residents | 832,183 | 293,207 |
| Cooling degree days 2041 to 2060 (base 18 °C), where people live | 680.6 | 1,356.2 |
| Cooling electricity a year | 509.1 GWh | 229.1 GWh |
| Peak cooling load on the design day (a day that reaches 35 °C) | 528.8 MW | 119.4 MW |
| Electricity today (national per-capita figure times residents) | 10,869 GWh | 2,453 GWh |
| Rooftop solar on the built surface | 2,183.8 MWp, 3,695.3 GWh a year | 1,739.4 MWp, 2,509.2 GWh a year |
| Of it on roofs outside both flood zones | 2,112.0 MWp, 3,572.1 GWh | 622.6 MWp, 893.4 GWh |
| Low case: mapped building footprints instead of built surface | not computed (footprints come in 4 files) | 950.0 MWp on 14.84 km² of footprints |
| PVOUT on the roofs (kWh per kWp a day) | 4.64 | 3.95 |
| Ground solar under the default rules | 0 fields | 0 fields |
| Wind under the default rules | 0 MW | 0 MW |
| Wind speed at 100 m: city median, city maximum | 5.85 and 9.21 m/s | 3.90 and 6.39 m/s |
| Clean power over cooling demand | 7.26 times | 10.95 times |
| Clean power over electricity today | 34.0% | 102.3% (56% in the footprint low case, our division of 950.0 by 1,739.4) |
| Battery that keeps cooling on through a 72 h grid cut | 5,550 MWh, 451.2 MW | 991 MWh, 102.3 MW |
| Cooling served in the cut without a battery | 58.7% | 58.4% |
| Substations, and how many stand on a cell touched by a flood zone | 86 and 34 | 12 and 8 |
| Biomass today and after the design | 147,155 and 147,155 Mg C | 1,248,872 and 1,248,872 Mg C |
| Tree cover today and after | 2,090.4 and 2,090.4 ha | 21,855.3 and 21,855.3 ha |

Files: `data/energy/<city>.json` (numbers with receipts, plus every intermediate value under `detail`), `data/energy/<city>-fields.geojson` (one polygon per solar field with the numbers that place it; empty for both examples), `data/energy/<city>.md` (the table the tool prints).

What the two examples say:

1. **The roofs carry it.** Rooftop solar alone is 9 to 13 times the cooling electricity of the hottest projected period. The power system is sized on the cooling load, as the brief asks, and the roofs are placed by the solar atlas: each cell's yield is its built surface times the PVOUT of that cell
2. **Almost no open ground passes the rules, so there are no solar fields.** San Francisco has 1,209 ha of grassland, cropland, bare and shrub ground; 96 ha are clear of all five hazard zones, 8 ha of those are flat enough, 0.5 ha hold no trees and no mapped biomass. Kōchi has 2,764 ha; 1.8 ha are clear of the zones (its flat open ground is the river flood plain). The step-by-step numbers are in each city's `.md`
3. **Wind is rejected with the atlas values.** Kōchi: median 3.90 m/s, and the 296 ha at or above 6.0 m/s hold 1.3 ha of open ground, none of it clear of the hazard zones. San Francisco: 367 ha of open ground have 6.0 m/s or more, 0.6 ha pass the ground rules, and that is within 500 m of homes. The strong wind (9.21 m/s) is over the water inside the boundary; offshore wind is not modelled
4. **Storage is what makes the roofs count in a worst case.** On design hot days the roofs outside the flood zones produce more than the cooling load over a day (San Francisco 9,787 against 8,037 MWh, Kōchi 2,448 against 1,815 MWh), but only 60% of it at the hour it is needed. The battery covers the nights. Because each day's surplus refills it, the size is the same for a 24 h and a 72 h cut
5. **Biomass and tree cover do not change**, because nothing is built on vegetated ground. That holds by rule, not by luck: a field may only take cells with no tree cover and biomass at or below the limit (default 0)
6. **Many substations stand in a flood zone today** (34 of 86, 8 of 12): the case for the batteries and for roof power that does not pass through them

## Method

All on the 100 m grids `citybench` loads; `inside` is every cell with a population value.

| Step | Calculation | Inputs |
|---|---|---|
| Cooling demand | residents × floor m² per person × cooling degree days × kWh of cooling per m² per degree day ÷ seasonal efficiency of the air conditioners. Degree days are weighted by where people live | `population`, `cooling_degree_days` (2041 to 2060, NASA NEX-GDDP-CMIP6, about 28 km); constants |
| Design day | A day that reaches 35 °C, the threshold of the toolkit's `hot_days` layer, with 8 K between night and afternoon: mean 31 °C, 13 degree days. Its share of the year's cooling is 13 ÷ the city's degree days; the hourly load follows the temperature above 18 °C, peak at 15:00 | constants |
| Rooftop solar | built surface × usable roof share × kWp per m² × PVOUT × 365, cell by cell. The part outside the flood zones weights each cell by 1 − the larger of its river and coastal flood share | `built_surface` (JRC GHSL 2025), `solar_pvout` (Global Solar Atlas), `flood_river:in_zone`, `flood_coast` |
| Ground for fields and turbines | A cell counts when: it holds open ground (grassland, cropland, bare, shrubland); every hazard zone is modelled there and absent; it is not in a protected area; its mean slope is within the limit; it has no tree cover, water or wetland; its biomass is known and at or below the limit. The usable hectares are the cell's open-ground share. Touching cells form a field; fields under 1 ha are dropped | `land_cover`, the five zone bands, protected areas, `slope`, `biomass` |
| Solar fields | hectares × MWp per km² × the field's PVOUT. Per field: land cover, biomass, tree cover, steepest cell, largest hazard share, distance to the nearest substation | as above, substations |
| Wind | The same ground rule with the wind slope limit, mean speed at 100 m of 6.0 m/s or more, 500 m from any cell with residents; hectares × MW per km². Yield from a Rayleigh wind at the cell's mean speed through a turbine with cut-in 4, rated 9.8 and cut-out 25 m/s | `wind_speed_100m` (Global Wind Atlas) |
| Battery | The smallest battery that serves the design-day cooling load in every hour of a grid cut, with only the roofs outside the flood zones, starting full; every start hour is tried and the worst is kept. A linear program (scipy HiGHS); charging and discharging each lose √0.85 | the two daily profiles |
| Land kept green | Biomass and tree cover inside the boundary today, and the same minus what stands on field cells | `biomass` (Mg C per cell, 2010), `land_cover:tree cover` |

The solar profile is a half sine between sunrise and sunset on 21 July at the city's latitude, scaled to the long-term mean daily PVOUT.

## Constants

Full entries with quote and link: [`tools/energy_constants.json`](../../tools/energy_constants.json). The sources were opened and read on 5 December; NREL's reports are now served from `docs.nlr.gov`.

| Constant | Value | Status | Source |
|---|---|---|---|
| Usable share of roof area | 0.32 | sourced | Gagnon et al. 2016, NREL/TP-6A20-65298: "Across all building sizes, 32% of total rooftop area is suitable for PV deployment." United States |
| Module power per m² | 0.20 kWp | sourced | Same report, its 200 W/m² case (base case 160); Fraunhofer ISE's 2026 report gives 17% to just under 25% module efficiency |
| Ground solar | 86 MWdc per km² | derived | Bolinger and Bolinger 2022, LBNL slide summary: "0.35 MWDC/acre ... for fixed-tilt", times 247.1. The article itself was not read |
| Wind | 3.0 MW per km² | sourced | Denholm et al. 2009, NREL/TP-6A2-45834: "3.0 ± 1.7 MW/km2". US projects before 2009 |
| Wind speed floor | 6.0 m/s | sourced | University of Michigan CSS factsheet (verified earlier in [sustainable-verification.md](sustainable-verification.md)) |
| Turbine | cut-in 4.0, rated 9.8, cut-out 25.0 m/s | sourced | IEA Wind Task 37 reference turbine 3.4-130, NREL/TP-73492 |
| Slope limit | 3% for solar (1.72°), 20% for wind (11.31°) | derived | Lopez et al. 2012, NREL/TP-6A20-51946, Tables A-1, A-3, A-5: a screening rule, not an engineering limit |
| Battery round trip | 0.85 | sourced | NREL Annual Technology Baseline 2024 |
| Seasonal efficiency of air conditioners | 4.2 | sourced | IEA, The Future of Cooling 2018: global sales average 2016; the installed stock was 3.7 to 3.9 |
| Electricity per person | US 13,061, JP 8,366, DE 6,188, PT 5,805 kWh | sourced | Ember via Our World in Data, 2025; national, with industry |
| Floor area per person | US 62.4, JP 40.0 m² | **assumption** | US from a review (Ma et al. 2025); the Japanese value has no source. Residential only |
| Cooling per m² per degree day | 0.0605 kWh | derived (#i47) | US homes 2020 from three EIA tables: 253.8 TWh of cooling electricity (RECS CE8.3.M) on 20.87 billion m² of homes (RECS HC10.1) in a year of 1,519 degree days base 65 °F (Monthly Energy Review, Table 1.12) is 0.0144 kWh of electricity per m² per Celsius degree day, times the COP of 4.2. Carries the US share of cooled floor (73%); used for every city. Was an assumption of 0.05, so cooling demand rose 21% |
| Commercial floor per person | US 27.4 m² | derived, not used | EIA CBECS 2018: 96,423 million ft² in all commercial buildings, over 326.7 million residents (population not read from a source). Cooling still counts homes only; offices and shops would add about 44% to the floor area |
| Night to afternoon range on the design day | 8 K | **assumption** | The toolkit has no hourly temperature |
| Wind setback, smallest field | 500 m, 1 ha | **assumption** | Not researched |

A city in another country needs `floor_m2_per_person` and `electricity_kwh_per_capita` for it; the tool stops with a message instead of guessing.

## Checks

| Check | Result |
|---|---|
| Unit tests, `tools/test_energy.py` | 15 tests, all pass: each ground rule removes exactly its cells on a made-up grid, a toy city's numbers equal the hand calculation, the battery equals the load plus losses when there is no sun and is zero when the sun covers every hour |
| Battery size against PyPSA 1.4 (`tools/experiments/energy_pypsa_check.py`) | Same case built as a PyPSA network: San Francisco 3,474.5 MWh in both, Kōchi 791.8 MWh in both, for a 24 h and a 72 h cut; largest difference 0.000% |
| Built surface against mapped footprints, Kōchi | The toolkit's 120,451 building footprints sum to 14.84 km²; its built-surface grid sums to 27.18 km², 1.83 times as much. Which is closer to the roof area is not known, so both are shown |
| Receipts | `calllog check --used` on both result files: 81 used numbers, 0 errors |

The ticket asked for PyPSA for the storage. The same linear program is written in scipy instead, so `make check` needs no power-system package, and PyPSA is the cross-check.

## Limits, and what was done about each

| Limit | What we did |
|---|---|
| Cooling degree days are a 28 km grid: one value for nearly the whole city | Used as the city's climate, weighted by residents. 8,007 cells of San Francisco have no value and take the city mean |
| The cooling constant is a US figure and the Japanese floor area is an assumption; cooling demand scales linearly with both | Labelled in the constants file and here. Rooftop solar exceeds cooling 7 to 11 times, so the conclusion holds even if demand is several times higher |
| Floor area is residential only | Offices, shops and industry are not in the cooling demand. They are in "electricity today" |
| The design day is the same 35 °C day in every city | It is the toolkit's own hot-day threshold. The `hot_days` layer gives at most 0.5 such days a year for San Francisco in 2041 to 2060 and 1.45 to 11.41 for Kōchi, so for San Francisco the battery is sized for a rare day |
| Built surface may overstate roof area (1.83 times the mapped footprints in Kōchi) | Low case shown wherever the city's footprints are one file |
| The usable roof share is a US figure | Stated; no non-US source could be read |
| Solar yield in the cut is the long-term mean day, not a measured hot day | Stated. A hot day is usually sunnier than the mean; a storm cut is not, but then cooling is low |
| Biomass is a 300 m layer from 2010; 34,504 inside cells of San Francisco and 7,638 of Kōchi have no value | A cell without a value never takes a field ("not known" is not "zero") |
| Soil carbon: the toolkit's layer is not live | Not computed. The design seals no new ground for energy: nothing is built outside existing roofs |
| Wind over water inside the boundary is not modelled | Stated with the atlas value |
| Rooftops are today's buildings | After a re-housing plan (#i16) the roofs move with the homes. `--avoid-plan` keeps fields off cells that gain residents; the roofs themselves are not re-counted |
| Per-capita electricity is national and includes industry | Used only as a yardstick, never to size anything |

## Options the tool has, and what they change

Not logged; each is one command, numbers from a run on 5 December.

| Option | San Francisco | Kōchi |
|---|---|---|
| Default: fields clear of all five zones, biomass 0 | 0 fields | 0 fields |
| `--field-hazards flood_river,flood_coast,landslide --max-biomass 5` (wildfire and liquefaction zones allowed, ground with up to 5 Mg C per ha) | 6 fields, 13.9 ha, 11.9 MWp, 20.7 GWh a year; 10 Mg C on that ground; best eligible wind 6.46 m/s on 9.0 ha, all within the setback | 1 field, 1.2 ha, 1.0 MWp; 1 Mg C |

Even the looser rule adds 0.6% to San Francisco's rooftop yield. Inside these two boundaries, solar fields are not worth the green ground.

## Open for the team

1. **Which city.** The tool runs for any; the numbers above move with it (#i2)
2. **Whether the design shows solar fields at all.** Under rules that keep every project out of the hazard zones and biomass untouched there is no room in either example. The honest statement "roofs, no fields, wind rejected with its atlas value" is what PangeAI's product agent accepted in the interview ([geoffrey-interview.md](geoffrey-interview.md), Q11); a design that wants visible fields needs a city with open ground outside the zones, or fields outside the boundary, which the brief does not judge
3. **The battery's job.** Sized here for all residential cooling through a grid cut. Sizing it for shelters and hospitals only would be far smaller and needs the shelter list of #i17
4. **Still without a source** (#i47): Japanese floor area, a non-US usable roof share, and the cooling intensity of commercial floor. The cooling constant now has one

## Reproduce

```bash
uv run python tools/energy.py --city san_francisco                  # tables on the screen
uv run python tools/energy.py --city kochi --write --log            # data/energy/ and receipts
uv run python tools/energy.py --city kochi --cut-hours 24 --max-biomass 2 --field-hazards flood_river,flood_coast
uv run python -m unittest discover -s tools -p test_energy.py
uv run --with pypsa --with highspy python tools/experiments/energy_pypsa_check.py san_francisco kochi
```
