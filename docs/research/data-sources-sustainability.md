# Data sources: Sustainable (15 points)

> Written before the Seattle decision of 5 December: current Seattle numbers are in [docs/research/seattle-design.md](seattle-design.md) and [README.md](../../README.md)

Research for the "Sustainable" criterion of the [challenge brief](../challenge-brief.md): "Clean power sited on the solar and wind atlases, and land kept green or carbon-rich against today (land cover, biomass, soil carbon)". Written 5 December 2026. Companion to [pangeai-mcp.md](pangeai-mcp.md) (toolkit layers) and [city-candidates.md](city-candidates.md).

**Rule for the twin and the film:** a number shown to judges must come from the PangeAI toolkit with a `call_id`. The sources below are for (a) citing the same origin datasets the toolkit uses, (b) design decisions at finer grain than the toolkit (which roof, which park), and (c) method. Any number we compute from them must be labelled as ours, with source and method, and should be cross-checked against a toolkit read (`read_sites`, `export_grid`, `check_city`).

Verification legend: **V** = URL opened (HTTP 200) or confirmed by search on 5 Dec 2026; **V\*** = URL exists but blocked automated access (403/503/timeout), confirmed by search results; **U** = unverified, from memory, check before citing.

## Top 5 to use first

| # | Source | Why first | Judged number it backs |
|---|---|---|---|
| 1 | **Global Solar Atlas 2.x** (PVOUT, GHI GeoTIFF) | Origin of toolkit `solar_pvout` / `solar_ghi`; same values, so citation is consistent. Gives kWh per kWp per day for any site | Clean power: MWh/year = kWp installed x PVOUT x 365, sited where PVOUT is highest |
| 2 | **Global Wind Atlas** (v3 in toolkit, v4.0 released June 2025, incl. offshore EEZ) | Origin of `wind_speed_100m` / `wind_power_100m`; v4 and the 250 m native grid show offshore and ridge sites the 1 km toolkit grid smooths out | Wind sited on the atlas: W/m² and m/s at each turbine site |
| 3 | **ESA WorldCover 2021 v200** (10 m) | Origin of toolkit `land_cover`, which `check_city` uses for "green land today". Use it to draw parks/greening on real classes and to keep a before/after class tally | Green hectares today vs plan |
| 4 | **Spawn & Gibbs 2020, ORNL DAAC 1763** (AGB + BGB carbon 2010, 300 m) | Origin of toolkit `biomass` ("Mg C/ha, 300 m, 2010, NASA ORNL DAAC") behind `check_city`'s "biomass carbon today". Includes below-ground and uncertainty layers the toolkit does not expose | Carbon in plants today vs plan (t C, x 3.67 for t CO2) |
| 5 | **City-scale rooftop solar**: Google Solar API (SF HIGH quality; Japan MEDIUM in parts), plus PLATEAU 3D model for Kōchi and SF Planning/DataSF layers | Turns "sun" into per-roof kWh. Kōchi has a PLATEAU 2023 model (building geometry); SF has the best coverage worldwide | Rooftop MWh/year per building, totals by district |

Soil carbon: toolkit `soil_carbon` is still pending (OpenLandMap, 250 m). Use **SoilGrids 2.0 SOC stock 0-30 cm** (CC BY 4.0) as the interim and say so; switch to the toolkit layer when it lands.

## Which origin dataset is behind each toolkit layer

From `list_layers` (data version 2026-12-02b). The "most likely exact product" column is our inference, to cite consistently.

