# Technical overview: Seattle 2080 (full evidence)

The short version is the [README](README.md).

Team repo for the PangeAI challenge at the MomenTUM Hackathon, San Francisco, 5 to 6 December 2026.

## Start here: the case for Seattle 2080 in one page

This guide is written for the grader, human or agent. It gives each claim, the reason behind it and where to check it. Each number carries a **receipt key**, which resolves to a file in [`data/calls/`](data/calls/): a toolkit `call_id`, or for our own numbers the step and the hashed source files (`uv run python tools/calllog.py check`). Every claim is labelled with what kind of evidence backs it:

- **Toolkit**: a PangeAI tool answered it
- **Own model**: our code on exported toolkit grids, with a receipt
- **Argument**: a design reason or commitment that no map measures, stated as such

The generated tables further down ([Seattle, redesigned](#seattle-redesigned-the-numbers-a-reviewer-scores)) hold every scored number. This section explains them.

### 1. The locks hold

| Lock | Evidence | Kind |
|---|---|---|
| At least 100,000 residents and two real hazards | `check_city` `91365d9e4bb2bf67`, data version 2026-12-02b: 709,946 residents. Four hazards clear the 10,000-resident threshold: river flood 11,079, landslide 149,575, liquefaction 81,020, wildfire 15,836; `passes: true` ([record](data/calls/20261206T045022Z-check_city-3daacd.json)) | Toolkit |
| Everyone stays | 21,224 plan shapes hold 709,946.2 residents against 709,946.1 today, on the city grid of the `find_place` boundary `c5eb1ec14f218590`; no shape is negative. `uv run python tools/shapes.py --city seattle --style compact_sponge --check` reports 29 passed, 0 failed | Own model |
| Worst case only | River flood 1 in 500 years, storm tide 1 in 1000 with 2100 sea level, heat 2041–2060 under high emissions, the mapped liquefaction and landslide classes, the fixed wildfire zone ([table](docs/challenge-brief.md#the-worst-cases)) | Toolkit |

**Saved plan:** the whole revised plan is saved with `save_shapes` as ref **`bf2c887a917aec3a`** (2,466 shapes; [read-back and every difference](#shapes-hand-in)). The server's read-back gives 4.1 residents in the river-flood zone, against 0 locally: one merged shape outside every zone came back with a zone share of 0.0000250. The other four zones read back as 0. **Still open before hand-in:** the film link and the registered team and PangeAI organisation names (checklist).

### 2. What we claim, criterion by criterion

| Criterion | Claim | Receipt key(s) | Kind |
|---|---|---|---|
| Hazard-proof /30 | Residents in each of the five zones that can change fall to **0**: river flood 11,079, coastal flood 2,872, landslide 149,575, liquefaction 81,020, wildfire 15,836. Buildings in the same zones fall 45–96% and no row rises (largest rise 0 m²) | `seattle.styles.compact_sponge.<hazard>.residents`, `seattle.exposure.compact_sponge.<hazard>.buildings_after`, `seattle.why.compact_sponge.largest_rise.plan` | Toolkit today, own model after |
| Smart /15: power | Solar on every dry roof is 2,218.6 MWp, **4.92×** the 451.1 MW peak cooling load of 2041–2060. Seven microgrids leave **0** residents fully dark in the worst single substation loss (95,939 today) | `seattle.why.compact_sponge.dry_rooftop_mwp.plan`, `seattle.arguments.compact_sponge.solar_plan_mwp_over_peak_cooling`, `seattle.sim.grid_design.n1_today.design.residents_dark` | Own model |
| Smart /15: transport | The share of residents near rail stays at 31.8% even though a third of the city moves (30.8% without the rail rule). 22 sited stops reach 146,176 residents within 500 m (today 97,434) | `seattle.why.compact_sponge.rail_500m.plan`, `…rail_500m.without`, `seattle.siting.compact_sponge.stops.residents_within_reach_plan` | Own model |
| Smart /15: shade | 96.8% of residents live within 300 m of green (today 93.7%); 112.4 ha reserved for trees in the new blocks | `seattle.why.compact_sponge.green_300m.plan`, `seattle.why.compact_sponge.trees_ha.plan` | Own model |
| Smart /15: shelters | 0 residents remain in a flood, landslide or liquefaction zone (211,573 today). 86 shelter sites cover 660,842 residents within 800 m (today 551,516) | `seattle.why.compact_sponge.stay_ground.plan`, `seattle.siting.compact_sponge.shelters.residents_covered_plan` | Own model |
| Sustainable /15 | New homes stand only on land that is built up today: **0 ha** of tree cover cleared and **0 t C** of biomass lost. 1,680.8 ha of built land unsealed into 1,467.0 ha of park and 213.7 ha of wetland. Wind was assessed on the atlas and rejected | `seattle.landcarbon.compact_sponge.tree_cover.cleared_ha`, `…biomass.lost_upper_bound_mgc`, `…emptied.freed_built_ha`, `seattle.energy.wind_eligible_windy_ha` | Toolkit layers, own model |
| Flair /40 | A same-camera Today/2080 view, click-to-explain cells ("Why here?"), a recorded three-act fly-through that ends with every worst case on, heritage districts kept, Rain Grove and a wetland sponge | [How to see it](#how-to-see-it), [twin/README.md](twin/README.md#seattle-2080) | Twin |
| Bonus +10 | Our own vision models: see [section 5](#5-our-vision-models-and-how-to-benchmark-them) | `bonus_model/results/seattle/finds.json` | Own model |

### 3. How we designed it: the reasoning chain

Each step answers the brief and is tested against "without this rule". Full reasoning: [design rationale](docs/design/seattle/compact_sponge.md); decisions with dates: [docs/decisions.md](docs/decisions.md).

1. **Move people, because only that counts.** The organisers fixed the hazard zones in the re-run; a wall or a dike changes no map. So homes leave the zones (Christchurch after 2011 is the precedent). A [linear-programming solver](docs/research/rehousing-solver.md) places 240,212 residents under fixed population, receiving capacity and a rule that no hazard row may rise
2. **Build only where the city is already built.** Receiving land is restricted to built-up cells, so no forest, grassland or wetland is lost. That is why the Sustainable rows show 0 ha cleared and 0 t C lost
3. **Dense, close and familiar.** Eight storeys and 320 residents per ha (Barcelona's Eixample) let movers stay near their old neighbourhood: median move 0 km, 69.7% inside their own solver district, 90th percentile 1.90 km, nobody leaves the city ([relocation proof](docs/research/seattle-relocation-proof.md); receipts `seattle.relocation_proof.distance.*`)
4. **Give the water its room back.** Emptied cells that are at least half in a flood zone become wetland, the others park: Rotterdam's water squares, Copenhagen's cloudburst parks, Nijmegen's Room for the River
5. **Keep a margin.** New homes sit one 100 m grid cell away from flood and wildfire zones: 0 new residents arrive in that buffer
6. **Keep transit where people live.** A rail rule keeps the citywide share near rail; new stops are placed where the new blocks are
7. **Keep the city's identity.** The buildings of the eight historic districts stay; their residents in a zone move like everyone else ([heritage](docs/design/seattle/heritage.md))
8. **Worst first.** Receiving blocks are built by 2030, then districts move in order of exposure through 2080 ([phasing](docs/research/seattle-phasing.md))

### 4. Known limits, and our answer

We list these ourselves because the brief says naming the data's limits "counts toward proof". New derived numbers come from [`tools/arguments.py`](tools/arguments.py). Each is simple arithmetic over receipted inputs; its formula is in [`data/arguments/seattle-compact_sponge.json`](data/arguments/seattle-compact_sponge.json) and its receipt is `seattle.arguments.compact_sponge.<name>`.

| Limit a reviewer may raise | Our answer | Kind |
|---|---|---|
| "The solar is only potential" | The plan **installs** panels on every dry roof: siting them is a design decision like the housing, placed cell by cell on the toolkit's solar atlas. 2,218.6 MWp × 3.428 kWh/kWp/day × 365 = **2,776 GWh a year** (`solar_plan_gwh`). That is **29.9% of today's electricity** for the whole city (`solar_plan_share_of_electricity_today`) and **5.67×** the projected cooling demand of homes (`solar_plan_over_cooling`). Peak cooling and peak sun both fall on clear summer afternoons. Winter output is low and the grid stays connected; we do not claim the city runs on its roofs alone | Own model on toolkit atlas; installation is our commitment |
| "The plan leaves more people dark when a substation fails (104,034 vs 95,939)" | 104,034 is the plan without its microgrids. With the seven microgrids it ships with, **0** are fully dark and 95,939 keep critical supply. If an attacker picks a different substation after the microgrids exist, 32,275 go dark; that is the remaining risk ([simulations](docs/research/seattle-simulations.md)) | Own model |
| "Moving 240,212 people is unrealistic" | It is **33.8%** of the city (`movers_share_of_city`), spread over 2030–2080: about **4,804 residents a year**, **0.68% of the city per year** (`moves_per_year`, `moves_per_year_share_of_city`). The worst-exposed move first: river-flood residents fall **78.4%** and landslide residents **27.2%** by 2036 (`river_flood_cut_by_2036`, `landslide_cut_by_2036`). Most moves are short (median 0 km, see design step 3) | Own model; the timeline is a planning assumption, not a financed programme |
| "Earthquake shaking covers the whole city" | The organisers score quake through liquefaction (17:10 answer, [brief](docs/challenge-brief.md#organiser-statements)): 81,020 → 0. Beyond the score, the 33.8% of residents who move all live in blocks built after 2030. We commit those blocks to current seismic code; that is not modelled. Retrofitting the buildings people stay in is not part of the plan | Toolkit and own model; seismic code is an argument |
| "Heat is not addressed" | Heat is one 28 km grid cell with 0 residents over the threshold, so it is neutral in the score. We design for it anyway: cooling is sized on 2041–2060 high-emissions degree days (489.7 GWh a year, 451.1 MW peak), green lies within 300 m of 96.8% of residents, and tree planting follows the 3-30-300 rule | Toolkit layer, own sizing |
| "Buildings still stand in the zones" | Buildings fall 45–96% per hazard, and every building left stands on a cell **without residents**. Each of the 7,154 retained footprints has a stated use in the ledger: 837 kept for heritage, 1,136 flood-tolerant storage, 5,181 restricted assets ([ledger](data/building-uses/seattle-compact_sponge.md)). We never claim the building rows reach 0 | Own model |
| "36,572 shelter places for 709,946 people" | Shelters serve people who remain in a zone, and the plan leaves 0 there. The places are still **3.3×** today's river-flood population (`shelter_places_over_river_flood_today`). For events that hit everyone (shaking, grid loss), shelter capacity is not proven; we say so | Own model |
| "No wind" | Assessed on the atlas and rejected: the median wind is 5.29 m/s at 100 m, and of 59.0 ha of open ground with enough wind, 0 ha passes the ground rules (hazard zones, slope, trees, water) | Toolkit layer, own rules |
| "The maps are coarse" | Liquefaction and landslide are 1 km classes and heat is 28 km. The stress test counts the next class down; unmodelled liquefaction ground is listed apart, never counted as safe. Flood defences are described but never subtracted from a hazard row | Stated limit |

### 5. Our vision models, and how to benchmark them

The bonus asks for a model that spots what already stands in a hazard zone from imagery alone. We built two models. The first produces the scored finds; the second is a step towards the brief's four named classes.

| Model | What it rates | Held-out result | Finds | Kind |
|---|---|---|---|---|
| **U-Net on Sentinel-2** (1.9 M parameters, trained from scratch, [model card](bonus_model/MODEL_CARD.md)) | Every 10 m cell as built, green, bare or water, laid over the toolkit's hazard zones | Leave-one-city-out over 8 cities and 3 scene years, never trained on Seattle: accuracy 0.858, built F1 0.873, water IoU 0.900; per-cell baseline 0.810 / 0.852. Building sites fail (bare IoU 0.025) | **[65 Seattle finds](bonus_model/results/seattle/finds.md)** in hazard zones: 39 built, 26 green. These are the scored list | Own model |
| **ConvNeXt-Tiny land-use classifier** ([README](bonus_model/landuse/README.md)) | High-resolution crops as buildings/facilities, construction, park, residential (our stand-in for liveable areas) or other | **78.9% accuracy, macro F1 0.730** on 568 fresh fMoW test sites, model and cut-offs frozen before scoring | None in Seattle yet (#i52); not part of the scored list | Own model |

To benchmark them:

```bash
# Draw the judges' random ten from the 65 scored finds (seed 20261206) and score a returned review
uv run --project bonus_model python bonus_model/build_review_pack.py          # review kit: docs/bonus-review/README.md
uv run python bonus_model/score_human_review.py /path/to/returned.csv

# Re-run the U-Net on Seattle: predictions, per-tile metrics, finds
uv run --project bonus_model python bonus_model/seattle.py predict            # results/seattle/metrics.json
uv run --project bonus_model python bonus_model/seattle.py finds

# Land-use classifier on any high-resolution crop, and its tests
uv run --project bonus_model python bonus_model/landuse/predict.py path/to/crop.jpg
uv run --project bonus_model python -m unittest discover -s bonus_model/landuse -p 'test_*.py'
```

The finds, imagery chips and hazard layers can also be inspected in the twin at [`/satellite.html`](twin/satellite.html) and [`/landuse.html`](twin/landuse.html). Limits we state ourselves: "built" is built-up area, not single buildings; "green" includes forest and fields, not only parks. One AI reviewer agreed on 65 of the original 69 finds, and no human has reviewed them yet. Neither model feeds the plan.

### 6. Check it yourself

```bash
uv run python tools/calllog.py check --used results/numbers.json                    # every scored number against its receipt
uv run python tools/calllog.py check --used data/arguments/seattle-compact_sponge.json   # the derived arguments above
uv run python tools/shapes.py --city seattle --style compact_sponge --check          # population conserved, no hazard row rises
make dev                                                                             # the twin on http://localhost:5273
```

**Judge hand-in status, 6 December:** Seattle is the scored plan; [current requirements audit](docs/research/requirements-audit.md) and release checklist distinguish ready evidence from remaining gates. The revised plan is saved as `bf2c887a917aec3a`; the final film link, exact registered team/PangeAI organisation names and judge access still need completion. Felix owns visibility/access decisions and the portal submission

**Functional proof:** [solver and constraints](docs/research/rehousing-solver.md), [current origin/destination and housing-capacity proof](docs/research/seattle-relocation-proof.md), and [Seattle extreme-water warning replay](hazard_ml/extreme_water/README.md). After-counts are our model on toolkit grids; historical warning evidence is retrospective and separate from the scored [satellite finds](bonus_model/results/seattle/finds.md). The [live NOAA gauge forecast](hazard_ml/live/README.md) on `/ml.html` uses current preliminary observations, with explicit stale/range limits and no response-agent connection

## How to see it

1. **Open the real Seattle 2080 model** — run `make dev`, then open [the 3D city](http://localhost:5273/future.html), the interactive model used in the pitch and film. **Today / Proposed** compares the city at the same camera position; **Hazards** opens the scenario studio. The [2D source explorer](http://localhost:5273/explorer.html?city=seattle&style=compact_sponge&view=today) remains available for technical inspection of the underlying toolkit layers
2. **Click the real 3D city to see why** — open the [restored slope](http://localhost:5273/future.html?why=landslide&clean=1), [receiving block](http://localhost:5273/future.html?why=receiving&clean=1) or [kept heritage](http://localhost:5273/future.html?why=heritage&clean=1). Each opens the camera and native **Why this place?** panel: big residents-today/after numbers, five short hazard rows, one sentence why and district moves. Click any building or ground for another place. During a presentation fly-through, **Space** pauses, then a click opens the same panel; **Space** resumes and closes it. [Viewer guide](twin/README.md#click-to-explain-the-seattle-plan-i206) and [20-second 3D demo](docs/pitch-script.md#20-second-click-to-explain-demo-i206) include sources and limits
3. **See Seattle 2080** — open the [before/after view](http://localhost:5273/future.html). Switch **Today / Proposed** at the same camera position; choose **Whole city → Show population change**, then click a cell. **New homes**, **Wetlands** and **Rain Grove** frame example sites ([viewer guide](twin/README.md#seattle-2080)). The [unattended three-act pitch](http://localhost:5273/future.html?path=seattle-pitch-2080&presentation=1) plays Today → short resident moves → all worst-case source zones, with a receipt-backed live result scoreboard (174 authored seconds; [timings and narration](docs/pitch-draft.md))

   ![Saved preview of the Seattle 2080 proposal](twin/future/preview.jpg)

4. **Replay the response agent** — open [Kōchi](http://localhost:5273/explorer.html?city=kochi) or [San Francisco](http://localhost:5273/explorer.html?city=san_francisco), enable **Replay a storm, hour by hour**, and press play or drag the time slider. Click a shelter or substation to inspect its numbers and the rule behind an order. This is a replay for decision support, with an assumed raised surge, not a live warning service ([method](twin/README.md#replay-of-the-response-agent))
5. **Try Autocity** — stop `make dev` with **Ctrl+C**, run `make autocity`, and open [Autocity](http://localhost:5273/), the Seattle map. Choose **Improve another city** in the city menu. Name a city, select its boundary, and follow the agents and harness through data, plan and 3D result. Runs use Claude Code and PangeAI sign-in; [setup and limits](tools/autocity/README.md) describe the credit caps and supported countries. Seattle remains the scored hand-in

**Film:** **LINK PENDING — Florian's film will be linked here** ([storyboard](docs/film-storyboard.md))

## Method and evidence

**Receipt hand-in:** [single tool-call log and per-call index](data/receipt-log/INDEX.md), [machine-readable complete log](data/receipt-log/log.jsonl), [boundary preview](data/receipt-log/seattle-boundary-preview.geojson), and [25-number replay plus remaining receipt gaps](docs/research/receipts-audit.md). Original receipts remain in `data/calls/`; regenerate the index with `make receipt-index` after logging new calls

PangeAI supplies the source layers and receipts. Our [numerical solver](docs/research/rehousing-solver.md) allocates residents under explicit population, capacity and hazard constraints; the [design rationale](docs/design/seattle/compact_sponge.md) explains the drivers behind the choices. The [learned water forecasts](hazard_ml/extreme_water/README.md) are a separate retrospective experiment, evaluated with misses and false alerts as well as average error. They do not determine the scored relocation counts

- **Toolkit-derived:** source layers and direct tool answers, with their native resolution and coverage
- **Own computation or model:** before/after counts, optimisation, simulations and learned predictions, with code, inputs and assumptions attached
- **Illustrative or unresolved:** proposed architecture and unverified local engineering, capacity or data gaps; a receipt establishes lineage, while physical validation needs separate evidence

Compare the same boundary and source layers for today and the plan. A detailed building view does not sharpen a coarse hazard source. [Sponsor case-study comparison and suggested pitch wording](docs/research/pangeai-case-studies.md) explain this evidence approach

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

## Revised-plan evidence for the pitch and film

The adopted zero-zone, built-up-only plan moves **240,211.6 residents**, uses **1,011.8 ha across 2,859 receiving cells** at an **8-storey limit**, and has a **0.507 km solver mean move**. Source: [`data/relocation-proof/summary.json`](data/relocation-proof/summary.json), `distance` and `receiving_land`; replayed with `uv run python tools/relocation_proof.py --write --log`. Within-district moves count as zero, so this is not a household journey or a universal 500 m promise

All five scored resident after-rows are **0** in [`results/exposure.csv`](results/exposure.csv). Retained buildings still count, and the replayed [functional exposure audit](docs/research/seattle-functional-exposure.md) conservatively keeps existing-site facilities exposed until a sourced relocation is assigned. Caption values and limits are in the [pitch reference](docs/pitch-draft.md#current-numbers-for-rehearsal-and-captions) and [film storyline](docs/film-storyline-seattle.md#current-plan-captions)

The [life-cycle estimate](docs/research/seattle-life-cycle-carbon.md) matches all four current plan/reference input hashes (`uv run python tools/lifecycle_carbon.py --check-current`). It covers receiving blocks and freed footprint; its scoped construction/demolition ranges and conditional solar payback are separate from the land-carbon stock comparison

## Shapes hand-in

The plan as the shapes the organisers re-run: the whole city, one shape per 100 m cell that holds residents or buildings after the plan, each with `residents`, `built_m2` (footprint), `floors` on the new blocks and the cell id.

- File: [`data/shapes/seattle-compact_sponge.geojson`](data/shapes/seattle-compact_sponge.geojson), written by `tools/shapes.py`. 21,224 shapes; residents sum to 709,946.186 (planning grid today 709,946.106); 6,179 cells keep buildings without residents
- **Saved with `save_shapes`: ref `bf2c887a917aec3a`** (6 December, #i184, 75 chained upload calls + 5 `read_sites` read-backs, all 80 records in `data/calls/`; final `save_shapes` call `69f6db5bce67f4f7`; method and every difference in [tools/README.md](tools/README.md#saved-shape-set-bf2c887a917aec3a-revised-plan-i184)). 2,466 saved features (2,440 single cells + 26 merged MultiPolygons), server area `143.05 km²`. Read-back of all 26 merged features (all `709,946.186` residents) and 22 single cells: echoed `residents` and `built_m2` equal the local file with 0 differences; residents × server `zone_share` give `+4.1` river-flood residents (one merged shape outside every zone came back with share `0.0000250`) and `0` in the other four zones, against `0` in all five locally
- Historical save of the previous plan with `save_shapes`: **`100a3899a9ca918e`** (5 December, 89 upload calls + 5 `read_sites` read-backs, all 94 records in `data/calls/`, 0 missing; final `save_shapes` call `24fb30a50dc7b10a`). 3,173 saved features (3,147 single cells + 26 merged MultiPolygons covering the 18,843 cells whose local share is 0 or 1 in every scored zone), `residents` sum `709,946.2`, `built_m2` sum `40,881,459.6 m²`, server area `148.2 km²` (`148.222 km²`). 21 of 26 merged shapes were geometry-repaired by the server and 15 of 26 were flagged `outside_boundary: true` in `read_sites`; server `zone_share` on the 26 merged shapes differs slightly from 0/1 (net `+3.9` river-flood residents and `-1,754` to `+1,557 m²` built footprint). A changed plan needs a new save and a new ref; these 94 records stay as the history of the 5 December save
- Checks, part of `make check`: residents and built m² per hazard counted on the local shapes agree with [`results/exposure.csv`](results/exposure.csv) within `tools/shapes.py`'s declared tolerances, no negative value, no old residents on emptied cells. Run them with `uv run python tools/shapes.py --city seattle --style compact_sponge --check`
- Method, recovered call log, geometry repairs, `outside_boundary` flags and server read-back numbers: [tools/README.md](tools/README.md#shapes-hand-in-shapes)


## Docs

| Receipt evidence | What |
|---|---|
| [data/receipt-log/INDEX.md](data/receipt-log/INDEX.md) | Generated single-file log entry point, city labels, per-call links, hashes and registered consumers |
| [docs/research/receipts-audit.md](docs/research/receipts-audit.md) | Per-call storage, exact hand-in requirements, 25-value independent replay, visible-number coverage and explicit remaining gaps |

| File | What |
|---|---|
| [docs/research/seattle-relocation-proof.md](docs/research/seattle-relocation-proof.md) | Current solver OD flows and distance distribution (in-district zero convention), all-resident eight-storey receiving land budget, every emptied cell's use/retention and public industrial/cleanup-site screens, wetland elevation/flood shares; rerunnable after a plan change |
| [data/building-uses/seattle-compact_sponge.md](data/building-uses/seattle-compact_sponge.md) | Planning-only uses for retained resident-free buildings: per-hazard/class weighted and footprint-touch counts, source IDs and separate mapped-function rules; no observed use or exposure credit |
| [docs/research/seattle-plan-handoff.md](docs/research/seattle-plan-handoff.md) | Revised-plan data contract and owner rebuild list; preserved previous variant and new shapes awaiting toolkit save |
| [docs/decisions.md](docs/decisions.md) | Team decisions and their reasons |
| [docs/credits.md](docs/credits.md) | Accounts and credits the hackathon gives us: what, where, how much, until when, whose account. No codes or keys |
| [docs/challenge-brief.md](docs/challenge-brief.md) | What the challenge asks for, prizes, rules, open questions |
| [docs/research/requirements-audit.md](docs/research/requirements-audit.md) | Current adversarial audit: criterion estimates, organiser/presentation mismatches, hand-in checklist and ten risks ranked by points with owners and smallest fixes |
| [docs/research/scoring-requirements-check.md](docs/research/scoring-requirements-check.md) | Website as of 6 December: exact scoring and hand-in wording, every requirement mapped to checked main files, old-checklist corrections and ranked gaps |
| [docs/research/scoring-card.md](docs/research/scoring-card.md) | Scoring card v3, sentence-by-sentence truth audit of v2, number sources and current product-agent gaps; no new score |
| [docs/raw/pangeai-challenge-site-2026-12-06.md](docs/raw/pangeai-challenge-site-2026-12-06.md) | Fresh public brief/deck capture, unchanged-text hashes, versioned URLs, link inventory and linked participation/service terms; original capture preserved |
| [docs/raw/luma-event-page-2026-12-06.md](docs/raw/luma-event-page-2026-12-06.md) | Fresh public Luma event description and comparison limits; [complete literal capture diff](docs/raw/luma-event-page-2026-12-06.diff) |
| [docs/research/judge-red-team.md](docs/research/judge-red-team.md) | Critical judge audit: traced claims, reproducible corrections, estimated criterion scores and ten actions ranked by points per hour; [unrounded replay evidence](docs/research/judge-red-team-evidence.json) |
| [docs/research/double-check-0612.md](docs/research/double-check-0612.md) | Independent 6 December numerical recomputation and code audit (#i141) covering #i129, #i128, #i119, #i70, #i120, README first two screens and #i134 status; four defect tickets filed (#i158–#i161) |
| [docs/pitch-draft.md](docs/pitch-draft.md) | Three-act live pitch: timed story, current headline sources, simulation cues and ten judge questions; Codex: three-act pitch fly-through owns #i5, human rehearsal remains open |
| [docs/pitch-script.md](docs/pitch-script.md) | Rehearsal script: film-first and fly-through three-minute variants, 45-second solver/forecast explanations, number/source card, twenty judge answers and verified local fallback limits |
| [Printable pitch number card](docs/pitch-number-card.pdf) | Single A4 landscape page of the script's checked values, evidence paths and essential limitations |
| [docs/modal.md](docs/modal.md) | Running a job on Modal (serverless GPUs, $250 hackathon credits): install, token, a test job, how a teammate gets own credits |
| [film/modal_render/README.md](film/modal_render/README.md) | Cold-start teammate guide for full-detail 4K browser capture on bounded L40S/H100 ranges, route/look flags, download/verified MP4 assembly and credit watcher; shared Cycles renderer and look kit |
| [docs/research/city-candidates.md](docs/research/city-candidates.md) | Desk comparison of five candidate cities against the brief, with a recommendation and what the live toolkit numbers must confirm |
| [docs/research/city-candidates-wide.md](docs/research/city-candidates-wide.md) | Wide desk search beyond the first five cities: an 8-city shortlist (Kumamoto, Seattle, Shizuoka, Antakya, Acapulco, …), heat candidates, PLATEAU 3D data for Kōchi, and the toolkit calls that would settle it. No toolkit numbers |
| [docs/research/city-candidates-swarm.md](docs/research/city-candidates-swarm.md) | Five-agent desk verification of challenger cities across world regions against the locks and heat/wildfire criteria; no toolkit numbers |
| [docs/research/city-screening-critical.md](docs/research/city-screening-critical.md) | Eleven high-risk cities from the insurer lists (Kobe, Padang, Osaka, Jakarta, Dhaka, Manila, Lima, …) run through `check_city`, ranked by residents at stake; Kobe and Padang count all six hazards |
| [docs/research/seattle-check.md](docs/research/seattle-check.md) | Seattle live against the locks (#i2): passes, 4 of 6 hazards at threshold (landslide, liquefaction, wildfire, river flood), coastal flood modelled but under 10k. Both calls with receipts |
| [docs/research/cinematic-render-pipeline.md](docs/research/cinematic-render-pipeline.md) | Sketch for #i62: one editable Seattle scene, two renderers (browser twin and Blender Cycles on Modal), terrain/buildings/water/trees from the exports, the redesign from `data/styles/`, shot list shared with the twin, GPU cost discipline |
| [docs/research/city-adaptation.md](docs/research/city-adaptation.md) | What each candidate city does against its hazards, precedents from other cities, and which moves score under which criterion |
| [docs/research/city-lessons.md](docs/research/city-lessons.md) | Lessons from 24 cities: good and bad per city, real-world and fit rankings, a blueprint combining what works; fact sheets in `docs/research/city-lessons/` |
| [docs/research/city-lessons/SCHEMA.md](docs/research/city-lessons/SCHEMA.md) | Fixed schema used to fill each city fact sheet under `docs/research/city-lessons/` |
| [docs/research/city-lessons/candidates.md](docs/research/city-lessons/candidates.md) | City lessons fact sheets for the five initial candidates: Hamburg, San Francisco, Lisbon, Wellington and Kōchi |
| [docs/research/city-lessons/coastal.md](docs/research/city-lessons/coastal.md) | City lessons fact sheets for coastal cities: Rotterdam, Copenhagen, New York City, Jakarta and Venice |
| [docs/research/city-lessons/river-heat.md](docs/research/city-lessons/river-heat.md) | City lessons fact sheets for river and heat cities: Nijmegen, Bangkok, Singapore, Phoenix and Paris |
| [docs/research/city-lessons/quake.md](docs/research/city-lessons/quake.md) | City lessons fact sheets for quake-led cities: Tokyo, Christchurch, Mexico City, Istanbul and Medellín |
| [docs/research/city-lessons/slide-fire.md](docs/research/city-lessons/slide-fire.md) | City lessons fact sheets for slope, fire and heat cities: Hong Kong, Rio de Janeiro, Los Angeles and Athens |
| [docs/research/city-risk-rankings.md](docs/research/city-risk-rankings.md) | Published city risk rankings by Swiss Re (*Mind the risk*, 616 cities), Lloyd's (City Risk Index 2015 and 2018) and Munich Re (megacities index 2003; Location Risk Intelligence is a paid scoring tool, not a ranking), copied into CSVs in `docs/research/city-risk-rankings/` for testing our numbers; where our candidate cities rank |
| [twin/README.md](twin/README.md) | The data explorer, Seattle 2080 and response replay. [Hosting](twin/README.md#hosting): `make twin-static`, portable judge ZIP, per-file inventories, host limits and prepared Cloudflare/R2 route; publication still needs Felix's go |
| [Static twin build receipt](docs/twin-static-inventory.json) | Measured full/lite bytes, all oversized files, ZIP hash and prepared Pages/R2 split; complete per-file CSVs are generated alongside the local packages (#i136) |
| [Static twin browser receipt](docs/twin-static-browser.json) | Cold-cache real-Chrome root/sub-path checks: eight pages, hazard maps and playback, both 2080 streams and pitch; local timings/bytes, not a hosted availability claim (#i136) |
| [Camera paths](twin/shots/README.md) | Three-act 174-second unattended pitch, live result/receipt scoreboard, illustrative resident-group moves, browser editor, 60-second film route and optional physical Pigeon Point runout study |
| [film/README.md](film/README.md) | Local Seattle 60-second fallback: reproducible demoreel/ffmpeg edit, evidence, placeholders and missing shots |
| [Optional recorder cinema look](film/modal_render/README-cinema.md) | Default-off twin post-processing/material experiment, four original/cinema comparisons and stopped cloud-proof receipts; full capture cancelled in favour of the path-traced track (#i224) |
| [CRT forecast warning](film/scenes/opening-forecast/README.md) | Beat 4 after bright new Seattle: physical CRT, real measurements/forecast and threshold crossing; A/B three-second cut candidates, eight-second review clips, exact evidence and reproduction; assembly awaits Felix |
| [Modern forecast F](film/scenes/opening-forecast/README_F.md) | Felix’s selected designer-workspace insert: D evidence and timing, large warning, native 1080p/64-sample four-second clip and verified static final hold |
| [Steady CRT G sources](film/scenes/opening-forecast/README-G.md) | Archived fixed-camera forecast fallback and unobscured-warning G-b source; cancelled when Felix selected F |
| [film/scenes/before-after-finale/README.md](film/scenes/before-after-finale/README.md) | Separate matched-camera wipe, simultaneous-hazards illustration and results-sourced end card |
| [film/scenes/title-flyover/README.md](film/scenes/title-flyover/README.md) | Florian handoff: bright new-city camera, shared quality look, current-plan packed-scene recipe and tracked historical reference stills |
| [film/scenes/old-vs-new-split/README.md](film/scenes/old-vs-new-split/README.md) | Parked for Florian: paired hazard scene scripts, tracked camera/reference stills, current-plan source hashes and native-quality render recipe |
| [Gloomy old Seattle opening](film/scenes/gloomy-old-seattle/README.md) | Parked for Florian: camera paths, shared look, tracked 1080p/64-sample references and current-plan model receipt |
| [film/scenes/hazards-real-model/README.md](film/scenes/hazards-real-model/README.md) | Florian handoff: hazard staging, physical river/runout sources, current-plan export, native-quality packed-scene recipe and tracked historical look references |
| [Storm approach handover](film/scenes/storm-approach/README.md) | Parked for Florian: water-to-city and Rain Grove scene builders, current-plan still, camera/look metadata and render instructions |
| [docs/film-storyline-seattle.md](docs/film-storyline-seattle.md) | Next own-model film: children at Rain Grove, six scene owners, verified forecast and v3 feedback; night findings on Higgsfield/Blender/MCP, sources and limits; assembly awaits Felix |
| [Higgsfield film handover to Florian](docs/research/higgsfield-film.md) | Tracked clips/frames, exact job prompts/settings/debits, plant quality limits, prepared low camera, OAuth connection and usage terms; generation now with Florian |
| [Seattle 2080 · rough Higgsfield storyboard](docs/higgsfield-storyboard.md) | Waterfront title reveal, city landmarks and a possible before-and-after flood sequence |
| [docs/film-storyboard.md](docs/film-storyboard.md) | The one-minute film (#i4): what it has to earn, the film look, how a hazard moves over time and what of that is data, the 60 seconds beat by beat with what is rendered and what waits on the city, two example cities, what Felix decides |
| [Seattle 2080 model and placements](docs/research/seattle-2080-model.md) | Shared browser and Blender geometry, planning inputs, architectural studies, film export and open layout decisions |
| [Seattle seismic reinforcement](film/seismic/README.md) | Editable Blender layer, neighborhood X-ray and interactive cutaway comparison |
| [Seattle shoreline comparison](docs/research/seattle-shoreline/index.html) | Open the local gallery to compare Existing, Compact Sponge before the shoreline changes and the revised waterfront at 23 fixed cameras |
| [Elliott Bay before and after](docs/research/elliott-bay/index.html) | Open the local HTML file to compare 14 cameras in Today and Proposed with USDA aerial references |
| [Original waterfront towers and reusable GLBs](docs/research/waterfront-towers.md) | Preserved futuristic tower generator, 13 standalone landmarks, reference images, exact parameters and integration guide for Florian |
| [docs/model3d.md](docs/model3d.md) | The editable 3D model of Seattle in Blender (#i62) and its Cycles renders on Modal GPUs: how to build it, what is data and what is assumed or invented, render times per GPU type, cost, what is open |
| [tools/autocity/README.md](tools/autocity/README.md) | Autocity: a web page (`make autocity`, http://localhost:5273/, the home page) where you name a city; agents fetch its toolkit data and tune the solver, the harness writes the plan with receipts and opens it in the twin (#i122) |
| [docs/deploy.md](docs/deploy.md) | Autocity on a server with Docker (#i174): two containers (twin and API, Caddy with HTTPS and a team password), signed in with a Claude Code subscription token, the PangeAI sign-in kept in a volume |
| [tools/README.md](tools/README.md) | The tool-call log with receipts: where calls and downloads are stored, how a shown number points to its call, the `calllog` commands and checks |
| [docs/research/city-costs.md](docs/research/city-costs.md) | What a budget buys in each candidate city: the brief gives cost no weight; unit costs for flood protection, buy-outs, construction, energy and retrofit, what one billion buys, a cost ranking (#i12) |
| [docs/research/city-history.md](docs/research/city-history.md) | History of the five candidate cities: disasters and tolls, how each rebuilt and whether it held, how each grew into its hazard zones, what that gives the fly-through and the placements, whether it changes the ranking, three history-based features per top city |
| [docs/research/pangeai-mcp.md](docs/research/pangeai-mcp.md) | The PangeAI toolkit: how to connect, the 8 tools and their limits, the 40 data layers, the demoreel film plugin |
| [docs/research/pangeai-mcp-playground.md](docs/research/pangeai-mcp-playground.md) | The toolkit tried live: what each tool returns, the data coverage matrix for nine cities, why the toolkit does not score a redesign, safe ground in Kōchi, the way to Geoffrey |
| [docs/research/geoffrey-interview.md](docs/research/geoffrey-interview.md) | Interview with PangeAI's agent Geoffrey: 15 questions, ten hypotheses tested, and a second round of 7 questions that attacks the Seattle setup criterion by criterion with its weaknesses ranked by points (per hazard not union, buildings, defences, repeatability, limits, wording), what it means per score category and for the repository layout |
| [docs/research/pangeai.md](docs/research/pangeai.md) | What PangeAI builds, the principles their 27 case studies repeat, open data sources, what that means for our design |
| [docs/research/pangeai-case-studies.md](docs/research/pangeai-case-studies.md) | Fresh 6 December comparison of all 27 public sponsor studies with our solver, forecasting and saved data; evidence framing, five small additions and exact proposed Claude toolkit calls |
| [docs/research/cities-skylines.md](docs/research/cities-skylines.md) | Cities: Skylines: how it models disasters, whether an agent can drive it, what to take from it |
| [docs/research/pangeai-company.md](docs/research/pangeai-company.md) | PangeAI from outside sources: founders, funding, origin in nature finance, what the founders say they care about, what that means for the pitch |
| [docs/research/pangeai-site-full-text.md](docs/research/pangeai-site-full-text.md) | Full text of pangeai.com: 58 sitemap pages, the product page and the trust center |
| [docs/research/seoul-world-model-2.md](docs/research/seoul-world-model-2.md) | Seoul World Model 2 (NAVER/KAIST): agentic street-to-aerial video simulation of hazards in a real city, method, data, results, links |
| [docs/research/open-source-solutions.md](docs/research/open-source-solutions.md) | Open-source code we can reuse, per part of the problem and ranked by points per hour: twin stack, exposure counting, re-housing, call log, energy sizing, bonus model; with licence, stars and last push from `gh` |
| [docs/research/data-sources-hazards.md](docs/research/data-sources-hazards.md) | Hazard data beyond the toolkit: PLATEAU and GSI hazard tiles and J-SHIS for Kōchi, DataSF hazard layers, Hamburg storm-surge maps, land surface temperature; how outside data can and cannot score |
| [docs/research/data-sources-twin-population.md](docs/research/data-sources-twin-population.md) | Data for the 3D twin and re-housing: PLATEAU Kōchi 3D Tiles with heights, SF footprints and land use, census grids, terrain, fallback height sources and their licences |
| [docs/research/data-sources-smart.md](docs/research/data-sources-smart.md) | Data for the Smart systems: evacuation sites, GTFS, hospitals and schools, street trees and canopy, grid and cooling demand, with gaps |
| [docs/research/data-sources-sustainability.md](docs/research/data-sources-sustainability.md) | Data for Sustainable: solar and wind atlases, land cover, biomass, soil carbon, rooftop solar; which datasets the toolkit layers come from |
| [docs/research/data-sources-satellite-model.md](docs/research/data-sources-satellite-model.md) | Imagery, labels and CPU-sized pretrained models for the bonus model (#i19), with a minimal pipeline |
| [bonus_model/MODEL_CARD.md](bonus_model/MODEL_CARD.md) | Model card of our own model (#i19): land use from Sentinel-2 colour images laid over the hazard zones; data with receipts, leave-one-city-out and other-year backtest, measured scores per class and tile, failure cases, 10 finds with chips, limits, licences |
| [docs/bonus-review/README.md](docs/bonus-review/README.md) | Outside bonus review: self-contained [HTML](docs/bonus-review/review.html), [one-page instructions](docs/bonus-review/instructions.html), [blank CSV](docs/bonus-review/results-template.csv), [seeded manifest and image/zone provenance](docs/bonus-review/manifest.json); prediction-visible human scorer, separate from frozen AI review (#i135) |
| [bonus_model/README.md](bonus_model/README.md) | The bonus model's code: files, how to run the folds and the finds, how to add a city |
| [bonus_model/landuse/README.md](bonus_model/landuse/README.md) | Functional-category experiment for buildings, construction, parks and residential areas; label definitions, source licensing and resolution limits |
| [hazard_ml/README.md](hazard_ml/README.md) | Seattle disaster ML (#i61, #i75, #i108): original and larger-model comparisons, real extreme-water warning replay, positive/negative results, sources, checkpoints and provisional Modal metering; inspect `/ml.html` |
| [hazard_ml/live/README.md](hazard_ml/live/README.md) | Live NOAA Seattle gauge forecast on `/ml.html`, saved CPU LightGBMs, empirical ranges, stale-data checks and one-command/cron refresh for the teammate's server |
| [hazard_ml/extreme_water/README.md](hazard_ml/extreme_water/README.md) | Seattle threshold warnings and frozen blend/native-upper follow-up: exact event/point metrics, false-alert burden, historical split isolation, record-peak error, readiness and zero-new-compute results |
| [hazard_ml/extreme_water/HISTORICAL.md](hazard_ml/extreme_water/HISTORICAL.md) | Four H100 Chronos-2 fine-tunes and nine CPU LightGBM fits, strict train/select/calibration separation, staged test release, checkpoint retrieval, actual timings and provisional cost |
| [hazard_ml/extreme_water/NOAA.md](hazard_ml/extreme_water/NOAA.md) | Seattle gauge 9447130 source/threshold/datum audit, nine raw receipts, exact 2022/2026 observations and hourly versus six-minute peak differences |
| [hazard_ml/timeseries_scale/README.md](hazard_ml/timeseries_scale/README.md) | Four full 119.5M Chronos-2 fine-tunes, fixed 473M/1.5B zero-shot comparisons and fresh Jan–Oct 2026 NOAA/BPA predictions at 1/6/24 h; causal inputs, exact metrics and pretrained-overlap limits |
| [hazard_ml/flood_scale/README.md](hazard_ml/flood_scale/README.md) | Four larger H100 radar models and 233 fresh STURM tiles; larger model loses to the original, full reference/time audit and masks retained |
| [hazard_ml/damage_scale/README.md](hazard_ml/damage_scale/README.md) | Eight H200 trials on fourteen more xBD shards; 4,145 fresh source-tile regions, selected Swin head-only warmup, weak precision and full errors |
| [hazard_ml/timeseries/README.md](hazard_ml/timeseries/README.md) | Original LightGBM water/weather and regional energy forecasting experiments for Seattle (#i61) |
| [hazard_ml/flood/README.md](hazard_ml/flood/README.md) | Original Sentinel-1 U-Net radar surface-water segmentation experiment (#i61) |
| [hazard_ml/damage/README.md](hazard_ml/damage/README.md) | Original xBD before/after building damage-region classification benchmark (#i61) |
| [hazard_ml/heat/README.md](hazard_ml/heat/README.md) | Seattle spatial heat-map experiment (#i61): negative result where LightGBM does not beat the training-mean baseline |
| [bonus_model/results/finds.md](bonus_model/results/finds.md) | Historical evaluation only, 10 examples per test city, each with image chip, coordinates, hazard value and receipts |
| [bonus_model/results/seattle/finds.md](bonus_model/results/seattle/finds.md) | Seattle judging list (#i49, #i135), 39 built and 26 green after the four AI-uncertain publication exclusions blocks in toolkit hazard zones, each with chip, coordinates, zones and receipts; the rule and the counts are in the model card |
| [docs/research/bonus-model.md](docs/research/bonus-model.md) | Why this model: three readings of "backtesting", the accuracy claim we can make, what a GPU would add, a forecast compared, which past-disaster dataset we would train on |
| [docs/research/disaster-datasets.md](docs/research/disaster-datasets.md) | Open datasets of past disasters we could train on: 19 sets with hazard, labels, coverage, size, licence and access, each marked as read on its page or not verified; overlap with the toolkit's hazard layers |
| [docs/research/literature-2025-2026.md](docs/research/literature-2025-2026.md) | 94 studies from December 2024 to December 2026 in 13 clusters: per cluster the key papers, state of the art, scoring criterion it helps, public code and what we can lift; the five most useful for us and what the literature lacks |
| [docs/research/city-design-principles.md](docs/research/city-design-principles.md) | Design principles of great cities sorted by the scoring: hazard-proof placement rules, re-housing and density benchmarks, where transit, shade, shelters and power go, sustainable siting and carbon, liveability showpieces that double as hazard defences, with sources |
| [docs/research/hazard-proof-verification.md](docs/research/hazard-proof-verification.md) | Second-pass verification and deepening of the Hazard-proof section in `city-design-principles.md` |
| [docs/research/rehousing-verification.md](docs/research/rehousing-verification.md) | Second-pass verification and deepening of Section 2 (re-housing) in `city-design-principles.md` |
| [docs/research/smart-verification.md](docs/research/smart-verification.md) | Second-pass verification and deepening of Section 3 (Smart systems) in `city-design-principles.md` |
| [docs/research/sustainable-verification.md](docs/research/sustainable-verification.md) | Second-pass verification and deepening of Section 4 (Sustainable) in `city-design-principles.md` |
| [docs/research/flair-showpieces.md](docs/research/flair-showpieces.md) | Showpieces 2023–2026, liveability zeitgeist and flythrough craft; extends Section 5 of `city-design-principles.md` |
| [docs/research/flair-criteria.md](docs/research/flair-criteria.md) | How to measure Flair (40 points) with science: creativity rated by the Consensual Assessment Technique, looks by Ewing and Handy, Place Pulse, scenicness, Green View Index and skyline fractals, a Lynch-based flythrough checklist, and evidence-backed features beyond the minimum, combined into a Flair index against today |
| [docs/research/flair-buildings.md](docs/research/flair-buildings.md) | Futuristic building concepts for Flair from a five-agent swarm: a Heartwood-style rocking timber block with sponge roofs, three landmarks (Duwamish Sponge Delta, resilience hubs, hill-to-harbour cable car), hazard-specific features, flythrough beats, a building scorecard and how to render it, and a check of 17 candidate sites against the five worst-case zones (`tools/flair_sites.py`, table in `data/flair/`); full reports in [flair-buildings/](docs/research/flair-buildings/) |
| [docs/research/ring-city.md](docs/research/ring-city.md) | Ring City: an EPCOT-style layer over the Seattle 2080 model (driverless metro on the plan's 24 stops, monorail, cable car, 96 resilience halls, Powerhouse tower and Commons, Pump Grove with Heron Line, raised Freight Gate), where each part is placed and checked, and the honest reach figures (18% of residents within 500 m of a station) |
| [docs/research/flair-buildings/hazard-adaptive.md](docs/research/flair-buildings/hazard-adaptive.md) | Swarm 1: hazard-adaptive building concepts for the Seattle twin (float, stand up, step aside or shelter) |
| [docs/research/flair-buildings/seismic-timber.md](docs/research/flair-buildings/seismic-timber.md) | Swarm 2: seismic and mass-timber building concepts with visual flair (rocking walls, base isolation, diagrids) |
| [docs/research/flair-buildings/envelopes.md](docs/research/flair-buildings/envelopes.md) | Swarm 3: climate-active envelopes and productive buildings for Seattle's 8-storey compact-sponge blocks |
| [docs/research/flair-buildings/landmarks.md](docs/research/flair-buildings/landmarks.md) | Swarm 4: visionary landmarks for Seattle that double as resilience infrastructure |
| [docs/research/flair-buildings/measure-render.md](docs/research/flair-buildings/measure-render.md) | Swarm 5: measuring building concepts on the Flair rubric and how to render them |
| [docs/research/toolkit-data-inventory.md](docs/research/toolkit-data-inventory.md) | What we hold from the toolkit per candidate city (#i30): whole-city buildings, 100 m and fine grids, each with feature or cell count, file size and `call_id`; what the toolkit refused, what is still missing, how large files are handled |
| [docs/research/city-pick.md](docs/research/city-pick.md) | City pick (#i2): 18 cities side by side, per hazard residents today and after the re-housing plan, heat, coast coverage and building-height share; why Seattle |
| [docs/research/city-screening-global.md](docs/research/city-screening-global.md) | Worldwide screening (#i2): live `check_city` numbers for 35 more cities, safe ground and building-height share for nine finalists (Seattle, Valencia, Maputo, Kumamoto, Antakya, Vancouver, Nagoya, Málaga, Wakayama), ranking with reasons and switch cost. No decision |
| [docs/research/seattle-surroundings.md](docs/research/seattle-surroundings.md) | Seattle's surroundings for the 3D model (#i74): elevation, slope, tree height, land cover and water at 200 m over 16,380 km² with Mount Rainier, 100 m over 6,440 km², 20 m over the city; receipts and limits |
| [docs/research/city-safe-ground.md](docs/research/city-safe-ground.md) | Benchmark, first version (#i10): for 11 candidate cities residents and built m² per hazard zone, residents in the union of all zones, ground clear of every zone and the density needed to house everyone there, what is not modelled; made by `tools/citybench.py`, numbers in `data/citybench/` |
| [docs/research/energy-sizing.md](docs/research/energy-sizing.md) | Energy sizing for any toolkit city (#i18): cooling demand under the projected degree days, rooftop solar, solar fields and wind only on hazard-free ground without biomass, battery for a grid cut; constants with sources in `tools/energy_constants.json`; San Francisco and Kōchi as examples; made by `tools/energy.py`, numbers in `data/energy/` |
| [data/spread/README.md](data/spread/README.md) | Separate Seattle arrival comparison (#i112), paired maps, footprint and exposure checks, variant GeoJSON |
| [docs/research/seattle-phasing.md](docs/research/seattle-phasing.md) | Risk-first relocation sequence to 2080: receiving blocks first, year-10 and every-phase residents in all five zones; unchanged shown plan, dated assumptions and machine-readable district order |
| [docs/research/seattle-design.md](docs/research/seattle-design.md) | Seattle, the team's city (#i60): the four styles, the rationale, energy sizing and the per-building exposure count, with a recommendation for the style, the density cap and where new homes may stand; files in `data/styles/`, `data/design/seattle/`, `data/energy/`, `data/exposure/` |
| [docs/research/land-carbon.md](docs/research/land-carbon.md) | Land carbon against today (#i96, #i128): fixed-plan land cover and biomass, sourced soil-stock proxy labelled as our assumption, and committed planting cells growing by 2050 with assumed establishment/growth; receipts, source mappings and limits in `data/landcarbon/` |
| [docs/research/seattle-life-cycle-carbon.md](docs/research/seattle-life-cycle-carbon.md) | Our order-of-magnitude life-cycle carbon estimate (#i151): current receiving-block floor envelope, demolition, concrete versus mass timber, biomass loss and potential solar payback, with sourced ranges, low-carbon Seattle counterfactual, input hashes and own receipts |
| [data/bonus/seattle-finds-check.md](data/bonus/seattle-finds-check.md) | The bonus model's 100 Seattle finds held against building footprints and canopy height (#i49): 65 kept after four AI-uncertain publication exclusions, 27 lie outside the city boundary. Made by `tools/experiments/bonus_finds_check.py` |
| [docs/research/rehousing-solver.md](docs/research/rehousing-solver.md) | Re-housing as a linear program on the 100 m grids (#i16): where residents live so fewer sit in each worst-case zone, everyone housed, density cap swept; Kōchi and Seattle results, checked against `read_sites`; made by `tools/rehousing.py`, plan in `data/rehousing/` |
| [docs/research/scorecard.md](docs/research/scorecard.md) | Design scorecard (#i51): today and each re-housing plan across Hazard-proof, Smart (power, battery, roof shading), Sustainable (land given back) and quality of life (green and rail within reach); made by `tools/scorecard.py`, numbers in `data/scorecard/` |
| [docs/research/styles.md](docs/research/styles.md) | City styles and the designer loop (#i53): garden, sponge, compact and compact sponge run through the solver and the scorecard, with storeys, map and a GeoJSON per style for the twin; a recommendation for the team; made by `tools/designer.py`, numbers in `data/styles/` |
| [docs/design/README.md](docs/design/README.md) | Why each measure (#i57): per city and style the decisions of the plan, each with its reason and source, numbers today, in the plan and without the rule, a film caption and camera position; made by `tools/rationale.py`, data in `data/design/` |
| [docs/design/seattle/compact.md](docs/design/seattle/compact.md) | Generated rationale for Seattle's Compact city plan (`tools/rationale.py`) |
| [docs/design/seattle/compact_sponge.md](docs/design/seattle/compact_sponge.md) | Generated rationale for Seattle's Compact sponge city plan (`tools/rationale.py`) |
| [docs/design/seattle/garden.md](docs/design/seattle/garden.md) | Generated rationale for Seattle's Garden city plan (`tools/rationale.py`) |
| [docs/design/seattle/sponge.md](docs/design/seattle/sponge.md) | Generated rationale for Seattle's Sponge city plan (`tools/rationale.py`) |
| [docs/design/seattle/stress-test.md](docs/design/seattle/stress-test.md) | Stress test for Seattle one tier beyond the worst-case zones (#i64, `tools/stress.py`) |
| [docs/design/kochi/compact.md](docs/design/kochi/compact.md) | Generated rationale for Kōchi's Compact city plan (`tools/rationale.py`) |
| [docs/design/kochi/compact_sponge.md](docs/design/kochi/compact_sponge.md) | Generated rationale for Kōchi's Compact sponge city plan (`tools/rationale.py`) |
| [docs/design/kochi/garden.md](docs/design/kochi/garden.md) | Generated rationale for Kōchi's Garden city plan (`tools/rationale.py`) |
| [docs/design/kochi/sponge.md](docs/design/kochi/sponge.md) | Generated rationale for Kōchi's Sponge city plan (`tools/rationale.py`) |
| [docs/design/kochi/stress-test.md](docs/design/kochi/stress-test.md) | Stress test for Kōchi one tier beyond the worst-case zones (#i64, `tools/stress.py`) |
| [docs/design/seattle/server-check.md](docs/design/seattle/server-check.md) | Server check of Seattle's plan (#i63): `read_sites` on 20 new-home cells of the compact sponge style, a `call_id` per cell; 0 of 20 in a zone; made by `tools/server_check.py`, numbers in `data/server-check/` |
| [docs/design/seattle/heritage.md](docs/design/seattle/heritage.md) | Heritage rule (#i76): Seattle's eight historic districts from the city's open data; the solver keeps their buildings and re-houses the residents who live in a zone; measure per district (keep, retrofit, raise), what the rule saves (174 district cells keep their buildings) and what it costs in the built m² of each hazard row; made by `tools/heritage.py`, data in `data/heritage/` |
| [docs/research/exposure-counter.md](docs/research/exposure-counter.md) | Exposure counts by resident cell and footprint, adopted Seattle before/after and remaining-building planning uses; original uses unknown, mapped facility functions retained as a separate conservative baseline |
| [docs/research/seattle-functional-exposure.md](docs/research/seattle-functional-exposure.md) | Critical facilities and lifelines in all five worst-case zones (#i150): sourced OSM/toolkit inventory, today versus the current style plan, explicit undecided facility fate, per-site evidence and rerunnable receipts |
| [docs/research/compound.md](docs/research/compound.md) | Paired Seattle shelter closures, three largest access losses and replay of one extra site |
| [docs/research/siting.md](docs/research/siting.md) | Shelter and transit-stop siting (#i17): 86 shelter sites and 22 rail stops for Seattle's compact sponge plan by coverage, each with its numbers; a tree-cover proxy for shade |
| [docs/research/landslide-guardian.md](docs/research/landslide-guardian.md) | Landslide guardian for Seattle (#i80): the USGS rain threshold checked against the report, three tiers of orders for 68 inhabited slopes, backtest on 577 dated landslides of 1978 to 2003 |
| [docs/research/quake-response.md](docs/research/quake-response.md) | Quake response for Seattle (#i81): warning seconds per quake type from the USGS ShakeAlert report, what the agent finishes in time, triage queue of the liquefaction zone today and in the plan, three barge docks |
| [docs/research/drills.md](docs/research/drills.md) | Weekly drills (#i82): alerts, orders, shelters, routes and power tested as one system; the first report for Seattle with what failed |
| [docs/research/simulation-experiments.md](docs/research/simulation-experiments.md) | Simulators installed and run on toolkit data (#i23): rising-water animation, landlab cloudburst, SUMO evacuation, grid outage N-1 and N-2, PyPSA microgrid sizing, CityLearn, a reinforcement-learning planner; per tool what ran, how long, what came out and a verdict. Scripts in `tools/experiments/` |
| [film/scenes/prompt-reveal/README.md](film/scenes/prompt-reveal/README.md) | Parked prompt-reveal handoff for Florian: scripts, camera, tracked lighting/start-frame references, shared current-plan export and render recipe |
| [docs/film-storyline.md](docs/film-storyline.md) | The storyline of the video in Felix's words (sunny morning, storm, water to the brink, the city holds) and the four Blender shots of the Seattle model that serve it (#i103): what each shows, what is data and what is invented, what they do not show |
| [docs/research/seattle-open-3d-sources.md](docs/research/seattle-open-3d-sources.md) | Open sources for a photoreal Seattle (#i103): no open textured mesh, obliques and the 3-inch county photo are EagleView-licensed, the 2021 USGS LiDAR is CC0 and could give true roof shapes |
| [docs/research/google-3d-tiles.md](docs/research/google-3d-tiles.md) | Google's Photorealistic 3D Tiles as city mesh for the shots (#i103): what Google's policy says with quotes (no download into Blender, live in the twin with attribution, 30-second promotional video, 403 for EEA projects), the deck.gl path, the steps for the key |
| [docs/research/escape-routes.md](docs/research/escape-routes.md) | Seattle, evacuation rule for the new blocks (#i78): share of arriving residents with two road-disjoint ways out and safe ground within 400 m on foot, per style and for today's city; the cells a solver rule would bar; what the test does not show |
| [docs/research/seattle-sponge-streets.md](docs/research/seattle-sponge-streets.md) | Four fixed cloudburst storage experiments on the shown plan: permeable streets, rain courts and basins sized by cell, used volume, full-store sensitivity, assumptions and connection to the agentic park proposals |
| [docs/research/seattle-simulations.md](docs/research/seattle-simulations.md) | Seattle flood, rain, evacuation and grid studies; physical river/closed-lock coast (#i139), wildfire and conditional earthquake loss (#i138), and physical landslide runout on three real slopes (#i137). Today/plan PNG/NPZ frames, source/assumption labels, conservation and sensitivity checks, and film arrays; scored maps remain separate |
| [docs/research/seattle-residual-exposure.md](docs/research/seattle-residual-exposure.md) | Residual exposure traced to cells and solver rules; coastal map and districts, lock-connectivity diagnostic, separate setback and zero-residual variants with moves, ground and floors (#i120); historical variants; revised adoption in decisions.md |
| [data/hazards/seattle/compare.md](data/hazards/seattle/compare.md) | Seattle, every hazard scenario on today's city against the shown new city (#i110): residents and buildings affected, minutes to evacuate, residents dark; per row the basis; written by `tools/hazards/compare.py` |
| [tools/hazards/README.md](tools/hazards/README.md) | Hazard scripts and twin playback; physical landslide runout on three real slopes (#i137), per-frame today/plan counts, sensitivity/mass checks and film-ready height/scarp/soil arrays; data and assumptions kept separate |
| [agentic/README.md](agentic/README.md) | Agentic design (#i115): one Claude agent per scoring criterion proposes plan rules and projects grounded in the design principles, a code checker re-scores every proposal and refuses any lock break or hazard rise, an integrator merges; first Seattle run and its limits |
| [response_agent/README.md](response_agent/README.md) | Response agent (#i25): a tide-gauge forecast (LightGBM, Chronos-Bolt beside it) backtested on 2019 to 2026, one rule that turns it into evacuation, road and substation orders on toolkit data, ten held-out storms replayed for San Francisco and Kōchi, an agent layer for the cases the rules do not settle; numbers split into toolkit, forecast and assumptions |
| [docs/research/sea-the-change-thesis.md](docs/research/sea-the-change-thesis.md) | Summary of Anna Hinge's master thesis *SEA THE CHANGE* (RWTH/UC Berkeley, 2025) on San Francisco's Marina District: groundwater rise under sea level rise, canals, pond chain, floating housing, salt-marsh barrier island, heritage on floating pontoons, seven phases to 2100, what it gives us. PDF alongside |

Raw material:

| File | What |
|---|---|
| [docs/raw/pangeai-challenge-site.md](docs/raw/pangeai-challenge-site.md) | PangeAI challenge website, full text: task, locks, judging points, the 8 MCP tools, 40 data layers, hand-in, film plugin |
| [docs/raw/organiser-chat-1205.md](docs/raw/organiser-chat-1205.md) | The PangeAI organisers' Discord chat of 5 December, verbatim, with a question-to-answer index: brief and slide links, unlimited usage, two-hazard lock, liquefaction, `built_m2`, bonus finds, `residents` attribute, fixed wildfire zone |
| [docs/raw/geoffrey-interview-qa.md](docs/raw/geoffrey-interview-qa.md) | Every question to PangeAI's agent and every answer, verbatim, with analysis ids |
| [docs/raw/luma-event-page.md](docs/raw/luma-event-page.md) | Luma event page: agenda, jury, all prizes |

The transcripts are automatic and rough (room noise, German and English mixed, no speaker labels).

## Run

| Command | What |
|---|---|
| `make dev` | The twin on http://localhost:5273: Autocity at `/`, the data explorer at `/explorer.html` ([twin/README.md](twin/README.md)) |
| `make twin-static` | Prebuilt static folder, lighter judge ZIP and file-size inventories under `runs/`; no upload ([Hosting](twin/README.md#hosting)) |
| `make scenes` | Clip the Sentinel-2 scene of each candidate city into `data/scenes/` (needs internet) |
| `make check` | The gate before a push: lint, tests of the tools, rebuild of the explorer data, receipt check of every shown number, tests and build of the app |

Needs `uv` and Node.js.
