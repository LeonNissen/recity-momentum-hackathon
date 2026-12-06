# Land use classifier: our step toward the brief's four named classes, tested on fMoW, not run on Seattle

**Separate experiment (#i50, #i55), no Seattle finds**: ConvNeXt-Tiny scores **78.9% accuracy on 568 fresh fMoW sites** ([frozen final metrics](results/parallel/final/metrics.json)); target-city validation #i52 remains open. Source annotation boxes supply the crops; this is not discovery over unannotated Seattle imagery. The scored bonus list is the separate [69 Seattle U-Net finds](../results/seattle/finds.md), 43 built and 26 green; one AI review agreed on 65 and was uncertain on 071, 088, 089, 094, with zero human reviews so far ([review](../README.md#returned-review-ai-reviewer-codex-not-a-human-i42))

**Neither satellite model feeds the plan**. Their outputs serve only the twin map layer, the find list, `/satellite.html` and `/landuse.html`

Felix requested the categories named in the challenge: buildings, construction sites, parks and liveable areas. On clarification he chose **residential areas** as the image-based meaning of liveable areas. This experiment uses functional scene labels instead of renaming the existing four generic land-cover classes.

## Label definition and scope

The source is the [Functional Map of the World dataset](https://github.com/fMoW/dataset). Public RGB imagery and its annotated boxes are available individually from the SpaceNet public S3 archive. A crop classifier predicts a functional category for an annotated image crop; it does not draw individual building footprints or prove habitability. The five target classes are:

| Target | Source annotations |
|---|---|
| Building / built facility (selected non-residential types) | Office buildings, barns, hospitals, educational institutions and factories/power plants |
| Construction site | Construction sites |
| Park | Parks |
| Residential area | Single-unit and multi-unit residential |
| Other | Crop fields, lakes/ponds and surface mines |

The building group represents the selected source functions, not every building type. Residential buildings are assigned to residential rather than counted twice in this mutually exclusive crop classification. Negative alternatives prevent the model from forcing every scene into a bonus category.

According to the [original fMoW paper, sections 3.1–3.2](https://openaccess.thecvf.com/content_cvpr_2018/papers/Christie_Functional_Map_of_CVPR_2018_paper.pdf), category candidates were collected from map sources and validated by GeoHIVE users. A curated crowd drew the target boxes, and a second trusted crowd assessed their quality. These source annotations are the reference for this experiment; we have not independently re-annotated every example. The original dataset is not an exhaustive annotation of every object in the image.

Training, validation and test must keep source locations separate, with no repeated dates of one location crossing splits. Test labels may be used only after selecting a checkpoint using validation data. The saved data manifest records the actual split and source locations. Without verifiable coordinates this is location separation, not proof of a geographic buffer between sites.

## Data and licences

Source: [fMoW official dataset repository](https://github.com/fMoW/dataset), [official licence](https://github.com/fMoW/dataset/blob/master/LICENSE), and `https://spacenet-dataset.s3.amazonaws.com/Hosted-Datasets/fmow/fmow-rgb/`. The fMoW Challenge Public License permits noncommercial reproduction/sharing with required attribution, licence and modification notices. Trained algorithms are explicitly excluded from adapted material. Crops/resized images are modified imagery; preserve the licence alongside them and cite Christie et al., *Functional Map of the World*, CVPR 2018.

The downloader records source keys, original and prepared-image hashes, bounding boxes and available metadata. It downloads a bounded subset, not the entire archive.

The frozen subset contains 1,800 crops: 100 training, 25 validation and 25 test examples for each of 12 source categories. Official fMoW training locations supply our training/validation sets; official fMoW validation locations supply our test set. A single dated image is selected per source location. The final audit found no duplicate source-image or crop hashes and no repeated target-annotation IDs across splits. Source folder names alone are not globally unique: the full source partition/category/location identifier is required. Total fetched payload was 306,831,282 bytes; 19 unusable candidate locations were skipped by the fixed availability/crop rules.

`data/manifest.json` records the exact sample list, hashes, partition and annotation boxes. Its SHA-256 is `4e8c461b59742c92159da109483f76cec4ef4204606fab00214054d9aba96bee`. Prepared crops, original annotation metadata and the licence are committed under `data/`; full-resolution source JPEGs can be retrieved through the recorded URLs. The model uses image pixels only; source metadata is used to prepare and audit the labelled crop.

## Reproduce

From the repository root:

```bash
uv run --project bonus_model python bonus_model/landuse/prepare.py --output runs/landuse-new
uv run --project bonus_model python -m unittest discover -s bonus_model/landuse -p 'test_*.py'
uv run --project bonus_model python bonus_model/landuse/baseline.py --data bonus_model/landuse/data --output /tmp/landuse-baseline.json
uv run --project bonus_model python bonus_model/landuse/predict.py path/to/a/high-resolution-crop.jpg
```

The downloader refuses to replace a completed manifest, caps the source transfer at 500 MB and individual source JPEGs at 10 MB. Use the frozen committed data for reproducing the reported experiment; newly queried remote candidates can differ if source objects change. `baseline.py` fits a fixed gradient-boosted classifier using only RGB channel means and standard deviations; it also reports the training-majority baseline.

The full image model is an ImageNet-pretrained `timm/resnet18.a1_in1k` with a five-class head. Its [upstream model card](https://huggingface.co/timm/resnet18.a1_in1k) declares Apache-2.0. Training uses inverse-frequency class weighting, up to 15 epochs and validation-loss selection with patience 4. Three seeds repeat the same location-disjoint data; seed 0 is predeclared for the inspection gallery, independent of test performance. The gallery exposes every held-out test prediction and supports filtering errors.

For Modal, package the frozen dataset once and upload it as one archive rather than thousands of small files:

```bash
tar -czf /tmp/landuse-input.tar.gz -C bonus_model/landuse/data .
modal volume create momentum-bonus-landuse-v1  # only when creating a fresh volume
modal volume put momentum-bonus-landuse-v1 /tmp/landuse-input.tar.gz input-landuse.tar.gz
modal run bonus_model/landuse/modal_job.py --run-id your-new-run --no-smoke --archive input-landuse.tar.gz
```

For another volume, set `MOMENTUM_LANDUSE_VOLUME` consistently for the run and use that volume name in the CLI. Completed runs refuse overwrites. Workers extract the archive into container-local temporary storage before checking hashes/training; all output goes to the mounted Volume. Retrieve `runs/<run-id>/seed<n>/metrics.json` with `modal volume get`, and likewise `model.pt`. Our saved run is `fmow-functional-timed-3seeds-20261205`. The seed-0 checkpoint is committed; other seed checkpoints remain in the Volume. Every function has a timeout and retry bound; at most 3 T4 training containers run concurrently. No persistent deployment is created.

## Measured results, 5 December 2026

The three successful Tesla T4 runs completed in 105.10 seconds end to end. Per-seed training/inference took 82.72–84.75 seconds, excluding extraction and model initialisation. All seeds used the same 1,200/300/300 split and final taxonomy: 500 building/facility, 100 construction, 100 park, 200 residential and 300 other training crops. Best validation epochs were 15, 15 and 14. These are functional crop scores; the earlier WorldCover land-cover accuracy is a different task and reference.

| Model | Test crops | Accuracy | Macro F1 |
|---|---:|---:|---:|
| Training-majority baseline | 300 | 0.417 | 0.118 |
| Six-colour-feature gradient boosting | 300 | 0.423 | 0.296 |
| ResNet-18, seed 0 (predeclared gallery) | 300 | 0.660 | 0.613 |
| ResNet-18, seed 1 | 300 | 0.687 | 0.650 |
| ResNet-18, seed 2 | 300 | 0.737 | 0.701 |

Seed 0 per-class results, from `results/seed0/metrics.json`:

| Class | Reference test count | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| Building / built facility, selected non-residential types | 125 | 0.800 | 0.576 | 0.670 |
| Construction site | 25 | 0.351 | 0.520 | 0.419 |
| Park | 25 | 0.457 | 0.640 | 0.533 |
| Residential | 50 | 0.557 | 0.680 | 0.613 |
| Other | 75 | 0.818 | 0.840 | 0.829 |

The explicit classes are learned above the simple baseline, but construction/parks have too many false positives for confident bonus claims. The spread between seeds is material and the test samples for construction and park are small. Three seeds repeat the same 300 examples, not 900 independent observations. All test examples, confusion matrices, source-category diagnostics and epoch histories are saved; none is hidden from the gallery. This classifier is a prototype, not a promoted replacement for the existing map.

The source imagery's recorded GSD is median 0.519 m, range 0.311–1.660 m. No 10 m Sentinel-2 transfer accuracy has been measured. Inference requires a candidate crop: the supplied source boxes define our evaluation regions; this is not an end-to-end search/localisation benchmark over unannotated city imagery. A target-resolution city test and reliable candidate generation remain necessary before reporting hazard-zone finds from this model.

`results/execution_audit.json` records successful and aborted app IDs and displayed billing amounts. At 17:52 PT the displayed successful-app cost was $0.05424; two aborted startup attempts displayed $0.12931 and $0.02090, combined $0.20445 for this experiment. These billing values are provisional. All three apps were stopped with zero tasks. The earlier startup attempts produced no usable quality result and are INCONCLUSIVE. The local-data implementation measured extraction at 4.08–4.68 s, validation at 0.51–0.55 s and model initialisation at 1.52–1.75 s.

## Inspect the results

`make twin-data` exports the complete seed-0 test to `twin/public/landuse/`. Open `/landuse.html` in the existing explorer; it is linked from the satellite review. Filter by source-reference category, model prediction or outcome to inspect both false positives and false negatives. Yellow rectangles are source annotation boxes, not model-produced outlines. The exporter refuses incomplete/smoke runs and non-test examples.

## Parallel expansion protocol (#i55)

Felix requested more parallel work and Modal compute to accelerate improvement, while managing the credit budget. The first functional-category experiment and its 300 test examples are now development evidence. The next comparison uses larger source-labelled training/validation sets and a fresh final test excluding every earlier test location, annotation ID and exact source/crop hash. Source identity includes the official partition because folder names repeat between partitions.

Before obtaining new crop labels/results, the target was fixed at 250 training and 50 validation examples per source category, preserving old training/validation memberships. The final target was up to 50 fresh official-validation locations per category. The inventory found only 19 unused lake/pond locations after excluding the original 25 test sites; 18 passed the fixed image/annotation checks. All other source categories supplied 50 fresh sites each. Counts fell only for documented source availability/crop validation, never in response to prediction quality.

The completed expansion contains **4,168 crops**, with these actual source-category supports:

| Source categories | Training per category | Validation per category | Fresh test per category |
|---|---:|---:|---:|
| Each of the 11 categories other than lake/pond | 250 | 50 | 50 |
| Lake/pond | 250 | 50 | 18 |
| Total across all 12 categories | 3,000 | 600 | 568 |

`runs/landuse-expanded/manifest.json` is frozen with SHA-256 `3c2548c3d08c110598d09811ab5f24f0e9a426ca314089b02e8a58dcb35ea5a7`. It records the sample list, source-category supports, actual lake shortfall, source URLs, original metadata, source and crop hashes, target annotation IDs, source boxes and normalized boxes in the prepared crops. Its parent is the original manifest with SHA-256 `4e8c461b59742c92159da109483f76cec4ef4204606fab00214054d9aba96bee`.

The expansion audit preserved all **1,500** original training/validation memberships and excluded all **300** original test samples by source identity, target annotation ID, original-image hash and crop hash. There are 4,168 unique source-image hashes and 4,168 unique crop hashes, with zero cross-split target-annotation overlap and zero previous-test overlap. Each source location contributes one date. This is an identity/location audit; no geographic exclusion buffer has been verified.

Old development crops and metadata were copied locally with checksum checks. The executed expansion recorded **452,789,873 bytes** of new HTTP payload, including listings and metadata, below the configured 1.5 GB cap; individual source-image downloads were capped at 10 MB. Its earlier inventory-only pass fetched another 3,072,262 bytes, giving **455,862,135 bytes** across both preparation invocations. The prepared crop files total **107,395,690 bytes**. Forty-four candidate locations were skipped by availability, annotation, cloud, crop or identity checks; their reasons remain in the manifest. Inventory counts and the enumerated source prefixes are saved in `runs/landuse-expanded-inventory.json`.

The same noncommercial [fMoW Challenge Public License](https://github.com/fMoW/dataset/blob/master/LICENSE) applies. Its complete text is retained as `runs/landuse-expanded/LICENSE-fMoW.txt`, with SHA-256 `905b16c2b7fd1076367060d9438f61cc5a9edb7b7291fe8461d2de6f15b2eadd`. Original source annotations are preserved; modified images are RGB crops around the largest visible target box with 1.2× square context, clipped to image bounds, resized to 224×224 with LANCZOS and encoded as JPEG quality 95. The source and modifications must remain attributed when images are shared.

To reproduce the preparation in a **new** output folder, first inspect the inventory without downloading crop images, then explicitly execute the bounded expansion:

```bash
uv run --project bonus_model python bonus_model/landuse/expand.py --source bonus_model/landuse/data --output runs/landuse-expanded-new --allow-short-lake
uv run --project bonus_model python bonus_model/landuse/expand.py --source bonus_model/landuse/data --output runs/landuse-expanded-new --train 250 --val 50 --test 50 --allow-short-lake --workers 12 --max-bytes 1500000000 --execute
uv run --project bonus_model python -m unittest discover -s bonus_model/landuse -p test_expand.py
```

`--allow-short-lake` is the explicit exception for retaining every usable fresh lake/pond site with its actual support; it never borrows a training site or recycles an earlier test image. Other source categories must reach their requested counts. The script refuses to replace a completed manifest. Remote source availability can change, so reproduce the measured training from the frozen expanded sample manifest and checksummed crops rather than claiming a fresh download is identical.

The predeclared trials are ResNet-18 `resnet18.a1_in1k`, ResNet-50 `resnet50.a1_in1k` and ConvNeXt-Tiny `convnext_tiny.in12k_ft_in1k`, each with seeds 0 and 1. All three exact upstream timm model cards declare Apache-2.0. Each trial evaluates training/validation only, for at most 20 epochs with validation early stopping. The fresh final images are not opened by trials. The winner is fixed by validation macro F1, ties by validation accuracy then model name/seed. Only after recording model/checkpoint/dataset hashes is the final holdout scored once. The fixed first-experiment seed-0 model is evaluated on those same fresh sites as a baseline.

An optional reporting/abstention rule is also fitted using validation only: for each argmax class, select a score cutoff achieving validation precision at least .90, at least 10 selected predictions and recall at least .20, maximising coverage. If none qualifies, that class abstains from reported finds. This is not probability calibration or a guarantee of final precision. The final gallery retains every argmax prediction and error regardless of whether it is accepted for reporting.

The compute plan is within $20 for this round. Trials use at most 6 H100 containers, 1,200-second timeout each and no automatic retries; the final evaluation has its own shorter bound. At current rates, even the specified maximum trial runtime is about $8.58 in GPU time, plus CPU/RAM, benchmarking, storage and transfer. This is a planning bound on configured work, not a workspace-wide hard billing limit. Every app and any failed attempt is recorded and stopped; no account limit is raised.

The separate GPU benchmark uses identical on-device synthetic ResNet-18 FP32 training inputs, batch 32 at 224×224, 20 warm-up and 100 CUDA-synchronised steps. Measured steps/s: T4 11.68, L4 23.38 and H100 120.53. Estimated steady-state GPU+4-core-CPU+8-GiB costs per 1,000 steps were $0.01886 / $0.01180 / $0.01047. These exclude image decoding, augmentation, data transfers and startup and do not measure classification quality. Actual training timings are reported separately. `results/parallel/gpu_benchmark.json` contains the measured hardware, pricing assumptions and failed reporting-attempt audit.

## Expanded measured results, 5 December 2026 (#i55)

Six concurrent NVIDIA H100 80 GB HBM3 trials finished in 145.796 seconds end to end. All used 3,000 training and 600 validation crops, batch 32, FP32, learning rate 1e-4, weight decay 1e-3, inverse-frequency weighted cross-entropy, at most 20 epochs and validation-macro-F1 selection with patience 5. These compare pretrained checkpoints as well as architectures: ConvNeXt's upstream pretraining differs, so this is not an isolated architecture experiment.

| Pretrained model | Seed | Validation accuracy | Validation macro F1 |
|---|---:|---:|---:|
| ResNet-18 | 0 | .7800 | .7224 |
| ResNet-18 | 1 | .7733 | .7260 |
| ResNet-50 | 0 | .8017 | .7493 |
| ResNet-50 | 1 | .7933 | .7450 |
| ConvNeXt-Tiny | 0 | .8000 | .7526 |
| ConvNeXt-Tiny | 1 | .8150 | .7652 |

`results/parallel/selection.json` froze ConvNeXt-Tiny seed 1, its checkpoint hash and the class cutoffs before final scoring. `results/parallel/final/metrics.json` contains every final prediction and the fixed original seed-0 baseline on the **same 568 fresh locations**:

| Model | Fresh test crops | Accuracy | Macro F1 |
|---|---:|---:|---:|
| Original ResNet-18 seed-0 checkpoint | 568 | .6972 | .6571 |
| Validation-selected ConvNeXt-Tiny seed 1 | 568 | .7887 | .7302 |

| Class | Test support | New precision | New recall | New F1 | Original precision / recall on same sites |
|---|---:|---:|---:|---:|---:|
| Building / facility | 250 | .800 | .880 | .838 | .824 / .616 |
| Construction | 50 | .629 | .440 | .518 | .403 / .500 |
| Park | 50 | .696 | .780 | .736 | .608 / .620 |
| Residential | 100 | .811 | .600 | .690 | .585 / .760 |
| Other | 118 | .836 | .907 | .870 | .797 / .932 |

The frozen optional score rule accepts 379/568 predictions (66.7% coverage), with 91.29% agreement among accepted cases; 189 abstain. Accepted construction predictions are 10/10 correct but recall is only 10/50 (20%). Parks are 32/33 correct with recall 32/50 (64%). Small selected subsets do not establish perfect precision or city-wide transfer. No cutoffs were revised after seeing the final test. Every argmax error, accepted or abstained, remains in `/landuse.html`; the experiment menu keeps the original 300-image cohort separately.

The final scoring function took 8.3 seconds remotely, 16.442 seconds end to end. One earlier final attempt failed on volume symlink path validation before checkpoint loading or scoring; it is INCONCLUSIVE for quality and retained in the execution audit. The corrected path guard has a regression test. The successful final invocation preserves its once-only marker. At the 18:20 PT audit, preflight + matrix + failed pre-scoring attempt showed $0.83576; the successful final call was not yet metered. Workspace month-to-date showed $2.62 metered and $0 billed. These are provisional, incomplete snapshots with billing lag, not final cost; `matrix_audit.json`, `final_audit.json` and `gpu_benchmark.json` preserve receipts. All four preflight/matrix/final-attempt apps and the benchmark apps were stopped with zero tasks.

The matrix run is `fmow-expanded-matrix-20261205`, volume `momentum-bonus-landuse-parallel-v1`; selected weights remain there at `runs/fmow-expanded-matrix-20261205/convnext_tiny-in12k_ft_in1k-seed1/model.pt` (111,340,443 bytes, SHA-256 `749e5dc56cf7c895992d66ff4d6b7c6056c383b05ff5c347bdb3526db1cbf4d4`). Retrieve into a new ignored output path rather than committing a checkpoint larger than GitHub's single-file limit:

```bash
modal volume get momentum-bonus-landuse-parallel-v1 runs/fmow-expanded-matrix-20261205/convnext_tiny-in12k_ft_in1k-seed1/model.pt runs/landuse-selected-model.pt
```

### Relationship to the existing Sentinel-2 model

The accessible fMoW RGB data is higher-resolution imagery. Its held-out crop scores cannot establish accuracy on our 10 m Sentinel-2 tiles, and it is not substituted into the existing satellite map without target-resolution validation. It provides a directly inspectable experiment on the requested functional categories. The original U-Net, its WorldCover comparison and its hazard-zone finds remain the separate land-cover baseline.

BigEarthNet v1 has construction and green-urban labels, but these are patch labels at 1.2 km scale; the common 19-class nomenclature and v2 omit those two classes. The local toolkit building exports lack residential, park and construction attributes. Protected nature areas are not a replacement for labelled urban parks.
