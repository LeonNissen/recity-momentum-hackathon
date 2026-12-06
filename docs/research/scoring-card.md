# Scoring card: truth audit and paste-ready v3

**Historical audit.** These verdicts apply to the earlier Seattle plan. The revised plan needs a fresh server sample. See [current exposure](../../results/exposure.csv) and the [archived inputs](../../data/history/41f6627a/).

Audit by **Codex: scoring card truth audit**, 6 December 2026. Initial fetched `origin/main`: `d9788b05`; final freshness check is recorded under Verification below. This is a claim audit, not a score. No PangeAI toolkit call, product-agent interview, product-code edit, model training, rendering or server launch was made

The input is the loop session's `runs/sync/geoffrey-round3-card-v2.md`, preserved in full at the end of this document. The other audits were leads: claims below were checked against current files, receipt values, code paths and git history. Tool/source agreement establishes what our model says, not accuracy against real hazards or the organisers' repaired geometries. `TRUE` means true **with the stated model/design scope**, never delivered infrastructure

Verdict units are the individually identified clauses below; multiple numbers in one table row share one verdict only when their meaning and source are the same. Repeated claims in the card are audited again at their second occurrence. `OMITTED` rows are additional material weaknesses rather than v2 sentences. This convention prevents counting arbitrary words as separate errors

## Sentence and clause audit of v2

### Scoring text and opening plan

| ID | V2 statement or numerical group | Verdict | Checked evidence and correction |
|---|---|---|---|
| R01 | “SCORING TEXT … verbatim” | OVERSTATED | The five descriptions match `docs/challenge-brief.md`, Scoring; the Rules paragraph condenses several sentences and organiser chat. Call the descriptions sourced and the rules condensed, not the entire block verbatim |
| R02 | 100 plus up to 10; Hazard-proof 30 and fewer people/buildings, hazard by hazard, organiser rerun | TRUE | `docs/challenge-brief.md`, Scoring, same weights and description |
| R03 | Smart 15, four systems, re-check five | TRUE | Same brief, Smart row |
| R04 | Sustainable 15, solar/wind and land cover/biomass/soil | TRUE | Same brief, Sustainable row |
| R05 | Flair 40, creativity/looks/flythrough/extra features passing checks | TRUE | Same brief, Flair row |
| R06 | Bonus +10, image-only discovery, four requested categories, ten by-eye checks | TRUE | Same brief, Bonus row; random draw and per-find explanation in `docs/raw/organiser-chat-1205.md`, 17:29 |
| R07 | Repo and links only; five random log numbers; made-up number zeroes category; own source/step; twin opens/worst cases; limits count | TRUE | Brief, Rules that decide the score. V2 omits some full wording, audited as omissions below |
| R08 | Hazard-by-hazard decrease/unchanged/rise; fixed zones; defences do not alter count; quake through liquefaction, city-wide heat neutral | TRUE | `docs/raw/organiser-chat-1205.md`, 15:36, 17:10, 17:55, 18:21; `docs/challenge-brief.md`, Organiser statements. Attribute-based redesigned population is a separate organiser rerun |
| P01 | “every number … in the repo with a receipt” | OVERSTATED | `results/numbers.json` resolves 137 used values with 0 errors in this audit, but final save and read-back IDs have no raw records in `data/calls`; dates, design dimensions and review status are not all toolkit receipts. A receipt is not validation of its premise |
| P02 | Seattle 709,946; boundary c5eb1ec14f218590; check_city 91365d9e4bb2bf67 | TRUE | `results/numbers.json.residents.value = 709946.1059659275`, `.boundary`; `data/calls/20261206T015539Z-find_place-17fcdb.json`, call 628e91e1a3a9bde0 |
| P03 | Compact sponge; 220,858 movers; 8-storey blocks; 921.6 ha | TRUE | `results/numbers.json`: moved 220858, floors 8, new_ground_ha 921.6; `data/styles/seattle.json`; these are scored solver quantities, not uniform actual heights in the rebuilt 3D scene |
| P04 | “next to today's town, mean move 0.46 km, 99.4% within 3 km” | OVERSTATED | Values match `results/numbers.json.mean_move_km/within_3km` (0.46, 0.9938); `tools/rehousing.py`, BLOCK_CELLS=20 and `_shorten_moves`, aggregates flows by roughly 2 km district and counts within-district moves zero. Not measured household distances |
| P05 | 1,549.7 ha returned: 1,336.0 park, 213.7 wetland | TRUE | `data/landcarbon/seattle.json.styles.compact_sponge.emptied`, and `results/numbers.json.sustainable`: freed built footprint 1549.7, park 1336.0, wetland 213.7 ha. Design allocation, not existing restored habitat |
| P06 | New homes outside all five zones | TRUE | `data/styles/seattle.json.shared.receive_outside`; `tools/designer.py.plan_settings`, `tools/rehousing.py` receiving mask. Local grid rule; no parcel-safety guarantee |
| P07 | “100 m from flood and wildfire zones” | OVERSTATED | `tools/rehousing.py.edge_margin` excludes one neighbour ring on the nominal 100 m geographic grid. East–west width differs; no surveyed metric setback |
| P08 | Buildings of eight historic districts stay; exposed residents move | TRUE | `data/heritage/seattle-districts.geojson` has eight districts; `tools/heritage.py`, `docs/design/seattle/heritage.md`: cells meeting the overlap rule retain buildings and prohibit new homes while residents follow rehousing. No completed structural retrofit |
| P09 | “Whole plan saved … ref 100a3899a9ca918e (21,990 cells … sum 709,946.2 = check_city), GeoJSON committed” | OVERSTATED | Local GeoJSON has 21,990 features, 709946.172 residents; check_city 709946.106, equality within tolerance. `tools/README.md` reports final server ref as 3,173 merged/single features, not 21,990 identical saved cells; actual upload chain absent. Local check is 29/29, not server equality |

### Hazard-proof

Each six-number hazard row below follows the card's order: residents today/after; built m² today/after; buildings today/after. Exact unrounded values are in `results/exposure.csv` and the side table; displayed rounding is reproduced by the results generator

| ID | V2 statement or numerical group | Verdict | Checked evidence and correction |
|---|---|---|---|
| H01 | “today = toolkit check_city” over the whole table | OVERSTATED | Only today's residents and built m² come from check_city. Both building columns have `ours: true` in `results/numbers.json.hazards`; `tools/exposure.py` and `tools/buildings_after.py` weight footprints by their grid cell's zone share |
| H02 | After = own 100 m grid count, residents × zone share; receipt keys in exposure.csv | TRUE | `tools/designer.py`, `results/exposure.csv` after_is and receipt columns. Buildings need their separate proportional-removal rule; no organiser-after certification |
| H03 | River 1-in-500: 11,079 / 3; 6,632,922 / 4,807,058; 8,357 / 3,281 | TRUE | `results/exposure.csv`, flood_river; raw 11079.263685/3.1; 6632921.537124/4807057.8; 8356.7/3280.8 |
| H04 | Coast 2100: 2,872 / 0; 1,944,458 / 1,472,256; 2,022 / 1,108 | TRUE | Same CSV, flood_coast; raw 2871.886705/0; 1944458.464703/1472256.5; 2021.6/1108.4. Generator's tie rounding displays 1,472,256 |
| H05 | Landslide: 149,575 / 6,052; 12,553,120 / 2,297,625; 70,241 / 5,494 | TRUE | Same CSV, landslide; raw 149575.220309/6052.2; 12553120.152831/2297624.6; 70240.7/5494.1 |
| H06 | Liquefaction: 81,020 / 654; 9,613,133 / 4,629,965; 30,330 / 3,514 | TRUE | Same CSV, liquefaction; raw 81020.401658/653.7; 9613132.885209/4629965.3; 30330/3514 |
| H07 | Wildfire: 15,836 / 19; 1,650,794 / 180,569; 9,104 / 665 | TRUE | Same CSV, wildfire; raw 15836.355390/18.8; 1650794.366360/180569.2; 9104.1/665.3 |
| H08 | Heat 28 km, 0 over threshold; shaking >=0.1 g, 709,946, neutral/scored through liquefaction | TRUE | `results/exposure.csv`, hot_days and quake_pga; `docs/challenge-brief.md`, worst cases/data limits/organiser clarification. Coarse grid absence is not absence of urban heat risk |
| H09 | “No row rises” | TRUE | All five scored rows fall in the local table; `results/numbers.json.largest_rise = 0`. Does not describe all separate physical or grid scenarios |
| H10 | Remaining exposed buildings “almost all” on cells without residents | OVERSTATED | River/coast ratios support it locally; landslide only 2236.2/5494.1. Liquefaction 3002.4/3514, wildfire 642.5/665.3. `results/exposure.csv.buildings_after_on_cells_without_residents` |
| H11 | River 3,252 of 3,281; coast 1,107 of 1,108 | TRUE | Same CSV: 3252/3280.8 and 1106.6/1108.4. Fractional weights displayed as integers |
| H12 | “port, industry, schools” and remove/convert/harden undecided, counted exposed | TRUE | `data/exposure/seattle--compact_sponge-buildings.md/json` and `tools/buildings_after.py` preserve buildings on no-resident cells. These uses are examples, not an occupancy survey; zero home residents does not mean zero workers or pupils |
| H13 | 20 new-home cells checked with read_sites, 0 in a zone | TRUE | `data/history/41f6627a/data/server-check/seattle-compact_sponge.json`, `docs/design/seattle/server-check.md`; 10 largest plus 10 random, three raw call records. Checks locations only; not all receiving cells or plan residents |
| H14 | One-cell buffer: 46,032 today, 12,216 plan, 0 new arrivals | TRUE | `results/numbers.json.stress`, `tools/stress.py.margin`; spatial sensitivity only, not stronger flood scenario |

