# Exposure counter: residents and buildings per hazard zone, today against a design

> Written before the Seattle decision of 5 December: current Seattle numbers are in [docs/research/seattle-design.md](seattle-design.md) and [README.md](../../README.md)

Ticket #i15, 5 December 2026. The Hazard-proof score (30 points) is "fewer people and buildings in harm's way than today's city in each worst case, hazard by hazard", re-run by PangeAI with their tools ([challenge-brief.md](../challenge-brief.md)). `tools/exposure.py` is that count on our side: one row per hazard, residents and buildings, today and after a design, so a design can be tested before it is handed in.

**Seattle is the adopted city ([decisions](../decisions.md)); the following examples are historical solver comparisons.** The tool takes the city as a parameter and runs for all 11 cities of `tools/citybench.py`. San Francisco and Kōchi below are examples, and the two designs are the unreviewed output of the re-housing solver (#i16), not a plan of ours.

## What is checked and what is ours ([EVID-1])

| Number | Source | Status |
|---|---|---|
| Residents and built m² per zone, today | 100 m grids of `export_grid`, compared with `check_city` | Checked: 142 of 152 numbers over 11 cities agree within 0.1%, the largest relative difference among them is 8.2e-05; the other 10 (8 coastal flood, 2 Hamburg built m²) differ for two known reasons, see "Against check_city" |
| Buildings per zone, today | Footprints of `export_features`, binned to the grid by us | **Our own number.** The toolkit has no building count; `check_city` gives built m² only. Logged with source and step |
| Everything "after" | Our rules on a design file | **Our own number.** How PangeAI re-runs a redesigned city is not known (open question in [geoffrey-interview.md](geoffrey-interview.md)) |

## Method

1. **Zones.** For each hazard the grid holds the share of every 100 m cell that lies in the worst-case zone (`<hazard>:in_zone`; for coastal flood the band `flood_coast`). The same files and the same count as `citybench` (#i10).
2. **Residents in a zone** = residents of the cell × the cell's share, summed over the city. **Built m²** the same with the `built_surface` band. These two are the toolkit's own measures and are the ones compared with `check_city`.
3. **Buildings.** Every footprint is put on the cell under the mean corner of its largest part and counted × that cell's share. A building on a cell that is 30% in the zone counts as 0.3 buildings: the count is an expected number, because the grid does not say which part of a cell is in the zone. A footprint outside the boundary (a cell without population data) is not counted.
4. **Residents per building** (the "apportioning" of the ticket): a cell's residents are split over the buildings on it by floor area, footprint m² × storeys. Storeys are `num_floors`, else height ÷ 3 m, else 1 (assumption, `FLOOR_HEIGHT_M`). The data has no building use, so a shop gets residents like a house. Residents of a cell without any footprint stay on the grid and are reported: 18,953 in Kōchi (6%), 12,783 in San Francisco (2%). Because zones are known per cell, apportioning does not change a row of today's table; it is what lets a design be written building by building.
5. **Rows.** The five zones a move can lower (river flood, coastal flood, liquefaction, landslide, wildfire), then heat and quake shaking, marked: heat is city-wide where it occurs and shaking is compared "via liquefaction" by `check_city`. PangeAI's product agent wants every hazard of the brief as a row, heat included ([geoffrey-interview.md](geoffrey-interview.md), not the judges' confirmed procedure).
6. **Any zone** is one extra line, never the headline: a resident in two zones counted once, zones inside a cell taken to overlap fully (the low end of `citybench`'s range).
7. **Not modelled is never "outside".** Residents on cells where a hazard has no data are a column of their own.

### A design

| Input | What it is | Rules for "after" |
|---|---|---|
| `--design-grid plan.tif` | Residents per 100 m cell after the design, on the city's grid: the output of `tools/rehousing.py` | Residents: counted as today. Buildings and built m² (assumptions): a cell that loses residents loses the same share of its buildings and built m²; a cell without residents keeps its buildings; new residents bring the city's average built m² per resident and one new building per N residents, N = today's mean residents per building that houses anyone (Kōchi 2.3, San Francisco 5.2; `--residents-per-new-building` changes it). A larger N means fewer new buildings, so the default is the cautious end |
| `--design design.geojson` | Every building of the city after the design: the toolkit's building schema plus `residents` per feature (optional `built_m2`, `height_m`) | Each feature's residents and the feature itself × the share of the cell under it. `--write-buildings` writes today's city in this schema as a starting file; residents of cells without a footprint are kept as `placeholder: true` squares that carry residents and are not counted as buildings. Counting that file gives today's table back exactly (tested) |

The tool also checks the lock **everyone stays** (residents after = residents today) and lists every row that went up. Either one makes it exit with 1. The two starred rows are listed apart and do not set the exit code (#i72): shaking holds the whole city (`check_city` marks `quake_pga` as `city_wide` and compares it "via liquefaction", Seattle receipt `91365d9e4bb2bf67`), so with everyone staying no move can lower it, and a plan whose new homes are larger than the ones left raises its built m².

**Verdict per row**, the brief's test: `down` when residents and buildings both fall, `partly down` when only one does, `unchanged`, `up`, `empty today`. PangeAI's product agent gave nothing for a hazard whose count does not fall.

## Against check_city

Tolerance: 0.1% of the row, or 1 resident / 1 m². Run `uv run python tools/exposure.py --city all`.

| City | Numbers within 0.1% | Differ, known reason |
|---|---|---|
| Kōchi, San Francisco, Miami, Charleston, Norfolk, Honolulu | 14 of 14 each | 0 |
| Portland | 12 of 12 (coastal flood not modelled, no row to compare) | 0 |
| Lisbon, Rotterdam, New Orleans | 12 of 14 each | 2 each: coastal flood residents and built m² |
| Hamburg | 10 of 14 | 4: coastal flood (2), built m² in river flood and wildfire (2) |

The two reasons, both found in #i10 ([city-safe-ground.md](city-safe-ground.md), "Method"):

- **Coastal flood partly not modelled** (Lisbon 35% of residents, Rotterdam 49%, New Orleans 95%, Hamburg 100%). The grid band is the share of a cell's *known* points in the zone; `check_city` counts unknown points as outside. Ours is higher: Rotterdam 163,311 against 153,037 residents, New Orleans 20,685 against 18,024, Lisbon 406 against 249; Hamburg 0 against 141. The table prints both, `check_city` is the yardstick.
- **Hamburg's grid is a box**, the city cut out of it with one population grid per piece of the boundary; built m² on edge cells differs by 0.15% (river flood) and 0.40% (wildfire).

No difference is unexplained. A city with either problem shows it in the tool's output.

Seattle, the team's city, is in [seattle-design.md](seattle-design.md) and `results/exposure.csv`: every counted row falls, residents, built m² and buildings; the starred heat and shaking rows are listed apart and not counted.

## Example: San Francisco

`uv run python tools/exposure.py --city san_francisco --design-grid data/rehousing/san_francisco-plan.tif --name rehousing-cap150`. Today from `check_city` `8be3bdb7e45f69b1` (residents and built m², our count agrees to 2.4e-08) and 162,984 footprints of three `export_features` calls. The design: `tools/rehousing.py --city san_francisco`, cap 150 residents per hectare, 240,389 residents moved.

| Hazard | Residents today | Residents after | Buildings today | Buildings after | Built km² today | Built km² after | Verdict |
|---|---|---|---|---|---|---|---|
| River flood, 1 in 500 years | 43 | 0 (−100%) | 32 | 11 (−65%) | 0.04 | 0.02 (−42%) | down |
| Storm tide 1 in 1000 years plus sea level 2100 | 2,292 | 0 (−100%) | 705 | 399 (−43%) | 1.11 | 0.71 (−36%) | down |
| Quake: liquefaction | 92,675 | 150 (−100%) | 18,875 | 1,492 (−92%) | 4.98 | 1.26 (−75%) | down |
| Landslide | 318,480 | 200,937 (−37%) | 73,783 | 44,665 (−39%) | 13.43 | 8.32 (−38%) | down |
| Wildfire | 86,158 | 208 (−100%) | 18,776 | 521 (−97%) | 3.16 | 0.24 (−92%) | down |
| Heat 2041 to 2060 * | 0 | 0 | 0 | 0 | 0 | 0 | empty today |
| Quake: shaking * | 832,183 | 832,183 | 162,984 | 155,439 (−5%) | 34.12 | 34.03 | partly down |

Any of the five zones, at least: 433,374 residents and 98,325 buildings today; after 201,293 (−54%) and 46,149 (−53%). Liquefaction is not modelled for 12,002 residents. Everyone stays: holds. Rows up: none.

## Example: Kōchi

`uv run python tools/exposure.py --city kochi --design-grid data/rehousing/kochi-plan.tif --name rehousing-cap150`. Today from `check_city` `6c2976cefa52c228` (our count agrees to 2.4e-09) and 120,451 footprints (`export_features` `8f6e091e364e419c`). The design: the plan of #i16, cap 150, 105,704 residents moved ([rehousing-solver.md](rehousing-solver.md)).

| Hazard | Residents today | Residents after | Buildings today | Buildings after | Built km² today | Built km² after | Verdict |
|---|---|---|---|---|---|---|---|
| River flood, 1 in 500 years | 190,122 | 103,412 (−46%) | 78,628 | 40,218 (−49%) | 17.11 | 8.98 (−48%) | down |
| Storm tide 1 in 1000 years plus sea level 2100 | 35,446 | 4,865 (−86%) | 11,285 | 1,679 (−85%) | 3.65 | 0.46 (−87%) | down |
| Quake: liquefaction | 190,798 | 131,939 (−31%) | 76,981 | 50,861 (−34%) | 16.70 | 11.23 (−33%) | down |
| Landslide | 127,374 | 123,930 (−3%) | 56,133 | 52,575 (−6%) | 13.09 | 12.35 (−6%) | down |
| Wildfire | 228,003 | 228,003 (0%) | 98,292 | 95,155 (−3%) | 20.57 | 20.55 (0%) | partly down |
| Heat 2041 to 2060 * | 0 | 0 | 0 | 0 | 0 | 0 | empty today |
| Quake: shaking * | 293,207 | 293,207 | 120,451 | 119,796 (−1%) | 27.18 | 26.91 (−1%) | partly down |

Any of the five zones, at least: 291,345 residents and 119,735 buildings today; after 289,024 (−1%) and 118,056 (−1%). Liquefaction is not modelled for 2,779 residents. Everyone stays: holds. Rows up: none. The resident numbers equal the solver's own ([rehousing-solver.md](rehousing-solver.md)).

\* not a row a move inside the city can lower.

What the two examples show, as a reading and not a decision: with the same solver setting every one of the five rows falls in San Francisco, four of them to near 0; in Kōchi the wildfire row keeps all its residents and 99% of residents stay in some zone, because almost no ground lies outside all five ([city-safe-ground.md](city-safe-ground.md)).

## Per building: in or out (#i48)

`tools/building_flags.py` gives every footprint one answer per hazard instead of its cell's share. Done for Seattle, 5 December; our own count on toolkit data ([EVID-1]), receipts `seattle.exposure.per_building.*`.

- **Zone grids**: `export_grid` of `flood_river`, `flood_coast` and `wildfire` at 10 m, the finest cell the toolkit offers, in eight bbox strips over the city (one call holds at most 1,000,000 cells): `5b2cb42ea1e9f727`, `b35eb402f9a18571`, `05475587ecd4ea15`, `b2df7a4115d09095`, `9f89983dba92f204`, `cace55295cfca1f9`, `9c4ed1b953cb7e1f`, `f474146659378f8b`. At 10 m every cell is 0 or 1 in the zone bands (checked on all eight files). The sources are coarser for two of them: river flood 90 m, coastal flood 30 m, wildfire 10 m
- **Test**: each footprint is drawn on the 10 m grid on its own, every cell it touches counted. **Touch** = at least one of its cells is in the zone. **Majority** = half or more of its cells
- **Liquefaction and landslide**: 1 km at the source, so a finer export adds nothing. The building is in when the zone holds half or more of the 100 m cell under its centre (same number in both columns)
- **Residents per building**: as in the cell count, each 100 m cell's residents split over its footprints by floor area. 689,394 of 709,946 residents stand in a footprint; the rest live on cells without one

Seattle, 300,577 footprints inside the boundary:

| Hazard | Buildings, touch | Buildings, majority | Buildings, cell share (above) | Residents, touch | Residents, majority | Residents, `check_city` |
|---|---|---|---|---|---|---|
| River flood, 1 in 500 years | 9,101 | 8,587 | 8,357 | 12,343 | 10,439 | 11,079 |
| Storm tide plus sea level 2100 | 2,231 | 1,730 | 2,022 | 1,783 | 923 | 2,872 |
| Quake: liquefaction | 30,518 | 30,518 | 30,330 | 76,766 | 76,766 | 81,020 |
| Landslide | 70,879 | 70,879 | 70,241 | 144,925 | 144,925 | 149,575 |
| Wildfire | 9,936 | 9,239 | 9,104 | 16,427 | 14,715 | 15,836 |
| Any of the five | 98,649 | 98,137 | | 208,312 | 206,766 | |

The difference between the two counts: per building, touch is 9% above the cell-share count for river flood, 10% for storm tide and 9% for wildfire; majority is 3% above, 14% below and 1% above. For liquefaction and landslide the two differ by under 1%. The residents columns are below `check_city` wherever residents of a zone cell stand in no footprint or in a footprint on the dry part of the cell; `check_city` stays the number for residents, the building columns are the new information. Storm tide shows the largest gap (1,783 against 2,872 residents). Hypothesis, not verified: the coastal zone runs along the shore, where a 100 m cell is part water and part land and the footprints stand on the land part.

Which column to show is a choice: touch is the cautious one (a building with one corner in the water is counted), and the one we recommend for the twin's colour and for any building number in the pitch.

## After the adopted plan (#i99, #i134)

Generated by `tools/refresh_plan_docs.py` from the adopted 6 December plan; all after-counts are our model on toolkit data, not a new server validation

Building totals remain weighted expected counts, not independently identified after-buildings. Cells losing residents lose the same share of their buildings; heritage buildings stay. New footprint is the style's block footprint divided by today's mean building footprint, not a surveyed count of new blocks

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

### Stated uses on resident-free hazard cells (#i134)

7,154 distinct original footprints have planning-only use assignments. The source footprints have no use labels; weighted counts and footprint-touch counts reconcile to the retained resident-free parts above. Hazards overlap, so hazard rows cannot be added into unique buildings

| Hazard | Proposed use class (planning rule) | Weighted buildings | Footprint-touch buildings |
|---|---|---:|---:|
| flood_river | nonoccupied_heritage_preservation | 53.50 | 68.00 |
| flood_river | flood_tolerant_nonoccupied_storage | 574.19 | 691.00 |
| flood_river | nonoccupied_restricted_asset | 2,651.26 | 2,797.00 |
| flood_coast | nonoccupied_heritage_preservation | 3.15 | 4.00 |
| flood_coast | flood_tolerant_nonoccupied_storage | 258.74 | 268.00 |
| flood_coast | nonoccupied_restricted_asset | 846.53 | 1,053.00 |
| liquefaction | nonoccupied_heritage_preservation | 310.10 | 306.00 |
| liquefaction | flood_tolerant_nonoccupied_storage | 0.00 | 0.00 |
| liquefaction | nonoccupied_restricted_asset | 2,939.88 | 2,953.00 |
| landslide | nonoccupied_heritage_preservation | 470.42 | 476.00 |
| landslide | flood_tolerant_nonoccupied_storage | 0.00 | 0.00 |
| landslide | nonoccupied_restricted_asset | 2,167.88 | 2,199.00 |
| wildfire | nonoccupied_heritage_preservation | 57.16 | 57.00 |
| wildfire | flood_tolerant_nonoccupied_storage | 0.00 | 0.00 |
| wildfire | nonoccupied_restricted_asset | 596.52 | 639.00 |

The fine footprint-touch count also retains assets on cells with after-plan residents. They are outside this resident-free ledger and receive no nonoccupation label. Zero scored grid residents is not a household/building-occupancy safety claim

| Hazard | Retained footprint-touch buildings on resident cells, excluded |
|---|---:|
| flood_river | 21.00 |
| flood_coast | 3.00 |
| liquefaction | 0.00 |
| landslide | 0.00 |
| wildfire | 6.00 |

Mapped function rules use separate site units, not the footprint counts above. No destination is assigned and no relocation or exposure reduction is credited

| Hazard | Source function | Exposed mapped sites subject to rule | Sites with unknown hazard cells |
|---|---|---:|---:|
| flood_river | school | 6 | 0 |
| flood_river | hospital | 0 | 0 |
| flood_river | port | 10 | 0 |
| flood_river | hazmat | 5 | 0 |
| flood_coast | school | 0 | 0 |
| flood_coast | hospital | 0 | 0 |
| flood_coast | port | 11 | 0 |
| flood_coast | hazmat | 5 | 0 |
| landslide | school | 58 | 0 |
| landslide | hospital | 1 | 0 |
| landslide | port | 6 | 0 |
| landslide | hazmat | 0 | 0 |
| liquefaction | school | 27 | 3 |
| liquefaction | hospital | 1 | 0 |
| liquefaction | port | 8 | 2 |
| liquefaction | hazmat | 4 | 0 |
| wildfire | school | 7 | 0 |
| wildfire | hospital | 2 | 0 |
| wildfire | port | 0 | 0 |
| wildfire | hazmat | 0 | 0 |

- **status**: planning rule, not a measured property or completed conversion of any building
- **source_use_attributes**: The exported Seattle building features provide ID/height/floors, not use classes. Unknown remains unknown.
- **nonoccupied_heritage_preservation**: Keep the protected physical building; no residential or regular public/work occupancy in the scored zone. Preservation and event access require a site-specific assessment; no safety credit.
- **flood_tolerant_nonoccupied_storage**: On resident-free cells touched by floods but no scored ground/fire hazard: designate only flood-tolerant, nonhazardous, nonoccupied storage pending survey and retrofit. No school, care or sleeping use. This is a proposed conversion class, not an identified port/industrial building.
- **nonoccupied_restricted_asset**: On scored landslide/liquefaction/wildfire cells: closed, mothballed shells or noncritical monitoring/landscape equipment enclosures, with no regular occupancy. Decommission occupied functions and restrict access. Retained physical assets remain exposed; no structural adequacy is inferred.
- **school_care**: Relocate school, childcare, healthcare and residential-care functions outside all five scored zones. The footprint exports do not identify these uses. The separate #i150 OSM audit identifies school/hospital sites, not a complete care inventory or building-use join; those mapped sites receive a planning rule below, with no destination or completed-relocation credit.
- **port_industry**: Retain port/industrial functions only after identification and site-specific review, with flood-compatible equipment/storage, no hazardous releases and no vulnerable/sleeping use. No regular occupancy is authorised by this ledger. These exports do not identify which buildings are port or industry.
- **occupancy_limit**: Zero residents is a census-grid quantity, not measured zero workers or visitors. The nonoccupation rule is a future planning commitment; compliance is unmeasured.
- **scoring**: No building is removed or made safe in the scored account by assigning a use. All physical retained buildings stay in exposure.csv.

#i150 OSM site/campus groups, not footprint-use assignments or complete care/industrial inventories. Existing-site exposure stays unchanged until sourced destinations exist. Function relocation costs and service continuity are outside the residential mover/floor budget. No destination geometry is assigned, so the functional-exposure audit retains its conservative existing-site exposure. Moving a residential census cohort does not move a school or hospital automatically

## Files

| Path | What |
|---|---|
| `data/exposure/<city>.json`, `.csv` | Today's table for each of the 11 cities; the JSON also holds the check against `check_city` |
| `data/exposure/<city>--<design>.json`, `.csv` | Today against a design. CSV columns: `hazard`, `residents_today`, `residents_after`, `buildings_today`, `buildings_after`, `built_m2_today`, `built_m2_after`, `verdict`, `check_city_residents_today`, `check_city_built_m2_today`, `call_id_today`, `buildings_call_ids`, `source_step_after` |
| `data/rehousing/san_francisco-plan.tif`, `.json` | The example design for San Francisco, made with `tools/rehousing.py --city san_francisco --write` |
| `data/exposure/<city>--<style>-buildings.json`, `.md` | Buildings per zone after the plan of a style (#i99), by part, by cell share and per footprint |
| `data/exposure/seattle-buildings.json` | Per-building count (#i48): the table above, the `call_id`s of the zone grids and footprints |
| `data/exposure/seattle-building-flags.csv` | One row per building that touches at least one zone (98,649): `id` (the footprint's id in `export_features`), `lon`, `lat`, `residents`, then `<hazard>_touch` and `<hazard>_majority` as 0 or 1. A building not listed is outside all five |
| `data/calls/*-own-*.json` | Receipts: keys `<city>.exposure.<hazard>.buildings_today` and `<city>.exposure.<design>.<hazard>.<residents|buildings|built_m2>_after` |

The CSV is laid out as the `results/exposure.csv` PangeAI's product agent named as the second file it would open; copying the chosen city's file there is part of #i37, after #i2.

## Limits, and what was done about each

| Limit | What we did |
|---|---|
| Zones are known per 100 m cell, not per building: a building is counted by its cell's share, not as in or out | Stated as an expected count. Done for Seattle (#i48, section "Per building"): each footprint tested against 10 m zone grids. Other cities need their own fine grids (`FINE` in `tools/building_flags.py`) |
| No building count in the toolkit, so PangeAI cannot re-run ours with one call | Logged as our own number with the footprint files' `call_id`s and the step; built m², which `check_city` does return, is shown next to it |
| "After" buildings from a grid plan follow a rule, not footprints | Rule stated in the output (`source_step_after`); a GeoJSON design with real footprints is counted without the rule |
| No building use and sparse heights outside the US (Kōchi: mostly no height) | Residents are split by footprint × storeys with 1 storey where the height is missing; it moves residents only inside a cell, so no row changes |
| Whole-city footprints are logged for Kōchi, San Francisco, Lisbon and Hamburg only | The other seven cities get residents and built m²; footprints are at most 5 `export_features` calls per city, to be made for the chosen city (`BUILDINGS` in `tools/exposure.py`) |
| Heat is a 28 km layer: 0 or every resident | Shown as a row, marked; no design of ours changes it |
| A defence in place (dike, raised floor) is not counted | The count is where people and buildings stand. Whether a defence counts is an open question for the organisers ([challenge-brief.md](../challenge-brief.md)) |
