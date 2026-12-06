# Seattle 2080: a city that keeps everyone and gets out of harm's way

Our entry to PangeAI's "Utopia vs the Earth" challenge at the MomenTUM Hackathon, San Francisco, 5–6 December 2026.

**Team:** FFL · **PangeAI organisation:** Leon Nissen's Organization + Florian Hörberg's Organization + Felix Schäfer's Organization · **Film:** **TODO: film link (YouTube) or zipped MP4 in `film/`**

![Seattle 2080, proposed city](twin/future/preview.jpg)

## The idea

Seattle has 709,946 residents and four real hazards in PangeAI's data: landslides, liquefaction, river floods and wildfire, plus coastal storm tide.

A wall or a dike does not change a hazard map, so we move people instead. The 240,212 residents who live in a worst-case zone move into new 8-storey neighbourhoods built on ground that is already built up. Most stay in their own district (median move 0 km), and nobody leaves the city. The land they leave becomes park and wetland that can flood safely.

## The result

| Worst case | Residents today → 2080 | Buildings today → 2080 |
|---|---|---|
| River flood, 1 in 500 years | 11,079 → 0 | 8,357 → 3,279 |
| Coastal flood, storm tide in 2100 | 2,872 → 0 | 2,022 → 1,108 |
| Landslide | 149,575 → 0 | 70,241 → 2,638 |
| Liquefaction | 81,020 → 0 | 30,330 → 3,250 |
| Wildfire edge | 15,836 → 0 | 9,104 → 654 |

- No hazard gets worse anywhere. Every building left in a zone stands empty and has a stated use (heritage, storage or restricted)
- PangeAI's read-back of our saved plan counts 4.1 residents in the river-flood zone, where our own count is 0. One shape outside every zone came back with a tiny zone share
- Heat and earthquake shaking each cover the whole city at the data's resolution, so moving people cannot change them. Shaking is scored through liquefaction, and we size cooling for 2041–2060 heat

**Smart and sustainable**