### Smart

| ID | V2 statement or numerical group | Verdict | Checked evidence and correction |
|---|---|---|---|
| M01 | Dry plan roofs 2,288.2 MWp | TRUE | `results/numbers.json.power.rooftop_mwp_plan`, own roof/atlas sizing |
| M02 | “2,997.4 MWp on all today's roofs” | OVERSTATED | `.power.rooftop_mwp_today` explicitly has receipt `dry_rooftop_mwp.today`: dry roofs only. `docs/research/energy-sizing.md` gives all-roof 3461.7 MWp |
| M03 | Cooling peak 451.1 MW, sized from degree days | TRUE | `results/numbers.json.power.peak_cooling_mw`, `tools/energy.py` and `tools/energy_constants.json`: modelled cooling demand, not measured power load |
| M04 | Battery 5,387.7 MWh “for a 72-hour grid cut” | OVERSTATED | `tools/scorecard.py` calls cooling storage sizing; `tools/energy.py`, `tools/energy.py` storage sizing: cooling-only demand, not full-city essential/all-service continuity |
| M05 | 4 of 30 substations on a flood cell | TRUE | `results/numbers.json.power.substations_in_flood/substations` = 4/30; grid-cell intersection, not surveyed substation failure risk |
| M06 | Worst loss 95,939 dark; 7 microgrids / 520,882 residents / 0 dark | OVERSTATED | Values exist in `data/hazards/seattle/grid_design.json`, but coverage uses today's population and 0 applies to the original loss, critical load only. `results/numbers.json.power` adds plan 104265 and reselected-loss 32275 dark; `data/hazards/seattle/compare.json` discloses 37084 unassigned plan residents |
| M07 | 31.8% within 500 m of rail today/plan | TRUE | `results/numbers.json.transport.rail_today/rail_plan = 0.3177`; proximity to line, not a boarding point or service |
| M08 | 22 proposed stops; 141,688 plan / 97,434 today within 500 m; GeoJSON | TRUE | `data/siting/seattle.json.stops`, `data/siting/seattle-stops.geojson`; raw reach 141688.1/97433.7. Sited, not operating stops |
| M09 | 220,858 movers; 27,338 (12.4%) old / 68,492 (31.0%) new GTFS+sited within 500 m; hashes; straight line, not capacity | TRUE | `data/siting/seattle-smart-capacity.json.transport`: 220858.37733, 27337.50037, 68492.29041, shares .1237784/.3101186; `rail-inputs/manifest.json`; not tracked individuals or funded service |
| M10 | Green reach 96.8% / 93.7% at 300 m | TRUE | `results/numbers.json.shade.green_plan/green_today = .9679/.9371`; cell-centre green proximity, not direct shade/temperature measurement |
| M11 | 102.4 ha reserved for trees | TRUE | `results/numbers.json.trees_ha`, `data/landcarbon/seattle.json` reserve allocation, not existing planted biomass |
| M12 | Panels “save 18.41 GWh cooling a year” | OVERSTATED | `results/numbers.json.shade.panel_shade_gwh_plan`, `tools/scorecard.py:roof_shading`: assumed panel coverage/roof cooling model. Say estimated saving with assumed installation/performance |
| M13 | 86 safe shelter sites; 664,242 plan / 551,516 today within 800 m | TRUE | `data/siting/seattle.json.shelters`, shelters GeoJSON; grid-safe proposed site cells and straight-line reach, not established operational shelters |
| M14 | “6,703 residents still in a zone, 96.4% within 400 m of ground outside all zones” | OVERSTATED | `tools/protect.py.measure` takes maximum zone share over four ground zones and tests outside those same four; 6702.55018 rounds 6703. Not exact unique five-hazard population or all-zone refuge reach |
| M15 | Formula footprint × floors × 50% / 4.5 m², Sphere; total 36,572; 2 sites 0 | TRUE | `data/siting/seattle-smart-capacity.json.method/shelters/sites`; cites Sphere urban/cold allowance, but 50% usable and floor-height fallbacks are our assumptions; availability and suitability unverified |
| M16 | Nearby 20,218 places; 3.02 per residual resident | TRUE | Same JSON `.shelters.capacity_within_800m_of_zone/places_per_zone_resident`: 20218/3.0164638. Unique site capacity near any cohort cell, not assigned local adequacy |
| M17 | 6,119 reachable, 584 not; S01 load 32,781 vs 3,038; aggregate surplus not local | TRUE | `.shelters.zone_residents_with_nonzero_capacity_in_reach = 6118.730858`; 6702.55018 minus it rounds 584; S01 capacity3038, nearest-site load32781 in `data/siting/seattle.json` / `docs/research/siting.md` |
| M18 | Evacuation 1,974 cars; 95% in 62.6/49.0 min, 3/8 shelters | OVERSTATED | Values are in `data/hazards/seattle/evacuation.json` and results receipts, but this is today's river-flood district with assumed shelters, separate from the 86 proposed sites. `data/hazards/seattle/compare.json` has zero plan evacuees in this district, no new-city timed run |

### Sustainable

| ID | V2 statement or numerical group | Verdict | Checked evidence and correction |
|---|---|---|---|
| U01 | 921.6 ha build, 881.5 built-up, 38.7 grass/crop, 0 tree/water/wetland, WorldCover | TRUE | `data/landcarbon/seattle.json.styles.compact_sponge.new_homes`, `results/numbers.json.sustainable`. Remainder is bare; cell-share allocation, not parcel/tree survey |
| U02 | Tree cover 9,735.2 today/after, 0 cleared by rule | TRUE | Same JSON `.tree_cover`, `tools/landcarbon.py`: model rule at 100 m; retain that qualification |
| U03 | Biomass 823,118 → 821,010 t C, loss 2,107 upper bound on grass/crop | TRUE | `results/numbers.json.sustainable` raw today823117.691337, after821010.3, loss2107.4; rounded endpoints differ by2108 if subtracted. Compute loss from unrounded values |
| U04 | Planted/grows by 2050 separate row, +503.2 ha/+43,487 t C, committed mapped layer 11,617 cells with receipt | TRUE | `data/landcarbon/commitments/seattle-compact_sponge.json.planting` = 503.208198/43487.449049/11617/2050; GeoJSON, own receipt. True as design commitment and target only |
| U05 | 102.4 ha reserve +30% park canopy, none wetland, 86.4 t C/ha, no growth model/our assumption | TRUE | `data/landcarbon/seattle.json.canopy_share`, `tools/landcarbon_commitments.py`, `docs/research/land-carbon.md`. Application to parks, establishment, survival and growth date are assumptions; do not book it as present biomass |
| U06 | “Clean power: rooftop solar 4,331.8 GWh/yr = 46.7%” | OVERSTATED | `tools/energy.py` / `results/numbers.json.sustainable.clean_gwh/clean_share` use all today's roofs, including flood roofs. Potential, not plan output or installed generation |
| U07 | Wind median5.29 m/s at100 m;59.0 ha windy open;0 eligible;0 MW | TRUE | `results/numbers.json.sustainable.wind_*`, `tools/energy.py`, atlas source in energy docs; screening assumptions apply |
| U08 | Soil0–30cm proxy1,897,936→1,910,014 (+12,078), not toolkit | TRUE | `data/landcarbon/commitments/seattle-compact_sponge.json.soil`: raw1897936.293518/1910014.11455/+12077.821032 |
| U09 | UNCCD2023 stocks77.7/81.9/98.7/108.6 for built/park/tree/wetland | TRUE | `data/landcarbon/sources/soil-proxy-source.json`, versioned published-source mapping; global means transferred as our Seattle proxy, not measured local stocks |
| U10 | Newly sealed40.1ha, unsealed1,549.7ha; assumption/source/no attainment date | TRUE | Same supplement transitions: grass38.557181 + crop.121218 + bare1.374609 sealed; park1336.035357 + wetland213.711779 unsealed; no sequestration or causal sealing estimate |

