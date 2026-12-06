# Larger damage models on fresh source tiles

Felix requested larger open-source models, larger GPUs and more parallel training. This expands the first xBD experiment without replacing its frozen results. It remains an **external annotated-region benchmark**, with no demonstrated Seattle transfer or image-only building localisation.

## Data and what is held out

The pinned public `EVER-Z/torchange_xView2` mirror revision is `cda47e44377258222166dac63a85068e8bdca446`, sourced from xBD/xView2 (Gupta et al.,2019), Maxar/DigitalGlobe imagery and source damage masks. Data and derived crops use CC BY-NC-SA 4.0; see `LICENSE-xBD.txt` and the original experiment's source/licence receipts. Labels are no-damage/minor-damage/major-damage/destroyed, with background0 and unclassified255 excluded. Connected damage-mask regions define inputs, so touching same-class buildings can merge and the regions are not model detections.

The first experiment used the first three mirrored training shards. This one uses **all fourteen remaining shards**, 6,982,292,895 original bytes and 2,304 new source tiles. Every complete Parquet file must match its immutable Hugging Face LFS SHA-256. Its old 495 tile IDs,990 source-image hashes and all prepared-crop hashes are excluded from every new split. Exact duplicates within the expansion or crossing splits are rejected. The crop rule remains class-agnostic SHA-ranked maximum 24 components/tile, source region area ≥16 px / minimum side 3 px / aspect ≤10, square 1.5× context / minimum 32 px, now 224×224 JPEG95.

| Reference | Training | Harvey validation | Fresh Palu/Mexico tile test |
|---|---:|---:|---:|
| No damage | 14,114 | 1,838 | 3,619 |
| Minor damage | 2,945 | 591 | 7 |
| Major damage | 1,938 | 1,689 | 74 |
| Destroyed | 3,456 | 187 | 445 |
| Total regions | 22,453 | 4,305 | 4,145 |

The new final images come from Palu tsunami and Mexico earthquake events already studied in the earlier experiment. They are new source tiles, **not wholly new events for this research programme**. No image from either event enters training. Harvey is validation; other events train. Regions within a source tile/event are correlated; seven minor-damage references cannot support a strong class claim. The mirror lacks coordinates needed to establish a spatial buffer between neighbouring tiles. Zero exact overlap is a hash/identity audit, not proof of a geographic buffer.

Frozen manifest SHA-256: `1f0b08c345429e374b956fa39201dcdea3b6bfd413b0261594e3e81be5da3f1c`. Old 1,074 test regions are development evidence: their failures motivated lower encoder learning rate, head warmup and less aggressive class weighting. They are excluded entirely here. No new final prediction is used to select models or training options.

## Models and frozen selection

Eight trials compare four configurations, each seeds 0/1:

| Configuration | Pretraining | Upstream model-card licence |
|---|---|---|
| ResNet50 post-only | `resnet50.a1_in1k`, ImageNet1k | Apache-2.0 |
| ResNet50 paired | same checkpoint | Apache-2.0 |
| ConvNeXt-Base paired | `convnext_base.fb_in22k_ft_in1k`, ImageNet22k→1k | Apache-2.0 |
| Swin-Base paired | `swin_base_patch4_window7_224.ms_in22k_ft_in1k`, ImageNet22k→1k | MIT |

The ConvNeXt and Swin source cards describe 88.6M / 87.8M classifier parameters respectively; actual experiment parameter counts include a new head and are reported per trial. A shared encoder processes paired images; pooled pre/post features and their absolute difference feed a 256-unit head. These compare data, pretraining, resolution and training regimen as well as architecture, so a gain cannot be attributed solely to model size.

Pretrained weights are downloaded once on CPU from exact Hugging Face revisions in `spec.py`, checked against declared LFS hashes, and finite-forward-tested. GPUs load the verified local `.safetensors` file through `pretrained_cfg_overlay`; offline mode prevents hidden downloads or revision drift. Preflight receipts retain licence, model-card hash, weight hash/size and finite output.

`results/protocol.json` froze every option before matrix quality results: 224 px, batch 64, BF16 autocast/FP32 parameters, maximum 12 epochs or 3,000 optimizer steps, validation patience 5, first 2 epochs head-only warmup, AdamW encoder lr 1e-5 / head lr 3e-4 / weight decay .01, inverse-square-root training-class-frequency cross entropy, shared flips/quarter rotations. Each trial sees only train/validation pixels. `freeze.py` requires all eight complete reports on the exact 4,305 validation IDs, rejects smoke/test access and freezes the highest four-class validation macro F1, tie-breaking accuracy/config/seed. The final call is separate and once-only.

