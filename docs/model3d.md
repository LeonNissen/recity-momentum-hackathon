# The 3D model of Seattle and its rendered shots (#i62)

An editable Blender scene of the whole city, built by script from the toolkit exports, and Cycles renders of it on Modal GPUs. Code: `tools/model3d/`. Everything it writes is under `runs/model3d/` (git-ignored: the model file is 415 MB).

Felix, 5 December about 19:00 PT: "I would like a model that can be processed further ... photorealistic render ... cinematic shots ... GTA 6-like realistic scenes. We want to tell a story with cinematic shots."

State, 5 December 21:30 PT: the model of today's city and of the redesign builds and renders; one 5-second dusk shot is rendered, the redesign is checked in two stills. Open: the flood shot, the three-shot story, glTF export, closer-to-photo facades. See "Open" at the end.

## Build it

```bash
make model3d            # prep + scene: runs/model3d/seattle/seattle.blend, about 30 s
make model3d-imagery    # once, needs internet: aerial photo, then run make model3d again
make model3d-still SHOT=downtown_dusk          # one frame on this machine's GPU
modal run tools/model3d/modal_app.py --upload  # inputs to the Modal volume, after every prep
modal run tools/model3d/modal_app.py --shot downtown_dusk --frames 120 --containers 6 --gpu L40S
```

| Step | File | What it does |
|---|---|---|
| 1 | `prep.py` | Reads the exports in `data/toolkit/`, projects to metres (UTM 10N, origin at the grid centre 47.6076 N, 122.3420 W), writes arrays and `meta.json` with every count and rule. 17 s |
| 2 | `fetch_imagery.py` | Optional. Aerial photo for ground and roofs, and its near-infrared band for the shoreline. 7 min |
| 3 | `scene.py` | Builds the Blender scene from the arrays. 8 s. Runs in `bpy` 4.5 (`uv run --no-project --python 3.11 --with "bpy==4.5.*"`), no Blender install needed |
| 4 | `render.py`, `shots.py` | Looks (time of day), camera shots, one frame with Cycles |
| 5 | `modal_app.py` | The same render on Modal GPUs, frames in parallel, encoded to mp4 |

Open `seattle.blend` in Blender 4.5 to edit. Collections: `Terrain` (ground, water, surroundings), `Buildings` (one object per 2 km tile; each building is a loose part: in edit mode hover and press L, then delete, move or scale), `Roads`, `Trees` (points; the four tree models are in `TreeModels`), `Hazard` (flood surface, hidden). Face attributes on buildings: `bheight` in metres, `measured` (1 = height from the data, 0 = assumed).

## What is in the model, and where it comes from

Counts from `meta.json` and `seattle.stats.json` of the build of 5 December.

