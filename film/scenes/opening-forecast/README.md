# CRT forecast warning — beat 4

Felix rejected the original dashboard treatment on 6 December: he wants a minimal, cinematic physical machine, almost no text. Variant A is a Blender shot of an old CRT in a dark room: one phosphor trace, one thin threshold, a slow push, then amber screen light on the case, desk and keyboard. Only `2.078` and `10:00 UTC` appear on the glass

The current [v4 storyline](../../../docs/film-storyline-seattle.md), relayed again in the latest task, places this scene at **beat 4**, after bright new Seattle and before the children. The `opening-forecast` folder name is historical, not its position in the film. This corrects the earlier opening-first wording based on the 04:35 relay; Felix retains the forecast scene, while the rest of the film is with Florian

The preceding beats are gloomy Today Seattle with the title, the exact typed prompt `improve seattle, make no mistakes`, and bright new Seattle. This standalone forecast insert then leads into the peaceful children at Rain Grove; their final darkening-sky angle leads into the approaching storm. Scene content and verified historical evidence stay unchanged

For the faster edit, use a compact candidate below. Each retains its full trace-to-warning progression; B, C and D also retain the measurement reveal. Earlier eight-second versions remain useful for review. A/B/C/D are look alternatives for Felix, not consecutive shots or a locked selection

| Variant | Faster-cut candidate | Longer review/source clip |
|---|---|---|
| A · minimal single trace | `opening-forecast-crt-native-3s.mp4` | `opening-forecast-crt-native.mp4` |
| B · measurements first, brighter CRT | `opening-forecast-crt-b-3s.mp4` | `opening-forecast-crt-b.mp4` |
| C · explicit forecast and native uncertainty fan | **`opening-forecast-crt-c-4s.mp4`** | `opening-forecast-crt-c.mp4` |
| D · fixed plot, measured history always visible | **`opening-forecast-crt-d-4s.mp4`** | Four native seconds only |

All files remain under primary `runs/film/v4-scenes/opening-forecast/`, with receipts and inspected contact sheets. The rejected dashboard `opening-forecast.mp4` and low-sample previews remain historical, not current candidates. **Nothing is assembled until Felix says so**; C changes only this scene

## Files

| File | Purpose |
|---|---|
| [render.py](render.py) | One-scene runner, 1080p60 encoding, fast three-second version, full decode/probe and contact sheet |
| [crt_scene.py](crt_scene.py) | Physical room, curved tube/glass, manufactured casing, keyboard, lighting and camera; one local three-thread Cycles process |
| [evidence.py](evidence.py) | Same frozen observations, saved forecasts, training split, calibration margins, source integrity checks |
| [prepare_modal.py](prepare_modal.py) | Immutable public-data/screen-raster bundle; no paid job started by this command |
| [farm_adapter.py](farm_adapter.py) | Scene builder with native Blender image-sequence playback, physical keyed camera and lights |
| [finish_modal.py](finish_modal.py) | Verify every fetched frame hash, encode 8/3 s clips, full decode and contact sheet |
| [variant_b.py](variant_b.py) | Brighter measurement-first CRT alternative; real water, wind and pressure, then the saved median/upper trace and a small tube-drawn warning mark |
| [prepare_b.py](prepare_b.py) | Freeze the alternative's exact measurements, forecast, upper quantile and screen sequence in a separate bundle |
| [variant_c.py](variant_c.py), [prepare_c.py](prepare_c.py), [farm_adapter_c.py](farm_adapter_c.py) | Measurement / NOW split, dashed forecast, genuine two-sided native interval and animated plot detail view |
| [c-quantiles.json](c-quantiles.json), [quantile extraction](../../modal_render/forecast_quantiles.py) | Actual q0.1/q0.5/q0.9 from the unchanged historical checkpoint, with six comparisons against committed replay CSVs |
| [test_variant_c.py](test_variant_c.py) | Actual-source, observation cutoff, quantile order/width, first-crossing and cut-timing checks |
| [variant_d.py](variant_d.py), [prepare_d.py](prepare_d.py), [farm_adapter_d.py](farm_adapter_d.py), [finish_d.py](finish_d.py) | Fixed plot coordinates for the complete four-second shot; 96 native-frame bundle, verification and direct PNG encoding |
| [test_variant_d.py](test_variant_d.py) | Actual rendered-raster invariance of measured water while the forecast draws; preserved quantiles, first contact and complete fixed bounds |
| [Higgsfield variant idea](higgsfield-idea.md) | Reviewed start-frame path plus one prompt paragraph for the separately authorised Higgsfield session; no paid generation here |

