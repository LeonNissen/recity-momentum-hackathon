# Seoul World Model 2 (SWM2): agentic simulation of a real city

Source: project page https://seoul-world-model-2.github.io/ and the arXiv abstract page https://arxiv.org/abs/2612.05086, both read 2026-12-05.

The text below is a structured paraphrase with every section, number and link the page shows; it is not a verbatim copy. Not read: the PDF, the arXiv HTML, the embedded videos, the interactive figures (hover values of Fig. 6, full-size Fig. 2 and Fig. 4) and the cell values of Table 2, which did not render as text. For exact wording, read the arXiv HTML: https://arxiv.org/html/2612.05086v1.

## At a glance

- **What**: a video world model plus an agent that turns a natural-language "what if" question about a real place (Seoul) into a simulated video, from street level up to aerial flight.
- **Who**: KAIST AI, NAVER AI Lab, NAVER LABS, SNU AIIS.
- **Paper**: arXiv 2612.05086 (cs.CV, cross-list cs.LG), v1 submitted 3 Dec 2026, license CC BY-NC-SA 4.0.
- **Code**: https://github.com/naver-ai/seoul-world-model-2, marked "soon" (not released when read).
- **Headline numbers (from the page)**: street-level FVD 511.80 (SWM1) to 372.15 (SWM2), a 27.3% reduction; aerial camera error down 65.9%.
- **Example query on the page**: what Namsan would look like under 50, 100 and 140 mm/h of rain.

## Links

| What | URL |
|---|---|
| Project page | https://seoul-world-model-2.github.io/ |
| arXiv abstract | https://arxiv.org/abs/2612.05086 |
| PDF | https://arxiv.org/pdf/2612.05086 |
| PDF, copy in repo | [2612.05086v1.pdf](2612.05086v1.pdf) |
| arXiv HTML | https://arxiv.org/html/2612.05086v1 |
| TeX source | https://arxiv.org/src/2612.05086 |
| Code (soon) | https://github.com/naver-ai/seoul-world-model-2 |
| Predecessor SWM1 | https://seoul-world-model.github.io/ |
| City-Mesh (map data) | https://naverlabs.com/en/blogDetail?seq=33824 |
| Site-GS / Site-Mesh (map data) | https://www.naverlabs.com/en/blogDetail?seq=34089 |
| Related, no link yet | "Seoul Drive Model (soon)", "MetroMesh (soon)" |

## Authors

Geon Yeong Park (KAIST AI), Gayoung Lee (NAVER AI Lab), Jungho Lee (NAVER AI Lab), Minhyeok Heo (NAVER LABS), Minkyung Kwon (KAIST AI), Hyunwook Choi (KAIST AI), Junho Kim (NAVER AI Lab), Jong Chul Ye (KAIST AI), Sujung Kim (NAVER LABS), Jin-Hwa Kim (NAVER AI Lab, SNU AIIS).

## Abstract (paraphrase)

Simulating a hypothetical scenario in a real city takes more than rendering: one must work out what the scenario implies at a given location and choose the height to observe it from. The page names four requirements that the earlier SWM1 does not meet: geospatial grounding, scenario controllability, intuitive interaction, and multi-scale coverage (SWM1 observed from street level only).

SWM2 is an agentic world simulator that takes a natural-language query and covers views from street to sky. The agent derives constraints from terrain, building and other geospatial records, plans a camera route, and edits retrieved reference images into a **simulation draft**; the world model then synthesizes the dynamics between draft states. Aerial flights are synthesized from sparse aerial panoramas. The model is trained jointly on aerial and street video, with camera motion normalized to one shared scale. Against SWM1, street-level FVD falls 27.3% and aerial camera error 65.9%; SWM2 has the best simulation performance among the video world models and video-editing models evaluated.

## Three capabilities the page lists

1. End-to-end agentic workflow.
2. Multimodal retrieval (RAG) over imagery, city metadata and physical reasoning.
3. A multi-scale video world model with geometry-conditioned data synthesis and unified camera conditioning.

## Demonstrations on the page

