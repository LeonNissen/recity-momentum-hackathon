# Historical Seattle water-level adaptation and warning inputs (#i108)

This is a **retrospective, locally time-separated experiment**, not a newly discovered blind test. The December 2022 record event was present in our earlier Chronos-2 training data. Here the learned forecast checkpoints train only on **2016–2019**, select on **2020**, reserve **2021 for warning-margin calibration**, and replay **2022–2024**. The source periods were already studied, and overlap with the foundation model's original pretraining corpus is unknown. No claim of foundation-level blindness is made.

## Source and temporal separation

The source is the existing hash-frozen `timeseries_scale/data/water_train.csv.gz`: NOAA Seattle gauge **9447130**, hourly metres relative to **MSL**, with past regional Port Townsend 9444900 wind/pressure observations. Quality-controlled observations are retrospective; publication latency and subsequent revisions are not reconstructed. Future measured weather is never supplied as a known forecast.

An independent source check found all 24 hours on **27 December 2022**, with an hourly maximum **2.570 m MSL at 17:00 UTC**. The source check stays in local `historical_data/source_record_check.json`, outside the uploaded worker manifest. `historical_data/manifest.json` retains the original source/manifest hashes and exact yearly observation hashes/counts.

Workers use a fresh Modal Volume, **`momentum-seattle-extreme-water-v2`**. Initially it receives only yearly CSVs **2015–2020**; 2015 warms the tide fit. Selection code cannot read 2021 or later year files because they are not present. Only after frozen model selection is 2021 uploaded. Test files 2022–2024 are released only after the parent's event protocol, calibration artifact and selected-model hashes are frozen in `historical_results/final_release.json`.

The annual 36-constituent tide fit uses the preceding 366 days. In a 2023 or 2024 forecast it therefore uses causally available observations from the previous held-out year. The learned neural/tree checkpoints stay fixed; this is **frozen learned weights with rolling annual tide fits**, not every numerical parameter permanently fixed before 2022.

## Models and selection

Four full fine-tunes of **119,477,664-parameter Chronos-2** use seeds 0/1 × learning rates 1e-6/1e-5, each **1,000 optimiser steps**, batch 256 including covariates, context 512 and prediction length 25. The Apache-2.0 foundation checkpoint is `amazon/chronos-2`, revision `29ec3766d36d6f73f0696f85560a422f50e8498c`. Four calendar-year residual/weather/tide/calendar items supply training. No energy series or post-2019 observations enter local adaptation.

Nine LightGBM trials use leaves 15/31/63 × horizons 1/6/24 h, the same pre-2020 training years, causal weather/gauge features, 600 maximum trees and 2020-only early stopping. Neural choice minimises mean 2020 MAE across the three horizons, breaking ties by lower learning rate then seed; LightGBM is selected per horizon by 2020 MAE, then fewer leaves. All four complete neural and nine tree trials are required before selection. No 2021 warning calibration or 2022–2024 quality can select a model.

One common hourly cohort is used by every model within each year. History ends at **origin − 1 h**; output index 0 is the unknown origin hour, so indices **1/6/24** predict origin +1/+6/+24 h. All horizons have finite actuals/addback, a sufficiently complete 512-hour history and available latest regional weather. Origin and maximum target stay within one calendar year. `cross_learning=False` isolates forecast origins. Missing observations and excluded year-boundary pairs remain explicit limitations.

Each evaluated year exports median Chronos-2, native Chronos-2 q0.9, selected weather-LightGBM, last raw level, last residual plus known tide, and tide-only forecasts. Primary apples-to-apples warning margins are calibrated separately by the parent from **2021 only**; native neural q0.9 is supplementary. Native quantile or calibrated point coverage is not itself an event-warning guarantee.

## Artifacts and reproduction

`historical_protocol.json` freezes model/split/inference/resource rules plus exact `history.py` and `modal_job.py` source hashes and the data-manifest hash. Workers reject changed source or inputs. Each calibration/test year writes an exclusive start marker before opening that year's observations; selected checkpoint hashes are checked first. No final-test threshold tuning or reselection is permitted.

