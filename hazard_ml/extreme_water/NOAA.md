# Seattle extreme-water reference audit (#i108)

Station **9447130, Seattle**, is the local gauge reference. This audit fetched nine bounded public NOAA JSON responses, retaining exact bytes, request URLs, UTC retrieval times, response headers and SHA-256 in [noaa/receipts.json](noaa/receipts.json). [noaa/verification.json](noaa/verification.json) contains the derived thresholds and independent checks against the committed modelling files. API shapes and interpretations were checked against the current [Data API](https://api.tidesandcurrents.noaa.gov/api/prod/), [response-field documentation](https://api.tidesandcurrents.noaa.gov/api/prod/responseHelp.html), [Metadata API](https://api.tidesandcurrents.noaa.gov/mdapi/prod/) and [Derived Product API](https://api.tidesandcurrents.noaa.gov/dpapi/prod/).

## Thresholds and vertical references

The current [flood-level endpoint](https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations/9447130/floodlevels.json?units=metric) returns elevations on **station datum**, despite not labelling the reference in each field. These are not heights above MSL or MHHW. This interpretation is independently supported by NOAA's own inundation tool: its [helper](https://tidesandcurrents.noaa.gov/inundationanalysis/assets/js/helper.js) combines the unmodified flood levels with station datums, and [table renderer](https://tidesandcurrents.noaa.gov/inundationanalysis/assets/js/analysisParams.js) subtracts MHHW. The resulting values agree with the official [station inundation table](https://tidesandcurrents.noaa.gov/inundationanalysis/analysisParams.html?station=9447130).

The [accepted datum response](https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations/9447130/datums.json?units=metric) specifies **1983–2001**, accepted **17 April 2003**, with no superseded date:

| Datum | Metres above station datum | Offset to subtract from a station-datum height |
|---|---:|---:|
| STND | 0.000 | 0.000 |
| MLLW | 2.419 | 2.419 |
| NAVD88 | 3.134 | 3.134 |
| MSL | 4.443 | 4.443 |
| MHHW | 5.882 | 5.882 |

For example, `height_MSL = height_STND − 4.443` and `height_MSL = height_MHHW + 1.439`. This is a local gauge conversion; it does not establish a citywide terrain/sea-surface transform. NAVD88 is not synonymous with MSL. [NOAA datum definitions](https://tidesandcurrents.noaa.gov/datum_options.html) explain the station-local and epoch-dependent references.

| Current threshold | Metres STND | Metres above MHHW | Metres above MSL |
|---|---:|---:|---:|
| NOS minor | 6.521 | 0.639 | **2.078** |
| NOS moderate | 6.786 | 0.904 | **2.343** |
| NOS major | 7.191 | 1.309 | **2.748** |
| NWS minor | 6.522 | 0.640 | **2.079** |
| NWS moderate | 6.796 | 0.914 | **2.353** |
| NWS major | 6.918 | 1.036 | **2.475** |

**Historical validity is not established.** Flood-level metadata has no effective-from or revision-history fields. This experiment therefore applies the retrieved **current threshold snapshot retrospectively**; the datum acceptance date is not a threshold adoption date. It does not reconstruct the warning policy actually in force in 2022 or the history of NWS advisories. NOS categories are nationally consistent derived impact thresholds; NWS categories reflect local impact thresholds. They must remain separately named. The rationale is described in [NOAA Technical Report 086](https://tidesandcurrents.noaa.gov/publications/techrpt86_PaP_of_HTFlooding.pdf).

The values are rounded to three decimals in these API responses. Reconstructing the datum metadata's station-datum record maximum gives 2.586 m MSL, while the direct observed/top-ten products give 2.585 m; hidden precision or product rounding can account for this 1 mm discrepancy. The audit uses direct MSL observations, not reconstructed peak values. The three-decimal threshold table is not a claim of millimetre physical accuracy.

## Record event and local training membership

The official [top-ten catalogue, requested in metric MSL](https://api.tidesandcurrents.noaa.gov/dpapi/prod/webapi/product.json?name=toptenwaterlevels&station=9447130&units=metric&datum=MSL) lists **27 December 2022, 16:42 UTC, 2.585 m MSL**, an observed peak associated with above-normal tides and a cold-front passage. The separately fetched verified six-minute record agrees exactly. UTC was explicitly requested from the observations API; this is **08:42 PST on 27 December** in Seattle.

| Reference | Maximum | Timestamp UTC | Distinction |
|---|---:|---|---|
| 27 December 2022 verified six-minute data | **2.585 m MSL** | 2022-12-27 16:42 | Official catalogue record |
| Same day's verified hourly data | **2.570 m MSL** | 2022-12-27 17:00 | Hourly sampling misses 0.015 m and shifts the sampled peak by 18 min |
| January–October 2026 modelling test, hourly | **2.228 m MSL** | 2026-01-04 14:00 | Matches newly fetched NOAA hourly data |
| 4 January 2026 verified six-minute data | **2.269 m MSL** | 2026-01-04 14:36 | Same day, finer sampling; 0.041 m higher than its hourly maximum |

The existing scale model's `water_train.csv.gz` spans **2015-01-01 through 2024-12-31**, 87,672 rows. All **24** hourly observations on 27 December 2022 are present and match the freshly retrieved NOAA hourly response exactly. Its overall maximum is 2.570 m at 17:00 UTC. **The 2022 record is already in that model's local training inputs** and cannot be described as an unseen event for that model. The existing 2026 test file has 7,296 rows and is the previously evaluated January–October holdout; further extreme-event analysis of its predictions is post hoc.

The 2022 hourly peak has flags `I,L = 0,1`: it was not inferred, but exceeded the expected-height tolerance. The six-minute peak is marked verified (`q=v`) and has flags `I,F,R,T = 0,0,1,1`, indicating rate and expected-height tolerances. These flags are retained. Automatically excluding every tolerance flag would remove an authoritative extreme reference and could bias the analysis. They remain source-quality caveats rather than proof that the event did not occur. Verified historical data also differ from what would have been available with real publication latency at the forecast origin.

Under the current retrospective categories, the 2022 hourly peak exceeds **NWS major** but not **NOS major**. The 2026 hourly maximum exceeds both minor thresholds and neither moderate threshold. Thus a good 2026 mean error does not establish skill on a 2022-scale peak.

## What this reference supports

These data support a historical **gauge-threshold warning** comparison: whether a model anticipates a named water-level exceedance, with measured misses, false alerts and timing. They do not alone label flooded streets, evacuation needs, river floods, rainfall floods, wave runup or building damage. No citywide inundation area or resident count follows without independently validated spatial hydraulics, elevations and matching datums.

The DPAPI also offers extreme-value statistics. Its detrended annual extremes are referenced to a trend line, not one fixed tidal datum; NOAA explicitly warns that those annual values cannot simply be shifted to another datum. They are not substituted for observed event truth here. A return period is a long-term probabilistic statistic, not the forecast probability of next week's event.

## Reproduce the checks

From repository root:

```bash
uv run python hazard_ml/extreme_water/noaa/verify_sources.py
uvx ruff check hazard_ml/extreme_water/noaa
```

The source fetcher refuses to overwrite an existing snapshot. To request a later source audit, use a new folder and preserve the old receipts. The verification checks all nine downloaded hashes, datum epoch/units, six threshold conversions against NOAA's independently displayed MHHW values, exact record-catalogue/six-minute agreement, and all 24 hourly values in each audited event day against the committed modelling files.
