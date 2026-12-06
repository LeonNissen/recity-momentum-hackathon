# Re-housing solver: where residents live so fewer sit in each worst-case zone

> Written before the Seattle decision of 5 December: current Seattle numbers are in [docs/research/seattle-design.md](seattle-design.md) and [README.md](../../README.md)

Ticket #i16, first version. 5 December 2026, data version `2026-12-02b`, session momentum-resilient-city-03 with Leon. Kōchi is the test city because its grids were on hand; **no city is decided here (#i2)**.

Re-run: `uv run python tools/rehousing.py` (screen), `--write` for `data/rehousing/kochi.json` and `kochi-plan.tif`, `--log` for the receipts, `--cap` and `--receive-outside` to change the two settings below.

## Why a solver and not an agent calling the server

The hazard maps are fixed files: a plan cannot change them, it can only move residents. So the server is needed twice and not in between:

1. **Before**, once: the 100 m grids of `export_grid` (population, an `in_zone` share per hazard, land cover, slope) and the protected areas, all already logged for #i10
2. **In the loop**, locally: residents in zone h = sum over cells of residents times the cell's share of zone h. On the unchanged city this gives `check_city`'s numbers to the resident (`6c2976cefa52c228`: 190,122, 35,446, 190,798, 127,374, 228,003), the check #i10 made for all 11 cities. One whole solve of Kōchi, five caps, takes about 9 seconds
3. **After**: sample cells of the plan go back to the server with `read_sites`, which must report the same shares (below)

A language model is not the right tool for the inner loop: the question "put 293,207 people into 69,000 cells, fewest in each zone, under these caps" is a linear program with a provable optimum and the same answer every run. What a model is good for comes after: what to build on the emptied land, shelters, names, and why each project sits where it does.

## The program

Variables: residents per 100 m cell after the plan.

| Rule | Where it comes from |
|---|---|
| Total residents equal today's 293,207 | Lock "everyone stays" |
| No hazard's residents in zone above today's | The brief compares hazard by hazard; a move from one zone into another must not raise that other row |
| A cell may grow only up to the cap times its built-up + open hectares | Density cap; our assumption, swept below |
| No growth on tree cover, water, wetland, slopes over 15°, protected areas, or cells where a hazard has no data | Green land must not shrink ([challenge-brief.md](../challenge-brief.md)); slope and "unknown is not safe" as in [city-safe-ground.md](city-safe-ground.md) |
| No growth in the river or coastal flood zone (`--receive-outside`) | Found by the server check below; a choice, see "Open" |
| Stage 1: minimise the sum over hazards of residents in zone divided by today's | Each hazard counts equally, whatever its size |
| Stage 2: among plans within 1% of stage 1's gain, move the fewest residents | A plan that moves fewer people is easier to defend and to build |

Solver: HiGHS through `scipy.optimize.linprog`. Tests on a five-cell grid: `tools/test_rehousing.py`.

## Rules v2 (#i54): built m², rail access, short moves

