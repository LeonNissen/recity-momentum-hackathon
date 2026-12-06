# Storm approaches Rain Grove

Two independent 3.5-second shots for beat 6: across Elliott Bay toward the proposed city, then an eye-level reaction on Rain Grove's existing skywalk. Weather and people are illustrative; no forecast, impact simulation, evacuation or safety claim is made. No numbers or text appear on screen

## Handover to Florian

Felix handed video generation to Florian on 6 December. This folder supplies scene builders, current-plan packed-scene references, camera/look metadata and small tracked stills. Final clip generation belongs to that handover

| Reusable item | Status / use |
|---|---|
| [Rain Grove still](stills/rain-grove-plan-0f29bc5e-frame45.jpg) | Current #i134 plan, native1920×1080/64samples, frame45; CG layout/style start image for Higgsfield |
| [Wide look reference](stills/wide-historical-look-frame62.jpg) | Native1920×1080/64samples, intracloud flash; **older1788 geometry**, use only for light/camera reference |
| [Still provenance](stills/manifest.json) | Exact hashes, source revisions and the historical/current distinction |
| [Close camera/look](stills/close-camera-and-look.json) | Current-plan packed blend hash and actual camera states at1/45/62/84 |
| [Wide camera/look](stills/wide-camera-and-look.json) | Current-plan packed blend hash and actual camera states at1/45/62/84; this new-plan wide was packed without a new render at handover |
| [Verified model source](stills/model-source.json) | Complete GLB size/hash, #i134 ancestry and21producer-checked input hashes |

Packed scenes persist outside the worktree on Felix's Mac: `runs/film/v4-scenes/storm-approach/quality/close-revised-plan.blend` and `quality/wide.blend`. All image assets are packed; these large binaries stay outside Git. The tracked camera JSONs record their exact absolute paths and SHA256 values. Agents on another machine need those blends transferred or must rebuild from the scripts and licensed assets

Close framing is23mm, about1.5m above the actual skywalk deck, looking approximately north with shallow focus on the children. The wide is32mm, eye(−1350,−1150,140), target(450,800,145), heading42.709°NE toward the real eastern terrain; its slow drift is(+42,+30,+2)m over84frames. Intracloud flashes occur at62/65. Exact evaluated values are in the camera JSONs

The two original Kenney character identities remain stylised after smoothing. The current-plan close still is the geometry/layout reference for a Higgsfield pass; the older wide still must not be presented as #i134 footage. The [shared look helper](../../modal_render/README.md), actual DEM and original city/skywalk geometry can all be reused independently of the video tool

Felix rejected the original noise-sky/low-poly preview. The quality pipeline uses a photographed CC0 sky, moving cloud volumes, shutter-blurred glass rain droplets, contact splashes, wet reflections, soft light, depth of field and the shared filmic grade. Character meshes are welded before subdivision so their surfaces round continuously. High-detail CC0 pine crowns use recovered original tree-card centres; the collector's original climbing foliage is rounded. Original city/landmark geometry stays in place

## Source and licences

Model producer **0f29bc5ef65ac5963fcf021b7543e0bd56d770ba** includes the #i134 revised plan and #i179/#i182 building changes. The shared source is `runs/film/v4-scenes/prompt-reveal/shared-current-plan-0f29bc5e/seattle-2080.glb`, SHA256 **8e1261eb3d42555942fb2d235df414ff1e0ce705e8cf924f020e82a16947505c**, modelId `143201c2bd3d4142e02b459c3515f5e386350f65fb3e63a61281df12dad927ee`. This is browser-detail geometry. Historical 6f700dcd/1788abd9 renders remain superseded look studies. `verify_source.py` checks revised-plan ancestry, complete GLB length and every embedded input hash against its producer; the old1788 source was explicitly rejected by this guard

`crop_city.py` preserves original triangles, vertex attributes, materials and images. The close window is centred at (1200,−2700), radius3500m, retaining SoDo and downtown behind the skywalk. `context.py` fills the distant DEM outside the actual crop rather than the full-city exclusion, retaining the terrain's real, curvature-correct coordinates and materials

