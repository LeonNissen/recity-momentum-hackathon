# Shared H100 film renderer

## Full-detail twin recording (#i222, 6 December 11:09 PT)

Felix explicitly requested a new H100 render of the two-minute route after seeing distant coarse buildings. This new request authorises the bounded browser recorder below; the older Florian handover remains historical. Preserve `Downloads/seattle-flythrough-2min.mp4`. The separate HQ target is `Downloads/seattle-flythrough-2min-hq.mp4`; do not install an incomplete file

**Delivered 11:54 PT:** the complete HQ target exists: 592,283,412 bytes, SHA-256 `aa23cd2c9a43e39e909fed9cb0f84bead4da90751012287a4a7eb56d6c4533f6`, exactly 3,600 frames/120 seconds/1920×1080/30 fps/H264/yuv420p/no audio, zero full-decode errors. All 60 original-PNG L40S ranges succeeded; all 45 detail tiles remained resident, all 129 native proof hashes verified after download and every proof/19 decoded stops inspected. Evidence is local under `runs/flythrough/pitch-hq/verified-cloud/`, `contacts/` and `proof-integrity.json`. All six HQ-attempt apps stopped/zero tasks; provisional own metering including failed starts/aborted H100 work was $14.07735, not a final bill. The original movie hash remains unchanged

`browser_hq_pack.py` packs only the built twin's public assets; `browser_hq_app.py` captures its existing WebGL appearance, not a Cycles reinterpretation. The immutable archive is uploaded by SHA-256 to the existing Volume. Each ephemeral H100/L40S worker has 8 CPUs/32 GiB, zero retries and at most 1,200 seconds; up to 80 short disjoint ranges can be submitted, subject to actual workspace GPU concurrency. Chrome/ANGLE must identify NVIDIA hardware, never SwiftShader or llvmpipe. Record actual supplied hardware: Modal supplied an H200 for the first accepted H100-request proof. The long H100/H200 attempt was stopped after driver errors and slow capture; the accepted L40S trial captured 30 close frames in 99.00 seconds including initialization

The additive `?recordDetail=all` flag has three recorder-only effects: `browser-stream.js` requests and retains every detail tile without its normal 2,800 m demand/12-tile budget/450 ms idle gate; `view.js` retains distant facade and solar strips; its train tick accepts exact document-local movie-clock deltas, so shards share one continuous train timeline. Duplicate paused movie timestamps skip redraws. Defaults retain their existing behaviour. No model, mesh, material, city export, camera route, lighting or public interactive budget is changed. Real proof: all 45 tiles loaded and resident, 3840×2160 native screenshot, Lanczos downsampling to 1920×1080, matching 0:06 old/new images inspected. Source geometrical limits remain; higher resolution does not invent missing detail

```bash
# First accept the actual GPU 0:06 proof; output directories must be fresh
uv run python film/modal_render/browser_hq_pack.py --dist /absolute/twin/dist --output /absolute/hq-static.tar.gz
modal run film/modal_render/browser_hq_app.py --archive /absolute/hq-static.tar.gz --out /absolute/new-proof
# Then exactly 3,600 frames at 30 fps: 112 s authored motion plus 8 s final hold
modal run film/modal_render/browser_hq_app.py --archive /absolute/hq-static.tar.gz --out /absolute/new-full --no-proof --containers 60 --timeout 450 --max-cost 60 --gpu L40S
# Explicitly recover only a missing global range in a fresh bounded job
modal run film/modal_render/browser_hq_app.py --archive /absolute/hq-static.tar.gz --out /absolute/new-range --no-proof --containers 1 --start 300 --end 600 --timeout 1200 --max-cost 2
# Assemble only gap-free complete ranges, inspect proofs/stops, then explicitly publish
uv run python film/modal_render/browser_hq_assemble.py --folder /absolute/new-full --output /absolute/verified
uv run python film/modal_render/browser_hq_assemble.py --output /absolute/verified --publish
```

