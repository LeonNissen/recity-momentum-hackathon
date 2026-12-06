# Hazard scene handoff for Florian

**Parked on Felix's 04:35 PT handover. No final hazard MP4 was produced.** Felix keeps the opening forecast scene; video generation goes to Florian/Higgsfield. No further render is queued by this session. Nothing here assembles a film or edits a shared EDL

**Current scene ownership:** wave/flood, landslide and aftermath stay here. The darkening sky and incoming storm front belong to **Codex: film scene storm-approach**. Its owner can reuse this folder's historical storm camera, packed proof and shared-look notes. Existing storm, wildfire and earthquake keys remain reusable staging references; they are outside this scene's current delivery scope

## Revised storyline and faster cut

Felix's revised order is gloomy old Seattle → typed prompt `improve seattle, make no mistakes` → bright new Seattle → forecast warning → children at Rain Grove → approaching storm → train/shelter → flood, landslide, aftermath and finale. This scene's hazard impacts follow the train/shelter beat; the preceding approaching-weather beat has its own owner. The old-to-new reveal belongs near the start, not after these impacts. Assembly still awaits Felix's instruction

For the faster edit, `render.py:encode` already prepares these 2.5-second extracts from each five-second clip. Only flood, landslide and aftermath are current deliveries here; the other entries document retained staging for reuse:

| Shot | Extract within its own clip |
|---|---|
| Storm | 0–2.5 s |
| Flood | 0.75–3.25 s |
| Landslide | 0–2.5 s |
| Aftermath | 0–2.5 s |
| Wildfire | 1.5–4 s |
| Seattle Fault | 1.5–4 s |

These are prepared timing choices, not existing delivered clips. Review action readability before adopting them. The quake extract remains an intensity sensitivity, not elapsed earthquake time. No new rendering or assembly was started for this order change; the Florian handover remains in force

## Reusable files

- `scene.py`: actual-city staging, baseline hydraulic surface, physical runout, native vegetation cues and conditional quake probabilities
- `quality.py`: native 1920 × 1080 / 64+ samples, 24 fps retiming, shared physical look, real DEM context and packed Blender handoff; no cloud calls
- `render.py`: verified shared-export cropping, scenario preparation, per-clip encoding, 2.5-second trims, contact sheet and complete-decode audit. Its older low-resolution route requires `--internal-scout` and is not a final-quality path
- [stills/manifest.json](stills/manifest.json): three tracked JPEG look references, original PNG hashes, native specs and GPU provenance
- [handoff.json](handoff.json): current shared source, cameras, look assets and local proof paths

The tracked images are **look/camera references from old-plan model `1788abd9`**, not final current-plan Higgsfield start frames. They rendered natively at 1920 × 1080 / 64 samples on an H100, with OptiX and CPU OIDN. JPEG conversion did not resize them. Generate authoritative new start frames from the current-plan export below

## Current-plan source

Read-only shared source, produced once by the prompt-reveal session:

```text
/Users/felix/Code/momentum-resilient-city/runs/film/v4-scenes/prompt-reveal/shared-current-plan-0f29bc5e/
```

Producer: `0f29bc5ef65ac5963fcf021b7543e0bd56d770ba`, including adopted plan #i134. City SHA-256: `8e1261eb3d42555942fb2d235df414ff1e0ce705e8cf924f020e82a16947505c`; model ID: `143201c2bd3d4142e02b459c3515f5e386350f65fb3e63a61281df12dad927ee`. City, Today delta, Ring City and `model-source.json` are together. Do not substitute the older `1788abd9` or `6f700dcd` exports for final imagery

Large GLBs, blends and raw renders remain in ignored `runs/`; Git does not transfer them. On another machine transfer the shared assets or arrange one shared export at the producer revision. Preserve source houses, trees, materials and UVs; avoid per-scene whole-city rebuilds

## Camera and scenario notes

Coordinates are Blender east/north/up metres, UTM 10N minus `[549454.2532220489, 5272894.036786707]`. Heights follow terrain; check grounding again on the adopted plan

| Shot | Staging and evidence boundary |
|---|---|
| Storm | Wetland centre `(1812.398, -6474.187)`. Eye `(1785, -6545, max(ground+3.2, 11.5))`, target `(1840, -6430, 10)`, 30 mm. Move `(6, 5, 0.8)` over five seconds. Rendered heading 25.56° NE. Photographed sky and rain are illustrative |
| Flood | Same camera. `physical_river.npz`, baseline `surface_m` absolute heights, compressed assumed forcing over proposed geometry. Not a current-plan retention result or coastal-forecast coupling |
| Landslide | `landslide/r162c87_high.npz`, Pigeon Point high-mobility sensitivity. Release centre about `(-2977.82, -2075.86)`. Camera offset `(150, -120, ground+75)`, target offset `(35, 20, ground-2)`, 42 mm. Surface `bed_m + thickness_m`; first 60 assumed seconds span five seconds. Soil bottom is display geometry. Tree translation follows the layer centroid as an illustration; no tree mechanics or building damage prediction |
| Aftermath | Same wetland camera, original proposed ponds, warm daylight. Illustration, not computed recession, measured recovery or a structural safety result |
| Wildfire | Baseline `wildfire_spread.npz` states. Original foliage glows/chars; no substitute trees or structural ignition. Focus is native vegetation in a saved burning-front cell; camera offset `(100, -130, ground+24)`, 34 mm. Dry wind and transferred clock are assumptions |
| Seattle Fault | Baseline `earthquake_loss.npz`, extensive-plus-complete conditional loss probability. Three intensity sensitivities, not elapsed event time. Ground cues, no invented collapse. Camera offset `(250, -285, ground+26)`, 34 mm |

