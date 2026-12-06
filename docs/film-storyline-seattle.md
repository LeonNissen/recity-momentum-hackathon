# Seattle — the warning before the storm

Next film version: Felix's faster-cut order of 6 December 03:50 PT, reconciled under #i186. This is the shared plan, not an assembled cut. Earlier v3 feedback and drafts remain below as history. Florian's [storyboard](film-storyboard.md) remains separate

The video/Higgsfield work is with **Florian** from 6 December 04:35 PT; **Felix keeps only the forecast-measurements scene**, which is beat 4 in the order below. [The tracked handover](research/higgsfield-film.md) contains clips, source frames, exact prompts/settings/credits and the unrun low-camera continuation; [the rough-cut handoff](../film/README.md#handover-to-florian--6-december-0435-pt) supplies cameras, look, verified export pointers and labelled reference stills. Codex starts no further generation or full-film assembly

## Prompt and decision

Felix, about 03:50 PT, verbatim: "storyline new, old seattle start, dann "improve seattle, make no misaktes" - dann neues seattle. und dann warning mit time seraices forecasing, kinder szene, gewitter kommt ran, und dann wie gehabt. kann gerne etwas schneller geschnittein sien"

A minute later, verbatim: "und am anfange einfahc diese düstere seattle"

Use the agreed on-screen prompt **`improve seattle, make no mistakes`**, exact lower case and typed character by character. Today's city is gloomy, grey and overcast; the new city is the bright contrast. The Today-to-Proposed reveal now belongs near the start, before the forecast, rather than in the finale. These decisions supersede the earlier opening order. Source: `runs/sync/film-storyline-v4-felix.md`, read in full

Earlier confirmation of the original children idea, retained as context:

Felix, about 03:25 PT, verbatim: "okay dann mach in dne plan mit dem ursprüngliche video idee also das mit dne kindern in das repo"

At about 03:05 PT he said: "mach die szenene alle parale in parallel sesiosn und dnan ersmtla nicht zusammefügen damit es shcneller geht go". The no-assembly instruction remains; the later 04:35 PT handover governs who continues the video

## The idea in three lines

- Gloomy Seattle, Washington → typed prompt → bright redesigned Seattle
- The forecast warns; children walk through Rain Grove, then the sky darkens and the storm arrives
- People board the train; water, slope failure and aftermath lead to the hazard-map finale and presentation

"The city holds" is the story's aim, not a measured claim that every building survives or everyone is safe

## Scenes in order

The folders below retain the parallel scene preparation under primary `runs/film/v4-scenes/<key>/`, outside worktrees. They are handoff sources, not permission to restart the scene sessions or claims of accepted final footage. Florian selects the video shots; Felix retains the forecast. Keep the retained folders and their provenance in place

| Order / key | What is seen | Source / real place | Owner / retained folder |
|---|---|---|---|
| 1 · gloomy-old-seattle | Gloomy Today Seattle, grey/overcast/rain mood, large **Seattle, Washington** title; shore-to-skyline or helicopter-style rise | Today phase of the shared real-city export; title belongs on the old city | Florian / `gloomy-old-seattle/`; title source also in `title-flyover/` |
| 2 · prompt-reveal | Exact lower-case **improve seattle, make no mistakes**, typed character by character; wipe or morph from Today to Proposed | Matched camera and phases of the same city; transition belongs here, not at the end | Florian / `prompt-reveal/`; earlier untyped `before-after-finale/01-before-after.mp4` remains a reference, not this prompt beat |
| 3 · title-flyover | Bright new Seattle, morning/landmarks; contrast with the old city | Current Proposed waterfront, skyline and designed landmarks | Florian / `title-flyover/` |
| 4 · opening-forecast | Measurements and a time-series forecast reaching its threshold; cinematic warning beat | Historical Seattle gauge and regional Port Townsend weather; verified forecast facts below, not a wired response-agent trigger | Felix / `opening-forecast/`; the folder name is historical, not its position in the film |
| 5 · kids-rain-grove | Peaceful backpacked children, rear follow and close angles; **last angle darkens as the storm approaches** | Actual Rain Grove/loop/planting, `/future.html#rain-grove`; people/walk illustrative, no safe-foundation claim | Florian / `kids-rain-grove/` |
| 6 · storm-approach | Storm front arrives; connect naturally from the darkening kids angle | Same-model skyline and/or close Rain Grove; authored weather | Florian / `storm-approach/`; relevant retained study in `hazards-real-model/` |
| 7 · train-boarding | People visibly board the actual elevated Ring City train, then depart; shelter arrival only if sourced | Recorded model station; shelters/stops from `data/siting/`; no throughput or completed-evacuation claim | Florian / `train-boarding/` |
| 8 · hazards-real-model | Wave/flood, landslide, aftermath; other hazard views where available, with close angles | Shared current-plan terrain/homes/trees and matching hazard manifests. Label physical assumptions or authored illustration; [simulation evidence](research/seattle-simulations.md) | Florian / `hazards-real-model/`; the separate old-vs-new comparison brief is unchanged |
| 9 · before-after-finale | All hazard layers together and end card; **no repeated old-to-new reveal here** | Simultaneous maps are an illustration, not coupled physics. Card values read from current `results/exposure.csv`, with plan/model hashes | Florian / `before-after-finale/` |

Cut faster than v3: retain useful **2–3-second variants** rather than the earlier 6–10-second scene defaults. These are beats, not a newly locked runtime or an assembled film. The existing optional [60-second EDL](../film/feedback-edit.json) already follows this order; Florian can adapt it, including the fixed organiser clips, when assembly is authorised

**Nothing is assembled until Felix says so.** No new render, generation or scene-code change is part of this documentary reconciliation

## Current-plan captions

Use these values for a newly rendered caption after #i134. Preserve earlier cuts as history; the film owner updates its own title source and verifies the plan/model hashes before assembly. A refreshed title cannot make an older city export current

| Allowed on-screen wording | Exact source file / field |
|---|---|
| 240,212 residents relocate within Seattle | [`data/relocation-proof/summary.json`](../data/relocation-proof/summary.json), `distance.residents_moving` = 240,211.5957 |
| Mean solver move: 507 m | Same file, `distance.solver_distance_km.mean` = 0.507008 km; district-centre approximation, internal moves count as zero, not household routes |
| 1,011.8 ha receiving ground · 2,859 cells · 8-storey limit | Same file, `receiving_land.style_reported_receiving_ha`, `receiving_cells`, `height_limit_storeys`; these are solver quantities, not uniform heights in the 3D architecture |
| Landslide-zone residents: 149,575 → 0 | [`results/exposure.csv`](../results/exposure.csv), `hazard=landslide`, `residents_today/after` |
| River flood-zone residents: 11,079 → 0 | Same file, `hazard=flood_river`; scored RP500 zone, separate from animated physical flood fields |
| Coastal / liquefaction / wildfire-zone residents after: 0 / 0 / 0 | Same file, `flood_coast`, `liquefaction`, `wildfire`, `residents_after` |
| Built footprint returned to park and wetland: 1,680.8 ha | [`data/relocation-proof/summary.json`](../data/relocation-proof/summary.json), `freed_land.freed_footprint_ha`; not the total area of all restoration cells |

Caption the exposure comparison **Our plan on toolkit zones**. Zero applies to scored residents; buildings, facilities and separate physical-scenario exposure remain. Do not say lives saved, all slopes safe, all hazards survived or an evacuation completed. If the footer cannot carry the solver-distance caveat legibly, omit the distance caption

## Rules for every shot

- One real 3D city model for all city shots, including the hazards: same houses, terrain and trees. Use current `origin/main`, record export/source hashes and reconcile revisions before assembly; the forecast insert shows measurements
- Close shots at eye level wherever the scene allows. Rain Grove and boarding must read as places people use; keep the wide title shot
- No invented numbers and no “lives saved”. Every caption needs a repo source, units and the matching plan revision. Earlier film numbers are history, not current results
- The forecast is not wired to Seattle's response agent. Do not portray a sent alert, automatic response or completed evacuation as demonstrated behaviour. Boarding is an illustration
- Water level at a coastal gauge is not a Duwamish flood-area forecast. Label each hazard model, assumptions and limits; simultaneous overlays are an illustrative stress montage, not a coupled multi-hazard simulation
- Rain Grove overlaps mapped river flooding and liquefaction. A peaceful walk there is not proof of safe foundations, access or shelter capacity ([site limits](research/seattle-2080-model.md#rain-grove-in-sodo))
- Nothing is assembled until Felix says so. Leave shared edits, including `film/edit-v3.json`, alone; each scene owner writes only its own scripts/output folder. Missing model assets go to model integration requests

## Verified opening facts

Rechecked against the [larger time-series experiment](../hazard_ml/timeseries_scale/README.md) and [extreme-water experiment](../hazard_ml/extreme_water/README.md). The local opening-facts memo is context; these tracked sources govern captions

| Subject | Checked fact / allowed wording |
|---|---|
| Measurements | NOAA 9447130 Seattle verified hourly water heights, metres MSL. Wind and pressure are past observations from NOAA 9444900 Port Townsend, a regional station, not a Seattle sensor |
| Inputs | 512 hourly history steps, ending one hour before issue. Only harmonic tide and calendar are known ahead. The 36-constituent tide fit uses the preceding 366 days; the model predicts the residual, then tide is added back. Reported horizons: 1, 6 and 24 h |
| Main fine-tune | Four Chronos-2 models, each 119,477,664 parameters, all parameters fine-tuned for 1,000 optimiser steps on four concurrent H100s. Training water years 2016–2024: nine years; 2015 is tide warm-up. Validation 2025, test January–October 2026, 2,424 origins per horizon. Do not caption this as “trained on ten years” |
| Runtime | 104.882 s entrypoint wall time for four fine-tunes **and 27 CPU baseline fits**; not a standalone Seattle training timer |
| Main-model error | 2026 water MAE at 1/6/24 h: Chronos-2 1.881 / 2.866 / 4.496 cm; LightGBM 2.040 / 3.965 / 4.746 cm. Small average error does not establish warning reliability |
| Warning threshold | Current NOS minor threshold applied retrospectively: 2.078 m MSL; moderate 2.343, major 2.748. Forecast plus a fixed development-error margin must reach the threshold at the exact target hour |
| Historical replay | Separate checkpoint: train 2016–2019, select 2020, calibrate margin 2021, replay 2022–2024. Nine covered minor episodes. At 6 h, upper-margin Chronos-2 advance-warns 5/9 with 10 false-positive target pairs and 30 warning-hours; LightGBM 8/9 with 19 and 45. At 24 h, medians 0/9 each; upper policies Chronos-2 2/9, LightGBM 3/9. No NOS-major episodes evaluated |
| Record-hour example | 27 December 2022, 17:00 UTC: observed hourly 2.570 m MSL. Six-hour forecasts for that exact target: Chronos-2 median 2.472 m, LightGBM 2.533 m, native Chronos-2 q0.9 2.597 m. At 24 h medians are 2.001 / 2.063 m. These are hourly values, not the six-minute record |

The scene owner reports using the historical replay, with a **HISTORICAL REPLAY** footer. Do not attach the main model's nine-year training caption to that checkpoint. Use the actual saved forecast origin/target, not the record-hour example by default. A native q0.9 band and the calibrated policy margin are different quantities; label the one shown. Joining saved anchors for drawing does not create extra model predictions

The main 2026 curves are in `hazard_ml/timeseries_scale/results/curves.json`; historical event curves and policy margins are in `hazard_ml/extreme_water/historical_results/` and its review data. Never combine them as one run. These are retrospective forecasts on quality-controlled data; `/ml.html` reads saved results. No live deployment, measured evacuation, avoided damage or guaranteed six full hours of preparation follows

## Felix's feedback on v3, verbatim

The fixes Felix asked for:

- Different shots use different houses and trees; bring every city shot back into the same real model
- The transit/evacuation shot is unreadable; show people boarding the real elevated train
- The opening hides the forecast logic; show measurements, a threshold crossing and a warning
- Keep the children, but put their walk in the real Rain Grove with more park and greenery
- Use detailed close views at eye level, rather than mostly overhead shots

His suggested “ten years” caption needs the correction in the verified opening facts above: main model 2016–2024; historical warning replay 2016–2019

From the master-session record, 6 December about 03:00 PT. Dictation and typos kept. Copied here because `runs/sync/film-v3-feedback-felix.md` is ignored by git

"Okay, lassen wir bei dem Video nächste Version machen. Hier schon mal ein bisschen Feedback. Du solltest das echte 3D-Modell verwenden. Es gibt eine neue Version gepusht, das sind die Bäume zum Beispiel anders, dann ist es auch einheitlich und wir haben nicht verschiedene Häuser und verschiedene Bäume in den unterschiedlichen Shots. Genau. Auch diesen Shot mit Fast Transit, Leute gehen aus der Stadt raus, das checkt man halt gar nicht. Also ich würde sagen, da bräuchte man Personen, die bei dieser Kinderszene. Die Kinderszene ist eigentlich nice, die in die Bahn einsteigen. Bei der Kinderszene vielleicht noch ein bisschen mehr Grün, noch ein bisschen mehr Park. Die können ja durch einen echten Ort in unserer Map laufen. Zum Beispiel so einem Landmarkt, das wir generiert haben. Genau. die alleerste sezen sollte auch bessere sein. dieser vorcast sollte besser sein also besser dargestellt. wir lassen da ja ivele sachen reinfliesen also viele wetter daten - vllt könen wir uach zeigen, dass es auf daten von 10 jahren trianere wurdne un dann eine entscheidung macht. Genau, und in der ersten Szene würde ich eben darstellen, wie unser Modell den Input registriert und das soll einfach visuell und sehr cinematisch dargestellt werden und nicht durch diese Visualisierung der Stadt, sondern da können wir irgendwie die Messwerte zeigen und dann ein Warnsymbol, weil wir das Forecastens über einen Threshold geht und dann wird irgendwie die Stadt gewarnt oder so. Auf jeden Fall anders als gerade."

"Okay, über Reviews kann man Rain Groove auch ansteuern, da können die Kinder ja durchlaufen. Genau, und dann machen wir in dieser Umgebung einfach sehr hohe Auflösungen. Genau, diese, wir könnten auch die Bäume, die du runtergeladen hast, da reinnehmen. Ich finde die eigentlich sogar ganz nice. Passt vielleicht nicht perfekt zum Stil und könnten ein bisschen mehr Blätter oder Nadeln haben oder so. Aber genau, dass wir recht hohe Auflösungen dann in der lokalen Laufszene haben und dann einfach auch mehrere Szenen, wo auch noch näher gefilmt wird und nicht nur Szenen von oben auf die Stadt."

## From the team discussion Felix pasted (spoken, several people; context, not instructions)

- "ich glaube generell das Problem von diesem Video ist, dass vieles einfach nicht in unserem echten Modell stattfindet und deswegen auch verschiedene Stile haben. Guck mal, hier sind die Bäume ganz anders bei dem Landslide, das ist halt richtig scheiße. Und am besten machen wir, da wo die Kinder laufen, machen wir einfach durch den Park. Du hattest ja auch dieses eine Landmarkt mit diesen Art Pilzen. Im Park ... Der heißt Rain Groove."
- Opening idea: helicopter-style flight over the city with a large title "Seattle, Washington", "so typisch Netflix-Dokumentation", four to five seconds, little sound; a rising beach-to-skyline camera move like a game trailer was named as reference. Felix: "Ich hatte witzigerweise genau die gleiche Idee mit Seattle, so richtig groß als Schrift."
- Tone: open positive, hazards after, then "hey wir preventen das".
- "Also ich finde es schon wichtig, dass unsere Stadt auch in dem Video gezeigt wird."
- The team is separately looking at an AI video tool (Higgsfield) to restyle Blender shots, and at stock or archive footage of past Seattle disasters. Not decided, costs money, a teammate is looking into it. Not your task; do not buy or sign up for anything.

## Earlier versions — history only

#i130 / v2 followed night warning → calm morning → response and evacuation → storm → water → landslide → warm aftermath → other cities. It was a silent local 60-second rough cut, with 3 s organiser intro and 5 s outro. The 23:37 team transcript proposed night alarm first, trains, design monuments and final footage based on the refined model. Early “connected response” imagery was a concept, not a tested forecast-to-agent link

#i131 / v3 kept that order and clock. It replaced 08–13 s with a peaceful sunrise follow shot behind two backpacked, stylised Kenney figures in an illustrative local park. Storm/water/aftermath used the real pond-chain wetland at cell `r206c157`, model (1812.398, −6474.187); the slide used the actual West Seattle bluff at `r206c103`, (−1837.549, −6505.075), sampled terrain and a solid earth volume. Failure depth, debris and tree motion were authored. The old #i111 river sequence used the 100-year map with assumed arrival time, not the newer physical flood solver

Its citywide landslide caption was 149,575 → 6,052 for the then-current plan; this is historical and must not be copied onto the revised plan. An empty filmed patch never proved all slopes empty. v1/v2/v3, export hashes, crop details, licences and reproduction remain in the [film render guide](../film/README.md). They are local drafts, not a submission

## Outside-tool findings from the night — as read, not tested

Checked by web search on **6 December 2026**. The rows below describe vendor documentation, not a validated film workflow or an endorsement

| Finding | Source and limit |
|---|---|
| Higgsfield offers image generation/editing and video models, including Seedance 2.5 image-to-video | [Official Seedance overview](https://open.higgsfield.ai/models/bytedance/seedance-2.5/image-to-video) and [integration guide](https://higgsfield.ai/enterprise-help-center/platform/integrations). Availability depends on the connection and permissions; listing a model does not prove access |
| Its official Blender add-on describes generated 3D results entering Blender as editable scene objects, rather than only flat images; Meshy 5 is among its listed generators | [Official Blender add-on guide](https://higgsfield.ai/blog/higgsfield-blender-plugin). Editable geometry, rigging, materials and suitability for our city have not been tested here. 3D export formats and which base plan covers the add-on remain unverified |
| The documented MCP server is `https://mcp.higgsfield.ai/mcp` | [Official integration guide](https://higgsfield.ai/enterprise-help-center/platform/integrations). A connected server is not proof that every advertised tool or model is available |
| Prices Felix saw: Starter **US$19**, Plus **US$59**, Ultra **US$99 per month** | As read by Felix on the [pricing page](https://higgsfield.ai/pricing), not independently verified as current checkout prices. Billing period conditions, taxes, included usage and add-on entitlement are not established by those three prices |

**Handoff status, then later update.** The initial master-session handoff reported Higgsfield MCP connected in Felix's Codex, **Codex: Higgsfield** listing its tools, and a first Seedance 2.5 test of the children scene awaiting Felix's go. This records that queue snapshot, not a current outstanding approval

A later 03:48 PT owner receipt reports a completed children-scene draft. The local file `runs/higgsfield/20261206T034610-0800-kids-seedance/kids-seedance-4s-480p.mp4` was checked here with ffprobe: 854×480, 24 fps, about 4 seconds. It starts from v3's illustrative park, not canonical Rain Grove. The owner reports changed framing and smaller-looking children, so geometry/first-frame fidelity and final-film suitability remain unproven. This narrow video test does not validate image editing, the Blender add-on, Meshy props or the advertised catalogue as a whole

## Open, outside this plan

Adopting AI restyling (including Higgsfield), stock/archive alternatives or outside-tool 3D props in the film remains undecided. Any required purchase belongs to a human; no purchase, signup or dependency is part of this plan. A separate exploratory draft does not change the own-model plan or approve assembly. Finish and review the scene clips separately; wait for Felix before assembling

[Film plan](film-storyline-seattle.md)

## Earlier v4 rough trailer / Geoffrey Round 4 (#i131)

This records the earlier 01:55 PT brief and completed local draft, not the new #i178 scene plan above. Its assembly finished before that plan was encountered during the source rebase. It does not assemble or approve the separately owned replacement clips. No further assembly follows without Felix's go

Felix's dictated ownership correction, conveyed by the master on 6 December at about 01:55 PT, leaves the film with **Codex: film rough cut v2**. The three marked-frame replacements were finished and reported as v3 first (`78e84fc3`), preserving the kids shot for review. v4 now uses Geoffrey R4-3 as product-agent advice, not the judges' rubric or a promised score; [full adopted/omitted advice and source boundaries](../film/README.md#transformation-trailer--v4-i131)

That draft kept the night-first base order. The central change is a twelve-second transformation reveal, with actual today/proposal geometry: unnumbered lights represent a source-checked illustrative allocation from emptied wetland cells to nearby receiving cells, then the old ground becomes the proposal's ponds and green space. This is a long-term plan reveal, not an overnight relocation after the alert. The response and emergency evacuation become one five-second cameo. The sunny children and warm aftermath carry the emotional stakes

The "500-Metre Utopia" visual idea is used, but the unqualified title is left out. The revised adopted solver's 0.570286 km mean counts within-district moves as zero inside roughly 2 km solver districts. The pictured source/receiving pairs are illustrative, roughly 0.95–1.35 km apart, and are not exported household ODs or verified walking routes. The screen says **Nearby, within Seattle**. Autocity and U-Net detail receive no screen time; detailed solar/microgrid claims stay in the presentation. There is no everything-is-solved claim

| Time | Picture / purpose | Render or retained source | Evidence boundary |
|---|---|---|---|
| 00–03 | Original organiser intro | Demoreel | Supplied identity |
| 03–06 | Night warning | Trimmed v3 source | Historical 6 h forecast / alert illustrated |
| 06–11 | Two children, sunrise, rear follow | Corrected v3 sequence | Stylised CC0 characters, illustrative local park |
| 11–16 | Forecast/response then evacuation lights | Two seconds connected, three seconds evacuation | Real forecast plot and siting references; response/routes illustrated |
| 16–28 | Residents move nearby; old district turns blue-green; proposed homes remain on higher ground | New matched actual-city before/after shot | Current source-cell marginals, capacity-conserving illustrative allocation; actual restored uses |
| 28–31 | Storm approaches | Fresh current-plan wetland | Weather illustration |
| 31–35 | Water enters the low valley beside the higher receiving hillside | New 3D playback of the toolkit RP500 height mesh | Arrival illustrated, no hydrograph or physical clock; retained buildings still flood |
| 35–41 | Slope failure and debris, historical ghost | v3 real-terrain slide, 64 frames resampled to 48; all 600 local elevation samples unchanged | Landslide illustration throughout; **149,575 → 0 mapped residential exposure**; no zero-risk or casualty claim |
| 41–46 | Five mapped-zone cues switch on over Seattle's population lights | New graphic from the exported plan's actual boundaries/cells | Separate source-zone tests; reconstructed outlines; no compound or all-hazard physics solver |
| 46–50 | Brief higher-ground view, then return to the children; closing line | One second of fresh hillside, three seconds of the park cast | **The Earth gets room. Seattle stays home.** / illustrative proposal bookend, not documentary recovery footage |
| 50–55 | Other city shapes | Existing benchmark constellation | 20-city common input/exposure benchmark, not 20 validated redesign outcomes |
| 55–60 | Original organiser outro | Demoreel | Supplied identity |

The revised #i176 plan landed during the first v4 review, so the delivered pass refreshes the city geometry, transformation, storm, water, mapped-zone cue and aftermath. Its plan-independent toolkit RP500 surface replaces the old #i111 wave; the planned #i139 hydraulic field still referred to the earlier plan and is not used as a current-plan result. The warning and river map remain distinct. "Worst cases on" becomes five separately mapped source-zone cues, not a compound solver. Zero after-residents in the five mapped zones does not erase unknown liquefaction coverage, citywide shaking, exposed buildings/functions or physical risk. The film remains silent and local. EDL, build scripts, source hashes, assets, review and final-quality planning are in [film/README.md](../film/README.md)

[Film storyline and shot list](film-storyline-seattle.md)
