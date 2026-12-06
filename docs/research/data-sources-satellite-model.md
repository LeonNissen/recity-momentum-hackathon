# Imagery, labels and pretrained weights for the bonus model (#i19)

> Written before the Seattle decision of 5 December: current Seattle numbers are in [docs/research/seattle-design.md](seattle-design.md) and [README.md](../../README.md)

Researched 5 December 2026 for the +10 bonus: a model we train that spots what already stands in a hazard zone (buildings, building sites, parks, liveable areas) from satellite images alone; judges check 10 finds by eye. Constraint: CPU-only 8-core server, about 18 hours, maybe Modal credits. Code tools (segmentation_models.pytorch, torchgeo, terratorch) are in [open-source-solutions.md](open-source-solutions.md) section 4 and are not repeated here.

Status labels: **verified** = read on the source page or queried live today; **live** = returned by a STAC or API query we ran today; **unverified** = from memory or a secondary source, check before relying on it.

## Top 5 to use first

| # | Source | Role | Why first | Status |
|---|---|---|---|---|
| 1 | Sentinel-2 L2A, 10 m RGB (PangeAI `find_scenes`, or Earth Search / Planetary Computer STAC) | Imagery to train and predict on | It is the satellite image the judges themselves get from the toolkit, so our finds and their check use the same picture. Small: a city is a few million pixels, trains on CPU | live: Kōchi tile 53SLT, clear scenes 2026-11-23 (4.6% cloud), 2026-11-03; SF tile 10SEG, 2026-11-04 |
| 2 | PangeAI `land_cover` (ESA WorldCover 2021, 10 m, CC BY 4.0) via `export_grid` | Dense label for built-up, tree, grass, bare, water | Same 10 m grid as Sentinel-2, already logged with a `call_id` | verified (licence on Planetary Computer `esa-worldcover`: CC-BY-4.0) |
| 3 | Buildings from PangeAI `export_features` (OSM and Overture, ODbL), backed by Microsoft Global ML Building Footprints (ODbL) | Rasterise to "building share per 10 m cell" | Gives the "buildings" class WorldCover lacks; Microsoft covers Japan (203 tiles listed) and the US | verified (MS `dataset-links.csv`, 30,344 tiles; ODbL on Planetary Computer `ms-buildings`) |
| 4 | OpenStreetMap `landuse=construction`, `leisure=park`, `landuse=residential` (ODbL) | Weak labels for building sites, parks, liveable areas | The only free label source that names building sites and parks for both cities | licence verified; feature counts for Kōchi and SF not obtained (Overpass servers failed during the check) |
| 5 | TorchGeo `ResNet18_Weights.SENTINEL2_RGB_MOCO` or `Swin_V2_T_Weights.SENTINEL2_SI_RGB_SATLAS` | Pretrained encoder for the U-Net | RGB Sentinel-2 weights match the 3-band colour image; small enough for CPU fine-tuning | verified (enum names read from torchgeo `main` source) |

Optional sharper view, only if time is left: NAIP 0.6 m for SF (public domain, Planetary Computer, 2024 flight live) and GSI seamless orthophoto, zoom 18, about 0.5 m at Kōchi's latitude (attribution licence). Both are **aerial photos, not satellite images**; the brief says "satellite images alone", so use them only to show a judge a close-up of a find, never as model input, unless a human decides otherwise.

## Recommended minimal pipeline (CPU, about 6 to 8 hours of work)

1. **Imagery**: one clear Sentinel-2 L2A scene per city (from `find_scenes` so it is logged; Earth Search `sentinel-2-c1-l2a` as a fallback, no sign-in). Clip to the city boundary; bands R, G, B at 10 m (add NIR if we skip the RGB-only weights).
2. **Labels per 10 m pixel**, 5 classes: `building` (rasterised footprints covering 30% or more of the cell), `construction` (OSM `landuse=construction` polygons, plus WorldCover bare/sparse inside urban land), `park` (OSM `leisure=park` or WorldCover tree/grass inside built-up area), `other built-up` (WorldCover built-up minus building), `background`. Water from WorldCover as a mask.
3. **Tiles**: 128 or 256 px chips, split by area (for example north vs south of the city) so test chips do not touch training chips. Expect a few hundred to a few thousand chips per city.
4. **Model**: U-Net with a ResNet18 encoder initialised from `SENTINEL2_RGB_MOCO` (11 M parameters). Freeze the encoder for the first epochs. Our estimate, not measured: tens of minutes per epoch on 8 CPU cores for 2,000 chips of 256 px. If slow, use Modal for one GPU hour.
5. **Score**: IoU per class on held-out chips, reported with the label source named (labels are weak; say so).
6. **Finds**: predict over the city, polygonise, intersect with each hazard's in-zone band (`export_grid`), rank by confidence and size, pick 10 per the brief, each with lon/lat, class, confidence, hazard, Sentinel-2 date, and a chip PNG. Prefer finds large enough to see at 10 m (blocks, parks, sites of 1 ha or more): single houses are 1 to 2 pixels and a judge cannot confirm them by eye.

