# Open 3D and image sources for a photoreal Seattle (#i103)

Question: after Google's mesh was ruled out ([google-3d-tiles.md](google-3d-tiles.md)), is there an open-licence source that makes the Seattle model look like a photo? Searched 5 December, about 22:30 PT, by a research agent with about 8 searches and page reads. Little was checked against a live service; each row says what was and was not verified. Nothing from this page is in the model yet.

| Source | Verdict | What was found | Not verified |
|---|---|---|---|
| Textured photogrammetry mesh of Seattle or King County | Not available | No mesh from the City of Seattle, King County, Washington State, USGS or a university turned up. The only Seattle mesh found is a paid 2024 model on 3dcadbrowser.com (OBJ, about 29 km²) | Seattle Open Data and the OpenAerialMap catalogue were not searched directly |
| Oblique aerial photos | Not usable | King County's obliques are Pictometry/EagleView. The 2019 index is public, its rights note bars reproduction or redistribution without King County's written authorisation | NOAA coastal obliques were not searched |
| Aerial photo finer than NAIP | Unclear, probably not open | King County tile cache `KingCo_Aerial_2021` (gismaps.kingcounty.gov, ArcGIS MapServer), 3 inch per pixel in the west of the county including Seattle. Its copyright field names EagleView Technologies, "licensed to King County by EagleView". No open-data licence on the service | Whether it may be used in a public video: needs a written yes from the King County GIS Center. Bulk download not tried |
| LiDAR | **Usable** | USGS 3DEP project `WA_KingCounty_2021_B21`, flown April to September 2021. NOAA InPort record 78465 gives the licence as CC0 1.0. Average pulse density 8 per m² (Delivery 2 technical report). Bulk files under `prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/OPR/Projects/WA_KingCounty_2021_B21/`, a box download through NOAA's Data Access Viewer (dataset 13742). The delivered raster is a bare-earth DEM at 1.5 ft | That classified LAZ tiles exist for the Seattle tiles. Delivery 1's density. No surface model (DSM) is linked: roof shapes would have to be rasterised from first returns by us |

## What it means for the film

- No open source gives textures. Facades stay procedural, the ground and roofs stay the NAIP photo (0.75 m around downtown, 3 m elsewhere)
- The one real gain on offer is **true roof shapes** from the CC0 LiDAR, in place of the invented hip roofs of #i103. That is a ticket of its own: download the tiles for the shot areas, rasterise first returns to a 0.5 m surface, cut it by footprint. Not started
- The King County 3-inch photo would sharpen the ground 10 times, but its licence is not ours to assume. A human would have to ask King County ([AUTO-2])
