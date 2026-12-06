# Model card: land use from Sentinel-2, laid over hazard zones

Ticket #i19. Trained and measured on 5 December 2026; Seattle publication and review checked on 6 December. Sources: the original `results/metrics.json`, `results/zone_area.json`, `results/finds.json`, current `results/seattle/` outputs and review, and the separate `landuse/results/parallel/` experiment. The tables marked "generated" are filled in by `fill_card.py`, not typed.

## Scored bonus: the Seattle U-Net find list

**[65 Seattle finds](results/seattle/finds.md): 39 built, 26 green**. One [AI reviewer](README.md#returned-review-ai-reviewer-codex-not-a-human-i42) of the original 69-find list agreed on 65, was uncertain on 4 (071, 088, 089, 094), with zero disagreements; **zero human reviews** so far. All four uncertain finds are excluded under Felix’s instruction to commit and merge all changes; the original 69-case AI review is preserved

The U-Net predicts green / built / bare / water; finds report built and green only. Against the brief's buildings / building sites / parks / liveable areas: built is built-up area, not single buildings; green includes forest and fields, not only parks; building sites fail (bare IoU 0.025); liveable areas are not covered

**Neither satellite model feeds the plan**. Their outputs serve only the twin map layer, the find list, `/satellite.html` and `/landuse.html`; the plan uses the toolkit grids through `tools/rehousing.py` and `tools/designer.py`

## In one paragraph

A small U-Net (1,927,108 parameters, trained from scratch) reads a 10 m Sentinel-2 true-colour image and gives each cell one of four classes: green, built, bare, water. Laid over the PangeAI toolkit's hazard zones it lists what stands in harm's way. Backtest: each of 8 cities on 4 continents was classified by a model that never saw that city, on scenes from 2018, 2021 and 2025. Over 22,166,511 held-out cells, 85.8% get the class of the reference map, and built-up land is found with F1 0.873 (precision 0.828, recall 0.922). The score is the same on scenes 3 to 4 years away from the training year. It does not find bare ground (building sites).

## What it does and does not do

| Does | Does not |
|---|---|
| Marks built-up land, green land and water per 10 m cell from the image alone | Outline single buildings: at 10 m a house is one or two cells, so the output is built-up area, not footprints |
| Works on a city it was not trained on (that is what the backtest measures) | Find building sites or bare ground: IoU 0.025, the class is under 1% of the cells |
| Works on a scene from another year and season | Predict a hazard. The hazard zones come from the toolkit; the model only says what stands inside them |
| Lists finds inside a hazard zone with coordinates, hazard value and an image chip | Tell a park from a forest or a field: all vegetation is "green" |

## Land use classifier: our step toward the brief's four named classes, tested on fMoW, not run on Seattle

Separate experiment (#i50, #i55): **ConvNeXt-Tiny, 78.9% accuracy on 568 fresh fMoW sites**. It produces no Seattle finds; target-city validation #i52 remains open

The original Sentinel-2/WorldCover scores above remain a four-class land-cover task. A separate high-resolution crop classifier now learns five functional groups from fMoW's source categories and human-reviewed target boxes: selected non-residential buildings/facilities, construction, parks, residential and other. Residential is Felix's definition of the requested liveable-area class; actual habitability is not inferred. Source boxes determine the crop inputs, so this is not an automatic localisation benchmark over unannotated cities. See [the complete data/protocol/results](landuse/README.md).

| Functional experiment | Evaluation cohort | Accuracy | Macro F1 |
|---|---|---:|---:|
| Initial ResNet-18, seeds 0 / 1 / 2 | Same original 300 crops | .660 / .687 / .737 | .613 / .650 / .701 |
| Initial fixed seed-0 checkpoint, re-evaluated | 568 fresh locations | .6972 | .6571 |
| Expanded ConvNeXt-Tiny seed 1, selected using validation only | Same 568 fresh locations | .7887 | .7302 |

The expanded dataset has 3,000 training, 600 validation and 568 fresh test crops; no earlier test observation, annotation ID or exact image hash enters any expanded split. Six H100 trials compare ResNet-18, ResNet-50 and ConvNeXt-Tiny with two seeds each; all six complete validation reports select the winner before a once-only final score. The selected checkpoint and cutoffs are frozen in `landuse/results/parallel/selection.json`. Different upstream pretraining and more training data contribute to this comparison; improvement cannot be attributed solely to architecture.

On the fresh test, construction precision/recall/F1 is .629/.440/.518 (50 reference sites), parks .696/.780/.736 (50), residential .811/.600/.690 (100), buildings/facilities .800/.880/.838 (250), and other .836/.907/.870 (118). The validation-derived abstention rule retains 379/568 predictions with 91.29% agreement among retained cases. Construction retains only 10/50 reference cases (10/10 retained predictions correct); parks retain 32/50 (32/33 retained predictions correct). These small counts do not guarantee future precision. `/landuse.html` exposes all 568 cases and errors plus the older experiment.

Six training trials completed in 145.796 seconds on NVIDIA H100 80 GB, final inference in 8.3 remote / 16.442 end-to-end seconds. Billing/stopped-app receipts are in `landuse/results/parallel/`; cost snapshots are provisional. Selected weights remain on the Modal Volume with their SHA-256 recorded in the frozen selection. No target-city high-resolution search or transfer to our 10 m scenes has been validated (#i52), and these crop scores do not change the current 69 Seattle U-Net finds or prove ten judge-ready city finds.

## Intended use of the original map

The brief's bonus: "A model we train that spots what already stands in a hazard zone from satellite images alone (buildings, building sites, parks, liveable areas)", of which the judges check 10 finds by eye. Use it for that list and for a map layer "what the model sees" in the twin. Do not use its area sums as exposure numbers for the score: the toolkit is the yardstick there, and the model over-counts built-up land (see "Area inside the zones").

Seattle is the chosen city. Its current 69-find list is separate from the historical eight-city evaluation below; Seattle inference uses `results/model_all.pt`, trained on those eight other cities.

## Training data

All of it comes from logged toolkit calls; `data/manifest.json` lists the `call_id` of every file.

| What | Source | Detail |
|---|---|---|
| Images | `find_scenes`: least cloudy Sentinel-2 L2A true-colour scene of the year at a point in the tile | 24 scenes, 3 per city (2018, 2021, 2025), clipped to the tile and resampled (bilinear) to the label grid. 8-bit red, green, blue; no infrared |
| Labels | `export_grid`, layer `land_cover` at `cell_m` 10: ESA WorldCover 2021 v200 | 11 classes merged into 4: green (tree cover, shrubland, grassland, cropland, wetland, mangroves, moss and lichen), built (built-up), bare (bare, snow and ice), water |
| Hazard zones | `export_grid` at `cell_m` 20: `flood_river`, `flood_coast`, `landslide`, `liquefaction`, `wildfire` with their `in_zone` bands | Used only after prediction, to pick the finds. Never an input of the model |
| Independent check | Same export: `built_surface` (JRC GHSL 2025, 100 m) | Not used in training |

One tile per city, about 8 by 10 km, 980 by 980 cells (EPSG:4326, cell 1/11132 degree). Label share over the 8 tiles: built 23% (Wellington) to 65% (New Orleans), bare under 1% everywhere.

<!--SCENES-->
| Tile | Box (west, south, east, north) | Scene 2018 | Scene 2021 | Scene 2025 | Labels | Hazards |
|---|---|---|---|---|---|---|
| Lisbon | [-9.2, 38.69, -9.112, 38.778] | 2018-09-25 `96124808a286496e` | 2021-10-19 `9f918cfe5b77ad61` | 2025-09-25 `3aa35c5157c13398` | `285b6c7209767369` | `21a8fa08a85bc629` |
| Hamburg | [9.93, 53.5, 10.018, 53.588] | 2018-05-20 `6d7473e90e85c529` | 2021-06-18 `44e075bd92769318` | 2025-06-12 `75a6a7d6f7f1fe1d` | `beb37b64cd1197d6` | `2de94acbb507b0e3` |
| San Francisco | [-122.45, 37.73, -122.362, 37.818] | 2018-07-09 `9e05d849c2b719be` | 2021-12-10 `474ffe87f6a023a9` | 2025-03-24 `e28b59ade8fb7617` | `89d225437610ceec` | `98189a794210f0e0` |
| New Orleans | [-90.12, 29.92, -90.032, 30.008] | 2018-10-28 `cee668c62f79f251` | 2021-11-16 `83c114bf7887dfd7` | 2025-12-20 `7d8ae54f1f52dadd` | `e121c520f33f9e60` | `9c1e6eaa3c252e30` |
| Kōchi | [133.5, 33.52, 133.588, 33.608] | 2018-03-30 `b267957e5460ffc6` | 2021-05-23 `166d7d67a561b7b8` | 2025-03-23 `e61b402eb8364a47` | `453aee64bb285f52` | `bbdae5f79685c7ed` |
| Jakarta | [106.78, -6.17, 106.868, -6.082] | 2018-08-13 `c783ce28aca0d5d0` | 2021-07-18 `50163e2b704b79ed` | 2025-08-26 `b503775985deed0c` | `5e65779ee93abd0b` | `fef47284b3832f01` |
| Wellington | [174.74, -41.33, 174.828, -41.242] | 2018-03-10 `9bbe922792379030` | 2021-02-02 `71e266059b4a581c` | 2025-02-21 `1c40e16dbde54215` | `b889646db041599c` | `7376b8a6b8f5035e` |
| Cape Town | [18.4, -33.98, 18.488, -33.892] | 2018-03-27 `e58fd8d1de2eba49` | 2021-06-19 `a4a2dc082d9c3270` | 2025-05-04 `a51fd7a89e3f874a` | `a15ea23833fbc906` | `cd6670d2d3b2e360` |
<!--/SCENES-->

Known errors of the labels:

- WorldCover is itself a model's output (from Sentinel-1 and Sentinel-2 of 2021), not ground truth. Its accuracy was not checked here. The backtest measures agreement with WorldCover
- Its built-up class follows single roofs and roads. In low-density suburbs it marks houses red and gardens green, cell by cell (chip Wellington below). The model draws the neighbourhood as one built-up area; that counts as error
- The label is from 2021. Scenes of 2018 and 2025 are scored against it, so real change between the years counts as model error

## Split and backtest design

Felix asked for "backtesting auf historischen daten, wo wir zeigen können, dass wir eine gewisse accuracy haben". Two hold-outs at once:

1. **Place.** Leave one city out: 8 folds; each trains on the 2021 scenes of 7 cities and is scored on the 8th. No cell of the test city is seen in training
2. **Time.** The fold's model, trained on 2021 scenes only, also classifies the held-out city's 2018 and 2025 scenes: other dates, other seasons, in 2025 partly another satellite (Sentinel-2C)

Same folds for a baseline: gradient-boosted trees per cell on 9 features (the cell's colour, mean and spread of the 5 by 5 cells around it), 150,000 cells per training city.

Training: 1,500 steps, batch 24, crops of 128 cells, AdamW with one-cycle learning rate 0.002, cross-entropy with weight 3 on bare, flips, quarter turns and colour jitter, each scene standardised by its own mean and spread. One seed (0). About 3 minutes per fold on the Mac's GPU (MPS), 173 to 192 s measured.

## Results

### Explicit functional categories (#i50)

A separate high-resolution crop classifier now evaluates buildings/built facilities of selected types, construction sites, parks, residential areas and background alternatives using fMoW's human-reviewed category/box annotations. It uses a frozen 1,200 training / 300 validation / 300 test location split. Three ResNet-18 seeds give test accuracy 0.660–0.737 and macro F1 0.613–0.701; the six-colour-feature baseline gives 0.423 / 0.296 on the same 300 crops. This is a different task and reference from the WorldCover scores below. Construction precision is only 0.351 and park precision 0.457 for the predeclared seed-0 gallery; these classes are not ready for confident hazard-zone finds.

Data, licences, full per-class measurements, split limitations and reproducible commands are in [landuse/README.md](landuse/README.md). The website exposes the original 300 test predictions and the expanded 568-site test separately at `/landuse.html`. This crop-classification experiment has not run on Seattle, has no validated transfer score on the 10 m city imagery and does not replace the current 69 Seattle U-Net finds.

### Three-seed Modal backtest of the original U-Net (#i32, 5 December 2026)

The same scratch-trained RGB U-Net and 8 leave-one-city-out folds were repeated on Modal's Tesla T4 with seeds 0, 1 and 2, batch 24 and 1,500 steps per fold. The 24 fold runs and assembly completed in 660.0 seconds wall time with at most 8 containers. Each seed scored the same 22,166,511 held-out city/scene cells against WorldCover 2021. Seeds repeat those cells, not independent examples. The original single-seed Mac result is included below; hardware can change the last digits.

| Model | Seed | Accuracy | Built precision | Built recall | Built F1 | Bare IoU | Water IoU |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original Mac U-Net | 0 | 0.858 | 0.828 | 0.922 | 0.873 | 0.025 | 0.900 |
| Modal T4 U-Net | 0 | 0.856 | 0.823 | 0.927 | 0.872 | 0.025 | 0.897 |
| Modal T4 U-Net | 1 | 0.858 | 0.822 | 0.929 | 0.872 | 0.018 | 0.906 |
| Modal T4 U-Net | 2 | 0.858 | 0.833 | 0.917 | 0.873 | 0.022 | 0.889 |

The repeat runs support a similar pooled score, not a solution to the bare-ground problem. The three sets of held-out prediction rasters, confusion matrices and the 24-fold training audit are under `results/modal-rgb-unet-20261205/`; they are isolated from the original demo predictions. No new set of 10 finds has been visually verified. Repeated tuning against these eight cities limits their value as a final independent test.

### Pretrained RGB experiment (#i32, 5 December 2026)

An additional experiment used an ImageNet-pretrained `timm/resnet18.a1_in1k` encoder in a U-Net, with the same 8 held-out cities, 2018/2021/2025 scenes, WorldCover labels, valid-cell rule and 1,500 training steps as above. It used RGB only, not infrared, and batch size 8 rather than the original's 24; the architecture and batch size both changed, so this is not an isolated test of pretraining. Three seeds were run independently. Each seed scores the same 22,166,511 cells; the repeated cells are not independent extra test examples. The 24 model runs took 1,192 seconds in total on the Mac MPS device (per-run durations 44–57 seconds, including prediction; not end-to-end elapsed time).

| Model | Seed | Accuracy | Built precision | Built recall | Built F1 | Bare IoU | Water IoU |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original U-Net | 0 | 0.858 | 0.828 | 0.922 | 0.873 | 0.025 | 0.900 |
| Pretrained RGB | 0 | 0.859 | 0.825 | 0.934 | 0.876 | 0.026 | 0.886 |
| Pretrained RGB | 1 | 0.857 | 0.813 | 0.943 | 0.873 | 0.018 | 0.893 |
| Pretrained RGB | 2 | 0.859 | 0.816 | 0.945 | 0.876 | 0.014 | 0.892 |

The new model's built precision and water IoU are lower for every seed. On Wellington 2021, built F1 is 0.710–0.730 versus 0.747 for the original, and precision is 0.553–0.579 versus 0.602. On Kōchi 2021, the difficult water class scores 0.122–0.242 IoU versus 0.142 for the original. Bare IoU remains poor. This experiment did not replace the original model; its current publication set is the 69 Seattle finds. New finds were not generated or visually checked for this experiment. The baseline has one seed, so this comparison does not estimate its run-to-run variability.

Test images are standardised using each complete test scene's own channel statistics, without test labels; this is transductive preprocessing. The same cities have now been used to compare variants, so an additional untouched city and independent visual assessment are needed for a final external test. WorldCover remains a model-derived reference rather than ground truth.

The [encoder model card](https://huggingface.co/timm/resnet18.a1_in1k) declares Apache-2.0; the [segmentation-models-pytorch code](https://github.com/qubvel-org/segmentation_models.pytorch/blob/main/LICENSE) is MIT-licensed. Check source and pretrained-model terms for the intended use. Complete per-fold scores are in `results/experiment_rgb/`, with pooled results generated by `summarise_rgb.py`. Infrared inputs remain unavailable here; see #i36.

Scored cells: every cell of the tile that the scene covers and the label export fills. 8 tiles per year.

| Model | Scene year | Cells | Accuracy | IoU built | IoU green | IoU water | IoU bare | Built precision | Built recall | Built F1 |
|---|---|---|---|---|---|---|---|---|---|---|
| U-Net | 2018 | 7,257,901 | 0.857 | 0.773 | 0.636 | 0.905 | 0.022 | 0.814 | 0.939 | 0.872 |
| U-Net | 2021 (training year) | 7,655,022 | 0.863 | 0.782 | 0.658 | 0.890 | 0.036 | 0.846 | 0.912 | 0.878 |
| U-Net | 2025 | 7,253,588 | 0.854 | 0.766 | 0.635 | 0.904 | 0.015 | 0.824 | 0.917 | 0.868 |
| U-Net | all three | 22,166,511 | 0.858 | 0.774 | 0.643 | 0.900 | 0.025 | 0.828 | 0.922 | 0.873 |
| Baseline | 2018 | 7,257,901 | 0.803 | 0.740 | 0.556 | 0.725 | 0.020 | 0.814 | 0.890 | 0.851 |
| Baseline | 2021 | 7,655,022 | 0.809 | 0.743 | 0.568 | 0.734 | 0.023 | 0.825 | 0.883 | 0.853 |
| Baseline | 2025 | 7,253,588 | 0.818 | 0.745 | 0.581 | 0.778 | 0.013 | 0.817 | 0.895 | 0.854 |
| Baseline | all three | 22,166,511 | 0.810 | 0.743 | 0.568 | 0.745 | 0.019 | 0.819 | 0.889 | 0.852 |

Reading:

- **Time:** accuracy 0.857 and 0.854 on the 2018 and 2025 scenes against 0.863 on the training year. The model does not depend on the scene's date
- **Place:** accuracy per held-out tile runs from 0.792 (Hamburg 2025) to 0.942 (Jakarta 2018); built F1 from 0.747 (Wellington 2021) to 0.949 (Jakarta 2018). The spread between cities is the honest error bar, not the pooled number
- **Against the baseline:** the U-Net is 4.8 points more accurate (0.858 against 0.810) and much better on water (IoU 0.900 against 0.745). On built-up land the gain is small (F1 0.873 against 0.852): colour alone already finds most of it. In Lisbon the baseline is ahead (accuracy 0.843 against 0.833 on 2021)
- **Bias:** recall is higher than precision. The model calls too much land built, most of all in Wellington (precision 0.60 to 0.62) and Cape Town (0.67 to 0.76)

Per held-out tile, U-Net (generated):

<!--PER_CITY-->
| Held-out tile | Scene | Cells | Accuracy | IoU built | IoU green | IoU water | Built precision | Built recall | Built F1 | Baseline accuracy | GHSL r |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Lisbon | 2018-09-25 | 960,400 | 0.815 | 0.745 | 0.431 | 0.951 | 0.754 | 0.984 | 0.854 | 0.842 | 0.74 |
| Lisbon | 2021-10-19 | 960,399 | 0.833 | 0.762 | 0.491 | 0.973 | 0.771 | 0.984 | 0.865 | 0.843 | 0.75 |
| Lisbon | 2025-09-25 | 960,400 | 0.817 | 0.746 | 0.434 | 0.965 | 0.754 | 0.987 | 0.855 | 0.840 | 0.73 |
| Hamburg | 2018-05-20 | 960,400 | 0.842 | 0.779 | 0.596 | 0.821 | 0.905 | 0.849 | 0.876 | 0.780 | 0.73 |
| Hamburg | 2021-06-18 | 960,400 | 0.837 | 0.766 | 0.592 | 0.819 | 0.918 | 0.823 | 0.868 | 0.795 | 0.71 |
| Hamburg | 2025-06-12 | 952,660 | 0.792 | 0.725 | 0.538 | 0.715 | 0.930 | 0.766 | 0.840 | 0.739 | 0.68 |
| San Francisco | 2018-07-09 | 959,420 | 0.911 | 0.892 | 0.348 | 0.918 | 0.909 | 0.980 | 0.943 | 0.832 | 0.87 |
| San Francisco | 2021-12-10 | 959,404 | 0.922 | 0.884 | 0.483 | 0.951 | 0.934 | 0.942 | 0.938 | 0.853 | 0.86 |
| San Francisco | 2025-03-24 | 959,420 | 0.929 | 0.891 | 0.481 | 0.969 | 0.930 | 0.955 | 0.943 | 0.885 | 0.86 |
| New Orleans | 2018-10-28 | 837,606 | 0.811 | 0.755 | 0.544 | 0.753 | 0.871 | 0.850 | 0.860 | 0.733 | 0.45 |
| New Orleans | 2021-11-16 | 959,416 | 0.793 | 0.732 | 0.523 | 0.740 | 0.866 | 0.825 | 0.845 | 0.722 | 0.33 |
| New Orleans | 2025-12-20 | 837,608 | 0.800 | 0.744 | 0.491 | 0.845 | 0.843 | 0.864 | 0.853 | 0.792 | 0.43 |
| Kōchi | 2018-03-30 | 960,400 | 0.903 | 0.807 | 0.855 | 0.759 | 0.816 | 0.986 | 0.893 | 0.803 | 0.88 |
| Kōchi | 2021-05-23 | 960,400 | 0.888 | 0.853 | 0.851 | 0.142 | 0.889 | 0.954 | 0.920 | 0.812 | 0.92 |
| Kōchi | 2025-03-23 | 960,400 | 0.907 | 0.814 | 0.854 | 0.816 | 0.824 | 0.985 | 0.897 | 0.815 | 0.89 |
| Jakarta | 2018-08-13 | 665,239 | 0.942 | 0.903 | 0.504 | 0.971 | 0.943 | 0.955 | 0.949 | 0.881 | 0.93 |
| Jakarta | 2021-07-18 | 958,441 | 0.934 | 0.901 | 0.486 | 0.958 | 0.975 | 0.922 | 0.948 | 0.888 | 0.92 |
| Jakarta | 2025-08-26 | 665,239 | 0.925 | 0.870 | 0.464 | 0.968 | 0.958 | 0.904 | 0.931 | 0.874 | 0.92 |
| Wellington | 2018-03-10 | 957,328 | 0.846 | 0.609 | 0.716 | 0.975 | 0.617 | 0.980 | 0.757 | 0.814 | 0.86 |
| Wellington | 2021-02-02 | 958,412 | 0.838 | 0.596 | 0.698 | 0.976 | 0.602 | 0.985 | 0.747 | 0.807 | 0.85 |
| Wellington | 2025-02-21 | 958,441 | 0.844 | 0.603 | 0.710 | 0.977 | 0.609 | 0.982 | 0.752 | 0.812 | 0.86 |
| Cape Town | 2018-03-27 | 957,108 | 0.806 | 0.670 | 0.621 | 0.852 | 0.674 | 0.991 | 0.803 | 0.753 | 0.83 |
| Cape Town | 2021-06-19 | 938,150 | 0.854 | 0.719 | 0.729 | 0.893 | 0.755 | 0.938 | 0.836 | 0.755 | 0.85 |
| Cape Town | 2025-05-04 | 959,420 | 0.834 | 0.720 | 0.685 | 0.806 | 0.739 | 0.966 | 0.837 | 0.799 | 0.84 |
<!--/PER_CITY-->

Independent check, not against WorldCover: the predicted built share per 100 m block against the GHSL built surface 2025 (about 9,600 blocks per tile). Pearson r is 0.68 to 0.93 in seven cities and 0.33 to 0.46 in New Orleans (column "GHSL r" above). Why New Orleans is low was not looked into.

Stability between years: the 2018 and 2025 predictions of a tile give the same class on 83% (Hamburg) to 96% (Kōchi, Wellington) of the cells. The rest mixes real change with model noise; the two were not separated, so no "new buildings since 2018" claim is made.

### Area inside the zones

Built-up area inside each hazard zone of the 8 tiles, model (2025 scene) against WorldCover, summed over the tiles where the zone exists (generated; per tile in `results/zone_area.json`):

<!--ZONE-->
| Hazard | Tiles with the zone | Zone on land, km² | Built, model, km² | Built, WorldCover, km² | Model / WorldCover | Green, model, km² | Green, WorldCover, km² |
|---|---|---|---|---|---|---|---|
| `flood_river` | 8 | 116.7 | 87.1 | 83.8 | 1.04 | 29.4 | 29.5 |
| `flood_coast` | 7 | 18.4 | 15.0 | 10.3 | 1.45 | 3.4 | 5.2 |
| `landslide` | 5 | 183.3 | 78.8 | 58.3 | 1.35 | 90.2 | 112.5 |
| `liquefaction` | 5 | 102.1 | 73.6 | 69.3 | 1.06 | 16.7 | 19.4 |
| `wildfire` | 7 | 185.1 | 104.3 | 82.0 | 1.27 | 79.3 | 101.4 |
<!--/ZONE-->

The model's built-up area in a zone is larger than WorldCover's for most hazards. Part is the over-prediction above, part may be building since 2021; not separated.

## Historical eight-city evaluation finds (not the Seattle submission)

`results/finds.md` preserves the historical evaluation: 10 finds per city, 80 in all, separate from the current 69 Seattle finds. Each has a chip, coordinates, class, hazard, hazard value, area, confidence and receipts. A find is a 160 m block in which at least 60% of the cells are one class and in the zone. For every city the finds come from the model that never saw it.

WorldCover agrees with the model's class on 78 of the 80 finds (41 of 41 built, 37 of 39 green). The finds are the model's most confident blocks, so this is not the accuracy of a random cell; that is the table above.

Ten of them, one built find in a flood zone per city where there is one (generated). Chip: left the Sentinel-2 image of 2025, right the model's classes (built red, green, water blue; pale outside the zone), yellow box the find.

<!--TOP10-->
| Find | Chip | Class | Hazard | Hazard value | Lat, lon | Area in zone, m² | WorldCover agrees (share) | Scene and receipt | Hazard receipt |
|---|---|---|---|---|---|---|---|---|---|
| lisbon-09 | ![lisbon-09](results/finds/lisbon_09.jpg) | built | `flood_river` | 5.31 | 38.72413, -9.11305 | 19970 | 0.94 | 2025-09-25 `3aa35c5157c13398` | `21a8fa08a85bc629` |
| hamburg-09 | ![hamburg-09](results/finds/hamburg_09.jpg) | built | `flood_river` | 3.15 | 53.5183, 10.004 | 15212 | 1.0 | 2025-06-12 `75a6a7d6f7f1fe1d` | `2de94acbb507b0e3` |
| san_francisco-08 | ![san_francisco-08](results/finds/san_francisco_08.jpg) | built | `flood_coast` | 1.0 | 37.78, -122.38611 | 20235 | 1.0 | 2025-03-24 `e28b59ade8fb7617` | `98189a794210f0e0` |
| new_orleans-03 | ![new_orleans-03](results/finds/new_orleans_03.jpg) | built | `flood_river` | 2.88 | 29.94696, -90.07479 | 22178 | 1.0 | 2025-12-20 `7d8ae54f1f52dadd` | `9c1e6eaa3c252e30` |
| kochi-01 | ![kochi-01](results/finds/kochi_01.jpg) | built | `flood_river` | 5.51 | 33.5757, 133.54669 | 21332 | 1.0 | 2025-03-23 `e61b402eb8364a47` | `bbdae5f79685c7ed` |
| jakarta-04 | ![jakarta-04](results/finds/jakarta_04.jpg) | built | `flood_river` | 1.08 | -6.12867, 106.84679 | 25454 | 1.0 | 2025-08-26 `b503775985deed0c` | `fef47284b3832f01` |
| wellington-10 | ![wellington-10](results/finds/wellington_10.jpg) | built | `flood_coast` | 1.0 | -41.31163, 174.79814 | 15404 | 0.63 | 2025-02-21 `1c40e16dbde54215` | `7376b8a6b8f5035e` |
| cape_town-09 | ![cape_town-09](results/finds/cape_town_09.jpg) | built | `flood_coast` | 0.98 | -33.92003, 18.44376 | 20742 | 0.83 | 2025-05-04 `a51fd7a89e3f874a` | `cd6670d2d3b2e360` |
| kochi-09 | ![kochi-09](results/finds/kochi_09.jpg) | green | `flood_river` | 8.71 | 33.56852, 133.57831 | 21332 | 1.0 | 2025-03-23 `e61b402eb8364a47` | `bbdae5f79685c7ed` |
| new_orleans-01 | ![new_orleans-01](results/finds/new_orleans_01.jpg) | green | `flood_river` | 6.97 | 29.9987, -90.09635 | 22178 | 0.71 | 2025-12-20 `7d8ae54f1f52dadd` | `9c1e6eaa3c252e30` |

Hazard value: metres of water for `flood_river` (1-in-500-year flood, mean over the block); for the other hazards the share of the block inside the zone.
<!--/TOP10-->

## Frozen transfer and blind-review protocol (#i42)

Before retrieving the test imagery, we chose central Portland, Oregon, as a new city outside the eight development tiles and the Seattle analysis. It tests nearby Pacific Northwest transfer. Use the entire box west −122.72, south 45.48, east −122.632, north 45.568. From Earth Search Sentinel-2 C1 L2A, May through September 2021, take the lowest scene cloud percentage covering the box with a public true-colour asset, breaking ties by item ID. Record retrieval failures. Bilinearly align RGB to native ESA WorldCover 2021 v200 cells. Map the same four classes as `common.py`. Exclude missing labels and all-zero RGB. Keep cloudy pixels.

Freeze `results/model_all.pt` SHA-256 `0dc1f42a7358f931e6ee75c57c2ecaf1d87e30aeaa1217058112de9f0381df2c`. Use `train.standardise` (test tile channel statistics over nonempty RGB, no test labels), `predict_unet` with its horizontal flip average, argmax and `score` on every valid cell. Publish the confusion matrix, accuracy, per-class and mean IoU, built precision, recall and F1 even if poor. No retraining or threshold selection on Portland.

For Seattle, review the full 69-block census in shuffled order to include every available class and hazard stratum. Give outside reviewers only anonymous boxes and the target date. Ask for dated aerial imagery sources and a dominant class (built, green, other or uncertain). Lock responses before joining to the model. Report missing, uncertain, agreeing and disagreeing counts per reviewer, class and hazard, with overlapping hazards counted once in the total. Keep this exercise separate from the judges’ draw of ten.

**Portland result.** Protocol frozen in `ad61f180`. The [recorded search, pixel hashes and confusion matrix](results/portland.json) cover 1,115,136 cells, zero excluded. The first of 61 search matches by cloud fraction then ID covered the box (21 June 2021, scene cloud 0.001111%). Retrieval succeeded on the first scene. Accuracy was 0.795 and mean IoU 0.535. IoU was 0.619 green, 0.677 built, 0 bare and 0.843 water. Built precision was 0.718, recall 0.923 and F1 0.808. The model missed all 9,709 bare cells and called 170,814 green cells built. This measures reference agreement on one nearby summer tile. Both maps use satellite imagery. It cannot establish human accuracy on selected Seattle blocks.

Reproduce with `uv run --project bonus_model python bonus_model/portland.py`. Add `--fetch` to rebuild the bundled clips. Contains modified Copernicus Sentinel data (2021), true colour aligned to the reference grid. The cropped reference is ESA WorldCover 10 m 2021 v200, © ESA WorldCover project 2021, produced in 2022 by ESA WorldCover consortium, CC BY 4.0. [Sentinel scene](https://earth-search.aws.element84.com/v1/collections/sentinel-2-c1-l2a/items/S2A_T10TER_20210621T190713_L2A) · [WorldCover source and licence](https://esa-worldcover.org/en/data-access)

**Human outside review is pending.** The [blank map](results/seattle/blind-review.geojson) has 69 anonymous boxes. One [AI review](README.md#returned-review-ai-reviewer-codex-not-a-human-i42), not a human, returned 65 agreeing and 4 uncertain labels. Zero human reviews have been returned. The separate [20-minute offline pack](../docs/bonus-review/README.md) shows predictions and a seeded draw of ten, with all 65 current finds in the appendix; its human results must be reported separately from the frozen blind experiment

## Seattle, the chosen city (#i31)

Run on 5 December, after the team chose Seattle. Code: `seattle.py` (`build`, `predict`, `finds`). All numbers below are our model's output and our own check, not toolkit numbers; the files are `results/seattle/metrics.json`, `zone_area.json` and `finds.json`.

**Data.** The whole boundary box of Seattle in 9 tiles of 0.079 by 0.085 degrees (`SEATTLE_TILES` in `common.py`): per tile one `export_grid` of `land_cover` at 10 m (the WorldCover reference) and one of the hazard layers at 20 m, 18 calls. Three `find_scenes` calls at [-122.33, 47.61], May to September of each year: 30 July 2018 (`6bebb730455ca399`), 24 September 2021 (`fc56e15380f45b8d`), 8 June 2025 (`c11dd9ed08710aef`), Sentinel-2 tile 10TET; one scene covers all 9 tiles. Every call is in `data/calls/` with its file; `data/manifest_seattle.json` ties each clip to its `call_id`.

**Model.** `results/model_all.pt`, the U-Net trained on the 8 other tiles. Seattle was outside training. We adjusted shortlist selection after inspecting Seattle chips, as described below. One difference to training, decided before the run: the image is standardised per scene over all 9 tiles together, not per tile, because three tiles are mostly water.

**Agreement with WorldCover 2021, all 9 tiles pooled (7,492,121 cells of 10 m, of them 3,308,709 water).**

| Scene | Accuracy | IoU green | IoU built | IoU bare | IoU water | Built precision | Built recall | Green precision | Green recall |
|---|---|---|---|---|---|---|---|---|---|
| 30 July 2018 | 0.825 | 0.472 | 0.598 | 0.002 | 0.968 | 0.612 | 0.962 | 0.901 | 0.498 |
| 24 September 2021 | 0.833 | 0.479 | 0.604 | 0.003 | 0.984 | 0.612 | 0.979 | 0.959 | 0.489 |
| 8 June 2025 | 0.679 | 0.358 | 0.622 | 0.003 | 0.592 | 0.643 | 0.950 | 0.483 | 0.580 |

Per tile and scene the accuracy runs from 0.513 (north-east tile, 2025) to 0.945 (south-west tile, 2021).

**What goes wrong on Seattle, measured.**

- Built-up land is over-predicted more than on any of the 8 backtest cities: built precision 0.61 against 0.83 pooled there. In 2021, 1,136,415 of the 2,236,292 cells WorldCover calls green (51%) come out as built. By eye these are mostly residential streets under tree canopy, where a 10 m cell holds roofs and crowns together; whether such a cell is "built" or "tree cover" is a matter of definition, and WorldCover is itself a model. We did not measure it against ground truth.
- The 2025 scene fails on water: 1,293,861 of 3,308,709 water cells (39%) are called green, water IoU 0.59 against 0.97 and 0.98 in the other two scenes. Puget Sound and Lake Washington look greenish in the June image. Any green find from 2025 alone near water would be wrong; the find rule below therefore asks for the same class in all three scenes.
- Bare ground is not found (IoU 0.003), as in the backtest.

**Area inside the toolkit's hazard zones, model (2025 scene) against WorldCover, km².** Zones from the 20 m export (`<hazard>:in_zone` above 0.5; `flood_coast` share above 0.5), water as the model sees it in any scene left out of the two flood zones. Landslide and liquefaction come from 1 km data.

| Zone | Zone area | Built, model | Built, WorldCover | Green, model | Green, WorldCover |
|---|---|---|---|---|---|
| River flood | 29.6 | 24.9 | 22.2 | 4.6 | 5.4 |
| Coastal flood | 7.7 | 6.5 | 4.9 | 1.2 | 0.9 |
| Landslide | 109.5 | 46.5 | 31.1 | 51.1 | 58.2 |
| Liquefaction | 49.9 | 34.5 | 27.9 | 13.7 | 16.9 |
| Wildfire | 35.9 | 7.6 | 4.6 | 28.3 | 31.2 |

The model's built area is 12% (river flood) to 63% (wildfire) above WorldCover's: the over-prediction above. These areas are not a result we would show without that caveat.

**Finds: [`results/seattle/finds.md`](results/seattle/finds.md), 65 reported blocks with chips, 39 built and 26 green.** Draw the 10 judging examples here. The eight other cities are historical evaluations. The Seattle shortlist uses these filters before the toolkit cross-check:

1. a 160 m block, at least 90% of its cells one class (built or green) in the 2025 scene and inside a toolkit hazard zone
2. mean confidence of those cells at least 0.9
3. the 2018 and the 2021 scene give the same class on at least 90% of the block
4. reject if any block within two blocks on the same tile (including itself) has over 1% of pixels marked water in at least one scene

Of 8,227 blocks lying in a zone, 1,398 pass rules 1 and 2, 1,177 also rule 3, and 780 all four (213 built, 567 green). WorldCover gives the same majority class for 771 of the 780 (all 567 green, 204 of 213 built). Shortlisted are 100 of the 780: the most confident of each class and hazard in turn, at least 2 blocks apart; 50 built and 50 green; river flood 21, coastal flood 2, landslide 61, liquefaction 51, wildfire 39 (a block can lie in several zones). WorldCover agrees on 99 of the 100; the exception is `seattle-073` (built, 47.68689, -122.3942, WorldCover built share 0.4).

What was changed after looking at results, so it is not hidden: rules 1 to 3 and the thresholds were fixed before the first Seattle prediction. The first list took the 100 most confident blocks overall and held 99 parks and 1 built block, so the pick was changed to the round over class and hazard. That list was checked by eye on the chips by the session that built it: 94 clear, 5 marinas called built and 1 tidal flat called green. Rule 4 was added for these and removes all 6. The shortlisted 100 chips were checked the same way: none looks wrong on the 10 m image.

**Publication screen (#i49).** [All 100 decisions](../data/bonus/seattle-finds-check.md) retain their ranks. The [machine record](../data/bonus/seattle-finds-check.json) includes the grid and footprint call IDs. We added these thresholds after inspecting the shortlist. We drop 27 blocks without overlap with a city grid cell (any valid population value on the 100 m Seattle grid, including zero). This tests overlap, so a block can straddle the edge. For built, sum whole mapped footprint areas assigned by centre and divide by the predicted in-zone class area in m². Three fall below 15%. For green, require zero footprint centres and mean available canopy height at least 10 m across intersecting grid cells. One fails. Both tests are proxies. The original screen kept 69. The adopted publication choice additionally excludes seattle-071, -088, -089 and -094 after the AI review found their dominant cover uncertain, leaving 65 without replacements. [Publication policy](../data/bonus/seattle-publication-exclusions.json). This selection uses the AI review and makes retained agreement optimistic; it is not a human validation or a claim that the four are definite errors.

The reported list spans river flood (15), coastal flood (1), landslide (34), liquefaction (30) and wildfire (16), with overlap. WorldCover agrees on 64/65 using the stored share ≥0.50, including 38/39 built and 26/26 green. We retain the disagreement `seattle-073` because the screen uses footprints independently of WorldCover. See [counts and per-block receipts](results/seattle/finds.json).

The publication screen used Sentinel-2 chips, not aerial photos, and was performed by the same session that wrote the rule; WorldCover agreement is two models agreeing. The later [#i42 aerial review](README.md#returned-review-ai-reviewer-codex-not-a-human-i42) is one AI review (65 agreements, 4 uncertain), not human validation; zero human reviews have been returned. What a find says is narrow: "this 160 m block is built-up (or vegetated) and lies in the toolkit's zone". It does not say what kind of building stands there (#i52), and for landslide and liquefaction the zone edge is only as fine as the 1 km source.

**How often could a reported block disagree with WorldCover? (#i88)**

We know the full count, 1/65 (1.54%). For a uniform draw of ten distinct IDs, at most one can disagree with this reference. Human reviewers can disagree on more. The split below is regenerated for this AI-selected 65-find list and is a retrospective check, not independent human accuracy. We had already seen aggregate agreement and the exception. It gives no evidence of transfer to another city.

Run `uv run python bonus_model/calibrate_finds.py` for the [split, decisions and counts](results/seattle/calibration.json). The reference is the recorded two-decimal WorldCover share ≥0.50. We sort the 65 published IDs and sample 40 without replacement (Python seed 88, the ticket number). The other 25 stay out of threshold fitting. The 35 excluded candidates are marked inconclusive.

- **Split conformal.** Score a match zero and a disagreement by model confidence. Use rank ⌈0.90 × (40 + 1)⌉ = 37 in ascending order. Support only confidences strictly above that score, abstaining on ties. One of the 40 calibration blocks disagrees; rank 37 remains zero and the original 0.90 floor still applies. All 25 held-out blocks qualify, with zero disagreements. Under random ordering the chance of both supporting and disagreeing on the next block is at most 4/41 by rank symmetry. This is a marginal statement. [Split-conformal rank rule](https://academic.oup.com/jrsssb/article/87/4/1100/8058684)
- **Fraction among supported blocks.** For each possible total error count, compute the probability of observing at most the calibration error count in a uniform sample of 40 (hypergeometric). Retain totals with probability at least 0.05. The largest is 5. This one-sided 95% sampling bound covers the whole fixed pool, so it also bounds the number of errors in any supported subset. Here all 65 qualify, giving at most 5/65 (7.69%) at that confidence level, below the 10% target. The exact census above supersedes the estimate

**For the twin.** `results/seattle/pred/<tile>_<year>.tif` (georeferenced, EPSG:4326, band 1 class, band 2 confidence x 255, band 3 probability built x 255) and `results/seattle/finds.geojson` (one square per find, all fields of `finds.json`). The layer itself is #i73.

## Failure cases

From `failure_chips.py`: per tile the 1.28 km window with the most wrong cells. Left the image, middle the WorldCover label, right the prediction.

<!--FAILURES-->
| Tile | Scene | Image, label, prediction | Centre lat, lon | Wrong cells in the window (share) | Wrong cells in the tile (share) |
|---|---|---|---|---|---|
| Kōchi | 2021-05-23 | ![kochi](results/failures/kochi_2021.jpg) | 33.52576, 133.55945 | 0.86 | 0.11 |
| Wellington | 2025-02-21 | ![wellington](results/failures/wellington_2025.jpg) | -41.24875, 174.77443 | 0.49 | 0.16 |
| Hamburg | 2025-06-12 | ![hamburg](results/failures/hamburg_2025.jpg) | 53.52216, 9.97049 | 0.51 | 0.21 |
| New Orleans | 2021-11-16 | ![new_orleans](results/failures/new_orleans_2021.jpg) | 29.95064, -90.05108 | 0.38 | 0.21 |
<!--/FAILURES-->

What they show:

- **Kōchi 2021:** the bay is bright and turbid in this scene; the model calls it green. Water IoU for this tile and year is 0.142, against 0.759 and 0.816 for the same tile in 2018 and 2025. One bad scene can lose a whole class
- **Wellington 2025:** houses among trees. The label alternates cell by cell, the model fills the neighbourhood in as built
- **Hamburg 2025:** port and industry. Dark roofs, rail yards and quays come out green or water
- **New Orleans 2021:** the brown river is called green or built, and tree-lined streets split the built-up area differently from the label

## Limits

- 10 m cells: built-up area, not buildings. Counting buildings needs footprints (`export_features`) or sharper imagery
- Colour only. The link of `find_scenes` is the true-colour image; the near-infrared band, which separates plants, water and bare ground best, is not in it
- Bare ground and building sites are not found
- One tile per city, 8 cities, one seed. No error bars from repeated runs; the spread between cities stands in for them
- The reference is WorldCover 2021, not a ground survey
- The hazard grids were exported at 20 m (the 10 m export exceeds the band limit) and their source data is coarser: river flood 90 m, coastal flood 30 m, landslide and liquefaction 1 km. A find in a landslide or liquefaction zone means "inside a 1 km cell of that class". The coastal band counts open sea as in the zone; cells the model calls water are taken out
- Flood zones are the toolkit's worst cases without defences: Hamburg's and New Orleans' dikes are not in them

## Licences of the data

As stated by the toolkit in the logged answers (`sources` in each record under `data/calls/`):

| Data | Licence |
|---|---|
| Sentinel-2 scenes | Copernicus Sentinel-2 via Earth Search, free and open |
| ESA WorldCover 2021 v200 | CC BY 4.0 |
| JRC river flood hazard v2.1 | reported CC BY 4.0, "terms not read" (PangeAI's wording) |
| Coastal flood (Copernicus GLO-30, COAST-RP, IPCC AR6) | CC BY 4.0 |
| NASA landslide susceptibility | "licence not stated by the publisher" |
| Liquefaction (Zorn and Koks) | ODbL 1.0, share-alike |
| GEM seismic hazard 2023 (inside the liquefaction zone rule) | CC BY-NC-SA 4.0, non-commercial |
| Global WUI 2020, MODIS burned area | CC BY 4.0, CC0 |
| JRC GHSL built surface | "licence ambiguous, publisher terms not read" |

The model weights are ours. They are trained on WorldCover (CC BY 4.0), so name ESA WorldCover when showing results.

## Reproduce

```bash
uv run --project bonus_model python bonus_model/train.py           # 8 folds, about 25 minutes on an M-series Mac
uv run --project bonus_model python bonus_model/train.py --final
uv run --project bonus_model python bonus_model/finds.py
uv run --project bonus_model python bonus_model/failure_chips.py
uv run --project bonus_model python bonus_model/fill_card.py       # refills the generated tables in this file
```

Inputs are in the repo: `data/scenes/`, `data/toolkit/<record>/`, `data/calls/`. Seed 0 is fixed; MPS, CUDA and CPU can differ in the last digits.