Honest limit to state in the README: at 10 m the model finds built-up blocks, large sites and parks, not single buildings.

## Imagery

| Name | URL | Coverage | Resolution | Size | Licence | Access | Fit (CPU weekend) | Status |
|---|---|---|---|---|---|---|---|---|
| Sentinel-2 via PangeAI `find_scenes` | toolkit tool | Global, 2017 on | 10 m true colour | Whole scene, clip it | Copernicus open (attribution) | MCP call; URL does not expire in 5 min | Best: logged, same image as judges | verified in [pangeai-mcp.md](pangeai-mcp.md); not yet called |
| Sentinel-2 L2A, Earth Search (Element 84) | https://earth-search.aws.element84.com/v1 collection `sentinel-2-c1-l2a` | Global, 2015 on | 10/20/60 m, all bands as COG | ~100 MB per band per tile; read windows only | Copernicus Sentinel data terms (STAC says "proprietary") | STAC + COG over HTTPS, no account | High: windowed reads of one city | live |
| Sentinel-2 L2A, Planetary Computer | https://planetarycomputer.microsoft.com/api/stac/v1/collections/sentinel-2-l2a | Global, 2015 on | 10 m | as above | Copernicus terms (linked PDF) | STAC; `planetary-computer` package signs URLs, no account | High | live |
| Landsat C2 L2, Planetary Computer | collection `landsat-c2-l2` | Global, 1982 on | 30 m | per scene | USGS public domain (unverified on page; STAC says "proprietary") | STAC | Low: too coarse for the bonus | live (catalog) |
| NAIP | https://planetarycomputer.microsoft.com/api/stac/v1/collections/naip | Contiguous US; SF flights 2012 to 2024 | 0.6 m (1 m before 2016), RGB + NIR | ~12,280 x 9,910 px per quarter-quad | USDA public domain (STAC field says "proprietary") | STAC | Medium: aerial, not satellite; good close-ups for SF | live (`ca_m_3712213_se_10_060_20240520`) |
| GSI seamless orthophoto (`seamlessphoto`) | https://cyberjapandata.gsi.go.jp/xyz/seamlessphoto/{z}/{x}/{y}.jpg | All Japan | zoom 14 to 18; z18 ≈ 0.5 m at Kōchi | XYZ JPEG tiles; also as PMTiles on [Source Cooperative](https://source.coop/smartmaps/japan-seamlessphoto) | GSI content terms (PDL 1.0 by default): attribution "国土地理院", mark edits; some tiles need "GRUS画像（© Axelspace）" | XYZ tiles, no application needed | Medium: aerial, not satellite; close-ups for Kōchi | verified (tile list page and terms page) |
| GSI `ort` (電子国土基本図 オルソ画像) | https://cyberjapandata.gsi.go.jp/xyz/ort/{z}/{x}/{y}.jpg | Japan, 2007 on | zoom 14 to 18 | tiles | as above | XYZ | Medium | verified |
| Maxar (now "Vantor") Open Data | https://registry.opendata.aws/maxar-open-data/ , catalog `https://maxar-opendata.s3.amazonaws.com/events/catalog.json` | Disaster events only | ~0.3 to 0.5 m | per event, GBs | CC BY-NC 4.0 | S3 no-sign, STAC | Low: no event covers Kōchi or SF (Japan event is Noto, Jan 2024; nearest California event is LA fires, Jan 2025) | live (catalog listed) |
| Esri World Imagery | https://www.arcgis.com/home/item.html?id=10df2279f9684e4a9f6a7f08febac2a9 | Global | sub-metre | tiles | Esri terms | ArcGIS | Do not use: Esri terms restrict programmatic export, use outside ArcGIS and ML training (blog, e300 terms, website terms) | verified via Esri pages, exact item terms not read |

## Label data

