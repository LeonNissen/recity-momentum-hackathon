# Disaster ML experiments for Seattle (#i61, #i75, #i108)

Felix chose **Seattle** and requested five open-source ML uses beyond the satellite land-use classifier: water level with weather, radar flood/water mapping, before/after damage, load/solar forecasts, and spatial heat. This suite runs and reports all five, including negative results. It does not replace the existing `bonus_model/` land-cover/functional-category models, toolkit hazard counts or `response_agent/` disaster replay.

The latest spending instruction is **$80 for the complete current ML round, including #i61, #i75 and #i108**. The initial `budget.json` allocations are historical; the scale allocation is $35 damage / $20 radar / $20 time-series, with the remainder covering initial work and billing lag. #i108 reserves at most $12 additional configured compute inside that same round, not a new $80 allowance. Configured pending runtime, failed starts and final calls count against the same round. No payment details, tokens or account limits are changed. Every app is ephemeral `modal run`, with bounded time, containers and retries.

## Live Seattle gauge forecast (#i212)

`/ml.html#live-water` now shows an independently issued live NOAA/CPU-LightGBM forecast at +1/+6/+24-hour target times, recent hourly observations, empirical development-error ranges and the 2.078 m MSL gauge threshold. It becomes stale after three hours; preliminary data differs from verified training references. No city-inundation or response-agent connection is claimed. [One-command refresh, teammate-server cron, exact features/models and recorded-response checks](live/README.md)

The Extreme water tab also retains the frozen #i200/#i201 blend/native-upper comparison for all three thresholds/horizons, explicitly separate from live inference and the original baseline experiments

## Real extreme-water warning experiments (#i108)

**Lower average error is not stronger hazard-warning evidence.** A new historical Chronos-2 locally trains on 2016–2019, selects on 2020, calibrates margins on 2021 and evaluates 2022–2024 hourly: **26,208 identical origins per horizon**, nine complete covered NOS-minor episodes, two moderate, no major. Foundation-pretraining overlap is unknown and these historical raw events were previously studied; this is a locally time-separated retrospective replay, not a blind prospective test. Learned weights stay fixed, while tide fits update causally on the preceding 366 days.

At six hours, median Chronos-2 advance-warns **4/9** minor episodes versus LightGBM **5/9**. Fixed development upper margins give **5/9 versus 8/9**, with **10 versus 19 false-positive target pairs**, **3/8 versus 6/13 false alert episodes**, and **30 versus 45 warning-hours**. At 24 hours both medians advance-warn **0/9**; upper margins recover **2/9 versus 3/9**, while both miss advance warning of both moderate episodes. The exact 27 December 2022 record-hour target is underpredicted at 24 hours by approximately **57 cm / 51 cm**. Episode detection, advance warning, rolling-window maximum and exact peak-hour prediction remain distinct.

The existing 2026 results are separately labelled **post hoc**: one minor episode, only three positive hourly observations, and the one-hour three-hourly forecast grid misses all positive targets, making warning recall **unevaluable**. At six hours both models give five hours' advance warning of that one event; 24-hour upper-margin policies give 23 hours, not a general reliability claim. Current NOS thresholds **2.078 / 2.343 / 2.748 m MSL** are applied retrospectively; NWS severity differs and hourly data miss six-minute peaks. No physical inundation or evacuation success follows from these gauge triggers.

`/ml.html` → **Extreme water** adds full-size event figures, peak/whole-episode focus, dataset/threshold/horizon/policy selectors, all model comparisons, false-alert burden and assumed preparation-time readiness. [Results and exact decision metrics](extreme_water/README.md), [historical training/provenance](extreme_water/HISTORICAL.md), [NOAA source/datum audit](extreme_water/NOAA.md). The historical run used four H100 fine-tunes plus nine CPU tree fits (128.700 s matrix), three parallel H100 final evaluators (74.307 s entrypoint), and records nine stopped apps with $1.06737014 visible provisional cost; missing rows and transfer/storage remain pending.

