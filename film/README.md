# Seattle film fallback

## Experimental versions A and B — assembly authorised (#i192)

The latest acting-user task explicitly authorises this workspace to integrate two ideation versions, superseding its earlier no-assembly hold for this task. Florian's generation/source work stays separate. No scene-owner file, v3 edit or version A output is overwritten

**A** is the finished earlier trailer: local `runs/film/seattle-60s-v4-trailer.mp4` and `-contact.jpg`, SHA-256 `0a0a59269f93b55e9c61b714f7e5d27ae70549bcaeb5c52d7f44d57e106a2b64`. Its earlier-plan source boundaries remain documented below

**B** follows the faster new order, using delivered clips as soon as at least five beats exist. [edit-v4b.json](edit-v4b.json) is a separate 19-segment EDL: fixed 3-second organiser intro / 5-second outro, 17 content shots of **2–4 seconds**, 60 seconds / 3,600 frames total. It selects nine delivered scene families: gloomy Today/title, prompt/reveal, new skyline, forecast, Rain Grove, storm, boarding, river comparison and mapped finale. The kids beat uses three close angles, ending with darkening sky. The storm proof is from the current #i134 city; multiple other shots are older-plan previews/scouts, explicitly listed in the receipt. **B is a mixed-source rough cut, not a homogeneous current-model final**

| Missing new beat / owned stand-in | Exact source |
|---|---|
| Landslide | Version A, 36–40 s: real sampled older-plan bluff, authored failure/soil/debris, not a physical runout result |
| Warm aftermath | v3, 44–47 s: actual older-plan wetland |
| Other-city benchmark | Version A, 50–53 s: retained 20-city input/exposure constellation, not redesign outcomes |

The delivered prompt scout also has superseded look/geometry. The first contact-sheet review found its inherited caption faint and different from the requested exact text; B masks that caption and redraws **`improve seattle, make no mistakes`** in lower case, typed character by character. The underlying source is untouched and its hash/preparation are recorded. The bookend repeats the Rain Grove follow preview, labelled as an illustrative proposal, not documentary recovery

The forecast session delivered its compact **variant B** during integration, so B was re-cut to use `opening-forecast-crt-b-3s.mp4`: real measured input traces, native upper q0.9 and threshold/warning, from the separate historical replay. Its source receipt is `runs/film/v4-scenes/opening-forecast/opening-forecast-crt-b-receipt.json`. The skyline and train departure each gain half a second to keep the full minute while all content shots stay within 2–4 seconds. The native quantile is not a calibrated event-probability interval or a wired evacuation trigger

The proof card reads the current `results/exposure.csv` at composition and shows the river-zone resident reduction, not lives saved. It captures the full source row and CSV hash. The river comparison's own scenario labels are retained; a mapped 500-year exposure caption does not turn its animation into a 500-year or compound physical simulation

```sh
uv run python film/render_v4b.py
```

[render_v4b.py](render_v4b.py) reuses the tested per-clip normalisation and atomic 60-second delivery in [assemble_feedback.py](assemble_feedback.py). The B wrapper deliberately allows the specifically authorised recorded stand-ins, while the stricter final-source checker remains unchanged. It refuses short clips, checks that at least five distinct delivered beats exist, freezes/hash-checks inputs, normalises each clip before concatenation, asserts the complete frame clock and fully decodes before publishing. Re-cuts archive the previous recognised B file; an unrelated existing Downloads file is not overwritten

Requested output: **`/Users/felix/Downloads/seattle-film-v4b-rough.mp4`**, `-contact.jpg`, `-receipt.json`, `-edl.csv`. A matching local movie/contact and build/source history stay under `runs/film/v4b/`; all binaries remain ignored. Re-run after selecting a newly delivered clip in the EDL. Do not silently replace a named stand-in with unreviewed media. Existing v1/v2/v3/A hashes are asserted unchanged on every B assembly. No Blender render, city export, Modal/Higgsfield call, music or payment is part of this integration

Latest reviewed B: **60.000 s / 3,600 frames / 1920×1080 / 60 fps / no audio / zero full-decode errors**, 22,207,076 bytes; SHA-256 `48e4bc31ff537c07fade7fdc72ff9cb3acf8e51896de515accf70c4221c7d49d`. Encoded contact inspected after the new forecast re-cut; prompt and proof card also checked at full size. The first B and prompt-corrected intermediate are archived locally. Contact SHA-256: `964bd39ddbd3a35ccc0074e20610215ba643c7eda3c918d0e1b2d2de8b4b72a7`

The review also reproduced a contact-sheet refresh bug: FFmpeg declined an existing JPG name while the movie had been replaced. The shared encoder now creates a fresh JPG and atomically publishes it; its real-media regression starts with a stale contact marker and verifies replacement. **Four film regressions completed in 14.853 s**, including mixed dimensions/cadence, exact 60-second full encode/decode and stale-contact replacement; film Ruff is clean. One repo gate completed after analytical-table refresh: **730 Python tests / three skips**, **151 browser tests / zero failures**, **4,636 used receipt values / zero errors**, 1,840-module build. `make check -o twin-data` reused existing generated city assets; no duplicate city export. Logs: `runs/film/v4b-make-check.log`, `v4b-film-regressions.log`, `v4b-assembly-forecast-b.log`


Standalone scene: [Rain Grove handoff for Florian](scenes/kids-rain-grove/README.md) — low canopy camera, normal child rigs, current-plan source and look/prop notes; no approved current-plan 64-sample final was completed before the handoff

## Handover to Florian — 6 December 04:35 PT

Felix: **“okay das vidoe generien mit higgsfieldi st jettz handover an florian. puahs alles dazu ins repo”** and **“ich mcahte nur noch diese szene ganz am anfang mit dem timeserien forecast measueremtens.”** Florian owns the video from here; Felix keeps the opening forecast. This supersedes this workspace's earlier trailer ownership and resolves the assembly question: this workspace is parked and starts no new render or cut. The EDL below is optional handoff material, not a new approved edit

### Reusable files

| Material | Where / use |
|---|---|
| Complete earlier drafts | Local `runs/film/seattle-60s-v{1,2-rough,3-rough,4-trailer}.mp4`, contact sheets/receipts beside them; all remain outside git |
| Next-cut edit and source checker | [feedback-edit.json](feedback-edit.json), [assemble_feedback.py](assemble_feedback.py), [test_feedback.py](test_feedback.py). Exact 60-second proposal; no new full film assembled |
| Camera/light/water recipes | [trailer_scene.py](trailer_scene.py), [real_scene.py](real_scene.py), [morning_scene.py](morning_scene.py), [rough_scene.py](rough_scene.py). These default to older retained local inputs; adapt a copy for the current export instead of overwriting old frames |
| Actual geometry cropper | [crop_city.py](crop_city.py): copies original triangles/materials/images, not substitute houses |
| Downloaded assets and licences | [assets-manifest.json](assets-manifest.json), [fetch_assets.py](fetch_assets.py), licence table below; binaries remain under local `runs/film/assets/` |
| Current shared look | [modal_render/look.py](modal_render/look.py), [terrain.py](modal_render/terrain.py) and [render/terrain/provenance guide](modal_render/README.md). Import the real city first; verify producer/input hashes before applying the helper |
| Current-plan Higgsfield start cue | [Rain Grove frame 1](modal_render/reference/rain-grove-current-plan-start.jpg), tracked 1280×720 copy from the render-farm session's native 1080p/64-sample `0f29bc5e` frame; [its provenance](modal_render/reference/provenance.json) pins the producer/model ID. Stylised figures; no new render by this workspace |
| Small tracked stills | [before](handoff/rough-cut/before.png), [after](handoff/rough-cut/after.png), [water](handoff/rough-cut/water.png), [storm](handoff/rough-cut/storm.png), [landslide](handoff/rough-cut/landslide.png), [hashes/provenance](handoff/rough-cut/manifest.json). Five unchanged native images, 2,006,848 bytes total |

**The five tracked rough-cut stills are older-plan look/camera references, not #i134 final footage.** They can help describe lighting, framing and an image-to-video look. For a geometry-faithful Higgsfield start, prefer the separately tracked current-plan Rain Grove cue above or another scene owner's verified image, retaining its receipt. No new current-plan start frame was rendered by this workspace. The v3 children are an illustrative local park, not Rain Grove; current Rain Grove/boarding/forecast clips belong to the separate scene handoffs. Higgsfield restyling is not evidence of a flood, structural or casualty simulation

