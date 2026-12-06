# Bright new-Seattle flyover — parked for Florian

Felix handed the film to Florian on 6 December, about 04:35 PT; only the forecast scene remains with Felix. This folder is the reusable bright NEW-city shot after the typed prompt/reveal. No title, statistics, shared edit or full-film assembly belongs here. No new render job was started after the handoff

The current-plan scene is prepared and packed, with **no current-plan final MP4 claimed**. The three tracked JPEGs below are **older-plan look/camera references**, not #i134 geometry or approved final footage. They preserve native 1920×1080 pixels from actual 64-sample H100 renders and can guide a Higgsfield camera/style treatment. For a geometry-faithful new start frame, render the prepared current-plan blend first

## Position in the revised cut

Felix's 03:50 storyline puts the sequence in this order:

Gloomy Today + “Seattle, Washington” → typed “improve seattle, make no mistakes” → bright NEW Seattle (this shot) → forecast warning → Rain Grove children → approaching storm → train/shelter → flood → landslide → aftermath → simultaneous hazards/end card

The old-to-new reveal belongs at the beginning, after the typed prompt. This clean bright-city shot follows it, before the forecast warning. The earlier memo assigned both title and flyover here; the later direct scope split moved gloomy Today/title to `gloomy-old-seattle`, so this folder retains only the bright new-city flyover

The existing three-second camera already supports the faster edit and can supply a two-to-three-second span. **Nothing is assembled until Felix says so.** Florian's handoff remains in force; this storyline clarification starts no new render or assembly

## Quality floor for anything shown to Felix

Use **native 1920×1080, no upscaling, at least 64 samples**, with denoising only after that sampling and sharp textures checked at native pixel size. The current renderer and packager reject lower native dimensions or sample counts; the packager changes cadence without scaling the picture. An encoded 1080p file does not turn a low-resolution render into full-quality footage

If a full-quality moving shot takes too long, deliver **three full-quality stills of that shot first**: start, midpoint and end, using the same native 1080p/64+ sample floor. Explicitly report them as stills. For this three-second/24 fps camera those are frames 1, 36 and 72. Do not substitute a soft low-sample movie or report a scout as a delivered clip

Low-quality material is named **scout**. This scene's legacy 640×360/four-sample upscaled review file is now `runs/film/v4-scenes/title-flyover/scout-skyline.mp4`; companion contact/receipt files have the same prefix. The incomplete native-1080/eight-sample frames are `scout-native1080-eight-sample-frames/`. Local `scout-renames.json` maps the old names and verifies unchanged file hashes; original receipt contents and logs retain their original paths for provenance. The historical 64-sample study and current-plan packed scene remain untouched. This naming/documentation update starts no render and does not lift Florian's handoff hold

## Tracked handoff

| File | Use |
|---|---|
| [handoff.json](handoff.json) | Exact current model/plan/input hashes, camera, look settings, terrain credit and reusable local artifact paths |
| [reference-stills/historical-plan1788-start.jpg](reference-stills/historical-plan1788-start.jpg) | Start-frame camera/style reference, historical producer 1788abd9 |
| [reference-stills/historical-plan1788-mid.jpg](reference-stills/historical-plan1788-mid.jpg) | Midpoint camera/style reference, historical producer 1788abd9 |
| [reference-stills/historical-plan1788-end.jpg](reference-stills/historical-plan1788-end.jpg) | End camera/style reference, historical producer 1788abd9 |
| [reference-stills/provenance.json](reference-stills/provenance.json) | Original PNG hashes, JPEG hashes, dimensions, samples and explicit historical status |
| [verify_source.py](verify_source.py) | Validate complete GLB/producer/model ID, all embedded inputs and current exporter-source equality without another export |
| [render_scene.py](render_scene.py) | Stage the shared look and real terrain; animate the camera; save a packed Blender scene |
| [render_packed.py](render_packed.py) | Serial local quality stills/frames from the packed blend, two CPU threads, no cloud calls |
| [package_clips.py](package_clips.py) | Check native quality and farm frame hashes, encode 1080p60, fully decode and extract the actual-video contact sheet |

## Current-plan model and prepared scene

The sole refreshed export includes #i134. Houses, trees, materials and terrain are original shared-model geometry. The producer commit is retained rather than replaced with a scene-script commit

| Property | Pinned value |
|---|---|
| Producer model commit | `0f29bc5ef65ac5963fcf021b7543e0bd56d770ba` |
| City SHA-256 | `8e1261eb3d42555942fb2d235df414ff1e0ce705e8cf924f020e82a16947505c` |
| Model ID | `143201c2bd3d4142e02b459c3515f5e386350f65fb3e63a61281df12dad927ee` |
| Plan ID | `72d209a458f6fc3ad3e1ecbe7059af397e79f5aec3129a390266af516b3844af` |
| Local shared city | `/Users/felix/Code/momentum-resilient-city/runs/film/v4-scenes/prompt-reveal/shared-current-plan-0f29bc5e/seattle-2080.glb` |
| Producer receipt | `model-source.json` beside that shared city; Today delta, Ring City and plan JSON are alongside it |
| Prepared current-plan blend | `/Users/felix/Code/momentum-resilient-city/runs/film/v4-scenes/title-flyover/quality-plan134/bright-city.blend` |
| Packed-scene receipt | `bright-city.json` beside that blend |
| Shared look code | [film/modal_render/look.py](../../modal_render/look.py) |
| Farm instructions | [film/modal_render/README.md](../../modal_render/README.md) |
| Regional DEM | `/Users/felix/Code/momentum-resilient-city/runs/film/v4-scenes/modal-proof/terrain/seattle-horizon.npz` |

