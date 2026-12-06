# Open data for the Smart systems (power, transport, shade, shelters)

> Written before the Seattle decision of 5 December: current Seattle numbers are in [docs/research/seattle-design.md](seattle-design.md) and [README.md](../../README.md)

Ticket context: the "Smart" criterion (15 points) in [challenge-brief.md](../challenge-brief.md): grid sized for the hottest cooling demand, transit and roads where people live, shade and water where heat lands, shelters and routes out on safe ground. Researched 5 December 2026 by web search and page fetch. **Verified** means the page or a catalogue record for it was read on that day; **unverified** means it came only from search snippets or memory and needs a click before use.

Read this together with [pangeai-mcp.md](pangeai-mcp.md): the toolkit already has substations, power lines, power plants, roads, railways, waterways, `tree_height` (10 m), `land_cover`, `water_occurrence`, `cooling_degree_days` (28 km) and `solar_*`/`wind_*`. External sources below fill what the toolkit lacks: transit service, shelters, hospitals and schools, street trees, finer canopy, demand curves.

**Rule that matters for scoring:** judges re-run numbers from the tool-call log, and one made-up number zeroes a category. A number taken from an external file is not a toolkit receipt. Either (a) use the external data only to **place** things (a shelter point, a tram stop) and read the numbers that justify the place back through `read_sites` / `check_city` with `save_shapes`, or (b) log the external file (URL, download date, hash, row count) in `data/calls/` so it can be re-checked. Ask the organisers which they accept (open question).

## Top 5 to use first

| # | Source | Why first | City | Smart system |
|---|---|---|---|---|
| 1 | GSI 指定緊急避難場所・指定避難所データ (official evacuation sites, per hazard type) | Official, current, CSV/GeoJSON, flags each site per hazard (flood, tsunami, quake, landslide, storm surge, fire). Load into `save_shapes`, then `read_sites` tells which shelters sit inside today's hazard zones: a strong, re-checkable story | Kōchi | Shelters |
| 2 | GTFS feeds: Tosaden tram + bus (CC BY 4.0) / SFMTA Muni | Stops and frequency are what "transit where people live" means; stop points into `read_sites` with `population` gives residents near service | Kōchi / SF | Transport |
| 3 | 国土数値情報 P04 hospitals (2020), P29 schools (2023), S12 station ridership (2024), all CC BY 4.0 | National, clean, small files; schools are the usual shelters, hospitals must be on safe ground | Kōchi | Shelters, transport |
| 4 | SF Street Tree Inventory (DataSF `tkzw-k3nq`, PDDL) + SF Urban Tree Canopy (`55pv-5zcc`) | Tree-by-tree points, public domain; the best street-tree data of the four cities | SF | Shade |
| 5 | Meta/WRI 1 m canopy height (CC BY 4.0, S3, no account) | Global, 1 m: shade at street scale where the toolkit's `tree_height` is 10 m; works for all four cities | All | Shade |

Runner-up for power: OSM power data through Open Infrastructure Map / Overpass (ODbL) to see substation voltage and lines in detail, plus the toolkit's own `substations` / `power_lines` export, which already comes from OSM/Overture.

## 1. Energy: grid, demand, cooling