### Flair, bonus and repeated limits

| ID | V2 statement or numerical group | Verdict | Checked evidence and correction |
|---|---|---|---|
| F01 | Local browser twin, make dev,300,581 buildings | TRUE | `Makefile` dev/twin-data, `twin/README.md` whole-city table, four Seattle toolkit building exports. Generated assets/build required; internet basemap; no hosted delivery implied |
| F02 | Every worst case on; Today/Plan; project-cell numbers/receipts | TRUE | `twin/src/catalogue.js`, `twin/src/main.js`, `tools/build_twin_data.py`. Grid project-cell inspection is implemented; not a certificate for each rendered building or landmark |
| F03 | “180 s camera path; a second Seattle2080 … blocks,parks,wetland” | OUTDATED | Existing path is real, but undersells/omits current #i114 whole-inhabited-city rebuild at659f976f and #i127 editable180/60s routes at3e5b1907/5ebe1c2f. New routes finish on500-year river; final film export/rehearsal not done |
| F04 | Own hazard simulations on real layers, labelled ours/outside counts, stated checks | TRUE | `data/hazards/seattle/compare.json`, each scenario JSON, `docs/research/seattle-simulations.md`; water balance/count alignment are numerical checks, not field validation |
| F05 | Response agent tide+surge→orders, unseen-storm hourly replay | TRUE | `response_agent/run.py`, `forecast.py`, results for San Francisco/Kōchi. Seattle's rain-threshold guardian is distinct; not a deployed Seattle coastal warning system |
| F06 | Response replay “with human review” | UNSUPPORTED | No completed human review of this replay established in `response_agent/README.md`, result files or code; optional Claude call explicitly unrun. A review workflow/inspection escalation is not evidence a human validated the system |
| F07 | Heritage rule kept buildings/residents moved | TRUE | Same implemented rule asP08; building-by-building work safety remains open |
| F08 | Autocity “name any city”, agents fetch/tune, receipts and twin | OVERSTATED | `tools/autocity/README.md`, `tools/autocity/jobs.py`: local signed-in pipeline exists; US/Japan constants, area/coverage constraints, missing layers can stop run, agent caps/costs. Arbitrary-city completion is not demonstrated |
| F09 | Rain Grove wetland landmark exists | TRUE | `tools/model3d/future_grove.py`, `twin/README.md`, `docs/research/seattle-2080-model.md`: seven-collector outdoor study. Site overlaps river/liquefaction; no demonstrated refuge or storage performance |
| F10 | Sponge streets: one district22.6mm/1h,730→375 over30cm;83,167/132,855m³; assumed dimensions; balance0.0034% | TRUE | `data/hazards/seattle/sponge_streets.json`, sponge_storage.json: endpoint2h after1h rain+1h dry; used83167.22, installed132854.85; maximum absolute residual across cases. V2 states district/assumptions, but omits saturated-store and inlet/space limitations |
| F11 | Phasing2030 then25/50/75/100% by2036/2050/2065/2080; hazard-index; constant population; assumed/unfinanced | TRUE | `data/phasing/seattle.json/csv`, `tools/phasing.py`; aggregate schedule, no household route assignment, consent, costs or interim service model |
| F12 | README local walkthrough includes worst cases,toggles,clicking,2080,response,Autocity | TRUE | README How to see it; `make autocity` is separate signed-in mode; guide exists, public judge access not established |
| F13 | “Film … in production; README … placeholder line” | OUTDATED | Honest about no link. `film/README.md` now documents local60s silent rough v2 and reproducible assembly. Local ffprobe confirms60s/1920×1080/video-only; no final tracked MP4/film zip or YouTube README link. Do not rewrite history as though v2 claimed a linked final film |
| B01 | Trained U-Net on aerial/satellite, model card/backtests/limits | TRUE | `bonus_model/MODEL_CARD.md`, training code and metrics: actual U-Net input is Sentinel-2 satellite; aerial imagery was used for review. V3 names that distinction |
| B02 | Seattle69 hazard finds:43built26green, judging pool | TRUE | `bonus_model/results/seattle/finds.json/geojson`, `data/bonus/seattle-finds-check.json`, `bonus_model/README.md`; reported pool remains69 |
| B03 | Internally checked against footprints/canopy | TRUE | `data/bonus/seattle-finds-check.json/md`, `tools/experiments/bonus_finds_check.py`. A screening/reference agreement check, not independent human truth |
| B04 | “independent blind review pending” | OUTDATED | `bonus_model/results/seattle/codex-blind-score-20261206.json`, `bonus_model/README.md`: one blind AI review,65agree/0disagree/4uncertain/0missing; zero human reviews. Human review remains pending; don't erase the completed AI work |
| L01 | “toolkit cannot score a redesign”; after own receipts;20cells against server | OVERSTATED | `tools/README.md` shows read_sites measures today's population and echoes attributes; the organisers can rerun redesigned attributes. It is this endpoint that cannot independently certify after, not an established impossibility for the organisers/toolkit as a whole |
| L02 | Liquefaction/landslide1km; next-class stress | TRUE | `docs/challenge-brief.md` resolution limits; `tools/stress.py.tier_shares`, `data/stress/seattle.json`. Class sensitivity is not calibrated extra hazard intensity |
| L03 | “6,703 residents remain in a zone: named per zone, shelters sited for them” | OVERSTATED | Same four-ground-zone maximum-share proxy asM14. `data/stress/seattle.json` five-zone max-share lower bound is6719.775; overlapping rows are not a unique union. Shelter points don't establish capacity for all |
| L04 | Heat one28km cell shown/not counted; cooling from degree days | TRUE | `results/exposure.csv`, `tools/energy.py`, degree-day source. Does not model street-scale heat/comfort |

### Material omissions a judge can encounter

