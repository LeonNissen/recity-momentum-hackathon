# Prompt reveal

**Parked for Florian, 6 December.** Felix handed the video to Florian and keeps only the opening forecast. No accepted current-plan prompt-reveal MP4 was completed before that handover. The scripts, camera, actual current-plan export and labelled lighting/start-frame references below are the handoff

## Reusable handoff

| Tracked file | Reuse |
|---|---|
| [Today look](handoff/older-plan-today-look.jpg) | 1920 × 1080 gloomy city / water / photographed sky reference, derived from a native 2560px / 64-sample CPU plate |
| [Proposed look](handoff/older-plan-proposed-look.jpg) | 1920 × 1080 water / shadow / colour reference, derived from a native 2560px / 128-sample H100 plate |
| [Typed prompt](handoff/typed-prompt-look.jpg) | Exact lower-case prompt and cursor treatment; usable as a styling/input reference |
| [Frame provenance](handoff/frames.json) | Source hashes, samples, geometry revision and limits for every reference |
| [Current-plan export pointer](handoff/current-plan-export.json) | Permanent city/Today/Ring paths, commit, model ID, byte counts and hashes |

All three JPGs contain **older-plan geometry from `1788abd9`**, not the adopted #i134 plan. Their filenames and manifest intentionally retain that distinction. Use them for lighting, prompt styling or Higgsfield look references; generate a new geometry-faithful start frame from the current export before representing it as the adopted plan. The references still show the background DEM spike described below; the code correction was verified without starting another render after the park instruction

Current-plan producer commit: `0f29bc5ef65ac5963fcf021b7543e0bd56d770ba`, including `7f1a51f7` and `05df1e89`. Model ID: `143201c2bd3d4142e02b459c3515f5e386350f65fb3e63a61281df12dad927ee`. Plan ID: `72d209a458f6fc3ad3e1ecbe7059af397e79f5aec3129a390266af516b3844af`

Permanent directory on Felix's Mac: `/Users/felix/Code/momentum-resilient-city/runs/film/v4-scenes/prompt-reveal/shared-current-plan-0f29bc5e/`. It contains `seattle-2080.glb`, `seattle-today-delta.glb`, `seattle-ring-city.glb`, plan/ring JSON, the normal exporter log and `model-source.json`. One fresh-prep invocation completed with exit 0; all three file lengths, model/plan IDs and 21 embedded source hashes were verified. These files survive this scene worktree's cleanup. They are original canonical browser-detail geometry, not a separate `--film` detail export. On another host, regenerate from the named revision using `tools/model3d/future.py`

## Scene design

Storyline beats 2–3 only: the exact lower-case `improve seattle, make no mistakes` types character by character with cursor, pauses, then a diagonal light front replaces gloomy Today with the bright proposed city at the same camera

Independent 6-second and 4-second clips, delivered at 1920 × 1080 / 60 fps like `film/edit-v3.json`. Two real-city plates receive the same 2% composited push. Typing and the wipe run at native 60 fps; this is a designed transition between model renders, not animated construction or a physical morph

## Quality replacement

Felix rejected the first 16-sample preview on 6 December for water, aliasing, weak colour/shadow, missing mountains and an older map. That preview under `runs/film/v4-scenes/prompt-reveal/matched/` is superseded

The current renderer uses the shared `film/modal_render/look.py` helper: dielectric water with multi-scale waves/reflection/absorption, physical sun and soft shadows, AgX Medium High Contrast, stronger colour, proper Blackman-Harris pixel filtering, 64 samples and 2560 × 1440 plates downsampled with Lanczos. Each phase is built from a fresh Blender scene, preventing duplicate water modifiers, terrain or stale fog settings

The georeferenced regional DEM replaces the missing distant context. The camera looks north-east, toward the northern Cascades; mountains retain their actual coordinates and heights. The original crop removed native `Cascades` nodes while huge intersecting water triangles survived, causing the earlier open-ocean strip. The quality pass fills real terrain outside the actual crop rectangle, keeps its native city geometry, and extends the camera far clip to 350 km. Earth-curvature correction comes from the shared helper