| Name | URL | Coverage | Resolution | Size | Licence | Access | Fit | Status |
|---|---|---|---|---|---|---|---|---|
| ESA WorldCover 2021 (`land_cover`) | toolkit `export_grid`, or PC `esa-worldcover` | Global | 10 m, 11 classes incl. built-up, tree, grass, bare | small per city | CC BY 4.0 | MCP / STAC | High: base label, logged | verified |
| Impact Observatory annual LULC | PC `io-lulc-annual-v02` | Global, 2017 to 2023 | 10 m, 9 classes | small | CC BY 4.0 | STAC | Medium: second opinion on built-up, newer than WorldCover | verified (licence) |
| Microsoft Global ML Building Footprints | https://github.com/microsoft/GlobalMLBuildingFootprints | 225 regions incl. Japan, US | polygons | Japan 203 quadkey files | ODbL 1.0 | CSV of links, GeoJSONL | High: fills OSM gaps in Kōchi | verified |
| Google Open Buildings v3 | https://sites.research.google/open-buildings/ | Africa, South/SE Asia, Latin America | polygons | — | CC BY 4.0 or ODbL | GCS, Earth Engine | None: no Japan or US | verified (coverage) |
| OSM via Overpass / toolkit | https://www.openstreetmap.org | Global | polygons | small | ODbL | Overpass API, osmnx, toolkit `export_features` (buildings only) | High: only source for `construction`, `park`; quality varies | licence verified; counts not obtained |
| DataSF building footprints | https://data.sfgov.org | SF | polygons with height | ~180k buildings (unverified) | PDDL (unverified) | Socrata API | Medium: cleaner SF labels | unverified |
| PLATEAU 3D city models | https://www.geospatial.jp/ckan/dataset/plateau | Japanese cities | LoD1/2 buildings | — | per city, often CC BY 4.0 (unverified) | CKAN download | Unknown: Kōchi prefecture is commissioning models covering Kōchi City (contract to 30 Oct 2026); a published Kōchi City dataset was not found | unverified |
| OpenEarthMap | https://zenodo.org/records/7223446 | 97 regions, 44 countries | 0.25 to 0.5 m, 8 classes (building, road, tree, rangeland, developed space, bareland, water, agriculture) | 9.1 GB, 5,000 images | CC BY 4.0 record; labels follow each source image, else CC BY-NC-SA 4.0 | Zenodo zip | Low for us: sub-metre aerial, not Sentinel-2; class set fits well if we go high-res | verified |
| OpenEarthMap-SAR (DFC 2025) | https://zenodo.org/records/14622048 | 35 regions in Japan, France, US | 0.15 to 0.5 m optical (GSI for Japan, NAIP for US) + SAR | — | not read | Zenodo | Low/medium: only route with Japanese aerial labels | secondary source, unverified |
| LoveDA | https://zenodo.org/records/5706578 | Nanjing, Changzhou, Wuhan | 0.3 m, 7 classes | 5,987 images of 1024 px | CC BY-NC-SA 4.0, academic only | Zenodo | Low: Chinese cities, high-res | verified |
| DeepGlobe Land Cover | Kaggle / torchgeo `DeepGlobeLandCover` | Rural, global | 0.5 m, 7 classes | 803 labelled images | not found | Kaggle | Low: rural | licence unverified |
| SpaceNet (2, 7) | https://registry.opendata.aws/spacenet/ , `s3://spacenet-dataset/` | Vegas, Paris, Shanghai, Khartoum (SN2); 101 AOIs monthly 4 m (SN7) | 0.3 m (SN2), 4 m (SN7) | tens of GB | CC BY-SA 4.0 (paper); registry says "Various" | S3 no-sign | Low: no target city; SN7 is the closest public "new construction over time" set | partly verified |
| xBD / xView2 | https://xview2.org | 19 disasters incl. Santa Rosa fire | < 0.8 m | 850,736 buildings | Creative Commons (version not confirmed) | sign-up download | Low: damage focus | partly verified |
| EuroSAT | https://github.com/phelber/EuroSAT | Europe | Sentinel-2, 64 px chips, 10 classes | 27,000 chips (~90 MB RGB) | MIT (on HF mirror) | Zenodo / HF / torchgeo | Low/medium: quick pre-training sanity check only; patch classes, not masks | partly verified |
| BigEarthNet v2 (reBEN) | https://bigearth.net | Europe | Sentinel-1/2 patches, multi-label | 549,488 pairs, ~60+ GB (unverified) | not confirmed | download | Low: too big, Europe only | partly verified |
| Construction-site sets: IARPA SMART annotations, EarthworkSat-7K | https://ieee-dataport.org/node/15063 , https://huggingface.co/datasets/issai/EarthworkSat-7K | Global / 14 cities in Europe and Asia | boxes; imagery varies | ~13,000 / ~7,400 instances | MIT (SMART, per OpenConstruction catalog) / not read | DataPort / HF | Low: boxes and different imagery; OSM `landuse=construction` is simpler | unverified |

## Pretrained weights that run on CPU

