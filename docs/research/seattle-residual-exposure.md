# Seattle: why residents remain exposed, and the cost of clearing them

**Historical #i120 experiment, frozen before the 6 December adoption.** The shown plan is now the combined zero-scored-zone, built-up-only revision in [the decision](../decisions.md); the variants below retain their original baseline and files. Do not rerun this historical experiment as though its saved baseline were the current shown plan


Ticket #i120 · Separate experiments, **not an adopted plan** · The shown compact sponge raster, saved shapes ref `100a3899a9ca918e`, scenario table and README headline numbers are unchanged

Evidence: [`analysis.json`](../../data/residual-exposure/seattle/analysis.json), [`residual-cells.csv`](../../data/residual-exposure/seattle/residual-cells.csv), executable [`tools/residual_exposure.py`](../../tools/residual_exposure.py). These are our calculations on the logged toolkit grids; the scored counts remain the toolkit-zone shares times population, rather than people physically located inside a surveyed hazard boundary

## The answer a judge gets: two sentences per hazard

**Coastal.** The scored coastal zone is empty, while our separate +3.517 m bathtub places 933.6 residents in water across 87 cells outside that zone, including new arrivals; none are held there for heritage. These cells are on the freshwater lake/ship-canal shores, and closing the model's connection across the Chittenden Locks removes all 933.6 without moving anyone, so this is evidence of omitted water-control connectivity rather than proof that those residents face that coastal flood

**Landslide.** The remaining 6,052.2 zone-weighted residents occupy 620 cells containing 15,759.8 residents in total, with 5,195.0 of the exposure in partial cells and 857.1 in full-zone cells; none is in a held heritage cell. The solver deliberately trades away 1% of its combined normalised hazard reduction to avoid moves, and a zero-tolerance rerun clears the zone with the same capacity, rail, heritage and eight-floor rules

**Liquefaction.** The remaining 653.7 zone-weighted residents are in 88 partial cells containing 2,859.2 residents, with zone shares from 4% to 40% and no heritage contribution. They remain because of the same movement-saving objective tolerance, not a shortage of receiving ground; the 1 km susceptibility source limits what we can say about individual buildings but does not force these residuals

**Wildfire.** The remaining 18.8 zone-weighted residents occupy 62 partial cells containing 732.9 residents, at zone shares of 1% to 9%, including only 0.0205 of weighted exposure in heritage. Heritage keeps buildings rather than residents, so the zero-tolerance rerun clears these cells too; the small residual reflects the objective trade-off rather than a fire-protection calculation

**River.** The scored residual is 3.1 zone-weighted residents in eight cells containing 115.7 residents at 2% to 3% zone share, while sampling the toolkit's finer depth map over the plan gives 8.4 residents in water, rounded to eight in the scenario table. The tolerance explains the scored residual and different grid/mask sampling explains the additional fine-map exposure: clearing the five scored zones alone leaves 0.64 in the fine river mask, whereas explicitly clearing every cell sampled by that mask removes it

## Why the solver does this

`rehousing.solve_full` first minimises `sum_h (share_h @ plan) / (share_h @ today)`, then permits 1% of that gain to be given back while minimising moves, and finally shortens moves under the same exposure budget. In Seattle the attainable first-stage exposure is zero in all five zones, making the allowed normalised residual **0.05**; the saved plan's residual sum is **0.0500000000**, exhausting that allowance. This is a relative budget on the aggregate objective, not a 1% limit per hazard: landslide can retain more than 1% while the other zones retain less

`rehousing.evaluate` bars **new arrivals** from touched hazard cells and the configured margin; it does not require existing residents to leave. Partial-cell shares make a whole-cell evacuation less attractive to the movement minimiser because all residents must move to remove only the fraction counted in a zone. `held` zeroes arrivals and retains built surface but permits residents to leave; keeping buildings for heritage is not a residential lock. The zero-tolerance diagnostic retains rail population, available buildable/open ground, protected/slope/unknown-data exclusions, the settlement-edge rule, green reserve and the same fitted density cap, ruling out those constraints as the reason zero exposure was not reached

