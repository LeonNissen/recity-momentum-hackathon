# Today / 2080 hazard comparison — parked for Florian

Felix handed the video to Florian on 6 December at 04:35 PT and retained only the opening forecast. **No further render was started after that instruction. No qualified current-plan MP4 or Higgsfield start frame was completed by this scene**

The intended scene is three independent simultaneous comparisons: river flood, physical landslide and wildfire. Today is left, 2080 right, with the same camera, event clock and physical weather. Only `Today` and `2080` appear on screen. No wipe, full-film assembly, casualties or invented impact numbers. The requested next targets are five seconds each, native 24 fps, delivered at 60 fps

## Viewing floor and scout names

Anything presented to Felix must be rendered at **native 1920×1080, without upscaling, with at least 64 full samples and sharp, correctly loaded textures**. Denoising supplements those samples; it does not replace them. An encoded 1080p file alone does not establish native resolution or quality

If the complete shot takes too long, provide **three full-quality stills first** and clearly report that only stills are ready. `quality_local.py` defaults to first/middle/last source frames at the native 64+ sample floor. For the split comparison, render both sides at the same three indices, then compose three native paired stills with the documented centre crops. Inspect texture sharpness and all three images before presenting them; this is a fallback, not a request to resume the parked render

Low-quality timing/layout work is called a **scout**, never a review clip. `render.py` and the standalone `scene.py` require output versions named `scout` or `scout-<name>`; the low-sample encoder records `status=scout` and `for_felix_review=false`. Its scaling path cannot produce a qualified review output. Existing historical files retain their original names for provenance and remain rejected/internal

## Revised order and faster cut

Felix's 03:50 PT order governs future editing: gloomy old Seattle with “Seattle, Washington” → typed `improve seattle, make no mistakes` → new Seattle → forecast warning → children at Rain Grove → approaching storm → boarding/refuge → flood, landslide and aftermath → simultaneous-hazards ending/end card

The scene-specific update explicitly leaves **old-vs-new-split unchanged**. These simultaneous comparisons belong with the hazards. They do not replace the opening title/prompt/reveal or duplicate its old-to-new wipe. Keep the river comparison first among these three clips

For the faster cut, retain the planned five-second masters but select **two-to-three-second excerpts** after reviewing qualified renders. The hazard must already be legible at the excerpt's first frame, with both labels readable. Trim exactly the same source-frame window from both halves; do not offset or accelerate one side to exaggerate an advantage. Choose the actual in/out points from completed footage: no qualified short variant or tested timing is claimed here

This is documentation for Florian's edit, not a rendering restart. The 04:35 PT handover remains in force. **Nothing is assembled until Felix says so**; shared edit files and the film timeline remain untouched

## What is reusable

| Item | State |
|---|---|
| [Tracked reference stills](references/) | Small, watermarked **historical layout studies**, committed so they survive outside this Mac. Not approved visuals or Higgsfield start frames |
| [Camera and source notes](references/cameras-and-sources.json) | Current-plan camera coordinates, actual source hashes, tracked hazard paths, model provenance and archival-still fingerprints |
| `stage.py` | Validated filesystem-only staging of an existing shared city and the tracked current-plan hazard arrays; never exports a city or renders |
| `farm_scene.py` | SCRIPT adapter with real camera animation and per-frame hazard updates, shared look helper, full city context and compass-fixed DEM |
| `prepare_farm.py` | Local asset/config packaging and exact shared-model Volume binding; performs no upload or cloud invocation |
| `quality_local.py` | Native 1080p/64+ Metal proof runner. The tested native still saved, but the process exited139 afterward: incomplete run, not a passing renderer |
| `scene.py`, `views.py`, `landslide.py` | Geographic projection, phase visibility, camera selection and source-field display helpers |
| `prepare.py`, `render.py` | Earlier private simulation reruns and low-sample timing workflow. Outputs are explicitly historical/internal, below the final quality floor |

There were **zero Modal render invocations or paid uploads by this session**. A proposed $35 configured-compute reservation was announced, but no cloud job started. Release that reservation in the shared tracker. The account's last read-only metered value is workspace-wide, not this scene's cost

## Authoritative current-plan source

Shared export, outside its producer's worktree:

`/Users/felix/Code/momentum-resilient-city/runs/film/v4-scenes/prompt-reveal/shared-current-plan-0f29bc5e/`

