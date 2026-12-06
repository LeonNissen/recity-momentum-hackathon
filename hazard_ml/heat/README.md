# Seattle spatial heat-map experiment (#i61)

This is a **negative model result**: the fitted LightGBM model does not beat the simple training-mean baseline on the frozen spatial test. Keep the published King County reference as a planning layer; do not promote our emulator as a new heat-risk predictor.

## Source and reference

The official [King County Heat and Health Explorer](https://cd10-prod.kingcounty.gov/en/dept/dnrp/nature-recreation/environment-ecology-conservation/climate-change/climate-action/climate-preparedness/heat-tool) exposes median morning, afternoon and evening temperatures per 2020 census block. These are summaries of the July 27, 2020 CAPA HeatWatch **model derived from a measurement campaign**, not independent raw thermometer observations at each block. The [official planning report, p.50](https://cdn.kingcounty.gov/-/media/king-county/depts/local-services/permits/regional-planning/2024-kccp-update/pubrevdraft/29-eir-current-conditions-2024-kccp-prd-060123.pdf) shows Fahrenheit legends; the prepared evening target converts Fahrenheit to Celsius. The official guide calls these surface temperatures, while the campaign announcement describes ground-level collection; we retain the narrower description "published evening temperature map" rather than claim a measured air-temperature or satellite-surface-temperature product.

`data/item.json`, `data/service.json` and paginated query responses preserve original selected environmental attributes, temperatures, source URLs and hashes. We deliberately omit the service's health, demographic and equity variables. [King County's terms](https://kingcounty.gov/en/dept/kcit/data-information-services/gis-center/about/terms-conditions-copyrights) permit copying, distribution and use of information it owns except sale, while disclaiming third-party rights. No CC licence is asserted. Attribute King County and the 2020 CAPA HeatWatch campaign; do not sell these inputs.

The code uses open-source [LightGBM](https://github.com/lightgbm-org/LightGBM), with the six runtime dependencies pinned from the existing `response_agent/uv.lock`. It is a regression baseline, not a downloaded city-specific pretrained heat model.

## Frozen protocol

`data/manifest.json` SHA-256: `8bd4ca814c10cbd67bde3e3ed1ed53bb9d5be074017395e7222792fec21266e2`. Query Seattle blocks with heat mapping and >=99% reference coverage; exclude missing inputs. A fixed SHA-256 rule allocates complete 2.5 km grid groups approximately 60/20/20% to train/validation/test. Drop centroids within 300 m of every grid edge before splitting: this separates retained centroids across adjacent groups by at least 600 m in the stated local-coordinate approximation. This is centroid separation, not a buffer between every polygon boundary.

The resulting split is **3,749 training / 1,334 validation / 485 test blocks**, with five test groups. Input features are tree-cover fraction, impervious-cover fraction and log-transformed source distance to water. No coordinates, block IDs, other temperature periods or heat quintiles enter the estimator. Some environmental layers are from 2021, after the 2020 response, so this experiment is spatial reference emulation and cannot be called a prospective forecast or a causal effect of planting trees.

Six LightGBM candidates: 7/15/31 leaves × seeds 0/1, learning rate .03, at most 500 estimators, validation early stopping after 30 rounds, fixed .9 row subsampling. Lowest validation MAE selects the model. Training functions receive **trainval.json only**; `test.json` is uploaded only after freezing `results/selection.json`. Final scoring verifies hashes and creates an exclusive once-only marker before opening the test rows. Baselines fit only training rows: constant mean and ordinary linear regression on the same three features.

## Measured result, 5 December 2026

| Predictor | Test blocks | MAE °C | RMSE °C | Bias °C |
|---|---:|---:|---:|---:|
| Training mean | 485 | .7485 | .9861 | +.4375 |
| Linear regression | 485 | .7863 | 1.0461 | +.4344 |
| Validation-selected LightGBM, 7 leaves / seed 1 | 485 | .8720 | 1.1979 | +.4945 |

Validation MAE was .5969°C on 1,334 blocks, but the held-out spatial blocks reverse the ranking against the simple baselines. The test is now development evidence and must not be used for another claimed final model selection. More independent dates and raw campaign observations are needed for future forecasting or risk validation.

The successful six-way CPU Modal run completed in 13.879 seconds end to end; individual training/validation runs took approximately tenths of a second. Final inference completed in 7.712 seconds end to end. Each trial requests four CPU cores / 4 GiB, 300 s timeout, max six concurrent containers and one retry; final is one CPU container, same timeout, no retry. A preceding app encountered remote import/path failures before successful execution and is included in the app audit; failed functions alone are INCONCLUSIVE for quality. No GPU is needed for this dataset.

Volume `momentum-seattle-heat-v1`, run `seattle-heat-20261205`; models and validation reports under `runs/<run>/leaves<n>-seed<s>/`, final under `runs/<run>/final/`. Selected checkpoint SHA-256 `a41c00008bae6f19ad22ad749a90589462f950f68bfafce72628c4650ed8be87`. Text checkpoints, final metrics and every test prediction are tracked locally; no estimator was retrained after final scoring. Metering is provisional and recorded with the round audit.

## Reproduce without replacing frozen results

From repository root:

```bash
uv run python hazard_ml/heat/prepare.py --output runs/seattle-heat-fresh-data
uv run --project response_agent python -m unittest discover -s hazard_ml/heat
modal volume put momentum-seattle-heat-v1 hazard_ml/heat/data/trainval.json trainval.json
modal run hazard_ml/heat/modal_job.py --run-id your-new-run
```

Use a fresh volume/run for independent reproduction; do not force-overwrite the saved inputs or selection. Retrieve the six model.txt / validation.json files, freeze with `select_trial.py --trials <trials-dir> --data <data-dir> --output <new-selection.json>`, upload the frozen selection and matching test file, and run `modal run hazard_ml/heat/modal_job.py --run-id <run> --final --selected-trial <selected-trial>`. The existing final result refuses a second evaluation.
