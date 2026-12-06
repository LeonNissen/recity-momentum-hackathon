# Higgsfield film handover to Florian

**Owner from 6 December 2026, 04:35 PT: Florian.** Codex has stopped all Higgsfield generation; the low-camera continuation below was prepared but never submitted. This handover and the small media are tracked, so a teammate can use them without Felix's ignored `runs/` directory

## Prompt, feedback and decisions

Felix's words, relayed by the Claude master, are preserved verbatim; spelling reflects dictation

- First test: “lassu ns mal die anfagngszene mit den kidsrichti ncihe machen in sedence 2.5 einfahc mal testne ohne viele tokens zu machenb”
- More mixed trees / path: “lass ma der model mit mehr undern adne bäumen no besser machen und der weg ist noch etwas trash - lass uns noch mehr bäume an der seite machen.”
- Photoreal children and surroundings: “ach und die kide könne wir auf photrealistishc maehn alsi eine noramel kinder . und auch die umgeung sollte phtoatierslisch sein als wäre es ein film”
- On the photoreal clip, about 04:17 PT: “das ist schon sehr nice. das promve ist dass er shot nicht so gut ist. das hier ist ist sher pixelig, der shot and ishc gur und interesante maekra perspelte e.g. von wetier unten. sodassm an uac ide krasse aritketur besser sichtbar ist.”
- Ceiling: “higgsfield max 300 creitds for now.”
- Handover, about 04:35 PT: “okay das vidoe generien mit higgsfieldi st jettz handover an florian. puahs alles dazu ins repo”

The photoreal look was liked; the shot and polygonal green tower facets were not accepted as finished. Next direction: a lower camera looking up at the striking timber canopy, children in the lower third, green facets reading as actual planted modules. Rain Grove's place, path line, landmark silhouette and buildings remain the layout reference. Generative appearance is illustrative and does not replace the plan's measured geometry or numbers

## Portable results

All links in this section are tracked files under film/higgsfield-handover

| Result | File | Verified properties / verdict |
|---|---|---|
| First inexpensive test | 480p clip, source, contact | 854×480, 24 fps, 97 frames, 4.041667 s, H.264, no audio; v3 illustrative park, not Rain Grove. Added greenery, but framing changed / children became smaller |
| Photoreal Rain Grove | original clip, H.264 viewing copy, contact | 1920×1080, 24 fps, 97 frames, 4.041667 s, original HEVC 10-bit, no audio; original 5,996,079 bytes, compatible copy 4,527,878 bytes. Both full decodes returned zero errors |
| Blender composition inputs | Rain Grove start, end | Native 1920×1080 frames 0001/0020, same 24 mm follow camera; source motion span 2.375 s, used to guide a four-second AI clip |
| Photoreal endpoints | start, end | Fictional ordinary children, consistent back-view clothing/backpacks, denser greenery and believable timber planks; exact prompts below |
| Five plant props | overview, GLB manifest / local paths | All five importable and corrected to metres / ground contact; foliage was coarse, clumped and opaque in reviewed renders. **Not approved for photoreal close shots** |
| Prepared low camera | native source, viewing image, camera, receipt | Local Cycles/Metal, 1920×1080, 64 full samples, adaptive sampling off, Blackman–Harris 1.5 px; 15 mm camera 0.4 m above the 19.7 m deck. Full main crown visible; this is an unretouched model frame, not a new photoreal result |

Video contacts were inspected at eight half-second samples. That supports the stated visual findings, not a certification of every walking step or exact geometry preservation

The photoreal endpoints use the owner's earlier Rain Grove source at `6f700dcd`; the low-camera source uses producer `1788abd986283f56e315165dc73e4074fa8b4ea6`, city SHA-256 `55205c0003dc8ffdec5566113aba9007575cd133b90b944a280f0c38820face0`. A newer #i134 plan landed during preparation; **these are dated look references, not proof of matching the latest plan**. Source hashes and original paths are in provenance

## Exact completed jobs, tools, prompts and settings

Each linked JSON preserves the exact prompt, submitted arguments, returned model/parameters, job ID, source-file mapping and debit. Reference/job IDs identify historical assets on the originally connected account; they are not credentials and may not be accessible from another account. Prompt text lives in `actual_result.params.prompt` and, where relevant, the submitted or expanded quoted params