The old post-only seed 0 and old selected paired seed 1 checkpoints are fixed as same-new-test comparators before evaluation, using their recorded hashes. Their 224 px prepared crops are resized 160 px for those original models. Binary any-damage metrics collapse the same four-class argmax predictions without fitting thresholds. All final predictions and errors are retained.

## Compute and preparation integrity

Fourteen CPU preparation calls download/hash/prepare directly on Modal, at most 6 concurrently (4 CPU / 8 GiB, 600-second timeouts, retries 0). Only crop archives and metadata persist; raw source Parquets use temporary storage. The Mac retrieves metadata/results rather than 7 GB of raw inputs. GPU trials request H200, with H100 as a capacity fallback, at most 8 containers, 8 CPU / 16 GiB each, 1,800-second timeouts, retries 0. Final evaluation is one GPU / 600 seconds. All eight H200 containers were observed, and direct `nvidia-smi` confirmed NVIDIA H200 with 143,771 MiB memory. No deployment or account-limit change is involved.

At measured rates H200 is $4.99/GPU-hour; maximum configured eight-trial execution is about $21.99 including 8 CPU / 16 GiB per worker, plus final/preparation/storage/transfer. This is a resource planning bound within the parent's $35 allocation, not a hard workspace-wide billing limit. All failed attempts and pending metering belong in the execution audit.

Preparation initially observed an HTTP200 response declaring 494,896,074 bytes but ending at 293,398,937 bytes for shard006. The LFS guard correctly rejected it; the underlying cause of the incomplete transfer is unverified. All 14 remote header probes showed HTTP200/full declared lengths/no Content-Range, so a cached partial-range response was not observed. The downloader now permits at most4 requests, resumes at the actual received offset only with HTTP206 and matching Content-Range offset/total, and still requires the full original SHA. The successful natural retry completed in one full response; it did not exercise resume. A separate controlled-interruption validation and unit tests distinguish proof of the resume path from that successful retry. No integrity check is bypassed.

## Reproduce

Use unique volume/run/selection names for a new experiment; the frozen manifests, selections and final markers refuse replacement:

```bash
modal volume put momentum-disaster-damage-scale-v1 hazard_ml/damage/data/manifest.json baseline_manifest.json
modal volume put momentum-disaster-damage-scale-v1 hazard_ml/damage/inventory.json inventory.json
modal run hazard_ml/damage_scale/modal_prepare.py
modal run hazard_ml/damage_scale/modal_job.py --run-id unique-weight-preflight --weights
modal volume get momentum-disaster-damage-scale-v1 data/manifest.json runs/damage-scale-manifest.json
uv run python hazard_ml/damage_scale/freeze_protocol.py runs/damage-scale-manifest.json runs/unique-protocol.json
modal volume put momentum-disaster-damage-scale-v1 runs/unique-protocol.json protocol.json
modal run hazard_ml/damage_scale/modal_job.py --run-id unique-matrix --manifest-sha <exact-manifest-sha> --gpu H200
uv run --project bonus_model python -m unittest discover -s hazard_ml/damage_scale -p 'test_*.py'
```

The GPU image uses `bonus_model/uv.lock`; the CPU preparation image pins its NumPy/Pillow/SciPy versions from that lock and PyArrow 26.0.1. Checkpoints remain in volume `momentum-disaster-damage-scale-v1`, under `runs/<run-id>/<config>-seed<n>/model.pt`. Retrieve all eight `validation.json` files before invoking `freeze.py`; upload that frozen selection before `modal_job.py --final`. No test-based reselection or repeated final scoring is permitted.

## Measured results, 5 December 2026

All eight trials completed on actual NVIDIA H200 GPUs in **509.238 seconds end to end**, with eight containers observed concurrently. Per-trial training/validation took 180.639–375.124 seconds. The planned optimizer-step/early-stop bounds completed normally; an evaluation epoch can be partial when the 3,000-step limit is reached. Two seeds repeat the same data, not independent test samples.

| Configuration | Seed | Validation accuracy | Validation macro F1 | Best epoch |
|---|---:|---:|---:|---:|
| ResNet50 post | 0 | .4337 | .2342 | 5 |
| ResNet50 post | 1 | .4362 | .2356 | 5 |
| ResNet50 paired | 0 | .4307 | .2484 | 5 |
| ResNet50 paired | 1 | .4367 | .2471 | 3 |
| ConvNeXt-Base paired | 0 | .4474 | .2462 | 1 |
| ConvNeXt-Base paired | 1 | .4286 | .2514 | 1 |
| Swin-Base paired | 0 | .4630 | .2600 | 7 |
| Swin-Base paired | 1 | .4242 | .2864 | 1 |

