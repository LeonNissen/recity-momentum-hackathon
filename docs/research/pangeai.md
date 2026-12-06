# PangeAI: what they build and value

Source: pangeai.com, read in the browser on 5 December 2026. All 58 sitemap pages plus the unlisted `/product` page and the trust center (`trust.pangeai.com`). Full text: [pangeai-site-full-text.md](pangeai-site-full-text.md).

The site has no hackathon page: `/hackathon` and `/momentum` return 404, the sitemap and the news page do not mention the event, and two web searches found nothing public. pangeai.com shows no public API, SDK or signup; access is "early access, by invitation". The challenge website with the spec and the MCP server is a separate site whose URL is not linked from pangeai.com; what the team read from it is in [challenge-brief.md](../challenge-brief.md).

## Product

- "Geoffrey", an AI agent platform for earth data: a plain-language question about a place is answered with a map and every source shown
- A team of agents (lead, analyst, reviewers, verifier) plans, analyses and checks each other's work; each task carries a confidence label ("High confidence", "Revised after review")
- Results arrive as cards: analysis (summary, findings, numbers), methodology (text and as a flow graph of inputs, steps, outputs), tables, charts, suggested follow-up questions
- Maps are hexagon grids (H3); every cell is scored and explainable
- Stated design rule (blog "The Integration Trap"): a language model does the reasoning, a vision model reads imagery, a specialised geospatial engine does the computation. "Projects become expensive and unreliable at the point where one of these is asked to do another's job"
- Workflows are saved, re-run on a schedule and "reproducible months later"
- Product page claims: 90%+ less time to an answer, 10x more sites screened per analyst, 100% of findings traceable to source data and models
- SOC 2, on-premise and sovereign deployment for defence and regulated industries

## Company

- Stanford-based, co-founded by Johanna von der Leyen (CEO, on our jury) and Marek Miltner
- Out of stealth in December 2025 with a $1M round; "best tech to address Nature Finance" at the Lindau Nobel Laureate Meetings, August 2025
- Customers named: MSIG (insurer, Japan), OKI (expressway sensing, Japan), BVE (housing cooperative, Hamburg), Sky Blue Impact (data center sites), a US claims administrator, US Department of Defense prize challenge (wildfire fuel)
- Sectors: insurance, energy and infrastructure, real estate, mining, agriculture, defence and government
- ESA workshop, June 2026: ESA, Thales, CloudFerro, INPE, Planetek, Argotec, Jülich each asked Geoffrey their own question; most short case studies come from there

## What every case study repeats

These six points appear in almost every one of the 27 case studies. They are the best evidence we have of what the jury values.

| Principle | How the site says it |
|---|---|
| Per asset, not per district | "Ground conditions do not follow a postcode". Postcode, county and district averages are named as the failure in at least six studies |
| A score never comes alone | "A risk score is only worth what its explanation is worth". Every score shows its drivers, the weakest criterion is named per candidate |
| Every number has a source | Each figure names its dataset, publisher, resolution and limits; "100% of figures traced to a named source" |
| Honest about uncertainty | Three evidence tiers (independently verified, field-validated, well-founded estimate). An uncertainty band wider than the value is shown, not hidden. Change is reported "as a hypothesis, not a classification" |
| Thresholds on screen | Weights and cutoffs are visible and changeable; "change one and the ranking moves in front of you". "A count under stated rules is worth more than a count" |
| Output is a decision | Ranked shortlists, dispatch order, "which building first", never a raw layer or a flat list. Ranking by consequence (asset age, hospitals nearby, critical customers) |

Three more that matter for a city design:

- Compound hazards at one address: five perils read against the same building (Sakai), flood plus heavy rain plus storm surge at one site (BVE)
- Time, not only depth: levee-breach water arrives after 1 minute at one site and 256 minutes at another, both in the same band on the published map (Nagano). Flood duration in days (Kenya)
- Mitigation is modelled, not asserted: Sky Blue shows suitability "base case" against "with flood mitigation" on the same hex grid, each cell 0 to 100

## Case studies most relevant to our challenge

