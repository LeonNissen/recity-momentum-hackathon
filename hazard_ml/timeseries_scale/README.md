# Larger time-series models for Seattle and regional BPA energy (#i75)

Felix asked to use larger open-source models, larger GPUs and more parallel compute, and to inspect actual forecast curves in the webapp. This experiment fine-tunes **four 119,477,664-parameter Chronos-2 models** on four concurrent **NVIDIA H100 80 GB HBM3** containers. Each completes **1,000 optimiser steps**. It compares them against newly fitted LightGBM baselines and fixed zero-shot Chronos-2, Chronos-3-base (publisher: 473M parameters) and **Chronos-3-large (measured: 1,507,479,406 parameters)**.

Chronos-3 is used **zero-shot only**: the official implementation explicitly does not support fine-tuning. Its large parameter count is not a claim that this project trained a 1.5B model. The source [Chronos repository](https://github.com/amazon-science/chronos-forecasting), [Chronos-2 weights](https://huggingface.co/amazon/chronos-2), [Chronos-3-base](https://huggingface.co/amazon/chronos-3-base) and [Chronos-3-large](https://huggingface.co/amazon/chronos-3-large) declare Apache-2.0. Exact pinned revisions are recorded in `protocol.json` and `aux_protocol.json`.

## Data, temporal split and causality

The earlier experiment's 2024–2025 test is now development evidence. This new run uses **2026-01-01 through 2026-10-31** as a new final temporal holdout. It was not scored until all validation-based selection was frozen.

| Study | Train | Validation | Fresh final test | Reference |
|---|---|---|---|---|
| Seattle water level | 2016–2024, 2015 tide warm-up | 2025 | January–October 2026 | NOAA verified hourly heights, station 9447130, metres MSL |
| Regional load | 2023–2024 | 2025 | January–October 2026 | BPA measured balancing-authority SCADA MW |
| Regional solar | 2023–2024 | 2025 | January–October 2026 | BPA measured balancing-authority SCADA MW |

Wind and pressure are past observations at NOAA **9444900 Port Townsend**, a regional coastal input, not a Seattle-local meteorological sensor. BPA is a regional energy benchmark, **not Seattle City Light or a neighbourhood's measured consumption**. Sources, units, missingness, response flags and checksums are in `data/manifest.json`; data interpretation and public federal-source licence limitations are inherited from [the earlier experiment](../timeseries/README.md). Source retrieval and preparation ran on Modal CPU, fetching **11,552,623 new source bytes**; prepared exact split CSVs are retained locally, while raw responses/workbook and weights remain in the Volume.

All measured inputs end at **origin − 1 hour**. The history contains 512 hourly steps. Forecast length is 25: output index 0 is the unobserved origin hour, and output indices **1, 6 and 24** correspond to the reported horizons. Only harmonic tide and deterministic calendar features are supplied as known future covariates. Future observed weather/reanalysis is never passed as an available forecast. Cross-origin batch learning is explicitly disabled (`cross_learning=False`) for every model, so a later forecast's historical observations cannot leak into an earlier forecast through joint attention.

Water targets are the residual after the existing 36-constituent tide fit; that fit uses the preceding 366 days at each year start. The known tide/mean is added back for evaluation and plotted water levels. Training items stay within calendar years, and evaluation origins whose 24-hour target crosses a year boundary are discarded. Energy targets are raw measured MW; solar outputs are clipped at zero. Thirteen year-items are sampled jointly: nine water years plus two load and two solar years. Every third UTC hour is evaluated, requiring finite references at all three horizons, at least 90% finite target context and available fixed seasonal references. Each study uses one identical complete cohort for every model.

This remains a **retrospective hindcast on quality-controlled source data**. Publication latency/revisions were not reconstructed, the water datum is not tied to the twin DEM, and low water-level error is not a validated flood-extent or evacuation-warning score. NOAA's reference product includes inferred/flagged values, preserved in source QC counts. The Chronos-3 publisher states a **2025-01-15 pretraining cutoff**; this is attributed, not independently audited. Older Seattle/BPA pretraining overlap is unknown, and no original-pretraining geographic blindness is claimed. The 2026 holdout is untouched by this project's model-selection pipeline.

## Frozen training and selection

Four full Chronos-2 fine-tunes use seeds 0/1 × learning rates 1e-6/1e-5, batch size 256 counting target/covariate series, context 512 and 1,000 steps. All parameters are updated, using the upstream GPU mixed-precision training path. Model choice is based on complete rolling 2025 validation, not only the final window of each annual series. One checkpoint is chosen per study by mean validation MAE over 1/6/24 hours, with fixed tie-breaking. Water selects seed 0 / 1e-5; load and solar select seed 1 / 1e-5. Twenty-seven LightGBM fits (three leaf counts × three horizons × three studies) use the same new train/validation years, with validation selection per study/horizon.

All four neural trials completed; their step counts, measured parameter counts, validation metrics and checkpoint hashes are retained. `results/selection.json` freezes the choices before final scoring. The separately immutable auxiliary protocol registers the 1.5B zero-shot comparator before any 2026 quality result; it does not alter the already-running primary matrix's protocol hash. Fixed comparators remain reported regardless of whether they win or lose.

| Artifact | SHA-256 |
|---|---|
| Primary protocol | `3922b5daa74c2f58cc494e9e4ef1754ce4ade9cd2dc9f5a07f781eca5d7127c9` |
| Auxiliary 1.5B protocol | `0ecf3eef7c407cd100e6ba12040d9f475dbed1e3208d98419d02cbce39ce8bc6` |
| Prepared split manifest | `405d24fc28195758bb2ba4a88a4bcbd09440a302fc8a1f20fd42889ceeef2727` |
| Frozen model selection | `be86b67f4d5b6ecc8027b97eb0291d365e7dd83290d455babccd1269d5f79e01` |

Final evaluation is partitioned by study: three primary tasks and three auxiliary tasks, each with its own exclusive once-only marker written **before** the first fresh-test read. No retries, model reselection or threshold tuning followed final-test results.

## Fresh 2026 measurements

Water-level **MAE in centimetres**, same 2,424 forecast origins for every model/horizon:

| Model | 1 h | 6 h | 24 h |
|---|---:|---:|---:|
| Refit LightGBM | 2.040 | 3.965 | 4.746 |
| Chronos-2 zero-shot | 2.849 | 4.107 | 5.254 |
| **Chronos-2 fine-tuned here** | **1.881** | **2.866** | **4.496** |
| Chronos-3-base zero-shot | 2.147 | 3.453 | 4.763 |
| Chronos-3-large zero-shot | 2.079 | 3.425 | 4.757 |

BPA regional load **MAE in MW**, same 2,407 origins:

| Model | 1 h | 6 h | 24 h |
|---|---:|---:|---:|
| Refit LightGBM | 92.04 | 245.09 | 228.82 |
| Chronos-2 zero-shot | 70.21 | 163.37 | 219.31 |
| Chronos-2 fine-tuned here | 65.39 | 143.81 | 198.88 |
| Chronos-3-base zero-shot | 54.93 | 136.85 | 194.28 |
| **Chronos-3-large zero-shot** | **54.17** | **132.86** | **193.61** |

BPA regional solar **MAE in MW**, same 2,399 origins:

| Model | 1 h | 6 h | 24 h |
|---|---:|---:|---:|
| Refit LightGBM | 35.68 | 97.48 | 39.53 |
| Chronos-2 zero-shot | 16.79 | 24.03 | 27.13 |
| Chronos-2 fine-tuned here | 16.31 | 22.76 | 26.95 |
| Chronos-3-base zero-shot | **15.07** | 22.59 | 25.89 |
| Chronos-3-large zero-shot | 15.17 | **22.03** | **25.24** |

The fine-tuned 119M model wins this water-level comparison; the larger zero-shot model wins load, and solar has mixed horizon winners. These are model comparisons on fixed cohorts, not a test-driven replacement of the validation-selected checkpoint.

`results/curves.json` contains **all 108,450 model/origin/horizon forecasts**, with explicit origin and target UTC timestamps, actual reference values and all five models. No downsampling or error filtering is applied to this artifact. Its source CSV hashes, exact cohort/reference equality, finite values and every reported MAE were independently checked during export. Repeated horizons/models share observations; this count is not independent events. The webapp can display the actual curves without rerunning a model. The schema is `studies → study → horizons → horizon → {origin_utc, target_utc, actual, models}`, plus receipt hashes. Water curves are in **metres MSL**, even though the error table above is in centimetres.

## Runtime, cost and bounds

| Stage | Entrypoint wall seconds |
|---|---:|
| Direct cloud data preparation | 34.266 |
| 2-step fit / finite prediction / throughput smoke | 31.740 |
| Four concurrent H100 fine-tunes + 27 CPU baseline fits (at most six parallel) | **104.882** |
| Validation selection and integrity check | 29.759 |
| 1.5B finite prediction / throughput smoke | 51.013 |
| Three primary final study tasks | 131.595 |
| Three auxiliary 1.5B final study tasks | 125.643 |

The two final groups ran concurrently. The timed primary evaluation segments took 28.59–48.57 seconds, **excluding the checkpoint-integrity reads performed before that timer starts**; auxiliary timed segments took 12.30–32.14 seconds. Use the full entrypoint wall times above for end-to-end comparisons. Those entrypoint timings exclude initial image builds/app setup; app created/stopped timestamps are also retained. Smoke runs are **INCONCLUSIVE for quality**. Measured 100-validation-origin inference checks completed for each study/model before final evaluation; no fresh-test performance was used to choose the workload.

The 19:46 PT audit showed **$0.95052094 visible app metering** across all seven apps, with every app **stopped and zero tasks**. This is provisional; recent compute intervals, storage and transfer can lag. Workspace totals were **$17.17 metered / $0 billed**, covered by credits, and include other experiments. Receipt rows and app states are in `results/execution_audit.json`.

This study stayed inside its $20 planning allocation within the current overall round budget. Four training H100 containers each have a 1,800-second timeout, no automatic retries, eight CPU cores and 16 GiB RAM. Final primary/auxiliary functions each allow at most three concurrent H100 containers with a 600-second timeout and no retries. CPU baselines have their own 600-second bounds. No account limit or payment setting was changed, and no deployment was created.

## Reproduce and inspect

```bash
uv run --project response_agent python -m unittest hazard_ml.timeseries_scale.test_scale
modal run hazard_ml/timeseries_scale/modal_job.py --run-id your-new-id --stage prepare
modal run hazard_ml/timeseries_scale/modal_job.py --run-id your-new-id --stage preflight
modal run hazard_ml/timeseries_scale/modal_job.py --run-id your-new-id --stage train
modal run hazard_ml/timeseries_scale/modal_job.py --run-id your-new-id --stage select
modal run hazard_ml/timeseries_scale/modal_job.py --run-id your-new-id --stage aux_preflight
modal run hazard_ml/timeseries_scale/modal_job.py --run-id your-new-id --stage final
modal run hazard_ml/timeseries_scale/modal_job.py --run-id your-new-id --stage aux_final
uv run --project response_agent python -m hazard_ml.timeseries_scale.fetch your-new-id
```

Preparation/upload is one-time setup and refuses existing inputs; omit that step when reusing the existing frozen Volume. Choose a fresh local results directory with `--results` for every subsequent command, rather than replacing the committed frozen selection. A changed dataset/protocol requires a separate Volume/run. The saved Volume is **`momentum-seattle-timeseries-scale-v1`**, run **`chronos-scale-20261205-v1`**. Trial checkpoints and original validation CSVs remain at `runs/<run-id>/trials/<trial>/`; final CSVs and once-only markers are retained locally. Selected checkpoints have exact directory hashes in the selection: water `a648174a86050279913810c03e49542ffb14a214d0c7bf2efa8e5921e4056408`; load/solar `7f0eda141419ece86cb5371465a292770dbdf60fb864b77e58a944ec3936d76d`.

Large neural weights remain in the Volume, outside git. To retrieve a checkpoint, first create an ignored local destination directory, then use `modal volume get` for that trial's `checkpoint/` contents and verify the directory hash using `train.directory_sha`. All package versions are exported from the frozen `response_agent/uv.lock`. Six regression/isolation tests check past-only covariates, exact forecast-hour indexing, disabled cross-origin learning, year boundaries, exclusion of validation from training items, remote import paths and one-time final guards. Ruff also passes.
