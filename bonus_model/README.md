# Bonus model: what stands in a hazard zone, from Sentinel-2 alone (#i19)

A small U-Net reads 10 m Sentinel-2 true-colour images as green / built / bare / water. **The scored bonus list is [65 Seattle U-Net finds](results/seattle/finds.md): 39 built, 26 green**. One [AI review](#returned-review-ai-reviewer-codex-not-a-human-i42) of the original 69-find list agreed on 65 and was uncertain on 4 (071, 088, 089, 094); **zero human reviews** so far. The four uncertain finds are excluded under Felix’s instruction to commit and merge all changes; the original 69-case AI review is preserved

Against the brief's buildings / building sites / parks / liveable areas: built means built-up area, not single buildings; green includes forest and fields, not only parks; building sites fail (bare IoU 0.025); liveable areas are not covered. Only built and green are reported as finds. [Model card and measurements](MODEL_CARD.md)

## Land use classifier: our step toward the brief's four named classes, tested on fMoW, not run on Seattle

The separate [ConvNeXt-Tiny crop classifier](landuse/README.md) scores **78.9% accuracy on 568 fresh fMoW sites** using source annotation boxes. It predicts buildings/facilities, construction, parks and residential (our proxy for liveable areas), plus other. It produces no Seattle finds; target-city validation #i52 remains open

**Neither satellite model feeds the plan**. Their outputs serve only the twin map layer, the find list, `/satellite.html` and `/landuse.html`. The [80 eight-city evaluation finds](results/finds.md) are historical examples, separate from the current Seattle submission

## Files

| Path | What |
|---|---|
| `common.py` | The 8 tiles, the 4 classes, the lookup of files in the call log |
| `ingest_calls.py` | Logs the toolkit calls of a Claude Code session from its transcript (`tools/calllog.py add`) and downloads their files |
| `build_dataset.py` | Clips each logged scene to its tile on the label grid; writes `data/manifest.json` |
| `train.py` | Leave-one-city-out training and scoring of the U-Net and the per-pixel baseline; `--final` trains on all cities |
| `experiment_rgb.py`, `summarise_rgb.py` | Separate three-seed pretrained RGB experiment and pooled comparison; does not replace the demo outputs |
| `finds.py` | Ranked finds inside hazard zones, with chips |
| `data/scenes/<city>_<year>.tif` | The clipped scenes, 8-bit RGB, about 2 MB each |
| `data/manifest.json` | Per city: label, hazard and scene files with their `call_id` |
| `results/metrics.json` | Every score of every fold, with the confusion matrices |
| `results/pred/<city>_<year>.tif` | Held-out predictions: class, confidence, probability built |
| `results/finds.json`, `finds.md`, `finds/*.jpg` | Historical eight-city evaluation finds, not the Seattle submission |
| `results/seattle/finds.json`, `finds.md`, `finds.geojson` | Current scored Seattle U-Net find list |
| `results/zone_area.json` | Built and green area inside each hazard zone, model against label |
| `results/model_all.pt` | Weights of the model trained on all 8 cities (for a city that is not among them) |
| [results/seattle/codex-blind-labels-20261206.geojson](results/seattle/codex-blind-labels-20261206.geojson) | Locked anonymous whole-box labels and observations — AI reviewer (Codex), not a human |
| [results/seattle/codex-blind-score-20261206.json](results/seattle/codex-blind-score-20261206.json) | Frozen-scorer counts, case-to-find mapping and exclusion proposal — AI reviewer (Codex), not a human |
| [results/seattle/codex-blind-imagery-20261206.json](results/seattle/codex-blind-imagery-20261206.json) | Public aerial export URLs, image hashes and service metadata — AI reviewer (Codex), not a human |

## Run it

Own environment (`pyproject.toml`, `uv.lock`), Python 3.12. From the repo root:

```bash
uv run --project bonus_model python bonus_model/build_dataset.py   # only after new toolkit calls
uv run --project bonus_model python bonus_model/train.py           # 8 folds
uv run --project bonus_model python bonus_model/train.py --final   # one model on all cities
uv run --project bonus_model python bonus_model/finds.py
```

`train.py` uses the Mac's GPU (MPS) or CUDA when there is one, otherwise the CPU. `--cities lisbon kochi` runs only those folds and keeps the others in `metrics.json`.

For a fresh pretrained RGB experiment, run `uv run --project bonus_model python bonus_model/experiment_rgb.py --out /tmp/bonus-rgb-new`, then `uv run --project bonus_model python bonus_model/summarise_rgb.py --dir /tmp/bonus-rgb-new`. The experiment refuses to overwrite existing per-city/seed files; the summary needs all 24 completed files. Its results, limitations, seed spread and encoder licence are in the model card. This experiment does not use infrared or regenerate the demo's predictions or finds.

## Adding a city

1. Add its box to `CITIES` in `common.py` (at most 0.088 degrees a side, so the 10 m export stays under 1,000,000 cells)
2. In a Claude Code session call `export_grid` twice for that box (`["land_cover"]` at `cell_m` 10, then the `HAZARD_LAYERS` list at `cell_m` 20) and `find_scenes` once per year in `YEARS` with a point inside the box. The 10 m hazard export is refused: 29 bands are over the cell limit
3. Run `ingest_calls.py <transcript.jsonl> --writer <name>` within 5 minutes of the exports: the links expire
4. `build_dataset.py`, then `train.py`

The account runs two slow toolkit calls at a time; a third answers "busy", call again.

## Seattle, the chosen city (#i31)

`seattle.py` runs the model trained on the 8 tiles over the whole boundary box of Seattle, 9 tiles (`SEATTLE_TILES` in `common.py`), without training on it:

```bash
uv run --project bonus_model python bonus_model/seattle.py build     # clip the 3 scenes to the 9 label grids, write data/manifest_seattle.json
uv run --project bonus_model python bonus_model/seattle.py predict   # results/seattle/pred/*.tif and metrics.json
uv run --project bonus_model python bonus_model/seattle.py finds     # results/seattle/finds.json, finds.geojson, finds.md, finds/*.jpg, zone_area.json
```

For the judges use only [Seattle’s reported finds](results/seattle/finds.md). The same command screens the shortlist against the city grid, building footprints and canopy height, then writes the twin GeoJSON and the [full candidate audit](../data/bonus/seattle-finds-check.md). Original ranks and chips include rejected candidates for traceability. Run `uv run python tools/experiments/bonus_finds_check.py` to replay the screen alone, `uv run python tools/results.py --write` to refresh the submission page and `make twin-data` to refresh the map.

The toolkit calls behind it (18 `export_grid`, 3 `find_scenes`) are logged in `data/calls/`. Numbers, the rule for a find, what was checked by eye and what fails on Seattle: [MODEL_CARD.md](MODEL_CARD.md), section "Seattle, the chosen city". `finds.json` is `{"summary": {rule, counts}, "finds": [...]}`; a find has `id`, `class`, `hazards` (zone -> share of the block), `hazard_values`, `lat`, `lon`, `box` [west, south, east, north], `confidence`, `chip` and the `call_id`s of scene, hazard grid and label grid.

## Model card

`MODEL_CARD.md` is the model card. `failure_chips.py` writes the failure chips, `fill_card.py` refills its generated tables from `results/`.

## Blind Seattle review

The original 69-case experiment is pinned in `results/seattle/frozen-69/finds.geojson`; its hash matches the locked AI receipt. `replay_original_blind_review.py` points the unchanged frozen scorer at that snapshot. The current publication pool is 65 finds; the original 69 anonymous boxes and AI labels/scores remain unchanged

For a **20-minute, no-setup, prediction-visible outside check**, send only [review.html](../docs/bonus-review/review.html) (download then double-click; all imagery is embedded). [Instructions, blank CSV and recording commands](../docs/bonus-review/README.md) explain the seeded random ten and full-list appendix. **One AI review exists and zero human reviews have been returned**; a prepared kit or blank table is not a human review. The human scorer writes separate `human-review-*.csv/json` files and never edits the AI labels or score. The pack shows the model class but no AI verdicts

The protocol below remains frozen in `ad61f180`. It is a separate experiment: the new visible-prediction pack must never be described as a blind review

Give each outside reviewer a separate copy of [the blank GeoJSON](results/seattle/blind-review.geojson) and the instructions below. Keep predictions, chips, reference labels and other reviewers’ answers private until each file is locked.

Open the boxes over dated aerial imagery as close as possible to the target date. For each whole box record the dominant cover as `built` (developed surfaces), `green` (vegetation) or `other`. Use `uncertain` for mixed, obscured or ambiguous cases. Leave unexamined labels blank. Record the imagery provider or URL in `image_source`, acquisition date in `image_date` and any caveats in `notes`. Preserve every box and case ID.

Regenerate the blank map with `uv run python bonus_model/replay_original_blind_review.py --write`. Score each locked copy separately with `uv run python bonus_model/replay_original_blind_review.py --score path/to/copy.geojson`. Report all four outcome counts. Hazard groups overlap. The full-list total counts each box once.

## Returned review: AI reviewer (Codex), not a human (#i42)

All 69 anonymous boxes were examined over [King County/EagleView's 2025 aerial mosaic](https://gismaps.kingcounty.gov/arcgis/rest/services/BaseMaps/KingCo_Aerial_2025/MapServer). Acquisition **year** is documented; exact flight dates relative to the target 2025-06-08 are unknown. The [locked labels](results/seattle/codex-blind-labels-20261206.geojson) preserve every geometry and case ID, observations, tentative class, subjective confidence, uncertainty, source URL and acquisition-year caveat. No model predictions, labeled finds, chips, reference maps or other reviewer answers were opened before committing the labels. Label SHA-256: `02900a1c0093d4ee50f2ddc8426301e84fc45be12aa0153fe114981d129a8f2e`.

These are **one AI review and zero human reviews**, covering the original 69-find list (not the current 65-find publication pool), separately from the 10 presentation finds. The unchanged frozen scorer gives the following [counts](results/seattle/codex-blind-score-20261206.json); overlapping hazard rows must not be added:

| Group | Agree | Disagree | Uncertain | Missing |
|---|---:|---:|---:|---:|
| Original reviewed boxes | 65 | 0 | 4 | 0 |
| Model: built | 39 | 0 | 4 | 0 |
| Model: green | 26 | 0 | 0 | 0 |
| Landslide | 34 | 0 | 2 | 0 |
| Liquefaction | 30 | 0 | 3 | 0 |
| Wildfire | 16 | 0 | 0 | 0 |
| River flood | 15 | 0 | 0 | 0 |
| Coastal flood | 1 | 0 | 0 | 0 |

Agreement among decisive labels is 39/39 built and 26/26 green. Against all model-class boxes it is 39/43 built and 26/26 green, with the four built cases unresolved. **Disagreement list: empty**. No definite model errors were found; uncertain labels are not agreements or disagreements.

**Historical proposal by AI reviewer (Codex), not a human:** drop the four uncertain boxes. Felix’s 6 December “commit and merge all changes” instruction adopts that publication choice: 65 finds, 39 built and 26 green, without replacements. The following table records why the original review was uncertain:

| Find | Anonymous case | Why uncertain |
|---|---|---|
| `seattle-071` | `b4df0e097c9f` | Houses and streets interspersed with large lawns and tree crowns; developed majority not secure |
| `seattle-088` | `121e95bc61f9` | Narrow houses and alleys mixed with broad tree crowns and lawns; marginal whole-box majority |
| `seattle-089` | `6b97a9feeea9` | Housing and paved streets alternate with lawns, including a large open lawn |
| `seattle-094` | `470983548cfb` | Small houses and streets closely mixed with lawns and tree crowns |

For a random 10-find draw, let `r` be mean judge correctness of the 65 retained agreements and `q` that of the four uncertain cases. Expected points before are `10 × (65r + 4q) / 69`; after the proposed exclusion, `10r`. Under the explicit scenario `r=1, q=0`, this is **9.42 → 10.00** (+0.58); `r=1, q=0.5` gives **9.71 → 10.00**; `r=1, q=1` gives **10.00 → 10.00**. These are conditional sensitivity calculations, not measured judge-score forecasts; neither probability is known. Exclusion helps only if `q < r`.

AI agreement is not ground truth, and selecting the retained set on this review makes its agreement rate optimistic. This review does not independently validate hazard layers, pixel accuracy or building counts. Reproduce all class/hazard outcomes with `uv run python bonus_model/replay_original_blind_review.py --score bonus_model/results/seattle/codex-blind-labels-20261206.geojson`.