| Job / exact record | Generation tool | Actual model | Key settings | Credits |
|---|---|---|---|---:|
| 01: v3 kids test | `mcp__higgsfield__generate_video` | `seedance_2_5` | One 4 s, 480p draft, 16:9, no audio, standard bitrate; source role `start_image`, `mode=omni_reference` | 12 |
| 02: photoreal start | `mcp__higgsfield__generate_image` | `gpt_image_2_6` | One 2K, 16:9, opaque, source `image_references`; quality not explicitly sent | 1.25 |
| 03: matching end | `mcp__higgsfield__generate_image` | `seedream_5_5` | One 2K, 16:9, opaque; end render first, accepted start job second for identity/style | 1.5 |
| 04: photoreal video | `mcp__higgsfield__generate_video` | `seedance_2_5` | One 4 s, 1080p, non-draft, 16:9, no audio, standard bitrate; both `start_image` and `end_image`, `mode=omni_reference` | 64 |
| 05: Douglas-fir | `mcp__higgsfield__generate_3d` | `meshy_v6_text_to_3d` | Text only; full/PBR, triangle topology, remesh, symmetry off, target 100k, no rig/animation/prompt expansion | 25 |
| 06: western redcedar | Same | Same | Same; target 100k | 25 |
| 07: bigleaf maple | Same | Same | Same; target 100k | 25 |
| 08: young red alder | Same | Same | Same; target 50k | 25 |
| 09: sword fern cluster | Same | Same | Same; target 30k | 25 |
| **Our nine completed generations** | | | | **203.75** |

The first photoreal still was quoted as `seedream_5_5` at 1.5, but a `quote_ref` submission returned the default `gpt_image_2_6` and debited 1.25. The returned image was accepted; it was not regenerated. This is an observed routing discrepancy, not a proven root cause. Subsequent end/video submissions sent **full explicit params** and returned the intended models

Two rejected requests created no generation: the first test on the free plan required Plus or higher; the first Meshy prompt exceeded an undocumented 600-character backend limit. Meshy prompts were shortened to 486–505 characters, re-quoted, then submitted once each. `generate_3d({params:{...,get_cost:true}})` is a read-only quote; remove `get_cost` only to generate

Other tools actually used: `models_explore` (catalog/schema), `estimate_image_cost`, `estimate_video_cost`, `get_preferences` (returned `auto_create_project=false`), `balance`, `transactions`, `media_upload` → HTTP PUT → `media_confirm`, and `jobs_wait` (up to 15 seconds, following returned polling delay). The plan-rejection recovery `show_plans_and_credits` was read; no subscription was purchased or changed by Codex. Model catalogs/quotes do not establish plan eligibility

## Budget record and ownership

Our debits are **12 + 1.25 + 1.5 + 64 + 5×25 = 203.75 credits**; the second bundle was 191.75 against its 192 quote. A 32-credit cashback was separately reported; it was not deducted from gross cap accounting. Job index provides machine-readable totals

At 04:15–04:16 PT, transaction history showed **266 additional unattributed credits**: nine GPT Image 2.6 spends of 2 each (18), and six Seedance spends of 30 + 60 + 45 + 30 + 53 + 30 (248). Those were **not submitted by this Codex session**; the transaction rows did not establish their owner/project. Do not silently count them as ours or assume an available 96.25 from our ledger alone

The cap question is closed in this session because generation is handed to Florian. No new budget decision, remaining allowance, per-bundle confirmation rule or paid job is created by this document; Florian takes continuation and account coordination from here under Felix's instructions

## Prepared next call — not run

The low-angle native frame was uploaded and confirmed as media `41452742-8115-43b8-b041-23fe80154525`. The accepted photoreal identity/style reference is job `d167295e-6a11-4db3-a781-868ec44b323f`

1. Inspect/rebuild the low-angle source against Florian's current shared city export before a final-current-plan claim. Preserve the camera in the tracked JSON; do not introduce a second city layout
2. Run the **exact prepared `mcp__higgsfield__generate_image` arguments** in next-image-call.json: `model=seedream_5_5`, one 2K 16:9 opaque still, first reference = new low camera, second = prior photoreal identity/style. Quoted **1.5 credits**. Its full prompt keeps the complete canopy and makes the green facets real planted modules with individual leaves/stems/growing medium inside the original panel positions
3. Inspect that still. Then use its actual completed job ID as `start_image` in next-video-template.json: `model=seedance_2_5`, `mode=omni_reference`, one 4 s 1080p non-draft clip, 16:9, no audio, standard bitrate. Quoted **64 credits**, **65.5 total** with the still. The camera stays low with gentle forward motion / slight upward tilt; architecture is dominant and the children remain in the lower third

The next-image JSON contains the full call, not a shortened creative brief. The video template intentionally has `REPLACE_WITH_ACCEPTED_PHOTOREAL_LOW_ANGLE_JOB_ID`: no such photoreal low-angle output exists yet. Do not submit the raw toy/model frame as though it were the accepted photoreal image. Re-quote exact bound inputs; the quote is historical, not a guaranteed future price. Use explicit model params rather than replaying old `quote_ref` values