At the checked rates (H100 $4.29/GPU-hour, L40S $1.99, CPU $0.0473/core-hour, memory $0.008/GiB-hour), the H100 proof's 480-second function ceiling is $0.65659; 60×450-second L40S ranges have a $19.683 specified compute ceiling. These bound specified function execution, excluding image builds, startup/scale-down overhead, storage and transfer; they are not final bills. Workspace metering was $65.60529 before the first proof and $70.95529 after the aborted H100/H200 attempt, both $0 billed. Felix's 11:27 PT instruction raises the total credit ceiling to $250; [docs/modal.md](../../docs/modal.md) records his exact words and the $235 operational stop for billing lag. Query billing before/after and stop only the apps this recording starts; change no payment/account settings

Measured first 60-frame L40S range: seek 0.0542 s, RAF wait 0.0284 s, screenshot/readback 2.4253 s per frame; the screenshot step accounts for about 97% of those measured stages. This does not distinguish PNG compression, copying and waiting on GPU completion within that call. The recorder can use lossless CDP `Page.captureScreenshot` with `fromSurface` and `optimizeForSpeed`; `--no-fast` retains Playwright's screenshot path. Accept an actual proof/timing before changing a running farm's capture backend. Both paths enforce native 3840×2160 PNG headers

Workers check every PNG header/dimensions and SHA-256, save selected source proofs and receipts, and encode per-range H264/yuv420p parts with 4K→1080p Lanczos filtering. Before delivery, verify ordered gap-free global coverage, exact 3,600 frames/120 seconds/1920×1080/30 fps, decode the full combined MP4, inspect every stop and shard boundary, and verify the original movie hash is unchanged. A timeout or driver error is an incomplete range, not accepted output. `film/modal_render/test_browser_hq.py` guards coverage/recovery/cost; `twin/src/recorder-stream.test.js` exercises moving full-detail retention and unchanged default idle/distance behaviour

### Cold start for a teammate's agent

Prerequisites: this repo at current `main`, `uv`, Node/npm compatible with `twin/package-lock.json`, local `ffmpeg`/`ffprobe`, and Modal CLI authenticated to the workspace that owns `momentum-film-render-v1`. The teammate needs their own Modal login and access/invitation to that workspace; Felix's token is not shared. `modal setup` writes credentials outside the repo. There are no tokens or secrets in this setup. If the Volume is not accessible, fix the workspace/login/access first; do not create a replacement city export

Run from the repo root, in your own checkout/worktree. Use a fresh `runs/hq-teammate` name on reruns. These commands reuse the already uploaded current browser model, restore its public cache, build the current viewer/route sources and package only the public assets. The archive is 232,581,428 bytes with SHA-256 `b69c8369c4441594477d553e616789dca0a0d380732a3628ef565051fd22efe4`; model ID `084dcc7bb5f275867bd0bb498c6b2fd1415dc52c7ec194a0e798cb9fe0954c44`. No city export is required

```bash
uv tool install modal
modal setup
modal token info
modal billing summary --json
mkdir -p runs/hq-teammate/cache
modal volume get momentum-film-render-v1 assets/b69c8369c4441594477d553e616789dca0a0d380732a3628ef565051fd22efe4/hq-static-v2.tar.gz runs/hq-teammate/cache/source.tar.gz
uv run python -c 'import hashlib,pathlib; p=pathlib.Path("runs/hq-teammate/cache/source.tar.gz"); assert hashlib.sha256(p.read_bytes()).hexdigest()=="b69c8369c4441594477d553e616789dca0a0d380732a3628ef565051fd22efe4"'
uv run python -c 'import tarfile,shutil; tarfile.open("runs/hq-teammate/cache/source.tar.gz").extractall("runs/hq-teammate/cache/site",filter="data"); shutil.copytree("runs/hq-teammate/cache/site/data","twin/public/data",dirs_exist_ok=True)'
cd twin
npm ci
npm run build
cd ..
uv run python film/modal_render/browser_hq_pack.py --dist twin/dist --output runs/hq-teammate/twin.tar.gz
# upload_once is called by the launcher; the SHA-keyed archive is reused on later calls
modal run film/modal_render/browser_hq_app.py --archive runs/hq-teammate/twin.tar.gz --out runs/hq-teammate/proof --gpu L40S --max-cost 1
```