The refreshed [whole-round audit](extreme_water/execution_audit.json), **2026-12-06 05:40:32 UTC**, records **$7.96800735 visible PROVISIONAL metering** across 43 explicit app IDs, including #i108, with five unmetered failed/empty apps. Nineteen own IDs remain in the current recent-app listing, all stopped/zero tasks; 24 older IDs retain verified stopped receipts. All own jobs ended per the latest receipts and pending compute is zero; this does not claim all43 were freshly listed. The $80 cap/account limits remain unchanged, other chats are excluded, and storage/transfer/recent intervals can still lag.

## Larger-model round (#i75): fresh comparisons

The original results below remain frozen evidence. Larger models use new final cohorts, with source manifests, protocols and validation selection frozen before fresh quality scoring. Numbers across these different cohorts are not before/after scores.

Four **119,477,664-parameter Chronos-2 full fine-tunes** completed 1,000 steps each on four concurrent H100 80 GB GPUs. Joint training uses water through 2024 and BPA energy through 2024; 2025 selects checkpoints. The fresh final period is **January–October 2026**, with one identical complete cohort for every model within each study: water **2,424**, load **2,407**, solar **2,399** origins at every reported horizon. Twenty-seven refitted LightGBMs use the same train/validation years. The 473M and measured **1,507,479,406-parameter Chronos-3 models are fixed zero-shot comparisons, not models trained here**.

| Target / model | 1 h MAE | 6 h MAE | 24 h MAE |
|---|---:|---:|---:|
| Seattle water, refit LightGBM (cm) | 2.040 | 3.965 | 4.746 |
| Seattle water, Chronos-2 zero-shot (cm) | 2.849 | 4.107 | 5.254 |
| Seattle water, fine-tuned Chronos-2 (cm) | **1.881** | **2.866** | **4.496** |
| Seattle water, Chronos-3-base zero-shot (cm) | 2.147 | 3.453 | 4.763 |
| Seattle water, Chronos-3-large zero-shot (cm) | 2.079 | 3.425 | 4.757 |
| BPA load, refit LightGBM (MW) | 92.04 | 245.09 | 228.82 |
| BPA load, Chronos-2 zero-shot (MW) | 70.21 | 163.37 | 219.31 |
| BPA load, fine-tuned Chronos-2 (MW) | 65.39 | 143.81 | 198.88 |
| BPA load, Chronos-3-base zero-shot (MW) | 54.93 | 136.85 | 194.28 |
| BPA load, Chronos-3-large zero-shot (MW) | **54.17** | **132.86** | **193.61** |
| BPA solar, refit LightGBM (MW) | 35.68 | 97.48 | 39.53 |
| BPA solar, Chronos-2 zero-shot (MW) | 16.79 | 24.03 | 27.13 |
| BPA solar, fine-tuned Chronos-2 (MW) | 16.31 | 22.76 | 26.95 |
| BPA solar, Chronos-3-base zero-shot (MW) | **15.07** | 22.59 | 25.89 |
| BPA solar, Chronos-3-large zero-shot (MW) | 15.17 | **22.03** | **25.24** |

All observed inputs end at origin − 1 h; only tide/calendar are known future covariates. Cross-origin learning is disabled. This is a quality-controlled retrospective hindcast, without reconstructed publication latency; NOAA references include inferred/flagged observations. BPA is regional, not Seattle City Light. The Chronos-3 publisher's 2025-01-15 pretraining cutoff is attributed, not independently audited; older Seattle/BPA corpus overlap is unknown. The final results do not trigger model reselection. See [the full time-series protocol](timeseries_scale/README.md).

| Image task | Same fresh-cohort comparison | Decision and limits |
|---|---|---|
| Radar water, four larger trials on H100 | 233 STURM tiles / 15 activations / 3,817,472 valid pixels: selected 51.5M ResNet101 U-Net water IoU **.2723**, F1 **.4280**; fixed original ResNet18 **.5199 / .6841**; fixed VH threshold **.4917 / .6592** | **Keep the original prototype**. No overlap with earlier geographic footprints was found, but 103/233 metadata reference/SAR dates differ by >48 h; the physical meaning is unresolved. Water includes permanent water, and no Seattle transfer is established. [Protocol and all comparisons](flood_scale/README.md) |
| Damage, eight larger trials on eight H200s | 22,453 train / 4,305 validation / **4,145 fresh source-tile regions**: paired Swin macro F1 **.3258**, fixed old post-only **.2712**, old paired **.2435**; majority **.2331**. Selected-model accuracy **.6031**, any-damage precision **.2155**, recall **.7529** | Selected 87.5M backbone checkpoint is **epoch 1 head-only warmup**; later encoder fine-tuning was attempted but did not win validation. False positives fall from 2,195 to 1,442 versus old post-only, while damaged regions recovered fall from 426/526 to 396/526. Not operationally reliable. New tiles reuse earlier Palu/Mexico event families; exact duplicates are excluded, geographic buffers unproven, only seven minor-damage references. [Protocol and full gallery](damage_scale/README.md) |

