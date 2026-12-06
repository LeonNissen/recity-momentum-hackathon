# Forecast variant F

Felix changed F from a beige retro all-in-one to a modern designer monitor in a dusk workspace during the 6 December session. F keeps D's source-verified fixed plot coordinates, actual historical measured water, saved forecast quantiles, threshold and four-second beat timing. The screen retains MEASURED, FORECAST, NOW, +1 H, +6 H, 2.078 M, 80% RANGE and HISTORICAL REPLAY / 27 DEC 2022. The monitor carries no brand

Only the camera's slow eased forward movement and screen drawing animate. The camera settles at three seconds and holds through the last second. The lights, exposure and random seed stay fixed; motion blur, image jitter, phosphor flicker and scanlines are disabled. The flat panel uses crisp emissive lettering

D's 24 native final-second frames were inspected separately. Its camera is a smooth monotonic dolly rather than reversing shake. Its raster has an explicit 7 Hz plus 11 Hz brightness modulation with a 0.982–1.018 multiplier. Amber spill is already constant at 67 W and exposure stays 0.75 in that final second. F removes the brightness modulation and final-second camera movement

## Reproduce and verify

Run from the repository root with a fresh bundle and output directory:

```sh
uv run --no-project --python 3.11 --with 'bpy==4.5.17' --with pillow python \
  film/scenes/opening-forecast/prepare_F.py --out /absolute/fresh-f-bundle
uv run --no-project --with modal modal run film/modal_render/app.py \
  --scene opening-forecast-F --script /absolute/fresh-f-bundle/farm_adapter_F.py \
  --assets /absolute/fresh-f-bundle --frames 1-96 --width 1920 --height 1080 \
  --samples 64 --fps 24 --containers 4 --timeout 900 --max-cost 5 \
  --out /absolute/fresh-f-result
uv run --no-project python film/scenes/opening-forecast/finish_F.py \
  --source /absolute/fresh-f-result --bundle /absolute/fresh-f-bundle \
  --target /Users/felix/Downloads/film-v4-previews/1-forecast-F-4s.mp4
```

The finishing script verifies the immutable bundle manifest and every evidence-source SHA-256, dimensions and SHA-256 of all 96 PNGs, H100/H200 GPU receipts and at least 64 native samples. It preserves the first 72 rendered frames, then repeats native frame 73 for the 24-frame final hold, using 73 distinct native frames in total. All original rendered PNGs remain unchanged. There is no spatial or temporal interpolation. This exact hold removes residual differences between independent renders during the authored static final second

Delivery is exactly 1920×1080, 24 fps, 96 frames, 4.000 seconds, H.264 High level 4.1/yuv420p, without audio or frame-rate conversion. Constant-QP 16 I-frames make every decoded final-second frame pixel-identical while retaining a standard editor-compatible profile. The script probes the encoded candidate, fully decodes it with errors fatal, verifies all 24 decoded final-second RGB hashes match, writes both an eight-beat contact sheet and all-frame final-second sheet with a receipt, then atomically publishes the MP4

`--source`, `--bundle` and `--target` also support the F-b banner correction if it is rendered later. F-b remains source-only: GPU slots were unavailable and its app was stopped to prioritize the approved original. No F-b clip was delivered. Each render bundle remains immutable

Native frame receipts, D's all-frame audit and final delivery receipts are retained locally under `runs/film/v4-scenes/opening-forecast/`. The imagery is authored illustration of a historical replay, not a live warning system or actual control room. Full evidence interpretation remains in the adjacent [scene README](README.md)

The native warning still was delivered first; the approved four-second clip was delivered at 12:00 PT and its final standard H.264 High level 4.1 encoding verified at 12:02 PT (9,604,823 bytes, SHA-256 `56ad3d5234d158dba353f760b99f3b78659c21f2822c47ed401dd1eae9669faa`). Source frames and immutable bundle remain under primary `runs/film/v4-scenes/opening-forecast/f-final-v1/` and `f-bundle-v1/`

Context7 was attempted but its monthly quota was exhausted, and the official Blender API pages were inaccessible. Existing pinned Blender 4.5.17 APIs were reused and verified by the native Metal still and 96 actual H100/OptiX renders. All own apps are stopped with zero tasks. Visible provisional own-app metering was $0.88273914, excluding lag and unattributed charges; workspace usage at that snapshot was $92.08528976 with $0 billed, covered by credits