Inspect `proof/proof-00180.png` at full size and `proof/receipt.json`: native 3840×2160, all detail tiles resident, NVIDIA hardware renderer, no page/asset errors. The fast lossless PNG path explicitly uses `clip={x:0,y:0,width:1920,height:1080,scale:2}`, `fromSurface=true`, `captureBeyondViewport=false`, `optimizeForSpeed=true`. A fresh CDP session without that clip returned only 1920×1080 in the local-hybrid session and was rejected. That session reported its corrected native 4K result decoded pixel-identical to normal Playwright PNG at frame 277 (6 December 11:39 PT), with local capture 0.64–0.85 s. This is local validation; cloud speed/driver behaviour must be measured separately. `--no-fast` uses the original cloud-proven PNG path

Start the watcher before the foreground render. It checks workspace-wide metering every 20 s, stops only the app ID recorded by this job at $235 or nonzero billed cost, and ends after its wall-clock limit. It changes no account/payment limits. The latest instruction is $250 total credits, billed $0, including other sessions and metering lag; do not interpret `--max-cost` as a guaranteed final invoice

```bash
uv run python film/modal_render/browser_hq_watch.py --job-dir runs/hq-teammate/render --minutes 30 > runs/hq-teammate/watch.log 2>&1 &
modal run film/modal_render/browser_hq_app.py --archive runs/hq-teammate/twin.tar.gz --out runs/hq-teammate/render --no-proof --route seattle-pitch-2min --containers 60 --start 0 --end 3600 --total-frames 3600 --timeout 450 --gpu L40S --max-cost 30
# Another terminal: request.json gives app_id and run_id; no guessing another agent's app
modal app list --json
# modal app logs <your app_id>   # live logs; stop this log view when done
# Downloads are automatic: part-00.mp4 ... part-59.mp4, native proof PNGs, receipt.json
uv run python film/modal_render/browser_hq_assemble.py --folder runs/hq-teammate/render --output runs/hq-teammate/verified --frames 3600 --target runs/hq-teammate/city-hq.mp4
# Inspect every stop and shard boundary before publishing the verified complete movie
uv run python film/modal_render/browser_hq_assemble.py --output runs/hq-teammate/verified --target runs/hq-teammate/city-hq.mp4 --publish
modal billing summary --json
modal app list --json
# If your own app remains live: modal app stop <your app_id> --yes
```

The working slow-path measurement was 60 ranges × 60 frames on L40S, 10 observed simultaneous slots, first range 174.85 s including initialization/encode; screenshot/readback averaged 2.4253 s/frame and about 97% of measured loop stages. The specified 60×450-second function compute ceiling is about $20 for 3,600 native 4K frames, not measured final spend. H100/H200 did use the GPU, but two H100s hit context-switch timeouts and the long close-pass farm was too slow; no performance gain was accepted from it. Do not infer that a larger compute GPU fixes capture/readback overhead

Other routes: add/choose a valid JSON under `twin/shots/`, rebuild the viewer and repack (paths are bundled by Vite). For a 180-second 30 fps movie use `--route my-route --start 0 --end 5400 --total-frames 5400`; the player holds its final pose after that route's actual end. Assembly also needs `--frames 5400`. Every range is half-open `[start,end)` in global frame numbers; camera time is `min(frame/30, actual route duration)`, and train time is `frame/30`. For a 0–10 s test use `--start 0 --end 300 --total-frames 300 --containers 5 --no-proof`; assembly `--frames 300` expects a complete ten-second movie. To recover an interior missing range, submit it in a fresh output directory and pass both output folders as repeated `--folder` arguments; assembly refuses gaps/overlaps