`results/selection.json` froze Swin-Base paired seed 1 before final inference, checkpoint SHA-256 `138fccbe59125df72c3bd03a3d355e88404094c35211623e0a1c88b0e32a9de3`. Its actual model has 87,530,940 parameters. **The winning checkpoint is from head-only warmup epoch 1:** its larger pretrained encoder was frozen, and its new damage head was trained. Later full-encoder fine-tuning was attempted but selected worse on validation. This is not evidence that updating all 87.5M parameters improved the task.

The one-time final evaluation compared the frozen winner and both fixed older checkpoints on the **same 4,145 fresh regions**:

| Checkpoint | Four-class accuracy | Four-class macro F1 | Any-damage precision | Any-damage recall | Any-damage F1 |
|---|---:|---:|---:|---:|---:|
| Selected Swin-Base paired | .6031 | .3258 | .2155 | .7529 | .3350 |
| Original post-only seed 0 | .4224 | .2712 | .1625 | .8099 | .2707 |
| Original paired seed 1 | .3954 | .2435 | .1604 | .8308 | .2689 |
| Training majority, always no-damage | .8731 | .2331 | .0000 | .0000 | .0000 |

The larger selected model improves macro F1 and reduces binary false positives from 2,195 to 1,442 versus the fixed post-only checkpoint, while damage recall falls from 426/526 to 396/526. It still wrongly labels 1,442 of 3,619 undamaged reference regions as damaged. Its binary precision is only 21.5%, so it is **not suitable for deployment or Seattle damage claims**. The majority predictor's high accuracy illustrates why raw accuracy alone is misleading here.

| Class | Final support | Selected precision | Selected recall | Selected F1 |
|---|---:|---:|---:|---:|
| No damage | 3,619 | .9436 | .6015 | .7347 |
| Minor damage | 7 | .0035 | .4286 | .0069 |
| Major damage | 74 | .0215 | .0676 | .0326 |
| Destroyed | 445 | .4223 | .7079 | .5290 |

Final inference/comparison took 18.199 seconds remotely; the whole final call, including extraction and complete gallery export, took 58.975 seconds. No cutoff, checkpoint or model was changed after seeing these results. `gallery/data.json` plus images retain all 4,145 real before/after pairs, source references, selected and older predictions and every error. The final test is now development evidence for any future work, not a reusable independent score.

The controlled source-transfer check succeeded: after a deliberately truncated first body at 8 MiB, the real origin returned HTTP206 `bytes 8388608-494896073/494896074`, reconstructing 494,896,074 bytes with exact LFS SHA-256 `105d95bbc3ff804ed7f9481c0f9177cc995cf72fdc21fcfc9a4f2cb40b30083d`. `results/controlled_resume_audit.json` distinguishes this from the natural retry, which completed in one full HTTP200 response. Unit tests independently cover bad ranges, wrong hashes and the four-request bound.

`results/execution_audit.json` records all nine scale-phase apps, verified stopped with zero tasks, plus resource bounds and original billing rows. The visible app subtotal at the snapshot was **$4.54087**, including reported preparation attempts, CPU weight preflight, matrix and final evaluation. One failed import/preflight app had no billing row yet; that is pending/unknown, not proof of zero cost. Workspace summary was $15.06352 metered/$0 billed. These are incomplete, provisional snapshots, including possible storage/network/image-build lag, and remain below the planned $35 allocation; no account limit was raised.

The complete gallery is 116 MB and keeps every paired final input, including 1,645 selected-model errors. Weights are not committed: retrieve the selected checkpoint into a new ignored output path if needed:

```bash
modal volume get momentum-disaster-damage-scale-v1 runs/xbd-larger-8trials-20261205/swin-base-paired-seed 1/model.pt runs/damage-scale-selected.pt
```

Use `fetch.py <run-id> <new-report-directory>` for all eight validation reports, `--preflight` for the three immutable pretrained-weight receipts and `--final` for metrics/once-marker/complete gallery. The fresh final has already been scored once; fetching is read-only and does not rerun inference. Guard tests cover incomplete/corrupted transfers, wrong resume ranges, bounded requests, complete/smoke-safe selection and a final marker written before test-pixel access.