| Study | What was done | Useful for us |
|---|---|---|
| Sky Blue Impact (data center siting) | Hex grid of about 0.0021 km² per cell, 10+ layers, each cell scored 0 to 100. 5 m elevation screen, 100- and 500-year river flood depth, sea-level exposure. Before and after flood mitigation | Closest to "where do shelters, hospitals, solar parks go". Same method: score every cell, show drivers, rerun with mitigation |
| BVE (Hamburg housing) | Surface-water flow paths down streets, where water collects, elevation profile. Per-building report: heavy rain High, storm surge Medium, ground height 1.4 m, each with source | Pluvial flood per building in a real city, plus exposure over time |
| Sakai (Japan) | 39 assets, five perils (storm surge, river flood, building collapse, levee breach, earthquake). Two assets 1.4 km apart score 9.0 and 3.7 of 18. Weights in their own tab | Multi-hazard index per building with editable weights |
| Nagano levee arrival | 22 modelled breaches, 8 sites, worst depth and earliest arrival per address | Evacuation time and shelter reachability |
| Mabi | Depth in metres per address instead of a colour band; "a ground floor and a first floor are different decisions" | Depth decides the design measure per building |
| Factory footprints | Reading over the whole footprint weighted by built surface, not one geocoded point | Critical facilities are polygons, not pins |
| Aachen district heating | Every German municipality ranked by heat demand per metre of trench, fixed absolute cutoffs that the planner can move | "Supplied" city: infrastructure cost per metre, not demand alone |
| Biomethane siting | 19,620 units filtered to 4,637, weakest criterion named per plant | Siting energy assets with the blocking factor named |
| Wildfire fuel model (US DoD) | 1 m³ fuel voxels over real terrain, roads carved in as firebreaks, runs offline, exports to fire simulators, validated at four sites without per-site tuning | Coarse rasters hide the barriers that matter; validate against ground truth |
| Claims triage | Each address classified total loss, partial, or "inconclusive, send someone" | An honest third class instead of a forced answer |
| Integration Trap blog (thermal pilot) | Anomalies ranked by asset age, proximity to hospitals, customer criticality | Prioritise by consequence |

The remaining studies (Panhandle hail, desert baseline, Shaybah, parcel screening, Tor Vergata, Peru, bottler water, Matera NDVI, Kenya flood duration, Mannar tanks, Lake Albano, Biebrza, Arcachon, Amazon urbanisation, Germany forest, OKI fibre sensing, MSIG) follow the same principles; see the full text.

## Open data sources they name

| Area | Sources |
|---|---|
| River flood | JRC GLOFAS flood hazard by return period and daily discharge (Copernicus), FEMA flood maps, GSI Shinsui-Navi levee-breach simulations and MLIT designated zones (Japan) |
| Terrain and drainage | Copernicus DEM, NASADEM, Height Above Nearest Drainage (Alaska Satellite Facility), HydroRIVERS |
| Surface water | JRC Global Surface Water 1984 to 2021, JRC yearly classification |
| Sea level | IPCC AR6 sea-level projections |
| Earthquake | J-SHIS national seismic hazard model (NIED, Japan) |
| Buildings and settlement | PLATEAU 3D city models (Japan), JRC Global Human Settlement Layer, OpenStreetMap, German 2022 census |
| Land cover and change | ESA WorldCover 10 m, ESA CCI Land Cover, CORINE, AlphaEarth annual embeddings (Google DeepMind), LGND monthly embeddings, Sentinel-2, MODIS, Hansen Global Forest Change |
| Fire | LANDFIRE fuel models, MODIS MCD64A1 burned area, FastFuels |
| Weather and hail | ERA5-Land, NOAA Storm Events |
| Energy | Hotmaps heat demand density, Marktstammdatenregister, SciGRID_gas |
| Disaster imagery | NOAA NGS Emergency Response Imagery, Maxar Open Data, FEMA Geospatial Resource Center |

For a US city the directly usable ones are FEMA flood maps, Height Above Nearest Drainage, GLOFAS, Global Surface Water, GHSL, OpenStreetMap, LANDFIRE, NOAA Storm Events and IPCC AR6 sea level.

## Our reading (interpretation, not from the site)

What would look like PangeAI's own work to this jury:

1. A hex grid over a real city, every cell scored per hazard from named open datasets
2. Each placed facility (shelter, hospital, solar park) with a card: score, drivers, weakest criterion, source per number
3. A before and after: hazard switched on against the base layout and against our design, on the same grid
4. Time in the result: when water arrives, how long it stays, who reaches a shelter in time
5. Deterministic code for hazard and scoring, agents only for orchestration and explanation, and the split stated plainly
6. Weights and thresholds on screen, movable live in the pitch
7. Stated limits: which layer is coarse, what is modelled and not measured

Weighting caveat: the challenge website (as heard) gives Looks 40% and Hazard-proof 30%, so the points above earn the hazard and "beyond" share and credibility with the jury, while the 3D fly-through carries the largest block.

What would look like the opposite: an LLM-generated city with no traceable data, one aggregate "resilience score" without drivers, district-level averages, a claim of safety with no uncertainty.