The shared two-minute archive contains Proposed assets only. A route that enters Today (including the existing 174-second `seattle-pitch-2080`) additionally needs the producer's matching `seattle-today-stream.json` and every file in its `files` list in `twin/public/data/seattle/` before the build. The packer includes these when present and refuses mismatched model/plan IDs; the worker waits for the active phase's detail. Request that existing producer cache rather than running a city export. This extra Today cache is not supplied by the quick-start archive

Look flags: `--query 'look=cinema'` appends viewer query flags without overriding recorder controls. The requested look must actually be implemented in the viewer code included in your rebuilt archive; an unknown flag adds no shader. The standard HQ archive preserves the existing look. The running original 60-range farm used its frozen v2 archive and original PNG path; publishing these scripts or another look does not alter that run

## Florian handover — 6 December, 04:35 PT

Felix handed video generation to Florian and keeps only the opening time-series forecast scene. **Start no new Modal or long local render from this handover.** An already-running current-plan Rain Grove clip may finish. This repository contains the reusable service, scene adapter, camera/look settings and small tracked reference frames; no full-film assembly is performed here

Reuse these files:

| Item | Where / meaning |
|---|---|
| Mountain/water visual reference | [reference/wide-mountains-look.jpg](reference/wide-mountains-look.jpg), 1280×720, historical-plan look reference approved for the mountain direction |
| Rain Grove camera/weather reference | [reference/rain-grove-look.jpg](reference/rain-grove-look.jpg), 1280×720, historical-plan eye-level proof with stylized Kenney people |
| Current-plan start frame | [reference/rain-grove-current-plan-start.jpg](reference/rain-grove-current-plan-start.jpg), 1280×720 copy of actual frame 1 from the 0f29bc5e clip, native source 1920×1080/64samples; ready as a small Higgsfield start-frame cue |
| Image provenance | [reference/provenance.json](reference/provenance.json), exact source image hashes/revisions; these two JPGs are not current-plan final frames |
| One-call look | `film/modal_render/look.py`: water, AA/denoising, grade, soft shadows/haze, fixed real mountains, optional fuller foliage and smoothed figures |
| Rain Grove scene adapter | `film/modal_render/storm_proof.py`, backed by the original storm scene snapshot plus current GLB crop/route/licensed assets |
| Background generator/provenance | `film/modal_render/terrain.py` and tracked `terrain-provenance.json`; rebuild the 4.9MB NPZ as documented below |
| Current canonical city | `/Users/felix/Code/momentum-resilient-city/runs/film/v4-scenes/prompt-reveal/shared-current-plan-0f29bc5e/seattle-2080.glb`, Today delta and producer receipt beside it; read-only, no duplicate export |
| Current-plan storm inputs | `/Users/felix/Code/momentum-resilient-city/runs/film/v4-scenes/modal-proof/current-plan-input/`: new crop, route, immutable original scene snapshot, licensed assets and producer JSON |
| Finished historical look clip | `/Users/felix/Code/momentum-resilient-city/runs/film/v4-scenes/modal-proof/storm-clip/clip-native.mp4`, 1080p/128samples/24fps/84frames; superseded analytical plan |
| Finished current-plan clip | `/Users/felix/Code/momentum-resilient-city/runs/film/v4-scenes/modal-proof/storm-current-plan/clip.mp4`, 1920×1080/64fullsamples/24fps/84distinct rendered frames/3.5s; actual producer0f29bc5e, decoded with zero errors |
| Current-plan shared Volume manifest | `/Users/felix/Code/momentum-resilient-city/runs/film/v4-scenes/modal-proof/current-plan-volume.json`; both new variants uploaded once with producer0f29bc5e |

