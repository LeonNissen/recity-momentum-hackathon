# Seattle with arrivals spread across more blocks

**Historical pre-#i134 comparison, not the adopted plan.** The baseline and spread variant below retain their original inputs and receipts. Their equal-hazard verdict and recommendation apply only to that comparison. Current receiving-ground, move-distance and scored exposure values are in [`data/relocation-proof/summary.json`](../relocation-proof/summary.json) and [`results/exposure.csv`](../../results/exposure.csv); this variant has not been rerun against the adopted zero-zone, built-up-only revision

**I recommend the 80-per-cell, 8,000-per-block variant if spreading arrivals is the priority.** It more than halves the share going to the busiest 100 cells and cuts the busiest block from 12,479 to 8,000 arrivals. It costs 80.0 ha of extra building footprint and adds 169 m to the mean modelled move. Compact sponge uses less land and scores equally on all five hazards.

![Seattle arrivals on the same colour scale](arrivals.png)

This is a comparison for a decision. The map shows people moving in, with water in blue and land in grey. The [variant GeoJSON](seattle.geojson) contains the whole resulting city. [Full results, toolkit call IDs and input hashes](seattle.json)

## What changes

| Measure | Compact sponge | Spread |
|---|---:|---:|
| Residents housed | 709,946 | 709,946 |
| Residents moving | 220,858 | 220,858 |
| Mean move, km | 0.464 | 0.633 |
| Moves within 3 km | 99.38% | 97.50% |
| Residents within 500 m of rail | 225,580 | 225,580 |
| Receiving cells | 2,523 | 3,055 |
| Most arrivals in one cell | 194.1 | 80 |
| Share of arrivals in busiest 100 cells | 8.70% | 3.62% |
| Effective number of receiving cells | 1,861 | 2,897 |
| Effective number of receiving blocks | 40.5 | 43.8 |
| Receiving ground after green reserve, ha | 921.6 | 1,237.6 |
| New building footprint, ha | 229.1 | 309.1 |
| Total city footprint, ha | 4,088.1 | 4,168.1 |
| Estimated buildings citywide | 224,304 | 229,905 |
| Median / maximum storeys in receiving cells | 8 / 8 | 7 / 8 |
| Receiving cells needing eight storeys | 2,472 | 1,234 |

More cells receive new buildings. Fewer need the maximum height. Storeys describe the height needed for the cell population under the existing block assumptions. The file gives cell totals for subsequent building placement. Distances use the existing 20 × 20 cell transport blocks and their centres. A move within one block counts as zero. Street-level trips can be longer.

## Hazard check

Both designs give the same after values before rounding on every scored row. Counts use the share of each grid cell in the toolkit zone, including for mapped buildings assigned by centre. Residents and buildings can occur in several rows.

| Hazard | Residents today | Residents either plan | Built m² today | Built m² either plan | Buildings today | Buildings either plan |
|---|---:|---:|---:|---:|---:|---:|
| River flood | 11,079 | 3 | 6,632,922 | 4,807,058 | 8,357 | 3,281 |
| Coastal flood | 2,872 | 0 | 1,944,458 | 1,472,257 | 2,022 | 1,108 |
| Landslide | 149,575 | 6,052 | 12,553,120 | 2,297,625 | 70,241 | 5,494 |
| Liquefaction | 81,020 | 654 | 9,613,133 | 4,629,965 | 30,330 | 3,514 |
| Wildfire | 15,836 | 19 | 1,650,794 | 180,569 | 9,104 | 665 |

These are grid sums rounded once. The submission table rounds logged values again, so the last displayed square metre can differ. Heat covers zero residents and shaking covers the whole city at this resolution. The submission excludes both from scoring. Citywide shaking therefore includes the additional footprint above. [Published exposure and receipts](../../results/exposure.csv)

Departures stay fixed cell by cell. In all 378 cells held by the historic district rule, buildings stay and nobody arrives. About 7,782 people move out of those cells. The script recounts buildings from the original footprints, retains the same share as the baseline and estimates new counts from added footprint divided by the city mean of 142.76 m². Every receiving cell adds footprint. Zero arrivals and zero added footprint fall in any scored zone.

## Why two limits

The objective for this comparison is to halve the top 100 share and reduce concentration across transport blocks. For each scale, sum the squared shares of all arrivals (Herfindahl index). Its reciprocal gives the number of equally loaded destinations with that concentration. This includes fractional arrivals. The usual map threshold of more than half a resident counts 2,523 baseline destinations, with one smaller positive change. All 3,055 variant destinations clear it.

A cell cap alone can concentrate a neighbourhood. With 80 arrivals per cell and free block totals, the busiest block rises to 15,525 and effective blocks fall to 37.4. I chose 8,000 as a scenario ceiling, equivalent to 100 full 80-arrival cells in a 400-cell block. It is a design choice. The grid boundaries affect this measure.

| Cell cap with block ceiling | Top 100 share | Effective cells | Receiving cells | Mean km | New footprint ha |
|---:|---:|---:|---:|---:|---:|
| 60 | 2.72% | 3,802 | 3,933 | 0.751 | 383.3 |
| **80** | **3.62%** | **2,897** | **3,055** | **0.633** | **309.1** |
| 100 | 4.53% | 2,362 | 2,523 | 0.564 | 269.4 |
| 120 | 5.43% | 2,013 | 2,190 | 0.531 | 243.1 |

All four are feasible. Of the tested caps, 80 is the largest that halves the top 100 share. Moving from 80 to 60 saves another 0.91 percentage points and costs another 74.2 ha of footprint.

## Reproduce and inspect

Run `uv run python tools/spread.py --write` from the repo root. Without the flag it prints the comparison. The command writes only this directory. Run `uv run python -m unittest discover -s tools -p test_spread.py` for the focused checks.

1. [Rebuild compact sponge](../../tools/designer.py) and require exact agreement with its stored scorecard and all 21,990 original shape features. The baseline shape file SHA-256 starts with `884bfc16816a31dd`
2. Preserve each cell’s departures. Allow arrivals only where all five shares are zero, outside the one-cell flood and wildfire margin and held districts, and within 300 m of settled ground. Reuse the existing protected land, slope, data coverage and buildable land masks. Limit room to 320 residents per available hectare after the 10% green reserve, less current residents. Exclude room of half a resident or less. Verify the eight-storey limit using 62.4 m² per resident. [City rules](../../tools/styles.json) · [Solver](../../tools/rehousing.py)
3. Solve a linear transport problem. Supply equals the fixed departures per origin block. Destination capacity sums capped room by block and rail access. Both rail groups share the block ceiling. Require at least the original plan’s arrivals near rail. Minimise resident-km over feasible flows
4. Within each destination group use the fewest cells that fit, preferring smaller receiving ground on equal capacity. Equalise arrivals across that set up to each cell’s capacity. This last step minimises squared arrivals for the chosen set. Equally short flows can have different local layouts
5. Recompute footprint, floors, rail access, conservation and exposure. Stop on a failed constraint. The [comparison code](../../tools/spread.py) reads the [current shapes](../shapes/seattle-compact_sponge.geojson) and writes 21,994 separate features keyed by the same grid IDs, with full precision population, footprint, arrivals and a heritage flag. Empty cells are omitted. Join the existing restoration measures by cell because departures are fixed

Any adoption needs a fresh downstream run, including shelter siting, energy, scenarios, rendered buildings, submission numbers and saved shapes. This experiment evaluates relocation and exposure only.
