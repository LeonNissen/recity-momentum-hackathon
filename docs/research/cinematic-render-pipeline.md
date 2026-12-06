# Cinematic render pipeline for Seattle: a sketch for #i62

Written 5 December 2026, late evening PT, at Florian's request, as input to the session that claimed #i62 (editable 3D model of Seattle, the redesign in it, photoreal cinematic shots on Modal GPUs). This is a proposal, not a claim on the ticket. Everything marked *estimate* is unmeasured.

## What #i62 has to deliver, and the constraints around it

- An **editable model file** (add, remove, replace buildings), with terrain, buildings, roads, water and trees, built by a script from the Seattle exports
- The **redesign in the model**, from `data/styles/` and `data/design/` (#i59, #i60)
- **Photorealistic, cinematic shots** that tell the story: today's city, the hazard, the redesigned city. Felix: "GTA 6-like realistic scenes", rendered on Modal
- Organisers, 5 December 19:08 ([film-storyboard.md](../film-storyboard.md)): **"The video is a recording of that twin, so add things to the twin, not just the video."** So the photoreal track illustrates what the twin shows; it must not invent features the twin does not have
- Every number on screen has a receipt; invented looks (textures, trees, light) are fine but never passed off as data. Approximate massing is acceptable to PangeAI's agent if labelled as such
- Modal: $250 of credits, active, T4 jobs already run ([modal.md](../modal.md)). The usage limit must not be raised without Felix. Large binaries stay out of git

## Recommended shape: one scene, two renderers

Do not choose between the browser film and the photoreal film. Build **one editable 3D scene** and render it two ways:

| Track | Renderer | For | State |
|---|---|---|---|
| A: browser | The existing twin (`twin/render.mjs`, MapLibre + deck.gl) | The 3-minute live flythrough at judging, and the six data shots of the demoreel minute | Works today, measured 6 to 10 s per second of film, 0 dropped frames ([twin/README.md](../../twin/README.md)) |
| B: offline photoreal | **Blender (Cycles path tracing) on Modal** | The cinematic beats: arrival, the hazard, the redesigned city, before/after | #i62, this sketch |

Blender over Unreal/Unity: it is fully scriptable in Python (the repo's whole toolchain is `uv run python`), renders headless in a plain container (no Epic account, no editor UI), Cycles gives path-traced light, and one script rebuilds the scene whenever the plan changes. The "GTA 6" feel comes from light, atmosphere, water and camera work, not from the engine brand. The same scene also exports **glTF**, which a future twin mode could load.

The two tracks share **one shot-list format**: the twin's shot JSON already has camera keys, tracks and captions (`twin/src/film.js`). Give the Blender renderer the same `from`/`to`/`keys` camera fields, converted to metres and a look-at target, so a shot approved in the browser becomes a photoreal shot without re-framing.

## Stage 1: the scene builder (the editable model)

One script, e.g. `tools/build_blender_scene.py` (or `model3d/`), run locally, writes `seattle.blend` plus `seattle.glb`. All inputs already exist on `main`:

| Element | Source | How |
|---|---|---|
| Terrain | The three grid rings of [seattle-surroundings.md](seattle-surroundings.md) (#i74): city 20 m, near 100 m, wide 200 m with Mount Rainier | Reproject to UTM 10N (EPSG:32610) before meshing (the grids are in degrees; a cell is 0.67 as wide as tall). Three concentric meshes, coarse at the horizon, so Rainier sits in the arrival shot |
| Water | `land_cover:water` / `water_occurrence` bands | One flat plane at 0 m with an animated normal-map shader: Puget Sound, Lake Washington, the Duwamish. No bathymetry exists; say so if depth is ever implied |
| Buildings | 300,581 footprints, 67% with `height_m` (#i58) | Extruded footprints, same height rule as the twin (`height_m`, else floors x 3 m, else 4 m slab; label approximate massing). Instanced meshes and merged geometry per district keep the file workable. Procedural facade material with per-building tint jitter; a few hero towers downtown get more detail |
| Roads, railways | `export_features` (130,568 roads, 911 railways) | Flat ribbons draped on the terrain, dark asphalt with a centre line at most |
| Trees | `tree_height` band + `land_cover` tree cover | Instanced low-poly canopies at the measured heights |
| **The redesign** | `data/styles/seattle-compact_sponge.geojson` (recommended style, [seattle-design.md](seattle-design.md)) | Named collections: `today`, `new_homes`, `emptied_park`, `emptied_wetland`, `emptied_forest`. New-home cells become blocks at the plan's `height_m`/`floors`; emptied cells lose their buildings and gain park trees or wetland water. Toggling collections is the before/after |

Two data gotchas to respect:

- **GLO-30 is a surface model**: the city terrain includes roofs and canopy. Smooth the ground under extruded buildings or take the lowest cells around each footprint, or every building stands on its own little pedestal of itself
- Liquefaction and landslide are 1 km maps: do not render zone edges as if they were surveyed lines; in photoreal shots show hazards as light/colour mood, not as razor-sharp polygons

**Editable** means a human opens `seattle.blend`, moves a building, deletes one, and re-renders. Keep every district a named collection and the builder script deterministic, so hand edits are never overwritten silently: rebuilds write a new file.

## Stage 2: the shots

Use the rationale's own story: `data/design/seattle/compact_sponge.json` already carries **a caption and a camera position per decision** (#i57). A draft beat list:

1. **Arrival**: Rainier to the city over the water, golden hour. Caption: the city, 709,946 residents (receipt `91365d9e4bb2bf67`)
2. **Today**: the landslide/liquefaction story — "Nobody sleeps under a sliding slope" (149,575 and 81,020 residents, receipts `seattle.landslide.residents`, `seattle.liquefaction.residents`)
3. **The hazard**: the Duwamish river flood rising through its three return-period grids (the data-driven reveal the twin already implements as `stages`); no invented wave physics, the label says what is ours
4. **The redesign**: new compact-sponge blocks on safe ground, emptied cells turning into park and wetland — "Where homes stood, now park"
5. **Before/after match cut**: identical camera, `today` collection against the redesign collections

Photorealism levers that cost little: low sun with long shadows, volumetric haze over the Sound, water reflections, slight camera drift and depth of field on the hero shots. Golden-hour Seattle with Rainier on the horizon is the strongest single image this data can make.

## Stage 3: rendering on Modal

- Image: `modal.Image.debian_slim()` with Blender's `bpy` wheel (or the Blender binary) plus numpy/rasterio; the scene file and textures go in a Modal Volume
- One function renders a frame range; `map` over ranges renders shots in parallel. Frames come back as PNG, `ffmpeg` joins them (H.264, yuv420p, `-crf 16`, 60 fps for demoreel)
- **GPU choice:** Felix named H100. H100 renders Cycles fine but is priced for training; an L4/A10/L40S class GPU is usually the cheaper render card. *Recommendation:* measure one 720p test frame on T4 (already proven to run) and on the chosen bigger GPU, then decide on cost per frame, not on the name
- **Budget discipline:** first a 1-second 720p test, then one 5-second 1080p shot, then the rest. *Estimate, unmeasured:* a few GPU-minutes per shot at low samples with denoising; the $250 cap holds easily if tests come first. No payment method, no limit raise without Felix ([credits.md](../credits.md))
- Output lands in `pangeai-video/rec/` as demoreel footage; master files stay out of git

## What stays in the browser track

The 3-minute judged flythrough is live in the twin, worst cases switched on at the end. The photoreal clips serve the one-minute film and the pitch's opening. Every feature a photoreal shot shows must also exist in the twin (organisers, 19:08): the new-home blocks and emptied land are exactly #i56's twin layer, so the two tracks meet there.

## Coordination points for the session holding #i62

1. The scene builder and the twin's #i56 layer read the same `data/styles/` files; agree on that as the contract and neither blocks the other
2. Reuse the twin's shot JSON fields for camera and captions; then story changes happen in one place
3. Show one test frame early (today's downtown from over the water) before any full render — Felix asked to "try things out"
4. Report per #i62: model size and counts, render seconds per frame, GPU type, Modal cost, and an honest "what looks real and what does not"