The canonical producer revision is `0f29bc5ef65ac5963fcf021b7543e0bd56d770ba`, including #i134. Model ID `143201c2bd3d4142e02b459c3515f5e386350f65fb3e63a61281df12dad927ee`, plan ID `72d209a458f6fc3ad3e1ecbe7059af397e79f5aec3129a390266af516b3844af`. City SHA-256 `8e1261eb3d42555942fb2d235df414ff1e0ce705e8cf924f020e82a16947505c` (1,275,362,048 bytes); Today `97301b1516aac6c88888f1f889e565ec7c7dc6ef13bce6f216488a011a8f799f` (616,107,068 bytes). Preserve that producer receipt; later unrelated main commits are not a reason to relabel the model

The eye-level storm camera is derived from the exact Rain Grove route at index 85, 19.7m deck, about 7m behind the children, lens 28mm, a 0.45m push over 84 frames at 24fps, DOF focused on the figures. Camera aims along the real route, nearly north; the fixed DEM is not rotated to invent Rainier behind a north-facing camera. Wide mountain proof A used eye `[-4200,-1800,110]`, target `[900,500,100]`, lens 42mm, looking northeast across real water toward the Cascades

The already-running current-plan clip finished in 430.049s local-entrypoint wall time across four observed H100s. Its `receipt.json`, `ffprobe.json`, `delivery.json`, actual encoded `contact.jpg` and all native PNGs sit beside the MP4. All 84 rendered-frame hashes are distinct, all batch receipts pin0f29bc5e, and the video has exactly84frames/3.500000s/no audio/zero full-decode errors. This is a technically finished current-plan render with the reviewed storm look; Florian owns the final aesthetic decision. No new render was started after the handover instruction

For Higgsfield or another restyling handover, the tracked JPGs are small composition/look cues. Their source geometry and people are visibly stylized. Use the latest full-resolution current-plan rendered PNG as a start frame when available; the already-running clip's output folder will be reported in the mailbox only after retrieval. Model/weather cues are illustrative, and a generated restyle does not certify geometry, physical hazards or person likenesses. No external generation was submitted by this service

Ephemeral `modal run`, Blender 4.5.17 / Cycles / OptiX with CUDA fallback. No CPU fallback, deployment, warm pool, account-limit change or automatic function retry. Scene owners retain their geometry, cameras, animation and lighting. Render settings override only engine/device, exact dimensions, samples, denoising, fps and PNG output

## One command from any scene worktree

Pack the scene first with `bpy.ops.file.pack_all()` and save a fresh `.blend` outside git. All image textures must be packed; external caches must be uploaded separately and use `/vol/` paths. Native Blender 4.5 files are required

```bash
uv run --with modal modal run film/modal_render/app.py \
  --scene storm-approach --blend /absolute/packed.blend \
  --frames 1,42,84 --width 1920 --height 1080 --samples 128 \
  --containers 3 --timeout 900 --max-cost 3.70 \
  --out /absolute/fresh-stills

# Then a contiguous clip, after visual inspection of the stills
uv run --with modal modal run film/modal_render/app.py \
  --scene storm-approach --blend /absolute/packed.blend \
  --frames 1-84 --width 1920 --height 1080 --samples 128 --fps 24 \
  --containers 4 --timeout 900 --max-cost 5.00 --mp4 \
  --out /absolute/fresh-clip
```

Every frame is independently path traced at the requested dimensions. No upscaling or interpolated motion. `--fps` changes playback cadence, so build/retime the animation to that cadence before saving; the service preserves keyframe positions. Ranges are inclusive, can start at zero, and comma-separated still lists work. Use even output dimensions. Each container imports once and renders its interleaved batch serially. Maximum four H100 containers per invocation, 1–2400 frames and 60–1200 seconds per batch. A timeout is an incomplete run, never quality evidence; partial frames remain on the Volume

