# Seattle live pitch — rehearsal script

## Prompt, Q&A and rehearsal decisions

Felix's overnight brief, 6 December: prepare everything for the presentation; probably no slides; show the story film, then explain the functional solver and time-series forecast. His emphasis: “Besonders zu den Models kann ich selbst einfach was erzählen.” Deliver two three-minute options, short technical explanations, a number/source card, twenty hard questions and an offline fallback

No questions were sent while Felix slept. **Rehearsal recommendation, not a product or film decision:** use variant A if Florian has an accepted film; use B if the film is unavailable or its captions are stale. Suggested speaking allocation: Felix delivers both technical explanations; Leon handles Q&A on the solver/response system; Florian operates the film/twin and answers visual-model questions. These are rehearsal roles for the team to accept at 10:00

The script uses the adopted `compact_sponge` plan, including the revision referenced by `c572d96c`. Its style-file SHA-256 is `0287c9ea82e50ef9c5dbb66a6598958c146211b3bcfe113b2b82891c5e61adde`. The [relocation audit](../data/relocation-proof/summary.json) records the same hash. The [older residual-exposure experiment](research/seattle-residual-exposure.md) explains the earlier optimiser concession; its nonzero residuals are historical, not today's headline

All timing is an authored rehearsal budget, **not a measured human delivery**. Word counts below count spoken number expansions and hyphenated components separately; `Chronos-2` is “Chronos two” and `LightGBM` is “Light G B M”. At Felix's requested planning rate of **2.4 words/second**, a 45-second slot holds at most **108 words**, and a 20-second answer at most **48**. Operator cues, headings and sources are not spoken

## 20-second click-to-explain demo (#i206)

Felix's 10:14 PT correction: show this in the real 3D city used by the film and pitch, not the old explorer. Use as a rehearsed replacement inside the solver explanation or in Q&A, not an extra segment added to the clock. Preload the three `/future.html?why=…&clean=1` links below; each frames the cell and opens the large native **Why this place?** panel. The three buttons inside it switch examples without a page reload. Timing is an authored operator budget, not a measured spoken performance