```bash
# Prepared yearly CSVs and manifest are committed; first run on a new Volume only
modal run hazard_ml/extreme_water/modal_job.py --run-id historical-pre2022-v1 --stage prepare
modal run hazard_ml/extreme_water/modal_job.py --run-id historical-pre2022-v1 --stage smoke
modal run hazard_ml/extreme_water/modal_job.py --run-id historical-pre2022-v1 --stage train
modal run hazard_ml/extreme_water/modal_job.py --run-id historical-pre2022-v1 --stage select
modal run hazard_ml/extreme_water/modal_job.py --run-id historical-pre2022-v1 --stage calibrate
# Parent freezes 2021 margins and final_release.json before this command
uv run --project response_agent --with modal==1.7.0 modal run hazard_ml/extreme_water/modal_job.py --run-id historical-pre2022-v1 --stage test
```

Completed run IDs refuse overwrite. Reproduction needs a fresh Volume/run namespace; do not overwrite this run. Large checkpoints stay on the Volume under `runs/historical-pre2022-v1/trials/<selected trial>/checkpoint/`; `historical_results/selection.json` records the exact choice and directory SHA-256. `modal volume get` retrieves a selected checkpoint into a new local destination.

The final-stage local release verifier imports the experiment helper, so its CLI needs the locked `response_agent` environment as shown. An initial invocation from the global Modal-only environment failed with missing LightGBM **before uploading test years or launching any GPU function**. It was retried with the correct environment and identical frozen source/protocol; that empty app is retained as INCONCLUSIVE in `historical_results/local_final_environment_failure.json`.

Canonical forecast files are `historical_results/selection_2020/<model>.csv.gz` and `historical_results/year-<year>/<model>.csv.gz`. Their index is `origin_utc`, with `target_h<h>_utc`, `actual_h<h>` and `prediction_h<h>` for each horizon. Every value is **metres MSL**, including q0.9. Each model/year report records file SHA-256, origin identity/count and all-horizon metrics. No error-based/event-based filtering or visual smoothing enters these CSVs.

## Compute bounds and early pipeline checks

All jobs use ephemeral `modal run`, explicit timeouts and **zero automatic retries**. Four H100 training functions and four H100 calibration/year functions each have a 900 s timeout, 8 CPU and 16 GiB; the two-step H100 smoke has 180 s. Nine tree fits have 300 s / 4 CPU / 4 GiB; CPU warmups 300 s / 4 CPU / 8 GiB; selection 180 s / 4 CPU / 4 GiB.

Current queried rates were H100 **$4.29/h**, CPU **$0.0473/core-hour**, RAM **$0.008/GiB-hour**. The complete configured historical compute bound, including three CPU warmup attempts, is **$10.07288**, leaving part of the parent's **$12** additional reservation for image builds, transfer/storage and failure headroom. The user's **$80 cap still covers the entire current round**, including previous experiments and every new failed/pending attempt. Account/payment limits are unchanged. Configured bounds are not measured spend.

One initial CPU function failed during remote module import: Modal executes its auto-uploaded module from `/root/modal_job.py`, so module-global `HERE.parents[1]` raised `IndexError`. Moving local repository-root calculation under `modal.is_local()` fixed it; the subsequent CPU warmup loaded the model successfully. Before any adaptation, a fresh v2 Volume then removed the source-record peak from the worker manifest. All old attempts are retained in receipts and are **INCONCLUSIVE for quality**. The two-step smoke is likewise a pipeline check, not a performance result.

Observed training/evaluation timings, selections, quality and stopped-app/cost receipts are recorded in `historical_results/`; warning-event results belong to the parent experiment. A water-level threshold replay alone does not establish physical inundation extent, evacuation need, structure safety or a compatible city DEM datum.

## Completed development stages

All **four H100 fine-tunes completed 1,000 steps** and all **nine CPU LightGBM fits completed**. The matrix entrypoint took **128.700 s**; individual neural functions took 83.28–88.10 s including their checkpoint hash and complete 2020 validation. The 2020 selector froze **seed 0 / learning rate 1e-5** at `2026-12-06T05:24:43.371645+00:00`. The selected checkpoint directory SHA-256 is `e846337bd0f7a204a3a86a2d601764f81e3ce8573f0b606bd0037243e107c592`. LightGBM selected 63 leaves at 1/6 h and 15 leaves at 24 h. The selection receipt SHA-256 is `11bf38294c7e4d56596ed6ac71529144ce7510991629286d54e9705371ad2db7`.