The command writes all PNGs, optional `clip.mp4`, `request.json` and `receipt.json` locally. The receipt names the actual NVIDIA hardware, selected backend, Blender version, build time, per-frame render time, bytes and SHA-256. Remote files remain at `momentum-film-render-v1:/runs/<run-id>/`. Fresh local output directory and remote run ID are mandatory; existing frames are never replaced. Failed invocations use a new ID. Recover partial files with `uv run --with modal modal volume get momentum-film-render-v1 runs/<run-id>/frames /absolute/new-recovery`

## Scripts and assets

`--script` accepts either a local Python file (uploaded once by SHA-256) or an already uploaded `/vol/...` path. It must export `build_scene(job) -> bpy.types.Scene`, with no rendering side effects at import. `job` includes width, height, samples, fps, frames, optional source path and `asset_root`. Alternatively, existing `build(source,width,samples)` functions work with `--source`, returning a scene or `(scene, ...)`. A script with only a command-line `main()` must be adapted or saved as a packed blend

```bash
uv run --with modal modal run film/modal_render/app.py \
  --scene example --script /absolute/adapter.py --assets /absolute/supporting-files \
  --source /vol/assets/<sha256>/seattle-2080.glb \
  --frames 1 --containers 1 --timeout 900 --max-cost 1.30 \
  --width 1920 --height 1080 --samples 128 --out /absolute/new-output
```

`--assets` uploads that directory beneath the job's `asset_root`; import auxiliary modules explicitly from that directory. No full repo, `.env`, tokens or private files are uploaded automatically. The image includes tracked `film/` Python helpers. A blend containing only packed images needs no assets directory

## Shared city assets: upload once

```bash
uv run --with modal modal run film/modal_render/app.py --upload-models \
  --model-root /absolute/current-producer-model-folder \
  --model-commit FULL_40_CHARACTER_PRODUCER_COMMIT \
  --out /absolute/model-volume-manifest.json
uv run --with modal modal volume get momentum-film-render-v1 models.json /absolute/new-manifest.json
```

`models.json` maps both current producer variants to immutable `/vol/assets/<sha256>/<filename>` paths. Explicit producer folder and full revision are required; both city variants must exist before changing the shared alias, so a default command cannot silently restore historical files. Upload checks existing files before transferring; every session reuses those paths. Local `.blend`, script and source inputs use the same content-addressed storage. No session needs to upload the shared 1.2 GB city again. For local model import and export use the existing scene tooling; this app changes no model source

Verified 03:59 producer snapshot: `1788abd986283f56e315165dc73e4074fa8b4ea6`, including #i179/#i182. Shared Seattle 2080 is 1,195,614,852 bytes / SHA-256 `55205c0003dc8ffdec5566113aba9007575cd133b90b944a280f0c38820face0`; Today delta is 584,822,792 bytes / `eae4085e3c636b95a317979259935c16f567083da6fe63975f85e4696c0fe457`. Both were uploaded once; a repeat of BOTH actually reported `reused: true`. Read the Volume manifest for paths; retain the actual producer revision when later main commits only change unrelated files

**Plan freshness:** #i134 (`7f1a51f7`) subsequently changed the plan/receiving ground. The above exports and all farm outputs pinned to them are **look/camera proofs, not revised-plan finals**. The prompt-reveal producer owns the single new canonical export. Final frames must use that new export, new crop and new producer receipt, then refresh the Volume manifest explicitly. The georeferenced mountain DEM and shared look do not depend on the analytical plan

## Reusable storm look

The full shared call for Felix's 6 December requirements is:

```python
from film.modal_render.look import apply

receipt = apply(
    scene,
    model_commit=export_manifest["commit"],
    required_commit=current_origin_main_model_commit,
    terrain_path="/absolute/seattle-horizon.npz",
    mode="storm",  # proposed = warm daylight; today = cool/gloomy
    hdri="/absolute/kloofendal_overcast_puresky_4k.hdr",
    focus=people_centre,
    samples=128,
    tree_asset="/absolute/pine_tree_01_1k.blend",  # downloaded CC0, with adjacent textures
)
```

