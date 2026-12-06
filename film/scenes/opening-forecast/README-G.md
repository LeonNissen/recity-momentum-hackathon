# G: steady CRT fallback

G preserves D’s scene, fixed plot coordinates, source evidence, actual q0.1/q0.5/q0.9 anchors and warning crossing at 2.599 seconds. Felix’s 6 December 11:35 direction adds large amber FLOOD WARNING and +6 H, while every original plot label and historical replay caption remains. The tiny weather traces are removed

The camera is locked at D’s final pose for the entire shot. D’s 7 Hz + 11 Hz phosphor brightness modulation is removed. All 24 last-second phosphor rasters are byte-identical; the camera has the same transform at all 96 frame keys. Motion blur is disabled. D’s warning-driven spill is retained and finishes before the last second; exposure is constant

A read-only inspection of all 24 D native frames 73–96 found a continuing monotonic camera push (upper bezel at x1250 moves y91 to y82) and a phosphor multiplier ranging 0.982–1.018. Exposure remains +0.75 and spill remains amber67 in that second. Hypothesis — not yet verified: residual camera motion plus brightness modulation produced the perceived wobble; no random camera shake or positional raster jitter was found

The large warning is an authored illustration of a saved forecast threshold crossing, never a transmitted alert. +6 H is the saved forecast horizon. This remains a historical replay, not a live prediction

## Status: cancelled after F was selected

Felix selected modern-display F at 11:52 PT. G’s warning still was delivered, but no G clip was delivered. All three own Modal apps were verified stopped with zero tasks at 11:54. Visible own provisional metering was $0.86211714, including the warning proof and G render; G-b had $0 visible usage. Reporting may lag; exact raw receipts remain in primary `runs/film/v4-scenes/opening-forecast/g-*`

G-b’s local bundle moves the warning to raster coordinates (125,152), 68 px, with +6 H at (125,232), 56 px. This keeps the entire water and forecast curve visible. Its queued farm was cancelled, so G-b has no rendered proof. To reproduce it, use `prepare_g_b.py` and `farm_adapter_g_b.py` in separate fresh folders; `finish_g.py` accepts the same evidence and verifies either sequence

Validation before cancellation: 752 Python tests with 3 skips, 173 JavaScript tests with zero failures, 4,901 used receipt numbers with zero errors, receipt index zero stale, production build successful. Command `make check -o twin-data -o twin-install` used a private APFS copy of generated data and a fresh `npm ci` against the exact committed lockfile. It did not regenerate city data. All additive G source files passed Ruff; source evidence matched D exactly; all 96 camera poses and all 24 final-second screen raster hashes were identical

## Reproduce

Use a fresh absolute folder for every bundle and render

```sh
uv run --no-project --python 3.11 --with 'bpy==4.5.17' --with pillow python film/scenes/opening-forecast/prepare_g.py --out /absolute/g-bundle
uv run --no-project --with modal modal run film/modal_render/app.py --scene opening-forecast-g --script /absolute/g-bundle/farm_adapter_g.py --assets /absolute/g-bundle --frames 1-96 --width 1920 --height 1080 --samples 64 --fps 24 --containers 4 --timeout 600 --max-cost 3.3 --out /absolute/g-render
uv run --no-project --python 3.11 --with 'bpy==4.5.17' --with pillow python film/scenes/opening-forecast/finish_g.py --source /absolute/g-render --bundle /absolute/g-bundle --out /absolute/g-delivery
```

Output is native 1920×1080, 96 frames, 24 fps, 4.000 seconds, H.264/yuv420p with no audio. The finish helper verifies every source PNG hash against H100 receipts and performs a full decode. No brand, logo, downloaded asset, city export or model change

Context7 returned its monthly quota error; this additive variant reuses the existing pinned Blender/Pillow APIs and runtime-render validation. Sources of the water, threshold and quantiles remain documented in the parent README
