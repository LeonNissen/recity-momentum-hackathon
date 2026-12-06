# Seattle relocation proof

Own audit of the **current saved `compact_sponge` plan** (#i156), SHA-256 `0287c9ea82e50ef9c5dbb66a6598958c146211b3bcfe113b2b82891c5e61adde`. Geoffrey round 4 supplied the questions; PangeAI's product agent is not the judges' rubric. All figures below are model outputs or explicitly stated assumptions, not a relocation programme or engineering clearance

Re-run after #i134 or any plan change: `uv run python tools/relocation_proof.py --write --log`. The tool replays current rules, observes the actual stage-3 LP output and refuses a saved/recomputed GeoJSON mismatch. Refresh public screening layers explicitly with `--fetch-screens`; normal replay is offline

## Origin and destination

[133 positive solver OD rows](../../data/relocation-proof/od.csv), including fractional flows, conserve 240,211.6 movers. Largest district balance residual: 0.00000000 residents

| Resident-weighted solver distance | km |
|---|---:|
| Mean | 0.507 |
| Median | 0.000 |
| 90th percentile | 1.904 |
| Maximum, including flows below half a resident | 3.457 |

**69.7% (167,349.5 residents) move within the same solver district and count as exactly 0 km.** Districts are 20 × 20 raster cells, roughly 2 km north–south; east–west width follows latitude. Interdistrict distance uses the solver's mean cell-index coordinates, scaled by 100 m north–south and mean cell width east–west. This is neither median household move nor road distance. No household-to-cell matching exists in the solver output

Water and freeway barriers are computable only as a **chord screen**: connect each district's mean cell-centre longitude/latitude, intersect with cells ≥50% WorldCover water or toolkit motorway/motorway_link lines. Water-hit chords carry 9.3% of all movers; freeway-hit chords carry 8.1%. The 69.7% internal share has **unknown** crossings. These percentages are not lower bounds, actual route crossings, or bridge-demand estimates; district centres may themselves lie over water. The CSV records null for internal-move barrier tests. 487 freeway features screened

## Receiving land and eight storeys

[2,859 receiving-cell budgets](../../data/relocation-proof/receiving.csv). Capacity covers all residents after the move, including residents already on those cells; incoming movers alone understate the requirement. A receiving cell follows the style's >0.5-person increase threshold; tiny flows below that threshold still appear in the OD table

| Quantity | Current model |
|---|---:|
| Incoming residents on receiving cells | 240,211.1 |
| Existing residents on receiving cells | 79,833.1 |
| All residents after | 320,044.3 |
| Assumed household size | 2.00 |
| Implied households after | 160,022.1 |
| Assumed residential floor m²/person | 62.4 |
| Required residential floor m² | 19,970,762 |
| Building footprint m² | 2,529,482 |
| Eight-storey residential floor m² | 20,235,856 |
| Aggregate spare floor m² | 265,094 |
| Cells short of capacity | 0 |
| Largest cell shortage m² | 0.00 |
| Net density, residents/residential-plot ha | 632.6 |
| Gross density, residents/full receiving-cell ha | 166.3 |

Household size is an **applied assumption** benchmarked to Seattle's [Census QuickFacts ACS 2020–2024 value of 2.00](https://www.census.gov/quickfacts/fact/table/seattlecitywashington/PST045223), not a household census of movers; group quarters are not separately modelled. It converts residents to illustrative dwelling counts only. The existing floor assumption follows [Ma et al. 2025, p.25](https://arxiv.org/pdf/2503.05824), which reports US residential floorspace of 62.4 m²/person in 2022. This national benchmark is not a Seattle eight-storey apartment standard; circulation, usable/gross area and nonresidential floor space remain unresolved

| Receiving land partition | ha |
|---|---:|
| Full cells (includes nonbuildable land) | 1,924.21 |
| Buildable ground under current rules | 1,124.21 |
| Green reserve | 112.42 |
| Style-reported receiving ground after reserve | 1,011.79 |
| Residential plots including courtyards | 505.90 |
| Of residential plots: building footprints | 252.95 |
| Of residential plots: open space | 252.95 |
| Assumed streets, schools and services combined | 505.90 |

The style's 1,011.79 receiving hectares include residential plots **and service land**, and are not the 252.95 ha building footprint. The service allocation is 45.0% of buildable land (26.3% of whole cells). Formula: buildable × (1 − green reserve) × residential share × site coverage × eight storeys. The remainder after reserve and residential plots is a **combined assumed allowance**, not a designed street network or a separate school/utility capacity proof. Reserve + residential plots + service allowance sum to buildable hectares; footprints + residential open space sum to residential plots. The current plan determines buildable land, including any #i134 built-up-only restriction

## Freed land: proposal versus deliverability

[Every style-emptied cell, plus historic departures](../../data/relocation-proof/freed-cells.csv): 11,259 style cells and 152 retained historic departure cells. **“Emptied” in the style means ≥50% of built footprint removed**, not all residents or structures gone. 0.0 residents remain in these cells; only 11,259 cells have ≤0.5 residents and ≤1 m² built footprint remaining. Removed footprint is 1,680.76 ha, whereas the cells' full area is 7,578.46 ha; the latter must not be advertised as new green land

| Grouping | Proposal or constraint | Cells | Freed footprint ha |
|---|---|---:|---:|
| proposed_style_use | park | 9,860 | 1,467.05 |
| proposed_style_use | wetland | 1,399 | 213.71 |
| measure | firebreak orchard and meadow | 520 | 42.21 |
| measure | groundwater canals and ponds | 2,419 | 398.00 |
| measure | park | 990 | 162.89 |
| measure | root forest with terraces | 6,281 | 907.02 |
| measure | salt marsh | 37 | 5.20 |
| measure | tidal marsh | 294 | 26.81 |
| measure | wetland and pond chain | 718 | 138.64 |
| classification | park | 9,860 | 1,467.05 |
| classification | wetland | 1,399 | 213.71 |

Rows grouped by different fields overlap; add within one grouping only. The broad park/wetland `kind` is retained as the existing plan's proposal; the more specific `measure` can instead prescribe root forest, canals or firebreak orchard. Those are not all wetlands. `classification` marks full-cell conversion infeasible while residents or structures remain; partial restoration may still be possible. Historic buildings remain standing and are not counted as cleared green land

**1,035 freed cells intersect a designated manufacturing/industrial center**, using [PSRC's jurisdiction-supplied center polygons](https://services6.arcgis.com/GWxg6t7KXELn1thE/ArcGIS/rest/services/Manufacturing_Industrial_Centers/FeatureServer/0); intersection is a screening flag, not parcel zoning or a decision to close an employer. **392 freed cells contain a mapped cleanup-site point**, using [Washington Ecology's authoritative TCP dataset](https://services.arcgis.com/6lCKYNJLvwTXqrmp/ArcGIS/rest/services/TCP/FeatureServer/0). Every such row includes site IDs, names and status from the downloaded snapshot. Status includes historical/completed sites: a point hit is not proof of active contamination, its absence is not proof of clean land, and a point does not map contamination extent. Metadata with status domains and exact request URLs is preserved in [sources](../../data/relocation-proof/sources/requests.json). [EPA's Lower Duwamish cleanup](https://www.epa.gov/enforcement/lower-duwamish-waterway-superfund-settlement-summary) independently establishes the regional remediation issue; no arbitrary contamination buffer is invented

### Wetland-proposed cells

1,399 cells, 213.71 removed-footprint ha. Elevation coverage: 1,399/1,399 cells. Toolkit cell elevations, weighted by removed footprint: mean 6.23 m, median 5.48 m, p90 10.23 m, max 52.32 m. This is coarse elevation, not wetland design grade or a surveyed tidal datum

Coastal-zone weighted share: 20.3%; river-zone share: 78.5%; union bounded by 91.0%–92.0%, since marginal cell shares do not reveal subcell overlap. 579 cells intersect coastal flood and 1,057 intersect river flood. Flood-zone membership is not evidence of the hydroperiod needed for wetland ecology

The specific aquatic measures (marsh, wetland, canals and ponds) are a **different set** from the coarse wetland `kind`: 3,468 cells / 568.65 removed-footprint ha. Their footprint-weighted elevation median is 50.72 m, p90 109.17 m and max 140.18 m; flood-union share is bounded by 31.3%–31.6%. Both sets are exported, rather than implying every groundwater canal is a floodplain wetland

Every row records intended use, specific measure, remaining residents/footprint, historic retention, industrial/cleanup flags, elevation, both flood shares and blockers. Hydrology, tidal connection, soil/groundwater condition, remediation, ownership, permits and maintenance are **unverified**. Therefore this audit proves the model's accounting and identifies conflicts; it does not establish deliverable wetlands or a socially agreed relocation

## Evidence and validation

[Machine summary](../../data/relocation-proof/summary.json) records SHA-256 of the saved plan, code, constants, toolkit grids, roads, heritage and screening sources. [Own call-log receipt](../../data/calls/) logs all numeric summary leaves. Replay validates exact saved GeoJSON, observed LP vector versus plan, per-district source/destination balances, weighted mean versus the solver, per-cell capacity and land partitions. Tests use synthetic distributions, receiver incumbents, infeasible capacity, conversion blockers and a changed saved plan. No toolkit scored map is changed

Implementation used official [NumPy](https://numpy.org/doc/stable/reference/generated/numpy.searchsorted.html), [Rasterio](https://rasterio.readthedocs.io/en/stable/topics/features.html) and [Shapely 2.1](https://shapely.readthedocs.io/en/2.1.2/strtree.html) docs after Context7 returned a quota error
