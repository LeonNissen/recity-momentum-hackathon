# Requirements audit — what a judge can actually credit

6 December 2026, #i187 · Codex: requirements audit · source snapshot `6610d0e7`, packaging follow-up checked at `6895eb0a`

The residential exposure case is strong. The weak link is turning that case into a judge-accessible, coherent utopia: the revised plan still needs its server save, the final film is unlinked, and the three-minute route demonstrates exposure much better than the four Smart systems. Prioritise delivering and showing the existing work before adding another model

## Prompt, decisions and evidence boundary

Felix asked for a detailed, adversarial comparison of what organisers imagined with what we actually present, especially functional solver/forecasting evidence. Hacking ends at 13:00 PT; the pitch is three minutes plus two minutes of questions. Nobody answers questions before approximately 09:00–10:00 PT

**Audit decisions, not product decisions:** use the written brief and explicit organiser answers as authority; use Geoffrey's interviews only to generate attacks. Keep Seattle and its adopted plan unchanged. Reuse existing tickets and owners; recommend presentation changes without changing their film, model, response or agent code. No external submission, hosting, message, paid job, city export or dev server was started

Sources read: [challenge and organiser answers](../challenge-brief.md), [verbatim website](../raw/pangeai-challenge-site.md), [6 December source comparison](scoring-requirements-check.md), [all Geoffrey rounds](geoffrey-interview.md), [README](../../README.md), [pitch](../pitch-draft.md), [current film plan](../film-storyline-seattle.md), [decisions](../decisions.md), roadmap and all three files in [results](../../results/)

Evidence strength: the baseline has toolkit receipts; after-counts are our calculations on exported toolkit grids; their receipts record sources and methods. A local receipt check is neither a fresh toolkit query nor an organiser rescore. This audit did not independently watch the twin/film or repeat the browser rehearsal; browser observations below are attributed to their tracked owners

## Eligibility before points

