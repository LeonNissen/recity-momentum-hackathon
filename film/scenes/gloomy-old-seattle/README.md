# Gloomy old Seattle opening

**Parked for Florian, 6 December 04:35 PT, on Felix's instruction** — the video/Higgsfield work is handed over; Felix keeps the opening time-series forecast scene. No new render is scheduled by this folder

This preserves the gloomy Seattle title scene developed for the earlier storyline: today's city in grey overcast light, a slow 4.5-second helicopter flight, and a low flight over Elliott Bay toward downtown. The intended title is `Seattle, Washington`. No shared EDL or full-film assembly was changed

## What Florian's agents can reuse

- [cameras.json](cameras.json) is the camera source used by both render scripts: two flights, lens/target/start/end, 24 native fps and 60 fps delivery. The helicopter's end matches the prompt-reveal camera
- [stills/look-helicopter-1788abd9.jpg](stills/look-helicopter-1788abd9.jpg) and [stills/look-water-1788abd9.jpg](stills/look-water-1788abd9.jpg) are clean 1920 × 1080 / 64-sample H100 frames, about 145 KB each, suitable as look/start-frame references for Higgsfield. **They use the older plan, before #i134; regenerate from the current source before final production**. Their exact source frames, hashes and limits are in [stills/manifest.json](stills/manifest.json)
- [current-plan-source.json](current-plan-source.json) is the producer's verified receipt for the fresh #i134 city, including original paths, file hashes, model/plan IDs, input hashes and producer commit
- [quality.py](quality.py) builds the current-model scene, applies the shared look and packs a Blender file. [prepare.py](prepare.py) selects/crops original geometry; [finish.py](finish.py) adds the title and verifies independently rendered clips. `scene.py` remains the historical low-sample timing prototype

On Felix's Mac, older-plan packed look/animation scenes are under `runs/film/v4-scenes/gloomy-old-seattle/quality-ready/`; completed still proofs and receipts are under `modal-helicopter-proof/` and `modal-water-proof/`. These ignored files are local reuse assets, not current-plan finals. No complete 1080p/64-sample moving clip was rendered before the handover. Both proof apps completed and stopped

## Current quality requirement

The later `runs/sync/film-look-feedback-felix.md` and the master's explicit floor supersede the first fast previews: **native 1920 × 1080 or larger, 64 or more samples**, real reflective water, stronger shading/grade and a real mountain horizon. The earlier `preview-*.mp4` files and partial low-sample sequences are timing studies only, not approved finals. No newer clip is called ready before its actual encoded frames have been inspected

`quality.py` stages the two real camera flights with the shared `film/modal_render/look.py` helper. It uses dielectric Fresnel water, two wave scales and absorption, soft shadows and indirect light, Blackman-Harris filtering, motion blur, AgX contrast, actual distance haze and georeferenced regional DEM geometry. A photographed overcast HDRI supplies the gloomy sky. All original city buildings and tree geometry remain the model's

The current model is the single shared export at **`/Users/felix/Code/momentum-resilient-city/runs/film/v4-scenes/prompt-reveal/shared-current-plan-0f29bc5e/`**, producer **0f29bc5ef65ac5963fcf021b7543e0bd56d770ba**, including #i134. Use `seattle-2080.glb` and the matching `seattle-today-delta.glb` beside it. Both have model ID `143201c2bd3d4142e02b459c3515f5e386350f65fb3e63a61281df12dad927ee`. The tracked receipt retains the exact 21 input hashes. The 1788abd9 and 6f700dcd sources are historical look/timing references

Only **Shared + Today** are imported. Proposed and Ring City are excluded. `prepare.py` reuses the existing `film/crop_city.py` to copy original triangles, vertex attributes, images and materials; it checks complete GLB lengths and matching phase model IDs. The quality crop uses a 12 km radius so the local ground covers the shared DEM helper's central exclusion. The old regional crop is replaced by the complete georeferenced DEM horizon; its mountains are never rotated to match a camera

The helicopter looks approximately northeast, the low-water alternative approximately east/southeast: the Cascades belong behind these views. The Olympics are west and Rainier southeast in their true coordinates. Regional terrain includes curvature correction without vertical exaggeration and is visual context only, independent of scored city/hazard terrain

## Continuation recipe

These commands are for Florian's later continuation, not an active job. Use a fresh output directory. Reuse the shared export; do not start another full export merely to render this scene. Large GLBs, HDRI and DEM assets stay outside Git; the small reusable stills above are tracked