| ID | Missing from v2 | Verdict | Current evidence and why it matters |
|---|---|---|---|
| O01 | Judge access to private repo is unconfirmed | OMITTED | Fresh `gh repo view --json isPrivate,visibility,url`: private=true, visibilityPRIVATE. Private alone proves neither judge access nor automatic rejection. Only repo/links can be judged |
| O02 | Twin delivery gate and build/access dependencies | OMITTED | README only localhost links; `make dev` builds assets, needs Node/uv and online basemap. No hosted URL or completed cold-start judge-machine verification established here. Product agent itself flags risk inR3-4 |
| O03 | Exact team/PangeAI organisation names absent | OMITTED | README has no final exact names; `film/edit.json` placeholders; `docs/credits.md` says personal organisation. Judges need names to locate calls; a human supplies them |
| O04 | 89 upload calls absent | OMITTED | Direct inventory of `data/calls`: only two earlier save_shapes records (Kōchi toy and six Seattle sample cells), no final upload chain. `tools/README.md` explicitly records this gap |
| O05 | Server representation/repairs/boundary discrepancy | OMITTED | `tools/README.md`:3173features,26merged,21repairs,15outside flags,one ~63000m² discrepancy,48attribute checks. These are reported save notes, not independently archived response proof |
| O06 | Final-ref read-back raw records also absent | OMITTED | Direct call_id inventory has none of 2a4a31304c06fcb7/2514f33159d8687e/a7773926f14285e8/e8bf69a8bbe7f486/718778cf35c7ce6b. Text lists them but cannot reproduce their exact payloads; don't imply complete provenance |
| O07 | Independent after confirmation still pending | OMITTED | `tools/README.md` six-cell experiment raw receipts distinguish baseline measurements from echoed plan attributes; local shapes passing is not the organisers' rerun on repaired saved geometry |
| O08 | Local shelter availability/suitability/safe access remain unverified | OMITTED | `data/siting/seattle-smart-capacity.json.method/status`, `docs/research/siting.md`: floor area isn't usable certified shelter, no allocation; v2 disclosed reach/load gaps but leaves these practical premises out |
| O09 | Same-grid loss can rise with the plan and coverage can miss new cells | OMITTED | `data/hazards/seattle/compare.json`:95939→104265 for original loss,37084new residents unassigned; `grid_design.json` critical supply only/reselected32275dark. “No row rises” must stay scoped to scored exposure |
| O10 | Alternative own coastal model retains exposed residents | OMITTED | `data/hazards/seattle/compare.json`, coast.level352cm.residents:2727today/934plan. Different model, not contradiction to fixed-zone0; it rules out generic “floodproof” language |
| O11 | Current 3D geometry differs from scored geometry/accounting | OMITTED | `docs/research/seattle-2080-model.md`: heights/roofs illustrative; no matching demolition/construction LCA; cellr59c154 has1.713residents hosted nearby. #i114 export/landmark status is open, not a finished consistent final film model |
| O12 | Rain Grove overlaps hazards and is not a proved refuge | OMITTED | Same model guide, Rain Grove: river/liquefaction overlap; foundations/access/closures/drainage/storage need analysis. R3-4's proposed refuge scene is a hypothetical, not a verified capacity claim |
| O13 | District storage only helps when initially available | OMITTED | `sponge_full.json` leaves730; storage endpoint2h, no inlet-rate limit, no surveyed facility space/groundwater/tide prefilling or concurrent flood. Finite balance does not validate real storage |
| O14 | Film rough-cut limitations and actual delivery format | OMITTED | `film/README.md`, localffprobe: silent, local/ignored, schematic/low-resolution studies and earlier architecture; names/placeholders inearlieredit; README final link pending. Demoreel assembly exists; final twin interaction recording/music/package do not |
| O15 | Unmodelled liquefaction and coarser data cannot be cured by detailed renders | OMITTED | README limits, `data/exposure/seattle.csv`, `tools/rehousing.py` coverage masking. No map value isn't safe ground; no live traffic/sensors validates operational claims |
| O16 | Bonus four uncertain cases and functional-class discovery gap | OMITTED | Blind score65/0/4/0; unchanged69pool. `bonus_model/MODEL_CARD.md` / landuseREADME: built/green cover not all requested categories; fMoW supplied crops are not discovery on unannotated Seattle imagery |
| O17 | Live pitch/rehearsal and portal submission not completed evidence | OMITTED | `docs/pitch-draft.md`, #i127 paths and `docs/hand-in-checklist.md`: draft/paths aren't human rehearsal or submission. Brief requires3min ending worst cases and portal hand-in |

## How far v2 flattered the hand-in

V2 mostly used genuine local numbers and already admitted that the twin was local, the film link pending, biomass declined and shelters had local gaps. It nevertheless made the entry sound more delivered and validated than the evidence supports: literal short move distances and a 100 m setback, check_city attribution for our building counts, almost all exposed buildings unoccupied, a battery for a whole grid cut, all-roof solar presented as clean plan power, a selected critical-load result presented as zero blackout, any-city automation and a response agent “with human review”. Its saved-ref shorthand concealed missing upload/read-back provenance and unresolved boundary repairs, while private judge access, rough-film limitations, geometry versus scored-plan differences and unverified shelter operation were absent. The soil and canopy wording was substantially more careful: they were already labelled a proxy and future assumption, so they should be clarified rather than called fabricated. The updated card must also credit real work v2 missed: the whole-city rebuild, editable paths, local rough cut and completed AI bonus review. No defensible point deduction follows from this audit alone

## Product-agent gaps and their current disposition

These are gaps the product agent reportedly named, not our score or a judge's decision. R3-1/2 and R3-6a/b were fresh-chat runs; R3-3/4/5 were follow-ups and are anchored. The local notes are a supplied session record; full later transcripts are not in the tracked raw Round3 record (which stops atR3-4). Later observations are attributed to that supplied record here so teammate agents can see them

| Gap named in notes | Runs | Current disposition | Evidence / next dependency |
|---|---|---|---|
| Exposed buildings remain, their use undecided | R3-1,R3-3 | **REAL** | ExposureCSV/buildings report unchanged; a stated use alone does not remove fixed-zone exposure. Operating/retrofit intent needs a concrete decision and proof |
| Residual residents and after counts are ours | R3-2,R3-3 | **REAL** | Five exposure rows and residual proxy persist; organiser rerun pending, not replaced by server sampling |
| Shelter capacity unspecified | R3-1,R3-4 | **ALREADY FIXED AS MEASUREMENT** | #i129 bee40398 adds per-site floorspace estimates and mover station reach. Capacity sufficiency is still real/open; never turn a new estimate into operational delivery |
| Local shelter capacity/reach gaps | R3-6a/b | **REAL** | 584proxy residents without capacity-bearing reach; S01load32781/capacity3038; no solved allocation or suitability survey. Fresh runs criticised this disclosed weakness |
| Railway reach unchanged; service/walk access unproven | R3-2,R3-4,R3-6a/b | **REAL; PARTIAL MEASUREMENT FIX** | Railway31.8% unchanged; #i129 adds old/new station proximity. No walk network, headway, capacity or operating guarantee |
| Biomass loss and38.7ha grass/crop build | R3-1/2/5/6 | **REAL** | 2107.4tC upper-bound loss remains. No zero-loss variant adopted; 2050growth isn't present credit |
| Soil carbon unquantified | R3-1/2/3 | **ALREADY FIXED AS PROXY** | #i128 b2c1cef7 supplies sourced0–30cm class-stock scenario, not Seattle soil measurements or a sequestration forecast |
| Planting not committed/mapped | R3-1/2/3 | **ALREADY FIXED AS DESIGN COMMITMENT** | #i128 11617cells/2050target; no establishment/survival/growth proof. FreshR3-6 still criticised the current carbon balance |
| Film unlinked / features less judge-ready | R3-1/2/3/5/6 | **REAL; ROUGH CUT EXISTS** | #i130 fac52230/c3a22422 scripts/localv2. Final accessible package/twin recording/music/names still open; publishing requires human approval |
| README guide missing | R3-1/2/3 | **ALREADY FIXED** | README How to see it exists. It does not itself grant judge access or deliver a hosted twin |
| Local-only twin / hosted or prebuilt access | R3-4,R3-5 | **REAL DELIVERY GAP; HUMAN ACCESS/PUBLISH DECISION** | Local build exists, #i114 city rebuild and #i127 editable routes are delivered code. Hosting preparation is engineering work; actual publication/judge access requires Felix/authorised human action. No verified organiser rule specifically mandates hosting |
| Worst-case-day RainGrove refuge fly-through | R3-4 | **PARTLY FIXED; SUBSTANTIVE PROOF STILL REAL** | #i127 routes retain500-year end state; #i114 architecture landed. A capacity-checked flood-safe RainGrove refuge wasn't established; district landmark remains a hazard-overlap study. Pitch rehearsal remains human work |
| Blind by-eye bonus checks | R3-1/2/3/5/6 | **AI REVIEW DONE; HUMAN REVIEW OPEN** | All69blind boxes examined byCodex,65agree/4uncertain/0disagree/0missing. It is not the hypothetical outside-human9/10 check used inR3-3; human review/decision on pool still needed |
| Bonus categories narrower than requested | R3-1/2 | **REAL** | U-Net built/green pool; separate functional classifier uses supplied fMoW boxes, no validated Seattle image-only discovery of all categories |
| Repo visibility and exact team/org | Notes explicitly say not asked | **HUMAN INPUT/ACCESS REQUIRED; NOT A SCORED-RUN FINDING** | Private confirmed withgh; names absent. Do not attribute this to a scored run. Exact names/access/publication cannot be invented by an agent |

The notes report that the anchored R3-5 improvement did not reproduce in the fresh R3-6 comparison: the fresh runs criticised newly disclosed shelter deficiencies, straight-line access, unchanged biomass loss and film placeholders. This is evidence of the agent's reaction to text, not validation of the twin, visuals or a causal points estimate

## V3 number and source side table

This table stays out of the paste-ready card. Paths are relative to repo root. `results/numbers.json` entries contain value, unit, receipt key and `ours`; resolving them against the log checked137used values/0errors. Numbers added for explicit caveats come from the named files below; documented missing receipts remain labelled missing rather than fabricated. Calendar/version identifiers in filenames and commit IDs identify sources, not measured performance

