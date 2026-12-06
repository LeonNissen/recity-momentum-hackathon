# Open-source solutions for the challenge

Research on 5 December 2026, five parallel research agents, one per part of the problem. Felix asked for it: "lass uns nach open source solution für das problem suchen ... soll auch code suchen". It feeds the stack decision (#i3) and does not make it.

## How to read the numbers ([EVID-1])

- **Stars, last push, licence, language:** read with `gh api repos/<owner>/<repo>` on 5 December 2026. Twelve of them were read a second time by the main session and matched
- **"NOASSERTION":** GitHub could not classify the licence file. The licence text was not read
- **What a tool does:** from its README or docs only. Nothing was installed or run
- **Hours:** estimates by the research agents, not measured
- **Points per hour and the ranking:** our own reading of the brief, not a measurement
- **Search gap:** GitHub search hit its rate limit in four of five runs. "Not found" below means not found in this search, not that it does not exist. Urban heat and tree placement tools, genetic or MILP land-use allocation and hackathon flood demos are the thinnest parts

## Summary

1. **No open-source project solves the challenge end to end.** There is no tool that takes "residents to re-house plus a safe-land mask" and returns a redesigned city, and no flood-twin repo worth forking. What exists are good building blocks
2. **The twin is assembled, not forked:** MapLibre GL JS with deck.gl, buildings as PMTiles made by tippecanoe, all static files. Flair is 40 of 100 points and the twin must open to be judged at all
3. **The redesign is our own script.** A rule-based re-housing script on shapely, geopandas and momepy beats every generator and every reinforcement-learning planner found, because each number must trace back to a `call_id`
4. **The call log is half an hour of work:** a Claude Code `PostToolUse` hook on `mcp__pangeai__.*` writes every call of every agent to JSONL. A FastMCP client script adds a log that can be replayed
5. **The heavy frameworks are all rejected** (CLIMADA, OpenQuake, Delft-FIAT, reV, PyPSA-Earth, City Energy Analyst, UrbanSim): hours of setup for inputs we do not have, and we only need counts
6. **One other team's repo for this challenge is already public** ([dome272/PangeAI-city-challenge](https://github.com/dome272/PangeAI-city-challenge), 0 stars, a one-line README, stack unknown). Existence only, nothing to copy

## Ranked by points per hour

Felix, 5 December: the scoring criteria are what we optimise for ([decisions.md](../decisions.md)). The ranking is our estimate.

| Rank | Piece | Earns points in | Open source used | Hours (estimate) | Why this rank |
|---|---|---|---|---|---|
| 1 | Tool-call log | All categories: one made-up number zeroes a category | Claude Code hook, [FastMCP](https://github.com/PrefectHQ/fastmcp) client | 0.5 for the hook, 2 to 3 for the script | Cheapest piece, protects all 100 points |
| 2 | 3D twin: fly-through, click to numbers, hazard switches, before and after | Flair 40, and the gate "the twin has to open to be judged at all" | [MapLibre GL JS](https://github.com/maplibre/maplibre-gl-js), [deck.gl](https://github.com/visgl/deck.gl), [tippecanoe](https://github.com/felt/tippecanoe), [PMTiles](https://github.com/protomaps/PMTiles) | 8 to 12 including our own panel, camera path and slider | Largest block of points |
| 3 | Exposure counter: residents and buildings per hazard zone, today against our design | Hazard-proof 30 | [geopandas](https://github.com/geopandas/geopandas), [exactextract](https://github.com/isciences/exactextract) or [rasterstats](https://github.com/perrygeo/python-rasterstats) | 4 to 6 | The yardstick PangeAI re-runs; lets us test a design before handing in |
| 4 | Re-housing script: move residents and floor area out of the zones onto safe ground | Hazard-proof 30, lock "everyone stays" | shapely, geopandas, [momepy](https://github.com/pysal/momepy); the logic is ours | 6 to 8 (our estimate; the agent said "a few hundred lines") | Without it there is no design to score |
| 5 | Energy sizing: rooftop and ground solar, wind, storage, cooling demand, carbon | Smart 15 (power), Sustainable 15 | numpy on the toolkit layers, [PyPSA](https://github.com/PyPSA/PyPSA) for storage only | 4 to 6 | Two criteria from one small calculation |
| 6 | Shelter and transit siting | Smart 15 (shelters, transit) | [spopt](https://github.com/pysal/spopt), [osmnx](https://github.com/gboeing/osmnx), optionally [OR-tools](https://github.com/google/or-tools) | 5 to 7 | Gives a "why here" with numbers for two of the four systems |
| 7 | Satellite model that spots built-up area in hazard zones | Bonus +10 | [segmentation_models.pytorch](https://github.com/qubvel-org/segmentation_models.pytorch), [torchgeo](https://github.com/torchgeo/torchgeo) | 2 to 4 to a first model, plus data preparation and a GPU | Only 10 points, and only after the rest stands |
| 8 | One-minute film | Required part of the hand-in | [demoreel](https://github.com/PangeAI-Inc/demoreel) | 1 to 2, plus slow rendering | Not optional; needs the twin first |

## Recommended stack (input for #i3)

| Layer | Pick | Runner-up |
|---|---|---|
| Data and log | PangeAI MCP through Claude Code, `PostToolUse` hook to JSONL, FastMCP client script that downloads and hashes each file inside the 5-minute window | Official `mcp` Python SDK in place of FastMCP |
| Analysis | Python with `uv`: geopandas, shapely, rasterio, exactextract | rasterstats if the exactextract wheel fails; DuckDB spatial if the building count gets large |
| Redesign | Own rule-based script; momepy for blocks and tessellation | none found |
| Siting | spopt (p-median, maximum coverage) on an osmnx street graph | OR-tools with a safe-ground constraint |
| Energy | numpy recipe on the solar and wind atlas layers; PyPSA one-bus model for storage | oemof-solph |
| Twin | Vite static app: MapLibre GL JS (`fill-extrusion`, terrain, sky) with deck.gl interleaved; buildings baked to PMTiles by tippecanoe; hazard rasters as pre-coloured PNG | CesiumJS with 3D Tiles, only if we use Hamburg's published LoD2 model |
| Bonus model | U-Net from segmentation_models.pytorch, labels from the toolkit's `land_cover` (ESA WorldCover) and exported buildings | terratorch with Prithvi, if a GPU and a spare hour exist |
| Film | demoreel | none |

What we build ourselves, because no tool covers it:

1. The "today against design" table per hazard, in the form PangeAI re-runs
2. Residents per building, apportioned from the 100 m population layer
3. The re-housing logic: ledger of displaced residents and `built_m2`, safe and not protected land, floor-area-ratio caps, no net loss of green, new footprints with height as GeoJSON
4. The bake step: hazard values sampled onto each building for the twin
5. The twin's project panel, hazard switches, keyframed camera path, water-level animation and before and after slider
6. The number registry: every number shown points to a `call_id`, and a verifier re-runs random log entries before the judges do
7. A constants file for the energy numbers, each with a source or the label "assumption"

Open points a human or a live test must settle:

- Whether PangeAI's OAuth accepts a client other than Claude (FastMCP script). Not verified; the hook works either way
- Whether the hook receives large tool responses in full. Not verified
- How many buildings the browser renders smoothly. The agent's estimate is 100,000 to 300,000 visible buildings from vector tiles; test early on the largest candidate city
- GitHub Pages and Releases size limits for PMTiles files. Not verified
- A GPU for the bonus model. The 8 H100 from team-notes.md are not confirmed
- Google Photorealistic 3D Tiles would look best but are not open source and cost money (the agent read $6.00 per 1,000 root tile requests, 1,000 free a month, from a pricing list; terms not read). A money decision for a human ([AUTO-2])

## 1. Hazard and exposure per building

Earns points in: Hazard-proof 30, Smart 15 (shelters, shade).

| Name | Licence | Stars | Last push | Stack | What it does for us | Hours | What it lacks |
|---|---|---|---|---|---|---|---|
| [geopandas](https://github.com/geopandas/geopandas), [shapely](https://github.com/shapely/shapely), [pyogrio](https://github.com/geopandas/pyogrio) | BSD-3, BSD-3, MIT | 5,325 / 4,563 / 345 | 12-02 / 12-04 / 12-04 | Python | Footprints joined to hazard zones and to the in-zone bands of `export_grid`. Base of all counting | 1 to 2 | No raster statistics |
| [python-rasterstats](https://github.com/perrygeo/python-rasterstats) | BSD-3 | 566 | 12-05 | Python | Maximum flood depth or class counts per building from a GeoTIFF | 1 | Slow above 100,000 polygons; centre-pixel rule by default |
| [exactextract](https://github.com/isciences/exactextract) | Apache-2.0 | 329 | 10-21 | C++, Python bindings | Same, with exact area-weighted pixel coverage. Matters for the 1 km and 5 km layers | 1 to 2 | Whether the wheel installs on our Macs is not verified |
| [xarray-spatial](https://github.com/xarray-contrib/xarray-spatial) | MIT | 984 | 12-03 | Python, numba | Fast raster maths: slope, zonal sums, reclassify | 2 | Not a risk model |
| [duckdb-spatial](https://github.com/duckdb/duckdb-spatial) | MIT | 726 | 11-25 | SQL | "Buildings in polygon, sum residents" in one query | 2 | No raster statistics |
| [overturemaps-py](https://github.com/OvertureMaps/overturemaps-py) | MIT | 283 | 12-05 | Python CLI | Overture buildings with height for a box. Redundant if `export_features` delivers | 0.5 | Loader only; its data has no `call_id` |
| [spopt](https://github.com/pysal/spopt) | BSD-3 | 388 | 11-19 | Python | p-median and maximum-coverage solvers for shelters | 3 to 4 | Needs a distance matrix |
| [osmnx](https://github.com/gboeing/osmnx) | MIT | 5,919 | 11-18 | Python | Street graph, shortest paths, isochrones | 2 to 3 | Does not know which streets stay dry |
| [OR-tools](https://github.com/google/or-tools) | Apache-2.0 | 14,504 | 12-04 | C++, Python | Exact coverage as an integer programme with a safe-ground constraint | 3 | We write the model |
| [pysheds](https://github.com/pysheds/pysheds) | GPL-3.0 | 923 | 12-04 | Python | Height above nearest drainage from the 30 m elevation layer, as a check on the 90 m river flood map | 3 | GPL; a screen, not a flood simulation |
| [Delft-FIAT](https://github.com/Deltares/Delft-FIAT) | MIT | 8 | 12-02 | Python | Depth-damage engine for buildings and hazard rasters | 4 to 6 | Needs damage curves we do not need |
| [CLIMADA](https://github.com/CLIMADA-project/climada_python) | GPL-3.0 | 504 | 12-04 | Python | Full hazard, exposure and impact framework | 8 or more | Heavy install; we only need counts |
| [openhvra](https://github.com/gomalhunzai/openhvra) | AGPL-3.0 | 7 | 11-12 | JavaScript | Closest ready "buildings and flood to exposure dashboard" | reference only | AGPL, beta, derives flood from OSM and elevation, not from our rasters |

Best pick: geopandas with exactextract and a short script of our own. The toolkit already returns residents and buildings per zone; what is missing is the same count locally, building by building, for our design. Area-weighted coverage matters because a centre-pixel rule on a 1 km or 5 km cell can put a whole district in or out of a zone.

Rejected: OpenQuake (AGPL, needs a seismic model we do not have), OasisLMF (insurance loss stack), os-climate/physrisk (financial asset risk, own hazard data), hydromt_fiat and hydromt_sfincs (setup time), InaSAFE (QGIS plugin, not scriptable), riskscape (1 star, no licence), pandana (AGPL; osmnx covers it), r5py (Java, transit routing), WhiteboxTools (fine, pysheds is simpler), landlab, ANUGA, Itzï, LISFLOOD-FP (we use PangeAI's flood maps, not our own simulation), UMEP and SOLWEIG (QGIS plugin, GPL), InVEST urban cooling (inputs not checked).

Gap: no ready tool for placing trees and shade was found. The 28 km hot-days layer cannot place trees inside a city; land cover and building density would be a proxy, and the docs must say so. The brief counts naming such limits "toward proof".

## 2. City generation and layout

Earns points in: Hazard-proof 30 and the lock "everyone stays"; Flair when the new districts look good.

| Name | Licence | Stars | Last push | Stack | What it does for us | Hours | What it lacks |
|---|---|---|---|---|---|---|---|
| [momepy](https://github.com/pysal/momepy) | BSD-3 | 645 | 11-27 | Python | Blocks and tessellation cells from footprints and streets, morphology metrics | 3 | Measures and subdivides; does not generate buildings |
| [VoxCity](https://github.com/kunifujiwara/VoxCity) | MIT | 638 | 11-26 | Python | 3D voxel city from open data with solar, sky-view and green-view simulation | 6 | Analyses an existing city |
| [UrbanSim](https://github.com/UDST/urbansim) | BSD-3 | 560 | 10-26 | Python | Developer and household location models | 12 or more | Needs parcel, household and zoning tables we do not have |
| [DRL-urban-planning](https://github.com/tsinghua-fib-lab/DRL-urban-planning) | MIT | 315 | 2025-01-03 | PyTorch | Reinforcement-learning planner for land use and roads (Nature Computational Science) | 15 or more | One neighbourhood, old PyTorch, no hazard mask, no populations or heights |
| [CityDreamer](https://github.com/hzxie/CityDreamer) | "Other" | 718 | 09-07 | Python | Generative 3D city model (CVPR 2024) | not worth trying | Fantasy cities; no control by a hazard mask |
| [MapGenerator](https://github.com/ProbableTrain/MapGenerator) | LGPL-3.0 | 1,492 | 2024-05-09 | TypeScript | Tensor-field street generator, good look | 5 | Fantasy streets, no real geometry, no attributes |
| [OSM2World](https://github.com/tordanik/OSM2World) | MIT | 900 | 12-03 | Java | OSM to 3D models | 3 | Renders, does not plan |
| [procedural_city_generation](https://github.com/josauder/procedural_city_generation) | MPL-2.0 | 599 | 2023-01-12 | Python | Procedural city with Blender view | skip | Dated, fantasy layout |

Best pick: our own rule-based script. Steps: take the buildings in a hazard zone and sum their residents and `built_m2`; compute land that is inside the boundary, outside the zones and not green or protected; rank receiving parcels (infill on safe blocks, near transit and shelters); pick a height under a floor-area-ratio cap; fill until everyone is housed; write footprint, height, `residents` and `built_m2` as GeoJSON. It is deterministic and every number traces to a receipt. A generative or learning planner makes that audit trail harder.

Rejected: Urban-Control and DualControlNet (research code, no licence or no checkpoints), ControlCity and CityCraft (no code found), CityScope (a table-top participation tool), SLEUTH (predicts sprawl, needs calibration), TownGeneratorOS (medieval fantasy map, GPL), BlenderGIS and blosm (importers, not planners). Not verified at all: SceneCity, InfiniCity, `r.futures`.

## 3. 3D twin, fly-through, click to numbers

Earns points in: Flair 40; the gate for being judged; the film.

| Name | Licence | Stars | Last push | Stack | What it does for us | Hours | What it lacks |
|---|---|---|---|---|---|---|---|
| [deck.gl](https://github.com/visgl/deck.gl) | MIT | 14,866 | 12-05 | TypeScript, WebGL | Extruded polygons and vector tiles with picking, terrain layer, 3D Tiles layer, `MapLibreOverlay` interleaved mode | 3 to 5 | No flood solver |
| [MapLibre GL JS](https://github.com/maplibre/maplibre-gl-js) | NOASSERTION | 12,260 | 12-05 | TypeScript | `fill-extrusion`, terrain from `raster-dem`, globe, sky, `flyTo` | 2 to 3 | No native 3D Tiles |
| [tippecanoe](https://github.com/felt/tippecanoe) | BSD-2 | 1,643 | 12-01 | C++ | GeoJSON buildings with height and hazard values to a PMTiles pyramid | 1 | Brew install |
| [PMTiles](https://github.com/protomaps/PMTiles) | NOASSERTION | 3,308 | 12-01 | TypeScript | One static tile file, served from GitHub Pages or Releases | 1 | Hosting size limits not verified |
| [deck.gl-raster](https://github.com/developmentseed/deck.gl-raster) | MIT | 244 | 12-02 | TypeScript | GeoTIFF in the browser without a server | 3 to 4 | Young; pre-coloured PNG may be easier |
| [planetiler](https://github.com/onthegomap/planetiler) | Apache-2.0 | 2,275 | 12-04 | Java | Whole-city tiles from OSM or Overture | 2 | Heavier than tippecanoe for our GeoJSON |
| [CesiumJS](https://github.com/CesiumGS/cesium) | Apache-2.0 | 16,017 | 12-04 | JavaScript | Terrain, 3D Tiles, camera flights, split view | 6 to 10 | Heavy; buildings must be converted to 3D Tiles; ion token for default assets |
| [3DTilesRendererJS](https://github.com/NASA-AMMOS/3DTilesRendererJS) | Apache-2.0 | 2,552 | 12-05 | three.js | 3D Tiles in three.js, own water shader possible | 8 to 12 | We write the whole app |
| [pg2b3dm](https://github.com/Geodan/pg2b3dm) | MIT | 500 | 11-19 | C# | PostGIS buildings to 3D Tiles | 4 | Needs PostGIS and .NET |
| [hubble.gl](https://github.com/visgl/hubble.gl) | MIT | 186 | 10-23 | TypeScript | Keyframe camera paths and MP4 export from deck.gl | 3 | Marked experimental; not needed when demoreel records the app |
| [kepler.gl](https://github.com/keplergl/kepler.gl) | MIT | 12,129 | 12-05 | React | Ready UI with layer panels | 2 | Generic look; weak for "each project opens to its numbers" |
| [streets-gl](https://github.com/StrandedKitty/streets-gl) | MIT | 1,132 | 2025-08-21 | WebGL2 | Good-looking OSM renderer to learn shading from | read only | Not built to be extended |
| [3dcitydb-web-map](https://github.com/3dcitydb/3dcitydb-web-map) | Apache-2.0 | 429 | 05-28 | Cesium | CityGML twin client, fits Hamburg's LoD2 model | 6 or more | Needs a 3DCityDB export; dated UI |
| [TerriaJS](https://github.com/TerriaJS/terriajs) | Apache-2.0 | 1,415 | 12-04 | TypeScript | Data catalogue with split-screen compare on Cesium | 8 or more | Heavy, wrong look for Flair |

Best pick, all static files:

- **Renderer:** MapLibre with terrain and sky; deck.gl joined through `MapLibreOverlay({interleaved: true})`
- **Buildings:** GeoJSON with `height`, `project_id` and the hazard values per building, baked in Python, tiled by tippecanoe to `city.pmtiles`. The redesign is a second file with the same schema
- **Hazards:** each raster sampled onto the buildings at build time; for the city-wide view the rasters as coloured PNG image sources. A switch changes visibility or the colour expression
- **Water:** a draped PNG with animated opacity, or a second extrusion layer from flood polygons with the height at the waterline. How the second looks is a hypothesis, not tried
- **Click to numbers:** `queryRenderedFeatures` on click, side panel with the project's numbers and `call_id`
- **Camera:** our own keyframe array on `requestAnimationFrame` with fixed time steps, so every recording is identical
- **Before and after:** two synced maps and a CSS `clip-path` slider, about one hour of our own code. `maplibre-gl-compare` was last pushed in January 2023
- **Hosting:** Vite build on GitHub Pages

Expected limit (estimate, not measured): smooth up to roughly 100,000 to 300,000 visible buildings from vector tiles; raw GeoJSON degrades near 100,000 polygons. Stay under it with a minimum zoom of 14 to 15, simplified polygons and few properties per building.

Rejected: harp.gl and threebox (archived), OSMBuildings (last push 2021), py3dtiles (archived), Mapbox GL JS (not an open licence, needs a token), three-geo, Urban Toolkit, cityjson/ninja, 3dbag-viewer (GPL, Netherlands only), Godot with geodot-plugin (GPL, web export unlikely), Unity or Unreal with Cesium (a day or more, not a web app), Blender with blosm or BlenderGIS (only for optional pre-rendered shots). Giro3D lives on GitLab and was not checked.

## 4. Planning agents, MCP servers, call log, bonus model

Earns points in: the log protects all categories; the bonus model is +10.

Agents:

| Name | Licence | Stars | Last push | What it does for us | Hours | What it lacks |
|---|---|---|---|---|---|---|
| [GeoAgent](https://github.com/opengeos/GeoAgent) | MIT | 577 | 12-02 | Agent layer exposing leafmap, STAC and Earthdata tools to an LLM | 3 to 4 | No PangeAI client, no hazard logic, no provenance |
| [NVIDIA GeoNeMo](https://github.com/NVIDIA/GeoNeMo) | Apache-2.0 | 233 | 12-01 | Skills, agent definitions and a console mapping findings per agent; close to our "one agent per aspect" idea | 4 to 8 | Heavy, GPU-oriented |
| [gis-mcp](https://github.com/mahdin75/gis-mcp) | MIT | 210 | 11-26 | MCP server with 92+ GIS tools (shapely, geopandas, rasterio, PySAL) for local overlay and zonal statistics on downloaded files | 1 to 2 | Beta; its numbers have no `call_id` |
| [AgentSociety](https://github.com/tsinghua-fib-lab/AgentSociety) | Apache-2.0 | 1,433 | 12-01 | LLM agent simulation of residents | 6 or more | Social-science focus |
| [LLM-Geo](https://github.com/gladcolor/LLM-Geo) | GPL-3.0 | 464 | 10-18 | The original autonomous-GIS agent | 3 | Concept only; Claude Code already does this |

The benchmarks named in [cities-skylines.md](cities-skylines.md): [CityBench](https://github.com/tsinghua-fib-lab/CityBench) (MIT, 56 stars, last push 2025-07-15) and [USTBench](https://github.com/usail-hkust/USTBench) (no licence, 28 stars, 2026-03-29) have public code but are evaluation only. No repo was found for CityPlanner (arXiv 2609.09578). CityGPT and UrbanGPT are model-training projects.

Conclusion: none of these beats Claude Code subagents calling the PangeAI server. The harness is our own prompts plus the log.

MCP and logging:

| Name | Licence | Stars | Last push | What it does for us | Hours | What it lacks |
|---|---|---|---|---|---|---|
| Claude Code `PostToolUse` hook, matcher `mcp__pangeai__.*` ([docs](https://code.claude.com/docs/en/hooks)) | n/a | n/a | n/a | Hook input carries `tool_name`, `tool_input`, `tool_response`, `tool_use_id`. One JSONL line per call from every agent, no code in the agents | 0.5 | Does not download or hash files; truncation of large responses not verified |
| [FastMCP](https://github.com/PrefectHQ/fastmcp) client | Apache-2.0 | 28,866 | 12-05 | `Client(url, auth=OAuth(...))` calls the remote server from a script; wrap it to log arguments, result, `call_id` and the SHA-256 of each download | 2 to 3 | Whether PangeAI accepts a non-Claude OAuth client is not verified |
| [MCP python-sdk](https://github.com/modelcontextprotocol/python-sdk) | MIT | 25,070 | 12-01 | Official client, lower level | 3 to 4 | More code |
| [mcp-recorder](https://github.com/devhelmhq/mcp-recorder) | MIT | 9 | 03-24 | Records and replays MCP interactions as cassettes | 2 | Built for testing servers; tiny |
| [MCP Inspector](https://github.com/modelcontextprotocol/inspector) | NOASSERTION | 11,429 | 12-05 | Manual poking at tools and the OAuth flow | 0.5 | Not a recorder |
| [geo-mcp-servers](https://github.com/sparkgeo/geo-mcp-servers) | MIT | 276 | 12-05 | Catalogue of 126 geo MCP servers | 0.2 | A list |
| [cesium-ai-integrations](https://github.com/CesiumGS/cesium-ai-integrations) | Apache-2.0 | 95 | 08-19 | Cesium's own MCP servers and skills | 3 to 4 | Only useful on the Cesium route |
| [blender-mcp](https://github.com/ahujasid/blender-mcp) | GPL-3.0 | 37,423 | 12-04 | An LLM drives Blender | 3 or more | A browser twin is faster |

Other geo MCP servers (OpenStreetMap, Mapbox, Open-Meteo, STAC, QGIS, GDAL) exist and were checked, but they add data without a PangeAI receipt, so they do not help the score.

Best pick: do both. The hook is the least work because Claude Code already holds the OAuth session. The FastMCP script is the replayable path and can download each file inside the 5-minute window. Cross-check the two logs before handing in. #i7 shipped a log while this research ran; these findings are for whoever extends it.

Bonus satellite model:

| Name | Licence | Stars | Last push | What it does for us | Hours | What it lacks |
|---|---|---|---|---|---|---|
| [segmentation_models.pytorch](https://github.com/qubvel-org/segmentation_models.pytorch) | MIT | 11,826 | 11-30 | U-Net or FPN with pretrained backbones | 2 to 4 to a first model | No Sentinel-2 handling |
| [torchgeo](https://github.com/torchgeo/torchgeo) | MIT | 4,262 | 12-05 | Datasets, samplers, trainers for a scene and a label raster | 2 | The PangeAI scene is a 10 m colour image; band-dependent pretrained weights may not fit |
| [terratorch](https://github.com/torchgeo/terratorch) | Apache-2.0 | 890 | 12-04 | Fine-tuning toolkit for Prithvi and TerraMind | 3 to 5 | Learning curve; Prithvi expects HLS bands, not verified for colour-only input |
| [Prithvi-EO-2.0](https://github.com/NASA-IMPACT/Prithvi-EO-2.0) | MIT | 348 | 2025-02-13 | Foundation model release | 4 or more | Thin code |
| [Clay](https://github.com/Clay-foundation/model) | Apache-2.0 | 641 | 05-11 | Embeddings with a cheap linear head | 3 to 4 | Only if a plain U-Net fails |

Labels can come from our own logged calls: the toolkit's `land_cover` layer is ESA WorldCover at 10 m with a built-up class, and `export_features` returns buildings (their use as weak labels is a hypothesis). One small repo reports an IoU of 0.82 after about 4 GPU-hours for building segmentation with terratorch ([source](https://github.com/OMUZ9924/terratorch-building-segmentation), 9 stars, self-reported, not verified).

## 5. Energy siting and sizing

Earns points in: Smart 15 (power sized for the hottest cooling demand), Sustainable 15 (clean power on the atlases, land kept green).

| Name | Licence | Stars | Last push | What it does for us | Hours | What it lacks |
|---|---|---|---|---|---|---|
| [PyPSA](https://github.com/PyPSA/PyPSA) | MIT | 2,273 | 12-05 | One bus with solar, wind, battery and a cooling load sizes MW and MWh | 3 to 4 | Needs hourly profiles we must synthesise |
| [pvlib](https://github.com/pvlib/pvlib-python) | BSD-3 | 1,745 | 12-02 | Sun position and PV yield for a shade or tilt check | 2 | Not needed when we use the toolkit's PVOUT |
| [GLAES](https://github.com/FZJ-IEK3-VSA/glaes) | MIT | 67 | 11-17 | Land eligibility by exclusion criteria | 4 to 6 | Own raster formats, conda |
| [atlite](https://github.com/PyPSA/atlite) | MIT | 420 | 11-30 | Capacity factors from weather data | 6 to 8 | Needs ERA5; redundant with the atlas layers |
| [oemof-solph](https://github.com/oemof/oemof-solph) | MIT (from its `LICENSES` folder) | 435 | 12-05 | Alternative to PyPSA | 4 | Fewer examples |
| [Calliope](https://github.com/calliope-project/calliope) | Apache-2.0 | 382 | 11-22 | Sizing model defined in YAML | 5 | Steeper |
| [InVEST](https://github.com/natcap/invest) | Apache-2.0 | 263 | 12-04 | Carbon model | 3 | A land-cover table is quicker |
| [reV](https://github.com/NatLabRockies/reV) | BSD-3 | 144 | 10-01 | Site-level capacity and supply curves | 10 or more | NREL data formats |
| [City Energy Analyst](https://github.com/architecture-building-systems/CityEnergyAnalyst) | MIT | 292 | 11-19 | Cooling demand per building | days | Needs archetype inputs per building |

Best pick: PyPSA for storage only; everything else is a few lines of numpy and geopandas on the toolkit layers.

Sizing recipe, with the state of each constant:

| Step | Calculation | Constant and source |
|---|---|---|
| Solar capacity factor | PVOUT (kWh per kWp a year) divided by 8,760 | Arithmetic |
| Cooling demand | Floor area × cooling degree days × kWh per m² per degree day | **No citable constant found.** Lead: EU [CoolLIFE D2.2](https://coollife.revolve.media/wp-content/uploads/2024/10/D2.2-Energy-demand-assessment.pdf), numbers not read. Label as assumption |
| Rooftop solar | Footprint area × usable share × module density × PVOUT | Usable share 0.26: [NREL](https://www.osti.gov/biblio/1236153), US lidar data for small buildings, not a global constant. Module density 0.15 to 0.2 kWp per m²: not verified |
| Ground solar land | About 69 MWac per km² (0.28 MWac per acre, fixed tilt) | [LBNL, Bolinger and Bolinger](https://emp.lbl.gov/sites/default/files/emp-files/land_requirements_for_utility-scale_pv.pdf), 2019 median, taken from press coverage; the PDF was not read |
| Wind land | MW per km² | **Not verified.** [Denholm 2009](https://tethys.pnnl.gov/sites/default/files/publications/Denholm_et_al_2009.pdf) could not be opened |
| Storage and grid | PyPSA one-bus model; compare with substation MW and line kV from the toolkit | Model output |
| Carbon | Land cover class × tonnes of carbon per hectare, or the toolkit's `biomass` layer directly | No verified table found; prefer the toolkit layer, which has a receipt |

Update, #i18: the sources were read on 5 December; values, quotes and what stays an assumption are in `tools/energy_constants.json` and [energy-sizing.md](energy-sizing.md). None of these constants may appear in the twin as a fact until someone has read the source. The brief zeroes a category for one made-up number, and allows our own data only when "the log shows the source and the step".

## 6. Earlier entries and PangeAI's own repos

| Name | Licence | Stars | Last push | What it is | Use |
|---|---|---|---|---|---|
| [PangeAI-Inc/demoreel](https://github.com/PangeAI-Inc/demoreel) | NOASSERTION (README: code MIT, logos and videos excluded) | 0 | 12-03 | The film plugin. Per its README it records a web app headlessly and renders a 60-second MP4; needs a URL or repo, ffmpeg and Node; first run downloads about 500 MB | Required. A web twin fits it |
| [dome272/PangeAI-city-challenge](https://github.com/dome272/PangeAI-city-challenge) | none | 0 | 12-05 | Another team's repo for this challenge; a one-line README | Existence only |
| [NodiBondhu](https://github.com/AdritBordoloi/NodiBondhu) | none | 1 | 11-11 | Flood digital twin: React, MapLibre, FastAPI, Sentinel-1 | Ideas only, no licence |
| [prithvi-ai](https://github.com/Vardhan-2007/prithvi-ai) | none | 0 | 11-25 | 3D flood-scenario twin: React, three.js, FastAPI | Ideas only, no licence |
| [GeoTwin](https://github.com/Geo-Twin/GeoTwin) | MIT | 16 | 2025-10-20 | Digital-twin frame for a flood simulator | Flood only, a year old |
| [geoHazard_engine](https://github.com/JSeungHO/geoHazard_engine) | MIT | 0 | 11-10 | Cesium hazard simulation for flood and quake | Tiny, unproven |
| [ICUC12-Hackathon-UrbanHeat](https://github.com/GFDRR/ICUC12-Hackathon-UrbanHeat) | GPL-3.0 | 2 | 2025-08-27 | World Bank urban heat hackathon notebooks | Method reference |

No hackathon entry found is worth forking. No public code was found for the UNDRR scorecard or the City Resilience Index; they can be cited as frameworks only, and no verified URL is recorded here.

## Follow-up tickets

Filed from this research: #i14 twin spike, #i15 exposure counter, #i16 re-housing script, #i17 shelter and transit siting, #i18 energy sizing, #i19 bonus satellite model. The tool-call log (#i7) shipped while this research ran; compare it with the hook and FastMCP findings in section 4.
