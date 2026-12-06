# Hazard simulations on toolkit data (`tools/hazards/`)

Tickets #i26 and #i24 (`grid_design.py`). Every hazard the twin or the film shows is driven by the toolkit's layers; every input file comes from a logged call; whatever the data does not give is an assumption and says so in the result file. Results and numbers for Seattle: [docs/research/seattle-simulations.md](../../docs/research/seattle-simulations.md).

**Scored exposure stays the toolkit's.** The scripts also report scenario exposure, explicitly labelled as our own model. Modelled residents/buildings affected are conditional estimates that explain the scenario and never replace `check_city` or the toolkit's worst-case masks

## Run

A city is an entry in [`cities.json`](cities.json): the `call_id` of each export it needs. The scripts find the files through `data/calls/`.

```bash
uv run python tools/hazards/river_flood.py --city seattle --log
uv run python tools/hazards/coast_flood.py --city seattle --log
uv run python tools/hazards/ground.py      --city seattle --log
uv run python tools/hazards/wildfire_spread.py --city seattle --log
uv run python tools/hazards/earthquake_loss.py --city seattle --trials 512 --log
uv run python tools/hazards/scenario_report.py  # after both: refresh only their measured research sections
uv run --with networkx python tools/hazards/grid_outage.py --city seattle --log
uv run --with networkx --with pypsa --with highspy python tools/hazards/microgrid.py --city seattle --log   # after grid_outage.py
uv run --with networkx --with pypsa --with highspy python tools/hazards/grid_design.py --city seattle --log   # #i24, after grid_outage.py
uv run --with eclipse-sumo --with sumolib python tools/hazards/evacuation.py --city seattle --log
uv run --with landlab python tools/hazards/cloudburst.py --city seattle --rain-mm 22.6 --rain-hours 1 --rain-source "<source>" --log
```

The simulators (landlab, SUMO, PyPSA, networkx) are not in `pyproject.toml`; `uv run --with` fetches them for the run. `--log` writes the headline numbers as own-data receipts (`calllog.make_own_record`: source files and the step), keys `<city>.sim.<name>.*`. Tests of the pure parts: `tools/test_hazards.py`, part of `make check`.

## What is data, what is assumed