The shared `film/modal_render/look.py` supplies water, anti-aliasing, grade, shadows, haze and the regional DEM. The DEM is USGS/NOAA elevation distributed through Mapzen/AWS; its source hashes, origin and attribution live in `runs/film/v4-scenes/modal-proof/terrain/seattle-horizon.json`. It is visual background, separate from hazard terrain. Mountains stay at their real compass positions

The sky is [Kloofendal Overcast (Pure Sky)](https://polyhaven.com/a/kloofendal_overcast_puresky), Greg Zaal / Poly Haven, [CC0](https://polyhaven.com/license). Exact URL, size and checked MD5/SHA256 are in `assets.json`. Kenney Mini Characters and Poly Haven Pine Tree 01 retain their CC0 licences and receipts in `film/assets-manifest.json`; nearby pines use `pine_tree_01_a_LOD0` and adjacent textures. All assets are packed into the blends

## Build and render

Outputs belong only under `/Users/felix/Code/momentum-resilient-city/runs/film/v4-scenes/storm-approach/`. Reuse the shared current export and DEM; never rerun a city/terrain export per shot or move the shared output tree

1. Verify the shared source with `verify_source.py --source /absolute/shared/seattle-2080.glb --producer 0f29bc5ef65ac5963fcf021b7543e0bd56d770ba --out /absolute/source-receipt.json`. Crop the close city with `film/crop_city.py --centre 1200 -2700 --radius 3500`; generate the exact landmark loop/deck receipt with `prepare.py --route-only` into the same directory
2. Download the sky URL in `assets.json` into the scene's `quality/` directory and verify its hash
3. Build `close_quality.py` and `wide_quality.py` with the current source, actual producer/required model revisions, shared look helper and terrain paths. Each supports `--save-blend`; saved settings are native1920×1080 and64+samples. `--local-metal` renders a local native proof without CPU fallback
4. Inspect native1080p/64+sample proofs, then submit immutable packed blends through the shared bounded Modal CLI

Example close build from the repository/worktree:

```bash
uv run --no-project --python 3.11 --with 'bpy==4.5.*' python film/scenes/storm-approach/close_quality.py \
  --source /absolute/storm-approach/revised-plan-close/rain-grove.glb \
  --out /absolute/storm-approach/revised-plan-close/close-proof \
  --terrain /absolute/modal-proof/terrain/seattle-horizon.npz \
  --look-helper /absolute/repo/film/modal_render/look.py \
  --model-commit 0f29bc5ef65ac5963fcf021b7543e0bd56d770ba \
  --required-model-commit 0f29bc5ef65ac5963fcf021b7543e0bd56d770ba \
  --save-blend /absolute/storm-approach/quality/close-revised-plan.blend \
  --width 1920 --samples 64 --frame 45 --local-metal
```

The source commit is the export producer, not the scene-script commit. When later main changes are documentation or unrelated code, verify model/input equality and retain the actual producer revision. A new model change requires a new shared export and recrop

Render recipe for Florian's stage, using either packed scene and a fresh output directory:

```bash
uv run --with modal modal run film/modal_render/app.py \
  --scene storm-approach-close \
  --blend /absolute/storm-approach/quality/close-revised-plan.blend \
  --frames 1-84 --width 1920 --height 1080 --samples 128 --fps 24 \
  --containers 4 --timeout 1200 --max-cost 6.64 --mp4 \
  --out /absolute/storm-approach/fresh-close-run
```

Both scenes have **84 native frames at24fps**, with subframe motion blur. Delivery remains v3's1920×1080/60fps. `package.py --wide /absolute/wide-run/frames --close /absolute/close-run/frames --out /absolute/storm-approach` consumes the farm's six-digit PNG names, rejects missing/native-low-resolution frames, and creates the two MP4s and one chronological contact sheet. It checks210frames/3.5seconds per clip, no audio and full-file decode, recording source/frame hashes, native resolution, output probes and render receipts

`close.py` supplies original character/skywalk staging to the quality builder; its earlier standalone8fps render is superseded. The original `wide.py` and ignored previews are historical studies. No shared EDL is edited and nothing here assembles a film

Context7 was attempted but its monthly quota was exhausted. Existing film APIs and the [official Blender4.5 render](https://docs.blender.org/api/4.5/bpy.types.RenderSettings.html) and [pose documentation](https://docs.blender.org/api/4.5/bpy.types.PoseBone.html) were checked as fallback
