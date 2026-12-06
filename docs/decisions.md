# Decisions

Team decisions with their reason, newest on top ([DOC-5] in `CLAUDE.md`).

## 2026-12-06 — Stated planning uses for resident-free hazard-zone buildings

Implementing Felix’s 6 December 01:20 PT instruction in #i134: retained heritage assets on resident-free hazard cells are designated nonoccupied preservation assets; flood-only assets receive a flood-tolerant, nonhazardous, nonoccupied storage proposal; ground/fire-hazard assets are restricted nonoccupied assets. These are planning rules derived from mapped hazards and heritage, not measured existing uses, completed conversions or structural safety. The [per-hazard/use counts and original-ID ledger](../data/building-uses/seattle-compact_sponge.md) reconcile to retained building exposure without removing any building from a scored row

The separate #i150 OSM site audit supports named school/hospital, port and fuel/chemical function rules. Mapped exposed school/hospital functions are planned to relocate outside all five zones; compatible nonoccupied port infrastructure requires site review; hazardous storage/functions are planned out of the zones. Destinations, functional relocation cost and service continuity are unassigned, so the functional exposure audit retains existing-site exposure. The footprint export has no use labels; care homes, childcare and industrial inventories remain incomplete. This supersedes the earlier workplace/shop/culture assumption on vacated heritage cells in scored zones. See the generated [method and limits](research/exposure-counter.md)

## 2026-12-06 — Story, fly-through and film ownership corrected

Felix's correction supplied to this session, attributed to 01:55 PT, supersedes the 5 December video/story assignment below for this work. **Codex: three-act pitch fly-through** owns the three-act fly-through and script (#i5/#i152), live scoreboard overlay (#i152) and household journey (#i162). **Codex: film rough cut v2** owns the trailer and its structure under the existing film task (#i131; #i4 is the umbrella)