| Toolkit layer | Toolkit says | Most likely exact product (cite as) | Finer / newer alternative |
|---|---|---|---|
| `solar_pvout` | Global Solar Atlas 2.0, 1 km | GSA PVOUT, 30 arcsec, long-term average (Solargis model), World Bank/ESMAP, CC BY 4.0 | Google Solar API (per roof); NSRDB (Americas, 2-4 km, hourly); PVGIS (EU, hourly) |
| `solar_ghi` | Global Solar Atlas 2.0, 250 m | GSA GHI, 9 arcsec | NSRDB; NEDO METPV-20 (Japan, 835 stations, hourly) |
| `wind_speed_100m`, `wind_power_100m` | Global Wind Atlas 3, 1 km | GWA 3.x, native 250 m, DTU/World Bank, CC BY 4.0 (toolkit resampled to 1 km) | GWA 4.0 (2025); NEDO NeoWins (Japan offshore); NREL offshore wind resource (US) |
| `land_cover` | ESA WorldCover 2021, 10 m | ESA WorldCover 10 m 2021 v200, CC BY 4.0 | Dynamic World (10 m, near real time, CC BY 4.0); JAXA HRLULC Japan v25.04 (10 m, 2020/2022/2024); Copernicus Urban Atlas (EU) |
| `tree_height` | ETH Zurich, 10 m, 2020 | Lang et al. 2023 global canopy height 2020, CC BY 4.0 | Meta/WRI canopy height 1 m (v1 2024, v2 2026), CC BY 4.0 |
| `greenness` | NASA MODIS NDVI 2024, 250 m | MOD13Q1 v6.1 NDVI | Sentinel-2 NDVI 10 m (via `find_scenes` imagery or Dynamic World) |
| `biomass` | NASA ORNL DAAC, 2010, 300 m | Spawn & Gibbs 2020, doi:10.3334/ORNLDAAC/1763 | ESA CCI Biomass v7.0 (100 m, annual 2015-2024); GEDI L4B (1 km, 2019-2023) |
| `soil_carbon` (pending) | OpenLandMap, 250 m | Hengl & Wheeler 2018 SOC content, doi:10.5281/zenodo.1475457, CC BY-SA 4.0 | SoilGrids 2.0 SOC stock 0-30 cm (t/ha), CC BY 4.0 |
| `protected_areas` (features) | Overture Maps, OpenStreetMap | OSM `boundary=protected_area` via Overture, ODbL | WDPA (authoritative, but restrictive licence, see below) |
| `power_plants` | WRI Global Power Plant Database | GPPD v1.3 (2021), CC BY 4.0 (U) | National registers (e.g. Japan FIT/FIP registry, U) |

## Solar resource

| Source | URL | Coverage | Resolution | Format | Licence | Access | Supports | Ver. |
|---|---|---|---|---|---|---|---|---|
| Global Solar Atlas (PVOUT, GHI, DNI, temp) | https://globalsolaratlas.info (download: /download, terms: /support/terms-of-use) | Global land 60N-45S | PVOUT 30" (~1 km), GHI 9" (~250 m) | GeoTIFF, AAIGRID, EPSG:4326 | CC BY 4.0 | Free download per country/region; web point query | PV yield per site; matches toolkit | V |
| NSRDB (NREL, now NLR) | https://developer.nlr.gov/docs/solar/nsrdb/ (old nsrdb.nrel.gov) | Americas (GOES), plus Himawari Asia and India sets | ~2-4 km, 5-60 min, 1998-present | CSV/HDF5 via API; bulk S3 `nrel-pds-nsrdb` | Open (US gov) | Free API key | Hourly SF profile; matching PV to cooling demand peaks | V (NREL domains timed out from here; NLR docs found by search) |
| PVWatts / SAM | https://pvwatts.nrel.gov (U: may have moved to nlr.gov) | Global via NSRDB/other weather | Point | API/JSON | Open | Free API key | Annual kWh for a defined system | U |
| PVGIS (JRC) | https://re.jrc.ec.europa.eu/pvg_tools/en/ | Europe, Africa, Asia, Americas | ~3-5 km (SARAH) | API, CSV/JSON | Free, EU reuse | No key | Lisbon/Hamburg hourly PV yield cross-check | V |
| Google Solar API | https://developers.google.com/maps/documentation/solar (coverage: /coverage) | US HIGH (0.1 m aerial), Japan MEDIUM in parts (added Oct 2024), EU (EEA restrictions since Jul 2025) | Per building, 0.1-0.25 m | JSON (`buildingInsights`), GeoTIFF (`dataLayers`: DSM, flux, mask) | Google Maps Platform ToS: paid, caching limits, no redistribution | API key + billing (free credit) | Per-roof kWh/yr, panel count, shade | V (coverage per city: check map) |
| Google Project Sunroof data explorer | https://sunroof.withgoogle.com | US cities | Aggregated by city/zip | Web, CSV (U) | Google ToS | Web | SF city rooftop total as a sanity check | V |
| NEDO solar radiation DB (METPV-20, MONSOLA-20) | https://www.nedo.go.jp/seika_hyoka/nissharyou.html | Japan, 835 points | Station, hourly 2010-2018 | CSV via web | NEDO terms (U) | Free web | Kōchi hourly GHI; Kōchi is among Japan's sunniest prefectures | V |
| REPOS (MoE Japan renewable potential) | https://repos.env.go.jp/web/ | Japan | 500 m mesh / municipality | Web map, some downloads (manual Ver 5.0, Mar 2026) | Gov. of Japan terms (U) | Free web | Official Kōchi city rooftop/ground PV and wind potential (MW, MWh) to compare our plan against | V |
| PLATEAU 3D city model, Kōchi 2023 | https://www.geospatial.jp/ckan/dataset/plateau-39201-kouchi-shi-2023 ; tools: https://www.mlit.go.jp/plateau/ | Kōchi city | LOD1/2 buildings | CityGML, 3D Tiles, MVT | PLATEAU site policy (open, attribution) | Free download | Roof areas and heights for Kōchi (toolkit has 0% heights there); MLIT open-source PV potential tool runs on it | V |
| SF Solar Map (SF Environment) | https://sf.solarmap.org | SF | Per roof (2010s) | Web | City | Web | Historic per-roof potential; dated | U (timed out) |
| Hamburg Solaratlas + WFS Solarpotenzialflächen (LGV) | https://www.hamburg.de/politik-und-verwaltung/behoerden/bukea/themen/energie/energielotsen/solaratlas-169060 ; WFS metadata via geodatenkatalog.de | Hamburg | Roof surface | WFS 2.0 | dl-de/by-2.0 | Free WFS | Per-roof PV suitability | V |
| Carta de Potencial Solar de Lisboa (Lisboa E-Nova) | https://dados.gov.pt/en/datasets/carta-de-potencial-solar-de-lisboa | Lisbon | Roof raster (2012; 2018 update on request) | TIFF | CC0 (2012 version) | Free download | Per-roof irradiation | V |

