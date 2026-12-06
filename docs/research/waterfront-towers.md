# Original Seattle 2080 waterfront towers

![Original waterfront: leaning towers, two sky bridges, planted floors and the elevated bay line](img/waterfront-2080/seattle-2080.jpg)

Felix selected this original snippet on 6 December, 01:10 PT: “nice genau das meinte also diese futuristic sky scraper. pushe das und dann draft message und to clipboard für meinen kollegen damit er es dann ins main model einbauen kann”. This is the independent source and asset handoff for Florian, who owns the current 2080 redesign and Ring City. It does not integrate the towers into that model. Ticket: #i132; #i114 remains open for landmark integration

## Open and rebuild

From the repo root, `make dev`, then open [the original waterfront](http://localhost:5273/waterfront-2080.html). Its five camera buttons and Daylight/Sunset toggle are the historical controls. The default is the original dark-sky sunset look; “glow” below means unlit coloured geometry, not bloom or a physical light source

Open [the landmark browser](http://localhost:5273/waterfront-landmark.html) to choose and orbit each asset, or append `?asset=gateway-pair-bridges`. GLBs are served at `/landmarks/waterfront-2080/<file>.glb`. No external assets, textures, CDN or credentials are needed

For the committed landmark library alone, run `make twin-install`, then `cd twin && npm run dev` and open the landmark browser directly. That view needs no generated city data or full Python city export; the complete historical waterfront scene still needs the `make dev` build above

- Sources: [`twin/future/waterfront-2080/`](../../twin/future/waterfront-2080/), recovered from `c6c098f4`, 5 December, “feat: build an explorable Seattle 2080 waterfront and export it as GLB”
- `design.js`, `city.js`, `geometry.js`, `view.js`, `view.css` are byte-identical to that commit; `build.mjs` changes only input/output paths; the standalone HTML changes only module, stylesheet and GLB paths
- `make dev` / `make twin-data` rebuild the full original scene into ignored `twin/public/data/waterfront-2080/waterfront-2080.glb`; it is 26,148,852 bytes, 2,182 footprints and 819,421 triangles
- The full scene SHA-256 is `aebd667caef7446602503f3467f70b670a6f11d22b6c287a806b3eefa05543ea`, identical to the local saved `runs/seattle-2080/original-waterfront/Seattle-2080.glb` at verification time
- The current `twin/future.html`, `twin/future/view.js` and Python model sources are untouched

Re-export the committed reusable pieces without rebuilding the main city:

```sh
make twin-install
node twin/future/waterfront-2080/export-landmarks.mjs
```

The exporter exposes the original private tower function through an in-memory module. Rail/station, island and pier-ring sections are extracted from the same source, with explicit selection of the segment and island. There is no independently maintained copy of those shape algorithms. Rebuilding the full snippet still uses its original `build.mjs`

## Tower parameters from design.js

All dimensions are metres; twist is radians. `h` is the nominal swept body height, not the maximum of all roof trees, crowns or spires. Floors are exactly `ceil(h/5)`, a visual subdivision rather than audited housing storeys. `r` is an input radius; the base envelope depends on the family profile. Coordinates below are the original snippet's rotated **X/Z** frame

| Site / GLB | Family | Original X, Z | h | Floors | r | Lean | Twist |
|---|---|---|---:|---:|---:|---:|---:|
| [tower-1-gateway](../../twin/public/landmarks/waterfront-2080/tower-1-gateway.glb) | gateway | −335, −118 | 465 | 93 | 77 | 69 | 1.3 |
| [tower-2-gateway](../../twin/public/landmarks/waterfront-2080/tower-2-gateway.glb) | gateway | −79, −118 | 419 | 84 | 69 | −69 | −1.3 |
| [tower-3-spire](../../twin/public/landmarks/waterfront-2080/tower-3-spire.glb) | spire | −827, −232 | 268 | 54 | 62 | −32 | 1.7 |
| [tower-4-terraces](../../twin/public/landmarks/waterfront-2080/tower-4-terraces.glb) | terraces | −1310, −334 | 162 | 33 | 53 | 8 | −0.8 |
| [tower-5-sail](../../twin/public/landmarks/waterfront-2080/tower-5-sail.glb) | sail | 437, 32 | 306 | 62 | 66 | 35 | 2.1 |
| [tower-6-terraces](../../twin/public/landmarks/waterfront-2080/tower-6-terraces.glb) | terraces | 742, 199 | 206 | 42 | 55 | 20 | −1 |
| [tower-7-spire](../../twin/public/landmarks/waterfront-2080/tower-7-spire.glb) | spire | 1180, 242 | 386 | 78 | 76 | −62 | 1.4 |
| [tower-8-sail](../../twin/public/landmarks/waterfront-2080/tower-8-sail.glb) | sail | 197, −752 | 332 | 67 | 60 | 30 | −1.5 |
| [tower-9-terraces](../../twin/public/landmarks/waterfront-2080/tower-9-terraces.glb) | terraces | −663, −927 | 278 | 56 | 62 | 16 | 1.1 |

At height fraction `t=y/h`, the section centre is `x + lean*t²`, its rotation is `twist*t`, and its two ellipse radii are `r*P(t)` and `0.75*r*P(t)`. The continuous ring has 32 vertices

| Family | Taper profile P(t) | Body footprint at y=0, before projecting floors |
|---|---|---|
| gateway (default) | `0.98 − 0.37*t − 0.26*sin(π*t)` | Ellipse diameters `1.96*r × 1.47*r` |
| spire | `1 − 0.79*t + 0.06*sin(3*π*t)` | Ellipse diameters `2*r × 1.5*r` |
| terraces | `1 − 0.13*floor(4.99*t)` | Ellipse diameters `2*r × 1.5*r`; five stepped radius bands |
| sail | `0.86 − 0.5*t + 0.19*sin(π*t)` | Three-lobed ellipse: multiply horizontal offsets by `1 + 0.17*cos(3*2π*i/n)`; y gains `(a−cx)*t*0.95` before that horizontal multiplication |

The base planted floor adds 11 m to both pre-facet ellipse radii. This is why `2*r` is not an asset's required clearance. Use each asset's measured `bounds` in the [manifest](../../twin/public/landmarks/waterfront-2080/manifest.json) for fit, including lean, ribs and roof trees

All families share the following floor, roof and glow parameters directly from `tower()`:

- Glass wall colours: `#125164`, every third segment `#216078`; opaque vertex-coloured surfaces in the original, not transmissive glass
- Every tenth floor is a planted terrace: overhang 11 m, thickness 2.6 m, 25 tree locations with size 6; other even floors have 2 m overhang and 1 m thickness
- Non-garden floors with `i % 4 == 1` carry a gold `#ffbc62` strip, 0.7 m high, offset 0.35 m outside the glass
- Garden glow runs from `y−0.1` to `y+1`, at `overhang+0.1`; mint `#60ffea` every twentieth floor, gold on alternate garden levels
- Twelve porcelain `#ffecd2` swept ribs use 41 vertical samples; four ribs have radius 2.5 m, the others 1.1 m
- Crown: planted cap from nominal h to h+3, 24 roof tree locations with size 9, mint halo at h+13 with tube radius 1.5 m, eight supports of radius 0.85 m
- Spires additionally taper from radius 10 m at h to radius 0.5 m at h+68, with a gold beacon from h+67 to h+70

The [paired towers asset](../../twin/public/landmarks/waterfront-2080/gateway-pair-bridges.glb) preserves sites 1 and 2, their 256 m base-centre separation and **both** inhabited sky bridges, at y=184 and y=367, z=−118. Each bridge joins the leaning centres at that height: glass beam radius 13 m, porcelain beams radius 7 m at y±9, a gold edge at z=−105 of radius 1.1 m, and trees spaced 8 m along the deck

## Other reusable pieces

![Original elevated rail and planted islands](img/waterfront-2080/bay-line.jpg)

The rail follows a `CatmullRomCurve3` through these original XYZ control points:

```text
(-1710,8,-170), (-1440,41,136), (-983,45,291), (-580,52,407),
(-150,48,373), (220,44,479), (630,52,631), (965,46,870),
(1300,36,990), (1650,8,921)
```

Stations are at arc-length fractions 0.16, 0.405, 0.66 and 0.835, with tangent-aligned elliptical platforms. The exported station is the one at **t=0.405**; its original XYZ is **(−397.450, 51.106, 395.586)**, with full precision recorded as `sourceStation` in the manifest. The original track has 220 subdivisions; the exported segment retains sample indices 70–110, supports 14–22 of the 44-division support layout, and the train beginning at t=0.431. Deck radius 6 m, mint edge radius 1.4 m; support columns radius 3 m begin at y=−6. Station platform radii 66×20, thickness 4 m at y−6; roof radii 63×21, thickness 3 m at y+21; twelve radius-1 columns, lift, shore connector and raised garden footpath retained

The single exported island is the station's first island, offset (0,0), original X/Z centre **(−397.450, 395.586)**, nominal radii **122×65 m**, rotated by station tangent angle−0.26. Its turquoise foundation spans y=−6 to −2 with radius offsets +17/+13; beach y=−2 to 1 with offsets +7/+4; planted crest y=1 to 5 with offsets 0/−4. Planting follows the original size-10 tree algorithm and excludes the 17 m lift clearing. Standalone exports reset random seed to 2080, so tree colours/positions can differ from the full scene's later random stream

The pier-ring asset is the circular feature visible in the original screenshot: **the source calls it Seattle Great Wheel**, not a separate ring sculpture. `city.js:landmarks()` places its centre at (206,31,304), rim radius 27 m, twin rims at z±4, and a pier centred at (205,−6,271), ellipse radii 33×68 and height 7. Both rims have 48 samples, unlit gold tubes radius 0.65, spokes radius 0.22, supports radius 1.2 and small cabins. The source contains no independently named ring-sculpture generator

![Original north skyline and Space Needle reference](img/waterfront-2080/space-needle.jpg)

## Asset contract and sizes

All 13 GLBs are committed under [`twin/public/landmarks/waterfront-2080/`](../../twin/public/landmarks/waterfront-2080/). They are texture-free glTF 2.0, metres, right-handed **Y up**, with identity root transforms. The horizontal AABB centre is (0,0) in X/Z and the lowest vertex is at Y=0. `sourceOffset` in the manifest and root node extras restores source coordinates: `sourcePosition = assetPosition + sourceOffset`. The offset accounts for leaning crowns and below-water bases; it is not always the nominal tower centre in the table

| Asset | Bytes | Triangles |
|---|---:|---:|
| tower-1-gateway.glb | 877,096 | 36,472 |
| tower-2-gateway.glb | 818,836 | 33,984 |
| tower-3-spire.glb | 643,928 | 26,512 |
| tower-4-terraces.glb | 514,796 | 20,968 |
| tower-5-sail.glb | 692,476 | 28,564 |
| tower-6-terraces.glb | 571,640 | 23,396 |
| tower-7-spire.glb | 777,324 | 32,248 |
| tower-8-sail.glb | 709,300 | 29,320 |
| tower-9-terraces.glb | 643,976 | 26,516 |
| gateway-pair-bridges.glb | 1,736,752 | 72,236 |
| bay-line-station.glb | 99,120 | 3,920 |
| tidal-island.glb | 133,600 | 5,352 |
| pier-ring-great-wheel.glb | 95,416 | 3,660 |
| **Total** | **8,314,260** | **343,148** |

Materials are named by original layer: `waterfront.towers.vertex-colours`, `waterfront.green.vertex-colours`, `waterfront.transit.vertex-colours`, `waterfront.icons.vertex-colours`, `waterfront.lights.unlit-glow`. Palette detail stays in `COLOR_0`; preserve that attribute. Lighting uses `KHR_materials_unlit`. It does not emit light onto other surfaces and has no bloom. There are no separately assigned porcelain/glass material slots; a port can split by palette if needed. The three reference JPEGs total 881,595 bytes and are downscaled to width 1440 from the original local PNGs

## Integration guide for Florian

### Current placement path, verified in source

[`future.py:build()`](../../tools/model3d/future.py) reads the judged plan through [`future_plan.read_plan()`](../../tools/model3d/future_plan.py), projects source sites through `prep.Projector`, and creates `future_city.Surface`. [`future_architecture.prepare()`](../../tools/model3d/future_architecture.py) keys mapped source parcels to cells, protects heritage and the Space Needle, replaces occupied parcels, and tests street-facing infill against roads, rail, exclusions, restoration and slope. It returns a removal mask, building tier records and per-cell architecture metadata

`height_for()` uses `(old_height*1.14+3.2) * clip((after+8)/(before+8),1,7)^0.38`, clipped to 6.4–390 m; parcel preparation also keeps the roof above the old roof. `family_for()` chooses timber rows, stepped midrises, terraced slabs, courtyard blocks, mixed-use podiums, point towers and sky gardens from parcel shape, height and seed. The existing “Sky garden” family is a different Python massing design; it is not this recovered twisted generator

`future.py` calls `future_spatial.build(..., citywide={buildings, architecture})`, then `future_architecture.render(..., proposal)` for the batched browser architecture. `CityFile.emit` groups meshes by phase and material and tiles the geometry. The optional film export replaces architecture with richer detail, while `ring_export.export()` exports Ring City separately. These are integration hooks to use in Florian's own change, not changes made by this handoff

The board's #i114 says **“#i114 open for landmarks only”**: the citywide rebuild shipped in `659f976f`. Keep that work and add selected landmarks deliberately. Known nearby-hosting geometry exception r59c154 is documented there and is unrelated to this asset recovery

### Option A — load GLBs as reusable landmarks at chosen plan cells

Recommended first for the hand-in: retain geometry/material buffers per GLB and reuse instances at selected cell/site anchors. The landmark browser shows the assets with the same Three.js `GLTFLoader` already used by the twin. **The current Python exporter has no automatic loader or registration for this library**: Florian still needs a viewer attachment or a GLB composition/import adapter, and matching film/Blender loading if the assets should appear in renders

Attach only to Proposed; record asset ID, cell ID, anchor, orientation and scale in a tracked placement manifest. Fit the actual bounds, terrain and street clearance, reserve the full footprint against regular architecture to avoid overlaps, and retain heritage/site exclusions. A 465 m tower with projecting terraces or the 256 m pair cannot be assumed to fit one 100 m cell. For water assets preserve the sea datum: their normalized minimum is the seabed/pier bottom, so subtract the manifest's source-bottom depth when grounding them at sea level

Python geometry is local **east, north, up** in metres; `CityFile.emit` converts `(east,north,up)` to glTF `(east,up,−north)`. A GLB imported into that Python frame therefore needs `(gx,gy,gz) → (gx,−gz,gy)` before the chosen site heading/scale/translation. Avoid applying this conversion twice in a browser loader, where both the city and assets are already glTF Y-up

### Option B — port the parametric generator to Python

Port `tower`, `oval`, `Parts.sides/solid/beam/path` and `tree` from the preserved sources into a new landmark module. Match the 32-point rings, floor cadence, seeded planting, lean, twist, taper and sail's vertical warp before adding new materials. Feed vertices/indices/colours through the proposal emitter, converting the coordinate frame once. Expose the nine source parameter records as presets, then adjust dimensions only in explicit placement records. Reserve footprints during `prepare()` before regular buildings are generated, render landmarks alongside `future_architecture.render()`, and mirror them in the film path. Run existing future/spatial checks plus visual comparisons against the GLBs

This requires more work than loading the assets but supports footprint fitting, level of detail, cell-specific dimensions and consistent shared browser/film output. Do not replace the current citywide architecture generator with the old schematic `city.js`

### Location candidates and coordinate warning

- **Original waterfront**: the leaning pair and single towers at the table coordinates recover the appearance Felix selected; bay-line station and islands remain concept studies over schematic water, with no hazard or foundation approval
- **District centres**: use a few lower terraces or scaled sail presets as visible civic anchors, fitted to free parcels and existing street access, rather than spreading identical supertalls across the city
- **Transit stops**: evaluate named source points from `data/siting/seattle-stops.geojson`, alongside shelters and existing rail in `data/siting/`; use stable source IDs via `future_sites.read_sites()`. No stop or shelter is moved by this handoff, and the old illustrative bay line is not the plan's proposed rail network

For a faithful geographic transfer, do **not** use old X/Z as main-model east/north. `city.js:project()` uses origin (−122.3425,47.6095), approximate scales 75,180 m/degree longitude and 111,190 m/degree latitude, then rotates the map. Undo the old rotation for each original point:

```text
east  ≈ (0.819152*x − 0.573576*z) / (0.819152² + 0.573576²)
north ≈ (−0.573576*x − 0.819152*z) / (0.819152² + 0.573576²)
lon = −122.3425 + east/75180
lat =   47.6095 + north/111190
main_xy = prep.Projector(32610, *meta['origin_lonlat'])(lon, lat)
```

That recreates the old approximate projection; it does not make the schematic shoreline real. For new placements, anchor directly to chosen current plan cells/sites and use `surface.ground(x,y)` for elevation

**Residents per cell stay the plan's.** Landmark height, floors, volume and appearance are illustrative; they do not change judged population, density, floor limits, built m², carbon, hazard exposure, solver inputs or submitted shapes. Keep that distinction visible. A real change to those numbers is a separate plan decision and verification task

## Verification and remaining weaknesses

Real Chrome 158.0.8127.108 rendered all five original camera views, the daylight toggle and all 13 individual GLBs, with zero page/HTTP errors. Five preserved source files were compared byte-for-byte to `c6c098f4`; the rebuilt full scene also matches the saved original GLB hash. Screenshots and `verification.json` are local under `runs/sync/waterfront-2080-final/` (initial review/contact sheet: `runs/sync/waterfront-2080/`). The visual review confirms the paired leaning towers, twisted sails, luminous floor/crown lines, bay-line station, planted island and pier ring. The overview camera differs from the manually framed original PNG; the underlying scene is identical

Repeat from the repo root after `make twin-data`:

```sh
node twin/future/waterfront-2080/verify.mjs /absolute/path/to/runs/sync/waterfront-2080
```

The script checks glTF headers, hashes, self-contained buffers, named materials, vertex colours, measured ground-centred bounds and source preservation; it starts an isolated Vite port and real Chrome, then closes both in `finally`. It does not attach to another session's server or browser

Weaknesses: opaque illustrative glass, no bloom, flat terrain and schematic coastline; original heights are concept heights, not a validated fit to current planning limits; per-asset tree random streams differ from the full scene; rail cut ends are not a modular connection standard; water assets need correct sea-level offset. No integration, site clearance approval, engineering or resilience claim is delivered here. Export API checked against [official Three.js documentation](https://threejs.org/docs/pages/GLTFExporter.html); Context7 was unavailable because its monthly quota was exhausted
