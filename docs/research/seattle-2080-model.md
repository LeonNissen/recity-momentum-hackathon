# Seattle 2080 model and placement guide

**Compact Sponge · architectural proposal** · [Viewer guide](../../twin/README.md) · [Main Blender model](../model3d.md) · [Planning decisions](../decisions.md)

![Crescent courtyard landmark among the rebuilt street-facing neighbourhoods](../../twin/future/homes.jpg)

## Building proportions

The proposal now sets heights after fitting each building to its parcel. A narrow corner that previously carried a 29.9 m building now carries a 4.0 m structure (source 113707, measured from its foundation). Downtown, source 114146 drops from 220.4 m to 23.1 m on a 164 m² footprint. Broad sites can still support towers. The change lowers 57,176 rebuilt buildings and 311 retained buildings in Proposed. It leaves their ground outlines and foundations in place.

### How heights are set

[The generator](../../tools/model3d/future_proportions.py) measures the diameter of the largest circle inside each occupied floor plate, excluding courtyards. Long strips and narrow upper floors therefore have their own limits. It samples ground along each outline at intervals of at most 6 m so a hillside foundation can reach the uphill side. The illustrative height limit above that grade rises continuously with width.

| Usable width | 3.5 m | 7 m | 10 m | 14 m | 20 m | 30 m |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Maximum rise before rounding | 6.6 m | 15.8 m | 25 m | 42 m | 84 m | 178 m |

Where shortening is necessary the generator cuts back to whole 3.2 m storeys, allows a minimum 2.7 m enclosure and drops thin remnants above setbacks. Compact Cascade shafts also have a separate slenderness limit. The paired bridge sites keep their designed geometry. The retained-building pass protects heritage cells, designated port buildings and landmark stand-ins. These design assumptions do not establish zoning or structural feasibility.

### Where replacement capacity goes

In occupied cells the model replaces the larger of two estimates for rebuilt buildings, lost volume divided by 3.2 m and lost whole-floor area. Rebuilt plates narrower than 3 m receive no housing credit. For lowered retained buildings it rounds lost storeys up. This counts gross floor area as a proxy for capacity, including some non-residential space.

| Change from the parcel revision at `77543daf` | Result |
| --- | ---: |
| Gross area to replace | 2,910,195 m² |
| Gross area built on wider sites | 3,150,387 m² |
| Spare area after allocation | 240,192 m² |
| Buildings receiving one or two storeys | 13,120 |
| Additional storeys | 16,699 |

Hosts have at least 9 m usable width at the base, 8 m at the roof and 85 m² on the top floor. They stay within the same height limits and at most eight recorded levels. Their centres are at least 350 m inland. Their occupied cells have housing, no protected grassland or heritage hold and zero shares in the five mapped hazards. The search favours nearby sites, rail access and unused space on a floor already added. Half of the assigned area lies within 102 m of its source cell centre and 90% within 1.01 km. The longest transfer is 3,185 m. Generation fails if the available roofs run out.

The balance applies citywide. The population remains 709,946 in the model. The scored and waterfront population grids keep their existing locations. The transfers represent capacity and do not assign individual households or recalculate exposure. The shoreline and parcel sections below describe earlier stages. Their added floors can change height in this final pass, so their totals should be read separately.

In `seattle-plan.json`, `architecture.proportions` records previous heights and added storeys by building row, revised absolute retained roof elevations by source, losses by cell and transfers as source cell, host row, assigned m² and distance in metres. The viewer reads the totals from `summary.architecture.proportions`.

### Verification and camera comparisons

