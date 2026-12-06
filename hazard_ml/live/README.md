# Live Seattle water-level forecast (#i212)

`/ml.html#live-water` shows current public NOAA observations and a newly computed CPU LightGBM forecast, separately from the historical replay. A saved snapshot is bundled for first load; it is labelled **stale** when the issue, last hourly observation or last model input is more than three hours old. The browser checks age again every minute, even after refresh failures

## Refresh on the teammate's server

From the repository root, with [uv installed](https://docs.astral.sh/uv/getting-started/installation/):

```bash
uv run --script hazard_ml/live_forecast.py --write
```

No NOAA key, GPU, PyTorch, model training or paid service is needed. The script metadata installs only LightGBM, NumPy and pandas, with versions preserved in `../live_forecast.py.lock`. Linux/macOS need LightGBM's OpenMP runtime if the platform wheel requires it (`brew install libomp` on this Mac). A real fetch and inference took 1.091 seconds on Felix's Mac on 6 December; network conditions change this. The script exits nonzero on missing/stale sources, bad checksums or invalid outputs and retains the prior snapshot on fetch/inference failure

`--write` atomically replaces `hazard_ml/live/latest.json` and `twin/public/hazard-ml/live.json`. The ML exporter also copies the tracked snapshot into the public directory without relabelling its issue time. Do **not** run the entire city export to refresh the water forecast

Example hourly cron (replace `/srv/momentum-resilient-city` and the uv path with the actual server locations; create `runs/live-forecast` first):

```cron
15 * * * * cd /srv/momentum-resilient-city && /home/TEAMMATE/.local/bin/uv run --script hazard_ml/live_forecast.py --write >> runs/live-forecast/refresh.log 2>&1
```

If the web server serves Vite's `public/`, the refresh is visible immediately. If it serves a built `twin/dist/`, add this after a successful refresh in the same server job, so the exact issued snapshot reaches the served directory:

```bash
cp twin/public/hazard-ml/live.json twin/dist/hazard-ml/live.json.new
mv twin/dist/hazard-ml/live.json.new twin/dist/hazard-ml/live.json
```

Use the actual document root when it differs from `twin/dist/`. The server/container needs Python+uv and a writable checkout/public directory, or an external refresher must copy the JSON into that directory. No deployment, restart, server configuration change or upload was performed by this task

## Exact model and data path

- Seattle **9447130**, `product=water_level`, `datum=MSL`, `units=metric`, `time_zone=gmt`, explicit begin/end times. This is the six-minute preliminary/verified product. Select observations **exactly on the UTC hour**, without averaging, nearest-neighbour substitution or interpolation
- Port Townsend **9444900**, `product=wind` / `air_pressure`, `interval=h`, metric/GMT. Speed/direction become `wind_u=-speed*sin(direction)` and `wind_v=-speed*cos(direction)`, exactly as in training. This is regional past weather, not Seattle-local or future weather
- Forecast origin is the issue time floored to the UTC hour. Use the **512 hours ending at origin − 1 h**, matching the conservative training lag. The card can show a newer origin-hour observation, which is deliberately excluded from model inputs. Target timestamps are **origin + 1 / 6 / 24 h**, not issue-minute + horizon
- Require at least 90% finite hourly gauge and meteorology history and a complete origin-minus-one-hour anchor. Preserve older gaps as missing values; no fabricated measurements. Reject stale water observations and incomplete latest anchors
- Call the original `hazard_ml.timeseries.train.water_features` directly: residual lags, rolling means, differences, target calendar, known harmonic tide, pressure and wind features, residual-persistence addback. Check feature order against each saved booster
- The 36-constituent annual harmonic fit is the original `response_agent/tide.py`: preceding **366 days**, minimum 6,000 observed hours. For 2026, checksum-verified frozen 2024/2025 input files provide exactly that warm-up. Later calendar years retrieve verified NOAA annual warm-up in two bounded requests; failure to fit fails closed. A 512-hour harmonic refit would change the training pipeline and is not used
- Three bundled `models/h1.txt`, `h6.txt`, `h24.txt` are the selected #i75 weather-LightGBM checkpoints, trained 2016–2024 and selected on 2025. Every inference verifies their exact SHA-256 against `timeseries_scale/results/selection.json`. They were recovered from the local `extreme_water/posthoc_data/` copies, whose reconstruction had already verified the same selection hashes
- Fine-tuned Chronos-2 weights are retained in the Modal training Volume and absent from the local model sources. **Chronos-2 is not included**; no neural-weight download or remote inference is attempted

The JSON includes issue/origin/last-observation/last-input UTC times, 49 recent observed hourly points, three forecasts and ranges, threshold/policy/warning, exact NOAA request URLs and response hashes, model hashes, tide provenance, units and caveats. Only the three reported target hours are predicted: this is **not** a continuous 24-hour high-water watch

## Range, warning and evidence boundary

The range adds empirical q0.1/q0.9 of **actual − prediction** from the existing **2,912 2025 development pairs per horizon**, retaining the point inside the range. It is an empirical development-error range, **not native model quantiles or a calibrated live 80% confidence claim**. 2025 also selected the models and had no observed NOS-minor threshold hour; live and extreme-tail coverage are unvalidated

A research gauge warning is yes if any of the three upper endpoints reaches **2.078 m MSL**, the current Seattle NOS-minor threshold from the [existing NOAA datum/threshold audit](../extreme_water/NOAA.md). The card says no warning **at the sampled target hours**, never no hazard throughout the day. Preliminary real-time data can be revised and differ from verified hourly training references. A gauge forecast does not establish city inundation or street safety; it is not connected to the response agent and does not trigger action

API details were checked against the current [NOAA Data API](https://api.tidesandcurrents.noaa.gov/api/prod/) and [response-field documentation](https://api.tidesandcurrents.noaa.gov/api/prod/responseHelp.html), 6 December 2026. `hourly_height` is verified, so it is not used for today's preliminary stream; `interval=h` is used for meteorology, not guessed for `water_level`. [LightGBM Booster docs](https://lightgbm.readthedocs.io/en/stable/pythonapi/lightgbm.Booster.html) document saved-booster CPU inference. Context7 returned a monthly quota error; official source documentation supplied the fallback

## Reproduce offline checks

`fixtures/*.json.gz` are unmodified decoded public NOAA responses recorded at the issue time and request URLs in `fixtures/receipt.json`. They contain no secrets. Eight regression tests run the recorded fetch-to-real-checkpoint-to-JSON path, check exact forecasts and target indexing, exclusion of origin-hour observations, station/schema errors, missing/stale anchors, corrupted models and retention of the prior snapshot after failure

```bash
uv run --project response_agent python -m unittest discover -s hazard_ml/live -v
cd twin && npm test
```

The live tests are included in `make check`. Frontend tests check stale expiry, old observations under a newly issued timestamp, corrupt snapshots and all 18 frozen-comparison selections. #i201 separately publishes all 90 frozen blend/native-upper comparisons, preserving selection 2020 / margins 2021 / known replay 2022–2024 and original baseline pages

Checked 6 December: `make check -o twin-data` completed **744 Python tests (3 skipped), 173 frontend tests (zero failures), 4,901 used receipt values (zero errors)** and a production build. Existing city geometry was copied into this session's private cache; the ML exporter ran separately, without a city export. Chrome 158 verified three live targets, all 18 follow-up selector combinations, both original datasets, a stale snapshot, 390-pixel mobile layout without horizontal overflow, and zero page errors. The dedicated test server was stopped after verification
