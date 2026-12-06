# PangeAI case studies against our Seattle hand-in

Read **6 December 2026, approximately 05:00–05:12 PT** for #i190. Recommendation by **Codex: PangeAI case studies**, not a new decision by Felix. Scope: public research and documentation; no toolkit calls, paid jobs, city exports, servers, submissions or changes to teammates' implementations

**Recommendation:** explain the existing solver and forecasting work as a reproducible decision workflow, then expose a few individual sites with their drivers, source resolution and unresolved questions. Additional layers matter when they answer a specific missing question; a larger catalogue alone does not improve the proof

## Sources and reading method

Started with [our challenge brief](../challenge-brief.md), then the [live written brief](https://show.pangeai.com/hackathon-brief/_v6-d8eb67d3/) and [seven-slide challenge deck](https://show.pangeai.com/utopia-vs-the-earth/_v9-a0306c32/#1). Both were read on **2026-12-06**. The required worst cases and hand-in remain the governing specification; commercial case studies do not change the challenge rules. The brief requires inspectable projects and reproducible numbers, and explicitly gives credit for naming data limits

The [Luma event page](https://luma.com/0qlwf7ti), also read **2026-12-06**, lists hacking ending Sunday at 13:00 and pitches afterwards. It names Johanna von der Leyen as PangeAI's co-founder/CEO on the jury; that supports researching the company's approach, not assuming that any recommendation here guarantees points

The [case-study index](https://pangeai.com/case-studies) foregrounds six stories. The [public sitemap](https://pangeai.com/sitemap.xml) also lists 21 shorter studies, so the inventory below covers **all 27 case-study URLs in that sitemap**, not only the footer links. Index and sitemap read **2026-12-06**. These are PangeAI's own accounts, not independent verification of client outcomes

**Every external link in the two case-study tables was read on 2026-12-06.** Web extraction worked for the six featured stories, product and guide. Several short-study/blog URLs and the challenge site failed or returned no text in the web reader; direct public HTTP retrieval yielded readable HTML without login. The local scratch read manifest records 36 successful retrievals: 27 case studies, seven blog articles and the two challenge pages. No page remained blocked on a real browser; no browser-needed mailbox request was necessary. Scratch captures are in `runs/research/pangeai-20261206/` on Felix's Mac; the findings and source URLs are preserved here. The earlier [site capture](pangeai-site-full-text.md) is supporting historical material, not the basis for claiming a fresh read

## Six featured case studies

“Emphasis” below is our interpretation of what the page highlights, not a claim about the judges' preferences. Where a publisher, model version, evaluation protocol or dataset name is absent, it is recorded as unspecified

| Case and question | Datasets and layers named | Method | Presentation and emphasis |
|---|---|---|---|
| [BVE, Hamburg](https://pangeai.com/case-studies/bve): which housing sites face flood exposure, and why? | Global river/hydrology models, land cover, surface-water history, satellite change, sea-level projections; Hamburg rainfall map, detailed terrain and 3D buildings. Drone surveys and asset records are an extension, not evidence that every asset already has them | Combine global and local information into a per-site hazard/exposure screen | Portfolio colours, runoff routes/elevation profile and an individual building's rainfall, dike and sea-level drivers. An example site report is identified as an example. Emphasis: answers usable by the housing team, with actual coverage and resolution shown |
| [Sky Blue Impact](https://pangeai.com/case-studies/skyblue): which data-centre sites and parcels merit development? | Terrain, land cover, wind/climate, hydrology/wetlands, protected areas, flood/hurricane/seismic information; roads, power, gas/LNG, fibre, water/sewer and client layouts/surveys. Illustrated cell report names river return periods and IPCC AR6 | Screen common criteria on a fine hex grid, rank candidates, expose restricting factors, rerun when boundaries or criteria change | Shortlist map, base/mitigation comparison, cell score with elevation and flood depths, site report. Candidate locations are indicative and names removed. Emphasis: repeatability, sources and moving from regional search to a specific parcel |
| [MSIG](https://pangeai.com/case-studies/msig): give underwriters a defensible property or road assessment | Public flood, terrain and infrastructure information; road slope, drainage and intersections. Exact dataset versions and scoring formula are not disclosed on this page | Separate property and road agents, spatial joins, scoring and reporting | Driver decomposition and visual evidence beside a score. Bars are explicitly schematic. Time-reduction figures are engagement claims, not an independently reproduced benchmark. Emphasis: a score an underwriter can explain and challenge |
| [OKI](https://pangeai.com/case-studies/oki): can buried fibre reveal individual traffic between roadside sensors? | OKI vibration returns, road geometry and structural context; probe, VICS and ETC systems explain the surrounding sensing gaps, not a public downloadable training set | Signal processing turns cable distance/time into located passes, speed, direction and class; characterise interference at bridges/tunnels | Movement and speed layers on real road geometry; raw-signal mechanism is schematic. Unresolved classifications remain possible. Emphasis: translating an existing signal into operationally useful information; the closing describes movement toward practical deployment, not proof of an autonomous safety system |
| [Wildfire fuels](https://pangeai.com/case-studies/wildfire): what fuel is actually around a critical site? | Government fuel/terrain maps, LANDFIRE FBFM40/DEM in the displayed AOI, field plots and USGS IntELiMon/Points2Pano scans; FastFuels is discussed as context | Construct a metre-scale volumetric fuel bed, carve roads, compare against held-out ground measurements and agency references, export simulator inputs offline | Terrain/voxel view, ground panorama comparison, uncertainty and separate evidence tiers. The page distinguishes its surface-fuel proxy from a fire-behaviour prediction. Emphasis: local validation across different ecosystems and visibility of uncertainty, including wide intervals |
| [Claims triage](https://pangeai.com/case-studies/claims-triage): which addresses need a field visit? | Address list and event footprint; before/after imagery. Listed public sources: NOAA NGS emergency aerials, Maxar Open Data and FEMA geospatial layers | Locate each parcel, compare imagery, return damage class plus reasoning in a workflow file | Three outcomes: apparent total loss, apparent partial damage, inconclusive. Illustrations are generated, not confidential client imagery. Described as a first live event with an anonymous administrator; no measured accuracy or field-visit reduction is supplied. Emphasis: evidence with abstention, leaving adjudication to the adjuster |

## Twenty-one shorter studies

These include workshop questions and anonymised examples. A named questioner is not evidence of a production contract. A caption describing a mechanism is not a measured validation result

| Study and question | Datasets/layers | Method | How shown; apparent emphasis |
|---|---|---|---|
| [Sakai](https://pangeai.com/case-studies/sakai): why do nearby insured sites differ? | NIED J-SHIS, MLIT A31/A49 zones, PLATEAU buildings, GSI Shinsui-Navi | Locate each building; intersect five perils; expose weights and seismic threshold | Two nearby assets score 9.0 and 3.7 of 18; source bands and editable weights accompany cards. Emphasis: preserving differences lost in postcode averages |
| [Factory footprints](https://pangeai.com/case-studies/mid-corporate-factories): what floods behind the plant's postal gate? | JRC GLOFAS flood depth, ASF Height Above Nearest Drainage (HAND), GHSL built surface | Sample the site polygon, weight by built surface; retain point fallback where no polygon exists | Gate-pin versus whole-footprint comparison. Emphasis: choosing geometry appropriate to the physical asset |
| [Panhandle farms](https://pangeai.com/case-studies/panhandle): how do hail, low ground, crops and fuel differ by field? | NOAA Storm Events, HAND, USDA Cropland Data Layer, LANDFIRE | Join site-local hail reports and field-level terrain/crop/fuel context | Per-site bands and county/field comparison. Emphasis: acknowledging sparse reports and missing flood mapping rather than treating absence as safety |
| [Nagano and other leveed sites](https://pangeai.com/case-studies/nagano): when does breach water reach each address? | GSI Shinsui-Navi maximum-scale breach simulations, MLIT river offices/zones | Find every reaching breach; report worst depth and earliest arrival separately | Eight reached sites, 22 breaches, arrivals 1–256 minutes. Emphasis: timing changes the decision even within one hazard-map category |
| [Mabi](https://pangeai.com/case-studies/mabi): how much water at this address? | GSI/MLIT simulated inundation depth and designated zones | Read depth and named scenario for the occupied cell | Address depth/band and surrounding collapse zones. Emphasis: a depth in metres supports floor-level decisions that a district colour cannot |
| [Aachen heating](https://pangeai.com/case-studies/aachen): where could district heating justify its trench? | Hotmaps, Zensus 2022, OSM streets, BKG VG250 | Divide annual heat demand by street length; apply common absolute cutoffs | Comparable municipal rankings and adjustable cutoffs in physical units. Emphasis: network cost context and rankings that do not change with map extent |
| [Biomethane](https://pangeai.com/case-studies/biomethane): which existing plants are upgrade candidates? | Marktstammdatenregister, SciGRID_gas, CORINE, BKG boundaries; feedstock criterion | Filter/rank plants by resources, built land and transmission-entry proximity | Shortlist with each candidate's weakest criterion. Emphasis: naming the next obstacle; unavailable distribution geometry is disclosed |
| [Desert baseline](https://pangeai.com/case-studies/desert-baseline): what changed before construction? | AlphaEarth annual embeddings, ESA WorldCover, ERA5-Land | Hold boundary fixed, difference years, rank changes, check weather context | Same land-cover class versus changed signature. Emphasis: an independent dated baseline and competing explanations |
| [Shaybah](https://pangeai.com/case-studies/shaybah): what appeared around a remote facility? | AlphaEarth 2017/2024, WorldCover | Difference annual signatures; attach surface class and rank inspection targets | Ranked change locations with dune migration as an alternative explanation. Emphasis: places to inspect, without claiming every change is construction |
| [Parcel surroundings](https://pangeai.com/case-studies/parcel-screening): is this parcel worth visiting? | WorldCover, GHSL, NASADEM slope, HydroRIVERS | Characterise a ring outside the polygon and nearest river context under fixed rules | Neighbourhood/edge comparison with source layers. Emphasis: repeatable screening across deals |
| [Tor Vergata](https://pangeai.com/case-studies/tor-vergata): what happened here last year? | AlphaEarth annual embeddings, Sentinel-2 L2A | Rank interannual change, then obtain before/after imagery for top cells | Ranked shortlist plus imagery; interpretation names the cause. Emphasis: separating detection from attribution; Argotec workshop session |
| [Peru disturbance](https://pangeai.com/case-studies/peru): where should an environmental team inspect first? | LGND monthly embeddings, H3 grid | Difference dates, flag scene-relative anomalies, connect cells and rank clusters | 963 flagged cells grouped into 207 clusters; maps and magnitude/z-score context. Mining remains a hypothesis. Emphasis: an actionable inspection unit instead of scattered detections |
| [Bottler water](https://pangeai.com/case-studies/bottler-water): can operations and disclosure use the same water evidence? | JRC Global Surface Water seasonality, GLOFAS flood depth, GHSL | Read drainage/site context and built-weighted water/flood information; attach publisher and date | Shared per-site record and seasonal context. Emphasis: one traceable reading for different teams |
| [Matera NDVI](https://pangeai.com/case-studies/matera-ndvi): what does “a 2025 vegetation map” mean? | Sentinel-2 L2A, MODIS vegetation composites | Fix city boundary, date or explicit composite rule, cloud selection and index resolution | Date-labelled map and contrasting seasonal examples. Emphasis: defining time before drawing a result; Planetek workshop request |
| [Kenya duration](https://pangeai.com/case-studies/kenya-flood-duration): how long did the last flood last? | GLOFAS daily discharge, JRC yearly water classification, event register | Identify event/reaches, set threshold, count consecutive exceedance days; annual water provides context | Discharge curve, threshold and duration. Emphasis: matching the temporal sampling to the question; modelled discharge is distinguished from observation |
| [Mannar tanks](https://pangeai.com/case-studies/mannar-tanks): how many reservoirs exist? | JRC Global Surface Water, WorldCover | Resolve district; threshold occurrence; group connected bodies; state size and seasonal rules | Inventory/count with thresholds beside it. Emphasis: an explicit definition of an object, rather than treating all water pixels as tanks |
| [Lake Albano](https://pangeai.com/case-studies/lake-albano): is the lake shrinking? | JRC Global Surface Water 1984–2021; gauge/altimetry and abstraction records identified as needed for further questions | Read dated shoreline/extent change; separate extent, level, volume and attribution | Cross-section and question-to-evidence table. Emphasis: steep banks make small area change compatible with large level change; no invented volume from shoreline alone |
| [Biebrza](https://pangeai.com/case-studies/biebrza): where might April burn scars be? | LGND March/April 2025 embeddings, Sentinel-2 L2A | Analyst chooses park boundary; rank monthly cell differences for inspection | 333 cells, 27 flagged, mapped cluster; burn is a hypothesis. Emphasis: explicit boundary choice and verification priorities; CloudFerro workshop question |
| [Arcachon](https://pangeai.com/case-studies/arcachon-scar): show the 2022 wildfire | MODIS MCD64A1, Sentinel-2 L2A including SWIR | Date fire coarsely, select usable pre/post passes, derive finer scar/severity | Coarse mask versus finer stand-edge severity. Emphasis: each sensor does its suitable job; Thales workshop request |
| [Amazon urbanisation](https://pangeai.com/case-studies/amazon-urban): how did towns grow over a decade? | GHSL epochs, AlphaEarth annual embeddings, ESA CCI annual land cover | Use statutory boundary and common built-up definition; map growth, use embeddings between epochs and cross-check | Corridor/edge growth patterns rather than only a regional total. Emphasis: comparable definitions across jurisdictions; INPE workshop question |
| [German forest](https://pangeai.com/case-studies/germany-forest): how much forest is there? | WorldCover, Hansen Global Forest Change, FAO definition; Bundeswaldinventur comparison | Total canopy under stated thresholds, subtract mapped loss, distinguish legal land use | Definition comparison including clear-felled land and city trees. Emphasis: disagreement can reflect different quantities, not a faulty calculation; Jülich workshop question |

## Product, guide and blog implications

All sources in this section read **2026-12-06**. These are product descriptions and essays; claims of speed or operational reach are not benchmarks of our implementation

| Source | What it adds to this comparison |
|---|---|
| [Product](https://pangeai.com/product), [real estate](https://pangeai.com/use-cases/real-estate), [insurance](https://pangeai.com/use-cases/insurance), [energy](https://pangeai.com/use-cases/energy) | Source-linked, repeatable asset assessments; explanation and next action beside the map. The industry example assets/numbers are explicitly illustrative. Energy highlights converging hazards and infrastructure consequences |
| Guide: [map](https://pangeai.com/guide/read-the-map), [team](https://pangeai.com/guide/how-geoffreys-team-works), [result](https://pangeai.com/guide/understand-the-result), [reuse](https://pangeai.com/guide/reuse-an-earlier-analysis) | Selected cells have imagery and values; task reviews have confidence labels; methodology is available as text and a flow graph; reusing an earlier method preserves comparability. These are public user guides, not a documented general-purpose API contract |
| [Integration Trap, 4 September](https://pangeai.com/blog/the-integration-trap-why-more-spatial-data-hasn-t-made-infrastructure-decisions-) | Join location, asset identity and time. Give reasoning, image interpretation and geospatial computation separate jobs. The useful dispatch is prioritised by consequences, not just detections |
| [Unlocking Earth Intelligence, 1 July](https://pangeai.com/blog/unlocking-earth-intelligence-with-ai-agents) | Agent interpretation/orchestration sits above deterministic transformations, aggregation and checks. This directly supports explaining the distinction between our planner orchestration, numerical solver and learned predictors |
| [Reykjavík eclipse, 13 August page date](https://pangeai.com/blog/forecasting-the-sky-over-a-593-year-event) | Weather, terrain, reachable roads and horizon geometry meet a deadline. Model disagreement can justify a region instead of a precise spot. The article also contains an 11 August internal dateline and forward-looking language, so it is not a verified after-event accuracy report |
| [Three Questions, 14 July](https://pangeai.com/blog/three-questions-three-hazards-one-agent) | Ordinary questions trigger boundary choice, dataset selection and a usable inventory or event map; complements the more detailed workshop studies above |
| [Insurance/world models, 27 March](https://pangeai.com/blog/grounding-ai-in-the-physical-world-the-next-frontier-for-insurance) | Model capability has to be connected to an actual workflow and property-level explanation, including change over time |
| [Services as Software, 15 May](https://pangeai.com/blog/from-saas-to-services-as-software), [Munich Security Conference, 15 February](https://pangeai.com/blog/4-signals-from-the-munich-security-conference-showing-geospatial-intelligence-is-the-next-frontier-at-the-top-table) | Business framing: accessible expertise and spatial decisions. These essays do not supply a new Seattle dataset or a validation protocol to copy |

## What we already have, and what is actually missing

Checked committed receipts in `data/calls/`, their saved paths in `data/toolkit/`, and the current source paths below. A downloaded layer, a displayed layer, a solver input and a validated decision are different states

The Seattle core is registered in [citybench.py](../../tools/citybench.py) and [hazards/cities.json](../../tools/hazards/cities.json), boundary ref `c5eb1ec14f218590`. Four finished core exports contain **23 distinct raster layers**, and each recorded file exists:

| Receipt / local record | Contents and current role |
|---|---|
| `8057e9fd01d762ba` — [record](../../data/calls/20261206T021012Z-export_grid-2dc372.json) | Population, built surface and seven hazard layers, 100 m exports; baseline, solver and scored comparisons |
| `708d7abb87db6deb` — [record](../../data/calls/20261206T021014Z-export_grid-bb0e24.json) | Land-cover shares and slope; receiving-ground restrictions |
| `9ea99f75ea2cd102` — [record](../../data/calls/20261206T025003Z-export_grid-b5bea0.json) | Solar/wind, elevation/slope, canopy, greenness, biomass and cooling degree days; energy/land/model studies plus some display-only fields |
| `965543ae744133ee` — [record](../../data/calls/20261206T025009Z-export_grid-315799.json) | RP10/RP100 river depth, land cover, water occurrence; these are already used, including lower-return-period flood playback |

Buildings are four tiled receipts in `hazards/cities.json`; roads, railways, power lines/plants, substations, waterways and protected areas also have saved feature exports. The original [toolkit inventory](toolkit-data-inventory.md) predates the city choice, so its missing-data list is not a current Seattle checklist

| Sponsor dataset/method | Our state, verified against paths | Reuse or gap |
|---|---|---|
| GHSL, WorldCover, terrain, water history, flood depths; BVE/Sky Blue/footprint studies | Already in the core exports and used by [citybench](../../tools/citybench.py), [rehousing](../../tools/rehousing.py), [designer](../../tools/designer.py) and [hazards](../../tools/hazards/README.md) | Show this existing chain. A square exported grid is adequate; changing to H3 adds no proof and risks changing aggregates |
| Lower flood return periods; Sky Blue/Mabi | Already used in [river_flood.py](../../tools/hazards/river_flood.py) and [flood_wave.py](../../tools/hazards/flood_wave.py), with saved outputs in `data/hazards/seattle/` | No new feature ticket needed. Say RP10/RP100/RP500 are separate scenarios; their visual sequence is not measured arrival time |
| Greenness / vegetation-index date; Matera | `greenness` is exported and listed in [the explorer catalogue](../../twin/src/catalogue.js), but it is not used by `energy.py`, `siting.py` or `scorecard.py` to decide placement | Small optional source-vintage diagnostic (#i202 below). The catalogue describes MODIS 2024 at 250 m, and the export receipt specifies MOD13Q1 annual median; it cannot establish street shade, 2026 canopy or cooling benefit |
| Coastal components; BVE/Sky Blue | `check_city` already gives the coastal inputs, consumed by [coast_flood.py](../../tools/hazards/coast_flood.py); existing Seattle `read_sites` records inspected use hazard layers or waterway distance | A project-point read of `sea_level_2100` and `storm_tide_rp1000` could expose local coverage/NoData explicitly. This is a supplemental check, not a missing coastal model or proof that a dike works |
| `building_height_100m` | No finished Seattle boundary/Seattle-box export of this layer found in this receipt audit; footprint heights already feed the city model | Low priority fallback. Do not present an older gridded mean as measured new-building height |
| Detailed local rainfall/drainage, dike engineering and asset surveys; BVE | Own [cloudburst and physical-water studies](seattle-simulations.md) exist; #i123 still owns lock connectivity/datum validation | BVE's Hamburg layers cannot be transplanted. Seattle survey/drainage evidence would be external data, not an extra hackathon toolkit band |
| LANDFIRE fuels and IntELiMon field checks; wildfire story | [wildfire_spread.py](../../tools/hazards/wildfire_spread.py) instead maps toolkit vegetation/canopy into a stochastic 2D model with assumed Seattle transfer. Its planting/firebreak treatment is explicitly a coarse stand-in | A local LANDFIRE/road-barrier comparison could improve future work, but no metre-scale fuel reconstruction or field validation is established here. Do not advertise the sponsor's evidence tier as ours |
| HAND, daily GLOFAS, JRC seasonality rather than occurrence; factory/Panhandle/Kenya/bottler | Not among the hackathon layer names in [the captured catalogue](pangeai-mcp.md). Toolkit `water_occurrence` is not seasonality or event duration | Potential external studies, not valid `export_grid` layer names. Request catalogue discovery through a signed-in Claude if desired; do not invent an MCP call or infer event timing from annual/long-term water |
| AlphaEarth/LGND change embeddings, Sentinel-2 NIR/SWIR; change studies | Toolkit scene tool gives true colour, not those embeddings/bands; #i36 and optional #i91 already record band/embedding work | No duplicate ticket or new account tonight. Existing satellite models are different experiments; index change and image classification need separate validation |
| NOAA NGS / Maxar / FEMA event evidence; claims story | Our NOAA water-level forecasts use a gauge time series, not NOAA NGS post-event aerials. Separate [damage/radar studies](../../hazard_ml/README.md) do not establish Seattle address-level post-event triage | A shared agency name is not shared evidence. Keep the bonus segmentation, functional classifier, damage experiment and forecast separate |
| Soil carbon, street heat, air quality, travel time, night lights | Captured `list_layers` marks these pending; [land-carbon](land-carbon.md) labels soil carbon as our sourced proxy | A Claude can refresh availability. No statement here that these have become live, and no use of a coarse proxy as a new measurement |

## Where our method differs

| Topic | Our checked implementation | Implication for the hand-in |
|---|---|---|
| Screening versus redesign | [solve_full](../../tools/rehousing.py) fixes population, enforces per-hazard resident/built-surface non-increase and receiving capacity, minimises normalised exposure, then departures and block-level resident-distance. [designer](../../tools/designer.py) applies current city/style restrictions | Our contribution is a constrained counterfactual plan, beyond an existing-asset screen. Explain the constraints and trade-offs; do not call an optimisation result a certified safe city. Block-level distance is not a household route |
| Geometry | The solver operates on 100 m cells and zone shares. [Building exposure](exposure-counter.md) and [functional exposure](seattle-functional-exposure.md) provide separate asset detail | A building click cannot increase the native resolution of a 1 km susceptibility class. Keep cell-scale planning and per-footprint evidence distinct |
| Scenario versus forecast | [river_flood](../../tools/hazards/river_flood.py) sequences static return-period maps; own physical simulations add assumed timing. [Seattle extreme water](../../hazard_ml/extreme_water/README.md) is a separate retrospective gauge-forecast experiment | A good gauge prediction does not predict the toolkit RP500 map or validate flood arrival/evacuation. Connect forecasts to explicitly assumed preparation times, with misses and false alerts beside average error |
| Learning and verification | The solver is numerical code, not a trained model. The learned image/forecast experiments have their own datasets and holdouts. [Rationale](../../tools/rationale.py) and [receipts](../../tools/results.py) connect decisions to computations | Describe orchestration, numerical calculation and learned inference separately. A reproducible receipt verifies lineage, not physical truth |
| Human decisions and unknowns | [Facility exposure](seattle-functional-exposure.md) retains unresolved facility fate; #i163 remains Felix's design-basis decision | Unassigned destinations, unverified capacity or absent data should stay visibly unresolved. Proposed recommendations here do not settle them |

The wildfire and claims stories make honest limits particularly recognisable. Our appropriate vocabulary is **toolkit-derived**, **own model on toolkit data**, **retrospective holdout**, **assumed design parameter**, **illustrative**, and **unresolved**. “Field-validated” requires relevant independent field evidence; passing numerical tests or replaying a receipt does not qualify

## Wording the README and pitch can use

Recommended wording by this session; no pitch timing, product promise or scene ownership is changed

| Adopt | Why it fits what we actually have | Boundary to say with it |
|---|---|---|
| “Show the drivers behind each placement” | Source-based rationale, explicit restrictions and counterfactual rule comparisons already exist | Current grid and native source resolutions apply |
| “Same boundary, same layers, today against the plan” | Repeated comparison against a fixed baseline | Own plan counts remain distinguishable from direct server answers |
| “A reproducible method, with sources and assumptions attached” | Code, layer receipts and own derived-number receipts | Reproducibility does not establish real-world protection |
| “What can the warning help us prepare in time?” | Exact-hour, held-out forecast/alert experiments include preparation assumptions | Averages do not establish extreme-event warning skill or evacuation success |
| “Unresolved—needs a local check” | Suitable for missing coverage, facility use, datum or engineering evidence | Do not turn NoData into a low-risk score |

Proposed brief spoken bridge, with no new numerical claim:

We ask where Seattle can house everyone while reducing exposure in every mapped worst case. The solver computes the trade-offs; the map lets you inspect the drivers and receipts. Separately, our forecasting experiments test whether warning comes early enough to prepare, including the misses and false alarms. Each result says what the data can support and what still needs a local check

This is consistent with the sponsor's separation of reasoning, perception and computation; it does not claim we reproduce Geoffrey's proprietary implementation. Avoid borrowing their time-saving percentages or naming our whole city “field-validated”

```mermaid
flowchart LR
  A[Question and city boundary] --> B[Toolkit layers and receipts]
  B --> C[Code: constraints and spatial calculations]
  C --> D[Today and proposed plan]
  D --> E[Maps, project drivers and limits]
  F[Gauge observations] --> G[Learned forecasts and held-out replay]
  G --> H[Lead time, misses and false alerts]
  H --> I[Explicit preparation assumptions]
```

The separate forecast branch is deliberate: it is not an input to the scored relocation counts

## Five small additions, with effort and touched files

Effort is this session's estimate of hands-on implementation time, not a measured runtime or a commitment. The last three remain unimplemented tickets; none adopts new sites, engineering policy or a new operational model

| Addition | Effort estimate | Files | State / acceptance |
|---|---|---|---|
| 1. Put the computation/evidence distinction before the README's result tables | 15–20 min | `README.md`, this research note | **Implemented, docs only**: short method paragraph, evidence labels, native-resolution caveat and links |
| 2. Give pitch preparation a sponsor-compatible bridge and method flow | 10–15 min | This note; pitch owner may later reuse it in `docs/pitch-script.md` | **Implemented, docs only** above; no change to the owner's script or film |
| 3. Recheck the adopted plan's sampled new-home polygons and one project-point coastal breakdown | 20–40 min, plus toolkit latency | `data/calls/`, `data/server-check/`, `docs/design/seattle/server-check.md`; extend `tools/server_check.py` only if freshness needs it | **Filed #i203**; coordinate after #i184, use current geometry and hash, retain historical sample, report disagreement and NoData |
| 4. Expose compact placement evidence for the four existing Smart systems | 45–75 min for a static report; UI integration separate | Possible `tools/project_evidence.py`, `data/design/seattle/project-evidence.json`, `docs/design/seattle/project-evidence.md`, README index; final paths belong to #i193's owner | **Already filed as #i193** by the concurrent audit; reused instead of duplicating it. Power, transport, shade and shelter each need a placed example with geometry scale, driver, threshold, receipt, evidence label and unresolved next check. Optional #i89 remains separate |
| 5. Explain the unused analytical role and vintage of downloaded greenness | 30–45 min | Proposed `tools/experiments/greenness_context.py`, `data/design/seattle/greenness-context.json`, `docs/design/seattle/greenness-context.md`, README index | **Filed #i202**; source-grid/coverage diagnostic for today's, receiving and emptied ground with area-weighting, NoData and resolution. No street-shade/cooling claim or solver change |

For the remaining external datasets, prioritise evidence need over similarity to a sponsor screenshot. HAND/LANDFIRE/embeddings could support later work, but their acquisition and validation would exceed these small additions. Existing #i36, #i91, #i123, #i163 and the audit's #i193 retain their ownership and scope; this research does not reopen them or change teammates' areas

## Calls for a signed-in Claude session

**Requests only—none executed here.** Use live schemas before calling; the argument names below are checked against [the captured toolkit schemas](pangeai-mcp.md). Log full answers and `call_id`, download any returned files immediately. Layer availability is the captured 5 December state until refreshed

1. Refresh `list_layers` for `group: "hazard"`, `"land"`, `"climate"` and `"people"` only if a proposed addition needs a current availability check. A pending layer is not a valid input merely because its name exists
2. For #i203, run `uv run python tools/server_check.py --city seattle --style compact_sponge --sites` against the current plan. Give that actual output to `read_sites` as `sites`, with `layers: ["flood_river", "flood_coast", "landslide", "liquefaction", "wildfire"]`, `boundary_ref: "c5eb1ec14f218590"`, initially `offset: 0`. Continue from returned `next_offset`, not an assumed batch size. After logging, rerun the existing checker. This checks sampled ground, not proposed population from `read_sites`' baseline totals
3. Supplemental coastal component check at the existing Rain Grove design anchor (coordinate source: [model research](seattle-2080-model.md#rain-grove-in-sodo)):

   ```json
   {
     "layers": ["sea_level_2100", "storm_tide_rp1000", "flood_coast", "elevation", "water_occurrence"],
     "sites": [{"id": "rain-grove-design-anchor", "type": "Feature", "geometry": {"type": "Point", "coordinates": [-122.325996, 47.583134]}}],
     "boundary_ref": "c5eb1ec14f218590",
     "offset": 0
   }
   ```

   Read source datum and coverage caveats before comparing height and level. The anchor is a design location, not an occupied building or a newly chosen project. No value is predicted here
4. No new `export_grid` is needed for #i202: reuse the `greenness` band in receipt `9ea99f75ea2cd102`. If the file is actually unavailable in the acting checkout, recover the committed file; a fallback fresh export would be `export_grid` with `area: {"shapes_ref": "c5eb1ec14f218590"}`, `layers: ["greenness"]`, `cell_m: 100`. State that an export at 100 m does not sharpen the 250 m source
5. HAND, LANDFIRE, daily GLOFAS, JRC seasonality, AlphaEarth and LGND are **not** known hackathon layer identifiers. If pursuing external discovery, the connected Claude may inspect the live `search_datasets` schema and search those names, then inspect any matched dataset's terms, vintage and coverage. This note supplies no fabricated argument schema or promise of access. No `start_analysis`, new account, paid imagery or new credentials is requested

The current-shapes save/read-back is already claimed under #i184. Its owner should finish that chain; this note does not request a parallel `save_shapes` upload