The 1 km landslide and liquefaction source is a resolution limit, **not a verified causal explanation for the solver residual**. A clean grid cell is not an engineering certificate of safety, and moving everyone out of a susceptibility class does not simulate slides, shaking, settlement or fire damage

## Where the coastal 934 actually are

![Exact coastal residual cells and solver district IDs](../../data/residual-exposure/seattle/coastal-map.png)

The exact level is **+3.517 m**, from `check_city` call `91365d9e4bb2bf67`; +3.5 m is shorthand and gives a different count. Replaying `coast_flood.bathtub` and `hazcommon.plan_on_fine` reproduces **2,727.10 today and 933.60 in the shown plan**

Every one of the 87 inhabited residual cells has **zero coastal share on the 100 m scored grid**, and none is heritage. **664.00** of the exposure occurs in cells that gained residents; proportional attribution within those cells assigns **612.41** to newcomers and **321.19** citywide to retained residents. This attribution inherits `plan_on_fine`'s spatial assumption, not surveyed addresses: it scales today's 20 m population pattern by the 100 m plan/today ratio, distributes arrivals evenly only where a coarse cell was empty, and normalises to conserve the city total

The table uses the solver's **20 × 20 raster-cell district IDs**, the same definition as the phasing experiment, not Seattle municipal districts. Centres below are means of the affected cell centres, not district offices; exact polygons, cell IDs, row/column, all hazard shares, before/after residents and exposure are in [`coastal-cells.geojson`](../../data/residual-exposure/seattle/coastal-cells.geojson) and [`coastal-cells.csv`](../../data/residual-exposure/seattle/coastal-cells.csv)

| Solver district | Affected cells | Centre longitude, latitude | Residents in bathtub water | All residents in those cells |
|---|---:|---|---:|---:|
| 63 | 20 | -122.324266, 47.649922 | 69.74 | 410.47 |
| 64 | 15 | -122.311046, 47.647631 | 367.73 | 735.68 |
| 66 | 3 | -122.278227, 47.648888 | 11.68 | 52.52 |
| 76 | 11 | -122.338741, 47.632719 | 85.29 | 151.67 |
| 77 | 15 | -122.329252, 47.636252 | 122.95 | 300.25 |
| 78 | 8 | -122.314497, 47.643162 | 43.55 | 56.39 |
| 80 | 4 | -122.276431, 47.638109 | 71.18 | 283.20 |
| 90 | 1 | -122.336618, 47.626431 | 0.07 | 0.84 |
| 136 | 1 | -122.275532, 47.569837 | 0.58 | 4.85 |
| 164 | 3 | -122.263255, 47.526418 | 14.92 | 75.28 |
| 165 | 5 | -122.260800, 47.522406 | 145.34 | 403.45 |
| 180 | 1 | -122.242295, 47.511446 | 0.56 | 6.97 |
| **Total** | **87** | | **933.60** | **2,481.58** |

### The missing connection control matters more than inland attenuation

The existing model uses one connected below-level raster with eight-neighbour connectivity, **no lock operation, dam, defence, drainage or lake-level boundary condition**. Its raw elevation samples at Lake Union (-122.335, 47.640) and Lake Washington (-122.260, 47.620) both equal **3.0 m**; they connect to sea water at +3.517 m, producing 0.517 m in the unmasked diagnostic, even though the scored coastal band is zero at both samples. Permanent-water cells are excluded from the resident counts, but still transmit the model connection to shoreline cells