Spatial heat is unchanged: the original negative result is retained. Damage remains classification of reference-mask regions, not automatic building discovery. Image results are external event benchmarks, not Seattle-local validation.

## Original measured outcomes (#i61), 5 December 2026

| Use | Frozen final comparison | Evidence and decision |
|---|---|---|
| Seattle water level | Adding past regional wind/pressure changes MAE from 2.57/6.23/6.65 cm to **2.35/4.89/6.13 cm** at 1/6/24 h | Same 5,843/5,839/5,827 origin–target pairs in 2024–2025; useful improvement in this hindcast, not a validated flood-extent/warning service |
| Radar surface water | U-Net water IoU **.7224**, F1 **.8388** versus fixed VH threshold **.6544 / .7911** | 15 Bolivia chips, 2,824,434 valid pixels; mean per-chip IoU .4623 and three zero-IoU chips. External event benchmark, no measured Seattle transfer |
| Building-region damage | Paired ResNet18 macro F1 **.2230**, fixed post-only **.2700**, majority **.2315** | 1,074 event-held-out regions; **failed transfer, not promoted**. Any-damage precision .1583, recall .7703; 606 false positives. Only three minor-damage cases |
| Regional energy | BPA load MAE **102.29/246.22/235.47 MW** versus best fixed comparator **250.31/252.08/311.78 MW** at 1/6/24 h | 2,920/2,918/2,912 pairs in 2025; useful regional load baseline, not Seattle City Light or district validation. Solar improves at 1 h, loses at 6 h (26.31 vs 15.95 MW) and effectively ties at 24 h |
| Seattle spatial heat | LightGBM MAE **.8720°C** versus training mean **.7485°C** | 485 blocks in five held-out groups; **negative result, not promoted**. Emulates a published model-derived 2020 reference, not raw thermometer ground truth or future heat risk |

In total: 36 time-series training trials, six spatial-heat trials, four radar U-Nets and four damage classifiers, all using frozen validation selection before fresh final scoring. Images, labels and forecast rows come from documented sources; no synthetic observations are passed off as real ground truth. The user-facing inspection page is `/ml.html` in the existing explorer, generated by `make twin-data`.

## What the references actually are

| Task | Source reference | Boundary |
|---|---|---|
| Water | NOAA CO-OPS verified hourly Seattle gauge observations; past Port Townsend meteorology | Historical quality control/revisions and inferred/flagged observations remain; publication latency is not reconstructed. No future measured weather is used as an available forecast |
| Radar | Author-published Modified Sen1Floods11 post-event SAR and annotated water masks | Reference includes permanent water; single-image water segmentation is not newly flooded-only segmentation. The author-release licence and original upstream discrepancy are documented |
| Damage | xBD source damage masks and before/after Maxar imagery through a pinned, hash-verified public mirror | Mask-derived connected regions are given to the classifier. They can merge buildings and are not automatically discovered footprints |
| Load / solar | BPA actual load and solar measurements | Regional power in MW; supplied forecast columns excluded, future measurements excluded |
| Heat | King County's census-block medians from the 2020 CAPA HeatWatch temperature model | A survey-derived reference model. Some environmental inputs are from 2021, so this tests spatial emulation, not prospective forecasting or a causal intervention |

## Open-source implementations and complete protocols