| Card section / every numerical group | Source path and exact value/key or method |
|---|---|
| Scoring100+10;30/15/15/40;+10;five rechecks;ten imagery checks;four systems;3min pitch | `docs/challenge-brief.md`, Scoring/Rules; organiser draw in `docs/raw/organiser-chat-1205.md`17:29 |
| Seattle709946; boundaryref/checkreceipt | `results/numbers.json.residents`709946.1059659275, `.boundary`; `data/calls/20261206T015539Z-find_place-17fcdb.json` |
| Movers220858;8storeys;921.6ha;0.46km;99.4%/3km | `results/numbers.json` moved/floors/new_ground_ha/mean_move_km/within_3km=.9938; `tools/rehousing.py` BLOCK_CELLS20 yields roughly2km districts |
| Park1336.0/wetland213.7/freed1549.7ha | `results/numbers.json.sustainable.park_ha/wetland_ha/freed_ha`; `data/landcarbon/seattle.json.styles.compact_sponge.emptied` |
| Five receiving zones;one nominal100m ring;eight heritage districts | `data/styles/seattle.json.shared`; `tools/rehousing.py.edge_margin`; `data/heritage/seattle-districts.geojson` feature count8 |
| Local21990shapes;709946.172vs709946.106 | `data/shapes/seattle-compact_sponge.geojson` feature count/sum; baseline `results/numbers.json.residents`; `tools/shapes.py --check` |
| Saved3173features;89uploads;26merged/21repairs/15outside;~63000m²;48spots;five readbacks | `tools/README.md`, The save / Check of the ref: documentary values only, raw final-upload/readback responses absent from `data/calls`. Ref100a3899a9ca918e in localshape metadata/README |
| Hazard table, all30resident/built/building values;1-in-500,2100 | `results/exposure.csv` flood_river/flood_coast/landslide/liquefaction/wildfire and receipt columns; exact unrounded values inH03–H07. `results/numbers.json.hazards` stores label and attribution |
| Heat0/28km;shaking>=0.1g/709946;100m exposure grid;1km coarse layers | `results/exposure.csv`; `docs/challenge-brief.md`, worst-case and limits tables; exported-grid metadata. 100m is nominal geographic resolution |
| No-resident-cell buildings3252/3281;1107/1108;2236/5494 | `results/exposure.csv`:3252/3280.8;1106.6/1108.4;2236.2/5494.1; fields are weighted counts |
| Server20cells/0zones;buffer46032/12216/0arrivals | `data/history/41f6627a/data/server-check/seattle-compact_sponge.json` and three raw read_sites records linked in `docs/design/seattle/server-check.md`; `results/numbers.json.stress` |
| Dry-roof2288.2/2997.4MWp;451.1MW;5387.7MWh;72h;4of30substations | `results/numbers.json.power`; `tools/scorecard.py`, `tools/energy.py`, `tools/energy.py` storage sizing establish cooling-only sizing |
| Grid95939/104265;7microgrids/520882;0dark/95939critical;32275dark;37084unassigned | `data/hazards/seattle/grid_design.json.design/cases`; `data/hazards/seattle/compare.json` grid.worst_single_loss rows/basis; `results/numbers.json.power` |
| Rail31.8%/500m;22stops;141688/97434reach | `results/numbers.json.transport` .rail_today/.rail_plan=.3177; stops22; reach141688.1/97433.7; `data/siting/seattle.json` |
| Movers27338/12.4%;68492/31.0%;220858/500m | `data/siting/seattle-smart-capacity.json.transport`:27337.500370/.123778417;68492.290406/.310118598;220858.377330; `.method`500m cell-centre estimate; `rail-inputs/manifest.json` hashes |
| Green96.8%/93.7%/300m;102.4ha;18.41GWh/year | `results/numbers.json.shade` .9679/.9371/18.41, `.trees_ha`; `tools/scorecard.py:roof_shading` assumptions |
| Shelter86sites/800m;664242/551516reach | `results/numbers.json.shelters`; `data/siting/seattle.json.settings/shelters`, shelters GeoJSON |
| Residual6703;four-ground proxy;96.4%/400m | `tools/protect.py.measure`, `data/siting/seattle-smart-capacity.json.shelters.zone_residents`6702.550180674125; `results/numbers.json.shelters.in_reach` .9636 |
| Capacity50%/4.5m²;36572;2zero;20218/3.02;6119/584;S01load32781/capacity3038 | `data/siting/seattle-smart-capacity.json.method/shelters/sites`:usable_share.5, m2_per_person4.5, capacity36572,empty2,near20218,ratio3.0164638, reach6118.7308585; difference583.819322; `data/siting/seattle.json` nearest-site load; `docs/research/siting.md` formulas/standard/limits |
| SUMO1974cars;95%;62.6/49min;3/8shelters | `data/hazards/seattle/evacuation.json`, `results/numbers.json.shelters.evac_*`; `data/hazards/seattle/compare.json` identifies today's cohort and no new-city timed run |
| Build921.6/881.5/38.7ha;0tree/water/wetland;tree9735.2ha | `data/landcarbon/seattle.json.styles.compact_sponge.new_homes/tree_cover`, `results/numbers.json.sustainable`; bare remainder about1.4ha |
| Biomass823118/821010/loss2107tC | `results/numbers.json.sustainable`:823117.6913368448/821010.3/lost_upper_bound2107.4; rounded from distinct unrounded inputs |
| Plant503.2ha/43487tC/2050/11617cells;102.4ha+30%parks;86.4tC/ha;3-30-300 | `data/landcarbon/commitments/seattle-compact_sponge.json.planting`; `data/landcarbon/seattle.json.canopy_share/styles.compact_sponge.biomass`; `docs/research/land-carbon.md` rule mapping and assumptions |
| Solar4331.8GWh/46.7%;wind5.29m/s/100m/59ha/0ha/0MW | `results/numbers.json.sustainable.clean_gwh/clean_share/wind_*`; `tools/energy.py` uses all today's roofs for solar yield |
| Soil0–30cm;1897936/1910014/+12078;77.7/81.9/98.7/108.6;40.1/1549.7ha | `data/landcarbon/commitments/seattle-compact_sponge.json.soil`; `data/landcarbon/sources/soil-proxy-source.json`: raw1897936.293518/1910014.114550/+12077.821032, coefficient mapping; transitions total40.053008/1549.747137ha |
| Explorer300581buildings;180s;3D | FourSeattle building feature exports listed in `data/siting/seattle-smart-capacity.json.sources`, summed feature count; `twin/README.md` whole-city table; `twin/shots/seattle-path.json`; `twin/src/main.js` |
| Whole-city rebuild659f976f/#i114;1.7hosted nearby;8scored storeys | Git history; `docs/research/seattle-2080-model.md`, known geometry gapr59c154=1.713residents; shape file; `tools/model3d/future_architecture.py`; `results/numbers.json.floors` |
| #i127 paths 180/60 s, 500-year endpoint; severity control 0–10 | `twin/shots/seattle-pitch-2080.json`, `twin/shots/seattle-film-2080.json`, `twin/README.md` Editable2080fly-through; `twin/src/flythrough-shots.test.js`; newer #i124 d9cce9a0, `twin/future/severity.js` and `twin/README.md` Hazard severity |
| Own filmed wave100-year;coast934plan residents | `film/README.md` v2timing; `data/hazards/seattle/river_flood.json`, `data/hazards/seattle/compare.json` coast.level352cm.residents.new_city=934 |
| Sponge22.6mm/1hrain+1hdry;2hendpoint;>30cm730/375;83167/132855m³;full730;maxresidual.0034% | `data/hazards/seattle/sponge_streets.json`, `sponge_storage.json`83167.22/132854.85, `sponge_full.json`, `sponge_control.json`; `docs/research/seattle-sponge-streets.md` numerical-check table |
| Phasing2030;25/50/75/100% in2036/2050/2065/2080 | `data/phasing/seattle.json.phases`, `data/phasing/seattle.csv`, `tools/phasing.py`; assumed milestones |
| Local60sfilm/zeroaudio | `film/README.md`; actual primary ignored `runs/film/seattle-60s-v2-rough.mp4` ffprobe duration60.000000, video1920×1080, noaudio. Not an artifact delivered by this docs audit |
| Bonus69=43built+26green;AI65agree/0disagree/4uncertain/0missing;oneAI/zerohuman | `bonus_model/results/seattle/finds.json/geojson`, `codex-blind-score-20261206.json.protocol_counts.all`; locked labels file; `bonus_model/README.md` review status. The requested draw remains10, separate from this69box review |
| Repo private;US/Japan pipeline constraints;names/access/rehearsal missing | Freshghrepo metadata; `tools/autocity/README.md` Countries/Coverage/Cost; README/film/edit.json; `docs/pitch-draft.md`, `docs/issue-board.md`. These are inspected state/limitations, not measured performance numbers |