USACE describes the [Chittenden Locks](https://www.nws.usace.army.mil/Missions/Civil-Works/Locks-and-Dams/Chittenden-Locks/) as maintaining freshwater lake levels and separating them from Puget Sound; its [level notice](https://www.nws.usace.army.mil/Media/News-Releases/Article/4449602/usace-officials-advise-boaters-to-expect-earlier-high-water-levels-in-lakes-was/) also distinguishes project datum from NAVD88. Those levels cannot simply be subtracted from the toolkit's EGM2008 surface elevations; source metadata and references are saved in [`locks-source.json`](../../data/residual-exposure/seattle/locks-source.json)

As a causal diagnostic only, we set a broad rectangle across the locks to an impassable elevation: longitude -122.399 to -122.396, latitude 47.662 to 47.670 (**765 fine cells**), retaining the same sea seed outside it and the same people. The bathtub residual becomes **0.00** without changing any residents or ground in the plan. This verifies the numerical dependence on the omitted connection; it does **not** validate that rectangle as surveyed flood protection, certify lock survival at the worst tide, or establish actual future lake flood levels. The toolkit's 0.5 m/km inland attenuation and its different coastal rule also differ from our bathtub, but the lock-cut experiment isolates a sufficient cause for these residual points

## Measured alternatives, kept separate

Each relocation intervention starts from the **saved shown plan**, uses `rehousing.solve_full` with a binary clearance target and zero tolerance, then minimises additional movers and their block-to-block travel. Receiving capacity follows the unchanged designer rules; extra arrivals also stay off every positive scored share, the fine river-water cells, the bathtub cells and a one-cell coastal margin. Heritage buildings stay, everyone remains inside the city, rail-access population never falls, and no scored resident or built-footprint row rises

The zero-tolerance row is a diagnostic **full solve from today**, so it can rearrange safe receivers compared with the saved plan; use the incremental clearance rows to measure a minimal change to that plan. Relocation variants retain the **eight-floor limit**; the raised-floor thought experiment adds a nonhabitable level. “Ground” is the designer's total receiving buildable ground after the 10% reserve, counted for a cell gaining more than 0.5 residents, not additional untouched land sealed or a surveyed building footprint

| Alternative | Coast bathtub residents | Landslide zone residents | River / coast / liquefaction / wildfire zone residents | Additional movers against shown | Total movers from today | Receiving ground ha (change) | New floors median / max |
|---|---:|---:|---|---:|---:|---:|---|
| Shown plan | 933.6 | 6,052.2 | 3.1 / 0 / 653.7 / 18.8 | 0 | 220,858.4 | 921.6 (+0) | 8 / 8 |
| Original rules, zero tolerance | 927.6 | 0 | 0 / 0 / 0 / 0 | 40,919.9† | 240,211.6 | 996.8 (+75.2) | 8 / 8 |
| Coastal setback: empty every 100 m cell sampled by bathtub water | 0 | 6,043.4 | 3.1 / 0 / 653.7 / 18.8 | 2,481.6 | 222,004.4 | 927.1 (+5.5) | 8 / 8 |
| Raised occupied floors, geometric assumption only | 933.6 horizontally; assumed dry occupied floors | 6,052.2 | 3.1 / 0 / 653.7 / 18.8 | 0 | 220,858.4 | 921.6 (+0) | Up to 8 residential + 1 nonhabitable level |
| Clear remaining landslide cells | 928.1 | 0 | 3.1 / 0 / 647.3 / 17.2 | 15,759.8 | 236,618.2 | 985.5 (+63.9) | 8 / 8 |
| Clear remaining cells in all five scored zones | 928.1 | 0 | 0 / 0 / 0 / 0 | 19,353.2 | 240,211.6 | 1,000.1 (+78.5) | 8 / 8 |
| Clear five zones **and** fine coastal/river water | 0 | 0 | 0 / 0 / 0 / 0 | 21,837.3 | 241,360.0 | 1,007.2 (+85.7) | 8 / 8 |

† A rerun changes which safe cells receive residents; 40,919.9 is the population decrease from the shown distribution, not the increase in movers from today's city. For the incremental alternatives, “additional movers against shown” is also a distribution comparison: arrivals already moving in the shown plan can be routed directly to the variant destination, so it need not equal the increase in total movers from today

The landslide intervention removes **6,052.2 weighted exposure by moving 15,759.8 whole-cell residents**; moving only 6,052 individuals would presume knowing their position within partial cells, which these grids do not give. The five-zone intervention moves **19,353.2** residents, a union rather than a sum of the per-hazard cell totals because hazards overlap. The five-zone-plus-water intervention removes the remaining **8.36** river-water residents as well as bathtub water; five-zone clearance alone leaves **0.64** in the fine river mask

### Raised ground floors: measurable geometry, no scoring credit

An in-place thought experiment raises all occupied floors in the **87 affected cells**, accommodating **2,481.6 residents**, above the maximum sampled model depth per cell plus an **assumed 0.5 m freeboard**. The largest required raise is **2.017 m**: one additional nonhabitable ground level at the style's assumed **3 m/storey**, **zero additional moves**, **zero additional receiving ground**, and **154,850 m²** of occupied floor area to elevate using the existing **62.4 m²/person** assumption. The existing receiving blocks are already eight residential floors, so adding that level to an affected eight-floor block makes **nine total levels**; retaining the eight-total-level limit would require lost housing capacity to be re-housed, which this geometry-only estimate does not solve

Before/after **occupied floors below the assumed water level** is treated geometrically as protected after the raise, but the original horizontal count remains **933.6 residents in bathtub cells**, and the scored coastal count remains **zero**. There are no elevations of actual occupied floors, foundation checks, structural costs, dry access or lifeline design in the data; this is neither a validated reduction from 934 to zero exposed residents nor a dollar cost estimate. For those reasons it receives no claimed scoring benefit

## Recommendation for Felix

**Adopt the five-scored-zone clearance variant if choosing a revised hand-in plan; do not adopt a coastal setback or raised-floor programme just to erase this bathtub count.** Five-zone clearance removes an avoidable optimiser concession under the existing planning rules, at **19,353 additional residents moved** and **78.5 ha more receiving ground**, retaining eight floors; heritage buildings and all checked non-increase rules survive. It is a defensible safety-first trade-off, but the extra whole-cell moves are real and susceptibility boundaries remain coarse

The coastal alternative spends relocation effort primarily correcting an unvalidated lake/sea connection in our visual model. Fix and validate that water boundary first; if a verified coastal/lake flood model still reaches homes, the separate setback and raised-floor calculations give the scale of the response. The all-zones-and-water alternative is a conservative contingency against our current masks, not my recommended plan change

**Nothing was switched by this historical experiment. The later adoption is #i134.** Adoption requires Felix's decision, a full design regeneration and downstream checks, and a newly saved whole-city shapes ref before hand-in; the then-current `100a3899a9ca918e` is now stale and preserved only with the previous variant. All variant rasters live under [`data/residual-exposure/seattle/`](../../data/residual-exposure/seattle/) and must not overwrite `data/rehousing/`, `data/styles/`, `data/shapes/`, `results/exposure.csv` or README headlines

## Reproduction and verification

```sh
uv run python tools/residual_exposure.py
uv run python -m unittest discover -s tools -p test_residual_exposure.py
uv run python tools/calllog.py check --used data/residual-exposure/seattle/analysis.json
make check
```

`analysis.json` includes the saved raster SHA-256, each variant's population, moves, ground, floors, zone residents, zone built footprint, rail population, fine-water counts and receipts. `plans.npz` stores the exact double-precision arrays; each variant also has its own float32 GeoTIFF using the existing writer. Inputs are the logged 100 m city grids plus 20 m calls `d3c7c9c89492eacb` and `ce4ba5659c43fecf`; supporting code and data hashes are in the new own-data call record. No web service, paid model, shape upload or publication is part of reproduction