| Gate | Requirement and evidence | Verdict now |
|---|---|---|
| City size and hazards | `check_city` receipt `91365d9e4bb2bf67`: 709,946.106 residents, hazard check 4, minimum 2, `passes: true`; [logged response](../../data/calls/20261206T045022Z-check_city-3daacd.json) | Input lock met; coastal flood need not independently reach the entry threshold to remain a scored comparison |
| Everyone stays inside Seattle | Current local shapes: 709,946.186 residents versus planning baseline 709,946.106; 21,224 distinct city-grid cells, all nonnegative; local shape checks below | Conserved within declared rounding tolerances locally; revised server representation remains open under #i184 |
| Worst case | RP500 river; RP1000 storm tide plus 2100 sea level; projected high-emissions heat; mapped shaking/liquefaction and landslide; wildfire shown separately. [Exposure rows](../../results/exposure.csv), [brief](../challenge-brief.md#the-worst-cases) | Source-zone comparison exists; a 100-year film wave cannot stand in for RP500, and a physical-model arrival is a separate test |
| Judge can obtain evidence | `gh repo view` returned `PRIVATE` during this audit; README has localhost links and no final film link | Judge access unverified, not proven absent. Felix must establish access; public hosting is a useful option, not a written mandatory requirement |
| Twin opens and plays worst cases | Brief explicitly makes this a judging gate. [Static packaging](../../twin/README.md#hosting), [tracked browser receipt](../twin-static-browser.json), [current timed-path report](../pitch-draft.md) exist | Earlier browser evidence is useful; final package has verified numerical drift (#i191), and URL/access/live-machine rehearsal remain separate release checks |

## Criterion-by-criterion judgement

**All score ranges here are planning estimates — hypothesis, not yet verified**, conditional on access, a working twin and no lock break. They are this audit's judgement, not Geoffrey's or an organiser prediction. The organisers publish category totals, not a formula for partial credit. Their actual scoring or a failed release gate would falsify these estimates; do not add overlapping risk ceilings below into a predicted deduction

| Criterion | Organisers' own words | What we can show and evidence file | Estimate and reason | Remaining gap |
|---|---|---|---|---|
| Hazard-proof /30 | “Fewer people and buildings in harm's way than today's city in each worst case, hazard by hazard. We re-run it with our tools.” | Five positive baseline rows fall for residents, footprint and weighted buildings. All five resident after-rows are 0; [exposure.csv](../../results/exposure.csv), [numbers and receipts](../../results/numbers.json), [whole-city shapes](../../data/shapes/seattle-compact_sponge.geojson), [building method](exposure-counter.md) | **24–28**: unusually complete per-hazard accounting and conservation; residual physical assets and server reconciliation prevent assuming full marks | The current `shapes.ref` is null. Retained buildings still stand in zones; a proportional removal rule is not a surveyed demolition plan or proof that reconstructed 3D footprints match the score |
| Smart /15 | “Each system (power, transport, shade, shelters) cites the numbers that place it. We re-check five.” | Power/cooling/solar sizing, 22 stops, 86 shelter sites and green/shade proxies. [Rationale](../../data/design/seattle/compact_sponge.json), [sites](../../data/siting/seattle.json), [capacity](../../data/siting/seattle-smart-capacity.json), [energy](../../data/energy/seattle.json) | **9–12**: all four systems have methods and numbers; capacity, route/service and local-shade proof are materially weaker than the exposure work | Citywide totals are easier to find than a clicked project's placement rationale. The timed path's scoreboard contains hazards and moves, not these four systems. The explorer Power panel has an open scenario-label defect (#i106) |
| Sustainable /15 | “Clean power sited on the solar and wind atlases, and land kept green or carbon-rich against today (land cover, biomass, soil carbon).” | Built-up-only receiving ground, zero modelled current biomass loss, mapped planting, a sourced soil-stock proxy and wind rejection. [Land account](../../data/landcarbon/seattle.json), [energy](../../data/energy/seattle.json), [carbon screening](seattle-life-cycle-carbon.md) | **10–13**: the earlier grassland/biomass loss is fixed and all named evidence types are addressed; assumptions and construction debt limit a whole-city sustainability claim | Rooftop potential is not installed power; current-model canopy retention is a 100 m rule. Future planting is assumed growth. The carbon estimate covers receiving blocks/demolition, not every illustrated replacement tower |
| Flair /40 | “Creativity, looks, the flythrough, and the utopia features added beyond the minimum, each passing the same checks.” | Same-camera Today/Proposed, resident-group lights, Rain Grove, heritage, water/landslide/fire/quake studies and a three-act route. [Pitch](../pitch-draft.md), [viewer](../../twin/README.md#seattle-2080), [film handover](../../film/README.md) | **22–30** now: a distinctive transformation and substantial implementation; final film/access and visible project justification remain incomplete. Visual quality was not independently rated in this audit | A judge may see an engineering exposure report plus an attractive conceptual city, rather than a believable place to live. Existing clips and script are not an accepted, reachable final film |
| Own model +10 | “Train a model that spots what already stands in a hazard zone from satellite images alone: buildings, building sites, parks, liveable areas.” | 65 published Seattle U-Net finds: 39 built, 26 green; model/training/selection history, imagery and hazard receipts. [Finds](../../bonus_model/results/seattle/finds.json), [model card](../../bonus_model/MODEL_CARD.md), [review kit](../bonus-review/README.md) | **5–8**: a trained image-only model with inspectable target-city results; narrower semantics and no returned human review make 10/10 unjustified | Built-up blocks are not individual buildings; green is not necessarily park; building-site detection fails and liveability is absent. The separate fMoW classifier has no Seattle finds and earns no demonstrated target-city credit |

### Hazard proof the judge should see

Rounded weighted building counts from `results/exposure.csv`; counts overlap across hazards and must not be summed as unique buildings

| Worst-case zone | Residents today → plan | Buildings today → plan | What the result proves |
|---|---:|---:|---|
| RP500 river | 11,079 → 0 | 8,357 → 3,279 | Lower scored exposure, retained structures remain |
| Coastal flood | 2,872 → 0 | 2,022 → 1,108 | Same; separate lake/lock physics can disagree |
| Landslide | 149,575 → 0 | 70,241 → 2,638 | Susceptibility-zone clearance, not runout-proof engineering |
| Liquefaction | 81,020 → 0 | 30,330 → 3,250 | Avoids mapped zone; whole-city shaking continues |
| Wildfire | 15,836 → 0 | 9,104 → 654 | Avoids fixed scored fire zone; forest planting does not erase it |

Heat is contextual at its source resolution and zero above the selected threshold; shaking covers the city and is judged through liquefaction under the organiser clarification. Keep both visible as context instead of claiming they disappeared. `check_city` also reports liquefaction unmodelled for 3.2% of baseline residents: unknown coverage is not evidence of safety

### Five easy Smart checks, with an honest interpretation

These are illustrative inspection choices, not a replacement for the organisers' random sample. Each is in `results/numbers.json` with the exact receipt below; site files additionally retain underlying toolkit `call_ids`

| System | Inspect this current quantity | Receipt / source | What to explain on screen |
|---|---|---|---|
| Power | 2,218.6 MWp dry-roof potential | `seattle.why.compact_sponge.dry_rooftop_mwp.plan` | Solar-atlas sizing and roofs outside both flood zones; separate today's-roof potential |
| Power/grid | 5,858.6 MWh battery | `seattle.why.compact_sponge.battery_mwh.plan` | Assumed 72-hour cooling support, not all city loads or established islanding |
| Transport | 71,461 movers near new-home boarding points | `seattle.smart_capacity.compact_sponge.transport.new_home_near_existing_plus_sited` | 500 m straight-line cell-centre reach, not a walkable route, frequency or train capacity |
| Shade | 112.4 ha reserved for trees | `seattle.why.compact_sponge.trees_ha.plan` | A mapped design allocation; green access and reserved trees do not measure street thermal comfort |
| Shelters | 86 sites; 36,572 estimated places | `seattle.siting.compact_sponge.shelters.count`; `seattle.smart_capacity.compact_sponge.shelters.capacity_all_sites` | Site hazard shares and floor-space assumptions; two sites have zero source-building capacity, and #i160 leaves rebuilt sites unresolved |

Do not call the empty residual-zone cohort “100% served”: current capacity-per-zone-resident ratios are null. Shelter need during shaking, outages or physical floods does not vanish with zero scored residential exposure

## The mismatches that could change a judge's impression

| What they appear to expect | What we actually present | Smallest honest repair |
|---|---|---|
| A plan they can re-run from saved shapes and toolkit calls | A local LP and excellent grid ledgers, but the current plan has no current saved ref | Finish #i184 with exact uploaded geometry/attributes and read-back deltas. Local optimisation is allowed: the brief explicitly accepts own data with source and step. The mismatch is hand-off, not the use of a solver |
| “Every project opens to its numbers” | The 2080 cell click exposes population, scoring footprint and illustrative geometry; Ring City exposes summary reach. Landmark descriptions can be qualitative; the full proof is spread across README, explorer and files | Add or demonstrate one project card per Smart system linking place → placement rule → value/unit → receipt → assumption. #i193 proposes this without changing the city |
| A utopia people want to inhabit, worth 40 Flair points | A technically serious hazard/move comparison; daily life, services, architecture and resilient operation are mostly outside the timed route | Recommend one same-place human-scale transformation with a visible home, park, station and refuge. Use #i162 and existing model assets; label illustrative residents. Do not request another city export |
| “Show what still stands” after every worst case | Fixed-zone exposure, physical-model animations and conceptual architecture are different representations | Show resident **and building** rows; identify source maps versus own scenario; disclose retained facilities. Exposure reduction is the demonstrated result, not city survival |
| Systems that function after the city moves | Siting and coverage studies, with some today's-network/today's-building assumptions | Demonstrate the measured part and name the operational gap. [Functional audit](seattle-functional-exposure.md) leaves existing-site functions exposed; destinations, service capacity and continuity are unassigned |
| One twin recorded in the movie | Owner clips mix old-plan look studies, current-plan assets and conceptual actions; the final assembly is held | Florian reconciles model/plan/exposure hashes and rejects older-plan clips as current evidence. Branding and actual twin interaction remain part of final packaging |
| Advance warning justifies response preparation | Chronos forecasting, thresholds and response tools exist, but the Seattle forecast is not wired to Leon's operational chain | Say retrospective decision support; show an issue time, target, threshold, event hit/miss and false alerts. A warning followed by boarding is an illustration, not a demonstrated automatic evacuation |
| Our own model spots the named functions in Seattle | U-Net detects coarse built/green blocks; functional fMoW classifier is a separate experiment | Present the 65-case pool as the scored bonus and explicitly separate the second model; no cross-model accuracy transfer |
| A three-minute fly-through plus answers | The existing authored route is 174 s; its owner's measured uninterrupted playback is 175.80 s. Adding a 60 s film would exceed three minutes | At rehearsal choose a shortened live route plus film, or the full live route and separate film hand-in. Recommend a time budget to Felix; this audit adopts neither format |

### Functional explanation to preserve in the pitch

The solver is the strongest technical bridge to the brief: exported hazard/population grids → constrained redistribution inside the boundary → fixed population, receiving capacity and no-rise checks → per-hazard results → saved shapes. Show one rejected receiving cell and one allowed cell, plus why the constraint differs. Explain that footprint, floors and inhabitants are separate quantities. The [relocation proof](seattle-relocation-proof.md) already contains the OD ledger and receiving-land budget

The “507 m” mean is a solver district-distance statistic: **69.7% of movers remain in one solver district and count as zero distance**. Its median is zero, 90th percentile 1.904 km and maximum 3.457 km, including fractional flows. Never introduce a universal 500 m promise or equate the animated light arcs with these LP distances

For forecasting, [the historical warning experiment](../../hazard_ml/extreme_water/README.md) is stronger functional evidence than the mean-error chart alone. At a nominal six-hour horizon, calibrated upper policies advance-warn 5/9 minor episodes for Chronos-2 and 8/9 for weather-LightGBM, with 10 versus 19 false-positive target pairs and 30 versus 45 warning-hours. These are historical 2022–2024 replay results, not a general reliability rate; no NOS-major episodes were evaluated. The main 2026 fit and the historical checkpoint have different training windows. #i183 is an ongoing development-only follow-up and must not silently replace frozen evidence

There is no direct scoring category for time-series model sophistication. Its value is the credible Smart/Flair story it supports. Keep the scored satellite bonus separate; do not let forecasting detail displace the proof of all four required systems

## Hand-in checklist against the actual deliverables

| Deliverable | Exists now | Missing / final acceptance | Owner and timing |
|---|---|---|---|
| Code and README route | Solver, tools, viewer, agents and models committed; README points to their files | Confirm judge access to the submitted revision; keep scored Seattle distinguishable from Autocity | Agent prepares; Felix owns visibility/access and submits |
| Data and boundary | Tracked toolkit exports, `find_place` boundary receipt/ref `c5eb1ec14f218590`, `results/`, call log and own-method receipts | Final current-artifact audit, not an old passing log; prove downloadable final package contains required data | Agent, #i191; final release after owners finish |
| Whole plan saved | Current local 21,224-feature GeoJSON with residents and footprint on each shape; old 94-call upload/read-back history recovered | New current ref, exact saved representation and current read-back; old `100a3899a9ca918e` remains historical | Existing claimed #i184, toolkit-enabled owner; do not duplicate |
| Team and PangeAI organisation | Names appear in historical scaffolds/transcripts, not confirmed final README identity | Exact registered team name and the organisation that owns saved calls | **Felix**, 09:00–10:00; agent can insert his supplied values |
| Digital twin | Fly-through, before/after, cell inspection, worst-case maps/scenario controls; static packaging/checker exists | Rebuild final portable package after current UI/model changes, cold-load it, inspect projects, verify final hazard state and access | Agent #i191 with owners; any publication needs Felix's go |
| One-minute film | Scripts, branded scaffolds, old local rough cuts and tracked Higgsfield clips/handover assets | Accepted 60 s current-city film, organiser intro/logo/outro, captions and music, zipped MP4 committed or YouTube link in README; #i4. Existing clips are not this deliverable | **Florian**, film/Higgsfield owner; no agent assembly until hold is lifted. Felix supplies identity and authorises external upload if chosen |
| Three-minute live pitch | Three-act script, source-backed scoreboard, camera path and owner-reported timing | Human spoken rehearsal, film/live time budget, four-system proof and two-minute question practice | Existing #i5/#i162, #i188 preparation; Felix/teammates rehearse after waking |
| Bonus | Trained U-Net, model card, 65-case pool, imagery/zone review UI and offline review kit | Optional independent human random-ten review; declared pool/selection and no perfect-score claim | Outside person reviews; Felix arranges it, #i194 records the genuine return |
| Registration/submission | Portal documented as `https://internal.momentum.tum-ai.com/` | Registered roster ≤3, track, repo link and completed submit before 13:00 PT; four contributor names in docs do not establish the portal roster | **Felix alone** for confirmation and submit; agent does not sign in, change visibility or submit |

The brief says use demoreel. Organiser permission for video flair explicitly retained PangeAI logo/intro, but the preceding question is missing; it is not evidence that every format/recording/music requirement was waived. Reuse the existing branded demoreel path; record any exception only after Felix gets an explicit answer

Concurrent follow-up at `3917ef91`: #i192 separately assigns **Codex: film rough cut v2** an experimental version B from delivered clips. This is a preparation exception to the earlier assembly hold for that owner, not evidence of a final accepted or handed-in film. Florian's film/Higgsfield work remains his; this audit starts no assembly

## Ten risks ordered by points at stake

Order uses the largest relevant published category ceiling, then delivery dependency; ceilings overlap and are not predicted losses. “Tonight” means preparation inside existing authorisation, not human approval, publication or takeover of teammate-owned work

| # | Risk and points at stake | Smallest fix before 13:00 | Can an agent do it tonight? / owner |
|---:|---|---|---|
| 1 | **Judges cannot obtain repo/evidence** — all 100 +10; private repo, access unverified | Prepare exact repo/revision/entry links; Felix confirms judge access or changes visibility and submits | Prepare yes, release no; Felix #i195 and checklist in this report |
| 2 | **Final twin/package does not open or play worst cases** — judging gate, all 100 +10 | Rebuild existing static edition after owners' changes; cold-load exact package, click projects, play path and retain worst-case state | Yes, #i191; reuse assets, no city export. Hosting/visibility needs Felix |
| 3 | **Mixed-plan or mixed-model claims invalidate proof** — category-zero rule; up to 40 in a category | One final cross-check of README, scoreboard, film captions, plan/model hashes and scenario labels; quarantine old-plan/100-year clips from current proof | Yes, #i191; owners fix their media. Current local numbers already pass receipt/shape checks |
| 4 | **Required final film is not handed in** — up to 40 Flair plus completeness | Select accepted current-city shots, preserve branding, verify 60 s/1080p/captions/music, commit ZIP or approved YouTube link | Florian's task #i4; agent can check package/docs, cannot lift assembly hold |
| 5 | **Utopia and functional innovation are invisible in three minutes** — up to 40 Flair | Rehearse one memorable same-place transformation, one household and a short solver→forecast explanation; cut duplicate wide shots/technical detail | Script preparation yes, existing #i188/#i162; #i5 human rehearsal. Film + full 174 s route cannot both fit |
| 6 | **Revised scored plan is not the server plan** — up to 30 Hazard-proof and conservation confidence | Finish chained save, current read-back and README ref; compare geometry/attributes and disclose deltas | Already claimed #i184; no duplicate save. Exact team/org comes from Felix |
| 7 | **“Zero residents” becomes “the city survives”** — up to 30 Hazard-proof, also credibility/Flair | Keep building rows and a visible existing-facility caveat; show source-zone comparison beside own physical model. Defer unproved operability claims | Docs fixed here; #i163 design basis, #i71 services and Florian visible labels remain their owners' work |
| 8 | **Four Smart systems are totals, not auditable placements** — 15 Smart | Show four project cards with local value, rule, receipt and limit; use the five checks above. Correct today/plan Power label and expose unresolved capacity | Yes, #i193 plus existing #i106; #i160 shelter modelling needs Felix. No new city design required |
| 9 | **Green/solar imagery overstates sustainability** — 15 Sustainable | Show current biomass balance, atlas siting/wind rejection and scoped construction-carbon cost; label planting/soil assumptions and solar potential | Doc route fixed here; #i193 can expose it. Do not claim all rendered replacements are in the carbon budget |
| 10 | **Bonus draw does not match four promised functions or review pool** — +10 | Freeze the 65-find publication set, show random-ten imagery/zone table and selection history; separate fMoW and human/AI review status | Pack already prepared; #i194 needs an actual independent human, with agent scoring afterward |

### Concrete package drift already verified

The existing local `runs/twin-static-after-revised-plan-reruns-judge.zip` contains `47,750.4 / 870,868.1` t C in both `assets/future-meay8ktb.js` and `data/cities.json`; current `results/numbers.json` has `46,198.4 / 869,316.1`. This audit independently read both ZIP entries and confirmed the mismatch. Reuse existing #i191 to refresh numerical packaging; the finding requires no new model export. An old successful browser receipt cannot establish freshness of the final hand-in

### How the Geoffrey rounds affect this audit

Round 1's fictional Kōchi cards showed the danger of missing building counts and unsupported marketing; the agent missed a planted numerical error and contradicted itself on defences. Round 2 identified whole-city shapes, clickability, four-system siting and nonresident buildings; many of those gaps are now fixed locally. Round 3's v1/v2 mean was 96/110 versus v3's 60.5/110, but facts, wording and scoring text changed together: that is **not** a causal measure of our progress. Round 4's requests for function, relocation, carbon and one coherent transformation are reflected in the current evidence/tickets

Do not repeat old interview gaps as current facts: old upload records are now recovered; current biomass loss is zero under the land rule; the scored pool is now 65, with four uncertain cases removed; the path now holds all five source zones and has measured sub-three-minute playback. Geoffrey read text, not our actual twin or film, and its scores are not an independent validation

## Verification and practical limits

Read-only checks on the audited tree:

- `uv run python tools/shapes.py --city seattle --style compact_sponge --check`: **29 passed, 0 failed**; 21,224 distinct shapes; population rounding reconciled; all five after-resident rows 0; shape footprint/exposure differences within the generator's declared tolerance
- `uv run python tools/calllog.py check --used results/numbers.json`: **938 records** (612 finished, 110 unfinished, 216 own), **4,489 numbers**, **191 files**, **147 used numbers checked, 0 errors**. Unfinished calls do not become finished evidence; this check traces values/hashes and does not re-run the method or query PangeAI
- `uv run python tools/lifecycle_carbon.py --check-current`: **4 current plan/reference hashes plus derived inputs match**; that verifies scope freshness, not a complete city carbon inventory
- `gh repo view --json nameWithOwner,isPrivate,visibility,url`: `Felix-95/momentum-resilient-city`, `PRIVATE`; judges' collaborator permissions were not inspected
- Code inspection of `twin/future/flythrough-pitch.js`, `twin/future/view.js` and `twin/src/main.js` verified the hazard/move scoreboard, cell/landmark detail and the Power panel's `energy.*` receipt scope. No independent browser interaction or visual-quality verdict is asserted
- Documentation validation: **43 local links**, **5 exact rubric quotes**, **6 named receipts**, five decreasing hazard rows, current unsaved-ref status, both current package-carbon target values, the 65-find review-pack population/input hash and all ten ranked risks checked; whitespace diff check clean

This is a docs-only audit, so the full code gate was not rerun. A final release owner must run the full gate and browser/media checks after implementation owners finish. The immediate recommendation is delivery and a timed, evidence-led story; a new forecast/model experiment cannot replace the saved plan, four-system proof or final film