## Reproduce

```sh
uv run python film/scenes/opening-forecast/render.py --preview
uv run python film/scenes/opening-forecast/render.py
```

The runner uses the existing `uv`/`bpy==4.5.*`/Python 3.11/Cycles/ffmpeg pipeline. `--out /absolute/path` selects a destination. Default output is the primary checkout's `runs/film/v4-scenes/opening-forecast/`; both worktree and primary launches resolve there. `--encode-only` encodes an existing complete sequence. Native-quality outputs have **`opening-forecast-crt-native`** in their filename; earlier low-sample previews are superseded

The bounded farm route, after a budget has been allocated, is:

```sh
uv run --no-project --python 3.11 --with 'bpy==4.5.*' --with pillow python \
  film/scenes/opening-forecast/prepare_modal.py --out /absolute/fresh-bundle
uv run --with modal modal run film/modal_render/app.py --scene opening-forecast-crt \
  --script /absolute/fresh-bundle/farm_adapter.py --assets /absolute/fresh-bundle \
  --frames 1-192 --width 1920 --height 1080 --samples 128 --fps 24 \
  --containers 4 --timeout 1200 --max-cost 6.64 --mp4 --out /absolute/fresh-result
uv run python film/scenes/opening-forecast/finish_modal.py \
  --source /absolute/fresh-result --bundle /absolute/fresh-bundle
```

Felix's later quality floor is enforced in code: **native 1920×1080, at least 64 full samples**, adaptive early stopping disabled. The local path uses the verified Apple M5 Pro Metal GPU. After Felix's $170 total/credits-only film authorisation, the final is rendered through the shared H100 farm at **128 full samples, 24 native fps, 192 frames**. Both versions deliver 1920×1080/60 fps, H.264/yuv420p, no audio. Conversion repeats frames; the three-second version retimes the same shot without assembly

Timing JSON and source-driven phosphor textures are retained with the final receipt before frame cleanup. Only this scene's temporary frames may be removed, after verified encoding, using literal absolute paths. No downloaded assets, new accounts or persistent server

## Same evidence, quieter presentation

Paths below are under `hazard_ml/extreme_water/` unless a repo prefix is given

| Visual or fact | Source |
|---|---|
| Issue 27 December 2022, 10:00 UTC | `historical_results/year-2022/chronos2_finetuned.csv.gz`, exact origin |
| Past water trace, ending at 09:00 UTC | `historical_data/water-2022.csv.gz`; only observations before the issue time |
| +1 h −1.4944962 m; +6 h 2.373751 m | Same saved forecast row; exact origin-plus-horizon timestamps checked |
| Thin threshold 2.078 m MSL | `results/review/data.json`, `thresholds.minor.value_msl_m`; current NOAA/NOS threshold applied retrospectively |
| One-sided upper margin +0.03400308 m at +1 h, +0.0572718 m at +6 h | `historical_results/warning_calibration.json`; empirical all-hour 2021 margins |
| Local training 2016–2019, selection 2020, calibration 2021 | `historical_protocol.json`; this is the historical replay checkpoint, distinct from the newer main 2016–2024 experiment |
| Source integrity | Observation SHA checked against `historical_data/manifest.json`; prediction SHA against `historical_results/year-2022/metrics.json` |
| Delivery 60 fps | Read-only `film/edit-v3.json` |

The screen linearly joins the last observed hour and saved +1/+6 h anchors. No new forecast inference, invented lower interval or future observed weather enters it. The faint upper fill is the real upper warning margin; it is not a guaranteed event-probability interval. Threshold exceedance is checked from the saved forecast before the amber cue. Wind and pressure remain in the unchanged evidence input but are deliberately absent from the minimalist screen

The room, monitor, camera, lighting and reveal timing are authored illustration. This is not a photographed Seattle control room, an actual sent warning or a connection to Seattle's response agent. It predicts no river inundation, evacuations, avoided damage or lives saved. Provenance belongs in this README and the receipt, rather than as screen labels

## Review and validation

