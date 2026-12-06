# Larger radar models and an independent external test (#i75)

Felix asked to try larger models and more parallel compute. Four H100 trials compared **ResNet101 U-Net (51,510,097 parameters)** and **ResNet50 DeepLabV3+ (26,674,449)**, each with seeds 0 and 1. The original 14,325,073-parameter ResNet18 U-Net stays immutable under `../flood/`. This experiment is **not promoted**: a small validation improvement failed to transfer to the new test dataset.

## Model and data protocol

Models use the MIT-licensed [Segmentation Models PyTorch v0.5.0](https://github.com/qubvel-org/segmentation_models.pytorch/tree/v0.5.0) implementations with ImageNet encoder initialization adapted to two SAR channels. The exact initial encoder-state hashes and software versions are recorded per trial. There is no SAR-foundation-model pretraining claim.

Training uses the same 363 Sen1Floods11-derived training chips and 68 India validation chips as the first experiment, with full native 512×512 inputs instead of random 256×256 crops. This changes architecture, pretraining and input context together; it does not isolate which change causes an outcome. The already-consumed Bolivia benchmark is development evidence and was not reopened by these trials. Each trial uses batch 8, FP32, AdamW learning rate .0001, weight decay .0001, masked BCE plus soft Dice, horizontal/vertical flips, up to 100 epochs and patience 15. Validation maximises pooled water IoU, ties by lower loss then model/seed. The output cutoff stays .5.

`protocol.json` records the fixed matrix and the fresh-test sampling list before training or new quality scores. A documented pretraining amendment adds geometric overlap exclusion; it records the prior protocol hash and was made before training/fresh evaluation. All four complete validation cohorts must match the original manifest before selection. `results/selection.json` freezes the winner, checkpoint, protocol and both data hashes before final scoring.

## Independent fresh reference

Fresh source: Notarangelo, Wirion & van Winsen (2025), [STURM-Flood, author record 12748983](https://doi.org/10.5281/zenodo.12748983), **CC BY 4.0 according to the dataset record**. The [separate repository](https://github.com/STURM-WEO/STURM-Flood/tree/c39d9bf8ba76302663c097ec4e905c918e1e131d) declares CC BY-SA 4.0 for its code; our implementation imports SMP rather than copying that code.

The source [paper](https://doi.org/10.1080/20964471.2025.2458714), Table 3 and §2.2, lists VV/VH bands and the linear normalization range −30 to +10 dB. Preparation reverses it using `dB = stored × 40 − 30`, then applies the original model's fixed clipping/scaling. Reference water combines flood, rivers, open water, reservoirs and lakes; code 99 is invalid. Refined Lee filtering and reference/image acquisition differences create a domain shift. The publisher retains water-containing patches, so this is not representative all-land search.

Sampling uses only metadata: for every Sentinel-1 EMS activation whose earliest SAR date is in 2021 or later, take up to 16 tiles sorted by SHA-256 of `radar-scale-sturm-v1:<tile_id>`. This yields **233 tiles from 15 activation IDs**; Iraq contributes all nine available tiles. The regional July 2021 activations are not independent storms. Before reading a selected reference, preparation checks its geographic footprint against all 446 earlier Sen1 chip footprints and would exclude intersections without replacement. **All 233 passed, with zero intersections**. Source/reference alignment, valid values, pixel dimensions, dates and source/prepared SHA-256 hashes are retained in `results/fresh_manifest.json`. No target values or model scores influence sampling.

An independent CPU function downloaded only the required byte ranges of the 3.985 GB author ZIP directly into Modal: 478,777,039 cached bytes, 14.651 seconds remote preparation. Training containers do not mount the fresh-data Volume. The fresh final call verifies hashes and writes an exclusive once-only marker before reading the new prepared arrays. It evaluates the selected larger model, the original fixed checkpoint and the original validation-fitted VH threshold on exactly the same 233 tiles. No method is retuned after this score.

The saved source-metadata audit establishes old SAR event dates from 2016-08-12 to 2019-09-17 and selected fresh SAR dates from 2021-01-27 to 2022-10-12. It also finds an important reference limitation: the publisher's `floodmap_date` and `sentinel_date` fields differ by more than 48 hours for **103/233 tiles**, with a maximum absolute offset of **299.8 hours**. The physical acquisition meaning of both fields has not been independently confirmed, so this is a verified metadata discrepancy, not an established causal explanation for errors. Treat scores as agreement with the supplied CEMS reference rather than guaranteed contemporaneous ground truth. All selected cases are retained unchanged; no post-score timing filter is applied. Exact pairs and source hashes are in `results/source_temporal_audit.json`.

## Measured results, 5 December 2026

All four trials completed with the predeclared early-stopping rule on NVIDIA H100 80 GB HBM3. The matrix local-entrypoint clock was **148.750 s**; per-trial training/evaluation clocks were **67.293–137.962 s**. These clocks exclude initial CLI/image setup. Torch was 2.15.0+cu132 and SMP 0.5.0.

| Model | Seed | Best epoch | Epochs completed | India validation water IoU |
|---|---:|---:|---:|---:|
| ResNet101 U-Net | 0 | 15 | 30 | .55938 |
| ResNet101 U-Net | 1 | 18 | 33 | .55318 |
| ResNet50 DeepLabV3+ | 0 | 6 | 21 | .53685 |
| ResNet50 DeepLabV3+ | 1 | 19 | 34 | .54185 |
| Original fixed ResNet18 U-Net | 0 | 4 | 10 | .55365 |

ResNet101 seed 0 was frozen before final inference. The fresh test contains **3,817,472 valid pixels, including 741,056 reference water pixels**, across all 233 tiles:

| Fixed method on the SAME fresh tiles | Water IoU | Water F1 | Precision | Recall |
|---|---:|---:|---:|---:|
| Larger, validation-selected ResNet101 U-Net | **.2723** | .4280 | .9081 | .2800 |
| Original fixed ResNet18 U-Net | **.5199** | .6841 | .8353 | .5793 |
| Original fixed VH threshold, −21.5 dB | .4917 | .6592 | .7761 | .5730 |

The larger model under-detects water despite higher precision. Its mean chip IoU is .1499 versus .2661 for the original; mean activation IoU is .2121 versus .3673. It beats the original on only 15 of 233 chips. These describe the observed outcome; architecture/context/domain-shift root causes were not isolated experimentally. **Keep the original radar model as the preferred prototype**. This external test establishes no Seattle accuracy or operational flood forecast.

`results/review/data.json` and its PNGs expose all 233 SAR/reference/larger/original comparisons, including failures. Both model masks are also georeferenced under `results/pred/` (0 non-water, 1 water, 255 invalid). Export verifies that every mask reproduces its canonical final confusion counts; no successful examples are selected to hide errors.

## Compute, receipts and reproduction

The four training functions each have one H100, 8 CPU cores, 16 GiB and a 1,800 s timeout, no retries, at most four concurrent containers. Fresh CPU preparation has 8 cores/8 GiB/900 s, and final evaluation one H100/4 cores/8 GiB/300 s. The specified maximum compute was about $10.1 before storage/network, within the allocated $20. No account limit was changed.

Final inference/comparison took **36.267 s remotely / 56.756 s local entrypoint**. One initial CPU preparation attempt failed importing rasterio because the minimal image lacked `libexpat.so.1`; no fresh quality score was produced. The image now installs `libexpat1`, and the complete successful preparation validates the correction. This attempt is INCONCLUSIVE for quality and included in the audit.

At the saved query, all four own apps were stopped with zero tasks. Visible provisional cost was **$0.85189659**: matrix .77652673, successful CPU preparation .00445273, failed import .00024580 and final .07067133. `results/execution_audit.json` includes actual app IDs, receipt rows, clocks, bounds and workspace snapshot. Recent storage/network/compute charges can lag; these are displayed amounts, not a guaranteed final bill.

Volumes: `momentum-radar-scale-v1` for new checkpoints/results, `momentum-radar-fresh-sturm-v1` for independent reference data, and the original `momentum-radar-flood-v1` read for immutable inputs/comparator. The selected larger checkpoint is `runs/radar-scale-20261205/unet101-seed0/model.pt`, SHA-256 `fbfb189be3133cf577373c5276a8624f41394fe9621a162c0fee322385aeca23`. It exceeds GitHub's single-file limit and remains on the Volume. Raw ZIP blocks and prepared arrays stay ignored locally.

```bash
# Existing frozen original archive must be available on the baseline Volume
modal run hazard_ml/flood_scale/modal_job.py --run-id your-new-run --stage train
modal run hazard_ml/flood_scale/modal_job.py --run-id your-new-run --stage prepare
# Retrieve all four validation.json reports and the fresh manifest, then freeze once
uv run --project bonus_model python hazard_ml/flood_scale/train.py --trials path/to/trials --fresh-manifest path/to/fresh_manifest.json --output path/to/selection.json
# Upload that selection under a unique plain name before running the final stage
modal run hazard_ml/flood_scale/modal_job.py --run-id your-new-run --stage final --selection-name your-selection-name
uv run --project bonus_model python -m unittest discover -s hazard_ml/flood_scale -p 'test_*.py'
```

The completed fresh-data preparation refuses replacement; use its frozen Volume manifest when reproducing. The final marker refuses repeats. A new run does not make these already-viewed STURM outcomes unbiased development evidence again; future model selection needs another untouched reference.
