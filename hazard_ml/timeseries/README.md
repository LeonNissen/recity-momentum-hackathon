# Seattle water/weather and regional energy forecasting

These are reproducible LightGBM experiments for #i61, separate from the toolkit's fixed worst-case hazard layers. Model source: [LightGBM](https://github.com/lightgbm-org/LightGBM), MIT. CPU image versions are exported from the repository's frozen `response_agent/uv.lock`; this run uses LightGBM 4.7.0. Astronomical tide decomposition reuses `response_agent/tide.py`.

## Measured reference data

The [NOAA CO-OPS API](https://api.tidesandcurrents.noaa.gov/api/prod/) supplies verified hourly water levels at **9447130 Seattle**, metres relative to Mean Sea Level, UTC. Wind and pressure use **9444900 Port Townsend**, a regional coastal weather station northwest of Seattle; the Seattle station returned no meteorological data in our January 2020 probe. These are past observations, not an archive of forecasts issued at the time. Source years are 2015–2025, 96,432 hourly water-reference values, 95,800 wind-speed observations and 95,622 pressure observations. Missing meteorology is left missing, without future interpolation. Source response metadata and SHA-256 receipts are in `data-v2/manifest.json`.

The [official BPA archive](https://transmission.bpa.gov/Business/Operations/Wind/) supplies **measured** balancing-authority load and solar generation in MW, 2023–2025. This is a regional benchmark, **not Seattle City Light or a Seattle district's actual load/solar production**. The workbook supplies a separate UTC timestamp; forecast/basepoint columns are excluded. Five-minute samples are averaged over the preceding closed hour and labelled by its closing timestamp, requiring at least 10 of 12 samples. The prepared hourly frame has 26,304 timestamps and 26,295 non-null measurements for each target. The three annual workbook schemas are recorded in the manifest.

The preparation fetched 51,645,498 source bytes across both experiments. Original API responses/workbooks are cached in ignored `data-v2/raw/`; prepared split CSVs and source hashes are retained for reproducibility. Both sources are public US federal agency factual observations. No separate dataset licence text was located on the API/archive pages, so the manifest makes no invented CC/MIT claim for the data. Preserve NOAA/BPA attribution and retrieval provenance. NOAA's hourly reference includes **555 inferred values and 33 values flagged as outside expected limits** among 96,432 hours (two have both flags). `data-v2/source_quality_audit.json` records these counts by source year and the official flag definitions. Values are retained consistently from the supplied reference product; this is not an independent measurement campaign or uniformly direct-measurement ground truth. No cohort filter was changed after validation.

## Frozen protocol and leakage controls

`protocol.json` was fixed before any fresh-test evaluation:

| Task | Training targets | Validation targets | Fresh test targets |
|---|---|---|---|
| Seattle water level | 2016–2021 (2015 tide warm-up) | 2022–2023 | 2024–2025 |
| BPA load / solar | 2023 | 2024 | 2025 |

For each horizon of 1, 6 and 24 hours, three LightGBM configurations (15/31/63 leaves; at most 600 trees, validation-MAE early stopping) are compared. Water has gauge-only and gauge-plus-weather variants; energy has load and solar targets. All 36 trials use only the physically separate train/validation CSVs. The final test files are first read by the final evaluator after all 12 winning checkpoints and their hashes have been frozen. The selector independently checks that every trial covers its complete expected validation-origin cohort. Ties use fewer leaves. No configuration or reporting threshold is selected on final-test performance.

All measured inputs are lagged by at least one hour. Only calendar and harmonic-tide information is known ahead. The tide fit uses the preceding 366 days at each year start, including previously observed years under a frozen online-update policy. A forecast whose target crosses a calendar-year boundary is discarded, so the new year's fit cannot introduce observations later than the forecast origin. Origin and target both stay inside the declared chronological split. Validation/test origins are every third UTC hour; training uses every eligible hour. Gauge-only and weather variants use the same meteorology-complete cohort.

This is a **retrospective hindcast on quality-controlled observations**. Historical publication latency and revisions are not reconstructed, and we do not use future reanalysis or observed future weather as if it were an available forecast. This tests whether past regional weather adds information; it does not complete the archived-weather-forecast requirement of #i39. The water datum has not been vertically tied to the twin's DEM; water-level accuracy is not flood-extent accuracy.

Fixed water baselines are astronomical tide only, persistence of the last available surge, and level persistence. Extreme-water metrics use the training-only 99th-percentile level; reported threshold counts are origin/horizon pairs, not independent storms. Energy baselines are last-observation persistence, daily seasonality (48-hour rather than 24-hour reference at a 24-hour horizon to respect the one-hour lag) and weekly seasonality. Solar predictions are clipped at zero. Solar >5 MW is a predeclared descriptive test subgroup, not a model-selection filter.

## Run on Modal

The data preparation and Volume upload below are **one-time setup** and refuse to overwrite the frozen files. Omit them when using the already uploaded inputs. Reproduction of the training needs a new run ID and a fresh local results directory; pass that directory consistently with `--results` to the Modal/fetch commands and as the selector's input/output, instead of replacing the committed selection.

```bash
uv run --project response_agent python hazard_ml/timeseries/prepare.py --output hazard_ml/timeseries/data-v2
uv run --project response_agent python -m unittest hazard_ml.timeseries.test_timeseries
modal run hazard_ml/timeseries/modal_job.py --run-id your-new-id --stage upload
modal run hazard_ml/timeseries/modal_job.py --run-id your-new-id --stage preflight
modal run hazard_ml/timeseries/modal_job.py --run-id your-new-id --stage train
uv run --project response_agent python hazard_ml/timeseries/train.py --select hazard_ml/timeseries/results/trials --output hazard_ml/timeseries/results/selection.json
modal run hazard_ml/timeseries/modal_job.py --run-id your-new-id --stage final
uv run python hazard_ml/timeseries/fetch.py your-new-id
```

Preparation refuses to overwrite a completed manifest. The saved data manifest SHA-256 is `5444f04c640c995401fa03d779ac17cf6de1175bdde7f2535dab0de737cca2f5`; the protocol SHA-256 is `870e0bad38cfa47a23d8c0825a2a94eb7c025a7c6d3ca12bc56d06d4aeeeb279`. A new protocol/data set needs its own volume name/run ID rather than an input overwrite. The app uses `momentum-seattle-timeseries-v1`, with inputs under `input/` and results under `runs/<run-id>/`. The fetch helper requests each exact final file and verifies prediction/checkpoint hashes without overwriting files. Selected textual LightGBM checkpoints are also retained in `results/checkpoints/`; all other parameter-trial weights and validation predictions remain in their Volume trial paths.

Trials have four CPU cores, 4 GiB RAM, a 600-second timeout, no automatic retries and at most eight concurrent containers. Final evaluation has one container, the same CPU/RAM/timeout and no retries. These are CPU tree models; no GPU allocation is made. The import/data-shape preflight is a bounded smoke test, INCONCLUSIVE for model quality. A failed initial app import before training is included in the execution audit. Only `modal run` is used, with no persistent deployment or account-limit changes.

## Measured results, 5 December 2026

All 36 validation-only CPU trials completed in **24.988 s end to end**. The frozen selection chose 12 task/variant/horizon models, which were evaluated once in **9.201 s remote / 22.693 s end to end**. Checkpoint hashes, complete validation metrics, all held-out predictions and the once-only marker are retained under `results/`. An independent readback verified all 52,518 final forecast pairs, target/origin alignment, chronological/year separation, common water-ablation cohorts and every model/baseline MAE. These repeated forecasts share underlying hours and are not 52,518 independent events.

Seattle fresh test 2024–2025, **water-level MAE in centimetres**, same origins for all variants:

| Lead | Test origins | Tide only | Surge persistence | Gauge-only LightGBM | Gauge + past regional weather |
|---|---:|---:|---:|---:|---:|
| 1 h | 5,843 | 11.26 | 4.87 | 2.57 | **2.35** |
| 6 h | 5,839 | 11.29 | 9.93 | 6.23 | **4.89** |
| 24 h | 5,827 | 11.30 | 7.11 | 6.65 | **6.13** |

For the predeclared 1.745 m MSL threshold (training 99th percentile), the six-hour gauge-only model catches 49/81 high-water forecast pairs with 16 false positives; adding past regional weather catches 60/81 with 12 false positives (precision .833, recall .741). At 24 hours weather-model recall remains only 47/80 (.588). This quantile threshold is not a validated physical flood or evacuation threshold, and these are forecast pairs rather than independent storms.

BPA regional fresh test 2025, **MAE in MW**:

| Target | Lead | Test origins | LightGBM | Persistence | Daily seasonal | Weekly seasonal |
|---|---:|---:|---:|---:|---:|---:|
| Load | 1 h | 2,920 | **102.29** | 350.75 | 250.31 | 403.61 |
| Load | 6 h | 2,918 | **246.22** | 868.71 | 252.08 | 404.05 |
| Load | 24 h | 2,912 | **235.47** | 311.78 | 386.45 | 404.02 |
| Solar | 1 h | 2,920 | **13.04** | 25.95 | 15.50 | 20.74 |
| Solar | 6 h | 2,918 | 26.31 | 77.15 | **15.95** | 20.95 |
| Solar | 24 h | 2,912 | 18.5359 | 23.14 | 18.5364 | 20.99 |

The six-hour solar model **loses to the daily baseline**; the 24-hour model is effectively tied with it. No test-based reselection or additional tuning followed these results. Solar daylight-subgroup metrics (>5 MW actual output) are included in the full report so nighttime zeros do not conceal daytime errors. Load improvement here is regional and does not validate Seattle neighbourhood forecasts or solar/battery sizing.

`results/execution_audit.json` records all five apps: upload, failed initial module import, successful import/data-shape smoke, full matrix and final evaluation. `modal app list` verified all five **stopped with zero tasks**. The 19:03 PT snapshot showed **$0.01133132 visible app metering**, while the failed-startup app had no billing row yet. This is incomplete and provisional: an absent row does not prove zero cost, and current intervals/storage/egress can lag. Workspace totals at that snapshot were about **$3.01 metered / $0 billed**, covered by credits; they include other experiments and are not this study's cost. No account limit was changed.

Seven isolation/regression tests and Ruff pass. The failed import was reproduced as a flat remote `/root/modal_job.py` path: repository-parent traversal is now guarded by `modal.is_local()`, with a regression test. The LightGBM 4.7 deprecation cleanup uses `eval_X`/`eval_y`; a local equivalence check produced a byte-identical model to the deprecated `eval_set` spelling, without changing the frozen statistical protocol or reported models.