- Producer commit: `0f29bc5ef65ac5963fcf021b7543e0bd56d770ba`, includes #i134
- Model ID: `143201c2bd3d4142e02b459c3515f5e386350f65fb3e63a61281df12dad927ee`
- Plan ID: `72d209a458f6fc3ad3e1ecbe7059af397e79f5aec3129a390266af516b3844af`
- `seattle-2080.glb`: SHA256 `8e1261eb3d42555942fb2d235df414ff1e0ce705e8cf924f020e82a16947505c`
- `seattle-today-delta.glb`: SHA256 `97301b1516aac6c88888f1f889e565ec7c7dc6ef13bce6f216488a011a8f799f`
- The same directory contains `seattle-plan.json`, `model-source.json` and the producer's successful export log

These large binaries are ignored local assets, not Git attachments. On another machine use the same source revision's model pipeline or obtain the producer's files, retaining its receipt/hashes. Do not mix older `6f700dcd` / `1788abd9` geometry with this accepted plan

Tracked current inputs under `data/hazards/seattle/`:

- `physical_river.json` / `.npz`: paired `surface_m` and `surface_m_plan`, identical forcing/output clock, separate retention/roughness scenarios
- `landslide_runout.json`, selecting `landslide/r162c87_high.npz`: Pigeon Point high-mobility sensitivity, imposed release/friction, uncalibrated
- `wildfire_spread.json` / `.npz`: paired categorical `state` / `state_plan`, assumed wind/fuel/treatment, no structural ignition

At handover all three manifests match plan TIFF SHA256 `d3461518a1c6ff99e71cd8ccb37fd061092981692f673f227e4ee3b1e790622d`; the river style hash also matches `0287c9ea82e50ef9c5dbb66a6598958c146211b3bcfe113b2b82891c5e61adde`. Revalidate after any plan change. Nothing shown estimates lives saved or structural survival

## Camera, physics and look

The paired halves share one camera definition and native frame index. Each quality source frame is **1920 × 1080 / at least64 full samples**. Camera sensor width72mm preserves the original portrait field of view when cropping the central960 ×1080 pixels. Hstacking two such native crops gives1920 ×1080 without upscaling. Source24fps conversion to delivery60fps repeats frames, never invents optical flow

River water interpolates the saved physical surfaces at shared corners; the original coarse wet extent remains. **Top-face winding must point upward:** north-first grid rows run toward −Y. The earlier downward winding made an optical Solidify volume extend upward over roofs. The fix was verified with Blender's evaluated mesh: the optical volume now leaves the exact source top height unchanged. Original model water already has upward winding. The authored20m optical volume is shader containment, not surveyed bathymetry

Landslide uses exact `easting_m`/`northing_m`, shifted by the model's UTM origin. Its source thickness/scarp are draped onto actual exported ground because the solver DSM and display terrain have different interpolation. This displays saved horizontal flow/thickness, not a new absolute-height solve. Thin edges fade by source thickness. Houses/trees are not structurally simulated

Wildfire flames are stylised markers within active vegetation cells; consumed-cell tint is not destroyed buildings. Do not paint a firebreak victory into the picture if the paired source states do not support it

Use the tracked [shared look helper](../../modal_render/README.md), `film/modal_render/look.py`. It supplies reflective dielectric water, Blackman-Harris filtering, AgX contrast/saturation, soft shadows and real regional DEM. River/slide use the same photographed overcast in both halves; a broad diffuse district light supplements the helper's close-shot softbox. Fire uses identical daylight in both halves. Full current city context fills the DEM's central exclusion; do not recrop away all mountains and leave a huge water plane

Existing local assets, no new downloads required:

