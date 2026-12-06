# Can Seattle water forecasts support useful warnings? (#i108)

The [6 December follow-up](#one-cheap-improvement-round-6-december-i200) tests blends and native upper forecasts using the same historical splits. It improves some error/false-alert trade-offs, but **does not establish a better operational warning model**

Felix asked for experiments on real extreme Seattle water levels and what city decisions they support. **Better mean forecast error does not imply better extreme-water warnings.** On the locally time-separated 2022–2024 replay, weather-LightGBM with a development-calibrated margin warns before **8/9** minor-threshold episodes at a nominal six-hour horizon, versus **5/9** for fine-tuned Chronos-2, but produces more false alerts. At 24 hours neither median model warns before any of the nine episodes; calibration recovers only 2/9 and 3/9, with substantial false-alert burden. No operational model is promoted from these small retrospective samples.

## Reference and two distinct experiments

The reference is NOAA **9447130 Seattle**, hourly metres relative to **MSL**. The current NOS minor/moderate/major thresholds are **2.078 / 2.343 / 2.748 m MSL**, applied retrospectively. They are converted from station datum using the accepted 1983–2001 datum set. Threshold adoption/revision history is unknown; this is not the history of actual issued NWS warnings. NWS severity levels differ. All source bytes, flags and direct checks are in [NOAA.md](NOAA.md).

| Analysis | Local adaptation / selection / margin calibration | Evaluated cohort | Evidence boundary |
|---|---|---|---|
| Existing 2026 forecasts | 2016–2024 / 2025 / 2025 | January–October 2026, **2,424 origins per horizon**, issued every three hours | Explicitly **post hoc**: these forecasts were already scored. 2025 also selected the checkpoint and has no observed NOS-minor exceedance |
| New historical replay | **2016–2019 / 2020 / 2021** | 2022–2024, **26,208 hourly origins per horizon**: 8,724 / 8,734 / 8,750 by year | Learned weights are fixed before 2022, but historical source events were already studied and foundation-pretraining overlap is unknown |

The historical analysis has **nine complete, covered minor episodes**, **two moderate episodes** and **zero NOS-major episodes**. All models use identical origins and exact target observations at each horizon. The 2026 hourly reference has **one minor episode with three positive hours**, no moderate or major episodes. These small numbers do not justify a general reliability percentage.

History stops at **origin − 1 hour**; only analytical tide/calendar are known ahead. The annual tide fit uses the preceding 366 days, including causally available earlier held-out years. This is fixed learned weights with rolling tide adaptation, not every numerical parameter frozen before 2022. Publication latency/revisions are not reconstructed; verified but tolerance-flagged extreme measurements are retained. See [HISTORICAL.md](HISTORICAL.md) for the complete data/model protocol and checkpoints.

## What counts as a warning

- Actual or forecast-plus-margin must meet the named threshold at the **exact target hour**
- Positive hourly observations separated by at most 48 hours form a descriptive episode; this does not establish independent meteorological storms
- A correct **advance** warning is issued before the episode's first observed crossing. Later detections are reported separately
- Complete-event evaluation requires finite hourly context for 48 hours on both sides and no period censoring. Unsampled positive targets make an event **unevaluable**, not a successful negative; empty denominators remain null
- Median policy has no added margin. The upper policy adds a nonnegative empirical 90th-percentile residual fixed on development data: 2025 for post-hoc 2026, **2021 only** for historical replay
- Alert episodes also use 48-hour grouping. A long mixed episode can hide many wrong target-hour alerts, so episode counts are always accompanied by point false positives and warning-hours

Warning-hours are sampled alert issuances × issue cadence, not a physical flood duration. The precise rules were registered in [analysis_protocol.json](analysis_protocol.json) before opening the new historical quality results.

## Historical warning comparison

At **six hours**, current NOS-minor threshold, same nine complete covered episodes and 26,208 target pairs per model, including 29 above-threshold target values:

| Predictor | Policy | Advance-warned episodes | False / all alert episodes | False-positive target pairs | Warning-hours |
|---|---|---:|---:|---:|---:|
| Fine-tuned Chronos-2 | Median | 4/9 | 1/5 | 2 | 16 |
| Fine-tuned Chronos-2 | Development upper | 5/9 | 3/8 | 10 | 30 |
| Weather-LightGBM | Median | 5/9 | 1/7 | 3 | 24 |
| Weather-LightGBM | Development upper | **8/9** | 6/13 | 19 | 45 |
| Last residual + known tide | Median | 6/9 | 7/12 | 25 | 45 |
| Last residual + known tide | Development upper | 9/9 | 17/24 | 104 | 132 |
| Tide only | Median | 0/9 | 0/1 | 0 | 1 |
| Tide only | Development upper | 4/9 | 7/10 | 39 | 52 |
| Last raw water level | Median | 0/9 | 9/9 | 29 | 29 |
| Last raw water level | Development upper | 0/9 | 0/1 | **19,672** | **19,674** |

The last row demonstrates why “zero false episodes” alone is misleading: nearly continuous warnings merge into one mixed episode. For six-hour upper policies, Chronos-2 point precision/recall is **20/30 / 20/29**, while LightGBM is **26/45 / 26/29**. The additional warnings buy recall at a real false-alert cost.

At **24 hours**, median Chronos-2/LightGBM advance-warning counts are **0/9 / 0/9**. Their calibrated upper policies reach **2/9 / 3/9**, with **10/14 / 5/10 false alert episodes**, **22 / 21 false-positive target pairs** and **29 / 32 warning-hours**. Neither model/policy warns before either of the **two moderate episodes** at 24 hours. At six hours, calibrated Chronos-2 warns before **1/2 moderate episodes**, LightGBM **2/2**; two events are insufficient for a strong severity claim. With zero NOS-major episodes, major-warning skill is not evaluated.

For context, all-hour historical MAE is **2.214 / 3.583 / 6.330 cm** for Chronos-2 and **2.410 / 4.900 / 6.116 cm** for LightGBM at 1/6/24 hours. Chronos-2's lower short-lead average error does not translate into the better warning outcome above.

## The record peak is a harder target

At the actual hourly record target **2022-12-27 17:00 UTC**, observed **2.570 m MSL**, the fixed forecasts for that exact hour are:

| Predictor | 1 h | 6 h | 24 h |
|---|---:|---:|---:|
| Chronos-2 median | 2.539 m | 2.472 m | **2.001 m** |
| Weather-LightGBM | 2.562 m | 2.533 m | **2.063 m** |
| Chronos-2 native q0.9 | 2.623 m | 2.597 m | **2.179 m** |

The 24-hour medians underpredict this target by **56.89 / 50.65 cm**. Native Chronos-2 q0.9 still falls about 39 cm short. An alert before the first crossing of a multi-tide episode is not proof that its later record peak was accurately predicted. Rolling-window maximum error and timing are therefore reported separately from the forecast for the exact observed peak hour; tied observed maxima use the nearest matching peak for timing. Plots preserve missing-data gaps.

The official six-minute record is **2.585 m at 16:42 UTC** that day. This hourly experiment does not resolve those additional 15 mm or the 18-minute sampling difference. The event exceeds current **NWS major**, but not **NOS major**; the labels cannot be interchanged.

## What an assumed preparation could finish

Counts below are correct alerts arriving at least the assumed duration before the first crossing, out of the same nine historical minor episodes:

| Upper-margin policy | 1 h preparation | 3 h | 6 h | 12 h | 24 h |
|---|---:|---:|---:|---:|---:|
| Chronos-2, 6 h forecast | 5/9 | 5/9 | 4/9 | 0/9 | 0/9 |
| LightGBM, 6 h forecast | 8/9 | 8/9 | 8/9 | 0/9 | 0/9 |
| Chronos-2, 24 h forecast | 2/9 | 2/9 | 2/9 | 2/9 | 2/9 |
| LightGBM, 24 h forecast | 3/9 | 3/9 | 3/9 | 3/9 | 3/9 |

This supports comparing **research triggers for short-lead preparedness**, with missed episodes and false-alert burden made explicit. Durations are assumptions, not measured operations. No inundated area, evacuated resident count, lives saved or avoided damage is inferred. Physical decisions need compatible elevations/datums, hydraulic validation and an owned response policy; this ticket does not change Leon's `response_agent/` chain.

These lead times refer to the first **hourly observed** crossing. The physical threshold crossing may have occurred between that hour and the preceding sample, so nominal six-hour readiness does not guarantee six full hours of real preparation. The once-hourly historical and three-hourly 2026 issue clocks add their own sampling limits.

## Why the 2026 plot is not enough

Its one minor episode is a weak sample. At one hour, the three-hourly forecast target grid misses **all** positive hourly observations: zero sampled high targets and zero evaluable episodes, so recall is **null**, not a perfect result. At six hours, Chronos-2 and LightGBM both advance-warn the one episode by **five hours**. At 24 hours their medians detect it only after its start; fixed 2025 upper margins give **23 hours** of advance warning, still **1/1**, not demonstrated general reliability. The margins use 2,912 development pairs per model/horizon, but 2025 had no observed minor-threshold hour and also selected the original checkpoint. There is no independent extreme-tail coverage guarantee. Fixed zero-shot comparisons remain median-only because complete development forecasts were unavailable.

## Frozen evidence, compute and inspection

The registered analysis SHA is `243472aeb68f578b7d2f14904fe18c292a898d7c877dd03d55aa36606cd129f8`; historical selection SHA is `11bf38294c7e4d56596ed6ac71529144ce7510991629286d54e9705371ad2db7`; 2021 calibration SHA is `6b8442e970640e202904b17489f45506c7c26e23b07717a597c2e0d41c89e82c`. The [final release](historical_results/final_release.json) froze these before test files were uploaded; [independent release checks](audit/history_release_audit.json) precede the exclusive yearly start markers. [Causality checks](audit/causality_audit.json) perturb future observations and leave model inputs/training items unchanged. Complete prediction and event-report audits are under `audit/` and `historical_results/`.

Four **119.5M Chronos-2 full fine-tunes × 1,000 steps** ran on four parallel H100s, alongside nine CPU LightGBM fits, in **128.700 s** entrypoint wall time. Three H100 year evaluators ran in parallel; final replay entrypoint wall time was **74.307 s** including integrity checks and CSV retrieval. The historical [execution audit](historical_results/execution_audit.json) shows **nine stopped apps, zero tasks**, **$1.06737014 visible PROVISIONAL metering**, with two unmetered empty/failed starts. The historical configured compute bound is $10.07288 within this ticket's $12 reservation, under Felix's unchanged **$80 complete-round cap**, including earlier #i61/#i75 work and failed/pending charges. These are not final invoice totals; storage, transfer and recent metering can lag. No account limit changed.

The refreshed [complete-round audit](execution_audit.json), **2026-12-06 05:40:32 UTC**, assigns **$7.96800735 visible PROVISIONAL metering** to 43 explicit own app IDs, including this ticket's $1.06737014, with **five unmetered failed/empty apps**. The current CLI lists 19 own IDs, all stopped with zero tasks; 24 older IDs retain their previously verified stopped receipts. Thus all own jobs ended per the latest receipts, but not all 43 were freshly visible in one listing. Pending compute reservation is zero. Other chats' jobs and workspace-wide totals are excluded. The requested billing interval includes the current UTC day; a default daily-full-interval query returning no rows was rejected rather than counted as free usage. Raw-source hashes and the exact query interval remain in the receipt.

Open **`/ml.html` → Extreme water**. Dataset, threshold, 1/6/24-hour horizon, policy and event selectors show every model's metrics with explicit **n/N** denominators, warnings, preparation assumptions and calibration provenance. There are 117 post-hoc reports and 90 historical reports, with **36 event/horizon plot entries**. Full episode figures remain available; long episodes also offer an **Observed peak** focus. Click a figure for full size. The site reads saved results, not live model inference.

```bash
uv run --project response_agent python -m hazard_ml.extreme_water.evaluate --stage all
make twin-data
make dev
```

The exporter verifies/copies `results/review/data.json` and referenced plots into the existing app. Rebuilding the analysis re-scores frozen saved forecasts; it does not retrain or retune them. [HISTORICAL.md](HISTORICAL.md) describes fresh-namespace training reproduction; completed final runs must not be overwritten.

## One cheap improvement round, 6 December (#i200)

**A blend improves historical average error; Chronos' native upper band narrows the warning gap at a false-alert cost. Neither beats LightGBM on six-hour episode hits.** This is a follow-up on the **already-known 2022–2024 replay**, not a new blind test. The original January–October 2026 study, its weights and its published 1.881 / 2.866 / 4.496 cm errors remain unchanged. These new historical errors use different local adaptation years and must not be substituted into that table

No new training or Modal job was needed. The fixed pre-2022 Chronos-2 and weather-LightGBM predictions already provided the necessary development outputs. Two convex blends choose a separate neural weight per horizon from 0 to 1 in 0.05 increments, using **2020 only**. One minimises all-hour MAE; the other assigns **10× weight to the top decile of observed surge residuals** (`actual − known harmonic tide`) in that selection year. Exact objective ties choose less neural weight. The candidates/objectives were fixed before this round's replay scoring; all are retained even where they lose

| Selected Chronos-2 weight | 1 h | 6 h | 24 h |
|---|---:|---:|---:|
| Average-error blend | 0.45 | 0.70 | 0.35 |
| Surge-weighted blend | 0.40 | 0.75 | 0.40 |

Each point predictor receives the unchanged **nonnegative empirical q0.9 residual margin on 2021 only**. The saved native Chronos q0.9 is tested both unaltered and with the same separate 2021 calibration rule; its additional margins are **0.354 / 1.413 / 3.700 cm** at 1/6/24 h. Native uncertainty varies with the forecast origin. This is an upper-level forecast, so its own MAE is not compared with median-point MAE as if they were the same target objective. Empirical all-hour coverage does not guarantee extreme-event or episode coverage

All-hour **point MAE in cm**, exactly the original **26,208 hourly origins per horizon**:

| Point predictor | 1 h | 6 h | 24 h |
|---|---:|---:|---:|
| Original historical Chronos-2 | 2.214 | 3.583 | 6.330 |
| Original historical weather-LightGBM | 2.410 | 4.900 | 6.116 |
| Average-error blend | 2.092 | 3.569 | 5.865 |
| Surge-weighted blend | 2.110 | 3.541 | 5.860 |

Current NOS-minor threshold, **nine complete covered episodes**, 29 positive exact target pairs per horizon. Every row gives both event and point false-alert burden; warning-hours are hourly alert issuances, not physical flood duration

| Forecast/policy | Horizon | Advance n/N | False/all alert episodes | False-positive pairs | Warning-hours |
|---|---:|---:|---:|---:|---:|
| Original Chronos-2 + 2021 margin | 6 h | 5/9 | 3/8 | 10 | 30 |
| Original LightGBM + 2021 margin | 6 h | 8/9 | 6/13 | 19 | 45 |
| Average-error blend + 2021 margin | 6 h | 6/9 | 4/9 | 9 | 29 |
| Surge-weighted blend + 2021 margin | 6 h | 6/9 | 4/9 | 9 | 29 |
| Native Chronos q0.9, unaltered | 6 h | 6/9 | 4/9 | 14 | 36 |
| Native Chronos q0.9 + 2021 margin | 6 h | 7/9 | 4/10 | 15 | 39 |
| Original Chronos-2 + 2021 margin | 24 h | 2/9 | 10/14 | 22 | 29 |
| Original LightGBM + 2021 margin | 24 h | 3/9 | 5/10 | 21 | 32 |
| Average-error blend + 2021 margin | 24 h | 3/9 | 5/10 | 18 | 28 |
| Surge-weighted blend + 2021 margin | 24 h | 3/9 | 5/10 | 17 | 27 |
| Native Chronos q0.9, unaltered | 24 h | 2/9 | 9/14 | 32 | 43 |
| Native Chronos q0.9 + 2021 margin | 24 h | 3/9 | 12/17 | 49 | 61 |

The six-hour blends have fewer false-positive hours but **more wholly false alert episodes** than calibrated point Chronos. At 24 hours the blends match LightGBM's three episode hits with fewer false-positive pairs; the native upper band is substantially noisier. Neither blend's unaltered point forecast warns before any of the nine episodes at 24 hours. All 90 reports retain minor, moderate and major thresholds, unaltered and calibrated policies, and the 1-hour horizon; zero-event denominators remain null. No candidate was promoted or selected using replay outcomes

The nominal six-hour forecast horizon is not always six hours before an episode's first crossing: with the calibrated policies above, at least six hours of lead occurs for **4/9** episodes for point Chronos, **5/9** for either blend, **7/9** for native q0.9 and **8/9** for LightGBM, with exactly the same false-alert burdens shown in the table. Hourly sampling still limits the physical crossing time

**Recommendation by Codex, not a product decision:** keep LightGBM as the stronger six-hour warning comparator; present the blends as useful research on the average-error/false-alert trade-off, and the calibrated native upper band as partial recovery of Chronos' missed warnings. A further tail-trained model needs a separately registered study and new independent validation. Spending on longer training after this small known replay would not make it a blind comparison. All existing datum, hindsight, pretraining-overlap, hourly-sampling and physical-inundation limitations above still apply; no resident, damage or lives-saved inference follows

### Frozen follow-up evidence and reproduction

The append-only stages are in `iteration.py`; [protocol](iteration_results/protocol.json), [2020 selection](iteration_results/selection.json), [2021 calibration](iteration_results/calibration.json), [release marker](iteration_results/replay.started.json), [90 reports](iteration_results/replay.json) and [audit](iteration_results/audit.json) retain code, input and chain hashes. The source CSVs and checkpoints stay unchanged. The audit independently recounts all 90 reports' point alerts and earliest correct advance issuances and exactly matches **36 original baseline event reports** and their point metrics. Seven regression tests cover split isolation, real selection receipts, alignment, source freezing, objectives and upper-margin behaviour

An initial loader preflight found that the original 2020 export stores neural hashes in the selected trial's `validation.json`, while its `metrics.json` indexes the baseline files. That attempt stopped before selection or replay and has no quality result; its [initial protocol](iteration_results/preflight-failed-protocol.json) is preserved. The corrected loader checks the selected neural receipt and every original CSV hash, exact target timestamp/reference and common cohort before selection. The successful protocol was then registered before development selection/calibration. Concurrent board-ID collisions were discovered later: registration retained `i183` without rewriting frozen source/hashes; this work is published as **#i200**, page follow-up **#i201**

```bash
uv run python -m unittest hazard_ml.extreme_water.test_iteration
# Use a fresh ignored output folder for reproduction, not the committed receipts
uv run python -m hazard_ml.extreme_water.iteration register --output runs/forecast-iteration-new
uv run python -m hazard_ml.extreme_water.iteration select --output runs/forecast-iteration-new
uv run python -m hazard_ml.extreme_water.iteration calibrate --output runs/forecast-iteration-new
uv run python -m hazard_ml.extreme_water.iteration replay --output runs/forecast-iteration-new
uv run python -m hazard_ml.extreme_water.iteration audit --output runs/forecast-iteration-new
```

**Additional metered Modal compute: $0, zero apps submitted.** `uv run --with modal modal billing summary` showed **$55.47** workspace metering before; JSON snapshots showed $55.46522305 after scoring and **$58.47522305** after checks, with **$0 billed** throughout. These workspace totals include concurrent sessions and billing lag; their change is not this experiment's spend. [Cost receipt](iteration_results/cost.json) records the observations. No GPU reservation, deployment or server remains from this task. Remaining credits are left for the shared film work

The [validation receipt](iteration_results/validation.json) records **730 repository Python tests (3 skipped), seven additional iteration tests, 151 frontend tests and 4,636 used receipt values with zero errors**, plus the production build. The gate was `make check -o twin-data -o twin/node_modules`: city JSON was refreshed separately, existing city geometry was reused, and no 3D export was launched

The ML page/exporter now shows this frozen comparison under **Extreme water → Frozen follow-up**, with horizon, threshold and policy controls retaining all 90 comparisons, all five candidates, false/all alert episodes, false-positive targets and warning-hours beside advance n/N. Export checks the protocol → selection → calibration → release → replay → audit SHA chain. Original historical/2026 datasets remain intact (#i201)

The separate [live NOAA/CPU-LightGBM card](../live/README.md) on `/ml.html` is #i212. Its current preliminary observations and 2025 development-error ranges are distinct from this frozen replay; none of these forecast studies is connected to the response agent
