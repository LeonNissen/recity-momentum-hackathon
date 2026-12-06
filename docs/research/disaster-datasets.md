# Past-disaster datasets we could train on

- Best fit for a Sunday backtest: Sen1Floods11 (hand-labelled flood water on Sentinel-2, 14 GB, bucket download) plus the Global Flood Database (913 events, Earth Engine) as the real-event check against the 1-in-500-year zone
- Other imagery sets (xBD, WorldFloods, Kuro Siwo, CaBuAr, CAS Landslide) are real but need a login, a gate, SAR input or are too big for one weekend
- Time-series sets (gauges, GloFAS, catalogues) support a forecast claim the "cranked up to 11" brief does not ask for

Checked on 5 December 2026. Tags: **[page]** = read on the dataset's own page this session, **[search]** = from a search-result snippet (second hand), **[nv]** = not verified. No fact below comes from memory unless tagged [nv].

## 1. Datasets

### Imagery-labelled events

| Dataset | Hazard | What is labelled | Coverage | Size | Licence | Access | Model we could train by Sunday |
|---|---|---|---|---|---|---|---|
| [Sen1Floods11](https://github.com/cloudtostreet/Sen1Floods11) | Flood | Hand-labelled water / not water chips (values 1, 0, -1 no data) [page] | Events in e.g. Bolivia and Spain; event count and years not stated on page [page]; metadata in a geojson file | About 14 GB full [page]; chip count not stated | Not stated on page [page] | Google Cloud bucket, `gsutil -m rsync`, no login stated [page]; 14 GB is roughly 10-30 min on a good line [nv] | Flood-water segmentation on Sentinel-2, held-out events |
| [WorldFloods](https://github.com/spaceml-org/ml4floods) / [v2 on Hugging Face](https://huggingface.co/datasets/isp-uv-es/WorldFloodsv2) | Flood | Flood masks paired with Sentinel-2 [page] | Event count not stated [page] | 509 image-mask pairs [page]; "about 76 GB" in the text, 102 GB in the sidebar, 1,527 viewer rows (1.43k train, 48 val, 54 test) [page] | CC BY-NC 4.0 [page] | `huggingface-cli download`, no gate mentioned [page]; 76-102 GB is hours | Flood / water / cloud segmentation; too big to be cheap |
| [Global Flood Database](https://developers.google.com/earth-engine/datasets/catalog/GLOBAL_FLOOD_DB_MODIS_EVENTS_V1) | Flood | Event flood extent, water / non-water at 250 m, permanent water masked [search] | 913 events, 2000-02-17 to 2018-12-10, from 12,719 MODIS scenes [search] | Not stated | CC BY-NC 4.0 [search] | Earth Engine catalogue entry [search]; needs an Earth Engine account [nv]; the project site returned no content to our fetch | Not a training set at 250 m; a reference footprint for comparison with the 500-year zone |
| [Kuro Siwo](https://arxiv.org/html/2311.12056v3) ([Hugging Face webdataset](https://huggingface.co/datasets/orion-ai-lab/Kuro-Siwo-Webdataset), [code](https://github.com/Orion-AI-Lab/KuroSiwo)) | Flood | Flooded / permanent water, Sentinel-1 SAR (GRD and SLC) [search] | 43 flood events globally in the final version, 32 in v1 [search] | Not stated | Not stated | Hugging Face page returned 401 to our fetch (gated or login) [page]; the viewer page exists [search] | SAR flood model; our land-use model is optical, so a second pipeline |
| [xBD / xView2](https://xview2.org/dataset) | Building damage (flood, fire, quake, wind, volcano) | Damage class per building, pre and post image pairs [search] | Maxar Open Data events; 11 Tier 1 plus 8 Tier 3 events, "19" is the candidate list [search] | 850,736 building annotations over 45,362 km2 [search]; 22,068 images, about 30.3 GB (third-party listing) [search] | Non-commercial (variant disputed: CC BY-NC-SA 3.0 on a mirror) [search] | Register or log in at xview2.org [search]; the page itself returned only a heading to our fetch | Building-damage classifier; imagery is 0.3-0.5 m, ours is 10 m, so it does not transfer |
| [CaBuAr](https://huggingface.co/datasets/DarthReca/california_burned_areas) | Wildfire | Binary burned / unburned mask, ground truth from CAL FIRE [page] | California; fire count not stated [page] | 104 GB total [page]; 512 x 512 pre-patched version exists [page] | CDLA-permissive-2.0 [page] | `datasets` library, no login mentioned [page]; 104 GB is a long download | Burn-scar segmentation on Sentinel-2, five predefined splits [page] |
| [MTBS burned area boundaries](https://catalog.data.gov/dataset/monitoring-trends-in-burn-severity-burned-area-boundaries-feature-layer) | Wildfire | Fire perimeters and severity, US | 1984-2024 layer exists [search]; size thresholds not confirmed [nv] | Not stated | CC BY 4.0 for the USFS shapefile [search] | Shapefile zip, GeoJSON, CSV, no login [search]; mtbs.gov direct-download page now only redirects to the Burn Severity Site [page] | Perimeters for a backtest against WUI / MODIS burned area, not a training set |
| [CAS Landslide Dataset](https://zenodo.org/records/10294997) | Landslide | Landslide masks on UAV and satellite RGB [search] | Nine regions [search] | 9.2 GB on Zenodo; 20,865 images in the paper, 22,049 in the README [search] | Not checked [nv] | Zenodo, no login expected [nv] | Landslide segmentation; mostly very high resolution UAV, poor transfer to 10 m |
| [Copernicus EMS rapid mapping](https://mapping.emergency.copernicus.eu/activations) | Flood, fire, quake, storm | Delineation, grading and reference vector products per activation | Activation count not confirmed (samples show 187 and 973) [search] | Per activation zip | No open licence text found; downloads carry a user-risk disclaimer [search] | Public unauthenticated JSON endpoints and product zips, no key [search]; the old portal URL redirects [page] | Real event footprints, one activation per event; the best source for the city comparison |

### Tabular and time-series records

| Dataset | Hazard | What is recorded | Coverage | Size | Licence | Access | Model |
|---|---|---|---|---|---|---|---|
| [USGS ComCat](https://earthquake.usgs.gov/fdsnws/event/1/) | Quake | Event catalogue (time, place, magnitude) | M5+ since 2000-01-01: 48,436 events (live count query, read today) [page] | Small | Not checked [nv] | Public API, no login [page] | Recurrence statistics, aftershock models; compare observed shaking with the GEM PGA map |
| [NOAA Storm Events](https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/) | Storm, flood, fire, surge | Event, damage and casualty records, US | Year files 1950-2026, latest file dated 2026-11-19 [page] | Recent years 6-16 MB per year file [page] | Not checked [nv] | Plain gz CSV, no login [page] | Tabular damage regression per county |
| [EM-DAT](https://www.emdat.be/) | All | Events, deaths, affected, damage | Over 27,000 mass disasters since 1900 [page] | Not stated | Open for non-commercial use; terms page not read [page] | Portal at public.emdat.be; whether registration is needed is not stated [page] | Loss-vs-hazard regression, country level |
| [DesInventar Sendai](https://www.desinventar.net/) | All | National loss databases | G/R 2015 sets cover 82 countries and 3 states [page] | Not stated | The software is Apache-2 [page]; data terms not stated | Download page exists [page] | Local loss regression; data quality varies by country [nv] |
| [Dartmouth / Colorado Flood Observatory](https://floodobservatory.colorado.edu/Archives/index.html) | Flood | Event table plus centroids and affected-area outlines | From 1985 [search] | Not stated | Free for scholarly research and education [search] | xlsx, xml, shapefile; ArcGIS FeatureServer with 2,000 records per request [search]; the archive page itself returned 404 to our fetch | Event list that Global Flood Database uses; city lookup |
| [GESLA-4](https://gesla787883612.wordpress.com/) | Coastal | Sea-level records | 6,474 records, 127,623 record-years [page] | Not stated | Licence page not read [page] | Downloads page; registration not stated [page] | Surge / extreme sea-level statistics, a check on the coastal layer |
| [NASA Global Landslide Catalog](https://data.nasa.gov/dataset/global-landslide-catalog-export) | Landslide | Event points with date | Compiled since 2007; this export is current to 7 March 2016 [search] | Not stated | Terms must be accepted to export [search] | Direct CSV link [search]; newer events live in COOLR [search] | Susceptibility check: do event points fall in the 1 km high classes |
| [GloFAS v4 reanalysis](https://ewds.climate.copernicus.eu/datasets/cems-glofas-historical) | River | Modelled discharge (LISFLOOD forced by ERA5), 0.05 degree | 1979 to near real time [search] | Large | Not checked [nv] | CDS account required [search] | Discharge forecast; it is model output, not observation |
| [GRDC](https://grdc.bafg.de/data/data_portal/) | River | Observed discharge by station | Station count not confirmed [nv] | Not stated | GRDC terms and data sharing conditions [search] | Contact form plus terms before each download [search]; not scriptable in minutes | Discharge forecast |
| USGS Water Services (NWIS) | River | Instant and daily gauge values, US | Period not stated [page] | Not stated | Not checked [nv] | The legacy service is shut down on 22 February 2027; use api.waterdata.usgs.gov [page] | Discharge forecast for San Francisco / New Orleans basins only |

Not found or not opened: GloFAS and Kuro Siwo licences, GESLA licence, CAS licence, xBD exact licence, Sen1Floods11 licence and event count.

## 2. Overlap with the toolkit's hazard layers

| Real data | Compared with | How |
|---|---|---|
| Global Flood Database event extent (250 m) | JRC river flood 1-in-500-year depth (90 m) | Share of observed flooded pixels that fall inside the modelled zone (recall) and share of the zone ever flooded (precision, expect low) |
| Copernicus EMS delineation of a flood | River or coastal layer | Same recall, at about 10 m; fewer events, better geometry |
| Sen1Floods11 flood labels | River flood layer | Same recall, chips are small and few regions |
| MTBS perimeters (US) | WUI 2020 and MODIS burned area | Share of burned pixels inside WUI; US cities only |
| NASA landslide points | Landslide susceptibility (1 km) | Share of points in the high classes |
| ComCat quakes | GEM PGA (5 km) | Rough: magnitude and place against the PGA cell; no shaking observation |

City events (from memory, **[nv]**, to be looked up in the Flood Observatory table or an EMS activation list before use): Jakarta (floods around the 2020 new year), New Orleans (Hurricane Katrina 2005, Ida 2021), Hamburg (surge events), Cape Town and Lisbon (heavy-rain floods), San Francisco (wildfire smoke and quakes more than floods), Wellington and Kochi (quake and tsunami hazard, flood events likely). We checked none of this. Step one for any city is a bounding-box query on the Flood Observatory FeatureServer and the EMS endpoint.

## 3. Recommendation

Train on Sen1Floods11; use the Global Flood Database and EMS only as comparison, not as training data.

| Item | Plan |
|---|---|
| Model | Small U-Net (or fine-tune a small pretrained encoder) on Sentinel-2 chips, water vs not water; same bands as the land-use model |
| Split | Hold out whole flood events (by the events in the dataset's metadata geojson), never random chips; the page mentions Bolivia and Spain as example events, the official split was not checked |
| Metric | IoU of the water class and recall on held-out events; then recall of observed flood inside the 1-in-500-year zone for the comparison |
| Hours (my estimate, not measured) | 2-3 h to download and load, 3-5 h training on MPS with small chips, 2-3 h for the zone comparison and report: about 8-10 h |
| What could go wrong | Licence not stated on the page, so check before putting results in a public demo; chips are cut from fewer regions than the model will see; flood labels (water) are not the same as flooded city, so urban flooding under cloud or buildings is missed; GFD needs an Earth Engine account we have not confirmed; the EMS endpoint has two hosts and one 404s |
| Second choice | CaBuAr for burn scars: permissive licence, no login, but 104 GB, so use the pre-patched splits and one or two of the five folds |

Time-series forecast with backtest: LightGBM on lagged discharge or sea level (or a pretrained time-series foundation model) is about 4-6 h of work once the data is in hand. Download is the hard part (GRDC is a contact form, GloFAS needs a CDS account, the USGS service is moving to a new API). Honest claim: skill on held-out years (NSE or KGE) for a named gauge, one to a few days ahead. It says nothing about the 1-in-500-year zone and does not use the images, so it adds little to a worst-case brief. The imagery model backs a claim the demo actually shows: where past floods were, and how much of them the zone covers.
