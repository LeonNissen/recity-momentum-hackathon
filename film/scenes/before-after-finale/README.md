# Finale and end card

This scene owns only **all hazards at once on the new city**, followed by the results-sourced end card. The exact typed prompt and old-to-new reveal belong to **Codex: film scene prompt-reveal**, at the opening. Nothing here assembles a film or changes a shared edit file

## Parked handoff for Florian — 6 December

Felix handed the film to Florian and keeps only the opening forecast work. No further Modal job or long local render is started by this scene. The already-running historical look proof completed three native1080/64sample frames, was inspected, and its app is stopped. There is **no completed current-plan finale MP4** from this quality rebuild

Small, tracked stills are in [reference-stills/](reference-stills/):

| File | What Florian can reuse |
|---|---|
| [historical-1788-frame-001.jpg](reference-stills/historical-1788-frame-001.jpg) | Pre-event camera/composition reference, native1920x1080 from64sample H100 proof |
| [historical-1788-frame-036.jpg](reference-stills/historical-1788-frame-036.jpg) | Simultaneous map/ignition concept, same old-plan proof |
| [historical-1788-frame-072.jpg](reference-stills/historical-1788-frame-072.jpg) | Later rain/ignition animation reference, same old-plan proof |
| [end-card-data-only.png](reference-stills/end-card-data-only.png) | Deterministic native1080 graphic using current `results/exposure.csv`; keep the numbers outside generative video |
| [provenance.json](reference-stills/provenance.json) | Original PNG and derivative hashes, actual source/model revision, camera, worker/sample contract and exact card rows/revision |

The three city references use **producer1788abd9, before #i134**, and are not approved final-look or current-plan Higgsfield start frames. Raw lossless proofs and the packed historical scene remain in primary `runs/film/v4-scenes/before-after-finale/quality-v4/`. They may guide the composition/effect concept; regenerate current-plan start/end frames before treating them as exact city geometry

**Current-plan shared export** supplied by the master, read-only and outside any worktree:

```text
runs/film/v4-scenes/prompt-reveal/shared-current-plan-0f29bc5e/
  model-source.json
  seattle-2080.glb
  seattle-today-delta.glb
  seattle-ring-city.glb
```

Actual producer commit: `0f29bc5ef65ac5963fcf021b7543e0bd56d770ba`, including `#i134`. City SHA-256: `8e1261eb3d42555942fb2d235df414ff1e0ce705e8cf924f020e82a16947505c`. The adjacent producer receipt retains all file hashes, IDs and embedded input checks. Do not mix this plan with the older `quality-v2/model/` or title-flyover exports, and do not launch a duplicate exporter

**Camera/look notes for the next proof:** the inspected old proof used eye `[-3600,-9300,2200]`, target `[800,-4400,50]`,38mm. It is too dark, excludes the distant mountain horizon, and shows angular risk patches over permanent bay water. The staged `config.json` lowers the eye to `[-3600,-9300,700]`, preserving target/lens and NE heading. `scene.py` adds a soft district-scale fill after the close-shot shared lighting rig; `render.py` now excludes the prepared permanent-water mask from risk overlays. These proposed corrections are **not render-reviewed**; no new job is started to validate them during this handoff

The reusable shared look is now imported from the committed `film/modal_render/look.py`, not another session's worktree. The real DEM and photographed sky remain at `runs/film/v4-scenes/modal-proof/terrain/seattle-horizon.npz` and `runs/film/v4-scenes/modal-proof/input/kloofendal_overcast_puresky_4k.hdr`. Copy those licensed shared assets when moving machines; retain their JSON/credit sidecars. Camera notes, hazard/animation recipe and the scalar end-card template are all tracked beside this README

The retained geographic input cache is `runs/film/v4-scenes/before-after-finale/source-terrain.npz` plus `source-meta.json`, originally prepared by `tools/model3d/prep.py` from toolkit elevation/land-cover/hazard grids. Copy these when moving the staging to another machine; they are ignored assets, not a new city export. All large GLBs, HDRIs, raw proofs and packed blends stay out of git; their paths/hashes are recorded here or in the tracked still provenance

The end card can be regenerated independently, with no Blender/cloud render:

```sh
uv run python film/scenes/before-after-finale/render.py --card-only --out /absolute/card-output
```

This writes a native1920x1080 PNG and the exact fetched-main results receipt. The supplied Helvetica path is macOS-specific; adjust `FONT` for an installed licensed font on a different host. Do not use generative video to recreate the source-backed numerals