| Seconds | Click / visible evidence |
|---|---|
| 0–7 | [Restored 3D landslide slope `r121c125`](http://localhost:5273/future.html?why=landslide&clean=1): **80.4 → 0** residents, **100%** in the mapped landslide zone, moderate class, **root forest with terraces**. Point at the green ground and the one-sentence adopted rule |
| 7–14 | Click **Receiving block**, or open [3D receiving cell `r144c142`](http://localhost:5273/future.html?why=receiving&clean=1): **20.5 → 190**, outside all five mapped zones. District origins and distances are already visible; the eight-floor limit is explicitly a planning cap |
| 14–20 | Click **Kept heritage**, or open [3D historic building `r149c139`](http://localhost:5273/future.html?why=heritage&clean=1): **161.4 → 161.4**, historic fabric retained. Point at the building and the two equal numbers; sources stay folded unless a judge asks |

Suggested narration (41 words; 17.1 seconds at the rehearsal rate): “Here, homes leave the mapped landslide zone, and the slope becomes green. Here, existing built-up land receives people, outside the five mapped zones. Here, historic buildings and residents stay. Every number has a source; the moves shown are district estimates.”

During a playing presentation fly-through: **Space** pauses at the current camera, click a building or piece of ground to inspect it in place, then **Space** resumes the same route and closes the panel. Clean presentation mode does not hide the why panel. Preload before the speaking clock; model streaming is not part of the 20-second budget

Population source: `data/rehousing/seattle-plan-compact_sponge.tif`, bands `population_today` and `population_plan`, at the named row/column. Hazard values: toolkit bands named in the card; move totals/distances: `data/relocation-proof/od.csv`. District flows do not identify this cell's household destinations; within-district distance is zero by the solver convention. [Viewer and evidence guide](../twin/README.md#click-to-explain-the-seattle-plan-i206)
## Current pitch — film plus continuous two-minute flight (#i209)

**Finished HQ background video (#i222, 11:54 PT):** `/Users/felix/Downloads/seattle-flythrough-2min-hq.mp4` — 1920×1080, 30 fps, exactly 120 seconds, silent. Play this after the one-minute film. All 3,600 frames were rendered at native 3840×2160 on NVIDIA L40S with all 45 detail tiles retained at every distance, then Lanczos-filtered to 1080p. All 129 native stop/boundary proofs and 19 decoded movie stops were inspected; the complete MP4 decoded with zero errors. Receipts and encoded contacts: `runs/flythrough/pitch-hq/verified-cloud/`. SHA-256 `aa23cd2c9a43e39e909fed9cb0f84bead4da90751012287a4a7eb56d6c4533f6`

The original `/Users/felix/Downloads/seattle-flythrough-2min.mp4` remains byte-for-byte intact (SHA `5af10d1f74c3f4dac42ccfd07fa78ac36bd4d5e73bac54355f50d5708c0bf390`). That earlier local recording loaded nearby detail but still used coarse tiles far away; Felix's 11:09 PT feedback prompted the HQ replacement. H100/H200 supplied a successful GPU proof but the long farm suffered context-switch faults/slow capture; the final full movie uses 60 short L40S ranges. All six apps started for the HQ attempt are stopped with zero tasks. [Teammate setup, exact flags, costs and limits](../film/modal_render/README.md#cold-start-for-a-teammates-agent)

Felix's 6 December correction replaces the earlier rehearsal recommendation for this pitch: one-minute film, then a two-minute background flight while the team talks. His 10:06 PT wording is explicit: “einmal konsekutiv … uncut … schnell und langsam”. The route is one continuous bounded camera spline, geographically north to south, with eased fast transit and slow architectural passes. There are no camera cuts, interior holds or player changes. Earlier variants below remain alternatives, not extra segments

For live inspection, preload `http://localhost:5273/future.html?path=seattle-pitch-2min&presentation=1&autoplay=0` and press Space once. Automatic URL: `http://localhost:5273/future.html?path=seattle-pitch-2min&presentation=1`. Live continuous detail loading remains #i214; the finished MP4 is the pitch background. Authored motion lasts **112 seconds**, followed by an eight-second final hold in the recording. These are talk cues, not screen captions; every path caption is empty. Times start after the film, and the camera keeps moving across cue boundaries. Human delivery has not been timed

| Seconds | On screen | Criterion served | One sentence to say, with checked number and source |
|---|---|---|---|
| 0–10 | North Seattle opening, skyline, water and Mount Rainier; descend toward rail | Flair 40 | “Our proposal keeps all **709,946 residents** in Seattle, with the mountains, shoreline and neighbourhoods that make it Seattle.” — [results/numbers.json: residents](../results/numbers.json) |
| 10–22 | Slow pass beside the north SkyTrain platform and its moving shuttle | Smart 15; Flair 40 | “The plan sites **22 stops** from the population map, while the moving SkyTrain shows our architectural transit proposal.” — [results/numbers.json: transport.stops](../results/numbers.json); [rail animation](../twin/future/rail.js), [Ring City](research/ring-city.md) |
| 22–29 | Receiving neighbourhoods north of downtown, planted terraces and courtyards | Smart 15; Flair 40 | “The solver's mean move is **0.507 kilometres**, keeping people close to their existing lives.” — [relocation-proof/summary.json: distance.solver_distance_km.mean](../data/relocation-proof/summary.json); internal-district moves count as zero, not measured household routes |
| 29–37 | Same continuous neighbourhood pass: roof-panel banks and green roofs | Sustainable 15; Smart 15 | “Our dry-roof sizing gives about **2.2 gigawatts peak** of solar potential; these panel banks are illustrative.” — [results/numbers.json: power.rooftop_mwp_plan, 2,218.6 MWp](../results/numbers.json); capacity potential, not annual generation or an engineered panel layout |
| 37–49 | Low oblique pass around paired Cascade towers, planted balconies and bridges | Flair 40 | “**Two garden bridges** connect the Cascade landmark towers above the rebuilt city.” — [future_cascade.py: PAIR and bridges](../tools/model3d/future_cascade.py); [model notes](research/seattle-2080-model.md) |
| 49–58 | Commons tower and ribbed hall, nearby S01 reference, roof solar | Smart 15; Flair 40 | “S01 is one of **86 sited shelter references**, with straight-line reach rather than certified refuge capacity.” — [results/numbers.json: shelters.sites](../results/numbers.json), [shelter sites](../data/siting/seattle-shelters.geojson); the Commons is a fitted architectural study beside the planning site |
| 58–65 | Lower pass toward the folded solar-wing rain court | Smart 15; Sustainable 15; Flair 40 | “The F03 candidate point is **135 metres** from S01; the offset rain-court study combines public gathering space with folded solar wings.” — current exported `seattle-plan.json: study.shelterDistanceM`, [study source](../data/model3d/seattle-study.json), [model notes](research/seattle-2080-model.md); distance measures F03 before the roof-centre offset, and drainage, power and structural performance remain unassessed |
| 65–75 | Heritage blocks, harbour cranes, retained port and shoreline; turn into SoDo | Flair 40 | “**Eight district polygons** anchor our heritage protection while the surrounding city changes.” — [seattle-districts.geojson: eight features](../data/heritage/seattle-districts.geojson); the model's district mask, not a new landmark designation |
| 75–86 | Low Rain Grove pass: timber collectors, elevated walk and pond chain | Flair 40; Sustainable 15 | “**Seven timber rain collectors** turn this floodable landscape into a memorable public place.” — [future_grove.py: TREES](../tools/model3d/future_grove.py), [Rain Grove notes](research/seattle-2080-model.md#rain-grove-in-sodo); unscored design study, not proof of flood-safe occupation |
| 86–94 | Climb over restored western slopes and connected sponge valley | Sustainable 15; Hazard-proof 30 | “The plan identifies **552.5 hectares** of future planting potential, distinct from carbon already stored today.” — [results/numbers.json: sustainable.tree_planted_ha](../results/numbers.json); planting geometry illustrative, and maturity not immediate |
| 94–109 | Continuous pullback: river RP500 → coastal 2100 zone → landslide → liquefaction → wildfire | Hazard-proof 30 | “We test the **500-year river map** and the other scored source zones one after another, without claiming a coupled disaster simulation.” — [results/numbers.json: hazards](../results/numbers.json), [hazard sources](research/seattle-simulations.md); individual boundaries replace each other until the final all-five view |
| 109–120 | All five scored boundaries over Proposed; motion finishes at 112, then hold | Hazard-proof 30 | “With **240,212 residents relocated**, the current plan leaves **zero residents in each of the five scored zones**.” — [results/numbers.json: moved and hazards[].residents_after](../results/numbers.json), [relocation audit](../data/relocation-proof/summary.json); buildings remain, rows overlap, and heat/shaking remain citywide context |

**Visible-model boundary:** floating solar is absent from the inspected model and has no checked placement ledger; it is not a tour stop. Roof PV is the visible substitute; missing floating-PV work is already described in model integration request 1. The animated Ring network includes extra architectural transfer stations and differs from the 22 analytical stop sites. Shelters are planning references; a hall's appearance does not establish capacity or safety

**Operator evidence:** screenshots and measured playback/collision receipts are local under `runs/flythrough/pitch-2min/`. The route uses completed current browser model `084dcc7bb5f275867bd0bb498c6b2fd1415dc52c7ec194a0e798cb9fe0954c44`, matching Ring JSON/GLB, and style SHA `0287c9ea82e50ef9c5dbb66a6598958c146211b3bcfe113b2b82891c5e61adde`. Do not combine an older browser manifest with newer Ring assets. Loading is outside the speaking clock

## Variant A — film first, then ninety seconds of technical talk

Exactly 180 seconds: 60-second film, 90 seconds of Felix speaking, and two 15-second visual holds. The holds make the live result readable; loading happens before the clock. The existing unattended 174-second route is **not** played in full after the film

| Clock / duration | What plays / operator action | Who speaks | Words / budget at 2.4 w/s |
|---|---|---|---|
| 00:00–01:00 / 60 s | Florian plays the accepted local story MP4, full screen. Latest shared order: gloomy Today/title → typed prompt → bright Proposed → forecast → children/storm → boarding → hazards/finale | Film's own audio only, if present; no competing narration | 0 live / 144 maximum; film soundtrack not counted as speech here |
| 01:00–01:15 / 15 s | Switch to a **preloaded** live twin. Hold Proposed at the whole-city view; the receipt-backed table compares Today → Proposed, with mapped hazard edges on | Nobody; let the audience inspect | 0 / 36 |
| 01:15–02:00 / 45 s | Live twin held on the scored comparison; no scrolling through other demos | Felix: **Solver**, verbatim below | 106 / 108; 44.17 s |
| 02:00–02:45 / 45 s | Keep the twin visible. Do not add an unprepared page switch; `/ml.html` is a Q&A reserve | Felix: **Forecast**, verbatim below | 108 / 108; 45.00 s |
| 02:45–03:00 / 15 s | Hold Proposed and the worst-case source zones. If needed, silently point to retained-building counts. End on the film/twin's closing image | Nobody; final visual hold and applause headroom | 0 / 36 |

For the held twin use `http://localhost:5273/future.html?path=seattle-pitch-2080&presentation=1&autoplay=0&t=146`. The path's source-zone closing view is available from this beat; inspect its state at rehearsal. **Space starts a moving route**, so leave the hold paused. The [default full route](http://localhost:5273/future.html?path=seattle-pitch-2080&presentation=1) is variant B, not an additional three-minute segment

**Film gate:** the known complete local drafts are 60 seconds, but their old captions/geometry do not establish a current-plan final. The latest assembled film, approval, audio and final duration are **not verified here**. Do not assemble or edit it for this script. If its accepted duration changes, recalculate the clock before rehearsal; retain the two complete 45-second explanations or select B

## Variant B — talk over the three-act fly-through

Preload `http://localhost:5273/future.html?path=seattle-pitch-2080&presentation=1&autoplay=0`. At zero, Florian presses Space once. No film or other live demo is added inside this variant. The authored route ends at 02:54 and holds; the last six seconds are headroom. [Prior browser measurement](pitch-draft.md) was 175.80 seconds at 1×, excluding loading; it is not a promise about the presentation machine

| Clock / duration | Screen / cue | Speaker and exact text | Words / maximum |
|---|---|---|---|
| 00:00–00:30 / 30 s | Today, source hazards on; Duwamish camera at 00:16 | Leon, **B1** below | 55 / 72; 22.92 s |
| 00:30–01:15 / 45 s | Slopes at 00:32; Proposed and move lights begin 00:48; pullback at 01:10 | Felix, **Solver** | 106 / 108; 44.17 s |
| 01:15–02:00 / 45 s | Receiving city at 01:30; worst-case act begins 01:50. The narration explains the forecast; the water picture is not its predicted extent | Felix, **Forecast** | 108 / 108; 45.00 s |
| 02:00–02:25 / 25 s | Current scored table; toolkit river at 02:08 | Leon, **B4** below | 55 / 60; 22.92 s |
| 02:25–02:45 / 20 s | Whole-city closing camera at 02:26; all five source-zone edges remain visible | Leon, **B5** below | 41 / 48; 17.08 s |
| 02:45–03:00 / 15 s | Say nothing more; route holds from 02:54 | Nobody | 0 / 36 |

### B1 — opening

Seattle is already here. So are its floods, unstable slopes, liquefiable ground and wildfire edge. We asked where people could live while every mapped worst case stays switched on. This twin shows a proposal with an auditable population plan, not a certificate that the city survives. First the Earth, then the move, then the test.

### B4 — read the result

The plan moves about two hundred forty thousand residents within Seattle. All five scored resident rows reach zero in our grid calculation. The buildings column does not: historic fabric and other retained buildings still count. The mean move is about half a kilometre in a district approximation; moves inside one district count as zero distance.

### B5 — close

The film and the twin illustrate the future; the receipts show what we actually counted. Operational safety, resident agreement and construction feasibility remain open. Our contribution is a reproducible way to test those choices. The Earth gets room. Seattle stays home.

## Solver — forty-five seconds

<!-- speech:solver:start -->
We treat Seattle as one hundred metre cells. For each hazard, exposure is residents times the share of a cell inside its zone. One objective adds five exposures, each divided by today's exposure, so a large zone cannot dominate. Three linear programming stages reduce exposure, minimise movers, then shorten district moves. Hard rules conserve population, cap housing capacity, preserve rail access and historic buildings, and restrict receiving land. This Seattle version requires zero residents in all five scored zones, with new homes on existing built land. It moves about two hundred forty thousand people within Seattle. Retained buildings remain exposed; this is planning, not engineering certification.
<!-- speech:solver:end -->

**Functional reference:** `exposure_h = Σ(cell residents × zone share_h)`; stage-one objective `Σ_h exposure_h / exposure_today_h`, for hazards with positive baseline exposure. This is an equal-weight planning objective, **not a joint hazard probability, expected loss or casualty model**. Stages two and three minimise departures and district resident-kilometres under the earlier constraints

**Current-plan distinction:** the generic solver permits an exposure/movement trade-off. The adopted Seattle style sets tolerance to zero **and** fixes departures from every cell with a positive scored-zone share. Zero here is an explicit policy constraint whose feasibility is checked, not evidence that the model discovered street-level safety. Receiving capacity uses built-up land, reserve/service/footprint allowances and the eight-storey ceiling; exclusions include trees, protected/steep ground and unknown hazard data. Rail reach cannot fall; heritage keeps buildings but allows residents to leave. The reported building-footprint/count calculation is a separate downstream planning rule

Sources: [`tools/rehousing.py`](../tools/rehousing.py), `solve_full`, `_shorten_moves`, `evaluate`; [`tools/designer.py`](../tools/designer.py), `plan_settings`, `built_of_plan`; [`tools/styles.json`](../tools/styles.json), `_shared.by_city.value.seattle`; [solver documentation](../tools/README.md#re-housing-solver-rehousing); [current land/capacity proof](research/seattle-relocation-proof.md)

## Forecast — forty-five seconds

<!-- speech:forecast:start -->
We fine tuned Chronos two on nine years of Seattle tide gauge data, using past water, regional wind and pressure plus known tides. On the separate twenty twenty six test, six hour mean absolute error was about three centimetres. But average error is not warning skill. In a separate historical replay, calibrated Light G B M warned before eight of nine minor threshold episodes; Chronos warned before five, with fewer false alerts. That replay uses an earlier trained checkpoint, not the nine year model. These are saved historical predictions, not live forecasts, and they are not connected to the response agent. Water level accuracy does not establish safety.
<!-- speech:forecast:end -->

**Functional reference:** main model local fine-tuning uses 2016–2024 Seattle hourly NOAA water levels; 2025 validation chooses the checkpoint; January–October 2026 is the final temporal holdout. It forecasts the residual around a causal harmonic tide fit, then adds the tide back. Context is past water and regional Port Townsend weather; analytical tides/calendar are known ahead. It does **not** ingest observed future weather as a forecast

**Separate warning experiment:** local training 2016–2019, selection 2020, upper-margin calibration 2021, replay 2022–2024. The 8/9 and 5/9 values use the **development-calibrated upper policy**, not median forecasts or Chronos's native q0.9. Current NOS thresholds are applied retrospectively; these are not historical issued NWS warnings. Episodes are descriptive threshold-crossing groups, not established independent storms. Historical foundation-pretraining overlap is unknown. The nine-year checkpoint did not produce this historical warning result

**Later follow-up, reserve for Q&A:** #i200 tests blends and native uncertainty on the **already-known replay**. Calibrated native Chronos q0.9 reaches 7/9 at six hours with 15 false-positive pairs, 4 false / 10 alert episodes and 39 warning-hours. It partially closes the gap but does not beat LightGBM's episode count or alter the original fixed-policy 8/9 versus 5/9 comparison. No candidate was promoted operationally. [Follow-up reports](../hazard_ml/extreme_water/iteration_results/replay.json), [protocol and limits](../hazard_ml/extreme_water/README.md#one-cheap-improvement-round-6-december-i200)

Sources: [main experiment and frozen protocol](../hazard_ml/timeseries_scale/README.md), [water metrics](../hazard_ml/timeseries_scale/results/final/water/metrics.json), [warning experiment](../hazard_ml/extreme_water/README.md), [historical training protocol](../hazard_ml/extreme_water/HISTORICAL.md), [saved decision reports](../hazard_ml/extreme_water/results/review/data.json). `/ml.html` renders saved rows, not a running forecast service; no forecast-to-response-agent integration is claimed

## One-page number/source card

Print the [single-page A4 landscape card](pitch-number-card.pdf), generated from this table, or keep this section open for rehearsal. Every empirical number used in the spoken blocks or Q&A is covered here; clocks, question indices and word budgets elsewhere are authored presentation choices. Rounded resident/building values are grid estimates, not enumerated individuals or surveyed structures. Rows overlap across hazards: **never add them**

| Say / remember | Checked value and exact source |
|---|---|
| Population stays in Seattle | 709,946 rounded; [`results/numbers.json`](../results/numbers.json), `residents.value` = 709,946.1059659275 |
| Movers | 240,212 rounded, or “about 240 thousand”; [`data/relocation-proof/summary.json`](../data/relocation-proof/summary.json), `distance.residents_moving` = 240,211.59569634934 |
| Mean move, with caveat | 0.507 km ≈ 507 m ≈ half a kilometre; same file, `distance.solver_distance_km.mean` = 0.5070081210334098. 69.7% internal moves count as 0; median 0, p90 1.904 km, max 3.457 km. Districts are 20×20 nominal 100 m cells, roughly 2 km; **not household routes** |
| River / coast residents | 11,079 → 0 / 2,872 → 0; [`results/exposure.csv`](../results/exposure.csv), `flood_river`, `flood_coast`, `residents_today/after` |
| Landslide / liquefaction / wildfire residents | 149,575 → 0 / 81,020 → 0 / 15,836 → 0; same CSV, named rows, same fields |
| Retained buildings still exposed | River 3,279.0; coast 1,108.4; landslide 2,638.3; liquefaction 3,250.0; wildfire 653.7. Same CSV, `buildings_after`; **zone-weighted estimates**, not a zero-building result |
| Receiving land / height / restoration | 1,011.8 ha after reserve, 2,859 receiving cells, 8-storey ceiling; 1,680.8 ha freed built footprint. [`results/numbers.json`](../results/numbers.json), `new_ground_ha`, `floors`, `freed_ha`; [relocation summary](../data/relocation-proof/summary.json), `receiving_land.{receiving_cells,height_limit_storeys}` |
| Housing assumption, not survey | 62.4 m² residential floor/person; half of post-reserve buildable land for residential plots, half for combined streets/services. [Relocation proof](research/seattle-relocation-proof.md#receiving-land-and-eight-storeys); 0 receiver capacity shortfalls under those assumptions, summary `receiving_land` |
| Solver / hazard resolution | LP on nominal 100 m cells, 3 stages, 5 scored zones; landslide/liquefaction source classes about 1 km. [`tools/rehousing.py`](../tools/rehousing.py), [brief](challenge-brief.md#the-worst-cases). River scored return period 500 years; physical film water can be a separate model |
| Main Chronos-2 local training | 9 years, 2016–2024; validation 2025; test January–October 2026; 2,424 origins/horizon. [Protocol](../hazard_ml/timeseries_scale/protocol.json), [water metrics](../hazard_ml/timeseries_scale/results/final/water/metrics.json). NOAA Seattle 9447130; regional weather Port Townsend 9444900, [data manifest](../hazard_ml/timeseries_scale/data/manifest.json) |
| Main test MAE, centimetres | At 1/6/24 h: Chronos-2 **1.881 / 2.866 / 4.496**; LightGBM **2.040 / 3.965 / 4.746**. “About 3 cm at 6 h” rounds 2.866. Same water metrics, `models.<model>.horizons.<h>.mae × 100`; saved predictions in sibling CSVs |
| What we trained | 119,477,664 Chronos-2 parameters, about 119 million; 4 fine-tunes × 1,000 steps. Chronos-3-large's 1,507,479,406 parameters were **zero-shot only**. [Training/results summary](../hazard_ml/timeseries_scale/README.md#frozen-training-and-selection), [selection receipt](../hazard_ml/timeseries_scale/results/selection.json) |
| Historical warning split | Train 2016–2019 / select 2020 / margin 2021 / replay 2022–2024; 26,208 hourly origins/horizon; 9 covered minor episodes. [Historical protocol](../hazard_ml/extreme_water/HISTORICAL.md), [saved reports](../hazard_ml/extreme_water/results/review/data.json), dataset `historical-2022-24` |
| Six-hour calibrated warning trade-off | LightGBM **8/9**, 19 false-positive target pairs, 6 false / 13 alert episodes, 45 warning-hours; Chronos-2 **5/9**, 10 pairs, 3 false / 8 episodes, 30 warning-hours. Same reports: minor, horizon 6, `policy=development_q90`; these are counts, **not a general reliability percentage** |
| Follow-up, same known replay | At 6 h, native Chronos q0.9 + 2021 margin: **7/9**, 15 false-positive pairs, 4 false / 10 alert episodes, 39 warning-hours. [#i200 reports](../hazard_ml/extreme_water/iteration_results/replay.json): `chronos2_native_q90`, minor, 6, `development_q90`. Different policy; no fresh test or operational promotion |
| Longer warnings / severity gaps | At 24 h both medians 0/9; calibrated upper Chronos-2 2/9, LightGBM 3/9. Historical sample: 2 moderate episodes, **0 NOS-major**, so major-warning skill untested. Same reports and [experiment limits](../hazard_ml/extreme_water/README.md#historical-warning-comparison) |
| Warning threshold / clock | Current NOS minor 2.078 m MSL, retrospectively applied; exact-target forecast plus 2021-calibrated nonnegative margin. Hourly observations, 48-hour episode grouping. [Analysis protocol](../hazard_ml/extreme_water/analysis_protocol.json), [NOAA source](../hazard_ml/extreme_water/NOAA.md) |
| Playback / film | Route 174 authored seconds, 175.80 s previously measured, load excluded; [pitch draft](pitch-draft.md). Existing local full film drafts 60 s; film final/approval unverified, [film handover](../film/README.md). No inferred current-film claim |

## Twenty hard judge questions — answers within twenty seconds

Each answer is a standalone speaking block. Stop after the answer; use its source only if the judge asks to inspect it. No predicted judge scores: [Geoffrey's interviews](research/geoffrey-interview.md#what-this-is-and-is-not-evid-1) are product-agent feedback from pasted text, not independent validation or the organiser rubric

### 1. “Zero exposed residents — are you claiming everyone is safe?”

Zero means our planned residential population no longer overlaps those fixed toolkit zones. It says nothing about structural survival, visitors, smoke or failures beyond those maps. We show retained buildings separately and keep engineering validation and operational safety as unfinished work.

Source: [current exposure CSV](../results/exposure.csv); design-basis decision still open

### 2. “Why are there still exposed buildings?”

The model preserves historic fabric and other retained buildings even when residential population leaves. Their exposure still counts. Proposed nonoccupied uses are planning commitments, not measured occupancy or completed conversions; relocating residents does not prove workplaces, hospitals or the port can function.

Source: [building-use ledger](../data/building-uses/seattle-compact_sponge.md); [functional exposure](research/seattle-functional-exposure.md)

### 3. “Is your objective hiding a trade-off between hazards?”

Each hazard's exposure is divided by its own baseline before adding the terms. Separate constraints stop any hazard row rising. For the shown Seattle plan we additionally require every touched scored cell's residents to leave, so the usual exposure-versus-movement concession is switched off.

Source: [`solve_full`](../tools/rehousing.py), [`tools/styles.json`](../tools/styles.json)

### 4. “What does the solver actually decide — does an LLM invent the city?”

The inner solver chooses departures and arrivals on fixed cells using linear programming: exposure first, fewest movers second, district distance third. Housing capacity and land rules constrain it. The architecture is an illustrative interpretation; language-model proposals do not replace the numerical feasibility checks.

Source: [solver implementation](../tools/rehousing.py); [designer](../tools/designer.py)

### 5. “Why move so many people instead of just the exposed fraction?”

The source gives a zone share per cell, not surveyed household positions within it. To clear residential exposure without inventing subcell locations, the current plan empties the whole touched cell. Hazard rows also overlap, so adding their exposed populations would double count people.

Source: [`solve_full`, `empty_hazard_zones`](../tools/rehousing.py); [historical diagnostic](research/seattle-residual-exposure.md#why-the-solver-does-this)

### 6. “Is the half-kilometre move a misleading headline?”

It needs the qualification. The mean comes from district-centre distances, and moves inside the same district count as zero. We disclose that approximation and the origin-destination ledger. It is not a measured household move, a walking route or a promise about every family.

Source: [distance distribution and OD ledger](research/seattle-relocation-proof.md#origin-and-destination)

### 7. “Do those receiving blocks really house everyone?”

The audit includes existing residents on receiving cells as well as arrivals. Every cell meets capacity under the stated floor-area, height, reserve and service-land assumptions. That proves model arithmetic, not parcel feasibility, designed schools, utility capacity or a construction programme.

Source: [receiving land and eight storeys](research/seattle-relocation-proof.md#receiving-land-and-eight-storeys)

### 8. “Who consented, who pays, and when could people move?”

Nobody's consent or financing is demonstrated. The challenge grants unlimited money; real delivery would require resident agreement, compensation, replacement homes and services before moves, and phased construction. Our phasing is an assumed aggregate sequence, not a household-level delivery commitment.

Source: [challenge task](challenge-brief.md#the-task); [phasing assumptions](research/seattle-phasing.md)

### 9. “Can you really turn the Duwamish and working land into wetlands?”

Those are proposed land uses, not approved ecological restoration. The relocation audit flags industrial areas and mapped cleanup sites; a point hit does not establish contamination extent. Hydrology, remediation, ownership and freight continuity remain unresolved. We do not count an attractive render as proof of deliverability.

Source: [freed-land screening and limits](research/seattle-relocation-proof.md#freed-land-proposal-versus-deliverability)

### 10. “Your nice smooth boundaries look far more precise than the data”

Correct. The finer cells inherit coarse source classes, and reconstructed edges are illustrations. They cannot approve individual buildings or establish slope stability. We preserve the source-map comparison and distinguish our physical scenarios; real sites need finer surveys, geotechnical checks and engineering.

Source: [source resolutions](challenge-brief.md#the-worst-cases); [viewer interpretation](../twin/README.md#editable-2080-fly-through-i127)

### 11. “What about earthquake shaking, heat and compound failures?”

The five zero-resident rows are not every hazard. Shaking and heat still affect the city, and simultaneous overlays are not a coupled disaster model. Separate quake, water, fire and runout studies expose assumptions; they do not establish surviving lifelines or whole-city operability.

Source: [all exposure rows, including unscored rows](../results/exposure.csv); [simulation limits](research/seattle-simulations.md)

### 12. “Did you actually train the big model?”

We fine tuned Chronos two, about one hundred nineteen million parameters. The larger Chronos three models were fixed zero shot comparisons, not models we trained. The selected water model beats those comparators on this held out average-error test; that claim is limited to this dataset.

Source: [all-model comparison and training receipts](../hazard_ml/timeseries_scale/README.md)

### 13. “How did you prevent forecast leakage?”

Training, validation and final test use different years. Measured inputs stop before each origin; only analytical tide and calendar are known ahead, and cross-origin learning is disabled. We have not reconstructed publication delays or audited foundation-model pretraining overlap, so this is retrospective evidence.

Source: [causal inputs and temporal split](../hazard_ml/timeseries_scale/README.md#data-temporal-split-and-causality); [causality audit](../hazard_ml/extreme_water/audit/causality_audit.json)

### 14. “Why use Chronos if LightGBM warns better?”

They answer different evaluation questions. Chronos has lower average water-level error on our main test, but calibrated Light G B M warns before more minor episodes in the separate historical replay, with more false alerts. We have not promoted either into an operational warning policy.

Source: [main MAE](../hazard_ml/timeseries_scale/results/final/water/metrics.json); [warning trade-off](../hazard_ml/extreme_water/README.md#historical-warning-comparison)

Reserve if asked about the newest run: distinguish the native-upper follow-up on the number card from the calibrated point-predictor comparison in the spoken module. Its improved hit count is follow-up evidence on known events, not an untouched test

### 15. “Eight out of nine sounds like a tiny, selected sample”

It is a small retrospective sample, not a general reliability percentage. It contains covered minor-threshold episodes, not necessarily independent storms. The local training, selection and calibration precede the replay years, but these historical events were already studied and foundation pretraining overlap is unknown.

Source: [historical evidence boundary](../hazard_ml/extreme_water/README.md#reference-and-two-distinct-experiments)

### 16. “How many false warnings did that better recall cost?”

For the calibrated six hour policy, Light G B M has nineteen false-positive target pairs, versus ten for Chronos. We also report false alert episodes and warning-hours, because long alerts merge into episodes. The extra detections are a trade-off, not a free improvement.

Source: [minor/horizon-six/development-upper reports](../hazard_ml/extreme_water/results/review/data.json); denominators on the number card

### 17. “Does six hours mean you can finish an evacuation?”

No. It is a nominal forecast horizon with an hourly observed threshold crossing. Actual crossing can occur between observations, and readiness durations are assumptions. Water level is not an inundation map, and neither the replay nor the boarding scene measures a completed evacuation.

Source: [preparation assumptions and sampling limits](../hazard_ml/extreme_water/README.md#what-an-assumed-preparation-could-finish); [film limits](film-storyline-seattle.md#rules-for-every-shot)

### 18. “Can you run the whole warning-to-response chain right now?”

The forecast page displays saved historical outputs. These forecasts are not live and are not connected to the response agent. Leon's response system is a separate prototype with its own inputs and assumptions. The film illustrates a future interaction; it does not demonstrate that integration.

Source: [forecast/response boundary](../hazard_ml/extreme_water/README.md#what-an-assumed-preparation-could-finish); [film's verified opening facts](film-storyline-seattle.md#verified-opening-facts)

### 19. “Have you counted the carbon cost of rebuilding?”

We have an order-of-magnitude demolition and construction sensitivity, not a complete city inventory. It finds a substantial carbon debt; under its low-carbon Seattle supply scenario, rooftop solar does not repay that debt within the assumed panel life. We do not claim carbon neutrality.

Source: [current life-cycle screening estimate and limits](research/seattle-life-cycle-carbon.md); [baseline land account](../data/landcarbon/seattle.json)

### 20. “Can the judges reproduce this, and has the new plan been officially rescored?”

The repository retains toolkit calls, source hashes, local exposure calculations and checked shapes. After-counts are our model on those grids. An uploaded shape set or echoed attributes alone is not an official rescore; we will show the current save status rather than call it independently validated.

Source: [current shapes status](../README.md#shapes-hand-in); [receipt method](../tools/README.md#tool-call-log-with-receipts-calllog); [handoff boundary](research/seattle-plan-handoff.md#save-and-presentation-gate)

## Fallback — prepare once, switch without debugging on stage

**Local root for every command below:** `/Users/felix/Code/momentum-resilient-city`. The local files are ignored deliverables on this Mac, not downloaded dependencies or a hosted service. This document starts no server and launches no city export

### At 10:00, before the rehearsal clock

1. Florian chooses the accepted film and verifies its current-plan captions, source-model match, spelling, audio and exact duration. Open it locally and scrub start/middle/end. A file existing is not approval; the known complete older drafts listed below are historical
2. Open the live pitch paused, allow Today and Proposed tiles to load, then test the projector, Space and the final held table. Run a full spoken stopwatch rehearsal of the chosen variant. The word budget is not a completed rehearsal; #i5 stays open until a human runs it
3. Have the portable twin running on a second **loopback-only** port before going offline. Use the revised-plan package below, not the older default static snapshot. It includes saved models/ML evidence and a local backdrop; Autocity generation still needs its API and is outside the timed pitch
4. Keep this file and `results/exposure.csv` open locally. For Q&A use `/ml.html` → main 2026 water, then Extreme water → historical 2022–2024, minor, six hours, development upper. Those are saved datasets; do not start training or a cloud job
5. Recheck [README shapes status](../README.md#shapes-hand-in) and the [film handover](../film/README.md). A later save, scene or forecast-iteration result must carry its own source before replacing a claim here

### Network or Vite fails — use the existing portable twin

The revised-plan local folder exists at `runs/twin-static-after-revised-plan-reruns/`; its lighter sibling ends in `-lite/`, and its judge ZIP is `runs/twin-static-after-revised-plan-reruns-judge.zip`. Use the full folder on this laptop. The older `runs/twin-static/` package and tracked static inventory describe an earlier model; do not prefer them just because their names are shorter

From the primary repository, in an owned terminal:

```sh
uv run python -m http.server 8000 --bind 127.0.0.1 --directory runs/twin-static-after-revised-plan-reruns
```

Open `http://127.0.0.1:8000/future.html?path=seattle-pitch-2080&presentation=1&autoplay=0`. Use `&t=146` for A's held view or Space for B. `/explorer.html?city=seattle` is the local evidence reserve; `/ml.html` is the saved-model reserve. Direct `file://` opening is unsupported. Use the bundled backdrop; the optional online basemap needs internet. Do not start another model build/export during a demo failure

**Shutdown:** Ctrl+C in that terminal after rehearsal/presentation. This is an on-demand static server, not a service to leave running overnight. If port 8000 is occupied, use another unused loopback port; never terminate an unfamiliar process

### Three-act live route fails — play its recorded backup

The silent local recording is `seattle-flythrough-3min-backup.mp4`. It follows the same `seattle-pitch-2080` route as variant B, including its captions, scoreboard and final state with all five source zones on. Use B's narration from 00:00 while it plays; do not add another film inside the three-minute slot

Open it before judging:

```sh
open -a 'QuickTime Player' /Users/felix/Downloads/seattle-flythrough-3min-backup.mp4
```

In QuickTime choose **View → Enter Full Screen** (Control–Command–F), return to the beginning and press Space at the speaking cue. It needs no browser, server, network or audio. Keep a copy on the backup presentation device before judging so a laptop failure has a usable fallback too

Recording: 1920×1080, 30 fps, 176 seconds / 5,280 frames, H.264 MP4 with no audio track. Deterministic scrubbing captures all 174 authored seconds and adds a two-second final hold. Verification includes a full decode, dimensions/duration/frame count and six decoded frames at 00:00, 00:47.967, 00:48, 01:49.967, 01:50 and 02:54. Local capture, source hashes and decode evidence: `runs/flythrough/backup/render-v2/`. This is a recording of the live twin, separate from Florian's story-film edit

### Browser/WebGL or projector interaction fails — local movie, then speak

| Existing local MP4 | Status / permitted interpretation |
|---|---|
| `runs/film/seattle-60s-v4-trailer.mp4` | Complete 60-second earlier trailer; full decode and duration checked here. Its receipt's named river/coast/landslide zero-resident captions match the current headline rows, but its **full exposure-CSV hash differs** and its city geometry uses an earlier model/plan ID. **Not the accepted current-model final**; frame as a rough illustration |
| `runs/film/seattle-60s-v3-rough.mp4` | Preserved older-plan rough cut; not a current-plan result |
| `runs/film/seattle-60s-v2-rough.mp4` | Preserved older-plan rough cut; not a current-plan result |
| `runs/film/seattle-60s-v1.mp4` | Preserved earliest fallback; not a current-plan result |
| `runs/film/v4-scenes/` | Separate scene outputs, not a verified final assembled cut. Current selection/assembly remains Florian's; do not concatenate them for this fallback |

Prefer the accepted final if Florian supplies one. If a draft's caption or geometry mismatch cannot be clearly explained, **skip that film** and deliver B's opening, the two technical modules and close against the locally opened result CSV or the verified current-plan twin stills. Matching numerical captions alone do not make an earlier model current. Known current-plan act stills are under `runs/flythrough/three-act-rebuilt/` (`act-1-detail.png`, `act-2-detail.png`, `act-3-detail.png`), as recorded in the [playback receipt](pitch-draft.md); check those files at rehearsal. They are demo captures, not a new slide deck

Failure sentence, if needed: “We have the evidence locally; I will explain the model while we show the saved result.” Then continue, without attempting network repair on stage. If every visual fails, give the two technical modules and answer questions from this number card; this establishes no claim that the visual demo worked

## Verification and explicit unknowns

The committed [receipt hand-in audit](research/receipts-audit.md) and `uv run --with networkx python tools/receipt_replay.py` provide a read-only 25-value receipt replay and six-MAE recomputation. Forecast number-card claims have native experiment sources but still lack own entries in the common call log (#i219); raw per-cell receipt indexing is #i220. The ignored local audit cited below is additional preparation evidence, not a command available from a fresh clone

This is a source-checked rehearsal document, not a new experiment, independent rescore or approved film cut. The empirical quantities above are checked against committed result JSON/CSV, solver settings/code and frozen forecast outputs. The accompanying local audit recomputes MAE from saved prediction CSVs and checks warning-report numerators/denominators, plan hashes, word budgets, doc links and local fallback integrity. Audit command and report on this Mac: `runs/pitch-prep/check_pitch.py` and `runs/pitch-prep/audit.json`; invoke with `uv run python runs/pitch-prep/check_pitch.py /absolute/path/to/checkout`

The portable package's 21 embedded source hashes match the checked plan inputs. Loopback HTTP requests check the local pitch, explorer, model manifests and saved warning page data; this is **not a new WebGL visual or offline-browser rehearsal**. The temporary audit server shuts down in its own cleanup block. The historical v4 MP4 fully decodes without errors. The printed number card is one PDF page at 9-point body text; its rendered page was inspected for clipping and readability

**Unverified / must not be claimed:** accepted current-plan final MP4 and final soundtrack; a completed human timed rehearsal; measured live inference or forecast-to-agent integration; historic foundation-pretraining independence; household travel routes; construction/consent/engineering approval; a coupled multi-hazard simulation; actual casualties avoided; final organiser score. Current uploaded-shapes status is a separate mutable hand-in item; read the README rather than copying the historical saved ref

Source files are authoritative if a later main update changes the plan or model. A new experiment may add a comparison, but does not retrospectively turn this script's historical warning replay into a blind test. The parallel requirements-audit task #i187 and hand-in checklist handle wider submission compliance; this script does not submit, upload, publish or send anything externally