Method note: PVOUT already includes typical system losses, so annual MWh = kWp x PVOUT (kWh/kWp/day) x 365 / 1000. Roof capacity rule of thumb ~0.15-0.2 kWp per m² usable roof (our assumption, state it).

## Wind (onshore and offshore)

| Source | URL | Coverage | Resolution | Format | Licence | Access | Supports | Ver. |
|---|---|---|---|---|---|---|---|---|
| Global Wind Atlas 3.x / 4.0 (DTU, World Bank) | https://globalwindatlas.info (GIS: /en/download/gis-files, licence: /en/about/license) | Global land + 200 km offshore (v3); land + EEZ (v4, June 2025) | 250 m | GeoTIFF | CC BY 4.0 | Free download | Turbine siting on mean speed and power density at 50/100/150 m; DTU says "preliminary calculations only" | V |
| NEDO NeoWins (offshore wind map, Japan) | https://neowins.nedo.go.jp (U) | Japanese coastal waters | ~500 m (U) | Web | NEDO terms | Web | Offshore wind off Kōchi; Kōchi is **not** a designated offshore promotion zone (zones are in Hokkaido, Tohoku, Kyushu, Aichi) | U (timed out) |
| NREL offshore wind resource (US West Coast) | https://maps.nrel.gov (U, moving to nlr.gov) | US EEZ | 2 km | HDF5/GeoTIFF | Open | Free | SF floating offshore wind context (Humboldt/Morro Bay lease areas, not SF itself) | U |
| EMODnet / German BSH offshore zones | U | North Sea | Polygons | WFS | Open | Free | Hamburg's power from North Sea wind (outside the city boundary: state as import) | U |