- DEM: `runs/film/v4-scenes/modal-proof/terrain/seattle-horizon.npz` and its JSON provenance. Credit USGS3DEP/GMTED2010/SRTM and NOAA ETOPO1, distributed by Mapzen; see `film/modal_render/terrain-provenance.json`
- Sky: `runs/film/v4-scenes/modal-proof/input/kloofendal_overcast_puresky_4k.hdr`, [Poly Haven CC0](https://polyhaven.com/a/kloofendal_overcast_puresky)
- Model origin: `[549454.2532220489,5272894.036786707]`; camera clip end at least350km. Mountains stay at fixed geographic positions

### Seven requirements before another city clip

The adapter already applies the shared helper to **both sides of every hazard**. This is implementation evidence, not visual approval. The following checks remain mandatory on the three native-quality paired stills before reporting another clip

| Requirement | Existing implementation and remaining visual check |
|---|---|
| Water | Shared `water_material()` supplies dielectric reflection/Fresnel, two wave scales and absorption for model water and saved flood surfaces. Inspect reflections, wet boundaries and the corrected optical volume at all three times |
| Anti-aliasing | Shared helper disables adaptive sampling, uses at least 64 full samples and Blackman-Harris 1.5px filtering. Animated cameras use the shared shutter. Inspect edges and motion at native size after pairing; no preview scaling |
| Colour | Shared AgX contrast and saturation apply to every side. Preserve identical weather/grade within each hazard pair so the comparison does not manufacture an advantage. Inspect exposure, colour separation and texture detail; the separate opening owns the gloomy-Today/warm-2080 transformation |
| Light and shading | Shared physical daylight or photographed storm sky, soft shadows, material reflections and geographic haze; storm district fill is identical on both sides. Inspect depth, glass and roughness under the actual paired cameras |
| Mountains | Shared real DEM stays fixed in UTM coordinates. Camera bearings computed from the tracked eye/target coordinates are approximately 38.5° for river/wildfire and 315° for landslide, clockwise from grid north. Check the actual native crop against that compass direction: Cascades east, Olympics west, Rainier south-east. Do not move mountains into view or accept an empty/ocean-only horizon; visibility is not established by loading the DEM |
| Newest model | Stage and prepare validate source hashes and exporter scope against freshly fetched `origin/main`. The 6 December recheck found all 21 recorded input hashes matching and no changes in the checked exporter/style scope since producer `0f29bc5ef65ac5963fcf021b7543e0bd56d770ba`. Repeat before any future final and name the producer commit in each delivery |
| Near-camera detail | The shared helper smooths nearby foliage and rigged figures while retaining original geometry/UVs. This scene passes no replacement-tree asset. Smoothing alone does not establish fuller trees or believable figures: inspect foreground silhouettes and density, adjust the camera within the matched pair or request a shared-model asset fix if needed |

Always rebuild the local bundle from the **current main** helper before a resumed render: `prepare_farm.py` copies `look.py`/`terrain.py`, and a packed blend is a snapshot. Use the shared Modal SCRIPT renderer and coordinate its existing total budget only after the render hold is lifted. Historical reference JPEGs and the rejected optical test do not pass this checklist; no current-plan image or clip has yet been accepted for this scene

## Render recipe for a resumed session

No command below was launched as a new render during parking. The staging command itself only copies and validates files:

```sh
uv run python film/scenes/old-vs-new-split/stage.py \
  --source-export /absolute/shared-current-plan-0f29bc5e \
  --out /absolute/new-scene-inputs

uv run python film/scenes/old-vs-new-split/prepare_farm.py \
  --out /absolute/new-scene-inputs \
  --required-model-commit 0f29bc5ef65ac5963fcf021b7543e0bd56d770ba \
  --look-dir film/modal_render \
  --terrain-dir /absolute/modal-proof/terrain \
  --hdri /absolute/modal-proof/input/kloofendal_overcast_puresky_4k.hdr \
  --volume-manifest /absolute/CURRENT-PLAN-model-volume.json
```

The old `current-model-volume-v2.json` is for1788abd9 and will fail the new hashes. Obtain the farm owner's #i134 manifest; do not upload the city separately per scene. The bundle contains per-hazard assets, adapter and Today/Plan remote configurations. Scripts reject unbound paths. Final bundles reject mismatched model code/style scope against fetched `origin/main`; explicit historical look-test bundles permit at most three stills, never a full clip

On a resumed, budget-coordinated run, use the shared farm's SCRIPT route with `--script <bundle>/<hazard>/farm_scene.py --source <bundle>/<hazard>/<side>-remote.json --assets <bundle>/<hazard>/assets`. Pilot a still before a sequence. Source settings: `--width 1920 --height 1080 --samples 64 --fps 24`. Five-second sequence: `--frames 1-120`. Keep explicit per-job `--max-cost`, zero automatic retries, fresh run IDs/output directories, and the shared aggregate cap. See the farm README for the exact CLI syntax

For final pairing crop each side with `crop=960:1080:480:0`, hstack, add only Today/2080, convert to60fps and yuv420p. **Do not feed these full-width source frames into the old preview encoder's scaling path**, which would squash the framing. Require complete120-frame sides, matching clocks/producer revision,300 delivery frames/five seconds, no audio, full decode and an inspected encoded contact sheet before calling a clip ready

No current-plan split-screen start frame suitable for Higgsfield is supplied by this workspace. Florian's agents can render one from this package. An actual current-plan Rain Grove start frame produced by the farm is already tracked at [film/modal_render/reference/rain-grove-current-plan-start.jpg](../../modal_render/reference/rain-grove-current-plan-start.jpg), with [its provenance](../../modal_render/reference/provenance.json); this is a different scene, not a completed split comparison. The historical JPEGs here and the rejected older-plan Metal proof are evidence of layout/debugging only
