# Bonus model: design, why this one, what is next

Ticket #i19. The measured results, data and limits are in [bonus_model/MODEL_CARD.md](../../bonus_model/MODEL_CARD.md). Seattle is the chosen city; the eight other cities below are the historical test set. **The scored bonus list is [65 Seattle U-Net finds](../../bonus_model/results/seattle/finds.md): 39 built, 26 green**. One [AI review](../../bonus_model/README.md#returned-review-ai-reviewer-codex-not-a-human-i42) of the original 69-find list agreed on 65, was uncertain on 071, 088, 089, 094; zero human reviews so far. The uncertain finds are excluded under Felix’s instruction to commit and merge all changes; the original 69-case AI review is preserved

The U-Net's green / built / bare / water classes are not the brief's four named classes: built is built-up area, not single buildings; green includes forest and fields, not only parks; building sites fail (bare IoU 0.025); liveable areas are not covered. Only built and green are reported as finds

The separate [land use classifier](../../bonus_model/landuse/README.md) is our step toward the brief's four named classes: ConvNeXt-Tiny, 78.9% accuracy on 568 fresh fMoW sites, **not run on Seattle**, with target-city validation #i52 open. Neither satellite model feeds the plan; outputs serve only the twin map layer, find list, `/satellite.html` and `/landuse.html`

## What was asked

Felix, 5 December 2026, dictated: "wäre auch cool wenn wir eine wissenschaftlich krasse aktion hätten. also eigenes model und z.b. backtesting auf historischen daten wo wir zeigen können, dass wir eine gewisse accuracy haben." Later the same day: "lass uns schauen ob wir vergangene datensätze zu katastrophen finden (egal welcher art) und dann können wir dort drauf trainieren", and on forecasting: "wir können auf timeseries forecasting machen und da ein foundation model von einem lab oder so nehmen oder wir machen tree based lgbm model."

The brief's bonus (+10): "A model we train that spots what already stands in a hazard zone from satellite images alone (buildings, building sites, parks, liveable areas). They check 10 of its finds by eye against the imagery and their hazard layers."

## Three readings of "backtesting on historical data"

| Reading | What it tests | Verdict |
|---|---|---|
| 1. Hold-out in place and time: train on some cities and one year, test on a city never seen and on scenes of other years | Our model | **Built.** It is the only reading that scores the model the bonus asks for, and every input comes from toolkit calls with a receipt |
| 2. Growth into hazard zones: what was built inside a zone between an early and a late scene | Our model, on change | Not claimed. The 2018 and 2025 predictions of a tile differ on 4% to 17% of the cells, and that mixes real change with model noise. Needs change labels to be honest |
| 3. Event backtest: a documented historic flood against the toolkit's worst-case zone | The hazard layer, not our model | Not built. Worth doing for the pitch ("the 1-in-500-year zone contains the flood of year X"); data sources below. Its numbers would carry no toolkit receipt |

## The accuracy claim we can make

On cities the model never saw, 85.8% of 22,166,511 cells of 10 m get the class of ESA WorldCover, and built-up land is found with F1 0.873. On scenes 3 to 4 years away from the training year the accuracy is 0.857 and 0.854, against 0.863 in the training year. Per held-out tile the accuracy runs from 0.792 to 0.942.

What the claim is not: accuracy against ground truth (the reference is WorldCover, itself a model), a count of buildings (10 m cells give built-up area), or a detector of building sites (bare ground: IoU 0.025). One seed, one tile per city.

## Why a small U-Net on colour images

- The link `find_scenes` returns is the true-colour image, so colour is what has a receipt
- No rented GPU is live ([credits.md](../credits.md)). A 1.9-million-parameter U-Net trains in 3 minutes per fold on the Mac's own GPU; all 8 folds took about 25 minutes
- A per-pixel tree baseline was run on the same folds to show what the network adds: 4.8 points of accuracy, most of it on water; on built-up land only F1 0.873 against 0.852. This matches the literature note in [literature-2025-2026.md](literature-2025-2026.md), clusters 9 and 10: at 10 m it is density, not footprints

## What a GPU would add

Hypothesis, not measured:

- A pretrained encoder (segmentation_models.pytorch, or a foundation model as in cluster 9) and all Sentinel-2 bands. The scene folder that `find_scenes` points into also holds the near-infrared band; it should fix most of the water and bare-ground failures in the model card. Falsified if a run with infrared does not raise water and bare IoU on the same folds
- More tiles per city and more cities (each tile is 5 toolkit calls), and 3 to 5 seeds for error bars
- None of it changes the 10 m limit. Footprints need sharper imagery, which the toolkit does not give

Spending credits or money is Felix's decision ([AUTO-2]).

## Forecast with backtest, compared

Felix's second idea. A time-series forecast (LightGBM on lagged gauge or discharge values, or a pretrained time-series model) is about 4 to 6 hours once the data is in hand; getting the data is the hard part (table in [disaster-datasets.md](disaster-datasets.md)). The claim it supports is skill on held-out years for one gauge, a few days ahead. The organisers say the worst case is assumed, not forecast (Marek Miltner, 5 December: "assume all present hazards tied to the selected location are cranked up to 11"), the toolkit has no time series, and the bonus names a satellite model. So it would be a Smart or Flair feature (an early-warning system), not the bonus. Effort is similar; the satellite model is the one the brief pays for.

## Past-disaster datasets

Researched in [disaster-datasets.md](disaster-datasets.md): 9 imagery sets and 10 tabular or time-series sets, each with what was read on its page and what was not verified. Our pick, if Felix wants a second model:

1. **Sen1Floods11** (hand-labelled flood water on Sentinel imagery, about 14 GB, bucket download): a flood-water model with whole events held out. Estimate 8 to 10 hours, not measured; licence not stated on its page
2. **Copernicus EMS flood delineations** for reading 3 above: a real flood footprint against the 1-in-500-year zone. No training, a few hours, and it tests the layer the whole score rests on

Neither is started. Both are tickets on the board.

## How it was built

1. 44 toolkit calls, all logged under `data/calls/` by `bonus_model/ingest_calls.py`: per city one `export_grid` of `land_cover` at 10 m, one of the hazard layers at 20 m, and `find_scenes` for 2018, 2021 and 2025
2. `build_dataset.py` clips each scene to its tile
3. `train.py` runs the 8 folds, `finds.py` picks the finds, `fill_card.py` writes the tables of the model card from the result files

Things the toolkit taught us on the way: the 10 m hazard export is refused (29 bands exceed the cell limit; 20 m fits); the account runs 2 slow calls at a time; `find_scenes` picks the least cloudy scene of the whole period, which for Hamburg 2021 was 20 December, so the period was narrowed to May to September; scenes can cover a tile only in part (New Orleans and Jakarta, 2018 and 2025).

## Seattle (#i31, 5 December)

The model was run on the chosen city without training on it: 9 tiles, 3 scenes, 7,492,121 cells. Agreement with WorldCover 0.825 (2018), 0.833 (2021) and 0.679 (2025; that scene's water is called green on 39% of the water cells). Built precision is 0.61, lower than on any backtest city: residential streets under trees come out as built where WorldCover says tree cover. 780 blocks of 160 m pass the label-free rule; 100 were shortlisted, and 69 survive the city/footprint/canopy publication screen. Tables, the rule and the checks: [MODEL_CARD.md](../../bonus_model/MODEL_CARD.md), section "Seattle, the chosen city".