`model_commit` is the export's real provenance, never the render script's revision. `required_commit` comes from the current model producer's freshly fetched main snapshot. Mismatch fails before rendering; a later docs-only main commit need not trigger another city export if the producer verifies unchanged model inputs/code and records the actual export source revision. The helper cannot infer which file a caller imported: retain GLB SHA-256, crop manifest and export receipt alongside the render. Source geometry is not regenerated by this helper

The call adds dielectric Fresnel water with two wave scales, coloured absorption and an authored 20m optical volume (not surveyed water depth); 64+ full samples, Blackman-Harris pixel filtering, motion blur and denoising; AgX contrast and saturation; soft physically rendered sun/sky shadows and indirect light; distance haze and a real regional terrain mesh. Storm mode uses a photographed sky and moving glass drops. Original tree centres can receive the downloaded fuller foliage asset; nearby rigged figures receive subdivision and smooth shading. Source city buildings and scored data stay unchanged

Generate the real backdrop once, locally:

```bash
uv run --with pillow python film/modal_render/terrain.py --out /absolute/terrain
```

`seattle-horizon.npz` is 4.9MB; upload it as a scene asset or pack its generated geometry into the blend. The JSON sidecar retains every tile URL/hash, CRS, exact shared model UTM origin and independent peak checks. Georeferenced terrain places the Olympics west, Cascades east and Rainier southeast without rotating mountains to the camera. Camera clip end must reach 350000m. Use the model's actual UTM origin; this supplied asset is for Seattle's origin `[549454.2532220489, 5272894.036786707]`. The coarse regional DEM is distant visual context only; no city terrain or hazard calculation is replaced. Earth curvature is applied to distant heights without vertical exaggeration