Initial two-frame inspection reproduced a stale Cycles image-cache error: the screen kept the first green trace while the light changed. Each frame now loads a distinct phosphor image datablock and persistent render data is disabled. A second green/amber pair verified both the full crossing and colour change. The wider framing makes the machine and foreground keyboard visible; camera and screen focus remain physical Blender objects

After the new quality floor, two native 1920×1080/64-sample proof frames were rendered and inspected under Blender 4.5.17 LTS. Actual frame times were 54.635 seconds for first-use Metal compilation/render and 8.694 seconds for the second frame. The 1440×810/8-sample pass was stopped and is not a final deliverable

The shared farm helper's applicable settings are reproduced here: Blackman–Harris 1.5 px filtering, at least 64 full samples, Cycles denoising, AgX Medium High Contrast and saturation 1.13. The camera is keyframed so its half-frame shutter blur is real. The generic indoor prop has no city export or geographical horizon: the helper's mandatory city-provenance guard, sun, water and DEM additions are inapplicable and are not bypassed with a fake model revision. Authored soft interior area lights and glass reflections remain. Plan #i134 and the shared current-plan export therefore change no geometry in this shot

The farm route uses documented [Blender 4.5 image sequences](https://docs.blender.org/api/4.5/bpy.types.ImageUser.html) with auto-refresh. A proposed per-frame image-deletion handler failed a local lifetime test and was discarded before any paid job. The sequence implementation passed two native 1080p/64-sample local frames with persistent caching enabled, followed by two visually inspected native 1080p/128-sample H100/OptiX proofs. The remote image needs no Pillow/font installation: all phosphor rasters are prepared locally from the frozen data

The two proof frames are bounded by `--max-cost 1.65`; the four-worker 1–192 final is bounded by `--max-cost 6.64`, 1,200 seconds per worker, zero retries, no deployment. These are configured compute ceilings, excluding builds/storage/transfer/lag, not measured charges. Metering and exact app IDs stay in local receipts and the master mailbox, with shared-workspace totals distinguished from this scene's own app usage. No account limit or payment setting is changed

## Final delivery

`opening-forecast-crt-native.mp4` is **8.000 seconds / 480 frames / 2,192,707 bytes**; `opening-forecast-crt-native-3s.mp4` is **3.000 seconds / 180 frames / 1,180,055 bytes**. Both are 1920×1080/60 fps H.264/yuv420p, no audio and zero full-decode errors. All 192 original PNG dimensions and SHA-256 values match the H100 receipts. Source quality is native 1920×1080, 128 full samples, 24 fps; no spatial upscaling. The encoded-file contact sheet and native green/amber states were visually inspected

The two explicit own Modal apps show **$1.86416609 provisional metering**, with both stopped and zero tasks. This excludes unattributed storage/transfer/builds and delayed reporting; it is not a final invoice. The complete local audit, raw billing snapshots, app IDs, frame timings and output hashes accompany the clips. No further compute reservation remains. All older dashboard and low-sample CRT files are superseded

Context7 was unavailable due its monthly quota. The implementation reuses the existing film scripts' Blender 4.5 APIs; attempted official 4.5 API pages were inaccessible, so the actual pinned bpy runtime and rendered probes validate the new curved-screen UVs, bevels and focus settings. Screen raster drawing uses the previously checked official Pillow ImageDraw/ImageFilter APIs

## Variant B — measurements first

The 05:00 request preserves A for comparison and adds an alternative in the same physical room. Three green traces draw the real **27 December 2022, 00:00–10:00 UTC** inputs: Seattle water level (NOAA 9447130), regional Port Townsend wind speed and pressure (NOAA 9444900). Each channel has its own scale, with only WATER / WIND / PRESSURE on the tube; this does not compare their magnitudes. These are a replay of recorded hourly measurements, not a live instrument

At about 2.35 seconds the weather channels fade and the water trace expands. The **11:00 UTC** saved forecast joins the last observed −2.059 m at 10:00 to the +1 h median −0.5667285 m and +6 h median **2.4718916 m at 17:00**. Its one-sided widening fill uses the **saved native q0.9**: −0.48778895 m at +1 h and **2.5971882 m at +6 h**. This replaces A's empirical all-hour calibration margin; no lower quantile is fabricated. The exact values and CSV hashes are checked against `historical_results/year-2022/metrics.json`

The upper trace reaches the real 2.078 m line at an animation time derived from those saved anchors (5.48 seconds in this shot), followed by an amber screen/spill and one small circle/exclamation drawn on the tube. The cue illustrates forecast exceedance, not a transmitted Seattle alert. Intervening forecast hours are straight joins between saved anchors, not newly computed hourly predictions. The historical checkpoint remains 2016–2019, so no nine- or ten-year training caption appears

The case, keyboard and walls receive more soft light, with exposure raised from +0.2 to +0.65 stops. This is an authored generic machine, not a real NOAA control room. Geometry/camera are the same as A. No external asset, city export, city revision, shared EDL or full-film assembly is involved

Use a fresh bundle and result folder for every run:

```sh
uv run --no-project --python 3.11 --with 'bpy==4.5.17' --with pillow python \
  film/scenes/opening-forecast/prepare_b.py --out /absolute/fresh-b-bundle
# Inspect a sparse native 1080p/64-sample proof first, then the final pass
uv run --no-project --with modal modal run film/modal_render/app.py \
  --scene opening-forecast-crt-b --script /absolute/fresh-b-bundle/farm_adapter.py \
  --assets /absolute/fresh-b-bundle --frames 1-192 --width 1920 --height 1080 \
  --samples 128 --fps 24 --containers 4 --timeout 1200 --max-cost 6.64 --mp4 \
  --out /absolute/fresh-b-result
uv run --no-project python film/scenes/opening-forecast/finish_modal.py \
  --variant-b --source /absolute/fresh-b-result --bundle /absolute/fresh-b-bundle
```

The alternative writes **`opening-forecast-crt-b.mp4`**, **`opening-forecast-crt-b-3s.mp4`**, its own contact sheet and receipt under `runs/film/v4-scenes/opening-forecast/`. The A filenames and delivered bytes remain unchanged. B's 3-second version accelerates the whole 8-second shot so it retains the input and warning beats; both deliver at 1080p60 from native 24 fps, full-sample frames

B delivery is complete: **8.000 s / 480 frames / 2,766,802 bytes**, and **3.000 s / 180 frames / 1,492,834 bytes**. Both are 1920×1080 H.264/yuv420p, no audio, zero full-decode errors. All **192 native 1080p/128-sample H100/OptiX PNGs** passed dimensions and SHA checks. The three sparse 64-sample proofs, final measurement/warning PNGs and contact sheets extracted from both final encodes were inspected. A's two delivered file hashes remain unchanged

B's two explicit app IDs are stopped with zero tasks and **$1.95416512 provisional app metering**. Combined A+B visible app metering is **$3.81833121**, excluding unattributed storage/build/transfer and possible delayed charges. B's configured compute ceilings total $8.29; no further reservation or job remains. Raw billing/app receipts, exact source hashes and immutable `b-bundle-v4` are retained beside the clips. The $170 overall film cap and credit-only authorisation were not changed

The final delivery gate passed **730 Python tests (3 skips), 151 browser tests (0 failures), 4,636 used receipt values (0 errors)** and the production build. Command: `make check -o twin-data -o twin/node_modules`, using private cloned generated data with receipt numbers refreshed from committed records and a fresh `npm ci` against this worktree's exact lockfile. City/model export was deliberately not repeated. Dedicated film Ruff and whitespace checks passed. Both A and B output hashes were rechecked before removing only owned temporary raster/frame directories; final MP4s, native measurement/warning PNGs, proof frames, immutable final input bundle and all receipts remain

## Variant C — forecast, range, crossing (#i207)

Felix's 6 December 09:55 request keeps B's machine but makes the measured/future boundary and widening error range readable. His 10:00 feedback rejects the long straight descent after the six-hour peak. The final C follows the relayed option (a): **end at +6 H and hold the warning**. His 10:09 direction makes **one four-second clip the primary deliverable**; the eight-second review and three-second comparison are local retimes from the same already-running render, with no extra GPU job. The extracted +24-hour quantiles remain in the evidence file, but are not drawn. This supersedes C's first proof; A and B are preserved

The recorded water, wind and pressure enter first, labelled MEASURED. At 1.65–2.30 seconds, the weather channels fade and the water view moves to the recent measured past. A NOW line at the actual forecast issue separates that solid green history from the dashed cyan forecast. Starting at 3.25 seconds the plot visibly zooms and pans into a close view of the forecast tip, using an **unchanged 1.12 m vertical span** once the zoom finishes. The filled q0.1–q0.9 fan has two bright edges and the label **80% RANGE**. That is the model's nominal quantile range, not a demonstrated 80% storm-coverage guarantee

The real interval at +1 hour is **0.152139634 m** wide; at +6 hours it is **0.239046752 m** wide. The animated viewport magnifies both quantiles, median and threshold together; it never inflates the interval. The measured trace and NOW line leave the cropped detail view naturally as it focuses on the future. The upper edge first reaches 2.078 m at source-shot time **5.198 s**, producing a contact ring, amber forecast/spill and warning mark. The forecast stops at +6 H at 5.7 s and the shot holds. The four-second primary version uniformly retimes the whole sequence: measured inputs during roughly 0–0.8 s, NOW split around 1.1 s, dashed forecast from 1.275 s, range opening around 1.9 s, first threshold contact at 2.599 s and final hold from 2.85–4 s. The optional three-second version keeps the same complete ordering

Every plotted numeric value is from these committed files:

| Screen element | Exact source |
|---|---|
| Three recorded input traces, 27 December 2022 00:00–10:00 UTC | `hazard_ml/extreme_water/historical_data/water-2022.csv.gz`, fields `level`, `wind_speed`, `pressure`; independent input scales, all before issue |
| NOW at 27 December 2022 11:00 UTC; last observed water −2.059 m at 10:00 | Same observations and `historical_results/year-2022/chronos2_finetuned.csv.gz`, exact origin |
| Native q0.1/q0.5/q0.9 at +1 H | `c-quantiles.json`, `quantiles[1]`: −0.639928401 / −0.566728384 / −0.487788767 m MSL |
| Native q0.1/q0.5/q0.9 at +6 H | `c-quantiles.json`, `quantiles[6]`: 2.358141937 / 2.471891709 / 2.597188689 m MSL |
| Threshold 2.078 m | `hazard_ml/extreme_water/results/review/data.json`, `thresholds.minor.value_msl_m`; current NOS threshold applied retrospectively |
| Model and input provenance | `c-quantiles.json` hashes checked against `historical_results/selection.json`, `historical_protocol.json`, `historical_data/manifest.json` and the selected checkpoint |

The existing published exports retained only q0.5 and q0.9; `timeseries_scale/results/curves.json` contains medians, and uses the distinct 2026 checkpoint. C therefore performs one quantile extraction on the **unchanged historical 2016–2019 checkpoint**, selected in 2020. No retraining, reselection or new warning-policy evaluation. All six extracted q0.5/q0.9 values at 1/6/24 hours match the committed historical CSVs within **0.000001 m**. All 25 original model output steps are frozen in `c-quantiles.json`; the scene only joins the last measured point and the +1/+6-hour anchors. Straight joins are drawing interpolation, not newly scored hourly predictions. No later observed water or weather enters the forecast

The tube always carries HISTORICAL REPLAY / 27 DEC 2022. It depicts no live forecast, transmitted warning or Seattle response-agent connection. The housing, generic room, reflection, film timing and physical camera are illustration. C moves the compound curved glass outside the housing corners, smooths bezel shading, adds recessed round trim controls, a restrained off-axis reflection, phosphor scanlines and slight flicker. Lighting is brighter than A; the physical camera slowly pushes in

Reproduce with a fresh destination each time:

```sh
# Only if re-extracting the missing quantiles; never overwrite the frozen JSON
uv run --with modal modal run film/modal_render/forecast_quantiles.py \
  --out /absolute/fresh-quantiles.json --max-cost 0.5
uv run --no-project --python 3.11 --with 'bpy==4.5.17' --with pillow python \
  film/scenes/opening-forecast/prepare_c.py --out /absolute/fresh-c-bundle
uv run --with modal modal run film/modal_render/app.py \
  --scene opening-forecast-crt-c --script /absolute/fresh-c-bundle/farm_adapter_c.py \
  --assets /absolute/fresh-c-bundle --frames 1-192 --width 1920 --height 1080 \
  --samples 128 --fps 24 --containers 4 --timeout 1200 --max-cost 6.64 --mp4 \
  --out /absolute/fresh-c-result
uv run --no-project --python 3.11 --with 'bpy==4.5.17' --with pillow python \
  film/scenes/opening-forecast/finish_modal.py --variant-c \
  --source /absolute/fresh-c-result --bundle /absolute/fresh-c-bundle
uv run --no-project --python 3.11 --with 'bpy==4.5.17' --with pillow python \
  -m unittest discover -s film/scenes/opening-forecast -p test_variant_c.py -v
```

Context7 returned its monthly-quota error; the official Blender 4.5 page was also inaccessible. New Blender settings are checked against the pinned bpy 4.5.17 runtime and native rendered proofs; the existing scene/farm APIs are reused. Modal's [function reference](https://modal.com/docs/sdk/py/latest/Function) was checked for the bounded extraction job. Credit-only $170 total authorisation remains unchanged; billing snapshots, exact app IDs, halted first attempt and per-job compute ceilings are retained in local C audit receipts. No city export, shared edit, Higgsfield or assembled film

C delivery: **4.000 s / 240 frames / 1,671,203 bytes**, native 1920×1080/128 full samples, H100 OptiX, encoded directly from all **192 hash-verified native PNGs** into 60 fps H.264/yuv420p with no audio. Full decode: zero errors. The encoded four-second contact sheet and native-size warning frame were inspected. Optional same-render cuts are **8.000 s / 480 frames / 2,997,849 bytes** and **3.000 s / 180 frames / 1,309,746 bytes**, also zero decode errors. Primary Downloads name: `film-v4-previews/1-forecast-crt-C-4s.mp4`; local scene name: `opening-forecast-crt-c-4s.mp4`

All **seven explicit own Modal apps are stopped with zero tasks**, including the cancelled first final and failed startup/upload. Visible own app metering is **$2.42611931 provisional**, with two failed apps not yet assigned metering rows; delayed charges and unassigned storage/build/transfer are excluded. Workspace billing is **$64.72522305 metered / $0 billed**, against $61.79522305 before, including peers/reconciliation. Raw before/after, app-state, source, native-frame and output/copy receipts are under local `c-audit/`; none changes the $170 credit-only total cap. A/B's four delivered file hashes still match their earlier receipts

Validation: `make check -o twin-data` completed **735 Python tests (3 skips), 162 frontend tests (0 failures), 4,636 used receipt values (0 errors)** and the 1,846-module build after rebasing onto the newer main. The ignored data was APFS-cloned privately and its copied stale number table refreshed through `build_twin_data.receipt_numbers`; no city/model generation or primary-cache mutation. Five additional actual-data scene checks, scene Ruff, whitespace checks, three revised native 64-sample proofs, all 192 final frame hashes/dimensions and all three complete MP4 decodes passed

## Variant D — one fixed plot (#i217)

Felix, 6 December 10:46 PT: **do not zoom into the plot**. The earlier zoom was a withdrawn suggestion from the master. D preserves C and replaces every animated viewport transform, including the initial measurement-layout change, with one fixed mapping: **−5 to +6 hours relative to issue, −2.4 to 2.85 m MSL**. The function `point(hour, level)` has no time argument. Only the physical camera slowly moves around the monitor

The solid measured water trace draws into its permanent left-hand coordinates during the first 0.72 seconds and remains visible to the end. The same actual wind and pressure inputs briefly draw above it, each independently scaled, then fade by 0.98 seconds without moving water. All three channels show **27 December 2022, 06:00–10:00 UTC**, from `hazard_ml/extreme_water/historical_data/water-2022.csv.gz`; the issue remains **11:00 UTC**. NOW appears at its fixed coordinate, followed by the dashed forecast, filled native **80% RANGE** and bright upper/lower edges. The threshold is stationary across the glass even in the initial measured beat

D uses C's unchanged `c-quantiles.json` and hash-checked historical checkpoint/exact replay anchors. The native q0.1–q0.9 widths remain **0.152139634 m at +1 H** and **0.239046752 m at +6 H**. Neither quantile is moved or inflated. The common fixed axis includes the true observed trough and all +6 H quantiles, making the latter range about 30 source-texture pixels high; its upper/lower edges and endpoint whisker make the range distinct from the solid measured line. The median joins the same saved anchors, ending at +6 H; no descending +24 H tail

First upper-edge contact with **2.078 m** is at **2.599 s**. A small contact ring and warning mark appear, the phosphor becomes amber, and the shot holds. The measured trace, MEASURED / FORECAST / NOW, threshold and horizon ticks remain in place. HISTORICAL REPLAY / 27 DEC 2022 stays visible: no live forecast, transmitted warning or Seattle response-agent connection. The native 80% quantile range is not a calibrated storm-coverage guarantee

No new inference, fine-tuning, city export, Higgsfield or assembly. This is a new **four-second / 96-native-frame** shot at 24 fps, rather than an eight-second render retimed. Native 1920×1080, 128 full Cycles samples and the previous physical CRT/glass/room/camera look are retained. Delivery encodes the hash-verified native PNG sequence to 1920×1080/60 fps H.264/yuv420p, no audio, without spatial scaling

```sh
PYTHONDONTWRITEBYTECODE=1 uv run --no-project --python 3.11 --with 'bpy==4.5.17' --with pillow python \
  film/scenes/opening-forecast/prepare_d.py --out /absolute/fresh-d-bundle
PYTHONDONTWRITEBYTECODE=1 uv run --with modal modal run film/modal_render/app.py \
  --scene opening-forecast-crt-d --script /absolute/fresh-d-bundle/farm_adapter_d.py \
  --assets /absolute/fresh-d-bundle --frames 1-96 --width 1920 --height 1080 \
  --samples 128 --fps 24 --containers 4 --timeout 900 --max-cost 4.93 \
  --out /absolute/fresh-d-result
PYTHONDONTWRITEBYTECODE=1 uv run --no-project --python 3.11 --with 'bpy==4.5.17' --with pillow python \
  film/scenes/opening-forecast/finish_d.py --source /absolute/fresh-d-result --bundle /absolute/fresh-d-bundle
PYTHONDONTWRITEBYTECODE=1 uv run --no-project --python 3.11 --with 'bpy==4.5.17' --with pillow python \
  -m unittest discover -s film/scenes/opening-forecast -p 'test_variant_*.py' -v
```

Three sparse native 1080p/64-sample proofs (measured, band before contact, amber warning) were inspected before the full render. Eight scene checks include an actual raster comparison of the measured-water region at 1 s and 2 s, allowing at most one brightness level of flicker/rounding, plus source integrity, causality, true quantiles, exact first crossing and fixed bounds. C's three Downloads retimes were rechecked against their earlier hashes. Local D receipts and stills live under the same scene output directory with `d-` prefixes; the primary delivery is `Downloads/film-v4-previews/1-forecast-crt-D-4s.mp4`

The farm requests H100. Two proof workers received H200 hardware, recorded transparently in their receipts; Modal documents [automatic H100-to-H200 upgrades at the same requested GPU cost](https://modal.com/docs/guide/gpu#automatic-upgrades-to-h200s). D's verifier therefore accepts H100 or H200 with the checked native dimensions/samples/hashes and OptiX/CUDA backend. It does not relabel the observed hardware or change the per-job ceiling

D delivered **4.000 seconds / 240 frames / 1,678,953 bytes**, 1920×1080/60 fps H.264/yuv420p with no audio and **zero full-decode errors**. All **96 native 1080p/128-sample PNGs** passed SHA-256/dimension checks; all four final workers report H100/OptiX. The final encoded contact sheet and native-size warning frame were visually inspected. Downloads copy hash matches the scene output, and C's three previous Downloads file hashes remain unchanged

Both D apps are **stopped with zero tasks**. Provisional visible own app metering is **$1.04314743**; workspace after is **$65.60528976 metered / $0 billed**, before $64.22534598, including peers/lag/adjustments. Combined configured proof/final compute ceilings are $6.1555, excluding builds/storage/transfer; the $170 credit-only hackathon cap remains unchanged. Full raw before/after/app reports, actual hardware, output hashes and source receipts stay under local `d-audit/`

`make check -o twin-data` completed **752 Python tests (3 skips), 173 frontend tests (0 failures), 4,912 used receipt values (0 errors)** and the 1,854-module production build after rebase. The newly added receipt-index gate also verifies **1,024 records / four generated files / zero stale**: three derived index files were canonically refreshed for the newer upstream README's own-data record; raw records and boundary preview are unchanged. Ignored generated data was privately APFS-cloned and only its copied receipt table refreshed canonically; no city export or primary-cache change. Eight additional scene tests, scene Ruff/whitespace, three native proof hashes and the final native-frame/decode checks passed