| Script | Hazard | Toolkit data | Our model | Assumed | Check |
|---|---|---|---|---|---|
| `river_flood.py` | River flood | Depth for 1 in 10, 100 and 500 years (JRC, 90 m), zone band, population, buildings | None: each step is a toolkit map, we only sum over it | That three return periods are shown as a sequence; any fade between them; the depth classes | Residents in the 500-year zone against `check_city` |
| `coast_flood.py` | Coastal flood | Elevation (GLO-30), water occurrence, population, the coastal zone, and `check_city`'s level (sea-level rise 2100 plus 1-in-1000-year storm tide) | Bathtub: below the level and connected to the sea | What counts as sea; still water; the steps below the top level | Overlap with the toolkit's coastal zone at every level |
| `ground.py` | Earthquake, liquefaction, landslide, wildfire | Shaking (5 km), liquefaction and landslide classes (1 km), wildfire classes, population, buildings, substations, roads | None: a read-out of who and what stands in each zone | "In a zone" for a point means half or more of its 100 m cell | Residents per zone equal `check_city` |
| `wildfire_spread.py` | Forest-edge fire | WUI categories, fractional land cover, canopy height, elevation, runtime plan | Published stochastic cellular automaton, eight neighbours, fuel/wind/slope transition probabilities | Seattle fuel mapping, ignitions, east wind, transferred clock, maintained planting effectiveness; no spotting | State accounting, treatment subset under paired random edges, WUI overlap/enrichment and counterfactual siting solve |
| `earthquake_loss.py` | Seattle Fault planning loss | Toolkit rock PGA (native 5 km), liquefaction classes (1 km), footprint/height, runtime plan, candidate facilities | Published Hazus equivalent-PGA fragilities and settlement damage, paired Monte Carlo damage states | Building types/code, groundwater, foundation, event PGA proxy, resident allocation, facility usability rule | Normalised probabilities, inventory/resident totals in every draw, Monte Carlo means against analytical expectations, intensity/code/settlement sensitivities |
| `grid_outage.py` | Grid loss (attack, accident, or a hazard taking substations out) | Substations, power lines, population, zone bands | Graph of substations and lines (networkx): which loss leaves which substation without a path to a source | Nearest connected substation serves each cell; 300 m snap; where power enters; a substation in a zone is lost | Residents hung on substations equal the city's population; the list of substations the map leaves unconnected |
| `microgrid.py` | The same, answered | Residents and roof area of the darkened district, solar yield (`solar_pvout`) | PyPSA with HiGHS, one bus, hourly: smallest battery that carries the district through the cut | Load per resident (national average, sourced), hourly shapes, critical share, an average solar day | Energy balance of every solve; the no-solar case against a hand sum |
| `grid_design.py` | Grid attacked (#i24), defender's view | The same as the two rows above, plus the power plants (listed only) | The outage study for every single loss and every pair, today and with microgrids; PyPSA sizing per district | The design rule (a microgrid where 5% of the residents or more live), critical load only for 72 h, a microgrid always islands and is never hit | No microgrid gives the numbers of `grid_outage.json`; lit, critical-only and dark sum to the residents |
| `evacuation.py` | River flood | Roads (class only), zone band, population, liquefaction and landslide zones for shelter ground | SUMO, car by car, 1 s steps | Lanes, speeds, two-way roads, residents per car, departure window, shelter sites | Every car accounted for; a tail cut off by the end time is reported INCONCLUSIVE |
| `cloudburst.py` | Cloudburst (not a toolkit hazard) | Elevation, water occurrence | landlab OverlandFlow, adaptive time step | Uniform rain from a cited source, no drains or infiltration, one roughness | Water balance: rain in equals water on the grid |

## Earthquake, liquefaction, landslide: what the tools can and cannot show

`ground.py` remains a zone read-out: shaking is one value per 5 km, liquefaction and landslide susceptibility classes per 1 km. The added `earthquake_loss.py` estimates conditional damage distributions with **assumed** construction types; it cannot identify an individual building's true vulnerability or simulate seismic waves. Its Seattle Fault M7.2 label names a published DNR scenario and supplies the liquefaction magnitude correction; the demand remains the toolkit's probabilistic rock PGA, explicitly a proxy rather than that event's ShakeMap. No pipe/bridge failure, operational clearance or safety claim follows

## Outputs

`data/hazards/<city>/`, all committed:

| File | For |
|---|---|
| `river_flood.json`, `img/river_rp10.png`, `river_rp100.png`, `river_rp500.png` | Steps with numbers; transparent depth overlays, EPSG:4326, corners = `bounds` in the JSON |
| `river_flood_buildings.json` | One row per building wet at 1 in 500 years: id, centre, depth per return period |
| `coast_flood.json`, `img/coast_<level>cm.png` | Bathtub steps and overlays, same placement |
| `ground.json` | Residents per class, buildings, substations and road km per zone |
| `grid_outage.json`, `grid_outage_cells.json` | Cases (N-1, N-2, per hazard) with `dark_index`; per 100 m cell its residents and substation index, so a viewer can darken cells |
| `microgrid.json` | Battery size per cut length |
| `grid_design.json`, `img/grid_design.png` | Per case `dark_index` and `critical_only_index`, today and with the design, on the cells of `grid_outage_cells.json`; districts with their battery; the curve of one more microgrid at a time |
| `evacuation.json`, `evacuation_trips_<k>.json` | Arrival curves, shelter sites; one path per car with times (deck.gl TripsLayer shape) |
| `cloudburst.json`, `img/cloudburst_overlay.png` | The run and its overlay for the box |
| `compare.json`, `compare.md` | Every scenario, today against the new city (#i110) |
| `flood_wave.json`, `wave/wave_NNN.png`, `flood_wave.npz` | The river flood arriving frame by frame, for the twin and for a 3D scene ([format](#the-flood-wave-i111)) |
| `wildfire_spread.json`, `wildfire_spread/fire[_plan]_NNN.png`, `wildfire_spread.npz` | Vegetation fire states, burned vegetation area versus full reached-cell footprint, today/plan residents and retained-building equivalents, planting and fire-margin counterfactuals |
| `earthquake_loss.json`, `earthquake_loss/quake_NNN.png`, `earthquake_loss/quake_plan_NNN.png`, `earthquake_loss.npz` | Conditional damage-state distributions, facility screening probabilities and intensity-sensitivity overlays; frames are **not elapsed earthquake time** |
| `img/*.png` (others) | Pictures for the docs |

Overlays are plain lat/lon images placed by their four corners; across one city that is off by under 20 m against a Mercator map.

## The flood wave (#i111)

**Historical illustration.** The physical river/coast scenarios in [#i139 below](#physical-river-and-storm-tide-i139) supersede this assumed-clock animation on the pitch and film fly-through paths. The old animation remains available as an explicitly labelled illustration

`uv run python tools/hazards/flood_wave.py --city seattle --log` writes a river flood arriving in the box `wave_box` of `cities.json` (Seattle: the Duwamish valley), one frame every 10 minutes.

**What it is.** The last frame is the toolkit's river depth map for 1 in 100 years (`flood_river_rp100`), cut to the box; the run checks this (largest difference 0 cm). Every frame before it is our own illustration: the front starts at the southern, upstream end of the box and travels through the cells that end up wet, 1.5 m/s along permanent water and 0.15 m/s over ground; at a cell the water surface starts 4 m under its final height and reaches it 3 hours later. All four numbers are assumed. No flow is solved and no volume is conserved, so the order in which places get wet is plausible and the clock is not a forecast. The toolkit has no hydrograph, no discharge and no river bed to run a real model on.

**Three files, one manifest.** `data/hazards/<city>/flood_wave.json` is the file both consumers read:

| Field | Content |
|---|---|
| `label`, `kind`, `assumptions`, `check` | What to print next to the picture, and what was checked |
| `bounds` | `[west, south, east, north]`, outer cell edges, EPSG:4326. Every frame and array has these corners |
| `grid` | `rows`, `cols` (584 x 584 for Seattle), 20 m cells, row 0 is the north edge |
| `frames[i]` | `minute`, `overlay` (PNG path), `wet_km2`, `max_depth_m`, `residents_in_water_today`, `residents_in_water_plan`, `buildings_in_water_today`, `buildings_in_water_plan` (of them still standing after the plan), `wet_km2_on_plan_park_or_wetland`, `share_of_wet_ground_on_plan_park_or_wetland` |
| `depth_stack` | Name and arrays of the `.npz` |

- `wave/wave_NNN.png`: transparent picture per frame (pale cyan shallow, blue from 4 m), for a map. The twin plays these.
- `flood_wave.npz`, for a 3D scene: `depth_cm[frame, row, col]` uint16, `elevation_m[row, col]` float32 (the toolkit's GLO-30 surface model, roofs and trees included), `arrival_min[row, col]` (NaN where never wet), `minutes[frame]`, `bounds`. Water surface height = `elevation_m + depth_cm / 100` where `depth_cm > 0`. Read with `numpy.load(path)`.

**After the plan** the same water meets the plan's residents and the buildings that still stand; the plan's parks and wetlands do not change the water. Seattle, last frame: 18.09 km² wet, 5,234 residents in water today, 0 in the new city, 5,286 buildings of which 2,572 remain, 22.3% of the wet ground is park or wetland in the new city. The box holds the valley, not the whole city, so these are below the city-wide 1-in-100-year numbers (9,303 residents).

## Today against the new city (#i110)

`cities.json` names the plan raster (`plan`) and its style (`plan_style`). It is the **shown** plan: `shown_plan.py` solves the style of `tools/designer.py` once more and writes residents today, residents after the plan and the share of each cell's buildings that stay (`buildings_kept`). Rerun it whenever the plan rules change, then every script below, then `compare.py`:

```bash
uv run python tools/hazards/shown_plan.py --city seattle --style compact_sponge
# river_flood.py, coast_flood.py, cloudburst.py, grid_outage.py, microgrid.py, grid_design.py, evacuation.py as above
uv run python tools/hazards/compare.py --city seattle --log
```

`river_flood.json`, `coast_flood.json`, `cloudburst.json`, `grid_outage.json`, `grid_design.json` and `evacuation.json` carry a `design` block: the same water, the same lost substations, the same cells, over the residents after the plan and over today's buildings that still stand after it. `compare.py` lines all of it up with the scored zone counts as `compare.json` (numbers with receipts `<city>.compare.*`) and `compare.md` (the table, and per row what is toolkit data and what is our model). The plan is our own model. Seattle: [data/hazards/seattle/compare.md](../../data/hazards/seattle/compare.md).

The scored earthquake/liquefaction, landslide and wildfire rows in `compare.json` remain zone read-outs. Separate wildfire and earthquake model comparisons are in their own manifests; they do not enter the scored exposure table

## Wildfire and Seattle Fault loss models (#i138)

Both model commands above read the plan path from `cities.json` at run time and record the plan/source SHA256 hashes. Rerun after adopting a plan, then `scenario_report.py` to refresh their measured research sections while preserving the others; neither model rewrites the plan. Both run on local CPU, with no Modal app or spending

Wildfire uses [Freire & DaCamara (2019), baseline N1 after Alexandridis](https://nhess.copernicus.org/articles/19/169/2019/). Each burning cell tries eight adjacent fuel cells once and becomes consumed vegetation. Transition probability multiplies vegetation, density, directional terrain slope and wind terms. A uniform dry wind from east at 20 m/s is a stress assumption informed by [Mass et al. (2021)'s regional September 2020 east-wind analysis](https://journals.ametsoc.org/view/journals/wefo/36/5/WAF-D-21-0028.1.xml), **not a measured Seattle event**. Four separated ignitions prioritise the greatest woody-WUI share. The toolkit classes describe land-cover/WUI categories, not ordered severity ranks, so a numeric "highest class" would be misleading

The Portugal-calibrated 20-minute clock transfers to a nominal 100 m analytical grid whose actual dimensions are recorded. Slope-angle unit, wind and 10/40-minute sensitivities expose this uncertainty. Maintained orchard/meadow cells use the plan's actual treatment-assignment rule, with an **assumed 80% local reduction** in incoming ignition probability, **weighted by the freed built footprint's fraction of that cell**. Existing forest is preserved; treating the whole 100 m cell is only an explicitly optimistic sensitivity. Weaker/stronger local effects are tested. The one-cell margin is a receiving-homes restriction, not cleared vegetation: its comparison resolves the current housing rules with only the wildfire margin removed, retaining flood margins and zone exclusions. It holds planting fixed to isolate siting. Reached buildings mean centroids in cells with burning/consumed vegetation, never proven structural ignition

The fire model reports weak WUI enrichment, not observed-fire validation. Strong directional wind can reduce total area in this adjacent-cell model; the no-wind sensitivity may be larger. This is a dry-east-wind stress run, not a maximisation over all possible worst fires. No ember spotting, suppression, fuel-moisture observations, crown-fire coupling or building-to-building ignition is modelled. No mass or energy conservation is claimed; finite state transitions and monotonic reached-cell accounting are checked instead

Earthquake uses [Washington DNR's published M7.2 Seattle Fault scenario](https://dnr.wa.gov/sites/default/files/2025-03/ger_seismic_scenario_seattle.pdf) as event context and [FEMA Hazus 5.1](https://www.fema.gov/sites/default/files/documents/fema_hazus-earthquake-model-technical-manual-5-1.pdf), Tables 5-28/29 for lognormal **equivalent-PGA** structural fragilities, Tables 4-10/11/13 and 5-32 for liquefaction/settlement, and Table 8-29 for substation screening. These are not spectral-displacement curves silently applied to PGA. The reference spectrum, site class and distance assumptions do not match a calibrated Seattle Fault event: 0.75×, 1× and 1.5× toolkit PGA are explicitly assumed demand sensitivities

Footprint and height do not establish construction/code: W1/W2 and C1L/M/H, moderate code, 3 m/storey, 5 ft groundwater and shallow foundations are stated assumptions. Both cities use the same vulnerability mix, with no invented retrofit benefit. Every resident is assigned a local floor-area-weighted proxy, including virtual resident-only proxies where no stock is mapped. New physical plan buildings are unplaced here: building results cover today's stock and its retained equivalents, **not total future building losses**. Site usability means none/slight proxy damage; access, services, routes, power supply, capacity and inspection clearance remain unmodelled

`frames[]` has `overlay`, optional `overlay_plan`, and `residents_affected_today/plan`, `buildings_affected_today/plan`; each PNG uses `bounds=[west,south,east,north]`, EPSG:4326, row 0 north. NPZ arrays and units are named in each manifest's `state_stack`. Quake frames contain their own distributions; `distributions` and `infrastructure` at the manifest root refer to the central 1× case. Percentiles are conditional Monte Carlo sampling variability, not uncertainty bounds on unknown inventory or true event demand

The explorer registers `wildfire_spread` and `earthquake_loss`, with play/scrub, explicit Today/Plan overlay selection and source/assumption/check details. The quake panel shows every damage state and conditional facility probabilities. The 2080 camera editor uses the same registry and selects the overlay by Today/Proposed phase. Choose **Wildfire and Seattle Fault · own scenario models** for the bundled 76-second inspection route, which holds high quake sensitivity on the final frame. Toolkit worst-case maps remain separate selections

Tests: `tools/test_wildfire_spread.py`, `tools/test_earthquake_loss.py`, exporter regression in `tools/test_twin_tools.py`, and JS playback/side-selection tests. Context7 returned its monthly-quota error during development; official library documentation and installed APIs were used as the fallback, with sources recorded in the scripts/manifests

## Sponge streets and rain courts (#i119)

[Measured results and all assumptions](../../docs/research/seattle-sponge-streets.md). Reproduce the unchanged control, initially-empty storage with zero infiltration, a 5 mm/h sensitivity and initially-full stores:

```bash
uv run --with "landlab==2.12.0" --with "numpy==2.5.5" python tools/hazards/sponge_streets.py --log
```

The existing cloudburst solver adds finite local storage through `--sponge-mode`. It writes `sponge_streets.{json,csv}`, `sponge_cells.geojson`, `sponge_<mode>.{json,npz}` and `img/sponge_*`, keeping the original cloudburst result and the shown plan unchanged. Every water balance includes the storage compartment and infiltration. The GeoJSON connects Leon's accepted agent parks to the experiment box; those sites are outside it, so this test gives them no claimed hydraulic benefit

## Physical river and storm tide (#i139)

```sh
uv run python tools/hazards/physical_flood.py --city seattle --log --write-docs
# After a plan change, reuse the selected, explicitly assumed river discharge:
uv run python tools/hazards/physical_flood.py --city seattle --hazard river --q <selected-discharge> --log
uv run python tools/hazards/physical_flood.py --city seattle --hazard coast --log --write-docs
uv run python -m unittest tools.test_shallow_water tools.test_physical_flood
```

`shallow_water.py` solves continuity and local-inertial shallow-water momentum on shared finite-volume faces. Wetting/drying uses one donor limiter per cell; stage-boundary exchange and finite storage have separate volume ledgers. This is an independent implementation of the local-inertial approximation, not Landlab, a full momentum solver, a forecast, or a safety assessment. It omits momentum advection. `physical_flood.py` prepares terrain, fits one river inlet amplitude, runs separate today/retention scenarios and writes validation/sensitivity evidence

All outer computational faces are impermeable; designated interior stage cells approximate the open estuary/offshore boundary and exchange signed water volume with the reservoir. Domain truncation can affect routing. No open-boundary, tidal-datum or unresolved-channel calibration is claimed

- **Data:** the logged 20 m EPSG:4326 exports, GLO-30 surface elevation (30 m source), JRC RP500 river depth (90 m source), water occurrence, population, buildings and `check_city`'s coastal level 3.517 m. The five-by-five computational aggregation is approximately **67 × 99 m**, not square 100 m terrain observations. Population uses exact block sums, including partial edge blocks. The EPSG:4326 output corners and actual metre dimensions are in each manifest
- **River:** terrain is unchanged; an assumed hydrograph rises over three hours, then holds to hour twelve. The Green River upstream reach is outside the export: the hydrograph enters the southernmost available mapped Duwamish channel. A fixed 0 m outlet stage and an initially dry channel are assumptions. Calibration varies only discharge, never paints target depth onto the solution. The JSON contains every tested amplitude, the objective, predeclared acceptance (IoU ≥0.5, union depth RMSE ≤3 m) and measured error; an unmet tolerance stays explicit
- **Coast:** an offshore Puget Sound stage rises from the toolkit's 0.976 m future sea-level baseline to 3.517 m over six hours, then holds. The Ballard Locks wall is an assumed raster section near the real structure, not surveyed gate geometry or a storm certification. The sea is propagated from western Puget Sound after closing the wall. Lakes receive no storm-tide forcing. GLO-30 is EGM2008; the missing local tidal-datum conversion remains a limitation
- **Plan:** every run reads the configured current plan raster and shown style, records their SHA-256, and uses #i119 street/court/basin dimensions. Restored wetlands add 0.30 m ponding over half a cell; basin/wetland capacity uses the larger, avoiding double counting. Manning roughness is 0.04 today and 0.10 on restored cells. No infiltration, initially empty storage, unlimited local capture; unavailable capacity and +25% roughness are sensitivities. Unavailable capacity represents the surface-flow effect of full stores that do not drain; it does not add unobserved initial stored water to the ledger. This is a planning scenario, not an engineered drainage design
- **Exposure:** at least 5 cm on non-permanent city land. Existing buildings are sampled by centre; the plan count is weighted surviving footprints and excludes unplaced new buildings. Both hydraulic water and residents change between today and plan. The coastal fine-grid connectivity diagnostic reruns the old bathtub with and without the lock wall; its difference defines the lake-shore comparison, including southern Lake Washington. The historical 933.6 plan residents are not hard-coded

Files under `data/hazards/seattle/`:

| File | Contract |
|---|---|
| `physical_river.json`, `physical_coast.json` | `label`, `kind`, `model`, `inputs`, `assumptions`, `check`, `bounds`, `frames`, `warning`, `sensitivity`; a frame has `minute`, `overlay`, `overlay_plan`, residents/buildings in water today/plan, depth and area |
| `physical_river/`, `physical_coast/` | Separate north-first RGBA PNGs for today and retention, one per ten-minute frame; bounds EPSG:4326 |
| `physical_river.npz`, `physical_coast.npz` | `depth_m`, `depth_m_plan`, legacy-compatible `depth_cm`/`depth_cm_plan`, `elevation_m`, **`surface_m`/`surface_m_plan` for film** (EGM2008 metres, NaN dry), `arrival_min`/`arrival_min_plan`, `velocity_x_m_s`/`velocity_y_m_s` (east/south), plan equivalents, `storage_m`/plan, `minutes`, `bounds` |
| `physical_river_calibration.json`, `physical_river/mismatch.png` | Full inlet-amplitude search; signed depth mismatch diagnostic (red extra, blue missing); NPZ `toolkit_rp500_depth_m` and `mismatch_m` retain the comparison arrays |

The explorer and 2080 fly-through register IDs `physical_river` and `physical_coast`. Today/Plan changes the water images as well as the exposure. The pitch and film paths finish on each city's fully forced twelve-hour water state; peak **resident exposure** frames are separately reported; the toolkit RP500 map remains separately selectable. The fly-through drapes source-map overlays, not a physical 3D water mesh; film consumers can use `surface_m` directly

Warning fields separately give first land water → peak wet area/depth and first resident exposure → peak resident exposure, at ten-minute output resolution. Their clocks are from assumed forcing. The six-hour `hazard_ml/extreme_water` forecast horizon is context only; no forecast coupling or guaranteed warning interval is claimed. Numerical and file checks reject mass errors, negative/nonfinite depths, wrong clocks/corners, inconsistent water surfaces and missing/misaligned PNGs

Landlab OverlandFlow and [ANUGA's GPU backend](https://anuga.readthedocs.io/en/latest/parallel/use_gpu_offloading.html) were evaluated using current official documentation after Context7 returned a quota error. Explicit boundary/storage accounting and the small local grid favoured this solver. ANUGA GPU requires an offload-enabled compiled extension; no Modal job was launched and planned/actual Modal spend is **$0**. Finer GPU terrain would not supply missing river bathymetry, levees, drains or hydrographs

The separate [physical landslide runout](#physical-landslide-runout-i137) imposes assumed releases on real elevation and solves their motion; it does not turn susceptibility into a trigger forecast or enter the scored zone-count table

## Physical landslide runout (#i137)

```bash
uv run python tools/hazards/landslide_runout.py --city seattle --log
uv run python tools/hazards/landslide_validation.py > data/hazards/seattle/landslide_validation.json
```

`landslide_runout.py` solves an **own depth-averaged granular model**, rather than animating susceptibility. Continuity and both horizontal momenta use conservative donor-cell finite volumes. Gravity and the free-surface pressure gradient accelerate the layer; stopping Coulomb friction and semi-implicit quadratic Voellmy drag resist it. Vertical thickness on a horizontal local grid, earth-pressure coefficient 1, constant density, maximum time step 0.1 s and adaptive CFL bound 0.2. It is a deliberately small first-order solver, not RAMMS, a calibrated forecast or a safety assessment

Data: toolkit Copernicus GLO-30 surface elevation exported on an angular 20 m grid (actual cells about 13.5 m east × 19.9 m north), 1 km susceptibility class shares, fine population, building centres and the current `cities.json` plan raster. **No very-high class is present in Seattle.** Candidates have a majority high-class share, positive residents removed and 90th-percentile real slope >=20°. Rank by removed residents × tan(slope); choose three with >=500 m separation. The full ranking is retained, so the geographically distinct selection is not confused with the three highest neighbouring pixels. The prior film cell r201c108 is moderate, not high; its current-plan residents are read at run time

Assumptions: the release is imposed at time zero, with a 55 m across-slope × 40 m along-slope ellipse intersected with >=18° real ground in the highest class. Peak depths 1 / 2 / 3 m taper to zero; low / central / high mobility pairs these with mu 0.30 / 0.20 / 0.10 and xi 100 / 200 / 400 m/s². This is a combined sensitivity envelope, not return periods or independent parameter attribution. [RAMMS's developer FAQ](https://ramms.ch/faq/) supplies the central granular reference; [a published parameter sensitivity study](https://www.nature.com/articles/s41598-025-20303-3) spans those friction values. [Seattle Emergency Management](https://www.seattle.gov/emergency-management/disaster-impacts/all-hazards/landslides) describes common shallow failures under 6–10 ft deep, supporting our assumed shallow-depth range, not the assumed ellipse or volume. Constant 2,000 kg/m³ density and impact coefficient 1 are our assumptions; pressure = rho × speed² is a cell-scale stagnation proxy at today's building centres, not structural load or damage prediction

| Output under `data/hazards/seattle/` | Content |
|---|---|
| `landslide_runout.json` | Primary high-mobility run's `bounds`, `label`, `kind`, `assumptions`, `check`, `frames` and state path; all three locations and all nine sensitivities, full candidate ranking, source links and current-plan SHA-256 |
| `landslide/<cell>_<low\|central\|high>_NNN.png` | Transparent thickness per 2 s, north-first EPSG:4326 outer corners from that site's `bounds` |
| `landslide/<cell>_<variant>.npz` | `seconds[F]`; `thickness_m`, east/north velocity, cumulative `reached`, cumulative `peak_pressure_kpa` [F,R,C]; original elevation, bed, release, assumed soil bottom, maximum depth/speed, final deposit and moving remainder [R,C] |
| `landslide/<cell>_<variant>_buildings.json` | Reached building ids/centres, current-plan retained share, peak cell-scale pressure proxy |
| `landslide_validation.json` | Reproducible synthetic analytic-time and spatial-refinement diagnostics, separate from Seattle event validation |
| `img/landslide_runout_contact.png`, `img/landslide_runout_section.png` | Source-terrain contact sheet and soil/scarp section, generated from the saved arrays |

**Film coordinates.** `x_m[col]` is approximate local east from the west edge, `y_m[row]` north from the south edge, row 0 north; all heights and thicknesses are metres, with no vertical exaggeration. For exact placement in the existing city film scene use float64 `easting_m[R,C]`, `northing_m[R,C]` in EPSG:32610 and subtract the film model's projected origin. Do not treat the approximate local x/y axes as UTM. Surface at frame i = `bed_m + thickness_m[i]`; exposed scarp is the gap between `elevation_m` and `bed_m` as material clears. A closed soil prism can be meshed between `soil_bottom_m` and `bed_m`, with side faces at the patch perimeter; the 20 m soil-bottom depth is display geometry, not measured geology. `deposit_m` is final thickness where speed <=0.1 m/s; `still_moving_m` retains the rest. NumPy arrays load directly in Blender's Python; the film can interpolate frames but must retain the assumed-scenario label

**Counts and checks.** A cell is reached once thickness crosses 0.10 m at any solver substep. Every frame has cumulative and current-flow residents today/plan and cumulative buildings today/plan. People remain gridded; retained buildings are fractional shares, new buildings have no point locations. The same motion is laid over both cities; removing residents does not improve the physical slope. Mass balance, nonnegative thickness, cumulative boundary contact, a two-times-coarser primary-site run and low/central/high sensitivity are reported; tests check static friction, mass/momentum conservation and an analytic Voellmy incline. The 240 s endpoint is not claimed fully stopped: high scenarios retain moving tails. No trigger, pore pressure, entrainment, fragmentation, water interaction, building blockage or building damage is solved. GLO-30 includes roofs and trees. No real Seattle slide is calibrated; scored `check_city` susceptibility counts remain unchanged

The explorer lists **Landslide runout on real terrain**, simulation id `runout`, displaying the high-mobility sensitivity (3 m peak release, mu 0.10, xi 400 m/s²). The central and low cases remain in the manifest and state files. The 2080 editor offers the same id; `/future.html?path=seattle-landslide-runout` plays the primary slope today then under the plan and leaves the final runout switched on. This is a draped map overlay in the twin; the physical height fields and soil volume are supplied to the film separately. The existing `landslide` id remains the toolkit source-zone view

Live integration check (with the twin served locally and the separate DevTools Chrome on port 9333): `cd twin && node future/check-runout.mjs http://127.0.0.1:5297 /absolute/output/folder`. It owns one background tab, loads all 121 images, scrubs the explorer, plays the 29-second route at real speed and checks its high-sensitivity endpoint in Proposed. A regression test also verifies that a paused map refreshes when asynchronous textures finish loading; no second scrub is needed

The artifact test checks both the configured plan path and its SHA-256. After a plan revision, rerun `landslide_runout.py --city seattle --log` before quoting these counts or running `make check`; an archived older TIFF does not satisfy the configured-plan check