- **Power:** 2,218.6 MWp of solar on dry roofs, about 2,776 GWh a year (30% of today's electricity) and 4.9× the peak cooling load. Seven microgrids mean nobody loses all power when the worst substation fails
- **Transport:** 22 new stops on rail; the share of residents near rail stays at 31.8% even though a third of the city moves
- **Shade and green:** 96.8% of residents live within 300 m of green; 112.4 ha are reserved for trees in the new blocks
- **Shelters:** 86 shelter sites on safe ground; no resident is left in a flood, landslide or liquefaction zone
- **Land:** 0 ha of trees cleared and 0 t of carbon lost; 1,680.8 ha of built land given back as park and wetland

## What we hand in

| Part | Where |
|---|---|
| Digital twin (3D, fly-through, clickable, every worst case switches on) | [`twin/`](twin/README.md), see "See it" below |
| Film | **TODO: film link (YouTube) or zipped MP4 in `film/`** |
| Plan shapes | `save_shapes` ref **`bf2c887a917aec3a`**; the same shapes as GeoJSON: [`data/shapes/seattle-compact_sponge.geojson`](data/shapes/seattle-compact_sponge.geojson) |
| City boundary | `find_place` ref `c5eb1ec14f218590` ([call](data/calls/20261206T015539Z-find_place-17fcdb.json)) |
| Tool-call log, one receipt per number | [`data/calls/`](data/calls/), with the downloads in [`data/toolkit/`](data/toolkit/) |
| Numbers behind each project | [`results/`](results/): hazard table, plan cells, every number with its receipt |
| Own model (bonus) | [`bonus_model/`](bonus_model/README.md): a satellite model with [65 Seattle finds](bonus_model/results/seattle/finds.md) ([model card](bonus_model/MODEL_CARD.md)) |
| Code | [`tools/`](tools/README.md) planning and checks, [`agentic/`](agentic/README.md) design agents, [`response_agent/`](response_agent/README.md) storm response, [`hazard_ml/`](hazard_ml/README.md) forecasting |

## See it

Needs [`uv`](https://docs.astral.sh/uv/) and Node.js.

```bash
make dev
```

1. Open **[the 3D city](http://localhost:5273/future.html)**. Switch **Today / Proposed** to compare at the same camera position, and use **Hazards** to switch on each worst case
2. Click any place to see **why it is there**, for example the [restored slope](http://localhost:5273/future.html?why=landslide&clean=1), a [new block](http://localhost:5273/future.html?why=receiving&clean=1) or a [kept heritage district](http://localhost:5273/future.html?why=heritage&clean=1)
3. Watch **[the fly-through](http://localhost:5273/future.html?path=seattle-pitch-2080&presentation=1)**: today, the moves, then every worst case switched on

## Check it

```bash
uv run python tools/calllog.py check --used results/numbers.json      # every number against its receipt
uv run python tools/shapes.py --city seattle --style compact_sponge --check   # everyone housed, no hazard rises
make check                                                            # all tests
```

## Where the data ends

- Liquefaction and landslide maps are 1 km classes, and heat is a single 28 km cell; we say where that limits the plan
- New homes are placed by our own solver on PangeAI's grids; every step is logged with its source
- The 2030–2080 timeline and the solar installation are planning commitments, not a financed programme

**More detail:**
- [TECHNICAL.md](TECHNICAL.md): the full evidence, design reasoning and every limit with our answer
- [Design rationale](docs/design/seattle/compact_sponge.md) and [decisions](docs/decisions.md)
- [The challenge as we read it](docs/challenge-brief.md)

<details>
<summary>All scored numbers and evidence tables (generated by <code>tools/results.py</code>)</summary>

<!-- results:start (written by tools/results.py, do not edit by hand) -->

## Seattle, redesigned: the numbers a reviewer scores

The city is **Seattle** (709,946 residents; `find_place` boundary ref [`c5eb1ec14f218590`](data/calls/20261206T015539Z-find_place-17fcdb.json), receipt `628e91e1a3a9bde0`). The plan shown is the **compact sponge city** style: 240,212 residents move out of the worst-case zones into blocks of 8 storeys on 1,011.8 ha next to today's town, 0.51 km on average, 98.7% of them within 3 km in the solver's district-distance approximation (moves within a 2 km district count as zero distance, so this is not a household travel-distance guarantee). 1,680.8 ha of built land are given back as park and wetland. It is the style the team shows ([why](docs/research/seattle-design.md), [decision](docs/decisions.md)). New homes stand outside all five worst-case zones and one nominal 100 m grid cell away from the flood and wildfire zones; the buildings of the eight historic districts stay, and their residents who live in a zone move with everyone else ([heritage](docs/design/seattle/heritage.md)). 3D twin (`make dev`): Autocity home [`twin/index.html`](twin/index.html), map explorer [`twin/explorer.html`](twin/explorer.html) and before/after Seattle 2080 view [`twin/future.html`](twin/future.html) (`http://localhost:5273/future.html`; [twin/README.md](twin/README.md)).

![The four styles of the plan on the map](docs/research/img/styles-seattle.png)

### Hazard-proof: who and what stands in each worst-case zone

| Hazard | Residents today | After | Change | Built m² today | After | Change | Buildings today | After | Change |
|---|---|---|---|---|---|---|---|---|---|
| River flood, 1 in 500 years | 11,079 | 0 | -100.0% | 6,632,922 | 4,806,645 | -27.5% | 8,357 | 3,279 | -60.7% |
| Coastal flood, storm tide 2100 | 2,872 | 0 | -100.0% | 1,944,458 | 1,472,256 | -24.2% | 2,022 | 1,108 | -45.1% |
| Landslide | 149,575 | 0 | -100.0% | 12,553,120 | 1,910,316 | -84.7% | 70,241 | 2,638 | -96.2% |
| Liquefaction | 81,020 | 0 | -100.0% | 9,613,133 | 4,585,901 | -52.2% | 30,330 | 3,250 | -89.2% |
| Wildfire edge | 15,836 | 0 | -100.0% | 1,650,794 | 178,318 | -89.1% | 9,104 | 654 | -92.8% |
| Heat, days of 35 °C or more * | 0 |  | not counted | 0 |  | not counted | 0 |  | not counted |
| Shaking, 0.1 g or more * | 709,946 |  | not counted | 54,088,638 |  | not counted | 300,577 |  | not counted |

- **Today's residents and built m²** are the toolkit's `check_city` (receipt `91365d9e4bb2bf67`). **After** is our own model on the toolkit's exported 100 m grids: residents per cell after the plan times the share of the cell in the zone (`tools/designer.py`). Buildings today and after are our weighted counts from the exported footprints, each with the zone's share of its 100 m cell. After the plan: a cell that loses a share of its residents loses that share of its buildings; the buildings of historic districts all stay (`tools/buildings_after.py`)
- **Buildings left in a zone that stand on cells without residents**: river flood 3,279 of 3,279, coastal flood 1,108 of 1,108, landslide 2,638 of 2,638, liquefaction 3,250 of 3,250, wildfire edge 654 of 654. These are cells without residents after the plan, including vacated heritage buildings. Source footprints do not identify existing uses. The planning-only ledger assigns nonoccupied preservation, flood-tolerant nonoccupied storage or restricted assets; mapped exposed school/hospital functions are planned to relocate, with destinations unassigned and no measured relocation credit. All retained physical buildings remain exposed ([per footprint and by part](data/exposure/seattle--compact_sponge-buildings.md))
- \* Heat and shaking cover the whole city or none of it at this resolution: heat is one 28 km cell with no resident over the threshold, shaking is everywhere. A move inside the city cannot change them, so they are shown and not counted
- No hazard row rises: the largest rise of any row is 0 m², and 0 new residents arrive in a flood zone ([why each measure](docs/design/seattle/compact_sponge.md))
- The toolkit's 20-location `read_sites` check belongs to the previous plan; it is historical evidence, not a fresh check of this revision ([server check](docs/design/seattle/server-check.md))
- Spatial buffer check (one nominal 100 m grid cell around the flood zones, not a higher flood return period): 46,032 residents today, 10,949 in the plan, 0 of them new arrivals: new homes keep one cell away from the flood and wildfire zones ([stress test](docs/design/README.md))

### Infrastructure studies

Regenerated for the adopted plan; facilities remain planning estimates with the limits below

Shelter places below are a proxy from existing building floors, not a post-redevelopment room allocation. The latitude/plan-use follow-up is #i160; shelter space in rebuilt sites awaits a modelling choice. Future planting carbon uses the whole-city biomass/tree-cover-area proxy, with the claimed #i161 correction also pending; it is excluded from today's biomass comparison

| System | What the plan does | Numbers |
|---|---|---|
| Power | Solar on roofs outside both flood zones, a battery for cooling through a 72-hour grid cut, microgrids by district | 2,218.6 MWp on dry roofs (2,997.4 MWp on today's roofs); battery 5,858.6 MWh; peak cooling 451.1 MW. 4 of 30 substations stand on a flood-zone cell. Today's worst single loss leaves 95,939 residents dark today and 104,034 in the shown plan on the same grid. 7 microgrids cover 520,882 of today's residents: for that same loss, 0 are fully dark and 95,939 keep critical supply only. Choosing a different substation after the microgrids are added still leaves 32,275 dark with today's residents ([full today/plan cases](docs/research/seattle-simulations.md), our simulation) |
| Transport | New homes keep the share of residents near rail; passenger stops sited on light rail, tram and monorail | 31.8% of residents within 500 m of a railway (today 31.8%; 30.8% without the rail rule). 22 sited stops ([`data/siting/seattle-stops.geojson`](data/siting/seattle-stops.geojson)) reach 146,176 residents within 500 m (today 97,434). **Movers' station access:** of the 240,212 movers, 28,765 (12.0%) are within 500 m of existing GTFS rail boarding points at their old home; 71,461 (29.7%) at their new home with existing stations plus the sited stops. Straight-line cell-centre estimate, not service capacity |
| Shade | Emptied land becomes park and wetland, trees are kept inside new districts, panels shade roofs | 96.8% of residents within 300 m of green (today 93.7%); 112.4 ha reserved for trees on new ground; panels save 17.92 GWh of cooling a year (today's roofs 24.36) |
| Shelters | Safe ground in walking reach and sited shelter locations outside all five zones | 0 residents stay in a flood, landslide or liquefaction zone by the dominant-zone proxy (today 211,573; a lower bound, not a union count). Reach and places-per-resident ratios for this empty cohort are not applicable. 86 retained planned shelter sites ([`data/siting/seattle-shelters.geojson`](data/siting/seattle-shelters.geojson), including 0 added for landslide/liquefaction zones) cover 660,842 residents within 800 m (today 551,516; 0 of the zone residents). **Building-space capacity estimate:** 36,572 places across the fixed sites; 0 distinct places within 800 m of any residual-zone resident cell. 2 sites have no building and count 0. 0 residual-zone residents have a nonzero-capacity site within reach. Footprint × floors × assumed 50% usable / 4.5 m²/person (Sphere); availability and local allocation unverified. Evacuating 1,974 cars from the river flood zone: 95% arrive in 62.6 min with 3 shelters, 49.0 min with 8 (our simulation) |

Sizing and method: [energy](docs/research/energy-sizing.md), [grid attack and microgrids](docs/research/seattle-simulations.md), [siting](docs/research/siting.md), [those who stay](docs/design/README.md).

### Sustainable: against today

| Measure | Today | After | Reason |
|---|---|---|---|
| Land the new homes are built on | | 1,011.8 ha | 1,011.8 ha of it are built-up today, 0.0 ha grassland and cropland, the rest bare ground; 0 ha tree cover, water or wetland, because the solver only offers a cell's permitted share (Seattle revision: built-up only; ESA WorldCover 2021 class shares per 100 m cell). Mixed cells retain their other covers |
| Built land given back | | 1,680.8 ha | 1,467.0 ha become park, 213.7 ha wetland (cells at least half in a flood zone) |
| Tree cover | 9,735.2 ha | 9,735.2 ha | Cleared: 0.0 ha, by the same rule; it is a rule at 100 m, not checked tree by tree: 748.0 ha of canopy stand inside the new-home cells and 3,954.9 ha inside the emptied cells. No solar field is sited, all panels are on roofs |
| Biomass carbon | 823,118 t C | 823,118 t C | Today is the toolkit's `check_city`. Lost: 0 t C on the 0.0 ha of grassland and cropland built on, an upper bound (each cell's biomass spread evenly over its vegetated ground, trees included) |
| Planted, grows by 2050 | separate from today's comparison | +552.5 ha canopy, +46,198 t C | Committed [mapped design layer](data/landcarbon/seattle-compact_sponge-planting.geojson), 12,719 cells. **Our assumption**, target growth by 2050 requires early planting; no survival or growth model: the 112.4 ha reserved for trees in the new districts plus 30% canopy on the new parks (3-30-300), none on wetland, at the city's own 83.6 t C per ha of tree cover today. Source: [Konijnendijk's 3-30-300 rule](https://pmc.ncbi.nlm.nih.gov/articles/PMC9415244/); applying it to park area and filling the reserve are our assumptions. Grown, that is 10,287.7 ha and 869,316 t C; none counted in biomass after above |
| Rooftop solar potential, today's roofs | 4,331.8 GWh a year, 46.7% of today's electricity | Not the plan's generation | Includes today's roofs in flood zones; the plan's dry-roof capacity is in the Smart row above. This is potential, not installed generation |
| Wind | | 0.0 MW | Addressed, not built: city median 5.29 m/s at 100 m; 59.0 ha of open ground have enough wind and 0.0 ha of it pass the ground rules (hazard zones, slope, trees, water) |
| Soil organic carbon, 0–30 cm — our assumption | 1,897,936 t C | 1,910,702 t C (change +12,765 t C) | **Our proxy assumption**, not toolkit output: [UNCCD 2023, Figure 6 Global](https://www.unccd.int/sites/default/files/2024-01/cric2-SO1-amended.pdf#page=39), 77.7/81.9/98.7/108.6 t C/ha for built-up/park-grass/tree/wetland. 0.0 ha newly sealed; 1,680.8 ha unsealed into the park/wetland above. Class-stock scenario, no attainment date or measured sequestration; no stripping, methane or extra future-canopy soil credit. Toolkit soil carbon remains unavailable; [full mapping and limits](docs/research/land-carbon.md#soil-carbon-our-sourced-proxy) |

Land cover per style, rules and limits: [docs/research/land-carbon.md](docs/research/land-carbon.md).

### Supporting studies

Phasing follows the revised plan. Earlier simulations and service studies retain their original population assumptions.

| What | Where | Check |
|---|---|---|
| Hazard simulations on Seattle's real layers (flood, cloudburst, grid cut, evacuation, ground) | [docs/research/seattle-simulations.md](docs/research/seattle-simulations.md) | Each with inputs, assumptions and a stated check (water balance, overlap with the toolkit's zone, totals equal to `check_city`) |
| Every hazard scenario on today's city against the new city, one table (floods, cloudburst, evacuation, grid loss) | [data/hazards/seattle/compare.md](data/hazards/seattle/compare.md) | Per row what is toolkit data and what is our model; receipts `seattle.compare.*`. The scored counts stay the zone rows above |
| Sponge streets, rain courts and basins in the cloudburst district | [docs/research/seattle-sponge-streets.md](docs/research/seattle-sponge-streets.md) | Our fixed two-hour test: 619 residents in cells over 30 cm with relocation alone, 441 with empty finite storage and no infiltration credited; full stores leave 619. Dimensions are assumptions, not surveyed capacity; scored exposure unchanged |
| Phasing the unchanged plan, receiving blocks first, then districts by exposure | [docs/research/seattle-phasing.md](docs/research/seattle-phasing.md) | Population conserved at every phase; final hazard rows checked against results/exposure.csv. Construction by 2030 and moves through 2080 are assumed milestones, not a financed programme |
| Presentation review for the revised plan | [Owner review copies and analytical context](data/presentation/seattle-caption-inputs.json) | The pitch scoreboard reads committed results dynamically. Source shots, cameras and film assets are unchanged by this integration; the named owners review the new plan/model payload and labels |
| Response agent (tide gauge, surge forecast, orders) | [response_agent/README.md](response_agent/README.md) | Replayed hour by hour on storms the forecast has not seen |
| Scored satellite bonus: U-Net on Seattle | [65 finds](bonus_model/results/seattle/finds.md), [model card](bonus_model/MODEL_CARD.md) | 39 built, 26 green; [city/footprint/canopy screen](data/bonus/seattle-finds-check.md). Review and class limits below |
| Disaster ML benchmarks | [hazard_ml/README.md](hazard_ml/README.md) | Frozen held-out comparisons per use, negative results included |

### Bonus: scored Seattle finds (U-Net)

The scored bonus find list is **[the 65 U-Net finds](bonus_model/results/seattle/finds.md): 39 built, 26 green**. One [AI reviewer](bonus_model/README.md#returned-review-ai-reviewer-codex-not-a-human-i42) of the original 69-find list agreed on 65, was uncertain on 4 (071, 088, 089, 094); **zero human reviews** so far ([outside review kit](docs/bonus-review/README.md)). The four uncertain finds are excluded under Felix’s instruction to commit and merge all changes; the original 69-case AI review is preserved.

The U-Net predicts green / built / bare / water; only built and green are reported as finds. Against the brief's buildings / building sites / parks / liveable areas: **built is built-up area, not single buildings; green includes forest and fields, not only parks; building sites fail (bare IoU 0.025); liveable areas are not covered**.

### Land use classifier: our step toward the brief's four named classes, tested on fMoW, not run on Seattle

Separate [ConvNeXt-Tiny crop classifier](bonus_model/landuse/README.md): **78.9% accuracy on 568 fresh fMoW sites**, using source annotation boxes. Buildings/facilities, construction, parks and residential (our proxy for liveable areas), plus other. It produces no Seattle finds; target-city validation [#i52 remains open](docs/issue-board.md#i52--validate-functional-category-inference-on-target-city-imagery-high).

**Neither satellite model feeds the plan**. Their outputs serve only the twin map layer, the find list, [`/satellite.html`](twin/satellite.html) and [`/landuse.html`](twin/landuse.html).

| Retained resident-free buildings: stated planning uses | Count / rule |
|---|---|
| 7,154 distinct source footprints touching scored cells/zones | [Per-hazard/class counts and rules](data/building-uses/seattle-compact_sponge.md), [per-footprint ledger](data/building-uses/seattle-compact_sponge.csv) and [mapped school/hospital/port function rules](data/building-uses/seattle-compact_sponge.json). Planning rules only; original footprint uses, workers and visitors are unmeasured. No physical-building exposure credit; no school/care relocation completed or destination assigned |

Separate footprint-touch counts retain buildings on cells with after-plan residents: flood_river 21, flood_coast 3, landslide 0, liquefaction 0, wildfire 6. Those buildings are outside the resident-free ledger and receive no nonoccupation label; zero scored grid residents is not a building-occupancy safety claim

### Where the data ends, and what we did about it

| Limit | What we did |
|---|---|
| Revised exposure comes from the local grid model; saved shapes `bf2c887a917aec3a` await the organisers' rerun | The previous server submission and its sampled sites describe the earlier plan. See the [current shapes](data/shapes/seattle-compact_sponge.geojson). |
| Liquefaction and landslide come from 1 km maps, a 100 m cell inherits a 1 km class | Stated; the stress test counts the next class down |
| Liquefaction is not modelled for part of the city | Residents on unmodelled ground are listed apart in `data/exposure/seattle.csv`, never counted as safe |
| Heat is one 28 km cell | Shown, not counted; cooling demand sized from degree days instead |
| In-place measures (walls, fuel breaks, refuges) change no toolkit map | Described and measured, never subtracted from a hazard row |

### How to check

```bash
make check                    # lint, tests, and the call log: every shown number against its receipt
uv run python tools/results.py --city seattle --style compact_sponge --write   # rebuild this section and results/
make dev                      # the twin on http://localhost:5273 (Autocity at /, map explorer at /explorer.html)
```

- [`results/exposure.csv`](results/exposure.csv): the table above, one row per hazard, with the `call_id` and a receipt key per number
- [`results/projects.geojson`](results/projects.geojson): the plan as 100 m cells (2,859 new homes, 9,860 park, 1,399 wetland)
- [`results/numbers.json`](results/numbers.json): every number of this section as `{value, unit, receipt}`; a test compares each with the log
- A receipt key resolves in `data/calls/`: a toolkit call carries the server's `call_id`, an own number carries the step and its source files ([tools/README.md](tools/README.md))
- The twin: [twin/README.md](twin/README.md) ([`twin/index.html`](twin/index.html) Autocity, [`twin/explorer.html`](twin/explorer.html) explorer, [`twin/future.html`](twin/future.html) before/after 3D view). The film: [docs/film-storyboard.md](docs/film-storyboard.md)

Data: PangeAI toolkit exports (layers and their licences as the server states them: shaking GEM 2023 CC BY-NC-SA, liquefaction ODbL, buildings and roads ODbL from OpenStreetMap and Overture; several layers are marked "terms not read" by PangeAI). Details in [docs/research/pangeai-mcp.md](docs/research/pangeai-mcp.md).

<!-- results:end -->

</details>
