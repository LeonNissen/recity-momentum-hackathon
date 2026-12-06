# Train boarding — Florian handover

Parked on Felix’s 6 December handover instruction. Scene code, camera poses and small look references are tracked here. The current-plan packed scene is prepared; a current-plan final clip has **not** been rendered. No complete film or shared EDL was changed

## Placement in the revised storyline

Felix’s 6 December order is old Seattle → typed prompt → new Seattle → forecast warning → kids → approaching storm → train/shelter → flood, landslide, aftermath and ending. Train boarding stays after the storm approaches and before the hazard impacts; its scene content is unchanged

For the faster cut, the prepared animation supports a standalone three-second boarding extract at 0.75–3.75 seconds and a separate three-second departure extract at 5–8 seconds. `finish.py` produces both when final frames are available. Florian can choose either or shorten them to two seconds after checking that the boarding action remains readable. The eight-second source remains available for that choice; neither short extract has been rendered from the current plan

This updates the handover only. The scene remains parked for Florian, with no new render, film assembly or shared edit-file change

## Reusable material

| Item | Location / state |
|---|---|
| Camera poses, source and cost records | [handover.json](handover/handover.json) |
| Current-plan producer/hash receipt | [current-model-source.json](handover/current-model-source.json) |
| Higgsfield character/composition start reference | [Boarding start](handover/look-proof-boarding-start.jpg), native 1080p / 64 samples, **older plan** |
| Boarding action reference | [Boarding midpoint](handover/look-proof-boarding-mid.jpg), native 1080p / 64 samples, **older plan** |
| Earlier exterior look reference | [Departure](handover/look-proof-departure-old-camera.jpg), **older plan and superseded camera** |
| Prepared packed scene, local on Felix’s Mac | `runs/film/v4-scenes/train-boarding/quality-v2/train-boarding-packed.blend` |
| Current-plan city and native rail assets | `runs/film/v4-scenes/prompt-reveal/shared-current-plan-0f29bc5e/` |
| Shared physical look and GPU service | [`film/modal_render/`](../../modal_render/README.md) |
| Real regional DEM, local on Felix’s Mac | `runs/film/v4-scenes/modal-proof/terrain/seattle-horizon.npz` |

The tracked JPEGs preserve the full 1920 × 1080 dimensions of H100 / 64-sample proofs. Their source is **1788abd9**, before #i134; use them as look/composition references or consciously chosen Higgsfield seeds with that limitation. Their hashes and provenance are in the handover JSON. They do not depict the final revised plan or newest departure camera

The prepared scene uses producer **0f29bc5ef65ac5963fcf021b7543e0bd56d770ba**, including #i134. `prepare.py` verified producer file hashes, embedded input hashes and model-source tree equality against fetched main. Original city, trees, platform and guideway triangles are copied without replacement buildings. This is browser-detail original geometry

Large GLBs, the blend and render receipts stay local under ignored `runs/`. On another machine, transfer the named packed scene/source assets or regenerate one shared export with the tracked model pipeline. The tracked JPEGs and JSON remain available without those caches

## Camera, animation and look

The eight-second scene has boarding during seconds 0–5 and departure during seconds 5–8. Camera cut: frame 121 at **24 native fps**, 192 frames total. A three-second boarding extract begins at 0.75 seconds; a three-second departure extract begins at 5 seconds

Three CC0 Kenney Mini Characters retain the v3 kids’ style, backpacks and each variant’s own walk action. Paths converge in front of the actual door opening. Four 17 m coaches retain the pitch, dimensions and palette of `twin/future/rail.js:coach`; an interior and animated opening doors extend that browser design for filming. Car centres and bogies follow the exported guideway

The close camera is at passenger eye height on the native platform. The exterior camera is selected against native geometry for clear carriage sight lines and the DEM-derived Rainier bearing. Exact poses, heading, lens and station ID are in `handover.json`; the newest exterior composition has not had a visual render. No mountains are rotated toward the camera, and no buildings or trees are hidden for clearance