### Current shared model, verified at handover

Permanent local source directory, outside all worktrees:

`/Users/felix/Code/momentum-resilient-city/runs/film/v4-scenes/prompt-reveal/shared-current-plan-0f29bc5e/`

Producer: **`0f29bc5ef65ac5963fcf021b7543e0bd56d770ba`**, includes #i134. Model ID: **`143201c2bd3d4142e02b459c3515f5e386350f65fb3e63a61281df12dad927ee`**. Plan ID: `72d209a458f6fc3ad3e1ecbe7059af397e79f5aec3129a390266af516b3844af`

| File | SHA-256 |
|---|---|
| `seattle-2080.glb` | `8e1261eb3d42555942fb2d235df414ff1e0ce705e8cf924f020e82a16947505c` |
| `seattle-today-delta.glb` | `97301b1516aac6c88888f1f889e565ec7c7dc6ef13bce6f216488a011a8f799f` |
| `seattle-ring-city.glb` | `b3ed0f857c6e20ef3f962a1178f440b50bdaa264ae16ae3b0eb4a8bc5c4a76b0` |

`model-source.json`, `seattle-plan.json` and `seattle-ring-city.json` are beside them. This handoff independently checked all three complete GLB container lengths, SHA-256 hashes and matching model/plan IDs, plus all 21 embedded city input hashes against this checkout. The tracked still manifest retains those verified identifiers. The older `55205c…face0` export remains an older-plan reference. Do not run a duplicate exporter just to obtain another copy

### Camera and look notes

Coordinates below are the Blender recipe's local metres, not longitude/latitude; shared UTM origin is `(549454.2532220489, 5272894.036786707)`. Recheck framing after importing the current export

| Recipe | Eye → target, lens | Motion / purpose |
|---|---|---|
| Transformation | `(1370,-7880,1070)` → `(2220,-6460,20)`, 43 mm | Eye ends `(1520,-7680,870)`; matched city/weighted-light reveal |
| River | `(2850,-7000,150)` → `(2200,-6450,25)`, 38 mm | Small `(10,9,-1)` drift; low valley toward receiving hillside |
| Storm | `(1785,-6545,max(ground+9,16))` → `(1840,-6430,8)`, 34 mm | Close wetland, storm shelf and rain |
| Aftermath | `(2100,-7150,700)` → `(2450,-6350,65)`, 40 mm | Higher-ground context; the old cut returns to its park cast |

These old recipes animate at eight native fps. Reclock keys in seconds for a new 24-fps shot; duplicating frames does not add motion detail. Preserve the shared model's trees/homes and use actual Rain Grove for the new children shot. Use warm, restrained sunrise/aftermath; cold, readable storm; modest fog; emissive night windows. For final water prefer the current helper's dielectric water over the older rough shader. Avoid a giant mist volume or the old spotlight-like god-ray test. Look A/B timings and final-quality hypotheses remain below

### How to resume without starting a job here

To inspect only the prepared cut, from a fresh worktree of main:

```sh
uv run python film/assemble_feedback.py
```

That command writes an EDL/preflight, not a movie. The local selection in `runs/film/feedback-cut/selection.json` now pins the verified current model/current CSV, with all 12 scene roles unselected; Florian can supply chosen scene receipts after deciding the edit. The rejected older selection and report are retained as `selection-pre-i134.json` and `preflight-pre-export-ready.json`. Do not infer scene readiness from the existence of an old preview

For a small crop of the current model, use a fresh scene-owned destination:

```sh
uv run python film/crop_city.py \
  --source /absolute/repo/runs/film/v4-scenes/prompt-reveal/shared-current-plan-0f29bc5e/seattle-2080.glb \
  --centre 2150 -6500 --radius 1700 \
  --out /absolute/repo/runs/film/florian-own-scene/current-city.glb
```

The earlier v3/v4 reproduction commands below replay their frozen inputs; they are not current-plan final commands. Their source preparation uses fixed old folders, so do not run it over the archived inputs. Reuse camera/material functions in a fresh scene, or use the scene owners' packed Blender files and READMEs. If a local Blender invocation is needed later, the established runner is `uv run --no-project --python 3.11 --with 'bpy==4.5.*' python <scene.py> <its arguments>`; inspect that scene's CLI and output path first. No local/Modal render, Higgsfield generation, purchase or full-film assembly was started for this handover

## Next cut from Felix's v3 feedback — preparation (#i4)

Historical preparation before the 04:35 PT handover above; Florian can reuse or change it. It is not an active assembly request to this workspace

The full `runs/sync/film-v3-feedback-felix.md` was read on 6 December; Felix's words are also preserved in the [tracked film plan](../docs/film-storyline-seattle.md). This integration replaces the old aerial warning and evacuation-light diagram with the independently owned cinematic forecast and visible boarding scenes; the children move into actual Rain Grove, with closer angles and one consistent city export. It does not reuse the earlier v4 as if it already met that feedback

The later **03:50 PT** order in `runs/sync/film-storyline-v4-felix.md` is retained in [feedback-edit.json](feedback-edit.json): gloomy Today/title → exact typed prompt → bright Proposed → forecast → children → storm → boarding → hazards → aftermath. That memo also says **“Nothing is assembled until Felix says so.”** A clarification was requested during preparation; the master subsequently explicitly confirmed the hold, then relayed the video handover to Florian. No direction question remains pending. **No new full film has been assembled or approved by this preparation**

| Time | Selected role / required handoff |
|---|---|
| 00–03 | Original organiser intro |
| 03–05 | Actual gloomy Today; large Seattle, Washington title |
| 05–08 | Typed `improve seattle, make no mistakes`, then Today/Proposed transition |
| 08–10 | Bright current city and landmarks |
| 10–15 | Cinematic measured-series/forecast threshold, historical replay |
| 15–21 | Actual Rain Grove: rear follow, close backpacks, darkening final angle |
| 21–24 | Storm over the same city/trees |
| 24–29 | People visibly board the elevated train |
| 29–33 | Real-model river/water scenario; exact source/return-period label |
| 33–38 | Real-model slope/forest/earth, physical-model or illustration label |
| 38–41 | Warm close aftermath, without a survival claim |
| 41–45 | Concurrent hazard-map illustration |
| 45–50 | Current CSV exposure card, no casualties number |
| 50–55 | Preserved 20-city input/exposure constellation and closing line |
| 55–60 | Original organiser outro |

[assemble_feedback.py](assemble_feedback.py) is a local, two-thread FFmpeg integration tool. It does not export a city, render someone else's Blender scene, discover-and-select previews or start a paid service. Run it **without `--render`** to write `runs/film/feedback-cut/preflight.json` and `edl.csv`. A missing handoff returns status 2 and leaves every existing film intact

The selection is a small ignored JSON file at `runs/film/feedback-cut/selection.json`. Its `model` object pins `path`, `sha256` and `producer_commit` of the immutable complete city GLB. The audit compares that producer against this checkout's model generator, exported geometry assets and Seattle plan/style/shape sources. It also checks the complete GLB header and all 21 embedded input hashes against this checkout; unrelated fly-through UI edits do not invalidate geometry. The initial prepared selection uses the shared **55205c0003dc8ffdec5566113aba9007575cd133b90b944a280f0c38820face0** export, read-only under `v4-scenes/modal-proof/current-model/`, producer `1e36865040d6e6f12db2ed87baaab4c39d6d5346`; no duplicate city export was started

For every non-brand/non-benchmark role, add a `shots.<id>` entry only after reviewing its scene-owner handoff:

```json
{
  "path": "/absolute/scene-owner/clip.mp4",
  "sha256": "<actual MP4 hash>",
  "in_frame": 0,
  "receipt": "/absolute/scene-owner/delivery-receipt.json",
  "receipt_sha256": "<actual receipt hash>",
  "city_model_sha256": "<same complete city export hash>",
  "provenance": "/absolute/scene-owner/scene-source.json",
  "provenance_sha256": "<actual scene-to-model provenance hash>",
  "quality": "preview",
  "evidence": "<short, shot-specific source / illustration boundary>"
}
```

The forecast/card roles do not need a city-model/provenance field. City provenance must actually identify the frozen export; the delivery receipt must identify the selected MP4 hash. `in_frame` is a **60-fps delivery-frame** index. The source must cover the complete selected span; padding, stretching and silent fallback to an older clip are refused. Marking `quality` as anything other than `final` produces a preview warning, not an assertion of acceptance. A producer match establishes source consistency, not an accepted look