The checks listed under [parcel repairs](#building-overlap-repairs) also reconstruct the height limits, match exported roof elevations (podiums for Cascade towers), check the transfer balance and reject double allocation. All 196,277 footprints remain free of intersecting interiors. The 54,619 cells keep their population values. Across 17 Existing layers all 15,348,860 triangles match the previous export in position, orientation and vertex colour.

The optional Ring City network fits its routes to the revised buildings on each export. All 26 stations remain connected. T15 and T18 lose their elevated platforms and T16 gains one, giving 18 elevated platforms overall. The guideway and moving train clearance checks found no conflicts.

The browser review used 12 matched cameras from close street blocks to the skyline and bay. Six comparisons follow. Both columns show Proposed. The low structures in the first two views replace the thin towers on the same footprints.

| Earlier proposal | Revised heights |
| --- | --- |
| ![Corner parcel before](./img/seattle-proportions/Corner-before.webp) | ![Corner parcel after](./img/seattle-proportions/Corner-after.webp) |
| ![Neighbourhood homes before](./img/seattle-proportions/Houses-before.webp) | ![Neighbourhood homes after](./img/seattle-proportions/Houses-after.webp) |
| ![Downtown before](./img/seattle-proportions/Downtown-before.webp) | ![Downtown after](./img/seattle-proportions/Downtown-after.webp) |
| ![East of downtown before](./img/seattle-proportions/East-before.webp) | ![East of downtown after](./img/seattle-proportions/East-after.webp) |
| ![Infill before](./img/seattle-proportions/Infill-before.webp) | ![Infill after](./img/seattle-proportions/Infill-after.webp) |
| ![Skyline before](./img/seattle-proportions/Skyline-before.webp) | ![Skyline after](./img/seattle-proportions/Skyline-after.webp) |

Imagery includes 2023 USDA NAIP and modified 2025 Copernicus Sentinel data.

## Building overlap repairs

The citywide parcel check found 534 overlapping pairs in the waterfront proposal at `80e93c9c`. Shared walls and courtyards with no common interior are allowed. Areas below are unions within each category, so they should not be added across categories.

| Footprints | Earlier pairs | Earlier overlap (m²) | Revised pairs |
| --- | ---: | ---: | ---: |
| Rebuilt and retained | 21 | 17,082.89 | 0 |
| Two rebuilt buildings | 452 | 10,540.37 | 0 |
| Two retained buildings | 61 | 25,818.71 | 0 |

The generator fits the actual occupied plates before routing streets, planting and exporting either level of detail. Retained buildings take precedence. Infill with tested access, waterfront replacement storeys and both Cascade podiums have priority among rebuilt parcels. Larger buildings take precedence within each group. The exporter cuts back intersecting wings by 0.65 m, clips upper floors and discards covered outlines or remnants too narrow to use. It reshapes 188 rebuilt and 16 retained buildings. Another 281 rebuilt and 45 retained outlines lose their separate mass. Today keeps the complete original geometry.

For the 447 affected occupied cells, the model divides lost volume by a 3.2 m storey height to estimate 28,598.63 m² of equivalent floor area. It includes duplicate volumes in that allowance. One additional floor on each of 368 screened inland buildings supplies 39,198.90 m². Whole floors leave some spare capacity. The hosts are occupied, outside protected grassland and the five mapped hazard zones, at least 350 m inland by centre, and at most eight levels after extension. The waterfront additions are accounted for separately.

The allocation preserves citywide model capacity. Some replacement floors are in neighbouring cells, up to 1.75 km from the source cell centre. The scored and waterfront population grids stay fixed. This allowance estimates physical capacity. Individual household assignments and structural feasibility remain outside the model. In `seattle-plan.json`, `architecture.parcels` records edited outlines by source, lost area per cell, roof area per host and transfers as source cell, host building, allocated m² and distance in metres.

Run `make twin-data`, then the following checks from the repository root. Save a copy of the earlier Seattle export before rebuilding for the last comparison.

- `uv run python tools/model3d/check_future.py` checks individual footprints before dissolving them for the roof comparison, rejects a common interior above 0.00000001 m² and checks the extra storeys.
- `uv run python tools/model3d/check_spatial.py` compares rendered roofs with retained buildings, transport, paths and planting. Inherited parcels must pass the same overlap limit as infill in the fitted street model.
- `uv run python tools/model3d/compare_existing.py BEFORE twin/public/data/seattle` compares oriented positions and vertex colours with matching input imagery.

The final footprint audit covered 196,277 retained and rebuilt outlines. The separate rendered check found 0 m² of overlap between rebuilt and retained roofs. All 766 infill sites still connect to walks. All 54,619 cells kept their scored and waterfront population values. All 15,348,860 Today triangles matched by layer, including orientation and vertex colour. These checks cover building footprints. They do not certify every façade detail, interior or structural connection. This earlier pass preserved roof heights on narrow remnants. The [height revision](#building-proportions) addresses those cases.

Nine fixed cameras covered the two stadium sites, the courtyard, the Cascade podium, a duplicate footprint, a narrow corner, north and south Seattle and Elliott Bay. Four comparisons follow. Both columns show Proposed. The right column includes the parcel repairs.

| Earlier proposal | Repaired proposal |
| --- | --- |
| ![North stadium site before](./img/seattle-parcels/StadiumNorth-before.webp) | ![North stadium site after](./img/seattle-parcels/StadiumNorth-after.webp) |
| ![South stadium site before](./img/seattle-parcels/StadiumSouth-before.webp) | ![South stadium site after](./img/seattle-parcels/StadiumSouth-after.webp) |
| ![Courtyard block before](./img/seattle-parcels/Courtyard-before.webp) | ![Courtyard block after](./img/seattle-parcels/Courtyard-after.webp) |
| ![Cascade podium before](./img/seattle-parcels/Podium-before.webp) | ![Cascade podium after](./img/seattle-parcels/Podium-after.webp) |

Imagery includes 2023 USDA NAIP and modified 2025 Copernicus Sentinel data.

## Waterfront revision

Open **Compare waterfront designs** in the viewer or append `#compare` to compare the central piers. The [shoreline gallery](seattle-shoreline/index.html) covers 23 cameras. The [export guide](../../twin/README.md#proposed-shoreline-and-housing-balance) gives the current geometry checks and housing balance.

The figures below describe Compact Sponge at `bb112a98`, before the shoreline revision. The revised viewer shows the waterfront allocation alongside the scored cell counts. The five mapped zones remain unoccupied and mapped grassland remains closed to new housing.

## Revised Compact Sponge plan, 6 December

The solver moves all residents out of every cell with a positive share in any of the five scored zones. It keeps 709,946 residents in Seattle and relocates 240,212 of them. About 11,264 residents live where the liquefaction map has no value. The [exposure table](../../results/exposure.csv) counts mapped zones.

The plan excludes all 6,470 cells with mapped grassland from new housing. The 3D builder also checks parcel edges. It keeps existing buildings touching those cells unless the plan clears their site, and blocks infill across their boundaries. Historic buildings stay. The [land account](../../data/landcarbon/seattle.md) and [phasing table](../../data/phasing/seattle-table.md) use the revised distribution.

Run `make future-export` to rebuild from the saved shapes and interventions. Switch Today and Proposed to inspect any cell. Building forms and heights illustrate the plan. Transport and shelter locations come from the earlier infrastructure studies. The galleries, earlier export totals and server sample below document previous revisions.

The browser rebuild with the revised street network has model ID `29f9b33bd9a6a40428cbb268b6e416bd48c925148c3458b7150245f122160fef`. The geometry audit checks 174,912 rebuilt footprints against the grassland grid. The rendered roof and terrace layers also clear every grassland cell. This check covers residential massing. The separate transport, public space and landmark studies use their own siting assumptions.

The revised browser geometry has 0 m² of rebuilt footprint on mapped grassland. Before the parcel repairs above, the spatial audit found 17,083 m² of projected overlap between housing on inherited footprints and retained buildings. The audit found no such overlap for new infill. All 816 infill footprints meet walks connected to streets.

## Rain Grove in SoDo

Select **Rain Grove** or open `/future.html#rain-grove`. The seven collectors, climbing plants, glazed crowns, amber lights, elevated loop and south lift are part of Proposed in the browser, portable HTML, GLB and derived Blender scene. Today hides them. Rebuild with `make future-export`.

The tallest collector stands at local east 1,227 m and north −2,705 m (47.583134° N, 122.325996° W). The proposed heights range from 35 to 66 m. The anchors and crown radii in `tools/model3d/future_grove.py` are design choices, exported under `rainGrove` in the plan JSON. Footings must clear the modelled ponds, retained buildings and transport. The walk spans the ponds. Only local planting that conflicts with the design is omitted.

The site overlaps river flooding and liquefaction. The model illustrates an outdoor architectural idea. Foundations, safe access, closures, drainage and storage need separate analysis. The population plan, housing capacity and hazard scores receive no changes or credit.

## Compare three revisions of Seattle 2080

[Compare all 25 views](seattle-comparison/README.md) across the starting proposal, the public space revision and the merged citywide architecture. Each row holds the camera fixed. Some small parks, paths and crossings move or disappear when the building footprints change. The gallery includes a draggable divider for local use and the cameras for repeating the review.

The archived stills below use the earlier Waterfront camera.

| Starting proposal at `ab7e752a` | Revised proposal on the same analytical plan |
| --- | --- |
| ![Starting waterfront streets and ponds](../../twin/future/waterfront-before.jpg) | ![Continuous landscape and fine-grained receiving blocks](../../twin/future/waterfront-after.jpg) |

The two comparison stills above show the earlier receiving-cell studies, not the current whole-city rebuild. Across all 54,619 cells, the live rebuild preserves ID, population before/after, scored footprint, scored storeys, intervention, measure, historic status and hazard. Illustrative geometry does not update those fields. Changing scored storeys, footprint, counted buildings or embodied carbon requires a separate decision and upstream rerun.

## Whole-city architecture and accounting separation

### District finishes and facade depth

`future_palette.py` chooses seven illustrative finish families: warm brick, pale render, timber, dark metal, glass, green facade and coloured accents. Jittered 1.4 km design districts favour different mixes; these are not administrative or solver boundaries. Parcel seeds keep each building's finish stable between exports. Towers favour glazing and metal; smaller timber rows retain a broader neighbourhood mix. The palette changes no population, height, occupied footprint, saved shape or scored quantity.

Each finish uses three treatments: recessed bays, projecting balcony ribbons and vertical screens. Browser detail is bounded to two long street faces, two bays per face and three levels below the first setback. Roof fascia catches light on the smaller houses; larger courtyard and mixed-use blocks have glazed ground-floor shopfronts with canopies. These decorative surfaces remain separate from occupied roof layers. Film detail adds faces and levels on the same masses. Green facades include illustrative planting screens, without a measured vegetation area or energy claim.

The module adapts the existing `future_materials.maps` contract: the shared window/relief masks and packed roughness/metalness and normal images are retained, while wall albedo is neutralised before district tinting. `future_glb` registers the finish names through its existing surface table. Florian's material library stays the source for texture construction. Layers use the `Rebuilt ` prefix so film replacement and browser packaging can identify the architecture consistently. `architecture.summary.palette` records counts, shares, district mixes and the number of material/treatment combinations actually used.

The merged model has 208,374 buildings and **21 finish/treatment combinations across 151 illustrative design districts**. Counts describe finish assignments; geometric bay decoration is omitted on tiny houses and bounded by actual tier height.

| Finish family | Modelled masses | Share |
| --- | ---: | ---: |
| Timber | 54,485 | 26.15% |
| Pale render | 50,652 | 24.31% |
| Green facade | 28,678 | 13.76% |
| Warm brick | 20,111 | 9.65% |
| Coloured accents | 19,477 | 9.35% |
| Glass | 18,780 | 9.01% |
| Dark metal | 16,191 | 7.77% |

Visual review uses identical Skyline and New homes camera records at 3024 × 1664 pixels, with Ring City off. Local evidence is in `runs/sync/palette-before-{skyline,housing}.png` and `palette-after-{skyline,housing}.png`; these generated images are not versioned. The geometry is still illustrative architecture, not a photogrammetric reconstruction.

On the `e8277ba4` rebuild base, the palette export has 20,510,201 browser triangles: 841,681,848 source bytes and 393,250,388 bytes after lossless meshopt compression. The full film file is 1,668.7 MB. Close facade decoration occupies separate `Rebuilt reveals`, `Rebuilt shopfronts` and `Rebuilt living screens` layers (260,345,484 uncompressed geometry bytes), which distance packaging can omit without dropping occupied walls or roofs. This is added visual detail, not a download-size optimisation; see the independent browser packaging track.

The earlier palette audit verified all 54,619 immutable planning cells, 208,391 modelled masses, 10,701 retained Shared wall edges and 2,485,026 Today wall edges. Browser and film roof unions both differ from the reconstructed footprint by 1,108.2258 m², within the existing audit tolerance. Compression checked every decoded attribute, oriented triangle, image and scene metadata. Focused tests cover all seven embedded PBR finishes, actual balcony depth, 21 deterministic finish/treatment assignments, final-position statistics after refitting, and unchanged occupied roof projection across browser and film. Palette statistics are collected after rendering so an upstream spatial refit is reflected in the reported district mix.

`future_architecture.prepare` joins each original footprint centre to its source cell. All non-historic originals outside completely emptied restoration cells are rebuilt, including commercial fabric and the two mixed restoration cells. One cell uses nearby housing as described below. Four footprint centres outside the planning grid remain context, together with the recognisable Space Needle. Original heritage walls remain byte-for-byte in Shared; all removed original walls exist only in Today. Proposed roofs use generated materials, never roof photographs.

**Height assumption:** `clip((old_height × 1.14 + 3.2 m) × clip((after + 8)/(before + 8), 1, 7)^0.38, 6.4 m, 390 m)`, with a terrain-clearance minimum of `old roof − original foundation + 3.2 m`. The additive eight smooths ratios at tiny populations. Greater arrivals raise height more; existing occupied parcels become somewhat taller throughout the city. Original height may itself have been estimated by `prep.py`; this is not an entitlement, capacity or structural calculation. Infill uses `clip(plan floors × 3.2 m + small deterministic variation, 9.6 m, 80 m)`. New low roofs, courtyards and tower setbacks vary independently of cell boundaries.

Original parcels are simplified by 0.65 m and inset up to 0.8 m. Setbacks remain within the parcel. New infill follows nearby road orientation, excludes mapped road/rail surfaces and original footprints, and uses deterministic staggered positions rather than rows. Tight cells use the remaining street-side polygon. Smooth restoration fields guide ordinary infill exclusion; a tightly constrained occupied cell still follows the plan's population rather than assuming that an inferred hazard edge moved its residents. Exact ownership, access and clearance still require parcel-level design.

The merged model contains **207,106 replacements and 1,268 infill buildings**. It shows 125,238 timber rows, 73,697 stepped midrises, 6,407 terraced slabs, 1,066 courtyard blocks, 1,798 mixed-use podiums, 123 point towers and 45 sky gardens. Median illustrative height rises from 4.96 m to 9.48 m.

The summed ground footprints change from 30,219,724.39 m² to 25,383,039.47 m². Modelled tier volume is 339,930,189.68 m³, compared with the original area × height estimate of 282,103,056.16 m³. Source footprints can overlap. These totals describe geometry only. The scored housing, energy and land carbon calculations remain unchanged. Estimating embodied carbon would require material quantities and lifecycle assumptions.

`seattle-plan.json.architecture` supplies compact rows with source footprint index (null for infill), cell, family, illustrative height/area, position, base and levels. `infillFootprints` carries only the infill rings, permitting independent export checks. Scored floors/built area stay in the ordinary cell table. Browser and film use identical occupied tiers; film adds floor rims and rooftop solar detail. Published carbon calculations describe the scored plan, not an LCA of demolishing and rebuilding the entire illustrated city.

The integration gate verifies the browser model and its streamed package. The full-detail film and Blender export were not rerun for this integration.

**Known illustrative geometry gap (#i114).** One occupied cell, `r59c154`, gets no new building: it has no mapped source building, and none of its four free components (1,839 m² in total) is reachable by a 2 m walk to the mapped network, even after the frontage search was widened to every street target within 220 m with visibility detours. Its **1.7 planned residents** (1.713, from `data/shapes/seattle-compact_sponge.geojson`) stay in the plan unchanged; the export records the nearest modelled host in `architecture.summary.hostedNearby` (cell, residents, host cell, distance). This illustrative association adds no audited housing capacity and moves no analytical residents. The exemption is the named set `ACCESS_EXEMPT_CELLS` in `tools/model3d/future_architecture.py`, checked again in `check_future.py`; every other occupied cell without a building, `r75c153` and `r79c153` included, still fails the build. Follow-up: a parcel-level access design for that cell, then empty the set.

## Reconstructed boundaries

**Reconstructed from cell shares, own model.** The five choices under Estimated zone edges use the original `citybench.ZONE_BANDS` rasters. In a partial cell, neighbouring fractions suggest which side is inside. A straight cut is offset to match the fraction of a unit square. A narrow ridge or gap can instead get two edges. Shared samples blend adjacent predictions. An ambiguous fraction gets tint without a claimed line. Missing source values remain masked.

The result is sampled at eight intervals per cell for contour extraction and simplified for display. The blend and sampling make final areas approximate. A sharp line cannot establish parcel safety, especially where the underlying hazard layer is much coarser than the city grid. The viewer draws the same estimate over either state. The population overlay deliberately retains the original grid.

Landscape colour follows these transitions. The water network uses a common five-metre sampling lattice across adjacent wet treatments. The source elevation is coarser. Routes prefer low terrain and avoid ridges, narrow gaps, retained buildings, rail and large roads. Short buried box drains can link separated reaches beneath local rights of way. Independent basins remain where the route or grade fails the screen. Surface colours represent proposed channels and planted banks draped on the terrain. They do not predict water levels, discharge, tides or flood safety.

## Verified plan snapshot

The plan at `6430d4d3` and reader at `8482d30c` include the five-zone exclusion, one-cell margin and revised historic policy. The city keeps 709,946 residents. Of those, 220,858 relocate. The 2,523 receiving cells house 291,123 people including existing residents. There are 10,493 restoration cells. These figures belong to this snapshot.

The export's planning input digest is `2638d3c9bef0edefd67fe3de30efb1cf4d63a018e15fe37a727607c8f237da3a`. Both waterfront views use that digest. The generated table lists each file's SHA-256 under `sha256`. The digest identifies the planning and placement inputs. Record the Git revision separately for renderer code and the preparation pipeline. Do not carry these totals into another build without checking its table.

| Cell or layer | Geometry in this build |
| --- | --- |
| Shared city | Seattle terrain, shoreline, mountains, retained buildings, sampled trees and landmark silhouettes |
| Receiving | New architecture follows original street-facing parcels plus staggered infill. Population gains raise the height response. No exact plan-footprint or storey match is asserted for these illustrative forms |
| Restored | Read the specific measure before the broad park or wetland class. Show terraced root forest, firebreak orchard and meadow, park, tidal or salt marsh, pond chains or groundwater canals. Connected-looking channels illustrate the treatment. Flow, grading and fire performance remain untested |
| Mixed restoration | Cells `r98c57` and `r196c215` retain residents. Their 21 original rings are rebuilt; exact occupied parcels and partial landscaping remain unresolved |
| Historic | Retain buildings in all 378 protected cells. Population falls in 171. The population overlay still shows those losses. No new housing or isolation equipment is inferred |
| Other cells | Rebuild non-historic fabric. The overlay shows the actual cell population change, amber for gains and blue for losses. Household routes are unknown |

The preparation model classifies footprints by centre. Outside the protected exceptions, a redesign can replace an entire tower. The model has no parcel ownership, utility, height entitlement or structural certification data.

## How the layers share space

1. **Streets and rail.** The source graph preserves motor frontage and tests whole links before retiring streets. The proposal then fits the visible pavement to occupied footprints. Mapped pedestrian strips use a walking surface. A vacant service run through restored land can become a walk. A shorter bend must keep its junctions, clear the full walking width and pass a grade check. Tunnel-tagged rail stays off the surface. Today retains its original geometry.
2. **Existing conflicts.** The WGS84 points in `seattle-crossings-review.geojson` describe inherited conflicts **before** the surface fit. The proposal trims driveways at walls, tries a short bypass between opposite approaches, and joins facing ends to nearby pavement. It checks the resulting pieces for connectivity, including where a cut split one strip. A bridge needs a shared source node. Stranded pieces without a clear approach are retired. This is an illustrative surface design. The source lacks surveyed road grades and legal access.
3. **Housing.** The citywide rebuild reserves its occupied plates before the coordinated transport, water and planting pass. `future_spatial.py` continues to coordinate those layers; `future_architecture.py` supplies the new buildings. The earlier receiving-only fitting study remains in `future_blocks.py` and its tests. This live citywide interpretation makes no physical floor-area transfers between cells: its illustrative massing is separate from the scored floor-area ledger.
4. **Access and planting.** New infill gets tested entrance walks to the mapped network. Source-derived replacement parcels keep their street relationship; their doors, legal access and parcel-level routes remain unresolved. Inherited footprint/transport alignment ambiguities are explicit review points, following the existing corridor review convention. New wetlands, planting, paths and infill still require clearance from reserved geometry. Park walks need two connections and an illustrative grade screen. Crown radii include the overhead silhouette. Displaced original trees and street geometry remain in Today. These tests establish horizontal geometry only, without rights of access, accessible gradients, response times or traffic capacity.

## Public space and habitat

The proposal opens kerbs at turning streets, merges overlapping footways and ends their paving at the carriageway. Markings require two walk landings, room on the road and clearance from junctions and rail. Ground paving follows the terrain triangles. Elevated approaches keep their deck heights. The same fitted surfaces reserve space for planting, water, boardwalks and new entrances.

The proposal masks aerial ground under removed footprints and retired streets, including beyond estimated hazard contours. It reserves Rain Grove foundations before tracing water. In broad valleys, bends vary across the drainage lattice. Narrow outlets remain constrained. Moist planting follows distance to the bank, with mixed evergreen and deciduous silhouettes, low thickets and open glades. The palette suggests regional vegetation. It is illustrative and carries no biodiversity or storage credit.

Short timber walks need two mapped landings, a clear route and a grade screen. Some widen over water for seating. Small gardens need nearby housing, a connected walk and nearly level ground. Other clearings can take seats or stay wild. The export records locations under `summary.spatial.boardwalks`, `commons` and `crosswalks`. Roof decks, crops and solar arrays follow the longest frontage. Central blocks favour masonry and northern and eastern blocks use more timber siding. Solar coverage and growing yields are illustrative.

### Queen Anne park

Open `future.html#queen-anne` or select **Queen Anne** in Proposed. The summit pond and island lake sit on two walking and cycling loops. Narrower woodland trails reach the surrounding streets. A timber spur ends at a seated overlook. Picnic shelters and play areas sit beside paths, leaving the larger groves undisturbed.

The site design in `tools/model3d/queen_anne.py` clips water and grading to the existing Queen Anne restoration parcels. It fits the park after the city reserves buildings, transport and entrance walks. The original planting sequence stays in use outside the site so the change does not reshuffle distant tree clearances. The proposal uses mixed evergreen and deciduous silhouettes to represent Douglas fir, western redcedar, bigleaf maple and red alder. Close views add flowering meadow plants, sedge margins, logs and stones.

The illustrated open water in the 317.7 ha design area decreases from roughly 47.4 ha to 15.6 ha of pond surface as the parallel channels give way to larger basins, meadow and woodland. These are projected mesh areas. They cannot establish how much water the park can store.

The export records the design under `summary.spatial.queenAnne`. The spatial audit traces gravel and timber triangles to streets in plan view. Grades, access rights, lake levels, drainage capacity and flood performance still need engineering review. The analytical terrain, population and hazard calculations remain on the original grid.

## Matched viewer and mesh checks

### Merged citywide model

At the city boundary, regional terrain used to cover some streets and roofs. Proposed clips the regional triangles to the actual projected grid and interpolates the join from the detailed terrain heights. Today keeps the original faces. Citywide frontage routes and park pads stay inside the terrain used to draw them. The earlier receiving-only exporter can still extend a walk to a context street beyond the grid.

Run `uv run python tools/model3d/check_spatial.py` on the export. It checks that street and greenway triangles touch in plan view, traces infill and park walks to them, compares deck landing heights and intersects pavement with rebuilt and retained roofs. Use `--baseline <previous export directory>` to compare analytical cells and Today triangles. Combined pavement connectivity does not certify a driving route, accessible grades or emergency response times.

With the revised reservoir terrain, the generator connected 80 gaps between separate components and retired 421 isolated pieces where it found no suitable link. It added 223 bypasses around buildings. All 4,027,378 rendered street and greenway triangles form one component in plan view. All 2,171 walk components reach streets, including access for 1,275 new infill footprints. All 118 boardwalk ends meet streets within 30 mm vertically. The audit measured zero route overlap with occupied buildings. Inherited building-to-building overlaps remain a separate review item.

To revisit the East Roy Street example, open `future.html#camera=1720,2210,355,1870,2050,125`. The two Link alignments here are mapped tunnels. The surface footway between Federal and 11th keeps its entrances while taking a gentler line.

| Previous proposal | Regenerated proposal |
| --- | --- |
| ![Tracks cross buildings and a winding footway crosses the lawn](seattle-routes/before.jpg) | ![Tunnels stay below ground and a direct footway joins the greenway](seattle-routes/after.jpg) |

### Earlier receiving-only study

The earlier coordinated receiving-only study compared nine cameras to the flight viewer at `d1adc68b`. It reported zero proposed-housing/water overlap with transport, 6,460 housing footprints meeting walks and 7,681 walk components touching transport. Those counts describe that study, not the current citywide geometry. Current export checks and geometry quantities are reported separately below.

That earlier study hosted 409,395 m² of modelled floor space outside its source receiving cell, at most 559.4 m away. The whole-city rebuild supersedes that visual allocation while preserving its street/wetland coordination work. Official per-cell residents, floors and footprint remain unchanged; physical adoption still requires reassessment.

### Earlier public space revision at `f5e3c519`

The public-space revision uses `ab7e752a` as the comparison. All 54,619 analytical cell records and 14,790,794 oriented Today triangles match. The proposal retains 56,877,015 m² of assigned gross floor area. The exported triangles measure 56,877,011.79 m² after coordinate rounding. Transfers total 409,233 m², at most 559.4 m between cell centres. Modelled heights differ from planned heights in 367 cells. Reassess exposure and energy before adopting the physical changes.

All 6,461 proposed housing footprints meet a walk. All 7,159 walk components reach mapped transport. The model converts 44.97 km of local links to greenways and selects 155.66 km for narrower local paving. It adds 53 marked crossings, 217 gardens, 86 seating areas and 58 timber crossings, including 41 viewing bays. The largest height difference at the 116 rendered boardwalk landings is 0.015 m.

The inherited network has 216 components. The review map flags 12,829 street or path overlaps with retained buildings, down from 14,111, and 1,179 rail overlaps. These are projected strip and footprint pairs. A tunnel, canopy or elevated structure can overlap in plan. Confirm grades and actual access before changing those routes. Some aerial seams remain visible at the edge of the proposal.

The proposed GLB shrank from 639.6 to 622.2 MB. The on-demand Today delta grew from 243.7 to 246.5 MB. A short matched local Chrome waterfront flight measured a median frame interval of 16.7 ms in both versions. Repeat on target hardware.

## Shared inputs and outputs

All paths below are relative to the repository root. Local coordinates use the main model's UTM 10N origin in metres. Blender uses east, north, up. glTF uses east, up, minus north.

| Input | Join and interpretation |
| --- | --- |
| `tools/model3d/prep.py` | Whole-city terrain, buildings, roads, trees and redesign arrays. Check the removal mask against the current grid. The viewer combines vertex colours and embedded textures |
| `rehousing.city_inputs`, `data/heritage/seattle-districts.geojson` | Baseline population and transform for every inside cell, including absent shapes. Use the project heritage mask |
| `data/shapes/seattle-compact_sponge.geojson` | Join ring and cell ID. Read residents_today, residents, built_m2, kind and floors. A missing final shape has zero residents |
| `data/styles/seattle-compact_sponge.geojson`, `data/styles/seattle.json` | Join intervention ring to cell. Read kind, measure, emptied_for, residents, floors and height_m. Reconcile city totals, moves and counts to the compact_sponge score |
| `data/siting/seattle-{shelters,stops}.geojson`, `seattle.json` in that directory | 86 shelter and 22 rail stop proposals. IDs, points, straight-line reach and residents within reach. Reach does not establish capacity or service |
| `data/hazards/seattle/grid_{design,outage}.json` | Join seven selected microgrid district indices and names to reference substations. Sizing uses today's population. Points identify districts, with no battery parcel assigned |
| `response_agent/results/seattle/` | Read slopes.geojson, quake_docks.geojson and landslide/quake settings. Show 65 representative slope centres and two proposed docks. A slope point represents a zone |
| `data/flair/seattle-sites.json`, `data/flair/seattle.json` | Join concept and verdict by ID. Keep all 17 records. Map only four screened passing point candidates. Retain other geometries and derivation rules in the table. F08 still references the earlier failed endpoints, so the separate Ring City concept must not be attributed to that candidate |
| `data/model3d/seattle-study.json` | Optional architectural interpretation keyed to a screened candidate, with a local offset and roof radius. Changing a review study does not change the solver |

The browser uses losslessly compressed `seattle-2080-browser.glb` and lazy `seattle-today-browser.glb`. The full uncompressed `seattle-2080-film.glb` carries the same massing plus finer detail; Blender imports that file and the original Today delta. Shared/Today/Proposed collection names stay stable. A historic wall belongs once in Shared. Never concatenate both states for a film. In Blender leave **Shared** on and switch both viewport and render flags for **Today** and **Proposed**. The default camera remains Seattle Center. Planning references are optional empties in a hidden collection. The embedded JSON contains the full table.

The older `tools/model3d/scene.py` builds its own bars, materials and landscape from prep arrays. Its film shots can differ even with identical input cells. For a matching film use `runs/seattle-2080/Seattle-2080.blend`. A future migration could import the Future layers into the legacy lighting rig. Editing that rig alone will not update the browser.

## Film and browser contract

Keep the collection names and use the parent layer plus phase for selection. Numeric tile suffixes and object counts can change. Blender may append numeric suffixes to duplicate material or object names from the second GLB. Three.js normalises spaces to underscores. Read the original GLB names below before any importer renaming.

| Parent phase in glTF extras | Layer names |
| --- | --- |
| shared | Ground, Lakes and Sound, Sound beyond city, Cascades, Arterials, Streets, Rail, Existing canopy, retained building layers and Seattle landmarks |
| today | Original ground, local streets, Existing canopy and the replaced building layers |
| plan | Plan ground, Rebuilt palette + finish family, Rebuilt reveals, Rebuilt shopfronts, Rebuilt living screens, Rebuilt roofs, Rebuilt terraces, Rebuilt frames, Solar, Paths, Planting, Ponds, Marsh, Canals and Rain court study |
| ring | Optional [Ring City](ring-city.md) infrastructure. Separate GLB, hidden Blender collection and browser switch. Turn it off for present-day shots |

Building layers include Shingle roofs, Seattle roofs, Utility walls, Residential siding, Low-rise facades, Office facades and Mechanical penthouses. Keep **COLOR_0** and **TEXCOORD_0** where present. The illustrated materials use colour, packed roughness and metalness, and normal maps. Foliage uses an alpha mask on intersecting cards. City colours is the plain vertex-colour material. Photographic materials use colour only. The GLB root carries the digest, summary and image credits. Only layer parents carry `extras.phase`. There are **no per-building IDs, cell IDs, floors or kind extras**. Tiles can contain many buildings. Historic fabric shares the ordinary building layers. Parks share Plan ground and Planting.

Current export sizes and verification results are recorded below after rebuild. Older photographed proposal sizes and object counts do not describe this citywide rebuild. Keep Ring City hidden for a direct comparison.

| Material names in the photographed proposal | Embedded maps |
| --- | --- |
| meadow, water, marked asphalt, asphalt, track, shingles, cladding, siding, brick, curtain wall, pond, gravel, photovoltaic, glazing, cedar | Three 512 × 512 maps per material |
| foliage | 1024 × 1024 colour and alpha |
| USDA NAIP 2023 centre, USDA NAIP 2023 city | 4096 × 4096 and 2595 × 4096 colour, respectively |
| Copernicus Sentinel-2 2025 | 2870 × 3640 colour |
| City colours | Vertex colour only |

The exporter checks indices and finite coordinates. `check_future.py` audits immutable planning fields, complete source replacement, protected original walls and actual projected new roofs. Browser compression verifies decoded attributes and topology against the uncompressed source. Normal maps rely on renderer-generated tangent space; keep UVs when replacing a shader. A prior Khronos validation applies only to the earlier proposal, not this rebuild.

Read `seattle-plan.json` or the embedded Blender text for cell ID, kind, held, measure, floors, architecture and modelled building count. The additive `boundaries` field maps hazard keys to flat pairs of local XYZ endpoints. Spatial lookup gives cell context. An exact mesh-to-building join would require an agreed face attribute or side table and importer tests. Do not assume tile centroids identify a building.

**Rendering.** The browser uses a generated Pacific sky for background and reflections, ACES filmic tone mapping and local sun shadows. It skips distant facade and solar tiles at draw time. Blender imports the same geometry and packed images with separate lighting. Use rendered or material preview mode for the textures. The film can replace shaders by layer and add atmosphere or bevels. Per-window emission or per-building selection would need new masks or attributes. Screen-space ambient occlusion would require depth targets, extra passes and mobile GPU checks. The [river flood sequence](seattle-simulations.md) is separate. Animating it here requires registering its depth frames to this terrain and checking the time axis.

## Photographic context

![Lakeside view in the browser with aerial and satellite imagery enabled](../../twin/future/lakeside.jpg)

The **Aerial and satellite imagery** switch replaces the photos with neutral colours for comparison. It never changes population or geometry. **Lakeside** looks over the receiving blocks towards the restoration near r129c186. The camera approximates the earlier manually orbited neighbourhood view. For other matched views, append `#camera=east,north,up,targetEast,targetNorth,targetUp` to a fresh viewer URL, substituting the six coordinates in metres.

* **USDA NAIP 2023** public-domain aerial photography supplies unchanged ground, original ground and eligible flat Seattle roofs. Hipped roofs, walls and proposed landscapes use illustrated materials. A photograph can show earlier buildings or vegetation. The optional near-infrared layer refines the displayed shoreline in the main preparation step
* **Contains modified Copernicus Sentinel data (2025)**. Regional terrain including Rainier uses Sentinel-2 L2A true colour at 40 m. The June 8 pass takes priority over June 30 gap fill. [Registration, attribution and source tiles](../../data/model3d/seattle-region.json) accompany the committed mosaic. Recreate it with `uv run python tools/model3d/fetch_landscape.py`
* The export records image checksums under `landscape` and `imagery.layers`, independently of the planning digest. All local photographs work offline. The optional Google streaming panel is independent and requires its own project key online

## Rain court study

![Open timber canopy near the F03 candidate point](../../twin/future/court.jpg)

The screened Flair point F03 still names S01 in its source description. **The current S01 is 135 m away.** Keep both coordinates. This optional roof explores a public gathering space near F03. It carries no shelter assignment, energy credit, new residents or approved tower. The folded roof centre sits 17 m east and 15 m south of F03. Its outline clears mapped buildings, major roads and rail. Supports avoid mapped paths. Survey, access, drainage and structural checks remain open.

Use the Rain court checkbox to hide the study. For a film without it hide the **Rain court study** parent and children in Proposed. The downloadable GLB always includes that separate layer when the study is built. The planning menu can display independent references even in Today for comparison.

## Rebuild and verify

Once the planning owners have regenerated matching style, score, shapes and site exports, run **`make future-export`** at repository root. This runs fresh preparation and writes the browser assets plus `runs/seattle-2080/{Seattle-2080.blend,Seattle-2080.glb,Seattle-2080.html,seattle-plan.json}`. Open the offline HTML directly. Use `make dev` and `/future.html` for the full app. The export consumes published inputs and never reruns the solver. A stale shape or mask needs the upstream export corrected.

For the photographed version, first run `uv run python tools/model3d/future.py` to prepare the input directory. Then run `uv run python tools/model3d/fetch_imagery.py --input runs/model3d/seattle-2080/input` and `make future-export`. Without that local download, regional satellite colour is still included. The standalone proposal GLB excludes the optional transit overlay. Its separate GLB and JSON sit alongside the export.

The export runs `uv run python tools/model3d/check_future.py` before packaging. It checks hashes, embedded photo bytes, all cell populations and plan quantities, new-family/source coverage, projected occupied roof unions and original wall triangles in both phases. It does not compare illustrative roofs to scored `built_m2`. Heritage remains exactly protected; the mixed occupied cells are now rebuilt.

The second audit checks plan-view overlaps and traces new infill to walks and walk components to streets, including inherited source parcels in the fitted street model. Run `uv run python tools/model3d/check_spatial.py --baseline PATH` with an earlier export directory to compare overlap areas and every oriented Today triangle. Capture matched browser views with `node twin/future/spatial-review.mjs http://localhost:5273 runs/review/after`. Use `wide` as the third argument for widescreen stills. Use `review extra.json` for the standard set plus an array of additional cameras, each with `name`, `eye` and `target`. Both modes measure a short flight. Timing varies with hardware, caching and load.

## Placement contract and decisions still open

Today the generated `twin/public/data/seattle/seattle-plan.json` is the shared placement table. Read `fields` with `cells`, `sites` by ID, `views`, `study` and `planId`. Site records include kind, name, source, details and available point or outline geometry. The browser maps records marked `mapped`. The Blender export reads that same flag. Failed, area-only or derived concepts never acquire invented point locations.

For approved layout additions I suggest two WGS84 GeoJSON collections, **districts** for named polygons and **features** for points, lines and footprints. Give each feature a stable ID, kind, name, source path, source feature ID when available, decision status and optional district ID. Reference existing sites by ID and validate against the plan digest on rebuild. Keep candidate and approved layers switchable. A population, use or capacity change must first go through its planning owner. These proposed collections do not yet drive the build.

| Open choice | Modelling recommendation and cost |
| --- | --- |
| Hill towns | Low effort to label existing concentrations after boundaries and names are agreed. Show distance to actual proposed stops. Avoid implying every ridge has rail |
| Duwamish and Interbay | Use present cell treatments now. A raised working port or continuous tidal delta needs retained workplace parcels, elevations, freight access and hydrology. High effort |
| Forest seams | Existing slope treatments are inexpensive to connect visually. Verify corridor continuity and species before claiming protection |
| West Seattle crossing | A labelled route sketch is inexpensive after endpoints are chosen. A credible cable or rail crossing needs alignment, grades, clearance, transfers and demand. High effort |
| Heritage islands | Building retention already works. A cutaway can illustrate isolation. A city-wide retrofit claim needs building-specific engineering |
| Hill hubs | Compare shelter, stop and grid references first. Choose sites, programme and capacity before combining them. Resolve F03 versus S01 explicitly. A single study is inexpensive, network coverage needs another analysis |

The optional Ring City overlay illustrates transport and hub ideas independently. It adds no residents and makes no change to the approved inputs of the housing model

### Concealed seismic reinforcement

The Blender export fits [illustrative timber shear walls and concrete cores](../../film/seismic/README.md) to proposed buildings. The collection is disabled by default. Its film snapshot, editable components and comparison views live in `film/seismic/`. Each export recalculates placements from the imported roof meshes. The web geometry, Today comparison and scored plan are unchanged.
