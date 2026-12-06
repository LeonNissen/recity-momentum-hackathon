# Literature, December 2024 to December 2026, clustered

Ticket #i20, 5 December 2026. Felix: "welche studien wurden in den letzten 2 jahren zu dem thema veröffentlicht. mach das mal mit research agents und analysier und gib mir clustering."

94 studies in 13 clusters. Five research agents searched one sub-field each; the clusters below regroup their finds by what a study does. The doc is city-neutral: no city is decided (#i2).

## How this was checked

- Every study was opened by an agent on its own record: the arXiv abstract page, or the OpenAlex or Crossref record of its DOI. Nothing is cited from memory
- All 53 arXiv IDs and all 41 DOIs were then resolved a second time by script on 5 December 2026 (arXiv API, OpenAlex). All 94 resolved, and title, first author and date matched
- **Findings come from abstracts, not full texts.** A number below is what the abstract states. Two rows are metadata only and say so
- "Code" names a link only when the paper's own page states one. "–" means not stated there, not that none exists
- **No number here is a toolkit number.** A literature figure used in the twin is an assumption with a citation, shown as such, never a measured value of our city ([EVID-1], and the brief's rule that one made-up number zeroes a category)
- Repos and tools are covered in [open-source-solutions.md](open-source-solutions.md); this doc lists papers and does not repeat that search

## The clusters

| # | Cluster | Studies | Key papers | State of the art | Helps | Code or data | What we can lift this weekend |
|---|---|---|---|---|---|---|---|
| 1 | GIS agents that call tools, and their benchmarks | 8 | GeoBenchX, GeoAgentBench, Earth-Agent, GISclaw | LLM plus a fixed, typed tool set is the standard. Benchmarks now score tool choice and parameter accuracy, not only the answer. One agent beat a two-agent pipeline (GISclaw) | Smart, the tool-call log | GeoBenchX, Earth-Agent public | About 20 typed tools with a refusal path; ten test prompts against our own pipeline; step-by-step trajectory logging |
| 2 | LLM agents for disaster response | 3 | DisasterBench, Urban flood H-J, Wildfire geospatial awareness | Agents are grounded by feeding real topology, rainfall and infrastructure data. Similar-looking tools get confused | Smart, Hazard-proof | DisasterBench public | Distinct tool names with a one-line purpose each, so river flood and coastal flood are never mixed up |
| 3 | LLM planning agents and generative land-use plans | 11 | Intelli-Planner, LiPUP-MA, USTBench, Urban agents survey | Loop of propose, simulate residents, judge, revise. Plans scored on service, ecology, economy, equity. LLMs are weak at long-horizon planning (USTBench) | Flair, Sustainable | UrbanLLaVA and two paper lists public | A visible propose, score, revise loop with our exposure counts as the score; keep plans short and checked |
| 4 | 3D city generation from satellite images or footprints | 9 | UrbanWorld2.0, Sat2RealCity, Skyfall-GS, GS4City | Two lines: satellite or map to a 3D scene (Gaussian splats, voxels), and agents that write city programs. Mostly project pages, little released code | Flair | UrbanWorld2.0, GS4City public | Not the models. The idea: one building per footprint, extruded in the browser, each with its own identity to click |
| 5 | Hazard digital twins and world models of real cities | 3 (plus Seoul World Model 2) | FlowsDT, Hazard-Responsive Digital Twin, Seoul World Model 1 | Twins simulate and analyse; they do not generate appearance. World models give video, not numbers | Flair, Hazard-proof | – | Flood layers per return period, and intervention against baseline, as the pattern for the hazard switch |
| 6 | Exposure counts and growth into hazard zones | 10 | Rogers 2025, Tiggeloven 2026, Ferrer 2025, Olagunju 2026 | Global counts at building or 1 km level, mostly one hazard at a time. Where people live drives future flood exposure more than climate does (about 77% against 21%, Rogers) | Hazard-proof | – | The argument for moving homes instead of only defending; a count of extreme hazards per cell to rank zones to empty |
| 7 | Limits of global hazard data at city scale | 6 | Goulart 2026, Prebiračević 2026, Sun 2026, Barbosa 2026 | Global flood products agree on a site's exposure only 11 to 33% of the time. The 30 m elevation model is off by about 1.5 m in a flat coastal city. Footprint source moves wildfire-interface area by 73% | "Counts toward proof", all categories | One dataset DOI | A cited paragraph on the limits of the river flood map, the elevation model and the footprints |
| 8 | Relocation, buy-outs and shelter siting | 6 | Cai 2026, Zhou 2026, Lauer 2026, Tang and Osaragi 2024 | Mostly equity and governance. Buy-out land turned green cuts runoff and losses in one model. Shelter siting is an optimisation literature. Nothing couples relocation to exposure counts | Hazard-proof, Smart, Flair | – | Shelter model on safe ground (cost, distance, unmet demand); "move, then green the zone" with a citation |
| 9 | Earth-observation foundation models, embeddings and benchmarks | 12 | TESSERA, AlphaEarth, TerraMind, PANGAEA | No model wins everywhere. Free global 10 m embeddings exist. A plain U-Net stays competitive | Bonus | TESSERA, PANGAEA public; TerraMind and Prithvi weights open | Small classifier on ready-made 10 m embeddings with open building labels: no pretraining, no large GPU |
| 10 | Buildings and exposure from imagery | 6 | xBD-S12, GlobalBuildingAtlas, TEMPO, LoRA for burned areas | At 10 m, work is at density level, not footprints. Foundation models add little over a U-Net in two tests. Low-rank fine-tuning generalises best in one | Bonus | xBD-S12 public | Target "built-up or not per cell in the zone", not footprints; U-Net baseline next to any foundation model |
| 11 | Urban heat: trees, roofs, cooling energy | 7 | Zaerpour 2025, Smith 2025, Kamath 2026, Bertassello 2026 | Cooling is quantified per unit of canopy and roof. City-wide roof effects are small once realistic roof area is used; trees cool locally | Smart | – | A canopy rule of thumb and the 3-30-300 rule to place trees, cited as literature |
| 12 | Renewable siting and future cooling load | 7 | Zhang 2025, Jin 2026, Khan 2026, Williams 2026 | Rooftop solar potential is mapped globally from footprints. Only about 42% of technical potential is economic. Cooling papers are global or national | Sustainable, Smart | – | A conservative factor on any footprint-based rooftop solar estimate |
| 13 | Nature-based flood protection, carbon, trade-offs | 6 | Dobkowitz 2026, Adnan 2026, Lan 2025, Sadat-Noori 2025 | Benefit of green infrastructure falls as storms grow. Coastal nature-based protection depends on context. Timber stores carbon | Sustainable, Flair | – | An honest limit on wetland and park claims; timber for the new homes |

## The five most useful for us

| Study | Why |
|---|---|
| **Goulart et al. 2026**, with Prebiračević 2026 and Sun et al. 2026 (cluster 7) | The brief says naming the data's limits "counts toward proof". These put numbers on exactly our layers: global flood maps including the JRC one, and the Copernicus 30 m elevation model |
| **Rogers et al. 2025** (cluster 6) | A Nature Communications result that where people live matters more than climate for future flood exposure. It is the scientific case for a design that scores by location |
| **Cai et al. 2026** (cluster 8) | The closest study to our core move: bought-out flood land turned into green infrastructure, with a modelled effect on runoff and losses |
| **TESSERA, Feng et al. 2025** (cluster 9) | Free global 10 m embeddings with code and weights. The cheapest route to the +10 bonus: a small classifier, no pretraining |
| **Zaerpour et al. 2025** (cluster 11) | A measured rule for trees and air temperature (+10% canopy, −0.8 °C). Heat cannot be scored by moving people, so shade needs a cited reason for where it goes |

Next in line: Earth-Agent (the published design closest to an agent calling Earth-observation tools over MCP), GeoBenchX (how to test a tool set), Tang and Osaragi 2024 (shelter siting), xBD-S12 (what 10 m imagery can and cannot resolve).

## What the literature does not have

Each is a gap in what these searches found, about ten searches per sub-field, not proof that nothing exists.

- **No study joins hazard zones, a redesign and a 3D fly-through in one system.** Planning agents have no twin, twins have no redesign, city generators have no hazard. That combination is what we build
- No 2025 or 2026 paper reports building footprints at 10 m from a foundation model. Expect cell-level "built-up" finds, not outlines
- No paper on detecting new construction or parks at 10 m
- No city-scale method for cooling demand in 2041 to 2060
- No recent validation of the global liquefaction map or the GEM seismic map
- Multi-hazard studies are rare, and very few treat hazards interacting (De Ridder et al. 2026)
- Relocation research is about equity and process. None optimises where people go against exposure counts

## Cluster 1: GIS agents that call tools, and their benchmarks

| Study | Authors | Date | Venue | Link | What it does | Code |
|---|---|---|---|---|---|---|
| GeoBenchX | Krechetova, Kochedykov | Mar 2025 | arXiv preprint | [2503.18129](https://arxiv.org/abs/2503.18129) | Benchmarks 8 commercial LLMs as agents with 23 geospatial functions on multi-step tasks, including unsolvable ones the agent should refuse | [repo](https://github.com/Solirinai/GeoBenchX) |
| GeoAnalystBench | Zhang, Gao, Wei, et al. | Sep 2025 | arXiv; journal reference Transactions in GIS 2025 | [2509.05881](https://arxiv.org/abs/2509.05881) | 50 expert-validated geoprocessing tasks; scores workflow validity and code quality | – |
| GeoJSON Agents | Luo, Lin, Xu, et al. | Sep 2025 | arXiv preprint | [2509.08863](https://arxiv.org/abs/2509.08863) | Function calling against code generation on 70 tasks: generated code 97.14% accurate, function calling more stable | – |
| GISclaw | Han, Lee, Shim, et al. | Mar 2026 | arXiv preprint | [2603.26845](https://arxiv.org/abs/2603.26845) | End-to-end GIS agent in Python; a single agent beat a dual-agent pipeline on cloud models | Called open source, no link on the page |
| GeoAgentBench | Yu, Yang, Hou, et al. | Apr 2026 | arXiv preprint | [2604.13888](https://arxiv.org/abs/2604.13888) | Sandbox benchmark, 117 tools and 53 tasks, with a parameter-accuracy metric and a plan-and-react agent | – |
| Earth-Agent | Feng, Lv, Ye, et al. | Sep 2025 | ICLR 2026 | [2509.23141](https://arxiv.org/abs/2509.23141) | Earth-observation agent over MCP-based tools for colour and spectral data; benchmark of 248 tasks | [repo](https://github.com/opendatalab/Earth-Agent) |
| EarthAgent, GeoPlan-bench | Li, Wang, Wang, et al. | Nov 2025 | arXiv preprint | [2511.17198](https://arxiv.org/abs/2511.17198) | Hierarchical task abstraction for multi-agent geospatial planning, with a planning benchmark | [project page](https://earth-insights.github.io/EarthAgent) |
| UrbanDS | Zhou, Yu, Lin, et al. | Jul 2026 | arXiv preprint | [2607.26724](https://arxiv.org/abs/2607.26724) | Multi-agent system that organises urban datasets into a graph of reusable skills; deployed in Wuhan | – |

## Cluster 2: LLM agents for disaster response

| Study | Authors | Date | Venue | Link | What it does | Code |
|---|---|---|---|---|---|---|
| DisasterBench | Chen, Yin, Zhang, et al. | May 2026 | arXiv preprint | [2605.27957](https://arxiv.org/abs/2605.27957) | Benchmarks LLM planning over similar-looking disaster-response tools; metric finds the earliest error in a plan | [repo](https://github.com/TamuChen18/DisasterBench_Open) |
| Urban flood H-J | Ji, Xue, Wang, et al. | Aug 2025 | arXiv preprint | [2508.14654](https://arxiv.org/abs/2508.14654) | Hierarchical multi-agent LLM with a knowledge graph for flood emergency scheduling on real topology and rainfall; beats rule-based and RL baselines | – |
| Wildfire geospatial awareness | Chen, Li, Ma, et al. | Oct 2025 | arXiv preprint | [2510.12061](https://arxiv.org/abs/2510.12061) | A layer that feeds infrastructure, demographic, terrain and weather data to an agent so its resource advice is grounded | – |

## Cluster 3: LLM planning agents and generative land-use plans

| Study | Authors | Date | Venue | Link | What it does | Code |
|---|---|---|---|---|---|---|
| LiPUP-MA | Ni, Wang, Song, Liu | Dec 2024 | arXiv preprint | [2412.20505](https://arxiv.org/abs/2412.20505) | Simulated residents live in a plan and give feedback; a multi-agent system revises the plan | – |
| Intelli-Planner | Yong, Sun, Wang, Zhou | Jan 2026 | The Web Conference 2026 | [2601.21212](https://arxiv.org/abs/2601.21212) | Deep RL plus LLM stakeholders that score functional-area plans on service, ecology, economy and equity | – |
| Adaptive Urban Planning | Singla, Singh, Gupta, Garg | Dec 2024 | arXiv preprint | [2412.15349](https://arxiv.org/abs/2412.15349) | Deterministic solver for basic infrastructure, four regional LLM planners and a master planner; three Indian cities | – |
| Towards Urban Planning AI Agent | Liu, Zhe, Peng, et al. | Jul 2025 | arXiv; under review at SIGKDD Explorations | [2507.14730](https://arxiv.org/abs/2507.14730) | Perspective paper: an agentic planner that combines agentic AI with participatory urbanism | – |
| Generative AI for Urban Design | He, Liang, Wang, et al. | May 2025 | arXiv preprint | [2505.24260](https://arxiv.org/abs/2505.24260) | Three stages (roads and land use, building layout, detail) with diffusion drafts and human review | – |
| Generative AI for Urban Planning | Wang, Liang, Zheng, et al. | May 2025 | arXiv preprint | [2505.08833](https://arxiv.org/abs/2505.08833) | Diffusion model renders satellite-style images from land use and infrastructure; three US cities | – |
| City Models: Past, Present and Future | Ritter, Herzog, Rothermel, et al. | Mar 2025 | arXiv preprint | [2503.09237](https://arxiv.org/abs/2503.09237) | Survey of urban models and how generative AI could extend them | – |
| USTBench | Lai, Ning, Yuan, et al. | May 2025 | arXiv preprint | [2505.17572](https://arxiv.org/abs/2505.17572) | 62,466 questions on understanding, forecasting, planning and reflection; LLMs struggle with long-horizon planning | – |
| UrbanLLaVA | Feng, Wang, Liu, et al. | Jun 2025 | ICCV 2025 | [2506.23219](https://arxiv.org/abs/2506.23219) | Multimodal LLM for urban data with staged training; beats open and proprietary models in three cities | [repo](https://github.com/tsinghua-fib-lab/UrbanLLaVA) |
| Urban agents survey | Han, Ning, Yuan, et al. | Jul 2025 | arXiv preprint | [2507.00914](https://arxiv.org/abs/2507.00914) | Defines LLM urban agents; reviews workflows, five application areas, trust and evaluation | [paper list](https://github.com/usail-hkust/Awesome-Urban-LLM-Agents) |
| Urban computing with LLMs | Li, Xia, Ren, et al. | Apr 2025 | ACM TIST 2025 | [2504.02009](https://arxiv.org/abs/2504.02009) | Survey of LLMs in transport, public safety and environment, with datasets and tools | [paper list](https://github.com/HKUDS/Awesome-LLM4Urban-Papers) |

## Cluster 4: 3D city generation from satellite images or footprints

| Study | Authors | Date | Venue | Link | What it does | Code |
|---|---|---|---|---|---|---|
| UrbanWorld2.0 | Wang, Zheng, Shang, et al. | Nov 2025 | ACM MM 2026 | [2511.18005](https://arxiv.org/abs/2511.18005) | Multimodal agent framework with self-reflection generates city-scale 3D aligned with real-world data | [repo](https://github.com/tsinghua-fib-lab/UrbanWorld2.0) |
| CityGenAgent | Liu, Tang, Wu, et al. | Feb 2026 | arXiv preprint | [2602.05362](https://arxiv.org/abs/2602.05362) | Text-driven block and building programs build a 3D city; trained with supervision, then RL | – |
| CityDreamer4D | Xie, Chen, Hong, Liu | Jan 2025 | IEEE TPAMI | [2501.08983](https://arxiv.org/abs/2501.08983) | Separates moving vehicles from static buildings and roads to generate unbounded 4D cities | Project page only |
| Sat2City | Hua, Jiang, Chen, Zhao | Jul 2025 | ICCV 2025 | [2507.04403](https://arxiv.org/abs/2507.04403) | 3D city structure from one satellite image, with sparse voxels and cascaded latent diffusion | – |
| Sat2RealCity | Wang, Kang, Wu, Shi | Nov 2025 | arXiv preprint | [2511.11470](https://arxiv.org/abs/2511.11470) | Generates each building as its own 3D object and places it at its OpenStreetMap coordinates | – |
| Skyfall-GS | Lee, Liu, Tsai, et al. | Oct 2025 | ECCV 2026 | [2510.15869](https://arxiv.org/abs/2510.15869) | Explorable city-block scenes from satellite views: coarse geometry plus diffusion texture | Project page only |
| EarthCrafter | Liu, Cao, Yu, et al. | Jul 2025 | arXiv preprint | [2507.16535](https://arxiv.org/abs/2507.16535) | Aerial 3D dataset and a latent diffusion model for large-scale terrain | Repo announced, release pending |
| ABot-Earth 0.5 | Qian, Ouyang, Sun, et al. | Jun 2026 | arXiv preprint | [2606.09967](https://arxiv.org/abs/2606.09967) | Generative Gaussian-splat model that builds urban scenes from satellite imagery alone | Project page only |
| GS4City | Zhang, Zhu, Wysocki, et al. | Apr 2026 | arXiv preprint | [2604.11401](https://arxiv.org/abs/2604.11401) | City-model building priors give each Gaussian an identity: searchable, structure-aware splat scenes | [repo](https://github.com/Jinyzzz/GS4City) |

## Cluster 5: Hazard digital twins and world models of real cities

Seoul World Model 2 (arXiv 2612.05086) belongs here and has its own doc: [seoul-world-model-2.md](seoul-world-model-2.md).

| Study | Authors | Date | Venue | Link | What it does | Code |
|---|---|---|---|---|---|---|
| FlowsDT | Mandal, Zou, Wadhwa, et al. | Jul 2025 | arXiv; related article in Computers, Environment and Urban Systems | [2507.08850](https://arxiv.org/abs/2507.08850) | Digital twin of Galveston with coupled 1D and 2D hydrodynamics; street-level flooding at 2- to 100-year return periods | – |
| Hazard-Responsive Digital Twin | Shen, Zhou | Oct 2025 | Sustainable Cities and Society 144 (2026) | [2510.22941](https://arxiv.org/abs/2510.22941) | Twin of a synthetic city; models heat and hazard cascades and compares interventions | – |
| Seoul World Model 1 | Seo, Choi, Kwon, et al. | Mar 2026 | arXiv preprint | [2603.15583](https://arxiv.org/abs/2603.15583) | Long-horizon city video grounded in retrieved real street-view imagery | Project page only |

## Cluster 6: Exposure counts and growth into hazard zones

| Study | Authors | Date | Venue | Link | What it does and finds | Code |
|---|---|---|---|---|---|---|
| Multi-hazard exposure and vulnerable populations | Tiggeloven, Stolte, Claassen, et al. | May 2026 | Communications Earth & Environment | [doi](https://doi.org/10.1038/s43247-026-03652-3) | Hazard co-occurrence overlaid on population, 2004 to 2017: 84% of people exposed to multiple hazards | – |
| Large landslides in cities | Ferrer, Moroz, Yüksel, et al. | Jul 2025 | Geophysical Research Letters | [doi](https://doi.org/10.1029/2025GL115170) | 1,085 inhabited large landslides in 129 cities hold at least 0.5 million people; built-up area on them doubled 1985 to 2015 | – |
| Future urban area and exposure (2UP) | Koomen, Jacobs-Crisioni, Andrée, et al. | Jan 2026 | Earth's Future | [doi](https://doi.org/10.1029/2025EF006132) | Downscales population projections to about 1 km and overlays river flood and landslide: growth in hazard-prone areas outpaces safe areas | – |
| Climate and population in global flood exposure | Rogers, Maneta, Sain, et al. | Feb 2025 | Nature Communications | [doi](https://doi.org/10.1038/s41467-025-56654-8) | People in 100-year flood zones rise from about 1.6 to 1.9 billion by 2100; about 77% of the rise is population change, about 21% climate | Supporting data exists, link not read |
| Buildings and long-term sea-level rise | Willard-Stepan, Gomez, Cardille, et al. | Aug 2025 | npj Urban Sustainability | [doi](https://doi.org/10.1038/s42949-025-00259-z) | Of 840 million buildings in the Global South, about 3 million at risk at 0.5 m of rise and about 45 million at 5 m | – |
| Urban flood exposure, South against North | Zhang, Li, Wen, et al. | Jul 2025 | Communications Earth & Environment | [doi](https://doi.org/10.1038/s43247-025-02585-7) | Metadata only, abstract not read. A correction notice exists | – |
| Geography of hazards in India | Sumant, Palanichamy, Mathews, et al. | Nov 2026 | WRI India working paper | [doi](https://doi.org/10.46830/wriwp.25.00044) | 14 hazard indicators in one framework; counts extreme-class hazards per location | – |
| Climate hazards in African cities | De Ridder, Alobaidi, Bonakdari, et al. | Oct 2026 | Natural Hazards and Earth System Sciences | [doi](https://doi.org/10.5194/nhess-26-5219-2026) | Review of 272 articles: flood and heat dominate, few treat several hazards, very few their interaction | – |
| Global Flood Vulnerability Model | Olagunju, Sharipova, Serikkyzy, et al. | May 2026 | Remote Sensing | [doi](https://doi.org/10.3390/rs18091425) | Per-building flood vulnerability from six inputs (elevation, slope, terrain position, distance to water, height, basement depth); validated at 183 sites | – |
| Materials and emissions of rebuilding after floods | Zhong, Fishman, Tiggeloven, et al. | Oct 2026 | Nature Communications | [doi](https://doi.org/10.1038/s41467-026-79185-2) | Europe: about 30 million tonnes of materials and 9 Mt CO2e a year replaced after floods; more than tenfold by 2080 without better protection | – |

## Cluster 7: Limits of global hazard data at city scale

| Study | Authors | Date | Venue | Link | What it does and finds | Code |
|---|---|---|---|---|---|---|
| Flood exposure with global flood maps | Goulart, Fortescue, Umuhuza, et al. | Nov 2026 | EarthArXiv preprint | [doi](https://doi.org/10.31223/x5rz31) | Seven products from five global models against flood reports at 2,286 sites: they agree only 11 to 33% of the time; each both over- and under-flags | – |
| JRC map against a national flood map | Prebiračević | Nov 2026 | Zenodo preprint, not peer reviewed | [doi](https://doi.org/10.5281/zenodo.24356200) | One municipality, 8,981 footprints: JRC flags 2,090 buildings, the official 100-year map 383; one miss lies below JRC's river-size threshold | [dataset](https://doi.org/10.5281/zenodo.17229386) |
| Vertical accuracy of global elevation models | Sun, Wang, Li, et al. | May 2026 | Remote Sensing | [doi](https://doi.org/10.3390/rs18101511) | Flat coastal city: Copernicus GLO-30 error 1.56 m (RMSE), FABDEM 1.24 m; flood area ranges 3,331 to 4,370 km² by model | – |
| Global 30 m elevation models over Czechia | Bašta, Pracná, Gdulová, et al. | Jun 2026 | PFG | [doi](https://doi.org/10.1007/s41064-026-00399-6) | Bare-earth models are much more accurate than surface models, most of all under forest | – |
| Building data and the wildland-urban interface | Barbosa, Oliveira, Caetano, et al. | May 2026 | Scientific Reports | [doi](https://doi.org/10.1038/s41598-026-53590-5) | Portugal: Microsoft footprints find 67% more buildings than the official register and a 73% larger interface; three datasets agree on 46% of it | – |
| Light-data flood mapping | Moreira, Corker, Torbaghan, et al. | Aug 2026 | EGUsphere preprint | [doi](https://doi.org/10.5194/egusphere-2026-3884) | Terrain indices plus a boosted model reproduce the 100-year flood footprint on three river reaches | – |

## Cluster 8: Relocation, buy-outs and shelter siting

| Study | Authors | Date | Venue | Link | What it does and finds | Code |
|---|---|---|---|---|---|---|
| Buy-outs plus green infrastructure | Cai, Newman, Yu, et al. | Sep 2026 | Urban Climate | [doi](https://doi.org/10.1016/j.uclim.2026.103140) | Galveston County: green infrastructure on bought-out lots offsets 9 to 50% of projected runoff increase and avoids $78.75M of flood loss in the top priority class | – |
| Futures of floodplain buy-out sites | Vanucchi, Shi, Hulet, et al. | Jul 2025 | Frontiers in Climate | [doi](https://doi.org/10.3389/fclim.2025.1530483) | Most bought-out parcels sit unused; social and ecological goals reinforce each other | – |
| Managed retreat outcomes framework | Lauer, Jamshed, Feldmeyer, et al. | Sep 2026 | Climate Risk Management | [doi](https://doi.org/10.1016/j.crm.2026.100890) | What a good relocation measures, for households and communities; built from frameworks, workshops and a household survey | – |
| CBA+ for managed retreat | Cross, Doberstein, Lueck | Feb 2025 | Frontiers in Climate | [doi](https://doi.org/10.3389/fclim.2025.1481824) | Review tying cost-benefit analysis to retreat barriers; ten principles | – |
| Equity of flood buy-outs | Zhou | Jan 2026 | arXiv preprint | [2602.23379](https://arxiv.org/abs/2602.23379) | Game model on 34,493 US households: under the 75/25 cost share, low-income households relocate at about a quarter of the high-income rate | – |
| Earthquake shelter planning | Tang, Osaragi | Dec 2024 | GeoHazards | [doi](https://doi.org/10.3390/geohazards5040062) | Robust multi-objective model for shelter location and evacuee assignment: cost, travel distance, unmet demand; Tokyo case | – |

## Cluster 9: Earth-observation foundation models, embeddings and benchmarks

| Study | Authors | Date | Venue | Link | What it does | Code |
|---|---|---|---|---|---|---|
| TESSERA | Feng, Atzberger, Jaffer, et al. | Jun 2025 | arXiv preprint | [2506.20380](https://arxiv.org/abs/2506.20380) | Per-pixel embeddings from Sentinel-1 and -2 time series; label-efficient | [repo](https://github.com/ucam-eo/tessera): code, weights, global annual 10 m embeddings |
| AlphaEarth Foundations | Brown, Kazmierski, Pasquarella, et al. | Jul 2025 | arXiv preprint | [2507.22291](https://arxiv.org/abs/2507.22291) | Embedding field model for mapping from sparse labels; annual global embeddings 2017 to 2024 released | Dataset released, no link on the page |
| TerraMind | Jakubik, Yang, Blumenstiel, et al. | Apr 2025 | arXiv preprint | [2504.11171](https://arxiv.org/abs/2504.11171) | Any-to-any generative model over nine modalities; zero- and few-shot use | Weights, data and code released per the abstract |
| Prithvi-EO-2.0 | Szwarcman, Roy, Fraccaro, et al. | Dec 2024 | arXiv preprint | [2412.02732](https://arxiv.org/abs/2412.02732) | Multi-temporal model pretrained on 30 m Landsat and Sentinel-2 data; beats six others per its abstract | Open on Hugging Face per the abstract |
| DINOv3 | Siméoni, Vo, Seitzer, et al. | Aug 2025 | arXiv preprint | [2508.10104](https://arxiv.org/abs/2508.10104) | General self-supervised vision backbone; abstract mentions aerial imagery | – |
| Earth Embeddings as Products | Fang, Stewart, Corley, et al. | Jan 2026 | arXiv preprint | [2601.13134](https://arxiv.org/abs/2601.13134) | Taxonomy of precomputed embedding products and one loader for them | TorchGeo extension |
| PANGAEA | Marsocci, Jia, Le Bellier, et al. | Dec 2024 | arXiv preprint | [2412.04204](https://arxiv.org/abs/2412.04204) | Standard evaluation of foundation models across sensors and resolutions; no model leads everywhere | [repo](https://github.com/VMarsocci/pangaea-bench) |
| GEO-Bench-2 | Simumba, Lehmann, Fraccaro, et al. | Nov 2025 | arXiv preprint | [2511.15658](https://arxiv.org/abs/2511.15658) | 19 datasets, ranking by capability, fixed fine-tuning protocol | – |
| Scaling laws, PhilEO Bench | Dionelis, Musto, Bosmans, et al. | Jun 2025 | arXiv preprint | [2506.14765](https://arxiv.org/abs/2506.14765) | Pretrains CNN, transformer and Mamba models at several scales; tests building density, road density, land cover | – |
| Infra-Bench CLS | Guthrie, Oughton, Wessels, et al. | Sep 2026 | arXiv; submitted to Big Earth Data | [2609.09482](https://arxiv.org/abs/2609.09482) | 18,756 Sentinel images of infrastructure sites; compares seven models | Called open source, no link on the page |
| Genealogy of foundation models | Lane, Karimzadeh | Apr 2025 | arXiv preprint | [2504.17177](https://arxiv.org/abs/2504.17177) | Survey: how remote-sensing foundation models descend from computer vision | – |
| Multimodal foundation model survey | Yang, Chen, Yue, et al. | Oct 2025 | arXiv preprint | [2510.22964](https://arxiv.org/abs/2510.22964) | Survey by modality, with land-cover and disaster-response cases | – |

## Cluster 10: Buildings and exposure from imagery

| Study | Authors | Date | Venue | Link | What it does | Code |
|---|---|---|---|---|---|---|
| GlobalBuildingAtlas | Zhu, Chen, Zhang, et al. | Jun 2025 | arXiv preprint | [2506.04106](https://arxiv.org/abs/2506.04106) | 2.75 billion building polygons with heights from 3 m imagery; height error 1.5 to 8.9 m by continent | Seen in search results only |
| TEMPO | Glazer, Hacheme, Zaytar, et al. | Nov 2025 | arXiv preprint | [2511.12104](https://arxiv.org/abs/2511.12104) | Quarterly global building density and height at 37.6 m, trained on existing footprints; F1 85 to 88% on hand-labelled subsets | – |
| xBD-S12 | Dietrich, Alfredsson, Arens, et al. | Nov 2025 | arXiv preprint | [2511.05461](https://arxiv.org/abs/2511.05461) | 10,315 Sentinel before-and-after pairs: building damage is detectable at 10 m; foundation models add little | [repo](https://github.com/prs-eth/xbd-s12) |
| Flood mapping with foundation models | Kaushik, Maurya, Tellman, et al. | Nov 2025 | arXiv preprint | [2511.01990](https://arxiv.org/abs/2511.01990) | Four foundation models against a U-Net on three sensors: 2 to 5% spread; best on Sentinel-2 at 0.70 mIoU | – |
| Favelas of Rio | Hallopeau, Guérin, Demagistri, et al. | Oct 2025 | SBSR 2025 | [2510.03725](https://arxiv.org/abs/2510.03725) | Generic against satellite-specific networks for informal settlements | – |
| LoRA for burned areas | Shibli, Nascetti, Ban | May 2026 | IGARSS 2026 | [2605.04989](https://arxiv.org/abs/2605.04989) | Full, decoder-only and low-rank fine-tuning of three models on Sentinel-2: low-rank generalises best with under 1% of parameters | – |

## Cluster 11: Urban heat: trees, roofs, cooling energy

| Study | Authors | Date | Venue | Link | What it does and finds | Code |
|---|---|---|---|---|---|---|
| Canopy and air temperature | Zaerpour, Papalexiou, Pietroniro | Nov 2025 | npj Urban Sustainability | [doi](https://doi.org/10.1038/s42949-025-00277-x) | Sensors and satellite in a heatwave: +10% canopy gives −0.8 °C air temperature, +30% up to −1.5 °C | – |
| Trees plus cool roofs, Boston | Smith, Li, Fork, et al. | Jul 2025 | Communications Earth & Environment | [doi](https://doi.org/10.1038/s43247-025-02462-3) | −0.61 °C per +0.1 roof reflectance, −0.07 °C per +0.1 canopy fraction; the optimum gives about twice the area to cool roofs | – |
| Heat mitigation under real roof limits | Kamath, Lin, Sudharsan, et al. | Jan 2026 | Environmental Research Letters | [doi](https://doi.org/10.1088/1748-9326/ae32a7) | Austin, with realistic flat-roof area: city-wide cooling negligible, street trees cool locally | – |
| Global roof greening | Bai, Yu, Nie, et al. | Feb 2026 | npj Urban Sustainability | [doi](https://doi.org/10.1038/s42949-026-00354-9) | Surface temperature falls 0.57 to 1.58 °C by day and 0.14 to 0.39 °C at night, by share of roof greened | – |
| Greenness and heat deaths | Wu, Wen, Ye, et al. | May 2025 | The Lancet Planetary Health | [doi](https://doi.org/10.1016/s2542-5196(25)00062-2) | 11,534 urban areas: +10% greenness cuts warm-season temperature by 0.08 °C and the heat-death fraction by 0.67 points | – |
| 3-30-300 rule across Europe | Bertassello, van der Velde, Maes, et al. | Apr 2026 | Nature Communications | [doi](https://doi.org/10.1038/s41467-026-71523-8) | 862 cities: under 15% of residents meet all three criteria, 21% none; greenness follows wealth | – |
| Trees and cooling energy | Meili, Zheng, Takane, et al. | Mar 2025 | Journal of Advances in Modeling Earth Systems | [doi](https://doi.org/10.1029/2024ms004590) | Seven hot cities: well-watered trees cut summer air-conditioning energy 17% in hot-dry and 6 to 9% in humid climates, and lower the peak | – |

## Cluster 12: Renewable siting and future cooling load

| Study | Authors | Date | Venue | Link | What it does and finds | Code |
|---|---|---|---|---|---|---|
| Global rooftop solar and warming | Zhang, Qian, Chen, et al. | Mar 2025 | Nature Climate Change | [doi](https://doi.org/10.1038/s41558-025-02276-3) | Maps global rooftop area at 1 km (286,393 km²); rooftop solar could cut warming by 0.05 to 0.13 °C before 2050 | – |
| Rooftop solar, economic potential | Jin, Hu, He, et al. | Nov 2026 | npj Clean Energy | [doi](https://doi.org/10.1038/s44406-026-00050-8) | 3D footprints plus demand: urban technical potential 4,048 TWh a year, 41.8% of it economic | – |
| Agrivoltaics modelling review | Zainali, Ma Lu, Fernández-Solas, et al. | Feb 2025 | Applied Energy | [doi](https://doi.org/10.1016/j.apenergy.2025.125558) | How to model panels over crops: shade changes water, energy balance and yield | – |
| Solar siting with GIS and machine learning | Ashraf, Li, Li, et al. | Mar 2025 | Processes | [doi](https://doi.org/10.3390/pr13040981) | Metadata only, abstract not read | – |
| Solar over green and cool roofs in winter | Khan, Khorat, Khatun, et al. | Sep 2026 | npj Clean Energy | [doi](https://doi.org/10.1038/s44406-026-00042-8) | Panels up to 14.7 °C cooler and 2.1 to 6.1% more output; winter heating load up 1.1 to 3.48% | – |
| Cooling demand and electricity to 2100 | Liang, Chen, Li, et al. | Oct 2026 | Communications Sustainability | [doi](https://doi.org/10.1038/s44458-026-00165-0) | Low-income countries see 2.4 to 2.7 times more cooling degree days and use under 3% of the per-person cooling electricity | – |
| Grid planning under climate change | Williams, Grubert | Sep 2026 | Environmental Research Letters | [doi](https://doi.org/10.1088/1748-9326/aea0ef) | United States: 4 °C of warming adds about 5% to peak load; electrified heating could add 120 to 200% | – |

## Cluster 13: Nature-based flood protection, carbon, trade-offs

| Study | Authors | Date | Venue | Link | What it does and finds | Code |
|---|---|---|---|---|---|---|
| Green infrastructure against cloudburst floods | Dobkowitz, De Vos, Jarajapu, et al. | May 2026 | Hydrology and Earth System Sciences | [doi](https://doi.org/10.5194/hess-30-3041-2026) | Berlin, one-hour storms of 15 to 100 mm: relative mitigation falls as rain rises; bioretention uses space best | – |
| Coastal nature-based solutions, meta-analysis | Adnan, Kebede, Addo, et al. | Feb 2026 | Environmental Research Letters | [doi](https://doi.org/10.1088/1748-9326/ae3d4d) | 383 papers: effectiveness depends strongly on context; hybrid designs suggested | – |
| Wetland restoration and carbon | Sadat-Noori, Andersen, Rutlidge, et al. | Sep 2025 | Reviews of Geophysics | [doi](https://doi.org/10.1029/2025rg000895) | How restoring water flow changes carbon and greenhouse gases in coastal wetlands; groundwater is the overlooked driver | – |
| Mass timber and global carbon | Lan, Favero, Yao, et al. | May 2025 | Nature Communications | [doi](https://doi.org/10.1038/s41467-025-60245-y) | Scaling cross-laminated timber cuts life-cycle emissions by 25.6 to 39.0 Gt CO2e by 2100 | – |
| Timber reuse and the urban carbon sink | Köhne, Churkina | Jul 2026 | Frontiers in Built Environment | [doi](https://doi.org/10.3389/fbuil.2026.1839696) | Berlin quarter, three scenarios: reusing timber in cascades extends carbon storage | – |
| Street greening and gentrification | Dorner, Scherner, Thaler | Apr 2026 | Urban Geography | [doi](https://doi.org/10.1080/02723638.2026.2656265) | Vienna: street trees go with "gentrified greening", buffered by housing regulation and social housing | – |

## Seen but not verified

Found in search results only; no record opened. Not to be cited until checked.

| Topic | Items |
|---|---|
| Agents | RESPOND, LLM agents simulating population in disasters (AAAI 2026 demo); Disaster Copilot (arXiv 2510.16034); persona-conditioned evacuation simulation (arXiv 2606.14989); natural-hazard co-pilot (arXiv 2504.17200); OpenEarth-Agent (arXiv 2603.22148); NORA (arXiv 2605.02092); LimoBench (arXiv 2611.31682); review of 673 LLM-GIS papers (IJGI 2026) |
| 3D and twins | MagicCity (ICCV 2025); UrbanPlanBench (arXiv 2504.21027); SaferPlaces agentic flood twin (EGU 2026); wildfire agent with immersive visualisation (ISPRS Annals 2026); Dresden flood twin (IAHR 2025); "Agentic AI for Climate-Resilient Cities" (Sustainability 2026) |
| Exposure | Pearl River Delta population in flood zones 1985 to 2024 (Scientific Reports 2026); urban morphology and climate hazards review (EarthArXiv 2026); seismic risk of Tashkent housing (Scientific Reports 2026) |
| Satellite | Open Buildings 2.5D Temporal (sources disagreed on resolution); super-resolution for building outlines, TU Wien thesis 2025; OSMlanduse 10 m; ZeroFlood (arXiv 2510.23364); AlphaEarth for flood susceptibility in Nepal |
| Energy and green | 10 m above-ground biomass of urban trees in C40 cities (Remote Sensing, Nov 2025), the best urban-carbon lead; offshore floating solar (Energy & Environmental Science 2025); 3-30-300 in Nagpur (Urban Science 2025); Shanghai parks and gentrification (Urban Forestry & Urban Greening 2025) |

Left out because they predate December 2024: CityBench, CityGaussianV2, UrbanWorld v1, CityX, CityCraft, the 2024 tree-cooling meta-analysis, and the Sentinel-2 building and road detection paper (arXiv 2310.11622).
