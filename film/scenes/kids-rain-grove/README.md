# Rain Grove — kids and storm handoff

The explicit 6 December resume requested this Blender clip first, before checks. The current-plan seven-second clip is complete: native 1920×1080 / 64 samples / 24 fps, delivered at 60 fps. All 168 source dimensions, the 420-frame output and full decode were verified; zero decode errors. Native proofs, both camera-cut boundaries and the encoded contact sheet were inspected. Video generation with Higgsfield remains Florian's topic. No Felix approval of these new frames is claimed

The latest composition is a low tracking lens, normal clothed children in the lower third and Rain Grove's striking canopy above them. Mixed mature/young trees, fern/shrub understory and individual cedar planks replace the empty-path look. The last angle darkens into photographed storm cloud. No shared film edit or full-film assembly is included

## Delivered files on Felix's Mac

- Seven-second clip
- Encoded contact sheet
- Separate angles alongside it: `kids-current-plan-native1080-64-follow.mp4` (2.5 s), `kids-current-plan-native1080-64-backpacks.mp4` (2 s), `kids-current-plan-native1080-64-storm.mp4` (2.5 s)

These ignored binaries remain local. SHA-256, native quality, hardware and compact render/cost receipts are tracked in [the manifest](references/manifest.json). Full receipts, all native PNGs and the texture-packed `kids-packed.blend` remain under `runs/film/v4-scenes/kids-rain-grove/resume/` for reuse; no new city export is needed

Both own Modal apps finished and were verified stopped with zero tasks. The workspace meter after the render was $62.78, billed $0, against the shared $170 credits-only cap; that total includes peers and billing reconciliation. Own measured batch-time compute estimate is about $4.98, not an attributed metered invoice. Own enforced combined compute ceiling was $8.2074, excluding storage, transfer, image builds and billing lag

## Revised storyline and faster cut

Felix's full `runs/sync/film-storyline-v4-felix.md` was reread for this handoff. The order is gloomy old Seattle/title → exact lower-case typed prompt `improve seattle, make no mistakes` → new Seattle → time-series forecast warning → Rain Grove children → approaching storm → boarding/refuge → flood/landslide/aftermath → ending

**Rain Grove is beat 5**, after the forecast warning and before the storm. Its opening stays warm and lived-in; the final low-canopy angle darkens and introduces the photographed cloud sky to lead into beat 6. It is not the film opening or the old-to-new transition

For the faster edit, the native-24-fps angles cover 2.5 seconds (frames 1–60), 2 seconds (61–108) and 2.5 seconds (109–168). Florian can choose a short warm angle and the storm handoff; all seven seconds are optional. Delivery is 60 fps, matching v3, with duplicated native frames and no invented intermediate motion

**Nothing is assembled until Felix says so.** This scene's explicit resume does not start another scene or a Higgsfield job

## Files and remaining work

| File | Reuse |
|---|---|
| [camera.json](camera.json) | Three editable cameras, path anchor, lens/focus/timing, local east/north/up metres |
| [quality_scene.py](quality_scene.py) | Current packed-blend builder and renderer, native 24 fps / 168 frames / seven seconds, 64+ samples, shared physical look and evaluated sole contact |
| [dressing.py](dressing.py) | Mixed instanced trees, understory, separate worn boards and detailed foliage at original faceted-climber cluster positions |
| [humans.py](humans.py) | Fully clothed CC0 MakeHuman children and authored 24 fps gait; renderer appends native assets without MPFB |
| [human_proof.py](human_proof.py) | Independent append/rig/texture/contact check: 336 contacts, maximum error 3.73e-9 m, fresh process exit 0; [receipt](character-verification.json) |
| [prepare.py](prepare.py) | Original-triangle crop via `film/crop_city.py`, real landmark loop and source hashes |
| [encode.py](encode.py) | 1080p60 delivery, independent 2.5/2/2.5-second angle clips, full decode and encoded contact sheet |
| [PROPS-WANTED.md](PROPS-WANTED.md) | Optional tree, understory and normal-child prop brief for Florian |
| [shared-model-source.json](shared-model-source.json) | New #i134 source commit, model/plan IDs, hashes and checked inputs |
| [references/manifest.json](references/manifest.json) | Current native-1080/64 proof receipts and JPEGs, plus clearly marked historical/internal/rejected studies |

The first integrated forest scout was rejected internally: branches obscured the people and architecture and made the view too dark. Mature trees are now farther from the corridor and young broadleaf crowns narrower. The corrected current-plan proof was inspected at frames 1, 72 and 168: children and canopy are visible, the closer view shows individual planks, and the final angle darkens into storm

Reusable native-size JPEGs, converted from the 64-sample PNGs without resizing:

- [Low canopy hero](references/current-plan-hero-1080-64spp.jpg)
- [Backpack close-up](references/current-plan-backpacks-1080-64spp.jpg)
- [Darkened storm handoff](references/current-plan-storm-1080-64spp.jpg)

The actual landmark is in SoDo. `tools/model3d/future_grove.py` defines its seven collectors and loop. Native deck top is 19.7 m; the film adds 0.045 m of plank geometry on that path. Added planting/planks are film dressing, with no scored planting, access, refuge-capacity or flood-safety credit. Houses, planning quantities and model-source files are unchanged

## Current source and look

Use the single #i134 export, replacing earlier 6f700dcd/1788abd9 sources:

```text
/Users/felix/Code/momentum-resilient-city/runs/film/v4-scenes/prompt-reveal/shared-current-plan-0f29bc5e/seattle-2080.glb
```

Producer `0f29bc5ef65ac5963fcf021b7543e0bd56d770ba`, model ID `143201c2bd3d4142e02b459c3515f5e386350f65fb3e63a61281df12dad927ee`, SHA-256 `8e1261eb3d42555942fb2d235df414ff1e0ce705e8cf924f020e82a16947505c`. Today delta, Ring City and producer receipt are beside it. These ignored binaries do not travel through git; obtain that bundle or regenerate once with the existing model pipeline on another machine

The helper is on main at `film/modal_render/look.py`; see [its README](../../modal_render/README.md). It supplies dielectric water, Blackman-Harris filtering, physical soft light, AgX grade, distance haze and real georeferenced terrain. Existing local assets:

```text
/Users/felix/Code/momentum-resilient-city/runs/film/v4-scenes/modal-proof/terrain/seattle-horizon.npz
/Users/felix/Code/momentum-resilient-city/runs/film/v4-scenes/modal-proof/input/kloofendal_overcast_puresky_4k.hdr
```

Mountains remain fixed: Olympics west, Cascades east, Rainier southeast, with 350 km clipping. Credit: 3DEP/GMTED2010/SRTM courtesy of USGS; ETOPO1 courtesy of NOAA; distributed by Mapzen/AWS. The hero camera heads approximately north; do not rotate mountains toward it

## Reproduce

From the repo root, use fresh output folders and the shared export

```bash
uv run python film/scenes/kids-rain-grove/prepare.py \
  --source /path/to/shared-current-plan/seattle-2080.glb \
  --source-commit 0f29bc5ef65ac5963fcf021b7543e0bd56d770ba \
  --out /absolute/fresh/rain-grove-model

uv run --no-project --python 3.11 --with 'bpy==4.5.*' python \
  film/scenes/kids-rain-grove/quality_scene.py \
  --source /absolute/fresh/rain-grove-model \
  --model-commit 0f29bc5ef65ac5963fcf021b7543e0bd56d770ba \
  --out /absolute/fresh/kids-proof --width 1920 --samples 64 \
  --device METAL --frames 1 --blend /absolute/fresh/kids-packed.blend
```

`--build-only --blend ...` packs without rendering. `--scout` is internal layout work only. All images are packed. A blend produced before #i134 must be rebuilt from the new source before final frames

For the existing bounded Modal farm, build with `--build-only --blend /absolute/fresh/kids-packed.blend`, then render the packed scene. The sequence job uses four H100s, no retries, a 1,200-second timeout and a $6.64 compute cap. This excludes storage, transfer, image-build cost and billing lag; coordinate the shared $170 credits-only total before starting another job

```bash
uv run --with modal modal run film/modal_render/app.py \
  --scene kids-rain-grove --blend /absolute/fresh/kids-packed.blend \
  --frames 1-168 --width 1920 --height 1080 --samples 64 --fps 24 \
  --containers 4 --timeout 1200 --max-cost 6.64 \
  --out /absolute/fresh/kids-native1080-64
```

After the farm render:

```bash
uv run python film/scenes/kids-rain-grove/encode.py \
  --frames /absolute/farm-result/frames --pattern '%06d.png' \
  --fps 24 --frame-count 168 --settings /absolute/farm-result/receipt.json \
  --out /absolute/fresh/kids-rain-grove.mp4
```

The encoder checks every native PNG is 1920×1080 and the receipt records 64+ samples before encoding. It never enlarges a scout. The older `scene.py`, 8-fps MP4s and `look-study-v3/kids-look.blend` under local `runs/film/v4-scenes/kids-rain-grove/` are superseded staging/look studies

## Character and foliage assets

Local packed library: `runs/film/v4-scenes/kids-rain-grove/characters/native24-v1/children-clothed.blend`. Rebuild from the official assets on another machine:

```bash
git clone https://github.com/makehumancommunity/mpfb2.git runs/film/assets/mpfb2
git -C runs/film/assets/mpfb2 checkout 3dd4b202ab5c2f1ac47e391d89302e0258ca3803
curl -fL https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip \
  -o runs/film/assets/makehuman_system_assets_cc0.zip
uv run python -c 'import zipfile; zipfile.ZipFile("runs/film/assets/makehuman_system_assets_cc0.zip").extractall("runs/film/assets/makehuman-system")'
uv run --no-project --python 3.11 --with 'bpy==4.5.*' python \
  film/scenes/kids-rain-grove/humans.py --build-only \
  --out /absolute/repo/runs/film/v4-scenes/kids-rain-grove/characters/native24-v1
```

MPFB program code is GPL3 and stays external/unvendored; bundled art, official system clothing/hair/textures and generated assets are CC0 under [the project licence](https://github.com/makehumancommunity/mpfb2/blob/master/LICENSE.md). Characters are anonymous synthetic children, fully clothed, with authored gait rather than recorded people. No persistent addon installation is required by the renderer

Conifer/scanned bark use the existing Poly Haven CC0 `pine_tree_01_1k.blend` and adjacent textures under `runs/film/assets/`; see [the existing manifest](../../assets-manifest.json). Broadleaf, fern, shrub and boardwalk geometry are script-built. The photographed sky is [Poly Haven CC0](https://polyhaven.com/a/kloofendal_overcast_puresky)