| Name | URL | Coverage | Resolution | Format | Licence | Access | Places | Status |
|---|---|---|---|---|---|---|---|---|
| Open Infrastructure Map (OSM power: substations, lines with voltage, plants) | https://openinframap.org/about | Global | Feature level | Web map; data via Overpass (GeoJSON) or raw OSM | ODbL (OSM); analysis CC BY | Overpass Turbo for small extracts; Shapefile/GPKG exports sold by Infrageomatics | Grid: where substations and HV lines are, headroom for new load | Verified |
| Overpass API / Geofabrik extracts (`power=substation`, `power=line`) | https://overpass-turbo.eu, https://download.geofabrik.de | Global | Feature | GeoJSON, OSM PBF, Shapefile | ODbL | Free, no key | Grid | Unverified (well known, not fetched) |
| HIFLD Electric Power Transmission Lines | https://catalog.data.gov/dataset/electric-power-transmission-lines | USA | Feature, 69 to 765 kV | Shapefile, GeoJSON, REST | US public domain | Free download | SF grid | Verified (catalogue). **Substations layer**: access level shown as "restricted public" on one record, EIA says substation locations are not published; treat as unavailable |
| EIA-930 Hourly Electric Grid Monitor | https://www.eia.gov/electricity/930-content/about.html | USA, by balancing authority (CAISO, and sub-regions such as PG&E) | Hourly, from July 2015 | CSV, JSON, XLSX, API | US public domain | Free; API key for API | SF: peak demand on hot days vs. capacity | Verified |
| NREL End-Use Load Profiles (ResStock, ComStock) | https://www.nrel.gov/buildings/end-use-load-profiles ; S3 `s3://oedi-data-lake/nrel-pds-building-stock/` | USA, county aggregates (SF = one county) | 15-min, by building type and end use (cooling separate) | Parquet, CSV | CC BY 4.0 (unverified, OEDI default) | Web viewer, spreadsheets, S3 `--no-sign-request` | SF: cooling share of building load, today and under hotter weather | Verified (pages); licence unverified |
| Shikoku area demand (四国電力送配電 エリア需給実績) | Not found by search | Shikoku area | 30-min (by analogy with TEPCO's page) | CSV (expected) | Unknown | Not located; every Japanese grid company must publish under OCCTO rules | Kōchi peak demand | **Unverified**: find on the Shikoku Electric Power Transmission site |
| Copernicus ERA5-Land hourly | https://cds.climate.copernicus.eu/doi/10.24381/cds.e2161bac | Global, 1950 to ~3 months ago | 0.1° (~9 km), hourly | GRIB, NetCDF | CC BY 4.0 | CDS account + API (`cdsapi`), or Google Earth Engine | Historic cooling degree days (finer than the toolkit's 28 km projection) | Verified |
| C3S climate indicators for Europe (`sis-ecde-climate-indicators`) | https://cds.climate.copernicus.eu/datasets/sis-ecde-climate-indicators | Europe | 0.25°, 2005 to 2100 | NetCDF | CC BY 4.0 | CDS account | Lisbon, Hamburg: projected HDD/CDD (base 22 °C for CDD, differs from the toolkit's 18 °C) | Verified (search) |
| C3S Atlas (annual CDD from CMIP6) | https://cds.climate.copernicus.eu/datasets/multi-origin-c3s-atlas | Global | ~1° to 0.25° | NetCDF | CC BY 4.0 | CDS account | Cross-check of the toolkit's `cooling_degree_days` | Verified (search) |
| Hotmaps (EU heat demand, floor area, 100 m) | https://www.hotmaps-project.eu (unverified URL) | EU-28 | 100 m (hectare) | GeoTIFF | CC BY 4.0 | Download / WMS | Hamburg, Lisbon: heating and building floor area; cooling layer not confirmed | Unverified |

Use the toolkit first: `export_features` with `substations`, `power_lines` (kV), `power_plants` (MW), and `read_sites` with `distance_to:substations`. These give receipts; the sources above add demand and detail.

## 2. Transport: GTFS, roads, ridership

| Name | URL | Coverage | Resolution | Format | Licence | Access | Places | Status |
|---|---|---|---|---|---|---|---|---|
| Tosaden Kōtsū streetcar GTFS | https://www.transit.land/feeds/f-tosadentraffic~streetcar~jp | Kōchi tram (only tram network of the candidates in a hazard-heavy city) | Stops, trips, timetables | GTFS-JP (zip) | CC BY 4.0 (stated on the bus feed record) | Transitland (free API key) or ODPT catalogue | Transit where people live; which tram stops sit in flood zones | Verified (search; Transitland page refused direct fetch). Service 2026-08-01 to 2027-04-30 |
| Tosaden Kōtsū regular bus + airport bus GTFS, GTFS-RT | https://www.transit.land/feeds/f-tosadentraffic~regularbus~jp | Kōchi bus network | Stops, trips | GTFS-JP, GTFS-RT | CC BY 4.0 | As above | Bus coverage | Verified (search) |
| JR Shikoku Bus (Kōchi) GTFS | https://www.transit.land/feeds/f-jr~shikoku~bus~kochi~gtfs~jrbus~otochi | Kōchi bus routes | Stops, trips | GTFS-JP | CC BY 4.0 | Transitland | Bus | Verified (search). **No JR Shikoku rail GTFS found**; use the toolkit `railways` and S12 stations |
| 国土数値情報 S12 駅別乗降客数 (station ridership) | https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-S12-2024.html | Japan, all stations | Per station, years 2011 to 2024 | GML, Shapefile, GeoJSON | CC BY 4.0 | Free download | Kōchi rail ridership by station | Verified |
| 国土数値情報 N10 緊急輸送道路 (emergency transport roads) | https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-N10.html | Japan, Kōchi file `N10-15_39` | Road lines | GML, Shapefile | **Non-commercial** | Free download | Official evacuation and supply routes: check which run through flood zones | Verified (2015 is latest listed for Kōchi) |
| SFMTA Muni GTFS | https://www.sfmta.com/reports/gtfs-transit-data ; producer URL `https://muni-gtfs.apps.sfmta.com/data/muni_gtfs-current.zip` | SF Muni (bus, rail, cable car) | Stops, trips | GTFS | SFMTA Transit Data License Agreement (must accept) | Direct zip | Transit where people live | Verified (search + Mobility Database record) |
| 511 SF Bay open transit data | https://511.org/open-data/transit | All Bay Area operators (Muni, BART, Caltrain...); `operator_id=RG` gives one regional feed | Stops, trips, history by month | GTFS, GTFS-RT | 511 terms (linked PDF, not read) | Free API key, 60 requests/hour | Regional transit incl. BART | Verified |
| SFMTA Muni ridership by route and month | https://www.sfmta.com/reports/average-daily-muni-boardings-route-and-month-pre-pandemic-present | SF, per route | Monthly average daily boardings | Dashboard, Excel export | Not stated | Download from dashboard | Which routes carry people | Verified (search). No stop-level boardings found |
| Muni Stops, Muni Simple Routes (DataSF) | https://catalog.data.gov/dataset/muni-stops | SF | Feature | CSV, GeoJSON, Shapefile | DataSF (PDDL typical; unverified) | Free | Stop map | Verified (catalogue) |
| Carris Metropolitana GTFS | https://api.carrismetropolitana.pt/gtfs | Lisbon metro area buses | Stops, trips | GTFS | Not checked | Free API, no key | Lisbon bus | Verified (search) |
| Metro de Lisboa GTFS | https://www.transit.land/feeds/f-eyckr-metrodelisboa ; https://mobilitydatabase.org/feeds/gtfs/tld-716 | Lisbon metro, 4 lines | Stops, trips | GTFS | Not checked | Transitland / Mobility Database | Lisbon metro | Verified (search). Carris city bus/tram feed: `f-carris~pt` on Transitland, currency unverified |
| HVV GTFS | https://mobilitydatabase.org/feeds/gtfs/mdb-2899 ; source Hamburg Transparenzportal | Hamburg region, all modes | Stops, trips, monthly update | GTFS | dl-de/by-2-0 | Transparenzportal download | Hamburg transit | Verified (search) |
| Mobility Database / Transitland (catalogues) | https://mobilitydatabase.org , https://www.transit.land | Global | Feed catalogue | GTFS | Per feed | Free | Finding any city's feeds | Verified |
| Roads | Toolkit `export_features` `roads` (OSM/Overture) | All | Feature | GeoJSON | ODbL | MCP | Roads where people live | Use the toolkit (receipt) |

## 3. Shade and heat: canopy, street trees, water

| Name | URL | Coverage | Resolution | Format | Licence | Access | Places | Status |
|---|---|---|---|---|---|---|---|---|
| Meta / WRI global canopy height v1 | https://registry.opendata.aws/dataforgood-fb-forests/ ; also on Earth Engine (https://gee-community-catalog.org/projects/meta_trees/) | Global (2009 to 2020 Maxar imagery, mixed dates) | ~1 m | Cloud GeoTIFF + GeoJSON of image dates | CC BY 4.0 | S3 `s3://dataforgood-fb-data/forests/v1/alsgedi_global_v6_float/`, no account | Shade at street scale; which streets lack trees | Verified. A v2 (`forests/v2/`, DINOv3-based) exists: https://registry.opendata.aws/dataforgood-fb-forestsv2/ (not fetched) |
| SF Street Tree Inventory (DataSF `tkzw-k3nq`) | https://data.sfgov.org/d/tkzw-k3nq | SF, ~196,000 trees (2022 count, unverified now) | Point per tree, species, planting date, DBH | CSV, JSON, GeoJSON, API (Socrata) | PDDL (public domain) | Free | Shade, planting gaps | Verified (catalogue; last modified 2026-11-04 on one record) |
| SF Urban Tree Canopy (DataSF `55pv-5zcc`) | https://data.sfgov.org/Energy-and-Environment/SF-Urban-Tree-Canopy/55pv-5zcc/about | SF | Polygons from 2010 NAIP + LiDAR (13.7% canopy) | Shapefile, GeoJSON | DataSF terms | Free | Canopy baseline (old: 2010) | Verified (search) |
| SF heat map: cooling centres, pools, fountains | https://sf.gov/heat | SF | Points | Web map only | n/a | No download found | Cooling refuges | Verified page; no dataset |
| Lisbon Arvoredo (municipal trees) | https://dados.cm-lisboa.pt/dataset/arvoredo | Lisbon | Point per tree, bimonthly update | GeoJSON, ArcGIS FeatureServer | CC0 | Free | Shade | Verified (search) |
| Lisbon "Percursos Climate Walks" | https://dadosabertos.cm-lisboa.pt/dataset/percursos-climate-walks | Lisbon | Lines | GeoJSON | Not checked | Free | Shaded walking routes, water, green corridor | Verified (search) |
| Hamburg Straßenbaumkataster (street trees) | Transparenzportal: https://suche.transparenz.hamburg.de (search "Straßenbaumkataster") | Hamburg, ~220,000 street trees (unverified count) | Point per tree | WFS, GeoJSON, CSV | dl-de/by-2-0 | Free | Shade | Verified that it exists and licence (OSM wiki); exact dataset URL unverified |
| Copernicus Urban Atlas Street Tree Layer | https://land.copernicus.eu/en/products/urban-atlas | EU cities (Lisbon, Hamburg) | Polygons, ~2018 | GeoPackage | Copernicus free licence | EU Login | Shade (EU cities) | Unverified |
| Toolkit `tree_height` (ETH, 10 m), `land_cover` (WorldCover 10 m), `water_occurrence` (30 m), `waterways` | see pangeai-mcp.md | Global | 10 to 30 m | GeoTIFF / GeoJSON | Various | MCP | Shade and water **with receipts** | Use first for any number |
| Kōchi street trees | none found | | | | | | | No open street-tree list found for Kōchi; use Meta 1 m canopy + toolkit `tree_height` |

## 4. Shelters and evacuation: sites, hospitals, schools, fire, routes

| Name | URL | Coverage | Resolution | Format | Licence | Access | Places | Status |
|---|---|---|---|---|---|---|---|---|
| GSI 指定緊急避難場所・指定避難所データ | https://www.gsi.go.jp/bousaichiri/hinanbasho.html ; download https://hinanmap.gsi.go.jp/index.html | Japan, sites registered by each municipality | Point per site, flags per hazard (flood, landslide, storm surge, quake, tsunami, large fire, inland flood, volcano) | CSV, GeoJSON | GSI content terms of use (attribution, PDL-compatible); must pass on the usage notes | Accept terms on download page, pick municipality | Shelters on safe ground: overlay with toolkit hazard zones | Verified. Best single source for Kōchi |
| 国土数値情報 P20 避難施設 | https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-P20.html | Japan; Kōchi file `P20-12_39_GML.zip` | Point; capacity (収容人数), area, hazard flags | GML, Shapefile | **Non-commercial** | Free | Shelters with **capacity** (GSI lacks capacity) | Verified. Old: 2012 |
| 国土数値情報 P04 医療機関 | https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-P04-2020.html | Japan; Kōchi `P04-20_39` | Point; hospitals, clinics | GML, Shapefile, GeoJSON | CC BY 4.0 | Free | Hospitals on safe ground | Verified (2020) |
| 国土数値情報 P29 学校 | https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-P29-2023.html | Japan; Kōchi `P29-23_39` | Point | GML, Shapefile, GeoJSON | CC BY 4.0 | Free | Schools (usual designated shelters) | Verified (2023) |
| 国土数値情報 P17 消防署 | https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-P17.html | Japan; Kōchi `P17-12_39` | Points + jurisdiction polygons | GML, Shapefile | **Non-commercial** | Free | Fire stations | Verified (2012) |
| 国土数値情報 N10 緊急輸送道路 | see section 2 | Kōchi | Lines | | Non-commercial | | Evacuation and supply routes | Verified |
| Kōchi City tsunami evacuation buildings (津波避難ビル) | https://www.city.kochi.kochi.jp (per-building PDF sheets, e.g. `/uploaded/attachment/181787.pdf`) | Kōchi City | Per building: capacity, height, elevation, tsunami arrival time | PDF only | City copyright | Manual | Vertical evacuation | Verified as PDFs; **no CSV found** |
| California tsunami hazard area (CGS) | https://gis.conservation.ca.gov/server/rest/services/CGS/IW_Tsunami_Hazard_Area/FeatureServer/0 ; https://www.conservation.ca.gov/cgs/tsunami/maps | California incl. SF | Polygons, field "Evacuate" | ArcGIS REST, Shapefile | CA public; "for evacuation planning" | Free | Evacuation zone boundary for SF | Verified (2022 data) |
| CA Licensed and Certified Healthcare Facility Listing (CDPH, with HCAI crosswalk) | https://catalog.data.gov/dataset/licensed-and-certified-healthcare-facility-listing-6e3f9 | California | Point (lat/lon via "Healthcare Facility Locations" file), monthly | CSV | CC BY (per dataset, check) | Free | SF hospitals | Verified (catalogue) |
| HCAI hospital seismic ratings (SPC) | https://hcai.ca.gov/data/data-resources/healthcare-facility-attributes/ | California acute hospitals | Per building | CSV/XLSX | Not checked | Free | Which hospitals stand after a quake | Verified (search) |
| SF City Facilities (DataSF) | https://catalog.data.gov/dataset/city-facilities-b8c69 | SF city-owned/leased | Point/polygon | CSV, GeoJSON | PDDL (one record) | Free | Candidate shelters (rec centres, libraries) | Verified (catalogue). Fire stations not confirmed in it; SFFD list: https://sf-fire.org/node/91 (addresses only) |
| SF cooling centres (libraries) | https://sfpl.org/services/cooling-centers | SF | List | Web page | n/a | Manual | Heat shelters | Verified (search) |
| OSM amenities (`amenity=hospital|school|fire_station|shelter`, `emergency=assembly_point`) | Overpass (see section 1) | Global | Feature | GeoJSON | ODbL | Free | Fallback for Lisbon/Hamburg and gaps | Unverified (well known) |
| Lisbon, Hamburg official shelters | not researched in depth | | | | | | | Open: check dados.cm-lisboa.pt (Proteção Civil) and Transparenzportal |

## Notes and gaps

- **Licences:** P20, P17, N10 (Japan) are non-commercial; fine for a hackathon, but PangeAI's participation agreement gives PangeAI a marketing licence on our project, so prefer the CC BY sets (GSI, P04, P29, S12, Tosaden GTFS) where both exist. SFMTA GTFS needs its licence accepted by a human.
- **Biggest gap:** Kōchi electricity demand (Shikoku area hourly demand) was not located; for SF, EIA-930 + ResStock/ComStock cover it.
- **Resolution honesty:** toolkit cooling degree days are 28 km (city-wide). Saying so, and using ERA5-Land (9 km) or the 1 m canopy only to *place* shade, fits the brief's "naming where the plan hits these limits counts toward proof".
- **Fast path for Kōchi:** GSI shelters + P04 + P29 + Tosaden GTFS, all into `save_shapes` → `read_sites` with hazard layers and `population` → receipts for every number.