## Current look and source contract

Every clip or proof shown to Felix must be native 1920 × 1080 or larger, with no upscaling, at least 64 full Cycles samples and sharp textures. Denoising is only an additional finishing step after those samples. `scene.py` enforces that floor; composition checks completed GPU receipts, every source PNG and the source video dimensions. The finish keeps native source pixels without enlarging them for camera shake. Inspect full-size frames for texture detail and softness before delivery

If a moving shot at this quality takes too long, deliver three current-plan full-quality stills first (frames 1, 36 and 72 in the recipe below), explicitly labelled as stills, and state that the clip is not ready. Low-quality work must be named **scout**, never reported as a clip. Encoded 1920 × 1080 dimensions alone do not prove native rendering quality

The shared `film/modal_render/look.py` adds dielectric reflective water, Blackman-Harris anti-aliasing, AgX contrast/saturation, soft shadows, photographed overcast lighting, physical rain and real regional DEM context. Buildings and trees remain the producer's original geometry

Before reporting another city clip, inspect all three current-plan native proof frames against Felix's seven look requirements. Applying the helper is setup, not visual acceptance. The historical references above do not establish that these checks pass

| Requirement | Finale setup and required visual check |
|---|---|
| Water | Shared dielectric wave/reflection/Fresnel/absorption shader, with permanent water excluded from risk overlays. Check readable sky/skyline reflections and depth colour; reject flat planes and angular bay patches |
| Anti-aliasing | Native1080 minimum, at least64 full samples with adaptive sampling disabled, Blackman-Harris filter, motion blur and additional denoising. Inspect silhouettes, tree edges and moving rain at full size; no finishing upscale |
| Colour | Shared AgX contrast and saturation. This finale uses the storm mode on the new city; preserve readable material colours and tonal separation under the weather, rather than a washed-out or uniformly dark frame |
| Light and shading | Shared photographed storm sky, wet-surface roughness/reflections and distance haze, plus the documented district-scale soft sun fill. Check soft shadows, glass reflections, building volume and foreground readability; the proposed fill is still unreviewed |
| Mountains | Shared real regional DEM in fixed geographic positions. Check the recorded NE camera heading and that the Cascades-side horizon is actually visible; do not rotate mountains or substitute open ocean. The lower camera is staged, not proven |
| Newest model | Run the source/input/byte checks against freshly fetched main and name the actual producer commit in every delivery report. The announced shared source is producer `0f29bc5ef65ac5963fcf021b7543e0bd56d770ba`, including#i134; any relevant later source change requires the corresponding shared export |
| Near-camera geometry | Retain the shared producer's houses and trees. The helper smooths nearby foliage and rounds rigged figures where present; inspect visible crowns/figures for faceting and fullness. This district-wide camera is not a close-up, and a different close camera requires its own proof |

Acceptance remains **pending** until current-plan frames1,36,72 are rendered and inspected. Use the shared H100 recipe below when rendering is resumed, not a separate water/sky implementation. The Florian handover remains parked; this documentation update starts no render

The model directory is an explicit `--model-dir`, supplied by the shared exporter. `model_source.py` verifies its actual 40-character producer revision, byte count/SHA-256, model ID, every embedded input hash, and model-code/input equality against fetched main. Later unrelated commits may be equivalent; the producer's actual revision is retained, never relabelled as the script's revision. Changed model inputs or code require the new shared export

The `#i134` plan revision supersedes all earlier-plan exports for **final** rendering. The `quality-v4` package uses producer `1788abd9` and is a **historical-plan look/animation proof only**, not current-plan final footage. Future preparation by Florian's agents must use the announced current-plan export in a fresh output directory. Do not start another full-city export

The original `01-before-after.mp4` remains untouched in primary `runs/film/v4-scenes/before-after-finale/`. It is an untyped, equally lit comparison from the earlier `6f700dcd` model and is superseded for the revised opening. The parent five-second clips and `storyline-timing/` three-second cuts are retained historical **scouts**, not clip-ready deliveries under the newer look brief; their legacy filenames remain unchanged

## Stage the current finale

From this scene's worktree, using the producer's announced current model directory and a fresh scene-owned output path:

```sh
uv run python film/scenes/before-after-finale/render.py --prepare --model-dir /absolute/announced/current/model --out /absolute/fresh/finale
uv run python film/scenes/before-after-finale/render.py --pack-only --out /absolute/fresh/finale --width 1920 --samples 64
```