## Verification

Freshness checked through `origin/main` **241325d3bf783e22ecb5b736ad764617aa732338**. Since initial d9788b05, the audited numerical outputs, analytical code paths, shapes, bonus files, film and response-agent sources are unchanged. Read the intervening model-guide/geometry/packaging corrections and #i124 severity UI addition; v3 includes the latter and retains the distinction between illustrative geometry and scored quantities. Other sessions have claimed revised-plan, static-packaging and physical-simulation work; claims are not delivery. A changed analytical plan or saved ref requires another card refresh before scoring

Verdicts: **59 TRUE, 17 OVERSTATED, 1 UNSUPPORTED, 3 OUTDATED, 17 OMITTED**: 80 v2 clause groups plus 17 material omissions, 97 units total. These are audit counts, not scores

- Receipt check: `uv run python tools/calllog.py check --used results/numbers.json` — 791 records (518 finished, 110 unfinished, 163 own), 3,432 numbers, 191 files, **137 used values checked, 0 errors**
- Local shapes: `uv run python tools/shapes.py --city seattle --style compact_sponge --check` — **29 passed, 0 failed**, 21,990 shapes, residents sum709946.172; agreement is within the checker tolerance, not exact geometry equality on the server
- Document verification: **75 explicit evidence paths present, 0 missing; 30 displayed hazard values, 7 shelter assertions and 4 AI-review outcomes checked, 0 mismatches**; all97verdict IDs unique; v2 preserved; local v3 byte-identical to the tracked card section; one README index row
- Call inventory: **2 earlier save_shapes records, 0 raw final-ref read-back records** for the five IDs recorded in the save notes; final89upload calls are not archived
- Direct local film probe: **60.000000s, 1920×1080, 0 audio streams**. The film is in ignored runs/film, not delivered by this documentation commit
- `git diff --check`: 0 whitespace errors. Full make check was not rerun for this docs-only change; these checks verify documentation/evidence and local shape consistency, not browser operation, physical safety, hosting or an organiser rerun

Local reproducibility logs: runs/sync/scoring-card-calllog-check.log, scoring-card-shapes-check.log and scoring-card-document-check.log; the small verification script is runs/sync/scoring-card-audit-check.py. No server was started; none is left by this audit. The local-only roster was read; native Claude ListAgents/SendMessage tools are not available to this Codex session, so the explicitly authorised sync mailbox is the handoff channel

## Paste-ready card v3

Copy only between the markers into a fresh scoring chat. The separate number/source table above is for audit, not a claim that the product agent can inspect those files

<!-- card-v3:start -->
SCORING TEXT (scoring descriptions from the challenge brief; rules and organiser clarifications condensed)
100 points plus up to 10 bonus
- Hazard-proof (30): Fewer people and buildings in harm's way than today's city in each worst case, hazard by hazard. PangeAI re-runs it with their tools
- Smart (15): Each system (power, transport, shade, shelters) cites the numbers that place it. They re-check five
- Sustainable (15): Clean power sited on the solar and wind atlases, and land kept green or carbon-rich against today (land cover, biomass, soil carbon)
- Flair (40): Creativity, looks, the flythrough, and the utopia features added beyond the minimum, each passing the same checks
- Bonus: own model (+10): A model we train that spots what already stands in a hazard zone from satellite images alone (buildings, building sites, parks, liveable areas). They check 10 of its finds by eye against the imagery and their hazard layers
Rules: judges get only the GitHub repo and what it links to; inaccessible evidence is not judged. They re-run five random numbers from the tool-call log; one made-up number zeroes that category. Own-data numbers count when source and step are logged; show disagreements with the toolkit. The twin must open and play the worst cases to be judged at all. The live pitch is a 3-minute fly-through ending with worst cases on. Everything is judged inside the city boundary. Stating data limits counts toward proof. Organiser clarifications: scored zones stay fixed; defences do not erase exposed people/buildings; a rise elsewhere can cost points; quake is scored through liquefaction and city-wide heat can be neutral

SUBMISSION CARD (repository evidence audited on 6 December; proposal/model results, not delivered infrastructure or organiser-certified safety)

City: Seattle, 709,946 residents (find_place boundary ref c5eb1ec14f218590; check_city receipt 91365d9e4bb2bf67). Plan: "compact sponge city". The solver relocates 220,858 residents into blocks scored at 8 storeys on 921.6 ha, and converts 1,549.7 ha of freed built footprint into park (1,336.0 ha) and wetland (213.7 ha). Mean move 0.46 km and 99.4% within 3 km are district-flow approximations: moves inside a roughly 2 km solver district count as zero, not measured household journeys. Receiving cells have no share in the five scored zones and exclude one nominal 100 m grid-neighbour ring around flood and wildfire zones, not a surveyed 100 m setback. Buildings in eight historic districts are retained while exposed residents are rehoused under the solver's rules; retaining buildings does not establish safety for workers or visitors

The committed whole-city GeoJSON has 21,990 cell shapes and 709,946.172 summed residents, within the local conservation tolerance of check_city's 709,946.106. The repo reports saved ref 100a3899a9ca918e as a merged 3,173-feature upload, not the identical per-cell representation. Its reported 89 upload calls and the five final-ref read-back call IDs are absent from data/calls; the documented 48 attribute spot checks are not a complete geometry/exposure check. The save notes report repairs to 21 of 26 merged shapes, 15 outside-boundary flags and one returned shape about 63,000 m2 smaller. Their effect on judging is unresolved; the organisers' attribute-based rerun is pending