Common `look.apply` adds physical sky/sun, soft shadows, contrast/saturation, reflective water where present, Blackman–Harris anti-aliasing, haze, real regional terrain and smooth nearby figures. Original DEM fills outside the actual 2 km city crop, avoiding a larger central exclusion gap. Coordinates remain in the original Seattle local UTM frame; city and DEM origins were checked equal

Soles are rebaked after subdivision at the actual render subdivision level. The current-plan package passed **576** contact checks, maximum error **0.0000076294 m**, and eight of eight checked carriage sight lines. Shutter blur is disabled only across the hard camera cut, preventing a smeared teleport

Motion, doors, service and people are authored illustrations. No evacuation throughput, travel time, shelter capacity or operational success is claimed. No numbers are displayed

## Rendering for the next owner

No new job was launched after the handover instruction. The prepared blend contains geometry, animation and packed textures. Use fresh output folders for future jobs

```sh
OUT=/Users/felix/Code/momentum-resilient-city/runs/film/v4-scenes/train-boarding/quality-v2

# Inspect three native-quality frames first
uv run --with modal modal run film/modal_render/app.py \
  --scene train-boarding-proof --blend "$OUT/train-boarding-packed.blend" \
  --frames 1,51,169 --width 1920 --height 1080 --samples 64 --fps 24 \
  --containers 1 --timeout 1200 --max-cost 1.65 --out "$OUT/new-proof"

# After inspection, render this scene only
uv run --with modal modal run film/modal_render/app.py \
  --scene train-boarding --blend "$OUT/train-boarding-packed.blend" \
  --frames 1-192 --width 1920 --height 1080 --samples 64 --fps 24 \
  --containers 4 --timeout 1200 --max-cost 6.64 --mp4 --out "$OUT/new-clip"

# Produce v3-compatible 1080p60 delivery and 3s variants
uv run python film/scenes/train-boarding/finish.py \
  "$OUT/new-clip/frames" "$OUT/train-boarding.mp4" --digits 6 \
  --render-manifest "$OUT/package/package.json" --gpu-receipt "$OUT/new-clip/receipt.json"
```

`finish.py` verifies downloaded PNG receipt hashes, native quality/cadence, complete frame range, the final 480-frame/eight-second clock, silence and full decode. It writes the contact JPEG and two 180-frame/three-second variants; no full-film edit

To rebuild: `prepare.py --source <shared-export> --ring-info <matching-seattle-ring-city.json> --model <own-model-folder>`, then `scene.py --model <own-model-folder> --out <fresh-package-folder> --blend <fresh.blend> --pack-only --width 1920 --samples 64 --fps 24`. The producer’s `model-source.json` is required; stale code/data or mismatched station metadata fail before rendering. `render_packed.py` provides a bounded local pilot

At handover Felix’s film-wide ceiling is **$170 metered, credits only**. Per-job `--max-cost` is a configured compute ceiling, not fresh authorization or an account-wide limit; it excludes storage, builds, transfer and billing lag. Coordinate future jobs with the aggregate tracker. The only completed owner job was the three-frame historical-plan proof, app `ap-Pcj7mUHBcndqcnI37ZVx0O`; no current-plan final job was submitted

## Credits

Kenney Mini Characters are CC0; source, licence and hashes are in [`film/assets-manifest.json`](../../assets-manifest.json). No new character assets were downloaded

Regional terrain: 3DEP, GMTED2010 and SRTM terrain data courtesy of the U.S. Geological Survey; global ETOPO1 terrain data U.S. NOAA; distributed by Mapzen. Tile URLs/hashes, CRS and peak checks are tracked in [`terrain-provenance.json`](../../modal_render/terrain-provenance.json). This is distant visual context with curvature correction and no vertical exaggeration; city terrain and hazard calculations are unchanged