1. **Geospatially grounded simulation (sun position)**: query "where is the sun when flying over Namsan at sunrise in each season". For each season the agent picks a clear morning and the minute the sun is 8° above the horizon: Spring Apr 1 07:02, Summer Jun 11 06:00, Autumn Oct 22 07:33, Winter Dec 1 08:20. Camera heading 84.7°, field of view 110°. At 8° elevation the sun is 23° north of east in June and 36° south of east in December. Sun positions use the NOAA algorithm. Figure: a 3D Tiles digital-twin render next to the SWM2 clip for the same flight, date and time, with the computed sun marked by cyan circles. Metrics over four sunrise scenes over Huam-dong (one per season): median gap to the simulator's sun 1.1° (max 2.5°), 4 of 4 scenes within 3°, SWM2 vs computed position median 1.3° (all within 2°).
2. **Agentic aerial simulation**: the agent retrieves geospatial evidence, derives constraints, plans the camera route, edits references into a draft, writes a detailed caption and generates the video. An interactive viewer steps through five stages: I query understanding, II geographic grounding, III camera planning, IV simulation drafting, V video generation.
3. **Agentic street simulation**: computes physical constraints, edits the scene locally while keeping the surrounding cityscape, and measures the scenario's impact in the video.
4. **Dynamic driving simulation**: events unfold while the camera drives a real street; the draft fixes where the event happens, the model fills in the dynamics between draft states.
5. **District-wide aerial simulation**: flights showing a flood, fog or an eclipse over the real district geometry.
6. **Long-range aerial exploration**: continuous flights up to 17.3 km in one video, each a single autoregressive run (played at 3x).
7. **Aerial to street**: one video descends from aerial flight to street level; camera motion uses one scale for both altitudes.
8. **Dynamic camera paths**: on the street the camera can leave the road; in the air it can orbit, spiral and tilt. On the same path SWM2 conveys the event through the draft, SWM1 only through the caption.
9. **Aerial camera control**: shows the camera path and the current view with its references.

## Method

### Agentic workflow (Fig. 2)

Five stages:

1. Parse the request.
2. Ground the event in retrieved evidence and geospatial records.
3. Plan the camera route, with reference views.
4. Edit the references into drafts, guided by projected regions.
5. Generate the video from the drafts and aligned captions.

The modules share one `SceneState`. Verification feedback revises camera, draft and captions. Map data: OpenStreetMap contributors.

### Video world model (Fig. 4)

- A frozen reasoning tower and a video diffusion tower, coupled through shared multimodal attention.
- Inputs, each with its own encoder: aligned caption, visual context, reference images with their geometric reprojections, normalized camera actions.
- GPS-band RoPE and SCoPE encode each reference's position relative to the target view.
- A few-step causal student model attends to the current and earlier chunks, never future ones (autoregressive generation, which is what allows the 17.3 km flights).

### Motion–view decoupling

Aerial flights are interpolated between sparse 360° panoramas, so the camera path and the view direction are chosen independently. Three views per flight: forward, pan, tilt. Frames between keyframes are synthesized.

| Flight | Keyframes | Forward pitch | Pan yaw | Tilt pitch |
|---|---|---|---|---|
| Top | 6 over 568 m | −22° throughout | 0°, +4°, +15°, +26°, +38°, +40° | −22°, −26°, −38°, −50°, −63°, −65° |
| Bottom | 6 at 0, 121, 260, 379, 535, 657 m | −22° throughout | 0°, +5°, +19°, +33°, +50°, +55° | −22°, −28°, −42°, −51°, −47°, −40° |

### Training data

103K clips in total, counted in 85-frame clip equivalents.

| Source | Domain | Clips (K) |
|---|---|---|
| Map Street | Street | 31.8 |
| CARLA | Street | 6.8 |
| Waymo | Street | 1.9 |
| Site-GS | Aerial-to-ground | 4.3 |
| Site-Mesh | Aerial-to-ground | 0.8 |
| CARLA-AIR | Aerial-to-ground | 16.2 |
| City-Mesh | Aerial-to-ground | 8.2 |
| City-Mesh | Aerial | 4.8 |
| Map Aerial | Aerial | 28.2 |

## How SWM2 simulates hazards (from the paper)

Source: arXiv HTML https://arxiv.org/html/2612.05086v1, read 2026-12-05 up to the start of Appendix D. Points marked (appendix, summary) come from a summary of the later part and were not checked against the wording.

