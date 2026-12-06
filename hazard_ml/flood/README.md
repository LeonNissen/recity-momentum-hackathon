# Radar water segmentation experiment (#i61)

This experiment trains a two-channel Sentinel-1 U-Net to separate labelled surface water from non-water during flood events. It is an external event-transfer benchmark, not a measured Seattle model. A positive pixel includes water visible in the source annotations; a single post-event image does not establish newly flooded land separately from permanent water. Flood depth, hazard probability and building damage are not targets.

## Sources and licensing

- Training implementation: [Segmentation Models PyTorch v0.5.0](https://github.com/qubvel-org/segmentation_models.pytorch/tree/v0.5.0), MIT, with its ResNet-18 U-Net. Models compare scratch initialization with the library's ImageNet encoder initialization adapted to two input channels. ImageNet initialization is a different pretraining condition, not a SAR-specific foundation model.
- Dataset actually used: Ritu Yadav (KTH), [Modified Sen1Floods11 Dataset for Change Detection](https://doi.org/10.5281/zenodo.7946594), author-published open access under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Cite Yadav's IGARSS 2022 *Attentive Dual Stream Siamese U-Net for Flood Detection on Multi-Temporal Sentinel-1 Data*, plus Bonafilia, Tellman, Anderson and Issenberg, *Sen1Floods11*, CVPR Workshops 2020. This baseline uses the released post-event image and labels; it does not claim to reproduce the paper's two-date architecture.
- Original Sen1Floods11: [Cloud to Street repository](https://github.com/cloudtostreet/Sen1Floods11), pinned source tree `b9e460dabe70230111a3c3d36cd0c5ce03606ee9`. The original GitHub has no licence file and the original GCS hand-label STAC collection says `proprietary`; [upstream issue #18](https://github.com/cloudtostreet/Sen1Floods11/issues/18) is unresolved. The CC-BY claim here comes specifically from Yadav's author release, not from the original repository or a third-party Hugging Face mirror.
- `source_record.json` preserves the author's publication metadata and file checksums. Labels are fetched from that release. To avoid a slow sequential 730 MB transfer, the post-image ZIP central directory is read through bounded HTTP ranges, and each image is fetched from the original public GCS object. Every member's byte count and ZIP CRC32 matches the author release; SHA-256 for the retrieved bytes is recorded separately. A CRC32 match is an integrity check, not a cryptographic comparison with a fully downloaded author ZIP.

## Frozen protocol and data

`protocol.json` is written before downloading and inspecting image labels; `prepare.py` refuses changes or a replacement completed manifest. All 446 chips are used, with complete flood events assigned to different splits: nine events train (363 chips), India validation (68), Bolivia final test (15). Original random chip splits are not used for this experiment. Entire-event separation prevents nearby chips from one event entering both train and final test. Fifteen chips from one event are not fifteen independent catastrophes.

The two SAR channels are VV and VH in dB, clipped to [-30, 0] and scaled to [0, 1] by a fixed rule, not fitted on test images. Raster shape, CRS and affine transform alignment are checked; affine coefficients may differ by at most 1e-12 degrees, far below one pixel. Label -1 and invalid/nonfinite SAR pixels are excluded from loss and metrics. Neither weak automatic labels nor permanent-water-only JRC labels are used. `manifest.json` records all image/annotation/prepared hashes and source paths, transformations and label support. Raw and prepared arrays remain ignored locally and on the isolated Modal Volume.

Four predeclared trials compare scratch/ImageNet initialization with seeds 0 and 1. Each trains on random 256×256 crops (horizontal/vertical flips), batch 8, AdamW learning rate .0003 and weight decay .0001, masked BCE plus soft Dice, at most 30 epochs with patience 6. Validation evaluates complete 512×512 chips. Epoch selection maximises pooled validation water IoU, breaking ties by lower validation loss. Trial selection maximises validation water IoU, then model name and seed. Model output uses fixed probability threshold .5. A simple VH threshold baseline searches -30 to -5 dB in .5 dB increments using validation IoU only; an all-dry reference is also reported.

Workers physically extract train/validation arrays only. All four complete 68-chip validation reports are required before `train.py` freezes `selection.json`, checkpoint hash and the VH threshold. Only a separate call can materialise Bolivia data and score the frozen winner. Its exclusive once-only marker is committed even if scoring fails. All final chip metrics and images remain available; test-based reselection or threshold adjustment is prohibited.

## Run

Use the existing locked `bonus_model` environment. The Modal image is built from its frozen `uv.lock` export, with local training source added through `Image.add_local_file`.

```bash
uv run --project bonus_model python hazard_ml/flood/prepare.py
uv run --project bonus_model python -m unittest discover -s hazard_ml/flood -p 'test_*.py'
modal volume create momentum-radar-flood-v1
tar -czf hazard_ml/flood/input.tar.gz -C hazard_ml/flood manifest.json protocol.json prepared
modal volume put momentum-radar-flood-v1 hazard_ml/flood/input.tar.gz input.tar.gz
modal run hazard_ml/flood/modal_job.py --run-id radar-first --manifest-sha e55ce2068ac9af3fb6e7a13b4eba45075caf20d8ff1e810ebac0c52107ca1967
```

Retrieve `runs/<run-id>/<scratch|imagenet>-seed<0|1>/validation.json` into `results/trials/`. Then freeze locally with `uv run --project bonus_model python hazard_ml/flood/train.py hazard_ml/flood/results/trials --manifest-sha <sha> --selection hazard_ml/flood/results/selection.json`. Upload the selection under a unique filename and invoke the app with the same run ID/hash plus `--final --selection-file <filename> --checkpoint-file runs/<run-id>/<selected-trial>/model.pt`. Retrieve metrics, the final marker and optional prediction rasters. Checkpoint SHA-256 and full provenance are recorded; checkpoints remain on the Volume rather than being silently installed in the city model.

Resource bounds: four H100 containers, 8 CPU cores/16 GiB, 900-second timeout per trial, no retries; one H100 final container, 4 CPU cores/8 GiB, 180 seconds, no retries. The specified worst-case compute is approximately $5.9 before network/storage at the rates checked for this session. Actual hardware, wall times, failure attempts, usage snapshots and stopped-app evidence belong in `results/execution_audit.json`; billing can lag. Use `modal run`, never a persistent deployment, and stop any remaining own app after completion.

## Measured result, 5 December 2026

All four planned trials completed on NVIDIA H100 80 GB HBM3, with zero test chips materialised in trial containers. The local-entrypoint clock was 40.832 seconds for the matrix; it includes function invocation but excludes initial CLI image setup. Per-trial training/evaluation clocks were 19.75–27.27 seconds. These are completed 8–15-epoch runs stopped by the predeclared patience rule, not timeouts. The selected checkpoint was from epoch 4. Torch was 2.15.0+cu132, SMP 0.5.0, with 14,325,073 parameters per model.

| Initialisation | Seed | Best epoch | Validation water IoU | Validation water F1 |
|---|---:|---:|---:|---:|
| Scratch | 0 | 4 | .553648391 | .712707450 |
| Scratch | 1 | 8 | .553648356 | .712707420 |
| ImageNet | 0 | 9 | .549953009 | .709638300 |
| ImageNet | 1 | 2 | .545965175 | .706309798 |

The two scratch IoUs happen to be nearly equal, but the predictions are not constant or identical: validation truth water share is 12.37%; scratch-0 predicted water share is 11.41%, scratch-1 10.93%, with different confusion counts in `results/sanity_audit.json`. An all-water validation rule would achieve only .1237 IoU. No criterion was changed to break this near tie: the protocol uses exact validation IoU, selecting scratch seed 0.

`results/selection.json` freezes checkpoint SHA-256 `a32270bbeae58d51fb9b74d75fb3bb1dbcd8ae0ff8a10b9fbe93c7094155ce99`, the exact dataset manifest and a validation-fitted VH cutoff of -21.5 dB. The final call scored 15 complete Bolivia chips once, covering 2,824,434 valid pixels including 451,901 water pixels. An additional 1,107,726 invalid pixels were excluded consistently. Pixel counts do not imply independent samples.

| Frozen final method | Water IoU | Water F1 | Precision | Recall |
|---|---:|---:|---:|---:|
| Selected ResNet-18 U-Net, scratch seed 0 | .7224 | .8388 | .8025 | .8785 |
| Validation-selected VH threshold | .6544 | .7911 | .8067 | .7760 |
| All dry | .0000 | .0000 | undefined | .0000 |
| All water (derived reference) | .1600 | — | .1600 | 1.0000 |

The U-Net improves pooled IoU and recall, with slightly lower precision than the VH baseline. Performance varies substantially: the mean of the 15 chip IoUs is .4623, including failed small-water chips, versus .7224 when pooling valid pixels. One large false-positive case is `Bolivia_242570` (IoU .350); three chips have zero IoU. All 15 examples, including these failures, are exported by `export_review.py` into `results/review/`: fixed-scale VH grayscale, reference masks and predictions. Source invalid pixels are gray in the masks. `results/pred/` contains georeferenced single-band prediction GeoTIFFs (0 non-water, 1 water, 255 invalid). These are reference-annotation agreements from one external flood event, not Seattle accuracy, future flood prediction or flood-depth estimates.

Final remote scoring took 1.589 seconds; the local-entrypoint final call took 14.085 seconds. One preceding app failed during remote module import before training (local-only path assumption); it is INCONCLUSIVE for quality, the corrected path is covered by a regression test, and the attempt is included in the audit. At the saved billing query all three own apps were stopped with zero tasks. Visible provisional cost was $0.21183835 for the matrix and $0.01261988 for final scoring; failed startup currently showed $0, total $0.22445823. Workspace metered usage was $3.33021933 with $0 billed. These are displayed snapshots, not guaranteed final charges; storage/network and recent usage can lag.

The complete checkpoint remains on `momentum-radar-flood-v1` at `runs/radar-unet-event-20261205/scratch-seed0/model.pt`. The final marker, metrics, four validation histories, source hashes, frozen selection and billing receipts are retained under `results/`. Reproduction should create a new run ID and use the frozen input manifest `e55ce2068ac9af3fb6e7a13b4eba45075caf20d8ff1e810ebac0c52107ca1967`; never repeat this final test to tune the model.