| Part | Count | Source | Assumed or invented |
|---|---|---|---|
| Buildings | 300,606 footprint rings from 300,581 features | `export_features` buildings, four parts, `data/toolkit/20261206T0248*` (#i58) | Heights, see below. Flat roofs. Facades are an invented procedural look |
| Building heights | 201,987 measured (67.2%), 367 from a floor count, 98,252 assumed | `height_m` of the export (`height_source` overture) | Floor count × 3.2 m. Assumed: the median measured height of the same footprint-size class: 4.4 m under 60 m², 6.0 m to 300 m², 7.3 m to 1,000 m², 10.1 m above. 93,403 of the assumed are under 60 m² (sheds, garages) |
| Terrain | 1,132 × 1,052 cells of 25 m | Toolkit elevation: 20 m city grid (#i74), 100 m grid outside it | The 20 m grid is a surface model; a 100 m opening filter takes roofs and canopy off. The bed under water is invented |
| Surroundings | 836 × 724 cells of 200 m, to Mount Rainier (4,380 m) | Toolkit wide grid (#i74) | Colour from the land-cover shares |
| Water | Shoreline | Toolkit water share at 100 m; the edge moved to the aerial photo's near-infrared band (3 m) | Lake levels use the low end of shore heights. Only the water and its one-sample bank share that level. Farther inland the water surface stays below ground so it cannot lift valleys or roads. |
| Roads | 130,568 lines, 876,598 quads; rail 911 lines | `export_features` roads and railways | Widths per class (2 to 13 m), decks 4 m over water |
| Trees | 670,717 | Count from the tree-cover share per 100 m cell (one per 90 m² of cover), height from the tree-height band | Single positions, species and shapes are invented; none on buildings, roads or water |
| Ground and roof colour | 0.75 m per pixel around downtown (8 km), 3 m elsewhere | USDA NAIP aerial photos, flights of 2023, public domain, read from the Microsoft Planetary Computer catalogue (no account) | A photo used as a look. Not toolkit data; no number is read from it |
| Flood surface | 88,879 cells | Toolkit band `flood_river_rp100`: ground plus depth | Colour of the water. For the shot `story_wave` the surface moves through the 61 frames of the flood wave of #i111 (`prep.py` writes `flood_wave.npz`, each vertex carries its depth per frame): our own model of the arrival, timing assumed |

## The redesign in the model

`prep.py --style compact_sponge` (the default) reads `data/styles/seattle-compact_sponge.geojson` (#i66) and writes `redesign.npz`. The style is one of several; which one the demo shows is Felix's decision.

| Part | Count | From the plan | Ours, invented |
|---|---|---|---|
| New-homes cells | 2,523, for 291,120 residents | Cell, `height_m`, residents | One courtyard block of bars per cell, bars up to two storeys lower, facade and roof look |
| Park cells | 9,094 | Cell | 28 trees per cell; with wetland 259,369 trees added |
| Wetland cells | 1,399 | Cell | 6 trees per cell, ground tint |
| Buildings removed | 122,126 of 300,606 (41%) | The plan changes the use of the cell | Rule: every building whose centre is in a plan cell goes. This is our reading, the plan itself names cells, not buildings |

In the scene: today's buildings in plan cells are in `Buildings_removed_by_plan`, the new ones in `Redesign` (`Proposed_*` blocks, `Proposed_trees`). `render.py --scenario today|flood|redesign` switches them; the ground gets a tint per plan use. Numbers are of the build of the plan on `main` at 6430d4d3 (13,016 plan cells, five zones barred, margin on; cells in the eight historic districts are not plan cells, so their buildings stay). Stills to compare: `make model3d-still SHOT=plan_east` renders the redesign, `make model3d-still SHOT=plan_east ARGS="--scenario today"` the same camera today. Redesign frames carry "New blocks, parks: proposed" in the caption.

Whole scene: 7.8 million faces, 13.2 million vertices (build of 6 December, with surroundings and hip roofs).

Every frame carries a caption line saying what is data and what is invented; redesign shots add "proposed". This follows what PangeAI's agent said it trusts ([research/geoffrey-interview.md](research/geoffrey-interview.md), "Flair"): footprints from a named source, assumed heights by a documented rule, never presented as measured.

## The look

Reference: the hero video on pangeai.com, which Felix named ("shots like on this website"). Captures are kept locally only (`runs/`, git-ignored), they are PangeAI's work. What makes that look, in our words: an aerial camera 150 to 500 m up, tilted 25 to 35 degrees down, wide lens, slow push-in of about 4 seconds; blue hour with an orange band at the horizon; dark teal city with warm lit windows; one bright accent drawn on real geometry (light trails on the motorways, outlines on the tallest towers); haze with distance; no text in the picture.

`shots.py` has seven looks (`bluehour`, `golden`, `sunset`, `morning`, `stormfront`, `day`, `storm`) and sixteen shots. In `bluehour` the lit windows, the light trails on major roads and the outlines on towers over 120 m are invented decoration.

## The film: shots by direction (#i103)

Felix on the first four shots: "sieht etwas scheiße aus". The model is boxes; what works is to stay where boxes read as a city. Rules the `film_*` shots follow:

- Camera 800 to 950 m up and 4 to 7 km away, lens 45 to 75 mm, a slow drift of 6 seconds. No shot below 400 m: trees and houses fall apart there
- Look `sunset`: sun 3.5 degrees up, thick warm haze that swallows the far shore and the surroundings mesh within 12 km, first lit windows, light trails. The physical sky turns mustard at that sun height, so the camera sees a painted gradient (`backdrop`) while the physical sky still lights the scene
- Towers over 22 to 45 m are curtain glass that mirrors the sky, a tint per tower, each pane slightly off plane
- Haze now reaches everything that is not sky (depth pass), before it stopped at the mist range and left far land bare
- The proposal is shown on one camera move rendered twice, today and redesign, blended in the middle of the clip

`film.py` joins the clips of one run folder with 0.8 s cross-fades and puts a title, one line of numbers read from `meta.json` and a standing note ("Facades, trees and light are invented; new blocks and parks are a proposal") on them:

```bash
modal run tools/model3d/modal_app.py --shot film_today --frames 144 --containers 6 --gpu L40S --run-id film-v1
modal run tools/model3d/modal_app.py --shot film_flood --frames 144 --containers 6 --gpu L40S --run-id film-v1
modal run tools/model3d/modal_app.py --shot film_plan  --frames 144 --containers 6 --gpu L40S --run-id film-v1
modal run tools/model3d/modal_app.py --shot film_plan  --frames 144 --containers 6 --gpu L40S --run-id film-v1-before --scenario today
# move film-v1-before/film_plan.mp4 to film-v1/before/film_plan.mp4, then
uv run python tools/model3d/film.py --run runs/model3d/seattle/modal/film-v1
```

The organisers want the video to be a recording of the twin, so this film is mood around twin footage, not the hand-in itself.

### Closer to a photo with our own material (6 December)

Felix chose our own graphics over Google's mesh ("dass wir selbst gute Grafiken machen und das photorealistisch machen") and asked for shaders and two detail levels: a low-poly city for the browser, a high-detail one for the final render. The split: the browser shows Codex's GLB (`make future-export`, `twin/future.html`); the film is this Blender scene, where detail is added at build and render time on the same footprints and plan cells. Added in this pass:

- **Hip roofs for houses** (invented). A building under 10 m with a footprint of 30 to 450 m² gets a roof whose corners run up to a ridge along the long axis; pitch 0.29, rise at most 3.5 m and at most 45% of the height. The ridge sits at the data's height, so the eaves are lower than the data says. Everything else keeps a flat roof
- **Trees**: broadleaf crowns are 5 to 7 overlapping lobes in place of one lumpy ball; foliage is darker and less saturated (a saturated green turned mustard in low sun)
- **Lens and sensor in `film.py`**: a vignette and film grain under the titles, added by ffmpeg, no re-render
- **Looks `morning` and `stormfront`**, and a water surface that can rise during a clip (`water_rise_m` on a shot), for the storyline in [film-storyline.md](film-storyline.md)

Open sources that could carry it further (a textured mesh, oblique photos, finer aerial photos, LiDAR) were searched: only the CC0 LiDAR of 2021 is usable, for true roof shapes. See [research/seattle-open-3d-sources.md](research/seattle-open-3d-sources.md).

## Renders so far

| What | Where | Numbers |
|---|---|---|
| Dusk push-in over downtown, 5 s, 1920 × 1080, 24 fps, 160 samples | `runs/model3d/seattle/modal/dusk-v1/downtown_dusk.mp4` | 6 × NVIDIA L40S, 120 frames, 15.0 to 15.6 s per frame after a first frame of 30 s, scene build 26 s per container, 460.7 s wall from `modal run` to the file |
| The story in three shots, 15 s, 1920 × 1080, 24 fps: today at golden hour (`downtown_golden`), the 1-in-100-year river flood in the Duwamish valley (`flood_valley`), the redesign east of downtown (`plan_east`) | `runs/model3d/seattle/modal/story-v2/story.mp4` (25 MB), joined with ffmpeg from the three shot files in `story-v1/` and `story-v2/` | Each shot 120 frames on 6 × NVIDIA L40S, 10.6 to 12.1 s per frame after a first frame of 17 to 25 s; wall 332 s, 498 s and 434 s per shot in run `story-v1`. The redesign shot was rendered again after #i76 (run `story-v2`, wall 1,025 s, most of it waiting for GPUs) |
| The film of #i103, 16.4 s, 1920 × 1080, 24 fps, titles and cross-fades: `film_today`, `film_flood`, `film_plan` (today blended into the redesign on one camera move) | `runs/model3d/seattle/modal/film-v1/film.mp4` (19 MB) | Four clips of 144 frames on 6 × NVIDIA L40S, 14.0 to 16.8 s per frame after a first frame of about 30 s, wall 552 to 656 s per clip. Plan cells as on main at 00:30 PT, 6 December (after #i77); to be rendered again when the confirmed plan lands. One run died at its first frame with "System is out of GPU and shared host memory" while Blender reported about 4 GB in use; the retry ran through (cause not found) |
| The storyline cut of #i103 ([film-storyline.md](film-storyline.md)), 18.6 s, 1920 × 1080, 24 fps: morning, sun turning to storm on one camera move, the flood wave of #i111, today's houses on a slope fading to forest | `runs/model3d/seattle/modal/story-v1/story.mp4` (16 MB); clips next to it, `unused/story_rise.mp4` is the fallback water rise | Six clips on 6 × NVIDIA L40S: five of 120 frames, the wave of 144. Plan as on `main` at 6430d4d3. `modal billing report` after them: $33.58 for the app, so $13.44 for these six clips |
| Stills on a Mac (M5 Pro, Metal) | `runs/model3d/seattle/frames/` | 10 to 20 s per frame at 1600 × 900, 64 to 96 samples |

GPU types, the same 1080p frame at 128 samples, before the aerial photo was added (run `bench1`):

| GPU | Seconds per frame | First frame in a container |
|---|---|---|
| L40S | 16.2 | 29 s |
| A10 | 18.9 | 30 s |
| H100 | 18.9 | 497 s |
| A100 | 22.7 | 478 s |
| L4 | 29.0 | 43 s |
| T4 | 33.2 | 46 s |

OptiX ran on all six. The H100 is not faster than the L40S here, and its first frame took 8 minutes (hypothesis, not verified: OptiX kernels compile for a GPU generation the Blender build does not ship them for). A frame is 15 s whatever the card, so part of it is not GPU work (scene sync, denoise, compositor). Use L40S or A10.

Modal cost: `modal billing report` at 20:00 PT showed **$3.59** for the app `momentum-model3d` (benchmark on six GPU types plus the 120-frame shot). At 22:30 PT, after four more 120-frame shots: **$10.37** for the app, $19.59 for the whole workspace that day. At 01:00 PT, 6 December, after the four film clips and the failed run: **$20.14** for the app, $30.42 for the workspace that day. At 23:00 PT, 5 December (the report's day is UTC, all runs fall on 6 December UTC), after the six storyline clips: **$33.58** for the app, $43.87 for the workspace. The report can lag. Rule of thumb from these runs: $1.50 to $2.50 per 5 to 6-second shot.

## What looks real and what does not

- Works: the shape of the city (real footprints and heights give the true skyline), the bay and the mountain silhouette, haze, the dusk light, ground and roofs from the aerial photo in daylight
- Does not yet: facades are a window grid on boxes (blocky up close), no street furniture, cars or people, trees are simple shapes that fall apart below about 300 m, the ground photo is 3 m per pixel outside the centre and smears there, flood water is one flat brown sheet with holes where the toolkit has permanent water, the storm has no rain. From 500 m up it reads as a good aerial model in real light, not as a photo

## Open

- After every change of the plan files: `make model3d`, then `modal run tools/model3d/modal_app.py --upload`, then render the redesign shots again
- The plan empties 40% of today's buildings by our rule; whether the film shows that at full scale is a product call
- glTF: `scene.py --glb <file>` works, 881 MB in 7 s. Trees are missing in it (they are instanced points, only the `.blend` has them)
- Closer to a photo: true roof shapes from the CC0 LiDAR, facade detail, cars and people, rain
- The film's proposed city (courtyard blocks) is not the twin's (Codex's export, `runs/seattle-2080/`); see [film-storyline.md](film-storyline.md)
- The story film has no titles, no sound and hard cuts; the three shots show three different places

## Any city (autocity, #i122)

`tools/model3d/future_any.py --city <key> --style <style>` builds a city of `data/autocity/` into `twin/public/data/<key>/`, shown at `/future.html?city=<key>`. It shares Seattle's terrain, buildings, canopy and restored land (`future_city`, `future_design`) but not Seattle's spatial plan (`future.py`, `future_spatial`, `future_blocks`), which stays Seattle's alone. What differs for another city:

| Part | Seattle | Another city |
|---|---|---|
| Input folders | written by hand in `prep.CITIES` | `prep.city_config`: every finished export of the city's boundary and its split parts, found in `data/calls/` |
| Projection | UTM 10N | the UTM zone of the city's centre |
| 20 m terrain, 200 m surroundings | two strips and one box, logged by hand (#i74) | the calls of `tools/autocity/cli.py context`, made by the fetch agent; used if logged |
| Cells outside the boundary in the city's box | water (Seattle's box is mostly water there) | ground, water share and land cover from the 200 m grid (`fill_outside`) |
| Historic districts | required | used if `data/heritage/<key>-districts.geojson` exists |
| Space Needle, Great Wheel, Ring City, site studies | built | none |
| Camera stops | hand-placed | `future_any.camera_views`, from the plan: densest new district, largest new-homes and restored clusters, whole city |
| New homes | the spatial plan of `future_spatial` | varied districts between the kept streets (`future_districts`), sized by floor area; see below |

### New districts of another city

The plan's footprint (`built_m2`) also counts today's buildings that stay; drawn whole at the plan's height it covered about 57% of an Oakland cell, streets included. For the website cities `tools/model3d/future_districts.py` builds instead:

- **Ground.** A 2 m raster of each cell, turned to its street grid. Not free: road and rail ribbons (about 2–4 m clearance from a road, 8 m from rail), buildings that stay (4 m), 3 m along the cell edge. The local streets of new-homes cells stay in the proposal; those of restored cells go, as in Seattle.
- **Amount.** Floor area = the cell's planned residents × the style's floor area per person (62.4 m² for the US), the floor area `tools/designer.py` stacks on the style's blocks. No piece is taller than the style's `max_floors`.
- **Type.** One per 300 m square, so neighbouring cells read as one neighbourhood: bars, courtyard blocks (south wing two storeys lower), point towers, towers with bars, or rows of town houses where the plan has 4 storeys or fewer. Materials (sandstone, brick, render, timber, concrete) and glazing also per square; solar panels on 60% of roofs.
- **Placement.** Pieces go where they fit nearest a street, 6 m apart, around a park kept on the cell's largest open space when there is ground to spare; trees fill the park and scatter over open ground. A cell that cannot hold its floor area raises every piece to the limit, then fills the rest with blocks joined into street walls.
- **Short cells.** What a cell still cannot hold goes to the nearest new-homes cells within 300 m that have room; what no cell can hold is reported, not drawn. The plan file's `summary.massing` carries the figures. Oakland, compact, 5 December: 11.60 million m² needed, 11.24 million modelled; 12,881 residents' floor area handed to a neighbour (at most 299 m away), 5,758 residents (3.1% of the 185,955 housed) not drawn.

The cell panel of such a city shows the floor area and the storey limit instead of the footprint. Tests: `tools/test_future_districts.py`.