Only real 3D model changes go to **Florian** through model-integration-requests.md. Story scripting, camera playback, scoreboard UI and the trailer edit stay with the named Codex workspaces. The Round 4 agent feedback remains [as heard from the product agent](research/geoffrey-interview.md#round-4-the-scenario-attacked), not the judges' rubric; this owner correction is Felix's instruction

## 2026-12-06 — Adopt zero scored-zone residents and built-up-only receiving ground

**Felix's decision, 6 December 01:20 PT:** “lets implement those changes. if they are about model then florian is responsible and we should write it to file and push to main and then ill send him discord message to do it. so that he integrates it e.g. windrad sollte er einbauen.” The plan/data changes are implemented here; Florian owns the model rebuild

| Hazard | Residents today | Previous plan | Revised plan | Buildings today | Previous plan | Revised plan |
|---|---:|---:|---:|---:|---:|---:|
| flood_river | 11,079.3 | 3.1 | 0.0 | 8,356.7 | 3,280.8 | 3,279.0 |
| flood_coast | 2,871.9 | 0.0 | 0.0 | 2,021.6 | 1,108.4 | 1,108.4 |
| landslide | 149,575.2 | 6,052.2 | 0.0 | 70,240.7 | 5,494.1 | 2,638.3 |
| liquefaction | 81,020.4 | 653.7 | 0.0 | 30,330.0 | 3,514.0 | 3,250.0 |
| wildfire | 15,836.4 | 18.8 | 0.0 | 9,104.1 | 665.3 | 653.7 |

| Cost / property | Previous plan | Revised plan | Change |
|---|---:|---:|---:|
| movers | 220,858.4 | 240,211.6 | +19,353.2 |
| receiving_ground_ha | 921.6 | 1,011.8 | +90.2 |
| receiving_cells | 2,523.0 | 2,859.0 | +336.0 |
| floors_median | 8.0 | 8.0 | +0.0 |
| floors_max | 8.0 | 8.0 | +0.0 |
| mean_move_km | 0.464 | 0.507 | +0.043 |
| biomass_t_c | 821,010.3 | 823,117.7 | +2,107.4 |
| grass_crop_built_ha | 38.7 | 0.0 | -38.7 |

### Rules and limits

New homes use built-up land-cover share only, outside all five scored zones and the one-cell flood/wildfire margin, within the existing town-edge rule. The shown style requires zero residual scored residents and zero optimiser tolerance. Historic buildings stay, rail-access population cannot fall, the reserve and eight-floor limit remain

These are allocations of land-cover shares in 100 m cells, not surveyed building sites. A mixed cell can contain both receiving ground and protected vegetation. Landslide/liquefaction sources are coarser than the planning grid. Zero in these five maps does not mean zero hazard risk, validated access, structurally safe buildings or safety from the separate coastal bathtub/cloudburst models. The latter are reported in the scenarios

The optimisation minimises movers then resident-km between solver districts (within-district movement counts zero). Hectares and cell count describe that solution; no global minimum parcel count, household journey or financial cost is established

The old 38.7 ha is grass/crop combined on the immediately previous shown plan; the 883.9 ha/40.1 ha grassland note refers to its predecessor. [Land-account reconciliation](research/land-carbon.md). Previous plan preserved in `data/variants/seattle-before-zero-built-up/plan.tar.gz` with manifest and original receipts

**Shapes need a new save, old ref 100a3899a9ca918e is now stale**. No submission/upload/publication performed. Florian rebuilds real 3D geometry; the named Codex pitch/trailer owners update captions and film; Leon refreshes agent assumptions. [Owner handoff](research/seattle-plan-handoff.md)

Previously planned shelter/stop locations and IDs are retained; loads, capacity and mover access are recalculated for the revised population. This avoids silently relocating infrastructure referenced by the response/model owners. Empty sites receive zero building capacity

## 2026-12-05 — Seattle's plan rules: compact sponge, five zones barred, margin on, historic buildings stay while residents move

**Who decided what.** Felix delegated the choice to the master session ("you pick continue") and gave the go ("go"), 5 December about 21:30 PT; picks by the master session `momentum-resilient-city-0b`, each one the recommendation that stood in [research/seattle-design.md](research/seattle-design.md). Built the same evening by that session. Reversible in `tools/styles.json` (`by_city.seattle`) and, for the heritage variant, in `rehousing.solve_full` (`held`).

1. **Shown style: compact sponge city.** No longer "recommended, not fixed": README, results and shapes use this style. The twin and final film must show the same saved plan; this decision is not evidence that the final film has been delivered.
2. **New homes are barred from all five worst-case zones** (river flood, coastal flood, liquefaction, landslide, wildfire), not only from the two floods. Setting `receive_outside` for Seattle.
3. **Margin on:** no new home in the one-cell buffer around cells touched by flood or wildfire (#i64). The grid is nominally 100 m; this is a grid-neighbour exclusion, not a surveyed 100 m setback. Setting `margin_cells` 1 for Seattle.
4. **The footprint fix #i98 is confirmed** (entry below): built m² after the plan is the style's blocks, never more than the cell.
5. **Heritage variant "buildings stay, residents move"** replaces "districts held at today's residents" (#i76, entry below): every building of the eight historic districts stays and no new homes are added there; the residents who live in a zone are re-housed like everyone else. The emptied homes stay in use as workplaces, shops and culture, which is our assumption.

Rules 2 and 3 are settings of Seattle only (`by_city` in `tools/styles.json`, laid over the shared settings by `designer.rules_of_city`), so Kōchi's plans and numbers are unchanged; its receipts were written again because the file changed.

**Before and after, compact sponge** (before: `main` at `a68a0e0c`, heritage rule as built at 20:00 PT; after: `results/exposure.csv`, README first screen):

| Hazard | Residents today | Before the picks | After | Built m² against today: before | after | Buildings: today | before | after |
|---|---|---|---|---|---|---|---|---|
| River flood | 11,079 | 195 | 3 | −27.5% | −27.5% | 8,357 | 3,281 | 3,281 |
| Coastal flood | 2,872 | 4 | 0 | −24.2% | −24.2% | 2,022 | 1,108 | 1,108 |
| Landslide | 149,575 | 8,698 | 6,052 | −81.9% | −81.6% | 70,241 | 5,265 | 5,494 |
| Liquefaction | 81,020 | 6,426 | 654 | −51.8% | −51.8% | 30,330 | 3,509 | 3,514 |
| Wildfire edge | 15,836 | 41 | 19 | −89.0% | −89.0% | 9,104 | 664 | 665 |

220,858 residents move (before 213,236), 0.46 km on average; new homes stand on 921.6 ha (before 883.9), 1,549.7 ha of built land are given back (before 1,546.3). No hazard row rises, for residents or built m². Server check: `read_sites` on 20 new-home cells of the new plan, 0 of 20 in a zone (`cf46bebdcc4e9bb6`, `a6f793231680e4c5`, `e07d51160be37124`; [design/seattle/server-check.md](design/seattle/server-check.md)).

**What each rule costs.**

- **Rule 5, heritage variant.** Against the rule as it was: residents in the landslide zone 6,052 instead of 8,698, on liquefiable ground 654 instead of 6,426, in the river flood 3 instead of 195; 7,782 of the 9,651 district residents move. Against a plan with no heritage rule the residents rows are the same and the cost is in the buildings: 679,033 m² of built surface stay in the districts instead of 359,379 m², which leaves 141,526 m² more in the landslide zone, 163,029 m² more on liquefiable ground and 26,209 m² more in the river flood (`data/heritage/seattle.json`, receipts `seattle.heritage.compact_sponge.*`); 174 district cells keep their buildings that the plan would otherwise clear. This is why the landslide rows for built m² and buildings are slightly worse than before the picks while every residents row is better.
- **Rule 2, five zones barred, introduced before the margin.** With the margin switched off on both sides, barring five zones instead of only the floods changes mean modelled move from 0.40 to 0.42 km, leaves 6,049 instead of 6,017 residents in the landslide zone, and 654 instead of 681 on liquefiable ground. These are the sequential rule-introduction costs, not an ablation of rule 2 from the final margin-on plan. Holding the margin on and removing only the five-zone bar gives 0.45 km, 6,048 landslide residents and 664 liquefaction residents (`rehousing.evaluate`, rerun in [the judge audit](research/judge-red-team.md)).
- **Rule 3, margin.** 0 arriving residents in the nominal one-cell flood buffer and 0 in the wildfire buffer ([design/seattle/stress-test.md](design/seattle/stress-test.md); 17,733 and 6,394 when the rule was proposed, before the heritage rule). Cost: mean modelled move 0.46 instead of 0.42 km, 2.3 ha more new-homes ground (921.6 instead of 919.3), 3 more residents in the landslide zone.

The cost figures of rules 2 and 3 are our own model: rule 2 compares settings before adding the margin; rule 3 switches the margin off from the final plan. They were recomputed with `rehousing.evaluate` under `designer.plan_settings` in [the judge audit](research/judge-red-team.md); the unrounded comparison is in its linked evidence file. They are not toolkit receipts. Everything else is in the files named.

**What follows from it.** The Seattle design-chain, server-check, escape, siting, compound, flair-site, results and shapes outputs were regenerated, as were the response agent's landslide, quake and drill results. The first 66 shelter sites meet the city-wide coverage target; a second pass adds 20, making 86 total (`data/siting/seattle.json`). The plan has since been saved as `100a3899a9ca918e` (#i95); sampled `read_sites` checks confirm echoed attributes, not after-exposure totals. The scenario rerun on the shown plan is #i110. The final twin/film presentation remains its owners' responsibility. #i109 refreshed the general research pages; four teammate-owned pages still carry historical tables and staleness notes.

## 2026-12-05 — Footprint of new homes is the style's blocks, never more than the cell

**Historical snapshot:** the numerical before/after example in this entry is from #i98, before the 21:30 plan rules. Current compact-sponge totals are 40.88 km² of built surface, 2,297,625 m² in the landslide zone, 4,629,965 m² in liquefaction, 2,288.2 MWp of dry-roof solar and 5,387.7 MWh of cooling battery (`data/shapes/seattle-compact_sponge.geojson`, `results/numbers.json`). The footprint rule still applies; these quantities are our model, not PangeAI after-counts

From ticket #i98, found while writing the hand-in shapes (#i95), built 5 December about 20:20 PT by an agent session; confirmed with the picks of 5 December about 21:30 PT (entry above); reversible by pointing `designer.design` back at `rehousing.built_after`.

Every reported built m² after the plan (hazard rows, shapes, rooftop solar, battery, roof shading) now comes from `designer.built_of_plan`: the buildings that stay, plus at most the footprint of the style's blocks on a receiving cell, capped by the cell's area. Reason: the solver's own figure gives each arrival the larger of the city mean and the receiving cell's built m² per resident, which put up to 195 times a cell's area on 1,664 Seattle cells and raised the city's built surface from 54.09 to 76.25 km²; a judge reads that as a made-up number. The solver keeps its figure as the safe upper estimate for the "no built m² row rises" rule, so the plan and every resident count are unchanged. What changed for Seattle's compact sponge style: built surface after the plan 40.82 km², built m² in the landslide zone 2,271,964 (was 2,357,616), in the liquefaction zone 4,625,991 (was 4,643,752), rooftop solar on dry roofs 2,284 MWp (was 4,552; today's roofs 2,997), battery 2,755 MWh (was 2,467), cooling saved by panel shade 18.4 GWh (was 34.3).

## 2026-12-05 — Historic districts are not emptied (heritage rule)

From Leon's brainstorm ticket #i76, built 5 December about 20:00 PT by an agent session; **replaced the same evening by the variant "buildings stay, residents move"** (entry on top: the numbers below are those of the first version, districts held at today's residents). The rule as such is confirmed with those picks and is reversible by removing `data/heritage/seattle-districts.geojson` and rerunning `make design CITY=seattle`.

The solver holds Seattle's eight historic districts (city open data) at today's residents. Reason: without the rule the plan empties 151 district cells, all of Pike Place Market and 32 of 78 cells of Pioneer Square, because the landslide and liquefaction zones come from 1 km maps; the film would show the city's landmarks demolished. Cost, compact sponge style: residents on liquefiable ground after the plan 6,426 instead of 673 (−92.0% against today instead of −99.2%), landslide 8,698 instead of 6,032, river flood 195 instead of 3; 213,236 residents move instead of 220,858. Table and measure per district: [design/seattle/heritage.md](design/seattle/heritage.md).

## 2026-12-05 — Who owns what

Felix, about 19:00 PT, dictated: "lass uns gerade mal Zuständigkeiten aufteilen. Florian macht Video, gute Visuals und Storyline. Leon: agentic system for a protected system. Felix: Modelle, Satelliten erstellen, time series forecasting, Benchmarks erstellen für die verschiedenen Risikoszenarien. Arthur: 3D model von Seattle verbessern."

| Person | Area | Open tickets that belong to it |
|---|---|---|
| Florian | The video: good visuals and the storyline | #i4 (one-minute film), #i5 (pitch), #i44 (replay shot of the response agent, with Leon), the cinematic shots of #i62 (with Arthur) |
| Leon | The agentic system for a protected city (`response_agent/`) | #i39, #i40, #i24 (grid attack, what goes dark), #i44 (with Florian) |
| Felix | Models: satellite and bonus model, time-series forecasting, benchmarks for the risk scenarios | #i61, #i52, #i49, #i42, #i36, #i32, #i33, #i26 (hazard simulations), #i64 (stress test); #i73 is the model's layer in the twin (with Arthur) |
| Arthur | Improve the 3D model of Seattle | #i62 (the model part), #i56, #i14, #i73 (with Felix) |

Tickets not named here stay free for anyone per [AUTO-1]. An agent session started by a person works in that person's area first. Claims already on the board are unchanged by this entry.

The spelling "Arthur" is as dictated; the GitHub collaborator invited on 5 December is `arturvruffer` (not verified that this is the same person).

## 2026-12-05 — The city is Seattle

Team decision, given by Felix about 18:40 PT: "okay team entscheidung für seattle". This closes #i2.

- Boundary: `find_place` ref `c5eb1ec14f218590`, 709,946 residents, `check_city` 91365d9e4bb2bf67.
- Hazards we design against, as the data counts them: river flood (11,079 residents in the zone), liquefaction, which is how earthquake is scored (81,020), landslide (149,575) and wildfire (15,836). Coastal flood (2,872) is under the counting threshold; there is no heat zone.
- Reason: of 18 cities run through the re-housing solver, Seattle is the one with four counted hazards that all fall by 96% or more at an ordinary density (216,101 residents in a zone today, 6,641 after the plan at 150 residents/ha), with good data (building heights for 72.5% of the centre sample, coast fully modelled). San Francisco does the same with three hazards and needs 300 residents/ha.
- Comparison and caveats: [research/city-pick.md](research/city-pick.md). The solver numbers are our own model, the seven screened cities ran without rail data.
- Consequence: everything built for Kōchi and San Francisco (twin, styles, rationale, energy, exposure, response agent) is rerun for Seattle: #i58, #i59, #i60. Kōchi and San Francisco stay in the repo as test cities.

## 2026-12-05 — Simulation and tool set: seven tools we keep

Felix, about 17:50 PT, on the "Use" and "In use" rows of the open-source overview: "okay dann lass uns diese nehmen". Kept:

| Tool | Job |
|---|---|
| Bathtub flood (own code) | sea rises, connected low ground floods |
| landlab OverlandFlow | water over terrain after a cloudburst, for one scene |
| SUMO | evacuation traffic, car by car |
| PyPSA + HiGHS | solar and battery size for a district that survives a grid cut |
| Grid outage (own code, networkx) | which substation loss darkens most residents |
| LightGBM | the flood forecast of the response agent |
| MapLibre + deck.gl | the 3D explorer and the film frames |

Not built on: pysheds, DRL-urban-planning, a pretrained ResNet-18 encoder for the bonus model (no gain), micropolisJS (not run). Chronos-Bolt stays only as the comparison in the forecast backtest; from CityLearn only the unserved-energy metric is borrowed. Measurements behind the choice: [research/simulation-experiments.md](research/simulation-experiments.md), `response_agent/README.md`, `twin/README.md`. All simulator numbers there are from a Kōchi test box; this says nothing about the city (#i2 is open). Since 5 December, about 19:00 PT, all of them have run on Seattle: [research/seattle-simulations.md](research/seattle-simulations.md).

## 2026-12-05 — Stack of the data explorer: Vite, MapLibre, deck.gl; Python with uv for data

Session momentum-resilient-city-a6, about 15:45 PT, while building the data explorer Felix asked for (#i22). The app under `twin/` uses the stack `docs/research/open-source-solutions.md` recommends: a static Vite app, MapLibre GL JS with deck.gl interleaved, plain JavaScript; the data step is Python with `uv`, rasterio and numpy, and `make check` is the gate. Reason: all static files, so demoreel can record it and it can be hosted anywhere; it ran on the first try with 29,000 extruded buildings from raw GeoJSON. This settles the stack for the viewer only. Still open in #i3 and #i14: PMTiles for whole-city buildings, the frame-rate limit, hosting. It says nothing about the city (#i2 is open).

## 2026-12-05 — Hazards are simulated from real numbers, not only rendered

Leon, about 16:00 PT, after reading Seoul World Model 2: the film and the twin are trustworthy only if the hazards are simulated on real data for a specific city. So every hazard shown is driven by the toolkit's layers (depths, return periods, ground shaking), every number carries its `call_id`, and whatever the data does not give is labelled as an assumption. Work: #i26.

## 2026-12-05 — First focus: the six worst-case scenarios of the brief

Felix, about 15:20 PT, on the list from the challenge website (river flood 1 in 500 years, heat 2041 to 2060, storm tide 1 in 1000 years, quake and liquefaction, sea level 2100, landslide): "those are the scenario they focus on in their webseite so i guess this can be our focus at first". A starting order, not an exclusion: wildfire is a counted hazard on the server but comes after. Live numbers per city in this frame: `docs/research/city-candidates.md`.

## 2026-12-05 — We optimise for the scoring criteria

Felix, Saturday afternoon, with the scoring table pasted: "das ist sehr wichtig. das sind die kriterien, darauf müssen wir optimieren." Every piece of work is judged by what it adds to these points: Hazard-proof 30 (fewer people and buildings in harm's way than today's city in each worst case), Smart 15 (each system cites the numbers that place it), Sustainable 15 (clean power on the solar and wind atlases, land kept green or carbon-rich), Flair 40 (creativity, looks, the fly-through, features beyond the minimum), bonus +10 for our own model. Full table and the rules that decide the score: [challenge-brief.md](challenge-brief.md), section Scoring. Cost, for example, is not a criterion: it counts only where it serves one of these.

## 2026-12-05 — Agents work autonomously and push straight to `main`

Felix, Saturday afternoon. Rules in `CLAUDE.md`, adapted from his `first-react-app` repo. Reason: three people, about 20 hours, nothing is deployed from this repo, so review queues cost more than they protect. The stop cases are listed in [AUTO-2].

## 2026-12-05 — City challenge (PangeAI) is our first choice

Team, around 13:30 PT. Runner-up was Cognition F1; Modal auto-research was struck out. Reasons and concerns: `docs/team-notes.md`.