The top-level `exposure_sha256` must match the current checkout's `results/exposure.csv`. The selected end-card receipt must also contain the matching hash under `end_card.sha256`, as the existing finale receipt does; setting only a new top-level hash cannot promote an old rendered card. Source/receipt/provenance hashes are checked and all city roles must identify the same export. This is a provenance contract with the scene owners, not an independent reconstruction of their Blender scenes

Once the hold is lifted and the handoffs are selected, run `uv run python film/assemble_feedback.py --render`. Every selected input is copied into a fresh local build folder and its hash rechecked before encoding, so a later scene-owner replacement cannot alter a long encode. Clips normalize dimensions/cadence separately, trim by exact frames, and concatenate at 1080p60. The existing validated atomic delivery helper checks the complete 60 seconds / 3,600 frames / no audio / full decode before replacing the new named output. It also writes an encoded-file contact sheet and delivery receipt. v1/v2/v3/the earlier v4 are not output targets

The initial preflight verified all 21 embedded inputs and the then-current model sources, with **12 non-brand/non-benchmark roles unselected**. During the final rebase, **#i134 / 7f1a51f7** adopted a new built-up-only plan (style SHA-256 `0287c9ea82e50ef9c5dbb66a6598958c146211b3bcfe113b2b82891c5e61adde`). The retained 55205c export/old selection correctly fail the embedded-input, producer and exposure checks. **The matching new export arrived at 04:34 PT and is verified in the handover section above**; the old selection remains an explicit rejected checkpoint until Florian selects actual matching clips/card. Available old previews have not been promoted to current-model finals. Their directories and source files remain with their owners. The existing finale's 100-year river preview must not silently become a 500-year visual; its separate CSV card is the scored 500-year zone. No forecast-to-response-agent connection or “ten years trained” caption is invented

`test_feedback.py` verifies that changing media after selection is rejected, a failed preflight starts no encoder, and real mixed portrait/landscape, 24/30-fps inputs preserve the exact 60-second 1080p60 clock. Three tests passed, including the real encode and full decode, in 46.694 seconds. An additional model-input regression verifies that an unchanged GLB is refused after its embedded plan source changes (three fast source checks passed in 0.003 seconds). This is synthetic integration validation, not a rendered Seattle cut

Integration gate: `make check -o twin-data` completed with **712 Python tests / three skips**, **147 browser tests / zero failures**, **4,484 used receipt values / zero errors**, and the 1,834-module production build. Existing generated public data was copied into this isolated checkout using local filesystem clones; this run does not claim another current-city export. The actual film source is independently pinned above. Film Ruff is clean. Logs: `runs/film/feedback-cut/make-check.log` and `runs/film/feedback-cut-test.log`

After #i134, the analytical/public tables were refreshed with `tools/build_twin_data.py`, then the same gate completed with **723 Python tests / three skips**, **150 browser tests / zero failures**, **4,636 used receipt values / zero errors**, and the 1,840-module build. Log: `runs/film/feedback-cut/make-check-i134.log`. No city export or final frame was started. The single fresh city export remains with **Codex: film scene prompt-reveal**, as the master's 04:20 PT handoff requests. The earlier rejected selection and 15-reason report are retained as historical checkpoints; the handover refresh above now pins the new model and leaves only scene selection pending

## Transformation trailer — v4 (#i131)