HAZARD-PROOF (today's residents/built m2 = toolkit check_city; all after values and both building-count columns = our model; rounded display)
| Hazard | Residents today | After | Built m2 today | After | Buildings today | After |
| River flood 1-in-500 | 11,079 | 3 | 6,632,922 | 4,807,058 | 8,357 | 3,281 |
| Coastal flood (storm tide 2100) | 2,872 | 0 | 1,944,458 | 1,472,256 | 2,022 | 1,108 |
| Landslide | 149,575 | 6,052 | 12,553,120 | 2,297,625 | 70,241 | 5,494 |
| Liquefaction | 81,020 | 654 | 9,613,133 | 4,629,965 | 30,330 | 3,514 |
| Wildfire edge | 15,836 | 19 | 1,650,794 | 180,569 | 9,104 | 665 |
| Heat (28 km grid, no resident over threshold) | 0 | - | shown, not counted |
| Shaking >=0.1 g | 709,946 | - | city-wide; quake scored through liquefaction |
After residents/built area use exported 100 m cells and zone shares. Buildings are fractional footprint counts weighted by their cell's zone share; residential removal is proportional, heritage buildings stay. These are not individual engineering assessments. No scored row rises in this local model. The five hazard rows overlap and must not be added as unique people

Buildings on cells with no residents today account for river 3,252 of 3,281 and coast 1,107 of 1,108 remaining exposed buildings; landslide is only 2,236 of 5,494. Zero residential population does not mean zero people at work/school. Their removal, conversion or hardening is undecided. A server sample of 20 receiving cells found 0 in the five scored zones; it did not validate all cells or after population. One-cell flood-buffer sensitivity: 46,032 residents today, 12,216 in plan, 0 new arrivals; this is spatial widening, not a more extreme return period

SMART (four modelled systems)
- Power: potential solar capacity on plan roofs outside both flood zones is 2,288.2 MWp; the comparable dry-roof figure today is 2,997.4 MWp. Cooling peak 451.1 MW; 5,387.7 MWh battery models cooling through a 72-hour grid cut, not all services. 4 of 30 substations are on flood-zone cells. In our graph model, the original worst single loss leaves 95,939 dark today and 104,265 with relocated population before microgrids. Seven microgrids cover 520,882 of today's residents: that selected loss leaves 0 fully dark, but 95,939 on critical supply only. A different selected loss still leaves 32,275 dark today. The plan comparison omits grid assignment for 37,084 residents on previously empty cells, so it is a lower bound, not a universal blackout guarantee
- Transport: 31.8% within 500 m of railway lines today and in plan. The 22 proposed passenger stops reach 141,688 plan residents versus 97,434 today. Among 220,858 modelled movers, 27,338 (12.4%) are within 500 m of existing GTFS rail boarding points at old homes; 68,492 (31.0%) at new homes with existing plus proposed stops. These are straight-line cell-centre estimates, not walk-network access, new operating service or passenger capacity
- Shade: 96.8% within 300 m of green in plan versus 93.7% today is a proximity proxy, not measured tree shade. 102.4 ha are reserved for future trees. Rooftop-panel shading has an estimated 18.41 GWh/year cooling saving; installation and performance are assumptions
- Shelters: 86 proposed site cells outside the five scored zones cover 664,242 plan residents within 800 m versus 551,516 today, straight line. The 6,703 residual residents used here are a maximum-share lower-bound proxy over four ground hazards, not an exact five-hazard union; 96.4% reach ground outside those four zones within 400 m straight line. Capacity assumes clipped footprint x recorded/inferred floors x 50% usable / 4.5 m2/person, citing Sphere: 36,572 estimated places, 2 sites with no building count 0; 20,218 distinct places near residual cells = 3.02 per proxy resident. 6,119 reach a nonzero-capacity site, 584 do not. S01's nearest-site load is 32,781 against 3,038 estimated places. No allocation, availability, suitability, structural-survival or accessible-route survey proves shelter sufficiency. Separate SUMO runs on today's river-flood cohort simulate 1,974 cars: 95% arrive in 62.6 min with 3 assumed shelters, 49.0 min with 8; those are not evacuation times for the new plan or the 86-site scheme

SUSTAINABLE
- New-home footprint allocation: 921.6 ha, including 881.5 ha already built-up, 38.7 ha grass/crop and the remainder bare; 0 ha tree/water/wetland allocated under the WorldCover cell-share rule. That rule does not verify individual tree retention
- Modelled tree cover stays 9,735.2 ha; biomass carbon is 823,118 t C today and 821,010 t C after, a 2,107 t C upper-bound loss on the grass/crop build. This is not carbon no-loss. The illustrated whole-city architectural rebuild has no corresponding demolition/construction life-cycle carbon account
- A committed mapped planting design, separate from current biomass, targets +503.2 ha canopy and +43,487 t C by 2050 across 11,617 cells: 102.4 ha reserve plus assumed 30% canopy on new parks, none on wetland, at today's city ratio 86.4 t C/ha. Applying 3-30-300 to park area, establishment, survival and target growth are assumptions; there is no growth model or present carbon credit
- Solar potential 4,331.8 GWh/year = 46.7% of today's electricity is on all today's roofs, including flood-zone roofs; it is neither plan production nor installed generation. Wind screen: median 5.29 m/s at 100 m, 59.0 ha windy open ground, 0 ha eligible after the ground rules, 0 MW proposed
- Soil organic carbon 0-30 cm is a literature class-stock proxy: 1,897,936 t C today, 1,910,014 after (+12,078), not measured Seattle stocks or toolkit soil output. UNCCD global class coefficients 77.7/81.9/98.7/108.6 t C/ha map to built/park-grass/tree/wetland; 40.1 ha newly sealed and 1,549.7 ha unsealed drive the scenario. There is no attainment date, sequestration rate, construction-stripping or wetland-methane model; do not use it to cancel the biomass loss

FLAIR (implemented tools, illustrative design and unfinished delivery)
- Local browser twin via make dev, Node and uv, with an internet basemap: 300,581 source buildings in the explorer, worst-case layers, Today/Plan, cell numbers/receipts and a 180 s path. There is no README-hosted judge URL; the GitHub repo is private and judge access is unconfirmed
- Seattle 2080 whole-inhabited-city architecture rebuild landed at 659f976f (#i114); it retains analytical cell quantities while drawing illustrative architecture. Rendered heights/roofs are not the scored 8-storey/footprint ledger. One occupied cell with 1.7 planned residents has no modelled new building; its nearest-host association adds no audited housing capacity. Parcel access and inherited transport/building overlaps still need review. Landmark work and a matching final Blender/film export remain open. Rain Grove is a timber-collector landmark study, not proved refuge capacity or flood protection
- Editable 180 s pitch and 60 s film camera routes (#i127) are committed and end on the 500-year river map. They are camera paths, not a delivered video or rehearsed pitch; source-map/evidence/bonus inspections still need the explorer. The newer 0-10 river/coastal severity control draws model scenarios in both cities; its captions distinguish computed runs from interpolated pictures and fixed scored zones
- Own river-wave, coastal-bathtub, cloudburst, grid and evacuation scenarios use real source layers with explicit assumptions and numerical checks, separately from scored zones. Wave timing is assumed; the filmed wave uses the 100-year extent. The separate coastal bathtub still places 934 plan residents in water at its top level and connects lakes across the Locks; defences are not resolved. A balanced model is not a physical safety validation
- Response-agent tide/forecast/order replays exist for Kōchi and San Francisco; Seattle's landslide guardian is a separate rain-based prototype. They are retrospective decision-support experiments, not operational warnings or completed human validation; the optional Claude coastal decision call is documented as not run
- Heritage retention is an implemented rule; workplace safety and building-by-building retrofit remain unresolved. Autocity has a local agent/harness pipeline with toolkit sign-in and credit caps; current country constants support US/Japan and missing hazard coverage can block a run. "Any city" is not demonstrated coverage
- Sponge-street benefit is one Duwamish district test: 22.6 mm over one hour followed by one dry hour; at two hours, 730 plan residents in cells over 30 cm without storage versus 375 with initially empty finite storage, 83,167 m3 used of 132,855 m3 installed, no infiltration credited. Already-full storage leaves 730. Dimensions, facility space and capture are assumptions; no inlet-rate limit or concurrent coastal/river flood is modelled. Maximum absolute water-balance residual across the cases is 0.0034%; scored zones do not change
- Phasing is an assumed population-conserving sequence: receiving blocks/services by 2030, moves 25/50/75/100% by 2036/2050/2065/2080 in hazard-index order. It assumes construction capacity and does not model finance, consent, interim service or disruption
- README now has the local walkthrough. Film: tracked assembly scripts and a local silent 60-second rough cut exist, including demoreel intro/outro; no final zipped MP4 or YouTube link is delivered in README. Earlier assembly has team/org placeholders; the new cut uses low-resolution schematic studies and earlier architecture as well as real city shots. It needs consistent current geometry, final content and music. It is not a hand-in-ready recording of the interactive twin

BONUS
- Our trained U-Net maps land cover from Sentinel-2 imagery with backtests and limitations. The unchanged Seattle judging pool is 69 hazard-zone finds (43 built, 26 green), screened internally with footprints/canopy. A blind full-pool AI review returned 65 agreements, 0 disagreements, 4 uncertain, 0 missing: one AI review, zero human reviews, not independent ground truth. The four uncertain boxes remain in the pool pending a human decision. Built/green does not establish image-only discovery of construction sites, parks or liveable areas; a separate functional-category crop experiment uses supplied boxes and does not close that gap

LIMITS AND HAND-IN GAPS
- After exposure remains our count pending the organisers' rerun on ref 100a3899a9ca918e. read_sites measures today's population under saved polygons and echoes attributes; this is not after confirmation. Upload provenance and boundary/repair discrepancies remain open
- Landslide/liquefaction classes are 1 km; heat is 28 km. Finer display geometry supplies no finer hazard evidence. Unmodelled liquefaction ground is recorded separately, not counted safe; there is no live traffic or sensor validation
- Residual exposure, unresolved exposed buildings, local shelter shortfalls, biomass loss and all future-growth/design assumptions remain real limitations
- Judge repo access, hosted/prebuilt twin delivery, final accessible film, exact team/PangeAI organisation names, human bonus review, live rehearsal and portal submission are not established as complete. The README film link is pending and exact team/org names are absent. Hosting/publication/access/naming and submission require human action or approval
<!-- card-v3:end -->

## Preserved input: card v2

This is the exact supplied card, including its original punctuation and claims; it is evidence of what was said, not this audit's endorsement

<!-- card-v2:start -->
SCORING TEXT (from the challenge brief, verbatim):
100 points plus up to 10 bonus.
- Hazard-proof (30): Fewer people and buildings in harm's way than today's city in each worst case, hazard by hazard. PangeAI re-runs it with their tools.
- Smart (15): Each system (power, transport, shade, shelters) cites the numbers that place it. They re-check five.
- Sustainable (15): Clean power sited on the solar and wind atlases, and land kept green or carbon-rich against today (land cover, biomass, soil carbon).
- Flair (40): Creativity, looks, the flythrough, and the utopia features added beyond the minimum, each passing the same checks.
- Bonus: own model (+10): A model we train that spots what already stands in a hazard zone from satellite images alone (buildings, building sites, parks, liveable areas). They check 10 of its finds by eye against the imagery and their hazard layers.
Rules: judges get only the GitHub repo and what it links to. They re-run five random numbers from our tool-call log; one made-up number zeroes that category. Numbers from own data count when the log shows source and step. The twin must open and play the worst cases. Saying where the plan hits the data's limits counts toward proof. Organisers: hazard-proof is scored hazard by hazard, points for each hazard where fewer people and buildings are in the zone than today, none where unchanged, and a rise elsewhere costs points; zones are fixed in the re-run (defences do not change counts but may be argued with data); quake is scored through liquefaction; heat is neutral when city_wide.

SUBMISSION CARD (state of the repository's main branch, every number from a file in the repo with a receipt)

City: Seattle, 709,946 residents (toolkit find_place boundary ref c5eb1ec14f218590, check_city receipt 91365d9e4bb2bf67). Plan: "compact sponge city". 220,858 residents move out of the worst-case zones into 8-storey blocks on 921.6 ha next to today's town, mean move 0.46 km, 99.4% within 3 km. 1,549.7 ha of built land given back as park (1,336.0 ha) and wetland (213.7 ha). New homes stand outside all five zones and 100 m from flood and wildfire zones. Buildings of eight historic districts stay; their residents in a zone move. Whole plan saved with save_shapes, ref 100a3899a9ca918e (21,990 cells of 100 m, residents sum 709,946.2 = check_city), GeoJSON committed.

HAZARD-PROOF (today = toolkit check_city; after = our model on the toolkit's exported 100 m grids, residents per cell x share of cell in zone; receipts per number in results/exposure.csv)
| Hazard | Residents today | After | Built m2 today | After | Buildings today | After |
| River flood 1-in-500 | 11,079 | 3 | 6,632,922 | 4,807,058 | 8,357 | 3,281 |
| Coastal flood (storm tide 2100) | 2,872 | 0 | 1,944,458 | 1,472,256 | 2,022 | 1,108 |
| Landslide | 149,575 | 6,052 | 12,553,120 | 2,297,625 | 70,241 | 5,494 |
| Liquefaction | 81,020 | 654 | 9,613,133 | 4,629,965 | 30,330 | 3,514 |
| Wildfire edge | 15,836 | 19 | 1,650,794 | 180,569 | 9,104 | 665 |
| Heat (28 km cell, no resident over threshold) | 0 | - | shown, not counted (city_wide/none) |
| Shaking >=0.1 g | 709,946 | - | city-wide, scored through liquefaction |
No row rises. Buildings left in zones stand almost all on cells without residents (port, industry, schools): river 3,252 of 3,281, coast 1,107 of 1,108; what happens to them (remove, convert, harden) is not decided, so they are counted as exposed. 20 new-home cells checked with the toolkit's read_sites: 0 of 20 in a zone. One-cell buffer stress test: 46,032 residents near flood zones today, 12,216 in plan, 0 new arrivals.

SMART (four systems)
- Power: rooftop solar outside both flood zones 2,288.2 MWp (2,997.4 MWp on all today's roofs, solar atlas); peak cooling demand 451.1 MW sized from degree days; battery 5,387.7 MWh for a 72-hour grid cut; 4 of 30 substations on a flood cell; own grid simulation: losing the worst substation leaves 95,939 residents dark today, with 7 microgrids (520,882 residents) 0 dark.
- Transport: 31.8% of residents within 500 m of a railway (today 31.8%); 22 sited passenger stops on light rail/tram/monorail reach 141,688 residents within 500 m (today 97,434). GeoJSON committed. Movers' station access: of the 220,858 movers, 27,338 (12.4%) are within 500 m of existing rail boarding points (agency GTFS, hashes kept) at their old home; 68,492 (31.0%) at their new home with existing stations plus the sited stops. Straight-line estimate, not service capacity.
- Shade: 96.8% of residents within 300 m of green (today 93.7%); 102.4 ha reserved for trees in new districts; rooftop panels save 18.41 GWh cooling a year.
- Shelters: 86 shelter sites outside all five zones (GeoJSON), 664,242 residents within 800 m (today 551,516); of 6,703 residents still in a zone, 96.4% within 400 m of ground outside all zones; building-space capacity per site (toolkit footprint x floors x 50% usable / 4.5 m2 per person, Sphere standard): 36,572 places in total, 2 sites without a building count 0; 20,218 places within 800 m of the residual-zone residents = 3.02 per resident; 6,119 of the 6,703 have a site with capacity within reach, 584 do not; the nearest-site load at one site (32,781) exceeds its 3,038 places, so the surplus is aggregate, not local; evacuation simulation: 1,974 cars leave the river flood zone, 95% arrive in 62.6 min with 3 shelters, 49.0 min with 8.

SUSTAINABLE
- New homes built on 921.6 ha: 881.5 ha already built-up, 38.7 ha grassland/cropland, 0 ha tree cover, water or wetland (ESA WorldCover shares per cell).
- Tree cover 9,735.2 ha today and after (0 ha cleared by the rule). Biomass carbon 823,118 t C today (check_city), 821,010 t C after (2,107 t C lost on the grassland built on, upper bound). Planted, grows by 2050 (separate row, not in the today/after comparison): +503.2 ha canopy, +43,487 t C, a committed mapped design layer (GeoJSON, 11,617 cells, receipt): 102.4 ha reserved in new districts plus 30% canopy on new parks (3-30-300 rule), none on wetland, at the city's own 86.4 t C per ha of tree cover; no growth model, our assumption.
- Clean power: rooftop solar 4,331.8 GWh/yr = 46.7% of today's electricity, from the solar atlas. Wind: city median 5.29 m/s at 100 m; 59.0 ha of open ground have enough wind, 0 ha pass the ground rules (zones, slope, trees, water), so 0 MW built, stated.
- Soil organic carbon 0-30 cm, our proxy (toolkit does not serve it): 1,897,936 t C today, 1,910,014 t C after (+12,078 t C), from UNCCD 2023 class stocks (77.7 / 81.9 / 98.7 / 108.6 t C/ha for built-up / park-grass / tree / wetland) on the land-cover change: 40.1 ha newly sealed, 1,549.7 ha unsealed into park and wetland. Labelled as our assumption with source; no attainment date.

FLAIR (what exists in the repo)
- 3D digital twin in the browser (local `make dev`): 300,581 buildings, every worst case switches on, today/plan toggle, click any project cell for its numbers and receipts, 180 s camera path; a second "Seattle 2080" before/after 3D view with the redesigned blocks, parks and wetland.
- Own hazard simulations on Seattle's real layers (flood wave, cloudburst, grid cut, evacuation), labelled as ours and kept out of the counts, each with a stated check (water balance, totals equal to check_city).
- Response agent (tide gauge + surge forecast to orders), replayed hour by hour on unseen storms, with human review.
- Heritage rule: historic districts kept, residents moved.
- Autocity page: name any city, agents fetch its toolkit data and tune the solver, plan written with receipts and opened in the twin.
- Rain Grove: a wetland landmark in the redesign.
- Own sponge-streets simulation in the cloudburst district (22.6 mm in 1 h): residents in cells over 30 cm water 730 with relocation alone, 375 with finite street/court/basin storage (83,167 m3 used of 132,855 m3 installed); dimensions are assumptions, water balance closes to 0.0034%.
- Phasing plan: receiving blocks built by 2030, 25/50/75/100% of moves by 2036/2050/2065/2080, districts ordered by hazard index, population constant at every phase; an assumed schedule, not a financed programme.
- README opens with a "How to see it" guide (open the twin, switch the worst cases, today/plan toggle and clicking a cell, Seattle 2080 view, response replay, Autocity).
- Film: one-minute demoreel film is in production; README has a placeholder line for its link.

BONUS
- U-Net land-use model on aerial/satellite imagery, model card with backtests and stated limits; run on Seattle, 69 finds inside hazard zones (43 built-up, 26 green) for the judges' random draw; checked internally against footprints and canopy; independent blind review pending.

LIMITS (each with what we did)
- "After" is our model (the toolkit cannot score a redesign): every after-number has an own receipt with step and source grids; 20 cells checked against the server.
- Liquefaction and landslide are 1 km classes: stated; stress test counts the next class.
- 6,703 residents remain in a zone: named per zone, shelters sited for them.
- Heat is one 28 km cell: shown, not counted; cooling sized from degree days.

<!-- card-v2:end -->