- **No hazard physics.** No hydraulic, rainfall-runoff or inundation model and no flood depths. The only rainfall figure in the paper is an example question, "What if rain falls at 90 mm/h in this district?" (Sec. 1). The 50/100/140 mm/h Namsan example is on the project page, not in the paper.
- **Affected regions, then edits.** Sec. 3.2, module IV: "Physical calculations determine affected regions, which are projected into each reference as simulation guides, such as flood-extent masks." How a flood mask is computed is not stated.
- **Calculations named:** fog by the Koschmieder relation, contrast exp(−3.912 d / V) (appendix, summary); snow cover from the sunlight each slope receives (Fig. 5 caption); sun position (Fig. 1; NOAA algorithm per the project page); fall time of a structure and stopping distance of a vehicle, which constrain the plan but do not judge the video (appendix, summary).
- **Data:** Copernicus DEM GLO-30, Korean building register heights and floors (MOLIT), OpenStreetMap waterways and bridges (Table 5, appendix, summary).
- **Draft:** retrieved real photos edited inside the projected region by Gemini 3 Pro and Qwen-Image-2.1, with depth, segmentation masks and reprojection keeping the edit consistent across views (appendix, summary). The world model animates between drafts, conditioned on a JSON caption of how the event unfolds (Sec. 3.3.2).
- **Evaluation:** 66 scenarios (collapses, landslides, explosions, environmental changes; the list is in Appendix E, not read). Judged by models (Gemma 4, DINOv2, CoTracker3), not against physics. Success 31.8% (SWM1) to 83.3% (SWM2) (Sec. 4.3).

For us: take the pipeline shape (compute the affected region from real data, then render); the numbers must come from our own data. Decision and ticket: `docs/decisions.md`, #i26.

## Benchmarks and results

- **Street**: averaged over Busan-City-Bench and Ann-Arbor-City-Bench (both from SWM1).
- **Aerial**: a new benchmark of 20 trajectories.
- **Simulation**: 66 urban scenarios.
- **Table 2 (street and aerial generation)**: cell values not readable from the page. From the text: street FVD down 27.3% with teacher forcing (TF) and 24.7% with self-forcing (SF); aerial camera error down 65.9% (TF) and 72.0% (SF). The TF model also has the best LPIPS and DINO in both domains. Masked metrics (mPSNR, mLPIPS, mDINO) leave out transient objects. For the baselines Lyra 2.0 and AlayaWorld, the memory was replaced with the retrieved references. SF is a 4-step model distilled from TF.
- **Fig. 6a (open-source baselines)**: radar chart of normalized scores; SWM2 balances realizing the event with preserving scene and motion. Raw scores only on hover, not read.
- **Fig. 6b (proprietary baselines, given the same agent-built drafts and captions)**: SWM2 leads in semantic and non-subject preservation and in motion fidelity (0.855 vs at most 0.783 for the best baseline). Holds across cross-temporal references.
- **Fig. 6c (ablation: simulation caption C, draft D)**: either input alone lifts success from near zero; both together give the highest success. SWM2 beats SWM1 in every matched condition on success or preservation.

## Citation

```bibtex
@article{park2026seoul,
  title   = {Seoul World Model 2: Agentic Simulation of a Real City from Ground to Sky},
  author  = {Park, Geon Yeong and Lee, Gayoung and Lee, Jungho and Heo, Minhyeok and Kwon, Minkyung and Choi, Hyunwook and Kim, Junho and Ye, Jong Chul and Kim, Sujung and Kim, Jin-Hwa},
  journal = {arXiv preprint arXiv:2612.05086},
  year    = {2026}
}
```

(Fields as listed on the page; author-name formatting reconstructed.)

## Acknowledgements and credits (from the page)

Thanks to NAVER AI Lab and NAVER LABS staff; Junyoung Seo and Sangdoo Yun (early discussions); Geonmo Gu (infrastructure); Jongchae Na, Hye Kyung Byun and ByoungSuk Ji (map data and metadata). Header photo from Unsplash (@newera99); map data © OpenStreetMap contributors; long-flight basemap Esri.

## Relevance to our project (hypothesis, not checked against the brief)

- It is a close reference for "what if a hazard hits this real place" shown as video: the flood, fog and heavy-rain examples (50 / 100 / 140 mm/h over Namsan) are the same kind of scenario a resilient-city demo shows.
- The pipeline shape is reusable without the model: query → ground in geospatial records → derive physical constraints → plan camera → draft → render. The grounded sun-position check (computed vs rendered, median 1.3°) is a pattern for proving a simulation is tied to real data.
- Code is not released, and the model was trained on NAVER's proprietary Seoul map imagery, so we cannot run it this weekend.