**Earlier rough draft:** the later [#i178 shared scene plan](../docs/film-storyline-seattle.md) governs the next version. Its separately owned clips are not assembled here; Felix requested their separate review first. This completed cut preserves the preceding Round 4 brief and does not claim acceptance of the new scene/look direction

Felix confirmed on 6 December that this workspace owns the 60-second trailer. v3 was completed and reported first, so the sunrise walk remains available independently. v4 follows the [team storyline](../docs/film-storyline-seattle.md) and uses Geoffrey's Round 4 advice as product-agent input, **not the judges' rubric or a promised Flair score**. The signature is one neighbourhood transforming; technical evidence stays in the receipt and presentation. v1/v2/v3 remain intact, and this local file is not a submission

### What was taken and left

| Geoffrey suggestion | v4 decision and reason |
|---|---|
| One unforgettable urban transformation | Adopted: a 12-second matched before/after reveal, actual city geometry, resident lights and mapped blue-green restoration |
| The 500-Metre Utopia | Adopted the nearby-move visual; left the unqualified title out. The revised solver mean is 0.570286 km, with within-district moves counted as zero inside roughly 2 km solver districts. It is not a measured household walking distance |
| Lights move, old neighbourhood turns blue-green | Adopted using actual emptied wetland cells and receiving cells. The selected allocation conserves 275.179 modelled residents across source/destination marginals; 67 light tokens carry recorded weights. The pairing, paths and timing are illustrations, not solver-exported household routes |
| Then all worst cases switch on | Adopted as five separate scored-zone outlines over Seattle's planned population lights. These are reconstructed visual boundaries, not a compound solver or five validated disaster simulations. The preceding water shot uses the toolkit RP500 map; its arrival is illustrated |
| Response agent five-second cameo; few architecture beauty shots | Adopted: two seconds of forecast/connections and three of illustrated evacuation share five seconds; the sunrise and warm ending carry the human stakes |
| Autocity one sentence; U-Net detail out | Both omitted from this minute. The live presentation can explain them; neither displaces the transformation |
| Solar-ready roofs and batteries support seven resilience microgrids | Left the detailed solar/battery explanation to the presentation; microgrid references remain in the response context. No solar yield, guaranteed islanding or normal-service claim is added |
| No everything-is-solved claim | Adopted: retained flooded buildings remain in view, zero after-residents is limited to the mapped zone, and every authored layer keeps its source boundary. Unknown liquefaction coverage and functional/physical risks remain |
| Closing line | Adopted **The Earth gets room. Seattle stays home.** over a brief higher-ground view and a return to the park cast; left the more defensive alternative out. The repeated park scene is an illustrative bookend, not documentary recovery footage |

The night warning → calm sunrise → response/evacuation → storm → water → slide → relief → other cities order remains. The transformation is a **long-term 2080 proposal reveal**, not a claim that 240,212 people relocate in one warning night. The dedicated kids shot remains illustrative and stylised. The warning remains a six-hour historical coastal-gauge example; it does not drive or validate the separate river scenario

### v4 edit / 60 seconds

| Time | Picture |
|---|---|
| 00–03 | Original organiser intro |
| 03–06 | Night alert, one short six-hour cue |
| 06–11 | Peaceful rear follow behind the two backpacked children at sunrise |
| 11–16 | Five-second response and evacuation cameo |
| 16–28 | Actual old district dissolves into the 2080 proposal; weighted light tokens leave emptied cells for nearby receiving blocks; ponds/green ground replace the old land |
| 28–31 | Storm front over the actual rebuilt wetland |
| 31–35 | Toolkit RP500 river surface on the current terrain; illustrated arrival, no physical clock |
| 35–41 | Actual bluff, authored solid-soil failure and falling trees/debris; historical ghost and current mapped residential count |
| 41–46 | Five separate mapped-zone stress cues appear over planned Seattle population lights |
| 46–50 | One second above the receiving hillside, then three seconds returning to the children; closing line |
| 50–55 | Other city shapes / reusable pipeline; current input/exposure benchmark only |
| 55–60 | Original organiser outro |

### Sources, reproduction and limits

New scripts are [trailer_data.py](trailer_data.py), [trailer_scene.py](trailer_scene.py), [run_trailer.py](run_trailer.py) and [render_v4.py](render_v4.py); [edit-v4.json](edit-v4.json) is the EDL. Crops copy the actual source triangles, attributes, materials and images. The before/after source is the worktree's freshly rebuilt `seattle-today-delta.glb` together with the shared/plan geometry in `seattle-2080.glb`; both use the same model coordinates. The wider crop covers the camera's background, avoiding the first probe's visible scene edge

`trailer_data.py` checks the exported model's shape/style hashes against the checkout before allocating lights. It selects eight genuinely emptied wetland cells and receiving capacity inside the pictured neighbourhood; the 11 illustrated allocations never exceed the selected source residents or destination net additions. Their straight-line distances are roughly 0.95–1.35 km. This is why a literal household-500-metre caption would misdescribe even this selected visual. Source/destination IDs, before/after residents, uses, token weights and distances are preserved in `runs/film/v4-scenes/hero.json`

Those former cells overlap the Duwamish industrial centre. Wetland use is a proposal; hydrology, soils/remediation, jobs, ownership and utilities remain unresolved. The picture is not evidence of approved restoration or contamination-free ground

The film's current plan is the revised `compact_sponge` adopted by **#i176 / bb112a98**, plan raster SHA-256 **02eb1d6a3f535ab63df9990ac11c7b766ef0cc28b442091c1364fab7b4644e57**. It relocates 240,212 modelled residents, clears residential population from the five scored mapped zones and protects mapped grassland from new construction. This is different from proving built-up-only receiving ground. The first assembled v4 preceded this change; the delivered v4 rebuilds its transformation, water, storm, stress cue and aftermath against the revised city. The assembler refuses changed shape/style/plan hashes

The water shot decodes the final RP500 height field from the regenerated `seattle-hazards.json/.bin`, copying its native vertices, triangles and ground-relative offsets. It ramps from dry to that map over four seconds: **arrival illustrated, no hydrograph or physical clock**. At the end the decoded source heights are preserved. The planned hydraulic NPZ from #i139 still referenced the earlier plan when this pass was refreshed, so it is not presented as a current-plan simulation. The framing shows low flooded ground and the higher receiving hillside; retained buildings still flood. No old physical-model after-count is imported

The stress cue uses the five boundaries and population cells in the actual exported `seattle-plan.json`, including its warning: **reconstructed from cell shares, approximate visual boundaries**. Its lights encode planned population cells, not individual households, successful evacuation or normal power service. The current five mapped residential rows are zero, but about 11,264 residents lie on unmodelled liquefaction coverage, citywide shaking remains and buildings/functions remain exposed. The film says **not zero risk**. Landslide motion remains an illustration. Its retained v3 footage has unchanged elevations across all 600 sampled nodes in the local 500 m review window, and the pictured cells remain empty; the caption uses the revised mapped count of **149,575 → 0**

```bash
# Keep the v3 frame sources and the licensed assets below
make twin-data
uv run python film/crop_city.py \
  --source /absolute/worktree/twin/public/data/seattle/seattle-2080.glb \
  --centre 2150 -6500 --radius 1700 --out /absolute/repo/runs/film/v4-scenes/after-wide.glb
uv run python film/crop_city.py \
  --source /absolute/worktree/twin/public/data/seattle/seattle-today-delta.glb \
  --centre 2150 -6500 --radius 1700 --out /absolute/repo/runs/film/v4-scenes/before-wide.glb
uv run python film/trailer_data.py
uv run python film/run_trailer.py --probe
uv run python film/run_trailer.py
uv run python film/render_v4.py
```

The new geometry renders at **640 × 360 / four Cycles samples / denoising / eight native fps / four CPU threads**, then uses demoreel's 1080p60 delivery. The serial runner is the default; during this local pass the long transformation and shorter context jobs briefly overlap, each capped at four threads. The new geometry study is 224 frames / 28 seconds; the final edit uses 200 of those frames / 25 seconds and retains the longer hillside study separately. It stages 376 native input positions, including the repeated park bookend. All seven downloaded asset entries and licences are unchanged from v3 below. No new downloaded asset, sound, cloud render, account or expenditure is needed

Named outputs are `runs/film/seattle-60s-v4-trailer.mp4`, `seattle-60s-v4-trailer-contact.jpg`, `seattle-60s-v4-trailer-receipt.json` and `seattle-60s-v4-trailer-edl.csv`. Source frame maps preserve every resampling decision: the slide's 64 frames become 48 over six seconds, for a quicker illustrative failure; no extra physical time resolution is invented. The forecast plot is retained locally by the assembler so worktree cleanup cannot leave its receipt pointing to a vanished source

Each assembly creates a fresh `v4-edit-<timestamp>/` staging folder. The eight hillside bookend frames are normalized to the park's native 960 × 540 before joining its 24 frames; mixed image dimensions otherwise reset FFmpeg's filter timeline. This adds no picture detail. The shared v2/v3/v4 delivery helper now checks duration, streams and full decode **before** atomically replacing the named MP4. `film/test_delivery.py` uses a real 59-second candidate to check that an invalid clock leaves the previous delivery unchanged

Delivered v4: **60.000 seconds / 3,600 frames / 1920 × 1080 / 60 fps / zero audio streams / zero full-decode errors**, 33,384,258 bytes, SHA-256 **0a0a59269f93b55e9c61b714f7e5d27ae70549bcaeb5c52d7f44d57e106a2b64**. The final contact sheet was inspected after the timing fix. v1/v2/v3 hashes still match their receipts. The revised-plan `make check` completed with 670 Python tests (three skips), 138 browser tests and 4,418 receipt values checked with zero errors; after rebasing, targeted tools/browser checks completed with 552 / 146 tests, three Python skips and zero failures. The delivery regression adds one real-media test with no skips; film lint is clean

Remaining picture weaknesses: eight-fps native motion, soft low-sample geometry, visibly stylised children, an illustrative slide rather than physical runout, and a diagrammatic five-zone cue. The wide transformation needs sharper receiving buildings and a more legible restored-ground reveal in the final. The water scene preserves the mapped surface but does not demonstrate that all homes remain dry

Final shipping gate: `make check -o twin-data` reused the already generated, plan-matched city rather than starting another export. It completed with **712 Python tests / three skips**, **147 browser tests / zero failures**, **4,418 used receipt values / zero errors**, and the 1,834-module production build. The earlier ordinary `make check` above includes the city export; the shipping run does not claim to regenerate the latest model. Logs are `runs/film/v4-shipping-check.log` and `make-check-v4-current-plan.log`; film Ruff and the one-test delivery regression also completed

### v4 cost and final-quality plan

Current revised-model render timings at 640 × 360 / four samples / four CPU threads, under concurrent work:

| Shot | Rendered / used frames | Median seconds/frame | Used-frame render sum |
|---|---:|---:|---:|
| Transformation | 96 / 96 | 6.827 | 681.115 s |
| RP500 river map | 32 / 32 | 6.037 | 215.285 s |
| Storm | 24 / 24 | 6.005 | 135.882 s |
| Five mapped zones | 40 / 40 | 2.249 | 96.686 s |
| Higher-ground bookend | 32 / 8 | 5.562 | 44.027 s |

The 200 new frames retained in the cut sum to **1,172.995 seconds / 19.5 minutes**; all 224 frames rendered for this study sum to **1,311.750 seconds / 21.9 minutes**. This excludes scene setup, probes, earlier-plan drafts, normalization and assembly. The transformation averages 3.888 s/frame before the dissolve, 9.337 s during it and 6.612 s after; transparency and the rebuilt geometry are substantial costs. These are local timings under other work, not a controlled renderer benchmark

For a final before the hand-in, first lock the **plan, model export and cameras**. This cut's frozen city export was generated at core base **ea8c250d**, matching #i176's plan; later cosmetic/parcelling changes are a separate final refresh. The retained crops, terrain, map binary/source JSON, cell allocation and images under `runs/film/v4-scenes/` are sufficient for the same-shot render after the temporary worktree is removed

Prioritise the twelve-second transformation, family and water. A cheap option to pilot is a locked transformation camera: two sharper opaque before/after stills, a post dissolve and a separately animated light layer, instead of shading both transparent cities for every frame. That changes the camera treatment and must be judged visually; a saving is **hypothesis — not yet verified**. Keep the five-zone cue graphic, the original brand assets and the reviewed night/cameo footage

If retaining full 3D motion, start with **720p / eight samples / denoising / twelve native fps**, one four-thread job at a time. Linear pixel/sample/frame extrapolation gives roughly **four hours for the retained new 25 seconds alone**; 16 samples approaches eight hours. A blanket **1080p / 16 samples / 24 native fps** extrapolates to about **35 hours** for those new shots, so it is not a Mac deadline promise. These are hypotheses, not measured final-quality runs: test six representative frames, including the expensive mid-dissolve and water, before committing. The earlier v2/v3 budgets below apply to their lighter scenes

The current scene/EDL clocks are eight fps. A higher native cadence requires keeping shot durations and walk timing fixed in seconds, rescaling camera/light/material keys and rebaking character grounding, then updating the EDL input cadence; duplicating delivered frames is not that change. The independent low-resolution park clip remains available for comparing the final gait

GPU later: the actual crop/terrain/water jobs and the park scene can be packaged as immutable frame chunks with the existing local assets/manifest. Pilot memory, foliage transparency, mid-dissolve and source compatibility first. Timing for these scenes on a GPU is unmeasured; the old L40S example below is a different workload. No GPU, account, cloud job or money was used by this task

## Three real-scene replacements — v3 (#i131)

Felix's three marked frames requested the actual city for the park, a peaceful eye-level sunrise walk behind two backpacked children, and an actual terrain/slope landslide with earth beneath it. This revision preserves v1/v2 and the night-first 60-second edit; it changes those three scenes and the associated storm/aftermath wetland views. The film remains silent and local

| Scene / edit time | Replacement and evidence | Fidelity boundary |
|---|---|---|
| Morning / 08–13 | Dedicated local sunrise park, rear following camera, two downloaded Kenney Mini Characters rigs with original backpacks and native walk cycles; downloaded pine/ground/HDRI assets | Closest freely usable rigs found in this search are visibly stylised figures scaled to child height, not photoreal child scans. The park is an illustrative local scene, not a Seattle survey or measured school route |
| Storm / 23–29, water / 32–36, aftermath / 44–50 | The actual rebuilt Seattle pond-chain wetland, cell r206c157 at (1812.398, −6474.187), surrounded by the exported buildings, paths, palette and planting | #i111's actual 61 depth fields are sampled on the original terrain, ending on the toolkit's 100-year river map. Arrival time is assumed. This is not a new hydraulic storage experiment, structural safety test or proof that all Seattle floodwater stays in parks |
| Landslide / 36–44 | Actual West Seattle bluff around emptied landslide cell r206c103 at (−1837.549, −6505.075); sampled elevation surface, downloaded scanned soil/forest-floor textures, real model tree positions with detailed pine instances and actual removed-house outlines | An authored 1.7 m surface failure moves over an 18 m solid earth volume; depth and motion are illustrative, not measured geology or a slide solver. The selected surrounding nine plan cells have zero after-residents; the citywide caption remains **149,575 → 6,052 / almost nobody** |

`crop_city.py` copies the actual original intersecting triangles and every retained vertex attribute/material/image into small local GLBs. It does not rebuild homes as stand-ins. The source export is SHA-256 **6dbf8058c5f7560d1b65719b9f6b21852de5b0ee6f39adbec03aaa39b8054405**, from the rebuilt city on main. Crops and per-crop manifests live in `runs/film/v3-scenes/`: wetland 204,675 triangles / 16,646,688 bytes; slope 74,719 triangles / 11,177,476 bytes. Existing canopy cards in the close slope patch are replaced by downloaded pine instances at existing/planned model tree locations. Species and visual tree sizing remain illustrative

The slide uses the project's Copernicus surface model, whose grid spacing here is approximately 16.9 × 25 m; interpolating it for close rendering adds no surveyed terrain detail. A continuous sampled solid soil mass remains underneath the moving surface, rather than an empty green shell. Surrounding original model geometry is kept; the failure patch's top and earth section use the same sampled elevations. Its house ghosts use toolkit footprints/heights removed by the plan in that location, not the earlier v2's house sample from another slope

### Downloaded assets and licences

All binaries are outside git under **`runs/film/assets/`**. [assets-manifest.json](assets-manifest.json) records every asset, original source/author, licence link, file URL, bytes and SHA-256; local downloaded archives retain their licence text. [fetch_assets.py](fetch_assets.py) downloads and verifies those public files without accounts or payment. No generated likeness of a real person is used

| Asset | Creator/source | Licence | Use |
|---|---|---|---|
| Mini Characters | [Kenney](https://kenney.nl/assets/mini-characters) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | Two backpacked explorer variants and their original walk animations; scaled/staged as children, faces away |
| Survival Kit | [Kenney](https://kenney.nl/assets/survival-kit) | CC0 1.0 | Downloaded grass mesh in the local sunrise park |
| Animated Characters Protagonists | [Kenney](https://kenney.nl/assets/animated-characters-protagonists) | CC0 1.0 | Inspected, not used in the final replacement |
| Bryanston Park Sunrise | [Dario Barresi / Poly Haven](https://polyhaven.com/a/bryanston_park_sunrise) | [CC0 / Poly Haven licence](https://polyhaven.com/license) | 1K HDR environment for sunrise and warm wetland aftermath |
| Pine Tree 01 | [Rico Cilliers / Rob Tuytel / Poly Haven](https://polyhaven.com/a/pine_tree_01) | CC0 | Ready-made `pine_tree_01_a_LOD2` mesh plus its downloaded textures; instanced, not hand-modelled trees |
| Forest Floor | [Poly Haven](https://polyhaven.com/a/forest_floor) | CC0 | 1K diffuse, OpenGL normal and roughness maps; sunrise ground and slope cover |
| Brown Mud 03 | [Poly Haven](https://polyhaven.com/a/brown_mud_03) | CC0 | 1K diffuse, OpenGL normal and roughness maps; wet path and exposed earth |

No purpose-built realistic child rig with a walk cycle was found during the bounded asset search. The implemented closest option is the downloaded stylised Mini Characters, with native backpacks/walks and the camera kept behind them. This limitation should be judged from the contact sheet rather than described as photoreal children

### Reproduce the replacement shots

Requirements are the same local `uv`, `bpy==4.5.*` (tested 4.5.17), ffmpeg and installed demoreel as v2. The current whole-city export and prepared arrays must exist under primary `twin/public/data/seattle/` and `runs/model3d/seattle-2080/input/`; `make twin-data` generates them on another checkout. Keep the retained v2 frames and recovered wave source for the unchanged beats

```bash
uv run python film/fetch_assets.py
uv run python film/crop_city.py --centre 1812.398 -6474.187 --radius 950 \
  --out /absolute/path/to/repo/runs/film/v3-scenes/wetland.glb
uv run python film/crop_city.py --centre -1503.688 -6003.133 --radius 700 \
  --out /absolute/path/to/repo/runs/film/v3-scenes/slope.glb
uv run python film/run_real_shots.py
uv run --no-project --python 3.11 --with 'bpy==4.5.*' python film/morning_scene.py \
  --out /absolute/path/to/repo/runs/film/v3-morning-grounded/morning
uv run python film/render_v3.py
```

The serial real-city runner uses one four-thread CPU process; the morning job can be run separately. Render settings are **960 × 540 / 8 Cycles samples / denoising / 8 native fps**, scaled to demoreel's **1080p / 60 fps** delivery. The EDL remains exactly 60 seconds, with original 3-second intro and 5-second outro. Rendering more delivery frames does not add more native motion detail

`render_v3.py` stages named input links under `runs/film/v3-edit-inputs/`, reuses the unchanged v2 night/response/evacuation frames, embeds the asset/crop/input hashes in the receipt and verifies the original v2 MP4 hash is unchanged. The fetch manifest and tiny scripts are tracked; assets, GLBs, frames and MP4s stay ignored. Final named deliverables are `runs/film/seattle-60s-v3-rough.mp4`, `seattle-60s-v3-rough-contact.jpg`, the receipt and EDL CSV

### Review fixes and final-quality plan for v3

The assembled-cut review exposed a real animation bug: the viewport's per-frame grounding correction was overwritten by the character root's existing location animation when Cycles evaluated the frame. A controlled frame-20 before/after render reproduced that reset; baking all 40 root-height keys makes the correction survive render. The script checks evaluated sole contact after each rendered frame against the path at z = 0.025 m. It preserves the downloaded walk and adds no new poses. The figures remain visibly stylised, and single-foot swing phases can still read lightly against the low sun

The slope review removed the first rectangular replacement surface and kept the surrounding native ground. A second review matched the replacement's height sampling to the actual exported ground triangles; bilinear interpolation of the source grid can depart from those triangular faces on a steep slope. The exact original surface stays visible until the authored failure starts, avoiding a premature seam. Its copied colour layer retains the original active/render attribute selection. The house ghost now shrinks around its own footprint centre, rather than around the world origin. The earth remains a closed solid, checked for zero boundary edges. The coarse source surface, distant canopy cards, low-sample shadows, authored fracture chunks and 8 fps motion still limit realism

The v2 budget below belongs to the earlier lightweight scene. The downloaded trees, textured materials and real city crops cost more. The new 29 seconds comprise 232 native frames at 8 fps; the unchanged beats are reused. Per-frame timing manifests sit beside the frame sequences. Treat any resolution/sample extrapolation as **hypothesis — not yet verified**; a representative six-frame pilot at the proposed settings would falsify it

Retained v3 frame timings at 960 × 540 / eight samples / four CPU threads, measured under other sessions' load:

| Shot | Frames | Median seconds/frame | Sum of frame render times |
|---|---:|---:|---:|
| Sunrise walk | 40 | 14.175 | 593.444 s |
| Actual wetland storm | 48 | 8.938 | 447.130 s |
| Actual wetland filling | 32 | 7.662 | 252.003 s |
| Actual bluff failure | 64 | 7.518 | 475.972 s |
| Actual wetland aftermath | 48 | 4.763 | 231.944 s |

These sum to **2,000.494 seconds / 33.3 minutes** for the retained frames, excluding asset loading, discarded probes/rerenders and assembly. The sunrise and slope review renders briefly ran together, each capped at four threads; the reproduction runner is serial. `runs/film/v3-render-costs.json` aggregates the individual manifests

For the deadline, prioritise sunrise, water edge and slope: **720p / 8–16 samples / denoising / 12 native fps**, one four-thread job at a time, then upscale in the edit. Reuse the reviewed aerial/wave/brand footage. At the same contention and linear pixel/sample scaling, the new 29 seconds would take roughly **1.5–3.0 hours**, before scene setup and assembly. A full **1080p / 16 samples / 24 native fps** version of these heavier scenes projects to roughly **13–14 hours**, so it should not be promised on this Mac before the hand-in. These are planning estimates, not measured full-quality runs; time the pilot before reserving the machine

Use the existing isolated frame-job pattern for a later authorised GPU: pilot sunrise foliage/transparency and the slope's dust first, then divide immutable frames into small chunks. Bundle the downloaded texture manifest and actual crop/source hashes. GPU timing for these new scenes is unmeasured; the historical L40S timing below is a different workload. This task launched no cloud render and spent no money or credits

### v3 delivery checks

The final reviewed MP4 is **31,000,203 bytes / 60 seconds / 3,600 frames / 1920 × 1080 / 60 fps**, with **zero audio streams and zero full-decode errors**. Its contact sheet comes from that final MP4. All **352 native input PNGs** exist; the new scenes account for 232 of them. v1's original hash and v2's **244a403df2928302d325634bc940cd5ce3d2bcc996293593f9fafc0e1f7b6f03** remain unchanged

All **80** actual post-render sole checks are within 0.00001 m of the path. The final earth-volume check reports **2,896 manifold edges / zero boundary edges**. The asset fetcher verified all seven manifest entries and their checksums. Inspected the assembled contact sheet, sunrise walk contact, source-marked frames, intact slope, failure and historical ghost; fixed the root-height reset, local ghost pivot, native-ground seam and copied colour-attribute selection before the final assembly

`make check` completed twice. The integrated run on core base **62d6afbe** ran **559 Python tests** (3 skipped), **116 browser tests / zero failures**, and **3,576 used receipt values / zero errors**. Subsequent upstream waterfront, carbon and rail additions were rechecked after rebase with **433 tools tests** (3 skipped), **124 browser tests / zero failures**, lint and **3,576 receipt values / zero errors**. Logs: `runs/film/make-check-v3{,-integrated}.log` and `v3-final-rebased-{checks,browser-tests,receipts}.log`. Dedicated `uvx ruff check film`, actual frame assertions, grounding/volume checks, EDL clock assertions and full MP4 decode cover the film path outside the main gate

## Night-warning rough cut v2 (#i130)

Felix resumed film work at 00:25 PT on 6 December. The team's current [Seattle storyline and shot list](../docs/film-storyline-seattle.md) opens with the night alarm, following the full late memo and his typed instruction. v1 below is preserved. v2 is a silent local look/flow study, not a hand-in-ready recording of the interactive twin

Deliverables under the primary checkout's ignored `runs/film/`:

- `seattle-60s-v2-rough.mp4`, exactly 60 seconds including demoreel's original 3-second intro and 5-second outro
- `seattle-60s-v2-rough-contact.jpg`, midpoint of every beat from the actual final MP4
- `seattle-60s-v2-rough-receipt.json` and `seattle-60s-v2-rough-edl.csv`, source fingerprints, probes, evidence checks and edit timings
- `look/*-before.png`, `look/*-after.png`, `look/look-contact.jpg` and `look/measurements.json`, isolated look comparisons and local timings

The cut uses three low-resolution city shots from the shared local `runs/seattle-2080/Seattle-2080.blend` export, cached crops of the existing morning and #i111 wave clips, and lightweight new storm, rain-court, slope and aftermath studies. The local city export is a source snapshot, not proof of a completed final #i114 film export. The morning/wave footage carries earlier architecture; final shots need a consistent regenerated city model

New geometry renders at **640 × 360, 4 Cycles samples, CPU, four threads, 8 fps**, then is scaled to demoreel's **1920 × 1080 / 60 fps**. Repeated frames do not create extra temporal detail. The procedural slope uses deterministic keyframes, flying fragments and falling trees; it has no geotechnical simulation. The rain court is a schematic illustration, not a surveyed Seattle basin. The source city is read only; the scripted rain, particles, routes and phone glyphs are invented visual explanations

### Reproduce v2

From the repo or this task's worktree, with the shared city export and local recovered source clips present:

```bash
# One Blender process at a time; no server, cloud jobs, music or paid services
uv run python film/run_rough.py
uv run python film/look_post.py
uv run python film/city_cards.py
uv run python film/render_v2.py
```

`run_rough.py` invokes the cached `bpy==4.5.*` environment using Python 3.11 (tested 4.5.17 LTS). Root project Python remains 3.12. It logs each shot under `runs/film/v2-<shot>.log`. Select a shot with `--shots landslide`; select another output folder with `--frames /absolute/path`. Individual stills and higher-quality probes use:

```bash
uv run --no-project --python 3.11 --with 'bpy==4.5.*' python film/rough_scene.py \
  --shot park --frame 32 --width 1920 --samples 16 --out /absolute/path/to/runs/film/cost-probe
```

`render_v2.py --frames /absolute/path` selects a frame version; `--edit`, `--source`, `--out` and `--demoreel` override other paths. `edit-v2.json` is the tracked EDL. New build directories keep earlier assemblies separate; only this version's named deliverables are replaced. The original `edit.json` / `render.py` and v1 output stay untouched

The older `.claude/worktrees/seattle-3d-model/` source was available for the first assembly, then became unavailable during the review pass. Final v2 therefore uses **owned recovered source clips**, not that worktree: `runs/film/v2-source-clips/recovered/{morning,wave}.mp4`. Clean picture areas were cropped from this task's first prepared clips, excluding all baked titles/evidence strips, then rescaled. Morning is a tighter 1424 × 800 crop; wave a 1776 × 998 crop. These are an extra encode/crop, not the original full-frame masters. `recovered/provenance.json` and `v2-first-pass-receipt.json` retain the original source hashes, probes and first-build provenance. Do not delete this small recovered source directory when clearing build intermediates. The final receipt embeds its provenance

The four historical house outlines now come from tracked `film/ghost-footprints.json`, with original toolkit source files, prepared-array hash, exact XY/height values, cell and array indices. They no longer depend on the removed worktree. The source array still present in primary `runs/model3d/seattle-2080/input/` reproduced the same selected footprints/heights; a fresh slope still validated the independent JSON path

The phone insert is a designed warning mock-up containing the actual upper panel of `hazard_ml/extreme_water/results/review/plots/historical-2022-24-minor-1672070400-h6.png`. It is labelled NOAA / historical replay, not presented as an app screenshot or a deployed alert. City response connections land on real sited shelters/stops/grid references in the local plan export; their arcs and moving lights are illustrative, not solved pedestrian routes or measured transit capacity

### v2 timing and evidence

| Time | Picture | Guardrail |
|---|---|---|
| 00–03 | Fixed intro | Original demoreel asset |
| 03–08 | Night warning lights | Six-hour retrospective example, no day-ahead claim |
| 08–13 | Warm morning | Before the same illustrated event; old architecture |
| 13–18 | Connected response and phone forecast | Real siting points / historical chart, illustrative connections |
| 18–23 | Lights moving to shelter/transit | Illustrative evacuation, no travel-time claim |
| 23–29 | Clouds, rain and wind over the district | Procedural weather |
| 29–32 | Existing river wave | Toolkit 1-in-100-year final extent, timing assumed |
| 32–36 | Basin filling beside higher homes | Schematic mechanism, not a hydraulic safety test |
| 36–44 | Slope fractures, ghosts, falling trees and debris | Landslide illustration throughout; 149,575 → 6,052, **almost nobody** |
| 44–50 | Warm wet rain court | Sustainable design mechanism and visual relief |
| 50–55 | Benchmark city constellation | Current 20-city common input/exposure roster; full agent comparison not run |
| 55–60 | Fixed outro | Original demoreel asset |

The authored last five seconds are 50–55; the fixed outro owns 55–60. The film transitions into the live presentation after it. The NOAA coastal gauge forecast does not drive the separate Duwamish river-wave illustration. In the presentation, use the six-hour 8/9 LightGBM result together with its 19 false-positive target pairs and 45 warning-hours; at 24 hours both model medians advance-warn 0/9. Source and missing-benchmark boundaries are in the storyline

### Look study and final-render plan

Every pair is under `runs/film/look/<effect>-before.png` and `<effect>-after.png`; the labelled montage is `look/look-contact.jpg`, and exact timings are in `look/measurements.json`. The table reports seconds per still at 640 × 360 / four samples / four CPU threads, including per-frame setup. Tiny differences are noise; this is one local look study under concurrent work, not a controlled renderer benchmark

| Effect / pair prefix | Before / after seconds | Visual decision for the final |
|---|---:|---|
| Procedural sky / `sky` | 0.612 / 0.522 | Use: more directional light and act contrast, no external HDRI needed |
| Moving cloud volume / `clouds` | 0.467 / 0.656 | Use sparingly: low cloud front finally enters the picture; avoid filling the entire city volume |
| Local fog / `fog` | 0.520 / 0.662 | Use lightly: helps depth, but this strength hides too much of the slope |
| God rays / `godrays` | 0.451 / 0.615 | Skip this implementation: the blue pool reads as a spotlight rather than sunlight |
| Wet surfaces and puddles / `wet` | 0.457 / 0.458 | Keep roughness contrast; puddles need a closer shot before they earn screen time |
| Ripples and shoreline foam / `water` | 0.456 / 0.463 | Use: reflections make the water legible; edge foam replaces the first pass's confetti-like distribution |
| Emissive windows / `windows` | 0.448 / 0.521 | Use at night, with less uniform intensity than the study's full strips |
| Depth of field / `dof` | 0.462 / 0.514 | Skip for wide shots: negligible visible benefit here; reserve for a final close-up |
| Motion blur / `motion` | 0.454 / 0.499 | Skip for slow aerials; test only falling debris/train at final frame rate |
| Film grain / `grain` | 0.00080 / 0.00081 | Postprocessing only, 100-frame mean: keep very subtle; it cannot hide low-sample animation flicker |
| Warm morning/aftermath grade / `grade-warm` | 0.00080 / 0.00173 | Postprocessing only: use a small warm shift, preserve pale facades |
| Cold storm grade / `grade-cold` | 0.00080 / 0.00176 | Postprocessing only: use restrained desaturation/blue, keep terrain readable |

Postprocessing rows are steady filter cost per frame measured separately with ffmpeg over 100 frames, **not** full Blender render cost or the single-still subprocess startup time. Procedural sky, fog and rays were tested separately. Cloud/rain/tree motion and the changing water shader are present in the animation; the still pairs only show a sampled instant. The preserved v2 POC uses no downloaded texture/HDRI or new third-party asset licence; v3's downloads are listed above

### Final-quality render budget on this Mac

Two actual **1920 × 1080 / 16 samples / denoised Cycles CPU / four-thread** still probes measured **20.14 s** for the storm park and **41.59 s** for the full city night. They live in `runs/film/v2-cost/{park,night}/`, including PNGs and timing manifests. The city probe peaked around **12.15 GB** in Blender's log. This Mac reports 48 GiB RAM and 15 logical CPUs; keep one city render running at a time while the other sessions work

Use **24 native fps**, then demoreel's 60 fps delivery conversion, with persistent scene data and short per-shot frame sequences. This keeps the high-quality source clips' native cadence; it does not turn 24 samples of motion into 60. Start at 1080p / 16 samples, denoise, 3 bounces, 1 diffuse / 2 glossy, small/local mist volumes. Raise to 32 samples only on frames where a pilot shows visible noise or unstable reflections. Lock the final camera, geometry and palette before rerendering

| Shot group | Native frames at 24 fps | Four-thread Mac planning time | Final work |
|---|---:|---:|---|
| Night warning, 5 s | 120 | ~1.4 h | Latest city export, varied window emission, smaller phone glyphs |
| Response and evacuation, 10 s | 240 | ~2.8 h | Current model and real twin insert; keep daytime continuity; actual rail/path geometry if available |
| Storm and park, 10 s | 240 | ~1.3 h | Replace schematic district with real basin/occupied-ground framing; low clouds, rain and wetness |
| Landslide, 8 s | 192 | ~1.1 h, proxy from park | Irregular fracture, real historical footprints, authored debris; keep illustration label and residual count |
| Aftermath, 6 s | 144 | ~0.8 h, proxy from park | Same real district, warm lighting and controlled reflections |
| Existing morning/wave, map card and brand, 21 s | Reuse / compose | Minutes for edit | Morning/wave require model consistency review; brand stays original |

The ~**7.4 h** sum applies the measured first-frame costs to every new frame, with the park used as an unverified proxy for slope/aftermath. Budget **6–10 h** on the Mac at these settings, plus **unmeasured geometry/export/interaction-recording time**. This is an estimate, not a measured whole-film final render. Persistent caches may lower it; new geometry, fog and contention may raise it. A blanket move to 32 samples could consume the deadline. First improve framing/model consistency and spend quality on the warning, park edge and slope

GPU later: these stateless frame jobs can use the existing `tools/model3d/modal_app.py` chunking pattern on an already-authorised GPU, after a representative pilot of the final scene. A saved **older** 1080p / 128-sample river-wave run measured median **13.285 s/frame** across 144 frames on L40S, with 6 containers / 494.2 s wall time (`story-v1/timings.json` in the source directory). That is a historical reference for a different scene, **not** a forecast or a price for this city/slope. The procedural district and slide can be bundled as small scenes; the city needs its larger geometry/textures. No GPU was rented, no cloud render was launched and no money or credits were spent by this task

### Visual review and remaining limits

Reviewed original night/storm/slope frames, the first assembled contact sheet and the A/B montage. The first slope's regular squares became irregular continuous ground before it breaks; a later pass replaced generic ghosts with actual toolkit footprint outlines from plan cell **r201c108**, where **35.329 → 0** residents is a source value. Footprint horizontal layout and heights are sourced, but their vertical placement and the failure terrain/motion are authored. The citywide landslide comparison remains **149,575 → 6,052**, never zero

The full-cut review found missing arrow glyphs, night returning after the morning, too many thick response connections, clouds above the frame and foam scattered like confetti. The second pass uses ASCII captions, daylight response/evacuation, fewer thinner connections drawn to real sites, a lower cloud front and foam along the basin edge. Phone and proof captions stay within safe margins; picture occupies the full frame except the small evidence strip

Still weak for a final: schematic park/slope against detailed legacy aerials, 8 fps motion, low-sample flicker, older morning/wave architecture, and an evacuation diagram rather than an observed completed evacuation. No casualties, structural survival, physical slope prediction or operational warning success is established by this film. #i114 landed while this POC was running; rebuild a consistent **final** film export after the model/landmark owners finish, rather than treating the local 23:26 source snapshot as that final export

Final local review: the assembled MP4 is **31,336,926 bytes**, **60 seconds / 3,600 frames / 1920 × 1080 / 60 fps**, **zero audio streams**, and **zero full-decode errors**. The contact sheet was extracted from that MP4 and inspected again after the recovery/review pass. v1's SHA-256 still equals its original receipt. The independent-JSON ghost still compares with the prior array-backed still at **SSIM 1.000000** in all three channels

Validation: `make check` completed twice; the integrated run on the new city code ran **550 Python tests** (3 skips), **99 browser tests / 0 failures**, checked **3,576 used receipt values / 0 errors**, and built 1,810 Vite modules. Logs: `runs/film/make-check-v2{,-integrated}.log`. Subsequent upstream additions were documentation/comparison images only. Dedicated `uvx ruff check film`, final MP4 assertions/full decode, 336 final frame-presence checks, exact EDL clock checks, ghost-source replay and final contact/A-B review cover the film path outside the repo's gate. No server or paid job was started

---

## Preserved v1 fallback

This is the **fallback**, commissioned while Florian's final cut is unconfirmed. It leaves `pangeai-video/`, `docs/film-storyboard.md`, the film session's worktree and the 3D sources untouched. It is a complete local one-minute edit, with the requested team and organisation placeholders. It has not been submitted, uploaded or published

The film follows Felix's three acts: an ordinary sunny morning, the storm and rising water, then a proposed city that makes room for the Earth. The captions say **almost nobody** on the hazardous slopes, and display the remaining residents. They describe a design and its mapped exposure; they do not claim a structural safety test or a zero-casualty outcome

## Watch and reproduce

Deliverables are local, under the primary checkout's ignored `runs/film/` directory:

- `seattle-60s-v1.mp4`
- `seattle-60s-v1-contact.jpg` — one midpoint from every beat, in reading order
- `seattle-60s-v1-receipt.json` — source hashes, actual source probes, timeline, displayed values, output probe/hash and checks

From the repository or its worktree:

```bash
uv run python film/render.py
```

Requirements: `ffmpeg`/`ffprobe` with `libx264`, `drawtext` and `blend`, macOS Helvetica, and PangeAI demoreel 0.5.0. No Python packages beyond the standard library are imported. The default source directory is the existing read-only film worktree:

```text
/Users/felix/Code/momentum-resilient-city/.claude/worktrees/seattle-3d-model/runs/model3d/seattle/modal/
```

Paths can be supplied explicitly on another checkout:

```bash
uv run python film/render.py \
  --source-root /path/to/modal \
  --demoreel-root /path/to/demoreel/skills/demoreel \
  --out-dir /path/to/runs/film
```

`edit.json` is the edit decision list, including exact beat lengths, source paths, captions and name placeholders. Every run creates a fresh timestamped build folder; it overwrites only the named deliverables in the chosen output directory. Source clips stay local and are not copied into git. Preserve or archive those clips to reproduce the edit on a different machine

The renderer cuts and captions with ffmpeg, then invokes the **actual installed demoreel `hv.py build --no-music`** on the prepared full-frame beats. This preserves demoreel's original 3-second intro and 5-second outro; the brand assets are not edited or redistributed separately. Its full-frame path needs no HyperFrames/browser download. Demoreel's asset licence permits the unmodified brand clips only inside films made with that tool; its installed `LICENSE` is the authority

Output is 1920 × 1080, H.264/yuv420p, 60 fps, exactly 60 seconds / 3,600 frames, without audio. The source renders are 24 fps; conversion duplicates frames and does not invent extra motion. The builder normalizes and re-encodes the segments rather than stream-copying mixed encodes. Verification includes an independent full-file decode and a contact sheet extracted from the final MP4

Demoreel 0.5.0's `beat_dur` subtracts 0.05 seconds from a source clip's available duration. Each prepared content clip therefore includes three cloned guard frames beyond its requested duration; demoreel cuts them away. The original intro/outro are untouched. Without this guard, the rebuilt four-second team clip measured 3.95 seconds and the duration assertion correctly rejected the cut

## Edit decision list

| Time | Picture | Caption purpose |
|---|---|---|
| 00–03 | Original demoreel intro | PangeAI identity |
| 03–08 | `story-v1/downtown_golden.mp4` | Seattle and the population |
| 08–13 | `story-v1/story_morning.mp4` | The ordinary morning worth protecting |
| 13–18 | `story-v2/plan_east.mp4` | Homes before moves; completed 2080 proposal |
| 18–23 | Matched `story_turn-morning` → `story_turn` | Daylight becomes storm over the Duwamish |
| 23–29 | `story-v1/story_wave.mp4` | Water arrives; parks/wetlands and remaining industry |
| 29–34 | Matched `before/story_slopes` → `story_slopes` | Houses become forest; remaining landslide-zone residents |
| 34–39 | `film-v1/film_plan.mp4`, first five seconds | Whole-population design |
| 39–46 | Result card | Scored mapped-zone comparisons |
| 46–51 | `story-v1/downtown_golden.mp4` | Return to the opening skyline: the city designed to hold |
| 51–55 | Team card | Explicit team and organisation placeholders |
| 55–60 | Original demoreel outro | Created with PangeAI |

## Evidence and wording

All population captions are generated from `results/exposure.csv`, for Seattle's `compact_sponge` plan; baseline receipt `91365d9e4bb2bf67`. The source's decimal counts are rounded to whole residents for the film, not treated as surveyed household counts

| Caption | Source row / fields | Display |
|---|---|---|
| City population | `quake_pga.residents_today` | 709,946 |
| Landslide zone | `landslide.residents_today` / `residents_after` | 149,575 → 6,052 |
| River, scored 1-in-500-year zone | `flood_river.residents_today` / `residents_after` | 11,079 → 3 |
| Coast, scored worst-case map | `flood_coast.residents_today` / `residents_after` | 2,872 → 0 |

The result card is a fractional-grid planning comparison, not a claim that the animation computes these counts. Its river row uses the **scored 1-in-500-year zone** from the [challenge brief](../docs/challenge-brief.md). The animated wave instead ends on **`flood_river_rp100`**, the toolkit's **1-in-100-year** map; its timing is assumed. That distinction stays on screen throughout the wave. The source and return period are checked against `data/hazards/seattle/flood_wave.json` (grid receipts `d3c7c9c89492eacb`, `ce4ba5659c43fecf`), not inferred from the picture

2080 comes from the final row of `data/phasing/seattle.csv` and the [phasing method](../docs/research/seattle-phasing.md). Dates are assumptions: the film does not show a year-10 city as fully protected. The older source architecture illustrates the plan cells; it is not the latest citywide rebuilt geometry. Source limitations were also checked against [the film storyline](../docs/film-storyline.md)

## Placeholders and final hand-in

- `[TEAM NAME]` and `[PANGEAI ORGANISATION]` in `edit.json` need Felix's exact spelling; render again after replacing them
- The film is deliberately silent: the existing `pangeai-video/music/winter-sports.mp3` has no licence receipt established by this task, so it is not used
- The film is a Blender-source fallback, not the required final recording of the interactive twin in action. Add real viewer interaction shots before treating it as the final hand-in film
- Rendered output stays out of git as requested. The organisers' zipped-MP4 or YouTube-link hand-in remains a separate human-authorized packaging/publishing step; a local file is not judge-accessible

## Missing or weak shots for the film session

| Priority | Needed shot | What the fallback currently shows | Replacement instruction |
|---|---|---|---|
| High | Children walking to school in sunshine | Aerial city only; there are no people in the source | A low moving camera through an actual proposed block, with people and a school route built into the twin, then record it; do not imply a measured school-access result |
| High | Parks deliberately accepting floodwater beside inhabited dry ground | The wave mainly reads as flooded warehouses and industry | Frame a real plan park/wetland edge and nearby homes with the toolkit extent visible; retain the assumed-timing and return-period label; do not erase remaining flooded industry |
| High | The interactive twin proving the proposal | Existing Blender camera moves with captions | Record the actual viewer switching today/plan, clicking a project and enabling worst-case hazards; use the same architecture as the final viewer |
| High | Latest rebuilt-city architecture | Earlier courtyard-block and forest model | Re-render the morning, plan and resolve cameras from the final shared model after rebuild integration |
| Medium | A slide on a cleared slope | Today's houses dissolve to the plan's forest; no landslide moves | Only add a labelled illustration if the slide exists in the twin. Keep 6,052 residual residents explicit; no blanket claim of empty hazard zones |
| Medium | Visible storm approaching the brink | Matched daylight/grey-sky views, followed by the wave | Add physically legible cloud/rain and a closer rising-water edge; avoid implying that a flood defence or warning model has been validated |
| Medium | Continuous tension and release | Aerial footage, then a seven-second proof card | Replace part of the card with viewer hazard toggles while preserving readable counts and return periods |

The fallback uses matched-camera blends for weather and slope change, raises gamma on the dark slope beat, and replaces the source's tiny top-edge metadata strip with readable overlays. The metadata remains in this guide and the source/receipt files

Visual review of the first full contact sheet found the dusk source's bright, noisy roof/window pattern distracting. The final cut replaces it with the cleaner golden skyline as a visual return to the opening. Captions fit inside safe margins, the result rows remain separate, and the wave's caveat is on screen throughout its beat

## Isolated train scene

| Scene | Reproduction and handover |
|---|---|
| Train boarding and departure | [Florian handover](scenes/train-boarding/README.md), separate from the film EDL |