No population, evacuation, casualty or safety numbers appear on screen. Relocation does not improve the physical runout. Preserve these distinctions if Higgsfield restyles the imagery

## Look and rendering later

Final floor: **native 1920 × 1080, 64+ full samples**. `quality.py` uses the main-branch [shared look helper](../../modal_render/README.md): dielectric water/Fresnel/waves/absorption, Blackman–Harris AA, motion blur, soft light, AgX contrast/saturation and haze. Original canopy remains, without new pine stand-ins

Never upscale a smaller source frame for delivery. Check the native PNG dimensions and sample receipt before encoding; denoising supplements the 64+ samples. Inspect textures at full size for sharpness before showing any output to Felix. The legacy scout encoder is not a quality check: an encoded 1920-wide file alone proves nothing about source resolution

If the full sequence takes too long after production resumes, deliver three current-plan full-quality stills first, for example frames 1, 60 and 120, and explicitly say that the clip is not ready. Name every low-resolution or low-sample output `scout` and never report it as a clip. The three tracked old-plan stills below do not satisfy a current-plan delivery

Existing local assets:

```text
runs/film/v4-scenes/modal-proof/terrain/seattle-horizon.npz
runs/film/v4-scenes/modal-proof/terrain/seattle-horizon.json
runs/film/v4-scenes/modal-proof/input/kloofendal_overcast_puresky_4k.hdr
```

The georeferenced DEM fixes the Olympics west, Cascades east and Rainier southeast. `quality.py` fills outside the actual city crop, closing the helper's larger exclusion gap; it never rotates or invents mountains. Camera clip end is 350 km. Terrain credit: USGS 3DEP/GMTED2010/SRTM and NOAA ETOPO1, distributed by Mapzen. Sky and existing soil textures are Poly Haven CC0, with links/hashes in the shared helper guide and `film/assets-manifest.json`

When production is explicitly resumed, use a fresh output folder and a config containing `look_root`, `terrain`, `hdri`, `fps: 24`; [handoff.json](handoff.json) carries the local values. Preparation checks export dependencies and embedded input hashes; viewer-only fly-through edits do not invalidate geometry

```sh
uv run python film/scenes/hazards-real-model/render.py --prepare \
  --producer-manifest /absolute/current-model/model-source.json --out /absolute/new-inputs
uv run --no-project --python 3.11 --with 'bpy==4.5.*' python \
  film/scenes/hazards-real-model/quality.py --inputs /absolute/new-inputs \
  --config /absolute/look-config.json --shot flood --width 1920 --samples 64
```

This packs `packed/flood.blend` and a receipt without rendering. Repeat for `landslide` and `aftermath`; pass `--shots flood,landslide,aftermath` when later encoding these clips with `render.py --encode-only`. Optional `--frame 60` makes a full-quality local pilot. For cloud rendering, follow the shared farm's packed-blend command, per-job compute ceiling and aggregate credits-only budget. No new job is authorised by this handoff

**Inspected visual limits:** dark/flat district lighting, weak visible rain in a still, city-scale canopy cards and a large cropped object at the upper right. Terrain is present but mountains are not prominent at this heading/weather. Reframe/grade before selecting final start frames; these references are not an approved final look

The old packed proof survives at `runs/film/v4-scenes/hazards-real-model/quality-v2/packed/storm.blend`, with raw PNGs, farm log/receipt and billing snapshots alongside. App `ap-Uksah9AYACvjtc0SKXvVuw` completed and is stopped with zero tasks. Render times: 26.44 / 14.58 / 14.62 seconds; batch wall 63.068 seconds. Compute ceiling $1.64147. Workspace metering $51.33522305 → $51.82522305, billed $0; the $0.49 delta includes concurrent sessions and is not isolated scene spend

## Failures and verification

The first private whole-city export failed in `tools/model3d/future_spatial.py:259` with `ValueError: New infill without tested street access`, listing cells including `r15c126`, `r16c126` and `r16c128`. The original traceback is retained at `runs/film/v4-scenes/hazards-real-model/model-build.log`. No guard was bypassed and no model source was changed. A fresh-input retry and the earlier full gate were stopped when the master directed all scenes to share one export. Those interrupted runs are INCONCLUSIVE; use the verified shared current-plan source above instead of repeating this export

The final code gate ran with `make check -o twin-data`, deliberately excluding the whole-city exporter. Lint and 730 Python tests completed (three skips), then receipt checking exposed stale viewer JSON. Refreshing only `tools/build_twin_data.py` and rerunning the remaining `log-check twin-test twin-build` targets completed with zero receipt errors and a production build. The logs are `make-check-handoff.log`, `handoff-refresh-viewer.log` and `make-check-handoff-rest.log` under this scene's ignored output folder. This verifies code/data checks, not a complete hazard sequence or a fresh 3D export

No final clips, full film, submission, hosted page or persistent server were created. Earlier CPU scouts are not final-quality evidence
