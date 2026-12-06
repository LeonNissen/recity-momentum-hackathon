# PangeAI toolkit: MCP server, tools, layers, film plugin

Sources: the challenge website, read on 5 December 2026, data version 2026-11-30c ([full text](../raw/pangeai-challenge-site.md)), and the live server. **Checked live on 5 December 2026, about 15:12 PT:** `list_layers` returned 40 layers, 35 available and 5 pending, receipt `call_id` `e4ed8844b6adfe00`, data version `2026-12-02b` (newer than the page). Layer names, units and resolutions below match that answer. Tool descriptions and argument names are from the server's own tool schemas. Tried live since: `find_place`, `check_city`, `export_features` for all 8 kinds, `export_grid` and `find_scenes` (results in [city-candidates.md](city-candidates.md) and [twin/README.md](../../twin/README.md), which also lists the fields each feature kind carries). `read_sites` was tried for #i63 ([server check](../design/seattle/server-check.md)). `save_shapes` followed by `read_sites` on the saved ref was tried for #i95 on 5 December, about 20:00 PT (receipts `510c16f4ad15774a` and `1713e93aa85bcf3d`): the ref works as `sites_ref`, the `zone_share` per polygon equals our 100 m grid's share, and `residents_in_zone` / `built_m2_in_zone` are today's layers under the polygon times that share, not the `residents` and `built_m2` we set, which are only echoed. Details in [tools/README.md](../../tools/README.md), "Shapes hand-in".

## Connecting

| Step | What | Who |
|---|---|---|
| 1 | Sign up at `https://app.pangeai.com/hackathon?code=tum-hackathon-2026` with Google, Microsoft or email, and tick the participation agreement (summary below). The normal PangeAI sign-up does not work | Each teammate, by hand |
| 2 | The server is in this repo's `.mcp.json` as `pangeai` (`https://mcp.pangeai.com/mcp`, HTTP). In Claude Code run `/mcp`, pick `pangeai`, sign in and click Accept. An agent can also start it: it calls the server's `authenticate` tool, opens the link it gets in a browser, and the human signs in to PangeAI there and clicks Accept; the tools then load in that session without a restart | Each teammate, once per machine |
| 3 | Check: `health` answers "ok" with the organization id, `list_layers` answers with a `call_id` | Agent |

Sign-in is OAuth, so there is no key to put in `.env`.