On another account, upload the tracked frames again through `media_upload`, PUT the bytes to the returned upload URL, confirm only after HTTP 200, and use the new confirmed media IDs. Do not copy an OAuth token or signed upload URL from Felix's machine. No paid image/video call for this continuation was made here

## What worked and what did not

The image-first workflow produced consistent ordinary-looking fictional children, richer greenery and a convincing wooden path while retaining a recognisable Rain Grove composition. The later clip showed less obvious framing drift in sampled frames. Hypothesis — not yet verified: matching endpoint images helped; the source, image model and output resolution also changed, so this was not a controlled comparison. Exact projection and city geometry are not guaranteed. Keep original render references and reject invented/moved buildings or any alteration to geometry that carries plan numbers

The five GLBs imported successfully but did **not** meet the requested photoreal close-up quality: clumped opaque foliage, generic forms and insufficient fine leaf/needle detail. No good-prop integration request was issued. All raw dimensions were normalized; normalized copies were independently reimported into Blender 4.5.17 with embedded images, ground Z=0 and heights 26 / 20 / 16 / 8 / 0.75 m. Actual triangle counts: 100,000 / 100,000 / 96,270 / 50,000 / 26,431. A quoted target count is not the returned count. The owner-provided list replaced vine maple with young red alder before submission; no child GLBs were generated

Higher render samples improve sampling, not a low-poly silhouette or flat planted-panel geometry. The low camera is still an unretouched Blender source and deliberately shows the source's toy rigs / green facets; the prepared still correction addresses their appearance. Current-model layout and believable photographed detail must be reviewed separately

## Larger assets: only on Felix's Mac

The tracked package is about 34.5 MB. The five normalized GLBs total **74,268,896 bytes** and are not included because of their size and rejected close-up quality. The following exact paths existed at handover; they **do not travel with a clone**. Sizes, raw originals, SHA-256, image/triangle counts and transforms are retained in local-only-assets.json

| Asset | Bytes | Absolute local path |
|---|---:|---|
| Douglas-fir | 16,277,024 | `/Users/felix/Code/momentum-resilient-city/runs/higgsfield/20261206T040013-0800-photoreal-rain-grove/douglas-fir-film.glb` |
| Western redcedar | 14,808,932 | `/Users/felix/Code/momentum-resilient-city/runs/higgsfield/20261206T040013-0800-photoreal-rain-grove/western-red-cedar-film.glb` |
| Bigleaf maple | 18,519,496 | `/Users/felix/Code/momentum-resilient-city/runs/higgsfield/20261206T040013-0800-photoreal-rain-grove/bigleaf-maple-film.glb` |
| Young red alder | 12,004,464 | `/Users/felix/Code/momentum-resilient-city/runs/higgsfield/20261206T040013-0800-photoreal-rain-grove/young-red-alder-film.glb` |
| Sword fern | 12,658,980 | `/Users/felix/Code/momentum-resilient-city/runs/higgsfield/20261206T040013-0800-photoreal-rain-grove/sword-fern-cluster-film.glb` |
| Packed low-camera Blender scene | 35,473,449 | `/Users/felix/Code/momentum-resilient-city/runs/higgsfield/20261206T041828-0800-low-angle/low-angle-source-packed.blend` |
| Normalized plant ZIP | 65,422,617 | `/Users/felix/Code/momentum-resilient-city/runs/higgsfield/20261206T040013-0800-photoreal-rain-grove/plants-for-review.zip` |

These are film-only experiments unless Florian adopts them. Nothing from the generated plants was inserted into `tools/model3d/` or `twin/future/`

Two small, offline Blender 4.5 helpers are tracked in scripts/. Copy a raw GLB to a fresh local output folder, then `uv run --no-project --python 3.11 --with 'bpy==4.5.*' python film/higgsfield-handover/scripts/inspect_glb.py /absolute/prop.glb --target-height 26` imports, measures, renders a local preview and writes a separate `prop-film.glb` with metre scale / centred grounded root. verify_normalized_glbs.py accepts `--directory /absolute/plant-output-folder` and independently reimports the five expected normalized assets; the handover helper was run against Felix's local set. No Higgsfield call or credit spend is involved. These checks establish technical import/scale, not botanical or photographic quality

## Connect Higgsfield MCP

