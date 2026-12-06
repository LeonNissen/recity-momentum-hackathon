# Running a job on Modal

**Current hackathon cap: $250 metered total, credits only; billed cost must remain $0.00.** Felix, 6 December 11:27 PT, typed in the master session and relayed directly here: "cost lkmit ist augehoben. kansnt so ivel machen wie willst. nur max level also sdie 250$ als level". This supersedes the previous $170 total and the master's $60 cloud-job allocation; older experiment receipts below remain historical. The current recorder stops its own work at $235 visible workspace metering to retain $15 for lag; this is an operational stop, never an account-limit change. Never enter payment data, change an account limit or leave a deployment running. Every function has a timeout; this film farm uses zero automatic retries. Check workspace metering before/after and distinguish own app receipts from workspace-wide usage and billing lag

## Shared film render farm (#i181)

The separately authorised 6 December 11:09 PT two-minute HQ twin recording uses the [full-detail WebGL recorder](../film/modal_render/README.md#full-detail-twin-recording-i222-6-december-1109-pt), not Blender: all original detail tiles retained, native 3840×2160 screenshots downsampled to 1080p, exact frame-local train clock, bounded ephemeral H100-request workers. Preserve the delivered original movie; accept the old/new 0:06 proof before the full run and verify the complete new file before handing it over. Same $170 hackathon-wide cap, zero retries and stopped own apps

The scene-independent renderer is [`film/modal_render/app.py`](../film/modal_render/app.py), app `momentum-film-render`, Volume `momentum-film-render-v1`. Use the [command and shared look guide](../film/modal_render/README.md) for packed Blender 4.5 scenes or `build_scene(job)` scripts, full-resolution PNGs/MP4, up to four H100 frame batches, 60–1200-second timeouts and zero automatic retries. No deployment or payment/account-limit change is involved. The CLI checks a specified compute ceiling before submitting work; all scene allocations share Felix's current $170 hackathon cap

Shared GLBs are content-addressed and uploaded only once per hash; old export `33cb8543…e2d5` is retained as a historical input and must not be labelled the newest model after the #i179/#i182 changes. Every final shot must record the actual current export revision and source hash. `look.apply(...)` supplies dielectric wave/reflection water, pixel filtering and 64+ samples, AgX contrast/saturation, soft shadows/indirect light/haze, near-camera smoothing or fuller downloaded trees, and a georeferenced regional DEM with Olympics west, Cascades east and Rainier southeast. No hazard calculation or scored model data is changed

Initial transport smoke, 6 December: one 960×540/16-sample frame rendered on observed NVIDIA H100 80GB HBM3 / OptiX, Blender 4.5.17; 444.648s wall and 430.415s first-frame time including kernel compilation. This smoke was **visually rejected** for missing character textures and bright sky and is not final quality evidence. Missing unpacked image paths now fail before rendering. A separate actual 32×32/128-sample Blender node-graph render verified the look's API and terrain construction; it is likewise no film-quality claim. Proof outputs and billing receipts belong under `runs/film/v4-scenes/modal-proof/`

The subsequent native 1080p/128-sample wide took 81.359s wall; three storm stills took 71.881s. The 84-frame / 24fps / 3.5s storm look proof completed across four actual H100s in 663.372s wall, with 84 distinct rendered-image hashes and zero full-video decode errors. `clip-native.mp4` uses an exact image-sequence timebase. Snapshot 1788abd9/GLB `55205c…face0` was byte-identical to the producer's supplied current export at preparation, but #i134 (`7f1a51f7`) subsequently changed plan inputs: these outputs are explicitly look/camera proofs, and final frames must wait for the prompt-reveal producer's single new canonical export. All source hashes and raw timings are in the [farm guide](../film/modal_render/README.md) and local receipts

The supplied revised-plan producer `0f29bc5e` was then used for a new 1920×1080/64-full-sample/84-frame storm clip, completed in 430.049s wall; exact 24fps/3.5s, all84frame hashes distinct, no audio and zero decode errors. Felix handed video to Florian while that job was running; it finished, and no new render started afterward. At the final audit all24explicit own app IDs were stopped/zero tasks, with **$6.20158616 displayed provisional own charges**; workspace baseline **$43.96** and latest **$55.47 metered/$0.00 billed**, including peers and reporting lag. Raw current-day resource rows, app states and source/frame/video receipts remain at `runs/film/v4-scenes/modal-proof/execution-audit.json` and adjacent files. Reporting can lag; this is not a final invoice. The shared guide and three small tracked start/look references are on main for Florian; no deployment, account-limit or payment change occurred

Modal runs Python functions in containers in its cloud, with a GPU when asked. We have $250 of hackathon credits there ([credits.md](credits.md), ticket #i8). It is the place for the bonus model training and for film rendering that needs a GPU. The current GPU availability on fwork could not be checked because SSH was unreachable on 5 December; fwork-compute.md contains the earlier description.

State on 5 December 2026, after 17:04 PT: set up on Felix's Mac, workspace `felix-95`. CPU and Tesla T4 jobs run. An earlier statically declared T4 smoke test was refused with "Please add a payment method to use T4 GPU functions"; a dynamically requested T4 then ran. Felix shared that support said at 16:57 PT that it should be fixed, and a new direct T4 smoke test succeeded at about 17:04 PT. The reason for the earlier difference is unverified.

## Set up a machine

```bash
uv tool install modal      # CLI and Python package, version 1.7.0 here
modal setup                # opens a browser page, "Authorize" writes the token to ~/.modal.toml
modal token info           # shows the workspace the token belongs to
```

`modal setup` opens the default browser. To get only the URL printed, run `BROWSER=true modal token new` and open the printed link in the browser that is signed in to Modal.

The token lives in `~/.modal.toml` and never goes into git ([SEC-1]). On a machine without a browser (fwork, CI) set `MODAL_TOKEN_ID` and `MODAL_TOKEN_SECRET` in `.env` instead; they take precedence over the file. Create such a token at modal.com under Settings, API tokens.

## A test job

```python
# gpu_smoke.py
import modal

app = modal.App("gpu-smoke-test")


@app.function(gpu="T4", timeout=120)
def nvidia_smi() -> str:
    import subprocess

    return subprocess.check_output(["nvidia-smi"], text=True)


@app.local_entrypoint()
def main():
    print(nvidia_smi.remote())
```

```bash
modal run gpu_smoke.py
```

`gpu=` takes a type such as `"T4"`, `"L4"`, `"A10"`, `"A100"`, `"H100"`, `"any"` (any of L4, A10, T4) or a list in order of preference. Without `gpu=` the function runs on CPU. Python packages go into the image: `modal.Image.debian_slim().pip_install("torch")`, passed as `@app.function(image=...)`. Current API: Modal docs through Context7, library `/websites/modal`.

Measured on 5 December:

| Job | Result |
|---|---|
| The script above, T4 | Refused after 2 s: "Please add a payment method to use T4 GPU functions". Nothing spent |
| The same function without `gpu=`, running `nproc` | Ran, 6.1 s wall time from `modal run` to the result. Cost not yet shown in the dashboard |

Update 5 December: the training app's dynamically requested `function.with_options(gpu="T4")` ran on a Tesla T4, and a later direct `@app.function(gpu="T4")` test succeeded as well. The two-step training smoke run on a 256 × 256 Hamburg crop took 19.1 s end to end (4.24 s in training and prediction), and used Lisbon for training. This is a pipeline check, **not a model benchmark**.

## Bonus model backtest

`bonus_model/modal_train.py` runs the original RGB U-Net from `train.py`, not the experimental pretrained encoder. On `momentum-bonus-model-v1`, the existing manifest, all 24 image clips and 16 label/hazard grids are under `input/`. A CPU function checked the SHA-256 in the manifest for all 24 clips and opened all 16 grids on 5 December. The grids are needed separately from `bonus_model/data/` because the manifest references `data/toolkit/`.

For a fresh volume, choose a unique name and prepare its inputs from the repository root:

```bash
export MOMENTUM_MODAL_VOLUME=momentum-bonus-model-your-unique-name
modal volume create "$MOMENTUM_MODAL_VOLUME"
uv run --project bonus_model python bonus_model/modal_upload.py  # dry run; checks files and scene hashes
uv run --project bonus_model python bonus_model/modal_upload.py --execute
modal run bonus_model/modal_train.py --run-id validate-unique --validate-only
```

The helper lists every file in `bonus_model/data/` and the label and hazard grids referenced by the manifest, preserving their repository-relative paths under `input/`. On 5 December its dry run listed 41 files: 24 scene hashes checked, 16 grids, and the manifest, totalling 52,717,749 bytes. It never uses `--force`; an existing remote path stops the upload instead of overwriting it. A failed upload may leave earlier files in the new volume; choose another new name rather than forcing an overwrite. `MOMENTUM_MODAL_VOLUME` also selects the volume for training, auditing and fetching; omit it to use `momentum-bonus-model-v1`.

```bash
# Tiny CPU exercise, not a performance result; run IDs must be new
modal run bonus_model/modal_train.py --run-id cpu-smoke-unique
# Check uploaded inputs and scene checksums
modal run bonus_model/modal_train.py --run-id validate-unique --validate-only
# After GPU access is verified: 8 held-out cities × 3 random seeds
modal run bonus_model/modal_train.py --run-id rgb-unet-unique --gpu --no-smoke --seeds 3
# Pull one seed into a NEW directory without touching the demo
uv run --project bonus_model python bonus_model/modal_fetch.py rgb-unet-unique 0 bonus_model/results/modal-run/seed0
```

The CPU smoke actually completed in 18.1 s end to end (3.04 s training and prediction) with 65,536 held-out cells. Metrics, a three-band 256 × 256 GeoTIFF and a model state were retrieved and inspected; two steps are insufficient to assess quality. `modal_fetch.py` also retrieved its metrics and raster successfully.

The full run trains on the 2021 scene of the other seven cities for 1,500 steps per fold and scores the held-out city's 2018, 2021 and 2025 images against WorldCover 2021. All runs use the original batch of 24 and separate seeds. Up to eight T4 containers run in parallel; each has a 30-minute timeout and one retry. Each fold writes its own checkpoint, results and rasters under `runs/<run-id>/<city>-seed<n>/`. Once all folds complete, the assembler writes `seed<n>/metrics.json` and `seed<n>/pred/` in the layout used by the twin. The old gradient-boosted baseline scores in the assembled metrics are copied from the original run after matching cell counts; they are not rerun. The default production outputs are never overwritten: inspect the results before deliberately installing any into `bonus_model/results/`.

The 5 December run `rgb-unet-3seeds-20261205` completed all 24 folds in **660.0 s wall time** on Tesla T4. Each fold took 195.95–202.36 s for training and prediction; `audit.json` checks each fold's steps, seed, device, batch and held-out training-city list. All 72 prediction rasters and three seed metric files were downloaded to `bonus_model/results/modal-rgb-unet-20261205/`. Per seed, the same 22,166,511 held-out cells yielded accuracy 0.8561 / 0.8582 / 0.8576, built F1 0.8719 / 0.8719 / 0.8730 and bare IoU 0.0246 / 0.0181 / 0.0224. The original Mac result on the same cells was 0.8579 / 0.8726 / 0.0247. The three seeds score the same images and are repeated training runs, not independent test samples. None resolves the bare-ground limitation; no new set of 10 finds has been reviewed.

The 24 checkpoints remain in the Volume at `runs/rgb-unet-3seeds-20261205/<city>-seed<n>/model.pt`. For example, retrieve one without replacing local model weights:

```bash
modal volume get momentum-bonus-model-v1 runs/rgb-unet-3seeds-20261205/lisbon-seed0/model.pt /tmp/lisbon-modal-seed0.pt
uv run --project bonus_model python bonus_model/modal_audit.py rgb-unet-3seeds-20261205 /tmp/modal-audit-new.json
uv run --project bonus_model python bonus_model/modal_report.py bonus_model/results/modal-rgb-unet-20261205
```

At the 17:03 PT billing query, the Modal per-app report showed **$1.16** metered for this training app, while the workspace's month-to-date summary showed **$1.70** metered, covered by credits, and **$0.00** billed. The report can lag, so these are the amounts visible at that time, not a guaranteed final bill. `modal app list` showed the training app stopped with zero tasks.

On 5 December, `modal billing rates` reported T4 $0.54/hour, CPU $0.0473/core-hour and memory $0.008/GiB-hour. For the default 24 jobs with 4 CPU cores and 8 GiB, 30-minute timeouts and one retry, the maximum specified function execution time implies about $19.04 in compute if every attempt uses its full timeout, excluding image builds, storage and transfer; billing rates and usage can change. This estimate is not measured spend. Check `modal billing summary` and `modal app list` during and after a run; keep the overall run near the suggested $50 cap.

## Cost

### Expanded functional-category comparison (#i55)

The separate `bonus_model/landuse/parallel_modal.py` app compares ResNet-18, ResNet-50 and ConvNeXt-Tiny, two seeds each, on the expanded fMoW crop dataset. It does not replace the Sentinel-2 U-Net or change its eight-fold comparison. The full data/split/selection protocol is in [the landuse README](../bonus_model/landuse/README.md#parallel-expansion-protocol-i55).

Dependencies come from `uv export --project bonus_model --frozen` and local training source is added to the image. Inputs and checkpoints live on `momentum-bonus-landuse-parallel-v1`; `expanded.tar.gz` is uploaded once, and pretrained weights are cached by an auditable CPU preflight. Trials extract train/validation images only, with Hugging Face offline mode. All six validation reports must cover exactly the same 600 manifest validation IDs, exclude smoke runs and declare zero test access before the selector can freeze a winner. A separate final call verifies selection/dataset/checkpoint hashes and writes a once-only marker before scoring fresh test observations, including the fixed earlier checkpoint as a same-cohort baseline.

For a fresh run ID, using the existing frozen archive and exact manifest:

```bash
modal run bonus_model/landuse/parallel_modal.py --run-id your-new-preflight --preflight
modal run bonus_model/landuse/parallel_modal.py --run-id your-new-matrix --manifest-sha 3c2548c3d08c110598d09811ab5f24f0e9a426ca314089b02e8a58dcb35ea5a7 --gpu H100 --no-smoke
```

Retrieve all six `runs/<run-id>/<model-slug>-seed<n>/validation.json` files with `modal volume get`. Then run `bonus_model/landuse/select_trial.py <local-trials-dir> --manifest bonus_model/landuse/data-expanded/manifest.json --baseline bonus_model/landuse/results/seed0/model.pt --output <new-selection.json>`, upload that frozen selection under a unique volume filename, and invoke the same app with `--final --no-smoke --selection-file <volume-selection.json> --checkpoint-file runs/<run-id>/<selected-trial>/model.pt --baseline-file baseline.pt`, the same run ID and manifest SHA. Existing selection/final results refuse replacement. Re-running a final test is not a way to tune models or cutoffs.

The first expanded matrix used six concurrent NVIDIA H100 80 GB containers and completed in 145.796 seconds end to end. Each trial has at most 20 epochs, a 1,200-second timeout, eight CPU cores and 16 GiB; the final evaluation has one container and a 300-second timeout. Automatic retries are disabled for this bounded experiment, preserving the final evaluation's once-only rule. All failed attempts are included in the audit. The planned round budget is $20, within the existing $250 workspace limit; no billing/account settings are changed. The synthetic GPU benchmark and its scope are recorded in `bonus_model/landuse/results/parallel/gpu_benchmark.json`.

ConvNeXt-Tiny seed 1 won validation (.815 accuracy / .7652 macro F1 on 600 crops). The frozen final test scored .7887 / .7302 on 568 fresh locations, versus .6972 / .6571 for the earlier fixed ResNet-18 checkpoint on those same sites. The final call took 8.3 remote / 16.442 end-to-end seconds. At the 18:20 PT audit, CPU preflight, matrix and failed pre-scoring path-guard attempt showed $0.00438 + $0.82072 + $0.01066 = **$0.83576**; the successful final app was not yet metered. This is an incomplete, provisional per-app snapshot, not a final round cost. Workspace month-to-date showed **$2.62 metered, $0.00 billed**, covered by credits; recent compute, benchmark and other charges can lag. `matrix_audit.json` and `final_audit.json` under `bonus_model/landuse/results/parallel/` preserve the receipt rows and stopped states: all four preflight/matrix/final-attempt apps stopped with zero tasks. Benchmark attempts are recorded separately in `gpu_benchmark.json`. The failed path-guard attempt is INCONCLUSIVE for quality; it scored no final observations. No trained model or cutoff changed before the corrected one-time evaluation.

The dashboard shows spend under Settings, Usage & billing. The workspace has a usage limit of $250, "Set by Modal"; adding a payment method allows raising it, which nobody does without Felix ([AUTO-2]). Stop what you start: `modal app list`, `modal app stop <name>`. A `modal run` job ends with the command; a `modal deploy` stays up.

### Rendering the 3D model (#i62)

`tools/model3d/modal_app.py` (app `momentum-model3d`, volume `momentum-model3d-v1`) renders the Blender scene of Seattle with Cycles. The image is `debian_slim` with `xorg`, `libxkbcommon0` and `bpy==4.5.17` from PyPI; OptiX ran on T4, L4, A10, L40S, A100 and H100. One 1080p frame at 128 samples takes 16.2 s on an L40S and 18.9 s on an H100, whose first frame in a container took 497 s; use L40S or A10. A 5-second 1080p shot (120 frames, six L40S) took 460.7 s wall. `modal billing report` at 20:00 PT on 5 December showed $3.59 for this app, benchmark included; the report can lag. Commands, timings and the GPU table: [model3d.md](model3d.md).

## A teammate's own credits

Credits are per Modal workspace, so each teammate needs an own account and an own redemption:

1. Sign up at modal.com/signup. It offers GitHub, Google or SSO, no email and password
2. Read the workspace name at the top left of modal.com/apps (case sensitive)
3. Open the Modal credit form from the Discord announcements channel (post of 5 December; the link carries the code, so it is not in this repo). Fill in name, contact email, the workspace name and what you are working on, and submit
4. The page answers "We're processing your credit redemption now"; for Felix the $250 showed up within about a minute, as a grant named "TUM.ai SF Hackathon", valid until 31 December 2027
5. Set up the machine as above

Whether one code works for several people is not known; it worked once, for Felix.

## Seattle disaster ML experiments (#i61)

Felix chose Seattle and authorised training the five proposed uses. The latest instruction caps this round at **$80**, superseding the initial $20 planning amount and subsequent broader usage instruction. [The suite README](../hazard_ml/README.md) links each frozen dataset, upstream open-source repository, source/reference limitations and reproduction command. The existing account limit remains unchanged. `hazard_ml/budget.json` reserves per-study allocations plus billing-lag headroom; no deployment or payment/account change is used.

Four radar and four damage trials ran on NVIDIA H100 80 GB containers; 36 water/energy and six heat trials ran on CPU. Their matrix entrypoint clocks were respectively 40.832 /57.339 /24.988 /13.879 seconds, excluding some preparation/build time. Water with past regional wind/pressure improves on the gauge-only model in the same 2024–2025 Seattle holdout; radar water improves on its VH baseline in Bolivia. Damage and spatial heat fail their fixed comparisons and are not promoted; solar is mixed. These are separate targets/cohorts from the original .858 accuracy/.873 built-F1 Sentinel-2 model, not a replacement score.

`hazard_ml/execution_audit.json` consolidates all 14 app IDs, hardware/resource billing rows and stopped states. Displayed cost was **$0.55735**, incomplete and provisional: two failed-startup app rows were not yet metered. All14 own apps were stopped with zero tasks and no pending compute reservation. Failed remote module-path startup functions are INCONCLUSIVE for quality and included in receipts; final selections and held-out evaluations were not retuned after test results. The same results are inspectable at `/ml.html` in the existing twin, including all 15 radar triplets, all 1,074 damage before/after pairs and all 485 heat test centroids.

## Larger disaster ML run (#i75), completed 5 December

The **$80 cap covers the complete current run, including #i61, #i75, failed starts and pending charges**. The initial `hazard_ml/budget.json` is a historical allocation; final scale planning allocated $35 damage, $20 radar and $20 time-series, leaving the remainder for initial work and billing lag. There were no deployments, payment changes or account-limit changes. Training and final evaluation use bounded ephemeral `modal run` functions, explicit timeouts/container limits and no automatic retries; exact commands and resources are in the linked experiment READMEs.

| Run / reproduction | Observed GPU and completed work | Matrix wall time from local entrypoint | Fresh result |
|---|---|---:|---|
| [Time-series](../hazard_ml/timeseries_scale/README.md) | Four concurrent H100 80 GB; four full 119.5M Chronos-2 fine-tunes × 1,000 steps, 27 CPU LightGBM fits, fixed pretrained Chronos-2 and 473M/1.5B Chronos-3 comparisons | **104.882 s** neural matrix | Jan–Oct 2026: water MAE **1.881/2.866/4.496 cm** vs refit LightGBM **2.040/3.965/4.746**, 2,424 origins at 1/6/24 h; load and solar comparisons use 2,407/2,399 identical origins per model |
| [Radar](../hazard_ml/flood_scale/README.md) | Four H100 80 GB trials: 51.5M ResNet101 U-Net / 26.7M ResNet50 DeepLabV3+, two seeds each | **148.750 s** | 233 independent-footprint STURM tiles, 3,817,472 valid pixels: selected larger water IoU **.2723** vs fixed original **.5199** and VH threshold **.4917**; keep original prototype |
| [Damage](../hazard_ml/damage_scale/README.md) | Eight observed H200 containers (143,771 MiB); ResNet50 post/paired, ConvNeXt-Base paired and Swin-Base paired × two seeds; fourteen additional source shards | **509.238 s** | 4,145 fresh source-tile regions: Swin macro F1 **.3258** vs fixed old post **.2712**, paired **.2435**; any-damage precision **.2155**, recall **.7529**, not operationally reliable |

These are different final cohorts from #i61; earlier scores remain frozen, not replaced. Chronos-3-large is **zero-shot only, not a 1.5B model trained here**. Selected damage Swin is the **epoch 1 head-only warmup checkpoint**; later encoder fine-tuning lost validation. Radar reference/SAR timestamps differ by >48 h on 103/233 tiles, with unresolved physical meaning. Damage reuses earlier Palu/Mexico event families on new tiles and lacks proven geographic buffers. No image result establishes Seattle transfer. Heat remains the original negative result.

The complete [fresh comparisons and limitations](../hazard_ml/README.md) include every model/horizon. Only past observed weather is used; NOAA/BPA publication latency is not reconstructed. BPA is regional, not Seattle City Light; pretrained corpus overlap is unknown. The Chronos-3 publisher's January 2025 cutoff is attributed, not independently audited. Selection was frozen before the new final references were scored. Time-series final primary/auxiliary groups took **131.595/125.643 s**, radar final **56.756 s**, damage final **58.975 s** from local entrypoints; preparation/image builds are separate, and concurrent clocks are not additive elapsed time.

The prior #i61/#i75 [scale execution audit](../hazard_ml/scale_execution_audit.json), queried **2026-12-06 03:59:35 UTC**, records **34 apps stopped with zero tasks**, **$6.90063721 displayed PROVISIONAL cost** and **three unmetered failed starts**. Lagging rows, storage and transfer can change the bill; the displayed amount is not a guaranteed final invoice, and workspace-wide usage includes other chats. The initial $0.55735 receipt is retained as its historical snapshot. The #i108-inclusive whole-round audit below supersedes this older scope.

`/ml.html` now retains the original evidence and offers larger-run radar/damage galleries plus interactive saved **water/load/solar measurement, prediction and error curves**. Select initial versus 2026 cohort, 1/6/24 h horizon, UTC date/window and displayed models; inspect real origin/target timestamps rather than a synthetic demonstration.

## Real Seattle extreme-water warning experiments (#i108)

Felix requested actual extreme-event experiments and useful decision evidence, beyond mean forecast error. [The experiment](../hazard_ml/extreme_water/README.md) separates a **post-hoc 2026 analysis** from new **pre-2022 local adaptation**: train 2016–2019, select 2020, calibrate warning margins only on 2021, replay 2022–2024. Foundation-pretraining overlap is unknown; historical raw events were already studied, so this is no blind prospective test. Learned weights remain fixed while harmonic tides refit causally on preceding observations.

Four **119,477,664-parameter Chronos-2 full fine-tunes × 1,000 steps** ran on four H100s alongside nine CPU LightGBM fits. The training-matrix entrypoint took **128.700 s**, calibration **117.842 s**, and three parallel H100 final-year calls **74.307 s** from the test entrypoint, including integrity checks and prediction retrieval. Exact stage clocks, resources, frozen revisions, checkpoint retrieval and reproduction commands are in [HISTORICAL.md](../hazard_ml/extreme_water/HISTORICAL.md).

Selection/checkpoint and 2021 calibration hashes were frozen before test files were uploaded to the v2 Volume. Initial workers physically had only 2015–2020 files; 2021 was released after selection, and 2022–2024 only after final release. [Independent release and causality audits](../hazard_ml/extreme_water/audit/history_release_audit.json) precede yearly start markers. No event-test tuning/reselection followed. Empty startup/import attempts and the two-step smoke remain **INCONCLUSIVE for quality**.

On **26,208 hourly origins per horizon**, nine complete minor episodes, calibrated six-hour advance warnings are **5/9 Chronos-2 versus 8/9 LightGBM**, with **10 versus 19 false-positive target pairs**, **3/8 versus 6/13 false alert episodes** and **30 versus 45 warning-hours**. Median 24-hour warnings are **0/9** for both; their exact forecast of the record-hour target is about **57 / 51 cm too low**. Two moderate episodes and no NOS-major episodes limit severity claims. The previously evaluated 2026 period has only one minor episode, and its one-hour forecast grid has no sampled high targets; that event/horizon is unevaluable, not a warning success.

The historical [execution audit](../hazard_ml/extreme_water/historical_results/execution_audit.json), **2026-12-06 05:34:52 UTC**, records **nine apps stopped, zero tasks**, **$1.06737014 displayed PROVISIONAL metering**, and two unmetered empty/failed starts. Configured historical compute was bounded at **$10.07288** within this ticket's **$12 additional reservation**, inside Felix's **same $80 complete-round cap** including all earlier work and pending failures. This snapshot is not a final bill; recent intervals, storage and transfer can lag. No deployment or account-limit change occurred.

The refreshed [complete-round receipt](../hazard_ml/extreme_water/execution_audit.json), **2026-12-06 05:40:32 UTC**, joins 43 explicit own app IDs for **$7.96800735 displayed PROVISIONAL metering**, including #i108, with five unmetered failed/empty apps. The current CLI lists 19 own IDs, all stopped/zero tasks; 24 older absent IDs retain prior verified stopped receipts. All own jobs ended per the latest receipts, pending compute is zero, and other chats are excluded. The exact billing interval and raw-source hashes are retained. A default `end=now` daily-full-interval query returned no rows and was rejected; the retained query includes the current UTC day without projecting future spend. Storage/transfer and lagging intervals remain provisional.

`/ml.html` → **Extreme water** shows real event plots, peak/whole-episode focus and full-size images, all models, threshold/policy/horizon controls, exact counts, missing sampling coverage and assumed preparation-time readiness. Current NOS thresholds are retrospectively applied; NWS thresholds differ. Gauge warnings alone support no physical inundation, evacuation or avoided-damage conclusion, and this ticket does not change the response-agent chain.