`terrain-corrections.json` records a verified isolated 292 m DEM sample over the project's mapped water. Ray/object inspection traced the pyramid-like wedge to that sample; the four touching background quads are omitted, leaving the real water and distant terrain. The terrain face order is also corrected to upward-facing normals. An in-memory probe removed all 21 sampled wedge hits and checked the corrected normals; no city/house/tree geometry was changed. The existing JPGs predate this correction. Before a final rerender, also review the proposed-city midtone brightness: the latest contrast improved the old washed-out look but should be judged at full quality

## Reproduce

Use one newly exported model from the required main revision, with matching `seattle-2080.glb` (or richer `seattle-2080-film.glb`), `seattle-today-delta.glb` and `seattle-ring-city.glb`. Their model/plan IDs and every embedded source hash are checked before cropping. Pass the producer's actual model commit, not the scene-script commit. If only documentation changed afterward, verify model code/input equality and retain the producer revision

```bash
uv run python film/scenes/prompt-reveal/render.py \
  --source /absolute/current-model/seattle-2080.glb \
  --today /absolute/current-model/seattle-today-delta.glb \
  --model-commit ACTUAL_40_CHARACTER_EXPORT_REVISION \
  --required-commit REQUIRED_40_CHARACTER_MODEL_REVISION \
  --terrain /absolute/seattle-horizon.npz \
  --hdri /absolute/approaching_storm_4k.hdr \
  --out /absolute/fresh-output
```

The shared look module is on main under `film/modal_render/`; see its [renderer/how-to](../../modal_render/README.md). `--look-root /absolute/film/modal_render` selects an explicitly shared installation. The renderer snapshots the helper for its two jobs. `--prepare-only` copies only verified original triangles/materials through `film/crop_city.py`. `--pack-only` builds both self-contained `today.blend` and `plan.blend` plus receipts, without rendering; `--pack-blends` saves them alongside a local render

For an authorized Modal render, pack first with `--pack-only`, then use the shared farm's packed-blend route at frame 1, at least 1920 × 1080 / 64 samples, one container and an explicit per-job `--max-cost`. The completed engineering proof used 2560 × 1440 / 128 samples on H100/OptiX. This scene's `compose.py` accepts two verified `today.png` / `plan.png` plates plus `stills-receipt.json` and creates the independent 6s/4s typed-prompt clips. It does not assemble a film

Two local CPU render threads and two encoder threads. `bpy==4.5.*` runs through the existing Python 3.11 environment; composition uses Pillow/NumPy and local ffmpeg/libx264. The renderer enforces at least native 1920px and 64 samples. `camera.json` matches the revised endpoint of gloomy-old-seattle's helicopter shot: eye (−1540, −1700, 235), target (650, −50, 105), 42 mm

The final MP4s are `prompt-reveal-6s.mp4` and `prompt-reveal-4s.mp4`, each with an encoded-file contact sheet. `prompt-reveal-receipt.json` records full-decode/probe/frame-count checks, file SHA-256, model/terrain/helper provenance, phase receipts and actual render times. Native plates stay under `plates/` for reproduction. Every delivered MP4 is fully decoded before its receipt is written

## Assets and boundaries

No replacement buildings/trees, model-source edits, film assembly or shared EDL changes. No audio. The local scripts make no cloud calls; one separately authorized H100 older-plan look proof completed before the handover. The only screen words are PROMPT and Felix's line; there is no number-bearing challenge claim

Regional context: Mapzen Terrain Tiles/AWS Open Data, USGS 3DEP/GMTED2010/SRTM and NOAA ETOPO1, accessed 6 December 2026. Public-domain US terrain sources with source-specific attribution; not a blanket CC0 claim. Preserve the adjacent `seattle-horizon.json` manifest and its tile hashes. [Dataset registry](https://registry.opendata.aws/terrain-tiles/) and [provider attribution/rights](https://github.com/tilezen/joerd/blob/master/docs/attribution.md)

Old-city photographed sky: Approaching Storm, Greg Zaal / Poly Haven, CC0, reused from the existing shared proof asset. [Source and licence](https://polyhaven.com/a/approaching_storm). The proposal uses physical daylight. Water's optical depth and weather are authored visual settings, not surveyed bathymetry or hazard physics; the regional DEM is distant context and changes no scored city geometry