Data: [Mapzen Terrain Tiles on AWS](https://registry.opendata.aws/terrain-tiles/), Terrarium elevation decoded with the [documented formula](https://github.com/tilezen/joerd/blob/master/docs/formats.md). Credit: 3DEP, GMTED2010 and SRTM terrain data courtesy of the U.S. Geological Survey; global ETOPO1 terrain data U.S. NOAA; distributed by Mapzen. [Source attribution](https://github.com/tilezen/joerd/blob/master/docs/attribution.md). Verified sampled summit heights: Rainier 4367m, Olympus 2345m and Glacier Peak 3021m; these are DEM samples, not claims of survey summit elevations. Preserve this credit in film delivery notes

`look.storm(scene, hdri, focus=world_point)` replaces old sun/flat sky with a photographed HDRI, a broad cloud-break light, wet deck/pavement microdetail, physical glass droplets with linear motion and rendered shutter blur, DOF and AgX. Call it after staging the scene. It changes named exposed-surface materials only; it adds no houses, trees or people. Its rain motion spans frames -24 to 120 at a 24 fps design cadence. Scene owners may choose different lighting and preserve it through the packed-blend route

`storm_proof.py` is a separate adapter of the original storm owner's close staging, retimed from 8 to 24 fps. Its input snapshot contains `storm_close.py`, original `rain-grove.glb`, route JSON, the two licensed Kenney figures under `library/`, and `approaching_storm_4k.hdr`. The HDRI is [Approaching Storm by Greg Zaal, Poly Haven, CC0](https://polyhaven.com/a/approaching_storm), downloaded from `https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/approaching_storm_4k.hdr`. Weather and people are illustrative, not physical hazard evidence

The initial Approaching Storm HDRI smoke was rejected for being too bright. The updated adapter uses [Kloofendal Overcast Pure Sky, Poly Haven, CC0](https://polyhaven.com/a/kloofendal_overcast_puresky), real DEM context, latest-model provenance JSON, the fuller pine asset and the Kenney GLBs' adjacent `Textures/colormap.png`. Missing external images now stop the worker before rendering. Do not reuse an old source/crop and label it current

OptiX's first H100 render compiled kernels for about seven minutes in the initial smoke. Later renders use immutable kernel-cache snapshots copied from the Volume to local `/tmp` caches before Blender starts, then saved back after exit. The live OptiX database is never opened on a network mount, per [NVIDIA's cache documentation](https://raytracing-docs.nvidia.com/optix9/api/group__optix__host__api__device__context.html). Cache reuse is an optimization, not a guaranteed render-time limit; receipts name the snapshot used

## Budget and shutdown

Check `uv run --with modal modal billing summary` before and after. The verified 6 December rate is H100 $4.29/h, CPU $0.0473/core-hour and memory $0.008/GiB-hour. At 8 cores/32 GiB each worker is bounded by $4.9244/h × timeout, plus an optional CPU encode ceiling of $0.07. The command refuses a compute ceiling above `--max-cost`; this is a configured compute bound, not measured spend, and excludes storage, transfer, builds and billing lag. Confirm current rates if they change

Four workers × 900 seconds are at most $4.9244 specified worker compute; three still workers × 900 are $3.6933. Felix raised the total hackathon cap to **$170 metered, credits only**, at 03:58 PT on 6 December: "2. Modal cap: stay in $80 or raise bro raise to 170$ go." The proof round still aims below $15 before broader scene rendering. Other scene owners must coordinate allocations with the master; **this command is not a fresh spending authorization**. Do not start all ten scene jobs at once without checking remaining aggregate credits and their authorized allocation. Never enter payment data or change account limits

`modal run` exits and its app stops; do not use `modal deploy`. Record app IDs from logs, verify own IDs in `uv run --with modal modal app list --json`, and stop any remaining own app with `uv run --with modal modal app stop <own-app-id>`. Leave peer apps alone. Billing can lag: report before/after workspace numbers and per-app receipts as provisional

Official API references checked after Context7's quota error: [Volumes](https://modal.com/docs/guide/volumes), [GPU](https://modal.com/docs/guide/gpu), [Function](https://modal.com/docs/sdk/py/latest/Function), [Blender 4.5 RenderSettings](https://docs.blender.org/api/4.5/bpy.types.RenderSettings.html)

## Measured proof, 6 December

The first native 1920×1080 / 128-sample wide frame took 81.359s end to end (38.941s frame), and three storm stills took 71.881s end to end (20.822/18.231/17.779s frames). The eye-level rain pilot took 33.569s end to end / 22.197s frame. Actual NVIDIA H100 80GB HBM3, OptiX tracing and CPU OpenImageDenoise were verified; forcing OptiX denoising failed in a real test and was replaced with the validated OIDN path

The full storm **look proof** completed 84 independently path-traced 1920×1080 / 128-sample frames across four H100s in 663.372s local-entrypoint wall time, including startup/queue/retrieval. All 84 image SHA-256 values are distinct. The reviewed `runs/film/v4-scenes/modal-proof/storm-clip/clip-native.mp4` is H.264, 24fps, exactly 84 frames / 3.500000s, no audio, full decode with zero errors. It retains the older 1788abd9 model and stylized Kenney people; neither final-plan nor photoreal-person approval is claimed. Stills preceded the clip, and actual encoded contact samples were inspected

The encoder uses a numbered image2 sequence at an exact requested frame rate, even for sparse source frame numbers. The earlier concat-timestamp version is retained only in historical proof output; `clip-native.mp4` was rebuilt directly from all PNGs with the exact timebase. The corrected remote encoder also gets its own tiny real fan-out/MP4 smoke test

Prepared title-flyover, matched Today/Proposed and train scenes were also rendered read-only as pilot images and handed back through the mailbox; their camera/compositing/boarding decisions stay with the scene owners. Frame 51 of the train pilot needs the owner's visual doorway/occlusion review before a full render. No full film is assembled by this app