```sh
OUT=/absolute/new-gloomy-scene
MODEL=/Users/felix/Code/momentum-resilient-city/runs/film/v4-scenes/prompt-reveal/shared-current-plan-0f29bc5e
mkdir -p "$OUT/look-helper"
cp film/modal_render/look.py film/modal_render/terrain.py "$OUT/look-helper/"
cp "$MODEL/model-source.json" "$OUT/model-source.json"
# Copy seattle-horizon.npz + .json and kloofendal_overcast_puresky_4k.hdr into OUT
uv run python film/scenes/gloomy-old-seattle/prepare.py \
  --model "$MODEL" --out "$OUT/city" --radius 12000

OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 uv run --no-project --python 3.11 \
  --with 'bpy==4.5.*' python film/scenes/gloomy-old-seattle/quality.py \
  --assets "$OUT" --out "$OUT/packed" --shot helicopter \
  --required-model-revision 0f29bc5ef65ac5963fcf021b7543e0bd56d770ba
OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 uv run --no-project --python 3.11 \
  --with 'bpy==4.5.*' python film/scenes/gloomy-old-seattle/quality.py \
  --assets "$OUT" --out "$OUT/packed" --shot water --frame 1 \
  --required-model-revision 0f29bc5ef65ac5963fcf021b7543e0bd56d770ba
```

The helper is tracked at [film/modal_render/look.py](../../modal_render/look.py). Existing local assets are `runs/film/v4-scenes/modal-proof/terrain/seattle-horizon.npz` with its JSON sidecar, and `runs/film/v4-scenes/modal-proof/input/kloofendal_overcast_puresky_4k.hdr`. The prepared, unrendered fresh-plan crop/assets are also preserved at `runs/film/v4-scenes/gloomy-old-seattle/current-plan-assets/` on Felix's Mac. On another machine copy these binaries or regenerate the regional DEM with `film/modal_render/terrain.py`. Retain the actual producer receipt with a copied model; never replace its revision with the render script's Git hash

Each command packs all textures into a `.blend` and writes a camera/look/model receipt. Omit `--frame 1` to pack without rendering. The quality flights contain 108 native frames at 24 fps, two fixed CPU threads for local work, exact 4.5-second timing and physical camera/wave motion. Shutter endpoints preserve blur at the first and last frames. Use the [shared farm instructions](../../modal_render/README.md) for a future authorized GPU continuation. No cloud call is made by these packing commands

`finish.py --frames <folder> --out "$OUT" --fps 24` encodes actual rendered frame sequences into H.264/yuv420p, v3's **1920 × 1080 / 60 fps** delivery, **4.5 seconds / 270 frames**, without audio. Conversion duplicates native frames rather than inventing motion. Upscaled source frames are rejected. Its default title fades in over 0.25 seconds. It writes titled and clean versions, verifies duration/resolution/counted frames, fully decodes every file and creates a six-image contact sheet from the encoded clips. `gloomy-old-seattle-contact.jpg` places helicopter samples above water-angle samples

## Assets and limits

The shared [Kloofendal Overcast Pure Sky](https://polyhaven.com/a/kloofendal_overcast_puresky) HDRI is by Greg Zaal / Poly Haven, [CC0](https://polyhaven.com/license). It is reused locally, without an account or purchase. Regional terrain comes from [Mapzen Terrain Tiles / AWS](https://registry.opendata.aws/terrain-tiles/), with [source attribution](https://github.com/tilezen/joerd/blob/master/docs/attribution.md): 3DEP, GMTED2010 and SRTM courtesy of USGS; ETOPO1 courtesy of NOAA. The NPZ's sidecar retains tile URLs/hashes, CRS and origin. Existing city imagery/material attribution remains in the model export

For Higgsfield, preserve the exact buildings, shore, tree layout and mountain direction; keep the old city dark/overcast and the movement slow. Add the large location title afterward with `finish.py` so generated lettering is unnecessary. On non-macOS hosts provide an installed, licensed font using `--font /path/to/font.ttf`

Weather and the water shader's authored 20 m optical volume are film treatments, not measured water depth or a hazard simulation. No numerical challenge claims are displayed. Context7 returned a quota error; official Blender 4.5 API and ffmpeg documentation plus actual local execution were used for validation. Two bounded H100 look proofs were completed under Felix's film cap; no further cloud/render job remains active or scheduled by this handover
