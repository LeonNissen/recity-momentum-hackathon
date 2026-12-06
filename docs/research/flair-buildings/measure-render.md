# Swarm 5: measuring and rendering building flair

Research pass, 5 December 2026. Angle: give futuristic building concepts numbers on the Flair rubric (`docs/research/flair-criteria.md`, parts A to D), and say how to draw them credibly in the twin.

Sources were read as search summaries and doc pages, not as full papers. Figures not confirmed in a source are marked **unverified**.

## 0. What the twin draws today (read from the repo)

- Whole-city Seattle: 300,581 footprints, 67% with `height_m` (twin/README.md, #i58). Drawn as a MapLibre `fill-extrusion` layer from PMTiles (`twin/src/tilebuildings.js`). Colour is by height source or by a height ramp. No per-type material, no roofs, no tiers.
- GeoJSON path and film look: deck.gl `GeoJsonLayer`, `extruded: true`, `getElevation` from `buildingHeight()` (`twin/src/raster.js`). The film look (`twin/src/filmscene.js`) adds a `LightingEffect` with ambient plus warm key and cool fill `DirectionalLight`, and a `material` (ambient 0.42, diffuse 0.7, shininess 24).
- Design styles (#i56): new-homes cells of 100 m stand as plain blocks at `height_m`, orange to red by storeys. This is the slot where flair buildings would go.
- Measured: 300k buildings run at 2.5 to 7.8 ms median per frame on an M5 Pro (tiles or GeoJSON). So the base city has frame budget to spare. The costly part is load size (110 MB GeoJSON vs 16.7 MB of tiles fetched).
- Key gap: the deck.gl `LightingEffect` does not light MapLibre's own `fill-extrusion` layer. MapLibre uses the style's root `light`. The two paths must be tuned separately.

## 1. Building-level measures, with sources and computability

Legend for "Computable": **Twin** = from footprints, heights, land use. **Frame** = from rendered images. **Declared** = a design input we state on the project card, not data.

| Measure | What it says | Source | Computable | How |
|---|---|---|---|---|
| Silhouette / skyline complexity | In 60 students ranking 9 synthetic skylines, silhouette complexity drove preference, pleasure and arousal | Heath, Smith & Lim 2000, *Environment and Behavior* 32(4):541-556, [doi 10.1177/00139160021972658](https://doi.org/10.1177/00139160021972658) (abstract only) | Twin + Frame | Height variety per cell (coefficient of variation, Shannon entropy over height bands). Roofline breaks per 100 m. Fractal D of the silhouette from frames (rubric L6) |
| Façade complexity, inverted U | Preference peaks at intermediate complexity (Berlyne). Akalin et al. 2010 report this for house façades | [Akalin et al., Open House Int. 2010](https://www.emerald.com/insight/content/doi/10.1108/OHI-01-2010-B0006/full/html); image-processing method in [Hussein 2020, SASBE](https://doi.org/10.1108/SASBE-05-2019-0069); [AffectCity, arXiv 2604.18768](https://arxiv.org/abs/2604.18768): perceived complexity is the main affect predictor, transparency inverted-U with valence | Frame | Edge density and grey-level entropy on building pixels of a street-level frame. Report as "mid-range", never "more is better". Thresholds **unverified**: calibrate on today's Seattle frames |
| 14 Patterns of Biophilic Design | Three groups: Nature in the Space (1-7), Natural Analogues (8-10), Nature of the Space (11-14). The 2024 edition adds a 15th, Awe (**unverified**, search summary only) | [Terrapin Bright Green, Browning, Ryan & Clancy 2014](https://www.terrapinbrightgreen.com/reports/14-patterns/); [PDF mirror](https://blogs.ubc.ca/2017wufor200/files/2017/01/14-Patterns-of-Biophilic-Design-Browning-et-al-2014.pdf) | Declared + Frame | Checklist count per building type. Patterns 1 (visual connection), 5 (water), 9 (material), 11 (prospect, e.g. roof deck) are visible in frames. Patterns 2, 3, 4 are not renderable: declare them |
| Green View Index | Green pixel share of street views | Rubric L5; [Treepedia](https://github.com/mittrees/Treepedia_Public) | Frame | Segment frames. Green roofs only count in aerial frames, so also report green roof area share from the twin |
| Material preference (wood) | Wood share on façades changed responses. The effect of the material it was paired with (plaster, concrete, stone) was not significant. Authors point to up to ~50% wood coverage as a balance | [Kang et al., UCL / MDPI](https://discovery-pp.ucl.ac.uk/id/eprint/10073226/7/Kang_Evaluation%20of%20Wood%20Coverage%20on%20Building%20Facades%20Towards%20Sustainability_VoR.pdf). City-lovers in Norway preferred concrete and steel: [FAO AGRIS record](https://agris.fao.org/search/en/records/65df806d4c5aef494fe3117d) | Declared | Share of façade area in timber, per type. No head-to-head "wood beats concrete" study found. Do not claim one |
| Colour | Most studies favour low-to-medium chroma and fairly bright façades. In one eye-tracking study, lightness mattered more than hue | [Humanities & Soc. Sci. Comm. 2023](https://www.nature.com/articles/s41599-023-02372-9.pdf); [Applied Sciences 2024 (DOAJ)](https://doaj.org/article/e4dab0cf159942fcbef96b919fb1755d); [Buildings 2024](https://mdpi.com/2075-5309/14/6/1758) | Frame + Declared | Median chroma (CIELCh C*) of building pixels per frame. Target: low-to-medium. Culture-specific; single-country studies |
| Active frontage | Ground-floor transparency was the strongest variable for pedestrian activity in an NYC study. Gehl-type grading counts doors and windows per 100 m. The reported top grade is "more than 25 per 100 m" (**unverified**, via search summary of the Urban Design Compendium) | [Seattle OPCD, City Life at Street Level (Gehl method)](https://www.seattle.gov/documents/Departments/OPCD/OngoingInitiatives/OPCDCityLifeAtStreetLevel.pdf); [Urban Design Compendium](https://people.utm.my/lylai/wp-content/uploads/sites/630/2017/05/Urban-Design-Compendium-1.90.pdf); [Urban Des. Int. 2013](https://doi.org/10.1057/udi.2013.16) | Twin (partly) + Declared | Twin: share of street-facing footprint edge on non-residential or mixed land use. Declared: glazed share of ground floor, doors per 100 m. Ties to rubric L1 "transparency" (Ewing & Handy) |
| Landmark salience ("iconicity") | Raubal & Winter 2002 score a building's salience from façade area, shape, colour and visibility, plus structural position. Winter 2003 adds advance visibility | [Overview, Spiers & Demet 2020 (UCL)](https://discovery.ucl.ac.uk/id/eprint/10129336/1/Spiers_Demet_2020.pdf); [arXiv 1907.05289](https://arxiv.org/pdf/1907.05289) | Twin + Frame | Height contrast vs neighbours within 200 m (z-score). Footprint shape deviation from its rectangle. Viewshed: share of tour frames where it is visible (rubric L2 legibility). No "iconicity" metric as such exists in the literature we found |
| Salingaros architectural harmony H | Five components (reflectional, translational/rotational, scaling symmetry, geometric connections, colour harmony), each rated 0, 1 or 2, summed to a percentage. Life L = T × H | Salingaros, *A Theory of Architecture*; [ArchDaily ch. 9A](https://www.archdaily.com/611788/unified-architectural-theory-chapter-9a); [Biophilic index PDF](https://patterns.architexturez.net/system/files/BiophilicIndex.pdf) | Declared (panel) | Rated by a panel, like CAT (rubric A). Validation is mostly the author's own: **weak evidence**. Use for design choice, not as proof |

**Plain summary.** From twin data we can compute height variety, roofline breaks, height contrast (salience), green roof share and frontage land-use share. From frames we can compute fractal D, edge density and entropy, chroma, GVI and landmark visibility. Materials, biophilic patterns, doors per 100 m and Salingaros H are declared or panel-rated.

## 2. Rendering futuristic buildings credibly

### 2.1 Which layer for what

| Need | Tool | Notes | Cost |
|---|---|---|---|
| The 300k base city | Keep MapLibre `fill-extrusion` from PMTiles | `fill-extrusion-color` is data-driven; `fill-extrusion-opacity` is data-driven in GL JS since 6.20 ([style spec](https://maplibre.org/maplibre-style-spec/layers/)). Twin runs 6.21 | Measured fine |
| Stepped / terraced towers | Several `fill-extrusion` layers or several deck.gl `PolygonLayer`s, one per tier, using `fill-extrusion-base` (MapLibre) or a base offset. Each tier footprint is the footprint shrunk by an inset (negative buffer, e.g. turf `buffer`) | `fill-extrusion-base` must be ≤ height ([spec](https://maplibre.org/maplibre-style-spec/layers/)). deck.gl `PolygonLayer` takes 3D rings, so a tier can be a polygon at z = base with `getElevation` = tier height (**check** z-offset behaviour on extruded polygons before relying on it) | 3 to 4 tiers × new buildings only. Fine |
| Rooftop green | A thin slab: base = roof height, top = roof + 0.5 to 1 m, green colour. For terraces, one slab per tier on the strip the next tier leaves free | Reads well from aerial shots. Gives a computable green-roof area | Cheap |
| Roof shapes | MapLibre spec lists `fill-extrusion-roof-color` and `fill-extrusion-roof-height`, but the support table shows **not implemented** in GL JS (issue #9203). Don't plan on them | [spec](https://maplibre.org/maplibre-style-spec/layers/) | n/a |
| Roof texture (solar, garden) | `fill-extrusion-pattern`: sprite projected from above onto roofs only; disables colour. Power-of-two images | Walls get no texture. Use it for solar roofs, not façades | Cheap |
| Hero buildings (5 to 30) | deck.gl `ScenegraphLayer` with glTF; `_lighting: 'pbr'` uses the glTF PBR materials; `_animations` plays glTF animations (wind turbines, flood gates) | [ScenegraphLayer docs](https://deck.gl/docs/api-reference/mesh-layers/scenegraph-layer). Models: Blender, or downloaded CC0 glTF (download needs user OK) | Fine at tens of instances. Instance limits not documented |
| Procedural meshes (one geometry, many copies) | `SimpleMeshLayer` with a mesh from loaders.gl (OBJ/PLY/glTF) or a generated mesh | E.g. one stilt-house or pod module repeated over a floating district | Instanced; cheap |
| Pylons, kiosks, trees | `ColumnLayer` (cylinder/hexagon columns with `extruded`, `getElevation`) | Trees as green columns with a darker trunk column is a cheap read | Cheap |

### 2.2 Light, sun and night

- deck.gl `LightingEffect` combines ambient, point and directional lights for layers with a `material` ([LightingEffect](https://deck.gl/docs/api-reference/core/lighting-effect), [Using Effects](https://deck.gl/docs/developer-guide/using-effects)). The film look already uses one.
- Sun position: `_SunLight` (experimental) takes a `timestamp` and sets direction from date and place ([SunLight](https://deck.gl/docs/api-reference/core/sun-light)). Use a real Seattle date and time, e.g. golden hour in late summer, and state it on screen. That makes shadows a fact, not a mood.
- Shadows: `_shadow: true` on `DirectionalLight` or `SunLight` makes layer geometry cast shadows on each other. A layer opts out with `shadowEnabled: false`. Experimental; docs give no limits ([Using Effects](https://deck.gl/docs/developer-guide/using-effects)). Shadows will not fall from or onto MapLibre `fill-extrusion` buildings (**inferred**, not tested): for a shadow shot, draw that district as deck.gl GeoJSON.
- Post-processing: `PostProcessEffect` with luma.gl shader passes ([Using Effects](https://deck.gl/docs/developer-guide/using-effects)). Whether luma.gl ships a bloom pass is **unverified**. Fallbacks for night glow:
  - Darken the base map and ambient light, keep `material.ambient` high on lit types.
  - Colour new buildings warm (window light) by type, and raise `fill-extrusion-vertical-gradient` contrast.
  - A transparent, slightly larger second extrusion in additive blend as a halo (**test** cost and look).
  - Street-light points as a `ScatterplotLayer` with soft radius.
- Material per type: deck.gl `material` per layer (ambient, diffuse, shininess, specularColor). So one layer per building type: timber (low shininess, warm), glass civic (high shininess, cool specular), green terraces (matte). MapLibre has no per-layer material, only colour and the global `light`.

### 2.3 Performance budget for ~300k buildings

- deck.gl guide: basic layers stay at 60 fps up to about 1M items on 2015 MacBooks; 10M drops to 10-20 fps; picking caps at 16M items per layer; "close to 100" layers is the tested complex case ([Performance](https://deck.gl/docs/developer-guide/performance)).
- Our measure: 300k buildings at under 8 ms median per frame. Budget left for flair: about 8 ms to stay under 16.7 ms (60 fps) on the M5 Pro. A weaker projector laptop: **not measured**.
- Rules:
  1. Base city stays on tiles. Only the new-homes cells (#i56) get flair geometry as GeoJSON or binary attributes.
  2. Per type, one layer, not one layer per building. Aim for under 30 extra layers.
  3. Use `updateTriggers` on the one accessor that changes (e.g. before/after), not a new `data` array ([Performance](https://deck.gl/docs/developer-guide/performance)).
  4. glTF hero models: keep triangle counts low and textures small (targets **unverified**; measure with `window.explorer.measure(60)`).
  5. Shadows and post-effects only in the film path (`?film`), not in the live explorer.
  6. Rerun `window.explorer.measure(60)` on the three standard views after each new layer. Log numbers in twin/README.md.

## 3. Building flair scorecard (proposal)

Each new building type gets one card. Each item has a today value (same cells or district in today's Seattle twin) and a plan value. Report the change, not a grade. Heights: compute "today" only on buildings with `height_m` (67% of Seattle), and say so.

| # | Item | Today vs plan | Source | How to compute | Kind |
|---|---|---|---|---|---|
| S1 | **Height variety** | CV of heights and Shannon entropy over 5 height bands, per 100 m cell and per district | Heath et al. 2000 (silhouette complexity) | `height_m` of footprints in the cell. Plan: tier heights of new types | Twin |
| S2 | **Roofline and skyline** | Roofline breaks per 100 m of street front; skyline fractal D from 3 fixed tour viewpoints | Rubric L6; Heath et al. 2000 | Breaks: height jumps > 3 m (our choice) between adjacent street-facing footprints. D: box-count on the silhouette mask of a frame. Target band D ≈ 1.3-1.5 is a design target (rubric caveat) | Twin + Frame |
| S3 | **Façade complexity in the mid band** | Edge density and grey entropy of building pixels at street level | Berlyne inverted U; Akalin 2010; Hussein 2020 | Same camera, today vs plan frames. Pass = inside the range of the 25-75th percentile of Seattle's most-liked streets (calibrate with rubric L3 scores) **our choice** | Frame |
| S4 | **Green on and around the building** | Green roof area share; GVI at street level | Terrapin pattern 1; rubric L5 | Roof slab area / footprint area from the twin. GVI from segmented frames | Twin + Frame |
| S5 | **Biophilic patterns** | Count of the 14 Terrapin patterns present; list which are visible in the film | Terrapin 2014 | Checklist on the card. Visible ones must show in a frame. Others are declared | Declared |
| S6 | **Materials and colour** | Timber share of façade; median chroma of the building in frame | Kang et al. (wood coverage, ~≤50%); colour studies (low-mid chroma) | Declared share; C* from CIELCh on building pixels | Declared + Frame |
| S7 | **Active frontage** | Share of street-facing edge with active use; doors and windows per 100 m | Gehl method (Seattle OPCD); NYC transparency finding; rubric L1 | Edge share from land use in the twin. Doors per 100 m declared per type | Twin + Declared |
| S8 | **Landmark salience** (hero types only) | Height z-score vs 200 m neighbourhood; share of tour frames where visible | Raubal & Winter 2002; rubric L2 | Twin heights; frame visibility from the tour path | Twin + Frame |

Example types the card would cover: terraced timber housing on safe ground; floodable civic hub with rooftop refuge; stilted or floating homes in the Duwamish valley; mixed-use block with an active base.

**Feeds the rubric.** S1, S2, S3, S4, S7 feed B (looks, L1/L5/L6). S8 feeds B L2 and C T1 (Lynch landmarks). S5 and S6 feed D as declared benefits. All items join the Flair index as normalised changes against today.

**Receipts.** Every twin and frame number goes into the call log with the script, input frames and step, as the brief requires. Declared values are labelled "design input" on screen. A made-up number zeroes Flair.

## 4. Risks and open points

- Frame measures on renders are weak evidence: the twin's flat colours will score lower complexity than real streets. Compare render to render, never render to photo.
- 33% of Seattle footprints lack height. Variety and skyline numbers for "today" are biased where heights are missing.
- deck.gl shadows and `_SunLight` are experimental. Test on the film path first.
- MapLibre roof properties are in the spec but not implemented. Don't build on them.
- Salingaros H and the biophilic count are panel or checklist values. Use them to pick designs, not as proof.
- Not found: a validated single "iconicity" score, and a direct wood-vs-concrete façade preference study.