Added after the scorecard (#i51, [scorecard.md](scorecard.md)) showed the v1 plan losing rail access (38% → 27% of residents within 500 m of a railway line) and, at caps 200 and 300, adding built m² in the wildfire zone. `--rules v2` is now the default; `--rules v1` reproduces everything in the sections below.

The variables are split: residents who **leave** a cell and residents who **arrive** in it (plan = today − leave + arrive). Everything stays linear:

| Rule | As a linear constraint |
|---|---|
| Built m² in no zone above today's | a leaving resident takes the cell's built m² per resident along; an arriving one brings the city average or the cell's own value, whichever is larger. Without the "whichever is larger", the program left a cell and arrived in it again to lower built m² on paper with nobody moving; a test caught it (`test_built_m2_in_a_zone_does_not_rise`). This figure is the solver's upper estimate only; the built m² that is reported and handed in is `designer.built_of_plan`, which adds at most the footprint of the style's blocks and never more than the cell's area (#i98, [decisions.md](../decisions.md)) |
| Residents within 500 m of a railway line do not fall | leave − arrive summed over those cells ≤ 0 |
| Short moves | stage 3: residents travel between blocks of 20 × 20 cells (about 2 km); among plans that move at most 1% more people than stage 2, minimise resident-kilometres |

Result for Kōchi, new homes outside both floods, our own numbers (`data/rehousing/kochi-v2.json`, plan grid `kochi-plan-v2.tif`, receipts `kochi.rehousing.v2.cap150.*`):

| Cap | Moved | River flood | Coastal flood | Liquefaction | Landslide | Wildfire | Near rail | Mean move |
|---|---|---|---|---|---|---|---|---|
| today | 0 | 190,122 | 35,446 | 190,798 | 127,374 | 228,003 | 110,944 | |
| 100 | 66,007 | 139,070 (−27%) | 13,107 (−63%) | 156,130 (−18%) | 122,590 (−4%) | 228,003 | 110,944 | 2.4 km |
| **150** | **98,773** | **108,932 (−43%)** | **6,180 (−83%)** | **141,954 (−26%)** | **125,902 (−1%)** | **228,003** | **110,944** | **2.2 km** |
| 200 | 116,837 | 93,192 (−51%) | 2,976 (−92%) | 139,294 (−27%) | 113,176 (−11%) | 228,003 | 110,944 | 2.3 km |
| 300 | 139,780 | 78,452 (−59%) | 1,273 (−96%) | 128,601 (−33%) | 82,438 (−35%) | 228,003 | 110,944 | 2.8 km |

Checked on the written files: across all four caps the largest rise of any row, residents or built m², against today is 0.0, and the share of residents near rail is today's 37.838% to the third decimal. What the rules cost at cap 150: river flood −43% instead of v1's −46%, liquefaction −26% instead of −31%. What they buy: rail access kept for 25,000 more residents than v1, two in three movers stay within 3 km, and the plan can no longer be attacked for adding buildings to a zone.

Moves inside one 2 km block count 0 km, so the mean is a floor; the longest move is in `kochi-v2.json`.

## Result for Seattle (v2, #i59)

Seattle is the team's city ([decisions.md](../decisions.md)). Rules v2, new homes outside both floods, our own numbers on the logged grids (`data/rehousing/seattle-v2.json`, plan grid `seattle-plan-v2.tif`, receipts `seattle.rehousing.v2.cap150.*`). Railways: `export_features` receipt `534d8e077a8321ab`, 911 line features inside the boundary; protected areas `e5c185c075cb8d35` (198 cells, no new homes); 225,580 residents (31.8%) live within 500 m of one.

| Cap | Moved | River flood | Coastal flood | Liquefaction | Landslide | Wildfire | Any zone | Near rail | Mean move |
|---|---|---|---|---|---|---|---|---|---|
| today | 0 | 11,079 | 2,872 | 81,020 | 149,575 | 15,836 | 216,101 | 225,580 | |
| 100 | 220,858 | 2 | 0 | 1,015 (−99%) | 5,330 (−96%) | 26 | 6,365 (−97%) | 225,580 | 1.6 km |
| **150** | **220,858** | **4** | **0** | **718 (−99%)** | **5,906 (−96%)** | **21** | **6,641 (−97%)** | **225,580** | **0.7 km** |
| 200 | 220,858 | 4 | 0 | 718 (−99%) | 5,939 (−96%) | 18 | 6,670 (−97%) | 225,580 | 0.6 km |
| 300 | 220,858 | 3 | 0 | 674 (−99%) | 6,029 (−96%) | 17 | 6,716 (−97%) | 225,580 | 0.4 km |

How to read it:

- **Seattle has the room Kōchi lacks.** 6,003 ha of built-up + open ground lie outside all five zones and hold 469,735 residents today. Every cap empties the zones to the same degree; the about 6,600 residents left are the 1% of the gain stage 2 may give up to move fewer people (`TOLERANCE`)
- **The cap does not change the hazard rows, it changes the look and the distance.** Cap 100 spreads the new homes over 3,740 ha (8,274 cells, mean move 1.6 km, longest 10.4 km); cap 150 over 2,227 ha (5,131 cells, 0.7 km, longest 4.5 km, 98% of movers within 3 km); cap 300 over 973 ha (0.4 km). Seattle today: 62 residents per hectare of built-up + open ground on average, 87 in the median settled cell, 183 at the 90th percentile
- **Moved is the same at every cap** (220,858): every resident of a cell that touches a zone leaves it, also those on the part of the cell outside the zone, so more move than the 216,101 counted in a zone
- **The rail rule binds and costs nothing here.** Residents near rail stay at 225,580 at every cap. Without the railway file the hazard rows at cap 150 were the same to the resident (6,641 in any zone)
- **Barring new homes from all five zones costs 164 residents.** With the default (floods only) 575 of the arriving residents land on the landslide share of a cell, 18 on liquefaction, 3 on wildfire. With `--receive-outside flood_river,flood_coast,liquefaction,landslide,wildfire` nobody arrives in any zone, the any-zone count is 6,805 instead of 6,641 and the mean move 0.75 km instead of 0.73. Recommendation for the team: bar all five in Seattle; the rule is free here and removes the "moved into another zone" attack
- **Built m² in the flood zones falls less than residents do**: river flood 6.63 → 4.78 km², coastal flood 1.94 → 1.47 km², liquefaction 9.61 → 4.47, landslide 12.55 → 2.19, wildfire 1.65 → 0.18. Cells without residents (port, industry along the Duwamish) keep their buildings; the plan moves homes, not workplaces. An estimate from built m² per cell; the count per building is in [seattle-design.md](seattle-design.md)

A city without a railway file (Hamburg, Rotterdam, Miami and the screened cities on 5 December) used to end in `ZeroDivisionError` when the table was printed; the column now shows the count without a change (`test_city_without_rail_or_residents_in_any_zone`).

## Result for Kōchi (v1)

New homes outside both flood zones, residents in each zone, change against today. Our own numbers on the logged grids; the cap 150 row is logged under `kochi.rehousing.cap150.*`.

| Cap, residents per ha of built-up + open | Residents moved | River flood | Coastal flood | Liquefaction | Landslide | Wildfire | Any zone |
|---|---|---|---|---|---|---|---|
| today | 0 | 190,122 | 35,446 | 190,798 | 127,374 | 228,003 | 291,345 |
| 100 | 84,107 | 122,396 (−36%) | 10,724 (−70%) | 140,288 (−26%) | 127,374 (0%) | 228,003 (0%) | 289,966 (0%) |
| **150** | **105,704** | **103,412 (−46%)** | **4,865 (−86%)** | **131,939 (−31%)** | **123,930 (−3%)** | **228,003 (0%)** | **289,024 (−1%)** |
| 200 | 128,781 | 81,033 (−57%) | 1,321 (−96%) | 121,133 (−37%) | 122,913 (−4%) | 228,003 (0%) | 288,067 (−1%) |
| 300 | 171,362 | 39,903 (−79%) | 401 (−99%) | 99,488 (−48%) | 111,549 (−12%) | 228,003 (0%) | 286,158 (−2%) |

At cap 150 the plan fills 1,683 cells (955 ha of built-up + open ground) to exactly 150 per hectare. Kōchi today holds 48 residents per built-up hectare on average and 95 in its densest 1% of cells ([city-safe-ground.md](city-safe-ground.md)); 150 is the low end of the 150 to 350 range in [rehousing-verification.md](rehousing-verification.md).

Built surface in zone at cap 150, an estimate: river flood 17.1 → 9.0 km², coastal flood 3.7 → 0.5 km², liquefaction 16.7 → 11.2 km², landslide 13.1 → 12.4 km², wildfire unchanged. It assumes buildings leave with their residents and new homes bring the city's average built m² per resident; cells without residents (industry, port) keep theirs. The brief counts buildings, the toolkit reports built m², not a count (#i15 is the per-building count).

How to read it:

- **Wildfire does not move.** 78% of residents live in Kōchi's wildland-urban interface, and the ground outside the floods has no room outside it. Answered in place (fuel breaks, building rules) or not at all; the toolkit does not count either
- **The any-zone count barely moves (−1%).** As [city-safe-ground.md](city-safe-ground.md) found, Kōchi has 16 ha clear of all five zones. Under the brief's hazard-by-hazard rule the plan scores; under the union rule PangeAI's agent suggested, Kōchi cannot
- **The cap is the lever.** From 100 to 300 per hectare the river flood row goes from −36% to −79%, at twice the residents moved. The choice is a design one: how dense the new districts are allowed to look in the twin

## Checked against the server

Six 100 m cells of the plan, sent as polygons to `read_sites`, receipt `1b37133e71b8a67d` (logged as `20261206T005359Z-read_sites-db9d24`): the three cells the plan empties most and three it fills.

- All 30 zone shares the server returned equal those of our grid (for example 1, 0.96, 0.91, 0.15, 0.84), and the residents it counts today on the emptied cells equal ours (144.0, 144.0, 130.5). The local score is the server's measure
- The first run had no flood rule. Its most-filled cell, `receiving_1`, lies fully in the river flood zone, 7.8 to 8.7 m deep at the worst case, and outside the liquefaction zone: the program had moved residents from a cell in three zones into a cell in two. Correct by the per-hazard rule, indefensible in a fly-through. The flood rule was added for this reason
- `read_sites` still counts today's population on a polygon, not the `residents` we place on it ([pangeai-mcp-playground.md](pangeai-mcp-playground.md)). The plan's numbers are therefore ours: the server's share times our residents

## What the files hold

| File | What |
|---|---|
| `data/rehousing/kochi.json` | Settings, the grid files used, per cap: residents moved, cells and hectares receiving, per hazard residents and built m² today and in the plan, the any-zone count |
| `data/rehousing/kochi-plan.tif` | The plan at cap 150 on the toolkit's 100 m grid: bands `population_today`, `population_plan`, `change`. For the twin: emptied cells are where parks and water go, filled cells are the new districts |

## Limits

- **Cells, not buildings.** The plan says how many residents a 100 m cell holds, not which buildings stand there. The GeoJSON with footprints and heights the ticket asks for is the next step
- **No distance.** The program does not know who moves where, only how many leave and arrive; a move of 15 km counts the same as one of 1 km. [rehousing-verification.md](rehousing-verification.md) says short moves in groups work best. A transport step (nearest receiving cells first) is the next refinement
- Liquefaction and landslide come from 1 km sources: a 100 m cell inherits a 1 km class
- The flood zones are the worst cases: a cell outside them is outside the 1-in-500-year river flood and the 2100 storm tide, not outside every flood

## Open

1. **Where new homes may go** (`--receive-outside`): both floods (default), every zone but wildfire (moves only 20,408 at cap 150, river flood −11%), or none (river flood −38%, landslide −41%, but people move into flood cells). A product decision for the team
2. **The density cap**: 150 is an assumption; the table shows what each cap buys
3. **The city** (#i2). The same command runs any city in `tools/citybench.py` with `--city`