| Name | URL | Input | Size | Licence | Fit | Status |
|---|---|---|---|---|---|---|
| TorchGeo ResNet18/50 `SENTINEL2_RGB_MOCO`, `SENTINEL2_RGB_SECO` | https://github.com/torchgeo/torchgeo | Sentinel-2 RGB | ResNet18 ≈ 11 M params | weights per paper; code MIT | Best for CPU: drops straight into a smp U-Net | verified (enum names) |
| SatlasPretrain (Swin-v2-T/B, ResNet50/152) | https://github.com/allenai/satlaspretrain_models , https://huggingface.co/allenai/satlas-pretrain | Sentinel-2 RGB or MS, single or multi image; aerial 0.5 to 2 m (NAIP) | Swin-T ≈ 28 M (unverified) | ODC-BY weights (card text; HF header says Apache-2.0); code Apache-2.0 | High: also in TorchGeo (`SENTINEL2_SI_RGB_SATLAS`, `NAIP_RGB_SI_SATLAS`) | verified |
| Clay v1.5 | https://huggingface.co/made-with-clay/Clay | Any sensor incl. Sentinel-2, NAIP | ViT, checkpoint ~1.25 GB (secondary source); CPU ONNX encoder (v1) 369 MB | weights OpenRAIL-M, code Apache-2.0 | Medium: embeddings + linear head; slower than ResNet18 on CPU | verified (repo), size partly |
| Prithvi-EO-2.0-300M | https://huggingface.co/ibm-nasa-geospatial/Prithvi-EO-2.0-300M | HLS 6 bands (B, G, R, NIR, SWIR1, SWIR2), 30 m pretraining | 300 M params | Apache-2.0 (on TL variant) | Low: needs 6 bands, heavy on CPU; RGB-only input would break it | verified |
| segment-geospatial (SAM, SAM 2, LangSAM text prompts) | https://github.com/opengeos/segment-geospatial | RGB, best at sub-metre | SAM vit_b ~375 MB (unverified) | MIT (code) | Low at 10 m; useful zero-shot "building" masks on NAIP/GSI close-ups, CPU slow but fine for 10 chips | verified (licence, CPU option) |

## Notes and risks

- **"Satellite images alone"**: Sentinel-2 is the only free satellite source covering both cities. NAIP and GSI are aerial. Maxar open data has no Kōchi or SF event. Planet/SkySat are not free. A human should decide whether aerial input is acceptable; until then train on Sentinel-2.
- **Ticket #i19 says "needs a GPU"**: at 10 m a city is small (SF ≈ 120 km² ≈ 1.2 M pixels), so a ResNet18 U-Net is a CPU job. GPU (Modal) only for high-res aerial or Prithvi/Clay.
- **Labels are weak and partly derived from the same source the judges use** (WorldCover). Say so; report IoU against held-out labels and show the 10 finds next to the imagery.
- **Licences to credit in the README**: Copernicus Sentinel data, ESA WorldCover (CC BY 4.0), OSM contributors (ODbL), Microsoft buildings (ODbL), GSI (国土地理院, if close-ups used), USDA NAIP (if used).
- **Avoid**: Esri World Imagery (terms), Google Earth/Maps tiles (terms; not checked in depth), LoveDA and xBD for anything beyond research (NC).

## Sources

- STAC queries run 5 Dec 2026: Planetary Computer `naip`, `sentinel-2-l2a`, `esa-worldcover`, `io-lulc-annual-v02`, `ms-buildings`, `landsat-c2-l2`; Earth Search `sentinel-2-c1-l2a`; Maxar `events/catalog.json`
- GSI tile list https://maps.gsi.go.jp/development/ichiran.html ; GSI terms https://www.gsi.go.jp/kikakuchousei/kikakuchousei40182.html
- Esri: https://www.esri.com/arcgis-blog/products/arcgis-living-atlas/imagery/learn-to-use-ai-to-extract-information-from-world-imagery , https://www.esri.com/content/dam/esrisites/en-us/media/legal/terms-and-conditions/website-terms.pdf
- OpenEarthMap https://zenodo.org/records/7223446 ; LoveDA https://zenodo.org/records/5706578 ; SpaceNet https://arxiv.org/abs/1807.01232 ; xBD https://arxiv.org/abs/1911.09296
- Microsoft buildings https://minedbuildings.z5.web.core.windows.net/global-buildings/dataset-links.csv ; Google Open Buildings https://sites.research.google/open-buildings/
- TorchGeo weights: `torchgeo/models/{resnet,swin}.py` on `main`; Satlas https://huggingface.co/allenai/satlas-pretrain ; Clay https://huggingface.co/made-with-clay/Clay ; Prithvi https://huggingface.co/ibm-nasa-geospatial/Prithvi-EO-2.0-300M ; samgeo https://samgeo.gishub.org/text_sam
- Kōchi prefecture PLATEAU procurement PDFs https://www.pref.kochi.lg.jp/doc/2026052900073/ ; OpenConstruction catalog https://arxiv.org/abs/2508.11482