In an MCP-compatible client's remote-server settings, add server name `higgsfield` with URL **https://mcp.higgsfield.ai/mcp**, then complete the client's **OAuth** sign-in/authorization with the intended Higgsfield account. No API key is needed for this route. Verify by actually calling `balance` and `models_explore`; do not “test” with a paid generation. The official guide describes remote URL access for other MCP clients and an authorization window. [Higgsfield connection guide](https://higgsfield.ai/creator-hub/help-center/integrations/how-do-i-connect-higgsfield-to-ai-agent)

Felix's session was connected this way. Authentication stays in the client's credential storage; **no token, cookie, API key, refresh token, checkout link or signed upload URL is committed**. Historical asset/job IDs in JSONs are identifiers, not transferable authentication. Our first free-plan video submission was rejected before job creation; Plus was verified before the successful test. That is observed plan eligibility, not a promise that every model or plan works

## Licence and usage terms

**The generation/status tools returned no per-output licence or usage-terms field.** No generated result is asserted CC0, exclusive or legally indemnified. Raw GLB asset metadata is preserved in props-metadata.json; source characters/landscape were recorded as Kenney / Poly Haven CC0 in the original v3 receipt, which does not automatically license the new outputs as CC0

The separately read Higgsfield Terms (updated 23 October 2026) §4.4 say Higgsfield claims no input/output ownership and does not restrict commercial output use; rights survive cancellation and may be sublicensed. §8 applies third-party provider use policies. Keep that distinction from an asset-specific licence, and preserve any terms a future tool actually returns. [Higgsfield Terms of Use](https://higgsfield.ai/terms-of-use-agreement)

Handover media, job records and hashes


## Forecast CRT one-off — 6 December 2026 (#i218)

Felix explicitly authorised one additional forecast-clip pass in this Codex conversation, with a **96-credit gross ceiling** and no other generation, purchase, plan change or publication. This is a separate, bounded task after the earlier Florian handover

The awaited D preview became available before the 11:25 PT fallback deadline; **D was used, not C**. Source: `/Users/felix/Downloads/film-v4-previews/1-forecast-crt-D-4s.mp4`, SHA-256 `284ed8641ed6f3d8e67e5934a59b7e5b741a8dda914f9df022a9b52d09cfddfe`. Its decoded first and last frames were uploaded using `media_upload`, two HTTP PUTs (both 200), then `media_confirm`: start `5199c05e-e7b1-41d4-ac6f-16d8246aee4d`, end `25b75d69-2220-43c5-a1f2-b622882d2fad`

### Generation and exact prompt

Exactly one `mcp__higgsfield__generate_video` call was accepted, job `5345c518-07e1-41fd-8a7d-9ea08d3bc832`, actual model `seedance_2_5`. Explicit settings: `mode=omni_reference`, `count=1`, `duration=4`, `resolution=1080p`, `aspect_ratio=16:9`, `draft=false`, `generate_audio=false`, `bitrate_mode=standard`, with the two confirmed images assigned `start_image` / `end_image`. The final exact-input quote was **64 credits**. Balance immediately before/after submission: **805.25 → 741.25**, Plus plan; gross debit **64**. Earlier nine-job ledger plus this debit: **267.75**, without subtracting cashback from the ceiling

Exact submitted prompt:

One continuous photorealistic live-action shot of the exact supplied old CRT monitor in its dark room, identical camera framing and slow camera motion between supplied start and end frames. Real aged ABS plastic with fine dust, tiny scratches, deep ventilation slots, subtly curved glass with restrained dim reflections, tactile worn keyboard and desk, dark concrete walls, physically believable phosphor glow spilling green then amber onto the bezel and desk. Quiet observational feature-film photography, controlled exposure, no cinematic camera invention. Preserve the monitor silhouette, screen size, screen corners, perspective, desk layout and all existing objects. Screen animation follows the reference timing: measured history, forecast and uncertainty band, then threshold warning. Keep all original lettering, digits, marks and curves unchanged. No added words, logos, new controls, extra objects, people, smoke, sparks, flicker, cuts, plot zoom, lens change, camera shake or camera move beyond the reference. Four seconds, one shot. Real photographed room and real old monitor rather than a CGI rendering.

### Usage terms checked for this pass

Generation submission returned **no per-output licence or usage-terms field**. The separately checked [Higgsfield Terms of Use](https://higgsfield.ai/terms-of-use-agreement), updated 23 October 2026, §4.4 state that Higgsfield claims no input/output ownership and permits commercial output use; exported-output rights survive cancellation and can be transferred or sublicensed. Outputs are not guaranteed unique or exclusive. §§4.3–4.4 grant service-operation rights and permit model training on inputs/outputs; private content is not used in marketing without consent. §§5.5/11.7 require applicable AI disclosure and preservation of provenance markings. §8 covers third-party services under their own terms. This is an AI-assisted film look with the authored historical evidence screen, not documentary footage, CC0 certification or legal indemnity

### Composite and delivery verification

Job completed at 11:05 PT; final personal balance remained **741.25 credits**. Status and transactions separately reported **32 cashback credits**, with cashback balance 64; these are not subtracted from gross cap accounting. Original returned video: HEVC 10-bit, 1920×1080, 24 fps, 97 frames / 4.041667 s, no audio. It is preserved locally as `runs/higgsfield/forecast-pass/generated-original.mp4`

The raw video repaints the curves/band and their reveal timing, turns amber early and delays the warning mark. Sampled words and `2.078 M` remain readable, but letter shapes/footer soften and wobble; this does not establish numerical fidelity. The requested raw review copy is `/Users/felix/Downloads/film-v4-previews/1-forecast-crt-higgsfield-raw-4s.mp4` (H.264, 96 frames / exactly 4 s). It is **NOT FOR THE FILM**, labelled in the mailbox and adjacent `1-forecast-crt-higgsfield-raw-REVIEW-ONLY.txt`

A first global masked ECC registration rejected an 892 px displacement before producing an output. The successful composite tracks generated bezel/control features with forward/backward-checked Lucas–Kanade flow and a RANSAC similarity constraint; all **97 generated frames** have a tracked screen quad, minimum **31 inliers**. The constrained fit avoids underdetermined projective tracking drift. Each source frame is then warped **into the generated screen using a perspective homography from its four source corners to the four tracked generated corners**; the generated room/camera remain intact. The original compound-curved glass boundary comes from the source mesh/camera projection. The complete original display/glass is opaque; feathering stays outside it, and no generated screen or generated reflection is put over evidence. Original D screen frame times remain unchanged; the generated endpoint sequence is fitted to exactly four seconds

Final deliverable: `/Users/felix/Downloads/film-v4-previews/1-forecast-crt-higgsfield-4s.mp4`, **1920×1080, 60 fps, 240 frames, exactly 4.000 s**, H.264/yuv420p, silent, **2,628,853 bytes**, SHA-256 `fa570d5fd4b7765729bf9b814c467d741808dc5dcc63e71b86412ce53b3fb1dc`. Comparison: `/Users/felix/Downloads/film-v4-previews/1-forecast-crt-higgsfield-comparison.png`, Blender left / Higgsfield with restored screen right

Verification: all **240 pre-encode opaque screen regions** equal the corresponding geometrically warped source pixels, with matching SHA-256 hashes recorded per frame. This establishes source-only screen composition, not bit-identical pixels after perspective interpolation or H.264 compression. All 240 decoded output frames were compared with their warped source screen: minimum **40.60 dB**, mean **43.15 dB** PSNR. Strict full decodes of final and raw viewing copy returned zero errors. Nine encoded samples at 0 / 0.5 / 1 / 1.5 / 2 / 2.5 / 3 / 3.5 / 3.983 s were inspected beside D: `MEASURED`, `FORECAST`, `NOW`, `+1 H`, `+6 H`, `2.078 M`, `HISTORICAL REPLAY / 27 DEC 2022`, `80% RANGE`, measured/forecast curves, filled band and warning mark are preserved at the original reveal times; early `WIND`/`PRESSURE` also match. These nine visual checks complement the all-frame pixel checks; they are not a claim of manually reading every frame

**Visual judgement:** slightly smoother light/surface treatment, little additional photoreal detail; controls, vents and housing become softer, and the generated case/keyboard amber spill starts before the restored screen turns amber. The evidence-safe composite preserves D's content, but **Blender D is the stronger film choice in this comparison**. The requested pass was completed without a second generation

Local reproducibility/evidence folder: `/Users/felix/Code/momentum-resilient-city/runs/higgsfield/forecast-pass/`, containing `submitted-arguments.json`, `generation-record.json`, `completed-job.json`, `tracked-quads.json`, `track_quad.py`, `project_screen.py`, `composite_quad.py`, `quad-composite-verification.json`, `delivery-verification.json` and three `label-inspection-*.png` sheets. These ignored local assets do not travel with a clone. Context7 lookup was attempted but returned its monthly quota error; the implementation used the official OpenCV [tracking](https://docs.opencv.org/4.x/dc/d6b/group__video__track.html), [homography](https://docs.opencv.org/4.x/d9/d0c/group__calib3d.html) and [perspective-warp](https://docs.opencv.org/4.x/da/d54/group__imgproc__transform.html) documentation. Scratch validation recovered a known camera warp to 0.47 px maximum corner error and preserved the screen in 240/240 identity-composite frames; product code was unchanged