| README | Contents |
|---|---|
| [timeseries/README.md](timeseries/README.md) | LightGBM (MIT), NOAA/BPA source/QC receipts, causal features, chronological folds, 36 trials/12 frozen models, all prediction rows, checkpoints and metering |
| [flood/README.md](flood/README.md) | Segmentation Models PyTorch U-Net (MIT), scratch/ImageNet comparison, source-author release attribution, event split, all 15 SAR/reference/prediction triplets and GeoTIFF masks |
| [damage/README.md](damage/README.md) | timm ResNet18 (Apache2), xView2 reference code (BSD3), xBD data terms, event separation, complete1,074-pair gallery and failed generalisation |
| [heat/README.md](heat/README.md) | LightGBM spatial reference-map baseline, blocked groups/buffer, full485-block test, negative result and source/model limitations |
| [timeseries_scale/README.md](timeseries_scale/README.md) | Four full Chronos-2 fine-tunes, fixed 473M/1.5B zero-shot comparators, fresh 2026 NOAA/BPA cohort, all saved forecast curves and provenance |
| [flood_scale/README.md](flood_scale/README.md) | Four larger radar models, fresh 233-tile STURM comparison, temporal-reference audit and rejection of the larger model |
| [damage_scale/README.md](damage_scale/README.md) | Fourteen additional source shards, eight H200 trials, selected Swin head-only checkpoint and all 4,145 fresh-region comparisons |

Each experiment records data/checkpoint hashes, split/selection rules, class/pixel/sample support and failed-start receipts. Trial workers receive physically separated training/validation inputs. Final evaluators verify frozen selections and create an exclusive once-only marker. Rerunning tests is not a licence to tune on these held-out outcomes; another claimed final comparison needs fresh data or a newly declared prospective test.

## Compute and inspection

Four H100 radar trials completed in 40.832 seconds, four H100 damage trials in 57.339 seconds, 36 CPU time-series trials in 24.988 seconds, and six CPU heat trials in 13.879 seconds, each measured from its local entrypoint. These are separate apps, many overlapping in time; do not add them and call it elapsed end-to-end development time. Data acquisition and image builds are outside some clocks. `execution_audit.json` records per-app costs and stopped states; recent billing can lag and missing rows are not free usage. All remote module-path startup failures are included and are INCONCLUSIVE for quality.

The initial snapshot in `execution_audit.json` remains **$0.55735 across 14 apps**, with two failed-startup rows then missing. The prior #i61/#i75 snapshot, [scale_execution_audit.json](scale_execution_audit.json), was queried at **2026-12-06 03:59:35 UTC**: **34 apps stopped, zero tasks**, displayed cost **$6.90063721 PROVISIONAL**, with **three unmetered failed starts**. The newer #i108-inclusive audit above supersedes that scope for current-round reporting. Missing/lagging rows are not free usage and neither snapshot is a final invoice. The complete round remains under the **$80 planning cap**; the existing $250 workspace limit was not changed. Workspace-wide totals include other chats and are not allocated as this run's cost.

Scale matrix entrypoint clocks are **104.882 s** for the four H100 Chronos-2 fits, **148.750 s** for the four H100 radar trials and **509.238 s** for the eight H200 damage trials. They exclude separate preparation/build/final stages and overlap in time. Time-series final primary/auxiliary study groups took 131.595/125.643 s, radar final 56.756 s and damage final 58.975 s from local entrypoints. Child READMEs retain per-stage clocks, resource/time/container bounds, weight retrieval instructions and failed attempts; large checkpoints stay on Modal Volumes.

From repository root:

```bash
make test-hazard-ml
make twin-data
make dev
```

Open `/ml.html`. Water/load/solar have interactive **measured-versus-predicted curves and aligned prediction-minus-measurement plots**, with initial/2026 cohort, target, **1/6/24 h**, UTC date and 2/7/30-day/full-period controls. Toggle models, step earlier/later, jump to the peak measured week and inspect exact origin/target/value/error by pointer or keyboard. Full-cohort MAE remains distinct from the visible window. Curves connect saved observations without smoothing and leave long missing-data gaps open; different experiment cohorts stay separate.

Radar selectors retain all original 15 triplets and add all **233** fresh larger/original/reference comparisons. Damage retains all original **1,074** pairs and adds all **4,145** fresh before/after pairs, including **1,645 selected-model errors**, with reference/error filters and pagination. Heat keeps all 485 held-out block centroids and reference/prediction/error colouring. The existing `/landuse.html` remains the separate functional-category experiment. Do not interpret these experimental outputs as operational orders or structural-safety assessments.