There are **8,653 common hourly origins in 2020** and **8,711 in 2021**. All six predictor outputs' saved source targets, horizon offsets, common origins, finite predictions and exact reference equality were independently checked across **312,552 predictor/origin/horizon forecasts**; these are repeated forecasts of shared observations, not independent events. Receipt: `historical_results/development_prediction_audit.json`.

2021 is **calibration evidence**, not the final event test. Its median forecast MAE in centimetres is:

| Predictor | 1 h | 6 h | 24 h |
|---|---:|---:|---:|
| Selected historical Chronos-2 | 2.158 | 3.544 | 6.554 |
| Selected historical weather-LightGBM | 2.309 | 4.513 | 6.327 |
| Tide only | 9.624 | 9.633 | 9.600 |
| Last residual + known tide | 4.562 | 9.081 | 7.248 |
| Last raw water level | 71.303 | 157.393 | 20.438 |

The one-hour observation lag means the last available measurement is two hours before a nominal +1 h target; the astronomical tide remains known ahead. All models use that same information cutoff. The 2021 evaluation function took **37.719 s after initial integrity reads**, while its entrypoint took **117.842 s**, including provisioning, integrity-read overhead and downloading the complete CSVs. Use the entrypoint clock for end-to-end comparisons. The two-step GPU smoke took 29.814 s end to end and remains INCONCLUSIVE for quality.

## Completed historical replay

The frozen selection and 2021-only warning calibration were independently audited before test release. Release SHA-256 is `f0ddbdd073b037c98525fd404c6c52de6b71150b49e58e14a03e2a0e2942c480`; selection, analysis and calibration hashes are embedded in that receipt. Three observed H100 containers evaluated 2022/2023/2024 in parallel **once**, with exclusive start markers at `05:31:21–23 UTC on 6 December` after the `05:27:35 UTC` release freeze.

The cohorts contain **8,724 / 8,734 / 8,750 hourly origins**, or **26,208 origins** total. All **471,744 predictor/origin/horizon forecasts** across the six outputs were independently checked against original year-partition references, exact horizon timestamps and common model cohorts. Receipt: `historical_results/final_prediction_audit.json`. The three-year test entrypoint took **74.307 s**, including provisioning, checkpoint integrity checks and retrieving every prediction CSV; function clocks after initial integrity reads are recorded per year.

Pooled all-hour **MAE in centimetres** over the same 26,208 origins at each horizon:

| Predictor | 1 h | 6 h | 24 h |
|---|---:|---:|---:|
| Selected historical Chronos-2 | **2.214** | **3.583** | 6.330 |
| Selected historical weather-LightGBM | 2.410 | 4.900 | **6.116** |
| Tide only | 11.138 | 11.150 | 11.157 |
| Last residual + known tide | 4.738 | 9.691 | 7.027 |
| Last raw water level | 70.751 | 158.155 | 20.773 |

These average errors do **not** establish extreme-warning quality. At the preidentified actual hourly record timestamp **27 December 2022 17:00 UTC**, the source is **2.570 m MSL**. The following are each model's forecasts **for that exact target timestamp**, issued at the named lead, not its maximum forecast elsewhere in the event window:

| Predictor | 1 h target prediction | 6 h target prediction | 24 h target prediction |
|---|---:|---:|---:|
| Chronos-2 median | 2.539 m | 2.472 m | **2.001 m** |
| Weather-LightGBM | 2.562 m | 2.533 m | **2.063 m** |
| Chronos-2 native q0.9 | 2.623 m | 2.597 m | **2.179 m** |

The 24 h median underprediction at that target is **56.9 cm for Chronos-2** and **50.7 cm for LightGBM**; native q0.9 still falls **39.1 cm** short. This is why the event-level warning precision/recall, warning burden and preparation-time replay in the parent experiment are necessary. No model was reselected or adjusted after seeing these outcomes.

The final execution audit records **nine own apps stopped with zero tasks** and **$1.06737014 visible PROVISIONAL app metering**, with two unmetered empty/failed-start apps. Recent intervals, transfer and storage can lag; this is not a final invoice. The workspace-wide summary includes other chats and must not be treated as this experiment's spend. All remaining compute reservations were released after stopped states were verified. Account limits were unchanged.