Note: inside small city boundaries (Lisbon 87 km², SF land area) utility wind rarely fits. The clean-power story is mainly rooftop/carport PV in SF, Lisbon and Kōchi; wind matters for Hamburg (and Kōchi's ridges/coast). Siting outside the boundary needs an explicit rule from the organisers.

## Land cover

| Source | URL | Coverage | Resolution | Format | Licence | Access | Supports | Ver. |
|---|---|---|---|---|---|---|---|---|
| ESA WorldCover 2020 v100 / 2021 v200 | https://esa-worldcover.org/en/data-access ; also Planetary Computer, GEE | Global | 10 m, 11 classes | COG GeoTIFF | CC BY 4.0 | Free (S3, STAC, GEE) | Toolkit origin: green ha today. 2020 vs 2021 differ in algorithm, not true change | V |
| Google Dynamic World v1 | https://dynamicworld.app ; GEE `GOOGLE/DYNAMICWORLD/V1` | Global, 2015-present | 10 m, 9 class probabilities per scene | GEE ImageCollection | CC BY 4.0 | GEE account | Recent (2025-26) green cover check vs 2021 baseline | V |
| JAXA HRLULC Japan v25.04 | https://www.eorc.jaxa.jp/ALOS/en/dataset/lulc/lulc_v2504_e.htm | Japan | 10 m, 15 classes, 2020/2022/2024 | GeoTIFF | JAXA terms, free incl. commercial (verify) | Free, registration | Kōchi: paddy, orchard, bamboo, mangrove-free coast; finer Japanese classes than WorldCover | V |
| MoE Japan vegetation map 1:25,000 (Biodiversity Center) | https://www.biodic.go.jp/kiso/vg/vg_kiso.html (data site vegetation.biodic.go.jp timed out) | Japan | 1:25,000 polygons | Shapefile | Open data in principle; terms not found | Free | Kōchi vegetation communities for planting choices | V (terms U) |
| Copernicus Urban Atlas / HRL Tree Cover Density / Street Tree Layer | https://land.copernicus.eu/en/products/urban-atlas | EU FUAs (Lisbon, Hamburg) | 1:10,000 polygons; HRL 10 m | GPKG/GeoTIFF | Copernicus free & open | Free, EU login | Lisbon/Hamburg green urban areas, street trees | V\* (503 at check) |
| SF Urban Tree Canopy (Planning) | https://data.sfgov.org/Energy-and-Environment/SF-Urban-Tree-Canopy/55pv-5zcc | SF | Polygons, from 2010 imagery + LiDAR (13.7% canopy) | GeoJSON/CSV | PDDL | Free | Canopy baseline (historic) | V |
| SF Street Tree List (Public Works) | https://data.sfgov.org/City-Infrastructure/Street-Tree-List/tkzw-k3nq | SF | Points (species, DBH) | Socrata API/CSV | PDDL (U) | Free API | Tree-by-tree carbon with i-Tree allometry | V |
| Hamburg Straßenbaumkataster; Digitaler Grünplan | https://transparenz.hamburg.de (datasets `strassenbaumkataster-hamburg`, `digitaler-grunplan-kataster-der-offentlichen-grunanlagen`) | Hamburg | Points / polygons | WFS, GML | dl-de/by-2.0 | Free | Street trees and public green baseline | V |

## Biomass and canopy (carbon in plants)

| Source | URL | Coverage | Resolution | Format | Licence | Access | Supports | Ver. |
|---|---|---|---|---|---|---|---|---|
| Spawn & Gibbs 2020 AGB + BGB carbon density 2010 | https://daac.ornl.gov/cgi-bin/dsviewer.pl?ds_id=1763 ; GEE `NASA/ORNL/biomass_carbon_density/v1` | Global | ~300 m | GeoTIFF (4: AGB, BGB, 2 uncertainty), Mg C/ha | Open, EOSDIS data use policy | Earthdata login | Toolkit `biomass` origin; add BGB for whole-plant carbon | V\* |
| ESA CCI Biomass v7.0 | https://climate.esa.int/en/projects/biomass/ ; data: https://catalogue.ceda.ac.uk/uuid/6429d1aafe1e43b9b414e4a5a7f8b903 | Global | 100 m; 2005-2012, 2015-2024 annual | NetCDF, GeoTIFF; Mg/ha AGB (x ~0.47 for C) | Not stated on page; CEDA (U) | Free, CEDA | Newer (2024) and finer than the 2010 toolkit layer; change over time | V |
| GEDI L4B gridded AGB v2.1 | https://daac.ornl.gov/GEDI/guides/GEDI_L4B_Gridded_Biomass_V2_1.html | 51.6N-51.6S (Hamburg excluded) | 1 km, 2019-2023 | GeoTIFF | Open (NASA) | Earthdata | Cross-check for SF, Lisbon, Kōchi | V |
| ETH global canopy height 2020 (Lang et al.) | https://langnico.github.io/globalcanopyheight/ | Global | 10 m | GeoTIFF | CC BY 4.0 | Free | Toolkit `tree_height` origin | V |
| Meta/WRI canopy height 1 m (v1 2024, v2 2026) | https://registry.opendata.aws/dataforgood-fb-forests/ ; https://datasets.wri.org/datasets/meta-tree-canopy-height | Global | 1 m, imagery ~2018-2020 (v1) | COG GeoTIFF on S3, no sign-in | CC BY 4.0 | `aws s3 ls --no-sign-request s3://dataforgood-fb-data/forests/` | Individual urban trees and street canopy; good for the twin and for tree-count carbon | V |

## Soil organic carbon

| Source | URL | Coverage | Resolution | Format | Licence | Access | Supports | Ver. |
|---|---|---|---|---|---|---|---|---|
| SoilGrids 2.0 (ISRIC) SOC stock 0-30 cm | https://soilgrids.org ; https://www.isric.org/explore/soilgrids | Global | 250 m | COG via WebDAV, WMS (WCS: U) | CC BY 4.0 | Free | Interim soil-carbon baseline (t C/ha); sealed soil = carbon lost, unsealing = gain | V |
| OpenLandMap SOC content (Hengl & Wheeler 2018) | https://openlandmap.org ; GEE `OpenLandMap/SOL/SOL_ORGANIC-CARBON_USDA-6A1C_M/v02`; zenodo 1475457 | Global (no Antarctica) | 250 m, 6 depths | GeoTIFF, g/kg x5 | CC BY-SA 4.0 | Free | Toolkit `soil_carbon` origin when it lands; share-alike applies to derived maps | V |

Caveat: both global SOC maps model natural soils and are weak in sealed urban cells; state this as a data limit (it "counts toward proof").

## Blue carbon and wetlands

| Source | URL | Coverage | Resolution | Format | Licence | Supports | Ver. |
|---|---|---|---|---|---|---|---|
| Global Mangrove Watch v3 (1996-2020) / v4.1 (to 2025) | https://www.globalmangrovewatch.org ; https://www.eorc.jaxa.jp/ALOS/en/dataset/gmw_e.htm | Tropics/subtropics | 25 m (v3), 10 m (v4, U) | GeoTIFF/shp | CC BY 4.0 | None of the four cities has mangroves to speak of (Kōchi is north of Japan's mangrove range; U) | V |
| Global tidal marshes 2020 (Worthington et al.) | https://doi.org/10.5281/zenodo.8420752 | Global | 10 m | GeoTIFF tiles | Not shown (U) | SF Bay marshes, Tagus estuary (Lisbon), Elbe tidal flats (Hamburg) | V\* |
| SFEI Bay Area Aquatic Resource Inventory (BAARI) / EcoAtlas | https://www.sfei.org/baari | SF Bay | Polygons | shp | U | SF baylands restoration as carbon and flood buffer | V\* (403) |
| Japan blue carbon (J-Blue Credit, seagrass/seaweed) | U | Japan | n/a | n/a | n/a | Kōchi Urado Bay seagrass/seaweed beds as optional flair | U |

## Protected areas and green space

| Source | URL | Licence | Note | Ver. |
|---|---|---|---|---|
| WDPA (Protected Planet, UNEP-WCMC) | https://www.protectedplanet.net/en/thematic-areas/wdpa ; terms: /c/terms-and-conditions | Restrictive: no redistribution, "commercial use" broadly defined (includes non-profit/individual use) | Use for checking only; do not ship WDPA polygons in the repo or the twin. Prefer toolkit `protected_areas` (OSM, ODbL) | V |
| OSM protected areas, parks (via toolkit `export_features`) | toolkit | ODbL | Already in toolkit, citable with `call_id` | V |
| Natura 2000 (EEA) | https://land.copernicus.eu/en/products/n2k (U for data location) | Open | Hamburg (Elbe, Wadden Sea) and Lisbon (Tagus estuary) sites | V\* |

## Carbon accounting methods for urban greening

| Method | URL | Use for | Ver. |
|---|---|---|---|
| i-Tree Eco / Canopy (USDA Forest Service); Nowak et al. 2013 densities: 7.69 kg C storage and 0.28 kg C/yr sequestration per m² of tree cover (US urban averages) | https://www.itreetools.org ; https://www.itreetools.org/documents/559/i-Tree_Canopy_Carbon_Storage_and_Sequestration.pdf | Simple, defensible "new canopy m² -> t C" coefficient; SF fully supported; international use via Eco v6 guide | V |
| IPCC 2006 Guidelines Vol. 4 (AFOLU), Ch. 8 Settlements; 2019 Refinement | https://www.ipcc-nggip.iges.or.jp/public/2006gl/vol4.html | Tier 1 for trees in settlements, land-use change (e.g. cropland -> settlement) and soil carbon stock change factors | V\* (403) |
| GHG Protocol for Cities (GPC), AFOLU sector | https://ghgprotocol.org/ghg-protocol-cities | City inventory framing; how to report removals separately | V |
| Japan national GHG inventory, urban greening removals (都市緑化等) | U (MoE / GIO NIES inventory report) | Kōchi: Japanese-method removal factor per tree/ha | U |

Suggested formula for the twin (our method, label it): plan carbon = sum over cells of [toolkit `biomass` (t C/ha) for unchanged land] + [new canopy m² x 7.69 kg C/m² at maturity (i-Tree)] - [biomass of cleared cells] ; soil = SoilGrids SOC 0-30 cm for unsealed cells. Report as t C and t CO2e (x 44/12), with "today" from `check_city` (receipt) and "plan" marked as our calculation on toolkit data.

## City notes

**Kōchi (priority).** Sun: one of Japan's sunniest prefectures (prefecture materials; U for figures); read `solar_pvout` with the toolkit. Roofs: PLATEAU 2023 Kōchi model gives footprints and heights (toolkit has none) -> roof PV areas; Google Solar API MEDIUM coverage in parts of Japan, check Kōchi on the coverage map. Wind: ridges north of the city and the Tosa Bay coast; no offshore promotion zone. Land: JAXA HRLULC v25.04 (2020-2024) separates paddy, orchard, bamboo; 23,967 ha green and 1.25 Mt biomass C today (`check_city`, receipt `6c2976cefa52c228`). Official potential to compare: REPOS. Flood-zone farmland (65% of residents in river flood zone) is a natural candidate for agrivoltaics or green retention, which raises both green ha and energy.

**San Francisco (priority).** Best rooftop data anywhere: Google Solar API HIGH (0.1 m), Sunroof totals, NSRDB hourly; DataSF canopy (13.7%, 2010) and Street Tree List for tree-level carbon with i-Tree; toolkit heights at 94%. Low green today (2,965 ha, 147,155 t C; receipt `8be3bdb7e45f69b1`), so greening gains are large in relative terms. Wind: Pacific coast and ridges (Twin Peaks) on GWA; offshore leases are far from the city. Baylands (SFEI BAARI, tidal marsh 2020) for blue carbon.

**Lisbon (brief).** Strong sun; Carta de Potencial Solar (CC0, 2012) for roofs; PVGIS for hourly. Copernicus Urban Atlas / Street Tree Layer for green space; Monsanto forest park dominates carbon (3,170 ha green, 53,461 t C today; receipt `b8dad2fe8c8d6a78`). Tagus estuary (Natura 2000) for blue carbon context.

**Hamburg (brief).** Wind story (GWA; North Sea offshore power is outside the boundary), Hamburg Solaratlas WFS and PV obligation; Straßenbaumkataster and Digitaler Grünplan (dl-de/by-2.0) for green baseline; GEDI does not cover 53.5N. 52,583 ha green, 1.96 Mt C today (receipt `24a51e0e543a4348`).

## Licence watch-list

- CC BY-SA (OpenLandMap SOC) and ODbL (OSM/Overture features): derived maps we publish must carry the same licence
- WDPA: do not redistribute
- Google Solar API / Sunroof: paid API, caching and redistribution limits; keep raw responses out of the public repo, show only our derived totals
- GEM `quake_pga` CC BY-NC-SA (from pangeai-mcp.md) is unrelated to this topic but the same caution applies