What the account is (Felix's, created 5 December): plan "Free", a personal organization named after the user, so each teammate works in an own organization. The web app shows "Upgrade to PangeAI Pro and enjoy unlimited messages"; the organisers said on 5 December that the Free plan has all Pro features for attendees and that PangeAI/Geoffrey usage is unlimited during the hackathon ([raw/organiser-chat-1205.md](../raw/organiser-chat-1205.md), 13:18 and 13:41). Do not upgrade: it costs money ([AUTO-2]). A ref from `save_shapes` is, by the tool's own description, usable by "any teammate or judge", so shapes cross organizations; not yet tried.

Participation agreement, in short (full text linked on the sign-up page): we keep ownership of the project; PangeAI gets a non-exclusive, perpetual, free licence to show it for marketing, and may use names, university, team name, photos and video without approval; the account is temporary and ends on a date PangeAI announces; no confidential or personal data may be uploaded; Delaware law.

## How a call behaves

- Each call gets up to 45 seconds. A big job replies "call again with the same arguments"; do exactly that and it carries on. Asking sooner does not speed it up
- Every finished answer carries a **receipt (`call_id`)**. No receipt until the call has finished
- Maps and feature files come as download links that **expire about 5 minutes** after the reply. Save them at once
- `find_place` and `save_shapes` return a **ref**, a short key for a saved boundary or set of shapes; the other tools take it as input
- Areas for the two export tools are a box, a point with a radius up to 50 km, or a ref
- A refusal says why and what to try

## The 8 tools

| Tool | Does | Returns | Limits |
|---|---|---|---|
| `find_place` | Place name to saved city boundary | Ref, area in km², small outline | One match per call; narrow with country or admin level (2 country, 4 state, 5 to 10 districts and cities). Warns above 10,000 km² |
| `save_shapes` | Saves our own points, lines, polygons (city core, project sites) | One ref, feature count, total area | 1 to 50 features and 2,000 vertices per call; `append_to` adds to a set and returns a new ref. `residents` and `built_m2` on a feature must be numbers of 0 or more; each id once |
| `check_city` | Scores the boundary against the locks | Residents 2025; per hazard, residents and buildings in its zone; pass or fail on the residents and hazard locks; green cover and carbon today; coastal flood inputs | Boundary up to 10,000 km² and 64 grid tiles. May reply "call again" |
| `read_sites` | Layer values and hazard exposure at each site, distance to nearby features | Per site: value per layer, residents and buildings in each hazard zone, whether it is outside the boundary | 50 sites and 10 layers per call, continue from `next_offset`. Polygon up to 10,000 km², all sites up to 64 tiles. Distances to railways, substations, power lines, power plants, waterways, protected areas |
| `export_grid` | GeoTIFF of up to 10 grid layers over an area | Link; one band per layer, one per class for class layers, plus an in-zone band for hazards | Cell size 10, 20, 50, 100, 200, 500 or 1000 m. Up to 1,000,000 cells (16,000,000 across bands) and 64 tiles. Grid layers only |
| `export_features` | GeoJSON of buildings, roads, railways, substations, power lines, power plants, waterways or protected areas | Link and feature count | Area up to 2,500 km² and 150,000 features. Too big comes back split into 4 smaller areas. A big export keeps building; call again after about 10 seconds |
| `find_scenes` | Clearest Sentinel-2 scene at a point (for the bonus model) | Link to the 10 m colour image, date, footprint | Date range up to 10 years, under 60% cloud. Whole scene, clip it yourself. A plain URL that does not expire in 5 minutes |
| `list_layers` | Every layer with unit, resolution, years, zone rule for hazards, live or coming | One row per layer | Filter by theme: hazard, people, land, energy, climate, infrastructure, imagery |

The server lists more tools than these 8: `health`, `get_organization`, `check_viability`, `list_projects`, `search_datasets`, `get_dataset`, `select_dataset`, `start_analysis`, `get_analysis`, `get_analysis_artifact`, `search_chats`, `answer_prompts`. They belong to the PangeAI product, are not named in the challenge brief and their schemas were not read; the judges' yardstick is the 8 above.

### Argument names (from the server's schemas)

| Tool | Arguments |
|---|---|
| `find_place` | `name` (required), `country` (name or ISO code), `admin_level` (2 to 10) |
| `save_shapes` | `features` (required; each with `id`, `geometry` in lon/lat GeoJSON, optional `properties` with `residents` and `built_m2`), `append_to` (ref) |
| `check_city` | `boundary_ref` (required, 16 hex characters), `official_ref` (official boundary to compare against) |
| `read_sites` | `layers` (required, up to 10; layer names or `distance_to:<kind>`), exactly one of `sites` (inline features) or `sites_ref`, `offset`, `boundary_ref` |
| `export_grid` | `area`, `layers` (up to 10), `cell_m` (10 to 1000), all required |
| `export_features` | `area`, `kind` (`buildings`, `roads`, `railways`, `substations`, `power_lines`, `power_plants`, `waterways`, `protected_areas`), both required |
| `find_scenes` | `point` as `[lon, lat]`, `start`, `end` (dates, at most 10 years apart), all required |
| `list_layers` | `group` (optional: `hazard`, `people`, `land`, `energy`, `climate`, `infrastructure`, `imagery`) |

`area` is an object with exactly one of `bbox` (`[west, south, east, north]`), `point` (`[lon, lat]`) with `buffer_km` (up to 50), or `shapes_ref`.

Every answer has the same envelope: `ok`, `call_id`, `data_version`, `summary`, `payload`, `files`, `pending`, `sources`, `caveats`, `retry_after_s`.

Details the schemas add to the page:

- `read_sites` replies are cut at 20,000 characters, so fewer than 50 sites can come back; continue from `next_offset`
- `export_grid`: at `cell_m` 100 or finer, the people band times the `<hazard>:in_zone` band, summed, equals `check_city`'s residents in the zone. Coarser cells "can be several times off for a small zone", so count at 100 m. Summing the people band over a boundary ref gives `check_city`'s population without clipping
- `export_features`: building heights are sparse outside the US, which matters for a 3D twin of a non-US city (#i2, #i3). `building_height_100m` (JRC, 2018) is the fallback
- `check_city` reports built m² in each hazard zone, not a building count
- `export_features` buildings carry `height_m`, `height_source` and `num_floors`, each often empty. Share with `height_m` within 1 km of the centre: San Francisco 94%, Hamburg 18%, Lisbon 2%, Kōchi 0%
- `find_place` returns the admin level it found, which is not always the city: Hamburg comes back as the state (with Neuwerk island), Wellington only as the region, over the size limit
- `flood_coast` is only modelled within 25 km of a storm-tide station. Hamburg lies outside: "not modelled for 99.99% of residents"
- `save_shapes`: one invalid feature refuses the whole call. Simplify a large boundary first

## When a place is in a hazard zone (from `list_layers`)

This is the rule the judges' re-run counts with.

| Hazard | In the zone when | Worst case | Compared hazard by hazard |
|---|---|---|---|
| `flood_river` | Depth over 0 and not permanent water (water occurrence 75% or more). Catchments under 500 km² are not modelled; depths over 10 m are treated as suspect | 1-in-500-year flood | Yes |
| `flood_coast` | Below the coastal flood level and connected to the sea, the level falling 0.5 m per km inland. Defences are not modelled | 1-in-1000-year storm tide on 2100 sea level, SSP5-8.5, 83rd percentile | Yes |
| `liquefaction` with `quake_pga` | Liquefaction class high or very high (codes 4, 5) and `quake_pga` at least 0.1 g. Shaking of 0.1 g or more is a zone of its own and counts for the two-hazard lock (seen live for Lisbon), but its comparison is "via liquefaction"; the two count once | The map, where 475-year shaking reaches 0.1 g | Yes, as one hazard |
| `landslide` | Class moderate or above (codes 3, 4, 5) | The map | Yes |
| `wildfire` | A wildland-urban-interface class (codes 1 to 4) or burned in any year 2017 to 2024 | WUI 2020 and any burn 2017 to 2024 | Yes |
| `hot_days` | At least 30 days a year above 35 °C (90th percentile of the climate models, SSP5-8.5). PangeAI calls the threshold "a leaning" | 2041 to 2060 | "No, city-wide": the whole city is in or out |

Consequences (our reading): heat cannot be reduced by moving people inside the city, so it scores through the Smart systems (shade, cooling demand), not through the Hazard-proof count. `street_heat`, one of the 5 pending layers, "becomes heat's zone when it lands". Wildfire is a counted hazard on the server although the deck's worst-case slide leaves it out. `flood_river_rp100` and `flood_river_rp10` are value layers; the zone uses the 500-year map.

Licences the server states: `quake_pga` (GEM 2023) is CC BY-NC-SA, non-commercial; `liquefaction` is ODbL share-alike; buildings, roads and the other features are ODbL (OpenStreetMap, Overture). Several others are marked "terms not read" by PangeAI itself.

## The 40 layers

Resolution is at the equator.

### Hazard (11, all live)

| Name | Measures | Unit, resolution | Source |
|---|---|---|---|
| `flood_river` | Depth, 1-in-500-year river flood | m, 90 m | JRC global river flood hazard v2.1 |
| `flood_river_rp100` | Depth, 1-in-100-year river flood | m, 90 m | same |
| `flood_river_rp10` | Depth, 1-in-10-year river flood | m, 90 m | same |
| `flood_coast` | Depth from storm tide plus sea-level rise, 2100 | m, 30 m | Copernicus GLO-30 DEM, COAST-RP, IPCC AR6 |
| `sea_level_2100` | Sea-level rise by 2100 | m | IPCC AR6 (Garner et al.) |
| `storm_tide_rp1000` | 1-in-1000-year storm tide | m | COAST-RP |
| `quake_pga` | Peak ground acceleration, 475-year return period | g, 5 km | GEM Global Seismic Hazard Map 2023 |
| `liquefaction` | Likelihood the ground liquefies | class, 1 km | Zorn and Koks |
| `landslide` | Likelihood the ground slides | class, 1 km | NASA (Stanley and Kirschbaum) |
| `wildfire` | Where homes meet wildland (2020), recent burns (2017 to 2024) | class, 10 m | Global WUI 2020; NASA MODIS |
| `hot_days` | Days a year above 35 °C, 2041 to 2060 | days, about 28 km | NASA NEX-GDDP-CMIP6 |

### People (2 live, 2 coming)

| Name | Measures | Unit, resolution | Source |
|---|---|---|---|
| `population` | Residents 2025 | people per hectare, 100 m | JRC GHSL |
| `built_surface` | Built-up surface 2025 | m² per hectare, 100 m | JRC GHSL |
| `night_lights` (coming) | Night lights 2024 | 500 m | VIIRS |
| `travel_time` (coming) | Travel time to services | | |

### Land (7 live, 1 coming)

| Name | Measures | Unit, resolution | Source |
|---|---|---|---|
| `land_cover` | Land cover type 2021 | class, 10 m | ESA WorldCover 2021 |
| `tree_height` | Canopy height 2020 | m, 10 m | ETH Zurich |
| `greenness` | NDVI 2024 | NDVI, 250 m | NASA MODIS |
| `water_occurrence` | Share of months with water, 1984 to 2021 | %, 30 m | JRC Global Surface Water |
| `elevation` | Ground height | m, 30 m | Copernicus DEM GLO-30 |
| `slope` | Ground slope | degrees, 30 m | from GLO-30 |
| `biomass` | Above-ground carbon in plants, 2010 | Mg C per hectare, 300 m | NASA ORNL DAAC |
| `soil_carbon` (coming) | Carbon in the soil | 250 m | OpenLandMap |

### Energy (4, all live)

| Name | Measures | Unit, resolution | Source |
|---|---|---|---|
| `solar_pvout` | Solar panel yield, long-term average | kWh per kWp a day, 1 km | Global Solar Atlas 2.0 |
| `solar_ghi` | Sunshine on flat ground | kWh per m² a day, 250 m | Global Solar Atlas 2.0 |
| `wind_speed_100m` | Wind speed at 100 m | m/s, 1 km | Global Wind Atlas 3 |
| `wind_power_100m` | Wind power density at 100 m | W/m², 1 km | Global Wind Atlas 3 |

### Climate (1 live, 2 coming)

| Name | Measures | Unit, resolution | Source |
|---|---|---|---|
| `cooling_degree_days` | Cooling degree days, 2041 to 2060 | degree days a year (base 18 °C), about 28 km | NASA NEX-GDDP-CMIP6 |
| `street_heat` (coming) | Heat at street level | | |
| `air_quality` (coming) | Air quality | | |

### Infrastructure (9, all live)

| Name | Measures | Source |
|---|---|---|
| `buildings` | Footprints with height (features) | Overture Maps, OpenStreetMap |
| `building_height_100m` | Building height on a 100 m grid, 2018 | JRC GHSL |
| `roads`, `railways`, `substations`, `waterways`, `protected_areas` | Features | Overture Maps, OpenStreetMap |
| `power_lines` | With voltage in kV | Overture Maps, OpenStreetMap |
| `power_plants` | With capacity in MW | WRI Global Power Plant Database |

### Imagery (1, live)

`scene`: true-colour Sentinel-2 from 2017 on, 10 m, through `find_scenes`.

## Counting rules

- Residents in a zone come from the 2025 population layer at 100 m, counting only the part of each cell inside both our shape and the hazard zone
- A hazard counts toward the lock at 10,000 residents in its zone, or 5% of the city if that is fewer. The lock applies to today's city, not to the plan (organiser answer of 5 December, [challenge-brief.md](../challenge-brief.md))
- Stated limits of the data: heat and cooling are about 28 km, so they set the city's climate and not one street's. Liquefaction and landslide are 1 km classes. No live traffic or sensor data. Naming where the plan hits these limits "counts toward proof"

## When a tool says no

| Message | Why | Do |
|---|---|---|
| Area too large | Over 10,000 km² or 64 tiles (`check_city`, `read_sites`); over 64 tiles (`export_grid`); over 2,500 km² (`export_features`) | Save only the urban core with `save_shapes`; for `export_features` export each of the 4 areas it returns |
| Place not found | No match, no boundary at that admin level, or outside the given country | Other spelling, country or admin level |
| Too many features | Over 150,000 in the area | Export each smaller area it returns |
| Too many cells | Over 1,000,000, or 16,000,000 across bands | Use the cell size and band count it suggests |
| Unknown layer, or not available | Misspelt, or one of the 5 coming layers | Use the suggested name, check `list_layers` |
| Busy or timeout | No free slot, or a read ran out of time | Wait the seconds it gives, call again |

## Film: demoreel

A Claude Code plugin from PangeAI that makes the one-minute film: PangeAI intro, our project in action, our team, PangeAI outro.

- Install once per machine: `claude plugin install demoreel --marketplace PangeAI-Inc/demoreel`
- In the project folder say "make a video of our hackathon project". It drafts a storyboard first, then records the app and cuts it
- Output: one 60-second MP4, 1920x1080, with captions and our music
- It asks for project name and team, one sentence on what it does, where it runs (URL or repo) and **one music track of at least 60 seconds, which we must bring**
- Needs ffmpeg, Node.js with npx and Python 3. Tested on macOS
- **Slow:** in PangeAI's test, 9 seconds of 3D footage took about 10 minutes with no progress shown. Start early
- Rewrite every caption; the starter text is a placeholder. Only numbers with a receipt
- Record with internet on if the twin loads its map library from the web

## What this means for how we build (our reading)

1. **The call log is part of the product.** Every number shown in the twin needs its `call_id`, and one unbacked number zeroes a category. Log every toolkit call from the first one (#i7)
2. **The toolkit gives data, not a twin.** `export_features` returns building footprints with height as GeoJSON and `export_grid` returns hazard rasters as GeoTIFF. The 3D fly-through is ours to build (#i3)
3. **The score is a comparison with today's city:** residents and buildings in each hazard zone, before and after, hazard by hazard. `check_city` gives the baseline; `save_shapes` features carry `residents` and `built_m2`, but `read_sites` does not read a redesigned city back: tried on 5 December, it counts today's residents and built surface under a saved polygon and only echoes the two attributes (#i95). The count on the attributes is the organisers' re-run
4. **City size is capped by the tools:** 10,000 km² for `check_city`, 2,500 km² and 150,000 buildings per `export_features` call. A very large city means many exports
5. **Download inside 5 minutes, commit the file.** Data files belong in the repo; note that `.gitignore` currently excludes `data/raw/`