These large binaries are local ignored assets, **not included in the Git checkout**. On another machine, transfer the pinned shared export/DEM/packed blend from Felix, or recreate the city with the canonical exporter from the same producer revision in a fresh output directory. Re-run source verification before calling a different export current. Do not overwrite the old `title-flyover/model/` snapshot: other sessions still use it as historical reference

## Camera and look

| Camera property | Value |
|---|---|
| Eye start → end | `[-1180,-1050,70]` → `[-1000,-900,185]` |
| Look start → end | `[380,850,205]` → `[440,900,215]` |
| Lens / duration / native cadence | 36 mm / 3 seconds / 24 fps, 72 native frames |
| Delivery | 1920×1080 / 60 fps from the existing v3 EDL; cadence conversion repeats frames |
| Heading / far clip | Approximately 39.4° clockwise from UTM north, NE toward Cascades / 400 km |
| Coordinates | Local east/north/up metres; UTM origin `[549454.2532220489,5272894.036786707]`, EPSG:32610 |

The camera rises over Elliott Bay toward the planted Cascade towers, Great Wheel and waterfront. Actual linear subframe camera keys extend beyond the shutter endpoints for real motion blur. The full city stays imported so urban ground fills the regional DEM's central exclusion; a small crop would leave an incorrect empty-water gap behind the skyline. An optional `morning` camera approaches Rain Grove, but this handoff's shot is `skyline`

The shared `look.apply(mode='proposed')` supplies reflective dielectric water with waves/absorption, soft sun, distance haze, AgX contrast/saturation, Blackman-Harris 1.5 px filtering, 64+ full samples, denoising and shutter blur. Optical water depth and weather are authored visual settings, not bathymetry or hazard physics. No invented count or safety claim is shown

Real distant mountains remain at fixed geographic positions: Cascades to the east/NE, Olympics west, Rainier SE. None is moved behind the camera for decoration. Attribution: USGS 3DEP/GMTED2010/SRTM and NOAA ETOPO1 via Mapzen/AWS terrain tiles, as recorded in the DEM sidecar. The model and DEM origins are checked before staging. No new per-scene download or paid asset is needed

## Reproduce when Florian resumes

Set `OUT` to a fresh output folder, `MODEL` to the pinned current city and `PRODUCER` to its matching producer receipt. Preparing a blend does not start a cloud job

```bash
uv run python film/scenes/title-flyover/verify_source.py \
  --model "$MODEL" --producer-receipt "$PRODUCER" --out "$OUT/model-source.json"

uv run --no-project --python 3.11 --with 'bpy==4.5.17' python film/scenes/title-flyover/render_scene.py \
  --source "$MODEL" --provenance "$OUT/model-source.json" \
  --terrain /absolute/terrain/seattle-horizon.npz \
  --out "$OUT/local" --samples 64 --fps 24 --seconds 3 \
  --save-blend "$OUT/bright-city.blend" --prepare-only

# One native-quality local reference frame
uv run --no-project --python 3.11 --with 'bpy==4.5.17' python film/scenes/title-flyover/render_packed.py \
  --blend "$OUT/bright-city.blend" --out "$OUT/proof" --start 1 --end 1
```

The packed blend embeds geometry and images and needs no scene scripts on the worker. For Modal, follow the shared farm README with an explicit per-job bound and the film's coordinated allocation; no new job was launched by this handoff. After a complete local render, package with `--frames "$OUT/local"`. For a farm download, use `--frames /absolute/farm-download --blend-info "$OUT/bright-city.json"`; the packager checks native dimensions/samples, model commit, every frame ID and downloaded SHA-256 before encoding

The completed historical motion study remains at `runs/film/v4-scenes/title-flyover/quality-v2/historical-look/skyline.mp4`, with actual-video contact/receipt and a historical-status JSON. It is useful for camera/look, not as final #i134 footage. The prior 6f700dcd/eight-sample scouts are also superseded. No Higgsfield generation or account action was performed here

## Validation at handoff

`make check -o twin-data` completed with 723 Python tests / three skips, 151 browser tests / zero failures, 4,636 used receipt values / zero errors, and the production build. Analytical tables were refreshed and the shared current city files cloned into the isolated cache; no additional city export or render ran. Film Ruff, Python compilation and three rejection checks also completed: an old model, a 960 px render and an eight-sample render were rejected

The current-plan source passed all 21 embedded input hashes, producer/model/plan checks and exporter-source equality, then imported and packed successfully. Its pixels were not rendered after the handoff. The historical 64-sample study has 72 native frames, a three-second/180-frame 1080p60 MP4, zero full-decode errors and inspected contact/reference stills. Both owned Modal apps are stopped with zero tasks; no new render is queued
