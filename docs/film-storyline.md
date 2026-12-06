# The storyline of the video, and the Blender shots for it

**Historical shot brief for the 5 December export.** The current own-model film plan is [Seattle — the warning before the storm](film-storyline-seattle.md), with [sourced revised-plan captions](film-storyline-seattle.md#current-plan-captions). The shot availability and model limitations below describe the old render, not today's assets

Felix, 5 December, about 22:45 PT, verbatim:

> die storyline von dem video ist so erst ist sonnenschein, kinder laufen zur schule, alles gut und alles happy, dann sturm zieht auf und ist es kurz davor überzulaufen aber die stadt hält stand, weil an den stellen, an denen es ein landslide gibt keine leute leben und die park areas überfluten.

In English: first sunshine, children walk to school, all is well. Then a storm comes in and the water is close to spilling over. The city holds, because nobody lives where the slopes slide, and the parks take the flood.

The film cut and the 60-second PangeAI-format film are Florian's (`pangeai-video/`). This page lists the shots the Seattle 3D model delivers for the storyline (#i103). How the model and the renders work: [model3d.md](model3d.md).

## Shots

All show the proposed city (plan `compact_sponge`, as on `main` at 6430d4d3). Each is 5 to 6 seconds, 1920 × 1080, 24 fps.

| Beat | Shot in `shots.py` | Camera | What is data | What is invented |
|---|---|---|---|---|
| Sunny morning | `story_morning`, look `morning` | From over Lake Washington at 560 to 620 m, looking west over the new blocks east of downtown to the skyline | Footprints, heights, terrain, plan cells | Light, sky, facades, single trees, the block shapes inside a plan cell |
| The storm comes in | `story_turn`, rendered twice on one camera move (looks `morning` and `stormfront`), blended by `film.py` | 900 to 950 m over the south end of downtown, looking down the Duwamish valley to Mount Rainier | As above | The weather: an overcast sky and grey haze. No rain, no wind on trees |
| The water arrives | `story_wave`, scenario `redesign_flood` | 440 to 520 m, into the Duwamish valley | The final water surface: toolkit band `flood_river_rp100`, the river flood expected once in 100 years | The arrival: the flood wave of #i111 (`data/hazards/seattle/flood_wave.npz`, our own model, timing assumed), 10 hours played in 6 seconds. Every frame carries that label in its caption |
| The water rises (fallback, not in the cut when `story_wave` exists) | `story_rise`, scenario `redesign_flood` | Same camera | As above | The whole surface starts 2.5 m lower and comes up over the clip |
| The city holds | `story_slopes`, rendered twice on one camera move (scenario `today`, then the plan), blended by `film.py` | 410 to 460 m, onto the slopes of West Seattle above the Duwamish | Today's houses on the slope; plan cells with the measure "root forest with terraces" are forest, the buildings in them are gone by our rule (a building whose centre lies in a plan cell goes) | Trees, light |

Titles and the numbers under them come from `film.py --cut story`: residents in new homes and park cells from the model's `meta.json`, residents in the hazard zones today and in the plan from `results/exposure.csv`.

## What the shots do not show, said plainly

- **No children, no people, no cars.** The model has none, and a figure is smaller than a pixel from 500 m. The morning beat is light and place only. People have to come from the twin, from a title, or from a low shot that does not exist yet
- **Current mapped resident exposure is zero.** The adopted 6 December plan has 149,575 → 0 landslide-zone residents and 11,079 → 0 river-zone residents in [`results/exposure.csv`](../results/exposure.csv); its four-ground-zone shelter proxy is also 0. The former 6,052 landslide and 6,703 shelter figures belong to the earlier plan, not another method applied to this plan. Zero in these maps does not establish street-level safety or mean no exposed buildings remain
- **Buildings still stand in the water.** Current [`results/exposure.csv`](../results/exposure.csv) retains 3,279 of 8,357 weighted buildings in the river flood zone. The planning-use ledger does not establish their protection or current industrial function. The historical rise shot shows roofs in brown water, so it cannot illustrate a claim that all floodwater goes into empty parks
- **The flood wave is an illustration.** Its final extent and depth are the toolkit's map; how fast the water arrives is assumed (#i111, [tools/hazards/README.md](../tools/hazards/README.md)). Outside the area the wave file covers, the water of the toolkit's map grows linearly over the clip
- **No landslide comes down.** Felix's idea (5 December, about 22:05 PT): "so eine landslide aber da sind keine leute und keine häuser da sind. (früher waren da welche)". The "früher" half is in: `story_slopes` fades today's houses to forest. A slide itself would be a drawn illustration (we have no slide simulation, `tools/hazards/ground.py` reads zones); not built
- **Two proposed cities exist.** This model draws one courtyard block per new-homes cell. The twin shows Codex's export (`runs/seattle-2080/`, hexagonal towers, wetland channels). Same plan cells, different architecture. Codex's `.blend` renders in Cycles with these cameras and looks unchanged (one test still, 13 s on a Mac); rendering the final plan beats from it would make film and twin one city
- The organisers want the video to be a recording of the twin. These clips are mood around twin footage

## Render

```bash
make model3d
modal run tools/model3d/modal_app.py --upload
modal run tools/model3d/modal_app.py --shot story_morning --frames 120 --containers 6 --gpu L40S --run-id story-v1
modal run tools/model3d/modal_app.py --shot story_turn    --frames 120 --containers 6 --gpu L40S --run-id story-v1
modal run tools/model3d/modal_app.py --shot story_turn    --frames 120 --containers 6 --gpu L40S --run-id story-v1 --look morning
modal run tools/model3d/modal_app.py --shot story_wave    --frames 144 --containers 6 --gpu L40S --run-id story-v1
modal run tools/model3d/modal_app.py --shot story_slopes  --frames 120 --containers 6 --gpu L40S --run-id story-v1
modal run tools/model3d/modal_app.py --shot story_slopes  --frames 120 --containers 6 --gpu L40S --run-id story-v1-before --scenario today
# copy story-v1-before/story_slopes.mp4 to story-v1/before/story_slopes.mp4, then
uv run python tools/model3d/film.py --run runs/model3d/seattle/modal/story-v1 --cut story
```

Clips land in `runs/model3d/seattle/modal/story-v1/` (git-ignored), the joined cut as `story.mp4` there.