Preparation preserves original triangles, vertex attributes, materials and textures through `film/crop_city.py`. The city crop covers the shared DEM's central exclusion region, so it does not leave a missing-city gap behind the foreground. Geographic hazard/forest arrays are isolated in `source-terrain.npz`/`source-meta.json`; their original sources remain in the scene's hazard receipt

The packed `finale-animated.blend` is self-contained, with all file images packed and checked. Its native animation is 24 fps / frames 1–72 / three seconds. All mapped hazard layers and authored ignition appear together at frame 16; physical rain, water waves and ignition motion continue through the shot. This is an illustrative composite of independent hazard maps, **not** a joint physical interaction model, probability estimate, evacuation result or survival test. Heat is a citywide label; the local finish preserves the native camera framing

`--stills` can render the off/on proof states locally with two CPU threads. It never lowers resolution or samples. No cloud action is automatic

## Proof first, then the bounded GPU clip

Use the shared renderer's current README/CLI. These commands are recipes, not spending authorization; the acting session must have the relevant go and coordinate the aggregate cap with the master/farm tracker. Fresh output/run IDs are required, with zero automatic retries

```sh
uv run --with modal modal run film/modal_render/app.py --scene finale-proof --blend /absolute/fresh/finale/finale-animated.blend --frames 1,36,72 --width 1920 --height 1080 --samples 64 --fps 24 --containers 1 --timeout 900 --max-cost 1.50 --out /absolute/fresh/finale/gpu-proof-v1
# Inspect all three native proof frames before the contiguous job
uv run --with modal modal run film/modal_render/app.py --scene finale --blend /absolute/fresh/finale/finale-animated.blend --frames 1-72 --width 1920 --height 1080 --samples 64 --fps 24 --containers 4 --timeout 900 --max-cost 5.00 --mp4 --out /absolute/fresh/finale/gpu-clip-v1
uv run python film/scenes/before-after-finale/render.py --compose --out /absolute/fresh/finale --render-dir /absolute/fresh/finale/gpu-clip-v1
```

The configured worker-compute ceilings exclude storage, build, transfer and billing lag. Keep provider billing snapshots, per-job request/receipt files and own app IDs. Stop only own leftover apps. No deployment, payment-data entry or account-limit change is part of this scene

Composition independently rechecks the current model, crop, look provenance and exact packed-blend hash used by the GPU job. It refuses stale-plan footage, unfinished sample/frame contracts or a different input blend. Every native 24 fps frame is independently traced; delivery repeats those samples at v3's 60 fps without invented intermediate motion

The only produced clips are `02-all-hazards.mp4` and `03-end-card.mp4`, each three seconds / 180 frames / 1920 × 1080 / 60 fps / no audio. Both are fully decoded, and `contact-sheet.jpg` is extracted from their encoded pixels. Source/probe/worker/look records are retained in `delivery-receipt.json`. The five-second historical card remains available as a reading-time reference; final card timing can be changed deliberately with a matching render contract

## Evidence and credits

`config.json` contains one `end_card_text` template. Composition fetches `origin/main`, reads `results/exposure.csv` at an immutable revision, selects Seattle / compact_sponge / the five scored rows, and rounds the displayed mapped-resident counts. Rows are never summed. `end-card-config.json` retains the exact text, rows, revision and source SHA. The river picture uses the toolkit 100-year depth field; the separate scored card row is the 500-year zone. There is no lives-saved number or casualty/structural-survival claim

Ignition/smoke sites are authored on actual toolkit wildfire/forest cells. Their positions and the shader/look settings are recorded; this does not simulate fire spread. The hazard layers, rain and smoke do not change scored results

Regional context reuses `runs/film/v4-scenes/modal-proof/terrain/seattle-horizon.npz` and its provenance sidecar, without redownloading or rotating mountains to the camera. Credit: 3DEP, GMTED2010 and SRTM terrain data courtesy of the U.S. Geological Survey; global ETOPO1 terrain data U.S. NOAA; distributed by Mapzen. These are distant visual heights, not hazard terrain. Camera heading and the fixed Olympics/Cascades/Rainier geography are recorded by the shared helper

The existing Kloofendal Overcast Pure Sky HDRI is by Greg Zaal / Poly Haven, CC0; its source/credit is retained in the shared farm/storm manifests. No new assets or replacement trees/houses are downloaded by these scripts

Guard checks, outside the main project gate:

```sh
uv run python -m unittest discover -s film/scenes/before-after-finale -p 'test_*.py'
uvx ruff check film/scenes/before-after-finale
```
