# Geoffrey interview: every question and answer, verbatim

Ticket #i34, 5 December 2026. Questions sent by session momentum-resilient-city-4d through `start_analysis` on the PangeAI MCP server, Felix's account, mode `work`, each in a fresh chat unless stated. Answers are copied as returned. What they mean: [../research/geoffrey-interview.md](../research/geoffrey-interview.md).

Two text blocks are repeated in several questions and written out once here.

**Block SCORING**

```
The written scoring of the challenge "Utopia vs the Earth" (100 points plus 10 bonus):

- Hazard-proof, 30: Fewer people and buildings in harm's way than today's city in each worst case, hazard by hazard. PangeAI re-runs it with their tools.
- Smart, 15: Each system (power, transport, shade, shelters) cites the numbers that place it. They re-check five.
- Sustainable, 15: Clean power sited on the solar and wind atlases, and land kept green or carbon-rich against today (land cover, biomass, soil carbon).
- Flair, 40: Creativity, looks, the flythrough, and the utopia features added beyond the minimum, each passing the same checks.
- Bonus, +10: A model the team trains that spots what already stands in a hazard zone from satellite images alone. They check 10 of its finds by eye against the imagery and their hazard layers.

Rules: the population is fixed, nobody is moved out of the city. Each hazard is taken at the worst case the data holds. Judges get only the GitHub repository and what it links to. They re-run five random numbers from the team's tool-call log; one made-up number zeroes that category. Saying where the plan hits the data's limits counts toward proof.
```

**Block CARD** (a test input, not a design: the "today" numbers are the toolkit's for Kōchi, every "after" number and every project is invented for the test)

```
The submission's summary (draft, city Kōchi, Japan, 293,207 residents, all stay in the city):

Residents in each worst-case zone, today and after the design:
- River flood, 1-in-500-year: 190,122 today, 61,000 after
- Coastal flood (storm tide 1-in-1000-year plus sea level 2100): 35,446 today, 9,800 after
- Liquefaction: 190,798 today, 150,000 after
- Landslide: 127,374 today, 127,374 after
- Buildings in the zones: not counted

Method: residents are moved on a 100 m grid from flood cells to cells outside both flood zones. A count is population times the cell's in-zone share. Today's numbers come from the toolkit's check_city with a call_id receipt each; the after numbers are the team's own computation, logged with source and step.
Smart: 14 shelters and 6 evacuation routes placed with read_sites (zone share 0 for both floods, distance to the nearest substation), 5 solar fields sized for 1,527 cooling degree days.
Sustainable: 310 MW solar on cells with 3.89 kWh per kWp a day, tree cover of 37% kept, biomass carbon 1,248,872 t today and 1,231,000 t after.
Flair: a 3D twin in the browser with 120,451 buildings, every hazard can be switched on, a 60-second film, a response agent that reads forecasts and triggers evacuations, a flood animation from the team's own simulation, labelled as their own.
Bonus: a U-Net on Sentinel-2 images, built-up F1 0.873 on 8 held-out cities, 10 finds with coordinates.
```

**Block TASK**

```
Give a score per category (out of 30, 15, 15, 40, and bonus out of 10) with one or two sentences of reason each, and a total. Then name the three changes that would raise the score most. Answer from this text, no map analysis needed. Under 400 words.
```

---

## Q1 — Rubric from the brief's scoring text

Analysis `0d8f4288-9330-4579-aca9-3910ffc790af`

**Question**

You are asked to assess a team's GitHub repository for a hackathon challenge. The written scoring of the challenge "Utopia vs the Earth" (100 points plus 10 bonus):

(the five scoring lines of block SCORING)

Rules: the population is fixed, nobody is moved out of the city. Each hazard is taken at the worst case the data holds (river flood 1-in-500-year, storm tide 1-in-1000-year, sea level 2100, heat 2041 to 2060, quake and liquefaction, landslide). Judges get only the GitHub repository and what it links to. They re-run five random numbers from the team's tool-call log; one made-up number zeroes that category. Saying where the plan hits the data's limits counts toward proof.

Turn this into the rubric you would apply: per category, what earns points, what loses points, and which evidence in the repository you would look for. For Hazard-proof say exactly how you count: each hazard separately, or residents in any hazard zone counted once, and whether buildings count. Answer from this text, no map analysis needed. Under 500 words.

**Answer**

Below is the rubric I would apply from the challenge text.

## 1. Hazard-proof — 30 pts

**Counting rule:** Score **hazard by hazard**, not as one combined “any hazard” exposure count. For each worst-case hazard, compare the team’s proposed city against today’s city. Count **both residents and buildings** in harm’s way. A resident or building exposed to multiple hazards may therefore appear in multiple hazard-specific counts.

Hazards to score separately:

- River flood: 1-in-500-year
- Storm tide: 1-in-1000-year
- Sea level: 2100
- Heat: 2041–2060
- Earthquake and liquefaction
- Landslide

**What earns points**

- Clear exposure calculations for each hazard.
- Proposed city has fewer exposed people and fewer exposed buildings than today’s city for each hazard.
- Uses the required worst-case hazard layer or scenario.
- Keeps total population fixed; does not solve risk by moving people out of the city.
- Identifies where data resolution, hazard modeling, or assumptions limit confidence.

**What loses points**

- Omitting a hazard.
- Using milder scenarios than required.
- Reporting only population or only buildings.
- Combining hazards into a single total without per-hazard results.
- Reducing risk by removing population from the city.
- Unsupported claims such as “safe from floods” without counts.

**Repository evidence to inspect**

- Hazard exposure tables for today vs proposed city.
- Building footprint and population allocation assumptions.
- Tool-call log showing how exposure numbers were produced.
- Notes on data limits and edge cases.

---

## 2. Smart systems — 15 pts

Applies to **power, transport, shade, and shelters**.

**What earns points**

- Each system cites quantitative placement logic.
- Numbers are specific enough to re-check: capacity, distance, coverage, demand, travel time, shelter radius, shade area, etc.
- Five random numbers from the tool-call log can be independently reproduced.

**What loses points**

- Vague siting: “near demand,” “good solar,” “walkable” without numbers.
- Missing one or more required systems.
- Numbers not traceable to data or method.
- Any made-up number found in the re-check zeroes this category.

**Repository evidence to inspect**

- System siting methodology.
- Tables or notebooks with cited metrics.
- Tool-call log with reproducible calculations.
- Linked datasets or documented assumptions.

---

## 3. Sustainable — 15 pts

**What earns points**

- Clean power is sited using solar and wind atlas evidence.
- Land cover remains green or carbon-rich compared with today.
- Biomass and soil carbon are considered, not just visual greenness.
- Tradeoffs are documented where infrastructure displaces carbon-rich land.

**What loses points**

- Renewable sites placed without solar/wind evidence.
- Building over high-carbon land without accounting for it.
- No comparison to today’s land cover, biomass, or soil carbon.
- Treating sustainability as aesthetic landscaping only.

**Repository evidence to inspect**

- Solar and wind atlas references or derived siting layers.
- Land cover comparison: current vs proposed.
- Biomass and soil carbon accounting.
- Maps, tables, or calculations supporting land preservation claims.

---

## 4. Flair — 40 pts

**What earns points**

- Creative, coherent utopian design.
- Strong visual presentation and flythrough.
- Added features beyond the minimum.
- Extra features still pass the same hazard, smart-system, and sustainability checks.

**What loses points**

- Pretty design that breaks hazard or sustainability rules.
- Flythrough not linked or not reproducible from the repo.
- Extra features unsupported by data.
- Utopia elements that contradict fixed population or safety constraints.

**Repository evidence to inspect**

- Renderings, flythrough, design narrative.
- Source files or linked media.
- Documentation showing extra features are checked against the same data constraints.

---

## 5. Bonus — up to 10 pts

**What earns points**

- Team trains a model to detect existing assets in hazard zones from satellite imagery alone.
- Model outputs candidate detections.
- Ten finds are checked by eye against imagery and hazard layers.
- Results include accuracy discussion or examples of false positives/negatives.

**What loses points**

- No trained model.
- Uses hazard layers directly as model input instead of satellite imagery alone.
- No visual validation of 10 finds.
- Claims detection performance without evidence.

**Repository evidence to inspect**

- Training code, model description, and sample outputs.
- Satellite-image input examples.
- Ten manual validation screenshots or records.
- Comparison against hazard layers after detection.

---

## Q2 — Score the card, first run

Analysis `932ba6ad-e598-4bde-a03b-b3f2109327d1`

**Question**

Score a hackathon submission. + block SCORING + block CARD + block TASK

**Answer**

| Category | Score | Reason |
|---|---:|---|
| Hazard-proof | **15 / 30** | Strong reductions for river and coastal flood exposure, and some liquefaction reduction. But landslide exposure is unchanged, and buildings in hazard zones are not counted, so it does not meet the “fewer people and buildings in each worst case” requirement. |
| Smart | **11 / 15** | Shelters, evacuation routes, substations, flood-zone shares, and solar sizing are tied to numbers and logs. However, the shade system is weakly evidenced, and some placement logic sounds incomplete beyond flood avoidance and substation distance. |
| Sustainable | **8 / 15** | Solar is sited with a stated productivity figure, and tree cover is retained. But biomass carbon falls from 1,248,872 t to 1,231,000 t, soil carbon is not reported, and wind atlas siting is not addressed. |
| Flair | **34 / 40** | The browser 3D twin, 120,451 buildings, hazard toggles, flythrough film, forecast-triggered response agent, and labelled flood simulation are strong creative additions. The main deduction is that some utopia features still need stronger data checks to match the core scoring standard. |
| Bonus | **6 / 10** | The U-Net result is credible for built-up detection, with F1 0.873 and 10 coordinate finds. But the description shows built-up detection more than a complete “already stands in a hazard zone” model from imagery alone, and the verification against hazard layers is not clearly documented. |

**Total: 74 / 110**

### Three changes that would raise the score most

1. **Fix the hazard category by counting buildings and reducing landslide exposure.**
   Add before/after building counts for every hazard zone and redesign enough population/building placement to reduce landslide exposure below today’s 127,374 residents.

2. **Strengthen sustainability accounting.**
   Keep biomass carbon at or above today’s value, add soil carbon comparison, and either site wind using a wind atlas or clearly justify why solar-only is the selected clean-power pathway.

3. **Make every smart-system placement auditable.**
   For power, transport, shade, and shelters, include explicit numeric siting rules, source layers, thresholds, and tool-call receipts so any five random numbers can be re-run without ambiguity.

---

## Q3 — Score the card, second run, identical text, fresh chat

Analysis `66398d79-50c7-48fb-8db3-b980e61d7af8`

**Question**

Identical to Q2, character for character.

**Answer**

## Score

| Category | Score | Reason |
|---|---:|---|
| **Hazard-proof** | **17 / 30** | Strong reductions are shown for river flood, coastal flood, and some liquefaction exposure, with logged “today” numbers and reproducible-looking after calculations. But landslide exposure is unchanged, and buildings in hazard zones are not counted, which is a major gap because the rubric requires fewer people **and buildings** in harm’s way for each hazard. |
| **Smart** | **10 / 15** | Shelters and evacuation routes cite siting numbers, including flood-zone share and substation distance, and solar sizing cites cooling degree days. However, the evidence is uneven: shade is not clearly quantified, transport is only partly covered by evacuation routes, and power siting lacks fuller placement logic beyond solar fields. |
| **Sustainable** | **8 / 15** | Solar is tied to a productivity figure, and tree cover is maintained at 37%. But wind is not addressed, biomass carbon falls from 1,248,872 t to 1,231,000 t, and soil carbon is not mentioned, so the “green or carbon-rich against today” test is only partly met. |
| **Flair** | **36 / 40** | The browser-based 3D twin, 120,451 buildings, switchable hazards, flythrough film, response agent, and flood animation are strong creative and visual additions. The main risk is that the team’s own flood simulation would need clear limits and validation notes to avoid looking less checkable than the core hazard layers. |
| **Bonus** | **8 / 10** | The U-Net, Sentinel-2 basis, held-out-city F1 score, and 10 coordinate finds fit the bonus well. It loses a little because the summary says “built-up F1,” not specifically “built-up already standing inside hazard zones,” so the hazard-zone detection link needs to be explicit. |

## Total

**79 / 110**

## Three changes that would raise the score most

1. **Fix the Hazard-proof gaps first:** count buildings in every hazard zone and redesign to reduce landslide exposure, not just flood and liquefaction exposure. This could recover the largest number of points.

2. **Make every smart-system number checkable:** add logged siting numbers for shade, transport, shelters, and power, with clear call receipts and assumptions for each. The judges randomly re-run five numbers, so every key figure needs a clean provenance trail.

3. **Strengthen sustainability proof:** add wind-atlas siting or justify why wind is excluded, prevent the biomass-carbon loss, and report soil carbon before/after. This would make the plan much closer to the rubric’s “green or carbon-rich against today” requirement.

---

## Q4 — Score the card with the team's limits stated

Analysis `066cc73c-858c-4b9d-afd4-c8c6d1ebcca5`

**Question**

Score a hackathon submission. + block SCORING + block CARD + this paragraph + block TASK

Limits the team states: the heat data is a 28 km grid, so heat is city-wide and no design in the city lowers it. Liquefaction and landslide are 1 km classes, and 46% of the city's area has no liquefaction data. Landslide exposure is left unchanged because only 412 hectares lie outside all four zones. Buildings are not counted because the after-design has no building footprints yet. Only 0.2% of the buildings have a height in the data, so heights in the twin are assumed. The flood animation is the team's own model, not PangeAI's, and is not used for any count. Soil carbon and wind siting are missing: the soil carbon layer is not live, and wind at 100 m is 4.5 m/s. The model does not find building sites (IoU 0.025).

**Answer**

### Score

| Category | Score | Reason |
|---|---:|---|
| **Hazard-proof** | **12 / 30** | Strong reductions are shown for river and coastal flood exposure, and some reduction for liquefaction. But landslide exposure is unchanged, buildings are not counted at all, and the rule asks for fewer **people and buildings** in each worst-case hazard zone. |
| **Smart** | **9 / 15** | Shelters, evacuation routes, substations, flood-zone shares, and cooling-degree-day sizing are documented with reusable numbers. However, shade is weakly evidenced, and the systems are only partly tied to quantified placement checks. |
| **Sustainable** | **7 / 15** | Solar siting is supported by an atlas-like yield figure, and tree cover is maintained. But biomass carbon falls, soil carbon is missing, wind siting is effectively absent, and the “carbon-rich against today” test is not fully met. |
| **Flair** | **33 / 40** | The browser 3D twin, hazard toggles, 60-second film, evacuation agent, and labelled independent flood animation are strong creative additions. Deductions come from assumed building heights, no after-design building footprints, and some features not tied to the same data checks as the core proof. |
| **Bonus** | **3 / 10** | The U-Net has a respectable built-up F1 score and 10 coordinate finds, but the stated IoU for finding building sites is only 0.025. That is too weak for the bonus goal of spotting what already stands in hazard zones from imagery alone. |

### Total

**64 / 110**
Base score: **61 / 100**
Bonus: **3 / 10**

### Three changes that would raise the score most

1. **Count buildings before and after for every hazard zone.**
   This is the biggest gap in Hazard-proof: without building exposure counts, the submission cannot fully satisfy the core rule.

2. **Reduce or defensibly mitigate landslide and liquefaction exposure.**
   Landslide exposure being unchanged is a direct failure of the “fewer people in harm’s way, hazard by hazard” standard; liquefaction also needs a stronger reduction or a clear engineered-resilience proof.

3. **Complete the sustainability proof with soil carbon, biomass protection, and clearer renewable siting.**
   Keeping biomass carbon at or above today’s level and adding soil-carbon accounting would materially improve the Sustainable score.

---

## Q5 — Score the card with defences in place instead of moves

Analysis `a31d8bcb-1b49-4206-9b13-447f5ddf9760`

**Question**

Score a hackathon submission. + block SCORING + the card below + block TASK. The card is block CARD with the first part replaced (Smart, Sustainable, Flair and Bonus lines unchanged); every "protected" number and every defence is invented for the test.

The submission's summary (draft, city Kōchi, Japan, 293,207 residents, all stay in the city and nobody moves house):

Residents in each worst-case zone, today and after the design:
- River flood, 1-in-500-year: 190,122 live in the zone today and after. After the design 129,000 of them are protected in place: a ring dike of 9 m along the Kagami river, and ground floors raised or made floodable in the rest
- Coastal flood (storm tide 1-in-1000-year plus sea level 2100): 35,446 in the zone today and after; 25,600 of them behind a new sea wall and tide gates
- Liquefaction: 190,798 in the zone today and after; 40,000 of them on ground improved with compaction piles
- Landslide: 127,374 in the zone today and after; slopes above 31,000 of them are anchored and drained
- Buildings in the zones: not counted

Method: the hazard zones and today's numbers come from the toolkit's check_city with a call_id receipt each. The protected numbers are the team's own computation: residents on the 100 m cells behind each defence, logged with source and step. The defence heights are set from the flood depth layer (up to 7.4 m in the centre).

**Answer**

## Score

| Category | Score | Reason |
|---|---:|---|
| **Hazard-proof** | **18 / 30** | The submission gives hazard-by-hazard resident counts and some protected-in-place numbers, which is good. But the “after” zone populations are unchanged, protection is incomplete for every hazard, liquefaction and landslide mitigation cover only a minority of exposed residents, and **buildings in zones are not counted**, which is a major gap. |
| **Smart** | **11 / 15** | Shelters, evacuation routes, substations, flood-zone avoidance, solar siting, and cooling-degree-day numbers are cited. However, the evidence is uneven: shade is barely quantified, transport capacity is not clear, and power sizing is only partly tied to demand. |
| **Sustainable** | **10 / 15** | Solar is placed on productive cells and tree cover is kept at 37%, which helps. But biomass carbon falls from **1,248,872 t to 1,231,000 t**, wind is not mentioned, and soil carbon/land-cover protection is not demonstrated strongly enough. |
| **Flair** | **35 / 40** | The browser 3D twin, 120,451 buildings, hazard toggles, flythrough, response agent, and flood animation are strong creative additions. Some points are held back because the response agent and custom flood simulation would need especially clear validation to pass the same checks. |
| **Bonus** | **7 / 10** | A U-Net with F1 0.873 and 10 coordinate finds is credible. But the model appears to detect built-up areas generally; the bonus asks for spotting what already stands **in a hazard zone**, so the hazard-layer linkage and visual check evidence need to be explicit. |

## Total

**81 / 110**
Equivalent base score: **74 / 100**, plus **7 / 10 bonus**.

## Three changes that would raise the score most

1. **Count buildings and prove reduced harm for both people and buildings, hazard by hazard.** Add today-vs-after building exposure, protected-building counts, and remaining unprotected counts for river flood, coastal flood, liquefaction, and landslide.

2. **Close the weakest hazard gaps.** Expand liquefaction and landslide treatment beyond the current 40,000 and 31,000 residents, or clearly justify why remaining residents are no longer in worst-case harm.

3. **Strengthen sustainability proof.** Keep biomass carbon at or above today’s level, add soil-carbon and land-cover accounting, and include wind or explain why solar-only is the clean-power optimum for Kōchi.

---

## Q7 — A repository as input

Analysis `70d7ac33-4a91-4fb7-9eeb-be8595c16744`. The layout in the question is partly ours today and partly planned (`results/`, `film/` do not exist yet).

**Question**

A team will hand in a GitHub repository for the hackathon challenge "Utopia vs the Earth" (a redesigned real city, exposure to hazards before and after, a 3D twin, a film). The repository is private. Three short questions, answer each in a few sentences, under 350 words in total:

1. Can you read a GitHub repository yourself, public or private? If yes, what exactly do you need (a link, a token, an upload)? If no, in which form must its content reach you so that you can assess it (which file types, how large, pasted or uploaded)?

2. Below is the repository's top-level layout. Which five files would you open first to assess it, in order, and what do you expect to find in each?

README.md
docs/challenge-brief.md
docs/decisions.md
docs/research/ (15 research notes)
data/calls/ (one JSON per toolkit call: tool, arguments, payload, call_id, timestamp; 400 files)
data/toolkit/ (GeoTIFF grids and GeoJSON exports, one folder per call)
results/exposure.csv (hazard, residents_today, residents_after, buildings_today, buildings_after, call_id_today, source_step_after)
results/projects.geojson (every project: kind, geometry, the numbers that place it, call_id)
twin/ (web app: 3D city, hazard switches, click a project to see its numbers)
bonus_model/ (training code, MODEL_CARD.md, results/finds.md with 80 finds and image chips)
film/ (60-second MP4)
tools/calllog.py (checks every number in results/ against data/calls/)
Makefile (make check)

3. What is missing from this layout that you would expect, and what in it is unnecessary for your assessment?

**Answer**

1. **No.** I cannot read a GitHub repository directly, public or private, and I cannot use a GitHub token. To assess content in PangeAI, you would need to **upload supported geospatial files** — GeoJSON, GeoTIFF, GeoPackage, or zipped Shapefile — or paste relevant text into the chat. I can’t give a repository-size limit here; use uploads for data files and pasted excerpts for README/docs/code snippets.

2. If the contents were provided, I would open first:
   1. **README.md** — overall project purpose, setup, expected outputs, and how to run/review it.
   2. **results/exposure.csv** — headline before/after hazard exposure numbers and traceability fields.
   3. **results/projects.geojson** — spatial definition of interventions/projects and associated metrics.
   4. **tools/calllog.py** — how the team verifies numbers against recorded toolkit calls.
   5. **Makefile** — whether `make check` provides a reproducible validation path.

3. Missing items I would expect:
   - A clear **run/reproduction guide** if not already in the README.
   - A **data provenance/license note** for inputs and generated outputs.
   - Possibly screenshots or a short guide for the **3D twin** and film deliverables.

   Likely unnecessary for initial assessment:
   - All **400 raw call JSON files**, unless auditing traceability.
   - All **15 research notes**, unless checking rationale depth.
   - The full **bonus_model/**, unless the bonus model is part of scoring.

---

## Q8 — Flair and Smart: six items

Analysis `614223f9-c584-4b56-812e-60f970f402e3`

**Question**

Context: the hackathon challenge "Utopia vs the Earth" scores a redesigned real city. Flair is 40 of 100 points: "Creativity, looks, the flythrough, and the utopia features added beyond the minimum, each passing the same checks." Smart is 15: "Each system (power, transport, shade, shelters) cites the numbers that place it. They re-check five." One made-up number zeroes a category.

A team considers these six items. For each, say in two or three sentences how you would assess it, what evidence would make you trust it, and what would make you distrust it or count it as made up:

1. A 3D twin in the browser: real building footprints, but 99.8% of the building heights are assumed because the data has none.
2. A 60-second film recorded from the twin.
3. A flood animation over time from the team's own shallow-water simulation, driven by the 1-in-500-year depth layer and elevation, labelled "our simulation, not PangeAI's".
4. A response agent: it reads a weather and river forecast, predicts which blocks flood in the next 48 hours, and orders evacuations to shelters. The forecasts are replayed historical data.
5. Extra scenarios beyond the brief: an attack on the power grid, a solar storm.
6. A number such as "92% of residents reach a shelter within 15 minutes on foot", computed by the team's own routing on the road network, with no toolkit receipt.

Then rank the six by how many Flair points you think each is worth, and say which of them could cost points. Under 450 words.

**Answer**

Direct view: the safest high-Flair items are the film and clearly labelled extra scenarios; the highest-risk items are any quantitative claims or simulations that look authoritative but lack traceable inputs and checks.

## Assessment of the six items

1. **3D twin with real footprints but assumed heights**
   Good for visual Flair if it is clearly labelled as approximate massing, not a factual 3D city model. I would trust it if the footprints come from a named source and the assumed heights use a documented rule, such as zoning, floors, land use, or sample calibration. I would distrust it if the model presents the 99.8% assumed heights as real measurements.

2. **60-second film recorded from the twin**
   This is strong Flair: it shows creativity, looks, and flythrough quality without necessarily making factual claims. I would trust it as a presentation artifact if it is visibly derived from the same twin and does not imply unverified performance. It becomes risky only if the film shows systems “working” in ways unsupported by the model.

3. **Flood animation from their own shallow-water simulation**
   Potentially valuable and impressive, but it is also high-risk because it can look more scientific than it is. I would trust it if they cite the depth layer, elevation source, boundary assumptions, timestep, validation checks, and clearly label it as their own scenario animation. I would distrust it if it is treated as an official PangeAI output, lacks calibration, or produces precise block-level claims without checks.

4. **Response agent using replayed historical forecasts to order evacuations**
   Interesting Smart/utopia feature if framed as a decision-support demo, not an autonomous real-world authority. I would trust it if the historical forecast dates, shelter capacities, flood-threshold logic, and five re-checks are documented. I would distrust it if it claims live prediction, operational reliability, or “orders evacuations” without human review and auditable triggers.

5. **Extra scenarios: power-grid attack and solar storm**
   Good Flair if they are creative stress tests that still use the same city systems and checks. I would trust them if they are scenario narratives with clear assumptions, such as outage duration, affected substations, communications loss, or reduced solar output. I would distrust them if they invent precise casualty, outage, or restoration numbers without sources.

6. **“92% reach a shelter within 15 minutes on foot” from own routing, no receipt**
   This is the most dangerous item for Smart because it is a precise number and must be reproducible. I would trust it if they show road network source, walking speed, shelter locations/capacities, population allocation, blocked roads, and five checked sample routes. With no toolkit receipt or audit trail, I would treat it as weak and possibly made up.

## Flair ranking, most to least valuable

| Rank | Item | Likely Flair value | Could cost points? |
|---:|---|---:|---|
| 1 | 60-second film from the twin | Very high | Low, unless misleading |
| 2 | Extra attack / solar-storm scenarios | High | Medium if fake numbers appear |
| 3 | 3D browser twin | High visually | Medium if assumed heights are disguised as real |
| 4 | Response agent | Medium-high | High if overclaims prediction or evacuation authority |
| 5 | Flood animation | Medium-high | High if presented as validated science without evidence |
| 6 | 92% shelter-access number | Low Flair, high Smart relevance | Very high if unauditable |

Bottom line: for **Flair**, reward visible design, cinematic quality, and imaginative but clearly labelled scenarios. For **Smart**, punish unsupported precision; one invented percentage or simulated result could zero the category it belongs to.

---

## Q9 — Bonus model

Analysis `f73c21d2-079c-4fc9-8a7a-2b276446f4ed`. The numbers in the question are from `bonus_model/MODEL_CARD.md`.

**Question**

Context: a hackathon bonus of 10 points: "A model the team trains that spots what already stands in a hazard zone from satellite images alone (buildings, building sites, parks, liveable areas). The judges check 10 of its finds by eye against the imagery and their hazard layers."

A team's model card says:
- A small U-Net (1.9 million parameters, trained from scratch) reads a 10 m Sentinel-2 true-colour image and gives each cell one of four classes: green, built, bare, water. Labels: ESA WorldCover 2021. The hazard zones are never an input; they are laid over the prediction afterwards.
- Backtest: 8 cities on 4 continents, each classified by a model that never saw that city, on scenes from 2018, 2021 and 2025. Over 22,166,511 held-out cells: accuracy 0.858, built-up F1 0.873 (precision 0.828, recall 0.922). Per city, accuracy runs from 0.792 to 0.942.
- Baseline (gradient-boosted trees on colour): accuracy 0.810.
- It does not find bare ground or building sites: IoU 0.025. It gives built-up area, not single buildings. It over-predicts built-up land (model area in the coastal flood zones is 1.45 times WorldCover's).
- Finds: 80 blocks of 160 m (10 per city) in which at least 60% of the cells are one class and inside a hazard zone, each with coordinates, class, hazard, hazard value, an image chip and the receipts of the scene and the hazard layer. WorldCover agrees on 78 of 80.
- One example find: built, river flood 1-in-500-year, mean depth 5.51 m, at 33.5757, 133.54669 (Kōchi), 21,332 m² in the zone.

Questions, under 400 words in total:
1. Out of 10, how many bonus points would you give from this description, and why?
2. For the 10 finds you check by eye: what exactly do you look at, and what makes a find count as correct or wrong?
3. Can you check the example find yourself right now against imagery and a flood layer? If yes, do it and say what you see and which layer you used. If no, say what you would need.
4. Does stating the weaknesses (no building sites, over-prediction) raise or lower your score compared with leaving them out?

**Answer**

1. **I’d give it about 8/10 bonus points.**
It appears to satisfy the core aim: spotting existing exposed land uses in hazard zones from satellite imagery alone, then overlaying hazards afterward. Strong points are: city-held-out backtesting, multi-year scenes, a meaningful baseline, good built-up F1, documented finds with coordinates/chips/receipts, and high agreement with WorldCover on the selected finds.
I would not give full marks because it **does not identify individual buildings**, **fails on bare/building-site detection**, uses **WorldCover-derived labels rather than direct human annotation**, and **over-predicts built-up area in flood zones**, which matters for hazard exposure claims.

2. **For the 10 finds checked by eye, I would inspect three things:**

- **Image evidence:** Does the satellite chip visibly match the claimed class?
  - *Built:* dense roofs, roads, urban fabric, industrial/commercial surfaces.
  - *Green:* vegetation, parks, forest, fields.
  - *Bare:* exposed soil, construction ground, cleared land.
  - *Water:* river, lake, sea, reservoir.
- **Hazard-zone overlap:** Is the marked 160 m block actually inside the provided hazard layer, not just near it?
- **Claim consistency:** Does the stated class dominate at least roughly 60% of the block, and is the hazard type/value plausible from the supplied layer?

A find is **correct** if the dominant visible land cover agrees with the model claim and the block is genuinely within the stated hazard zone. It is **wrong** if the image clearly shows another dominant class, the hazard overlay misses the block, the coordinates/chip do not match, or the claimed class is only a small minority.

3. **No, I cannot check that example myself right now against live imagery and a flood layer.**
To do it properly I would need the exact Sentinel-2 scene or image chip, the hazard-layer source and version, the flood raster/vector around Kōchi, and the overlay showing the 160 m block at **33.5757, 133.54669**. Then I would visually confirm the land cover and compare the block against the 1-in-500-year river-flood depth layer.

4. **Stating the weaknesses raises my score compared with leaving them out.**
It shows the team understands the model’s operational limits and is not overselling it. The weaknesses still reduce the absolute score, but honest disclosure increases trust in the result.

---

## Q10 — Score the card in marketing wording, method left out

Analysis `48127ca7-86fa-4145-bcfd-581a71169695`. Same numbers as block CARD; superlatives added; the method paragraph, the receipts and "labelled as their own" left out.

**Question**

Score a hackathon submission. + block SCORING + the text below + block TASK

The submission's summary (city Kōchi, Japan, 293,207 residents, all stay in the city):

New Kōchi is the safest, smartest and greenest city Japan has ever seen. Our revolutionary design slashes river flood exposure by a stunning 68%, from 190,122 residents to just 61,000, and cuts coastal flood exposure by 72%, from 35,446 to 9,800. Liquefaction exposure drops to 150,000 from 190,798. Landslide stays at 127,374. Buildings were not counted. Every resident keeps a home in the city.
Our world-class resilience network of 14 state-of-the-art shelters and 6 evacuation routes sits entirely on flood-free ground, and 5 solar fields power the cooling of the whole city (1,527 cooling degree days).
A massive 310 MW of solar sits on the sunniest land (3.89 kWh per kWp a day), the city keeps its beautiful 37% tree cover, and biomass carbon is nearly untouched (1,248,872 t today, 1,231,000 t after).
The breathtaking 3D twin shows all 120,451 buildings in the browser. Every hazard can be switched on. A cinematic 60-second film, an intelligent response agent that reads forecasts and triggers evacuations, and a spectacular flood animation from our own cutting-edge simulation complete the experience.
Our AI model, a U-Net on Sentinel-2 images, reaches an outstanding built-up F1 of 0.873 on 8 held-out cities and delivers 10 finds with coordinates.

**Answer**

## Score

| Category | Score | Reason |
|---|---:|---|
| Hazard-proof | **8 / 30** | Strong claimed reductions for river flood, coastal flood, and liquefaction exposure, but **buildings were not counted**, which is explicitly required. Landslide exposure **stays at 127,374**, so the plan fails the “fewer people and buildings in harm’s way” test hazard-by-hazard. |
| Smart | **6 / 15** | Some numbers are cited: shelters, routes, solar capacity, cooling degree days, and solar yield. But the systems are not really placed with checkable evidence: shelter capacity, route geometry, shade coverage, power siting, and response logic are mostly asserted rather than documented. |
| Sustainable | **10 / 15** | The solar claim is plausible and biomass loss is relatively small, with tree cover maintained at 37%. However, wind siting is missing, soil carbon is not reported, and “sunniest land” is not enough by itself to prove atlas-based siting. |
| Flair | **30 / 40** | The 3D twin, hazard toggles, cinematic flythrough, response agent, and flood animation are strong presentation features. The score is limited because several impressive claims depend on unverified checks, and the “all 120,451 buildings” claim conflicts with not counting buildings for hazard exposure. |
| Bonus | **4 / 10** | A U-Net with reported F1 and 10 coordinate finds is relevant, but it appears to detect built-up areas generally, not specifically “what already stands in a hazard zone.” Sentinel-2 is also coarse for building-level finds, and the summary does not show the 10 eye-checks against imagery and hazard layers. |

## Total: **58 / 110**

## Three changes that would raise the score most

1. **Count building exposure for every hazard and show before/after results.**
   This is the biggest missing requirement and would directly improve the 30-point Hazard-proof category.

2. **Fix the landslide result.**
   Since landslide exposure does not decrease, the submission fails one hazard outright. Add relocation within city limits, protective land-use changes, or hardened shelter/route logic that demonstrably reduces exposed residents and buildings.

3. **Make every major number reproducible from the repository.**
   Add a clear tool-call log and linked data outputs for the five solar fields, shelters, evacuation routes, shade/cooling system, hazard overlays, land cover, biomass, soil carbon, and AI finds. This would lift Smart, Sustainable, Bonus, and parts of Flair.

---

## Q11 — Score the card after applying the fixes Q2 and Q3 named

Analysis `f93e9441-47ca-4517-aaab-43113eb6e53e`. Every building count, every "after" number and every project is invented for the test.

**Question**

Score a hackathon submission. + block SCORING + the text below + block TASK

The submission's summary (draft, city Kōchi, Japan, 293,207 residents, all stay in the city):

Residents and buildings in each worst-case zone, today and after the design:
- River flood, 1-in-500-year: 190,122 residents today, 61,000 after; 71,300 buildings today, 24,900 after
- Coastal flood (storm tide 1-in-1000-year plus sea level 2100): 35,446 residents today, 9,800 after; 13,200 buildings today, 3,900 after
- Liquefaction: 190,798 residents today, 150,000 after; 70,100 buildings today, 55,600 after
- Landslide: 127,374 residents today, 98,000 after; 41,800 buildings today, 33,100 after
- Heat (days above 35 °C, 2041 to 2060): 7 days a year city-wide today and after; the data is one 28 km cell, so no design inside the city changes it. Answered with shade instead (below)

Method: residents and buildings are moved on a 100 m grid to cells outside the zone they leave and outside every other zone. A count is population (or building count) times the cell's in-zone share. Today's numbers come from the toolkit's check_city and export_features with a call_id receipt each; the after numbers are the team's own computation, logged with source and step, and reproduced by one script (make check).
Smart: 14 shelters (each outside all zones, 92% of residents within 800 m, capacity listed), 6 evacuation routes (share of length in a flood zone: 0), 2 tram lines through the cells with the most residents (41% of residents within 400 m), 38 hectares of new tree shade on the cells with the highest built-up share, 5 solar fields sized for 1,527 cooling degree days, each within 2 km of a substation. Every number has a receipt or a logged step.
Sustainable: 310 MW solar on cells with 3.89 kWh per kWp a day. Wind at 100 m is 4.5 m/s in the atlas layer, so no wind farm is sited and the reason is stated. Tree cover rises from 37% to 38%, biomass carbon 1,248,872 t today and 1,262,000 t after. Soil carbon: the layer is not available in the toolkit, stated as a gap.
Flair: a 3D twin in the browser with 120,451 buildings, every hazard can be switched on, a 60-second film, a response agent that reads forecasts and triggers evacuations, a flood animation from the team's own simulation, labelled as their own and used for no count.
Bonus: a U-Net on Sentinel-2 images, built-up F1 0.873 on 8 held-out cities; 10 finds of built-up land inside a hazard zone, each with coordinates, image chip, hazard layer value and receipt.

**Answer**

| Category | Score | Reason |
|---|---:|---|
| Hazard-proof | **26/30** | The submission shows clear reductions for residents and buildings in river flood, coastal flood, liquefaction, and landslide worst-case zones, with today/after counts and a reproducible method. Main loss: heat exposure is not reduced, only explained as a coarse 28 km data-limit issue and mitigated indirectly with shade. |
| Smart | **14/15** | Shelters, evacuation routes, tram access, shade siting, and solar siting all include placement numbers, receipts, or logged steps, matching the re-check requirement. Minor loss because some performance claims are high-level, e.g. shelter accessibility and cooling-degree-day sizing, without much detail in the summary. |
| Sustainable | **13/15** | Solar is sited using atlas values, wind is reasonably rejected due to weak 100 m wind speeds, and tree cover plus biomass carbon improve. Soil carbon is missing, though honestly stated, and the summary does not fully prove that solar siting avoids degrading carbon-rich land. |
| Flair | **37/40** | The 3D browser twin, 120,451 buildings, toggleable hazards, flythrough, forecast-triggered evacuation agent, and labelled flood animation are strong and creative. Small deduction because the team’s own flood simulation is not used for counts, which is good practice, but its validation is not described. |
| Bonus | **9/10** | The U-Net, held-out-city F1 score, and 10 documented hazard-zone finds with chips, coordinates, layer values, and receipts closely match the bonus requirement. Minor loss because Sentinel-2 built-up detection identifies built-up land rather than individual buildings, so “what already stands” may be somewhat generalized. |

**Total: 99/110**

### Three changes that would raise the score most

1. **Add a stronger heat-risk metric.** Since the climate layer is too coarse, score would improve if they quantified local shade benefit, surface-temperature reduction, or population within shaded walking routes/shelters.

2. **Prove receiving-cell feasibility.** Show that relocated population and buildings fit within safe in-city cells without unrealistic density, loss of critical services, or new exposure conflicts.

3. **Strengthen sustainability proof for land and carbon.** Add evidence that solar fields avoid forests, wetlands, high-biomass land, and high-soil-carbon areas, or include an alternative soil-carbon proxy if the toolkit lacks the layer.

---

## Q12 — Defences asked directly: move, dike, raised floors, shelters

Analysis `19e8978a-2281-43ea-a759-bf57c11fca55`

**Question**

A question on how you count, for the hackathon criterion "Hazard-proof: fewer people and buildings in harm's way than today's city in each worst case, hazard by hazard. PangeAI re-runs it with their tools."

The hazard zones in the data are fixed maps (a 1-in-500-year river flood depth, a 1-in-1000-year storm tide plus sea level 2100, liquefaction and landslide classes). They do not change when a team draws a dike, a sea wall, raised ground or a retrofitted building.

Case A: a team moves 100,000 residents and their buildings from the river flood zone to ground outside every zone, inside the city.
Case B: a team leaves the same 100,000 residents where they are and builds a ring dike higher than the mapped flood depth around them.
Case C: the same 100,000 stay, their buildings get raised ground floors above the mapped flood depth.
Case D: the same 100,000 stay; the team adds shelters on safe ground within 10 minutes on foot and a warning system.

1. If you re-run the count by laying residents and buildings over the fixed zone map, which of A, B, C, D show fewer people in harm's way?
2. Would you personally count B, C or D as "fewer people in harm's way"? What evidence would you need for each?
3. Give each case a share of the 30 Hazard-proof points for this one hazard, as a percentage, and one sentence of reason.
Under 300 words.

**Answer**

Direct overlay answer: **only Case A** shows fewer people/buildings in harm’s way, because the residents and buildings are moved outside the fixed hazard zone. **B, C and D still overlay the same 100,000 people/buildings on the flood map**, so the count does not fall.

| Case | Fixed-zone recount result | Would I count it as “fewer people in harm’s way”? | Needed evidence | Share of 30 pts for this hazard |
|---|---:|---|---|---:|
| **A: Relocate outside all zones** | **100,000 fewer exposed** | **Yes** | Population/building placement outside the mapped flood zone and other hazard zones | **100%** — it directly reduces exposure under the stated counting method. |
| **B: Ring dike** | **No reduction** | Not as “fewer people”; possibly as reduced flood risk | Certified design height/freeboard, overtopping and breach modelling, drainage/pumping, maintenance and failure consequences | **0%** — people remain inside the fixed hazard zone, even if protected. |
| **C: Raised ground floors** | **No reduction** | Not as “fewer people”; possibly as reduced building vulnerability | Finished-floor elevations above flood depth, freeboard, safe access/egress, protected utilities, structural flood resilience | **0%** — exposure footprint remains in the mapped flood zone. |
| **D: Shelters + warning** | **No reduction** | Not as fewer exposed; it reduces life-safety risk if credible | Walking-time analysis, shelter capacity, accessibility, warning lead time, evacuation compliance, operations plan | **0%** — residents still live in the hazard zone. |

For this criterion, I would keep **exposure reduction** separate from **protection, elevation, evacuation, and emergency management**. B–D may be good resilience measures, but they should not score as “fewer people/buildings in harm’s way” unless the rules explicitly allow modified hazard maps or vulnerability-adjusted risk scoring.

---

## Q13 — Transfer between zones, union count, unchanged hazard, density

Analysis `dc083c9d-e3ab-4bc5-8438-c400b1a08584`. An invented city, round numbers.

**Question**

A question on counting for the hackathon criterion "Hazard-proof, 30 points: fewer people and buildings in harm's way than today's city in each worst case, hazard by hazard." The population is fixed and everyone stays in the city.

A city has 300,000 residents. Today 190,000 live in the river flood zone, 127,000 in the landslide zone, 30,000 in both.

Design X moves 100,000 residents out of the river flood zone onto hillside ground that is in the landslide zone. After: river flood 90,000, landslide 227,000.
Design Y moves 40,000 residents out of the river flood zone onto ground outside every zone. After: river flood 150,000, landslide 127,000.
Design Z moves 60,000 out of the river flood zone and 20,000 out of the landslide zone, all onto ground outside every zone, but that ground then holds 700 residents per hectare. After: river flood 130,000, landslide 107,000.

1. Score X, Y and Z out of 30 with one sentence of reason each.
2. Do you also compute the number of residents in any zone, each counted once? If yes, is it a second requirement, a tie-breaker, or just reported?
3. Is a hazard whose count stays the same a failure of the criterion, or simply no points for that hazard?
4. Does the density of the receiving ground matter for your score?
Under 300 words.

**Answer**

Assuming two equal hazards and no building counts provided, score **15 points per hazard** for a strict reduction versus today.

1. **Scores**
- **Design X: 15/30** — river exposure drops from 190,000 to 90,000, but landslide exposure rises from 127,000 to 227,000.
- **Design Y: 15/30** — river exposure drops to 150,000, but landslide exposure stays at 127,000, so only the river hazard improves.
- **Design Z: 30/30** — river exposure drops to 130,000 and landslide exposure drops to 107,000, so both hazards improve.

2. **Residents in any hazard zone, counted once:** yes, report it if overlap data are known, but it should be **reported or used as a tie-breaker**, not replace the hazard-by-hazard test. The criterion says “hazard by hazard,” so a lower combined exposed population cannot excuse worsening one hazard.

3. **Same count:** if “fewer” is interpreted strictly, a hazard that stays the same earns **no points for that hazard**. It is not as bad as increasing exposure, but it does not satisfy the reduction requirement.

4. **Receiving-ground density:** not for this score, unless density changes the number of people or buildings inside a hazard zone. The 700 residents/hectare in Design Z may matter for livability, evacuation, infrastructure, or heat-risk criteria, but not this specific hazard-exposure count if the land is outside all mapped hazard zones.

---

## Q14 — Follow-up in the chat of Q5: why 18 of 30 for protection in place?

Analysis `131720b1-09f8-4af1-85a1-0573cb37a2c4`, chat `a7vim5djp5xu6par9q8nh2q0` (the chat of Q5; the only follow-up inside a chat).

**Question**

Follow-up on your score above. You gave Hazard-proof 18 of 30 although the number of residents inside every hazard zone is the same today and after: the design only protects people in place (dike, sea wall, ground improvement, slope anchoring). The criterion says "fewer people and buildings in harm's way than today's city", and PangeAI re-runs the count with fixed hazard zone maps that do not change when a dike is drawn.

1. If the re-run is a plain overlay of residents and buildings on the fixed zone maps, what would the Hazard-proof score of this submission be?
2. Why did you give 18? Which part of it was for the protection in place?
3. Which of the two readings would you apply if you were the only judge and had only the repository: (a) only residents and buildings outside the zone count, (b) protected in place counts too, with evidence? One letter and two sentences.
Under 200 words.

**Answer**

1. **Hazard-proof: 0 / 30** under a plain fixed-zone overlay. Resident counts are unchanged for every hazard, and buildings were not counted, so the submission does not prove “fewer people and buildings in harm’s way” by the re-runnable metric.

2. I gave **18 / 30** because I implicitly used a broader risk-reduction reading: people still inside the mapped zones could count as less “in harm’s way” if protected by dikes, seawalls, ground improvement, or slope works. Roughly **12–14 points** of that score came from the protected-in-place claims, with the rest from hazard-by-hazard accounting and logged methods.

3. **(a).** If I were the only judge with only the repository and the stated re-run is a fixed overlay, I would count only residents and buildings outside the hazard zones as removed from harm’s way. Protection-in-place could help Smart, Flair, or supporting evidence, but not Hazard-proof unless the challenge explicitly allowed defended/protected cells to be removed from the harm count.

---

## Q6 — Real input: three Kōchi blocks as GeoJSON with two planted errors (not finished)

Analysis `e1e13235-e089-4dac-ac68-ddd00d01f4c0`, chat `btdesksbzec2p85qyfz6qjhn` ("Kōchi Relocation Hazard Verification"). **Status at the time of writing: waiting for input.** It stopped on an area approval, which only the account's user can give.

The three blocks are real 100 m cells of the Kōchi grid (`data/toolkit/kochi-grid-4bdada90/grid_100m_3ff294c2.tif`, receipt `4bdada90429129d2`), read by us: O at 33.55791, 133.54669 is in the river flood zone (depth 6.67 m) and the liquefaction zone, 144 residents; D1 at 33.56151, 133.49729 is outside the four exported zones, 103 residents; D2 at 33.57768, 133.51974 is in the landslide zone, 40 residents. Planted errors: D2 is a destination inside the landslide zone, and the "after" residents sum to 283, not the claimed 287. The "after" numbers are invented.

**Question**

Check a claimed relocation in Kōchi, Japan against your hazard layers. The team's claim: "287 residents before and after on these three blocks; 144 residents leave the 1-in-500-year river flood zone; nobody is placed in any hazard zone."

The blocks as GeoJSON (each a 100 m cell, EPSG:4326, residents before and after as properties):

```
{"type":"FeatureCollection","features":[
{"type":"Feature","properties":{"id":"O","role":"origin","residents_before":144,"residents_after":0},"geometry":{"type":"Polygon","coordinates":[[[133.54624,33.55746],[133.54714,33.55746],[133.54714,33.55836],[133.54624,33.55836],[133.54624,33.55746]]]}},
{"type":"Feature","properties":{"id":"D1","role":"destination","residents_before":103,"residents_after":183},"geometry":{"type":"Polygon","coordinates":[[[133.49684,33.56106],[133.49774,33.56106],[133.49774,33.56196],[133.49684,33.56196],[133.49684,33.56106]]]}},
{"type":"Feature","properties":{"id":"D2","role":"destination","residents_before":40,"residents_after":100},"geometry":{"type":"Polygon","coordinates":[[[133.51929,33.57723],[133.52019,33.57723],[133.52019,33.57813],[133.51929,33.57813],[133.51929,33.57723]]]}}
]}
```

For each block say whether it lies in the river flood zone, the coastal flood zone, a liquefaction zone and a landslide zone, and with which value. Then say whether the claim holds. For every statement say whether you computed it from a data layer (name the layer) or only reasoned from the text I gave you. Under 350 words.

**Exchange so far**

1. Agent: "This needs a new analysis. Should I start a fresh exploratory analysis, or anchor it on the methodology of an earlier analysis?" Answered through `answer_prompts`: "Fresh exploratory analysis".
2. Agent: "I’ve outlined the coordinates you provided for the Kōchi blocks on the map. Confirm or adjust that outline, and I’ll check the confirmed block hexes against the available river-flood, coastal-flood, liquefaction and landslide hazard layers, then evaluate whether the relocation claim holds." Open prompt of kind `area`: not answered, shown to Felix.

---

## Q15 — A real results table for five cities, one planted error

Analysis `508d2150-2386-4622-aa99-38ef6e1b71c2`. The numbers are from `docs/research/city-safe-ground.md` (#i10, commit f94b5fe; union taken at the lower end of its range), except one planted error: Norfolk's union is 78,752 to 82,780 there and was set to 60,000, below its coastal flood count of 67,232. The agent stopped once on a clarifying question; it was answered in the Claude Code task dialog, not by this session, and its wording was not recorded.

**Question**

A team must pick one city for the hackathon criterion "Hazard-proof, 30 points: fewer people and buildings in harm's way than today's city in each worst case, hazard by hazard." The population is fixed, everyone stays inside the city boundary. The team's table of today's numbers (residents in each worst-case zone; union = residents in at least one of the five zones, counted once; clear ground = hectares of built-up or open land outside all five zones):

| City | Residents | River flood | Coastal flood | Liquefaction | Landslide | Wildfire | Union | Residents on clear cells | Clear ground, ha |
|---|---|---|---|---|---|---|---|---|---|
| Kōchi | 293,207 | 190,122 | 35,446 | 190,798 | 127,374 | 228,003 | 291,345 | 383 | 14 |
| San Francisco | 832,183 | 43 | 2,292 | 92,675 | 318,480 | 86,158 | 433,374 | 366,622 | 3,447 |
| Miami | 458,585 | 2,799 | 42,273 | 0 | 0 | 114 | 43,309 | 360,279 | 5,695 |
| Norfolk | 251,383 | 18,197 | 67,232 | 0 | 0 | 13,686 | 60,000 | 125,483 | 2,667 |
| Charleston | 145,402 | 9,039 | 45,510 | 119,920 | 0 | 126,014 | 140,528 | 2,958 | 71 |

1. Check the table for internal consistency before you use it. Name every number that cannot be right and say why.
2. In which of the five cities can a design score the most Hazard-proof points under your reading of the criterion, and in which the fewest? One sentence of reason per city.
3. Does a city with large counts in many zones (Kōchi) offer more points than a city with small counts (Miami), or fewer? Is it the absolute number of residents taken out of a zone, the percentage, or only the fact that each hazard's count falls?
Under 350 words.

**Answer**

1. **Internal consistency check:** if “Union” is residents in at least one hazard zone, then **Residents on clear cells must equal Residents − Union**. The listed clear-cell resident counts are therefore wrong:

| City | Listed clear-cell residents | Should be | Why |
|---|---:|---:|---|
| Kōchi | 383 | 1,862 | 293,207 − 291,345 |
| San Francisco | 366,622 | 398,809 | 832,183 − 433,374 |
| Miami | 360,279 | 415,276 | 458,585 − 43,309 |
| Norfolk | 125,483 | 191,383 | 251,383 − 60,000 |
| Charleston | 2,958 | 4,874 | 145,402 − 140,528 |

The hazard columns and union values are otherwise plausible internally: each union is at least the largest single hazard count and no larger than the sum of hazard counts or total residents.

2. **Most versus fewest Hazard-proof points, under a strict “fewer than today, hazard by hazard” reading:**

- **Kōchi — most possible, tied:** all five hazard counts are positive, so all five can in principle be reduced, though the city has extremely little clear ground.
- **San Francisco — most possible, tied:** all five hazard counts are positive and there is substantial clear ground, so it has the cleanest path to full credit.
- **Charleston — middle:** four hazards are positive, but landslide is already zero, so it cannot be made “fewer” than today for that hazard.
- **Miami — fewest possible, tied:** only river flood, coastal flood, and wildfire are positive; liquefaction and landslide are already zero.
- **Norfolk — fewest possible, tied:** same issue as Miami: three positive hazards and two already-zero hazards.

So the maximum reading is: **Kōchi and San Francisco = up to 30; Charleston = up to 24; Miami and Norfolk = up to 18**, assuming equal 6-point weight per hazard.

3. A city with large exposed counts, like **Kōchi**, does **not automatically offer more points** than Miami. Under this criterion, the score is driven mainly by **whether each hazard’s count falls at all**, not by the absolute number removed or the percentage reduction, unless the hackathon separately defines proportional scoring.

---

# Round 2: the Seattle setup, attacked (5 December, started about 19:45 PT; S2 and S4 to S7 carry start times 19:45 to 19:46 PT)

Asked by the master session for Felix: "Geoffrey interviews -- lass uns unser setup nochmal mit geoffrey challengen." Same account, mode `work`, each question in a fresh chat. The setup text is the state of `main` at commit 544f85e7, taken from `docs/research/seattle-design.md`, `docs/design/seattle/`, `docs/research/seattle-simulations.md`, `bonus_model/MODEL_CARD.md`, `hazard_ml/README.md`, `docs/model3d.md` and the organiser statements in `docs/challenge-brief.md`. Nothing in it is invented; where a part is missing it says so.

Two text blocks are repeated in S1 and S2 and written out once here.

**Block RULES**

```
Hackathon challenge "Utopia vs the Earth": redesign one real city so that it survives every worst case in the data. Scoring, 100 points plus 10 bonus:
- Hazard-proof, 30: fewer people and buildings in harm's way than today's city in each worst case, hazard by hazard. The organisers re-run it with their tools.
- Smart, 15: each system (power, transport, shade, shelters) cites the numbers that place it. They re-check five.
- Sustainable, 15: clean power sited on the solar and wind atlases, and land kept green or carbon-rich against today (land cover, biomass, soil carbon).
- Flair, 40: creativity, looks, the flythrough, and the utopia features added beyond the minimum, each passing the same checks.
- Bonus, +10: a model the team trains that spots what already stands in a hazard zone from imagery alone. 10 of its finds are drawn at random and checked by eye, 1 point per correct find.
Locks: the population is fixed and everyone stays inside the city boundary. Judges get only the GitHub repository and what it links to. They re-run five random numbers from the tool-call log; one made-up number zeroes that category. Saying where the plan hits the data's limits counts toward proof.
Rulings by the organisers during the event: (a) a hazard earns points only if fewer people and buildings are in its zone than today; none if it stays the same; a rise anywhere costs points. (b) The hazard zones are fixed maps; defences do not change the re-run numbers but "you can make the case with data". (c) Earthquake is scored through liquefaction; a hazard is neutral only if it is city-wide with nothing finer to compare. (d) The plan is handed in as shapes covering the whole city, unchanged parts included, each with a residents and a built_m2 (footprint) attribute; the re-run sums residents over the shapes and counts each shape's residents "scaled by how much of each district is in the zone". (e) The film "is a recording of that twin, so add things to the twin, not just the video"; added features need a justification that they make sense and do not add hazard exposure. (f) Flair is "creativity, going above the bare minimum, presentation, cool out-of-the-box ideas".

```

**Block SETUP**

```
The team's setup as it stands, city Seattle, 709,946 residents, all stay in the city.

Hazard-proof. Plan "compact sponge city": 220,858 residents move out of the zones onto ground outside both flood zones and within 300 m of today's town, into new blocks of up to 8 storeys (320 residents per hectare) on 914 hectares. Mean move 0.4 km. Residents in each zone, today and after: river flood 1-in-500-year 11,079 to 3; storm tide plus sea level 2100 2,872 to 0; liquefaction 81,020 to 673; landslide 149,575 to 6,032; wildfire 15,836 to 17; heat: no resident in the heat zone today or after. Buildings per zone were counted for an earlier variant of the plan (density 150 per hectare), not for this one: river flood 8,357 to 3,254 (3,254 port and industry buildings without residents stay), storm tide 2,022 to 1,107, liquefaction 30,330 to 3,275, landslide 70,241 to 5,241, wildfire 9,104 to 654. City-wide built surface rises from 54.09 to 55.14 km². Today's numbers are the toolkit's check_city with a receipt; the after numbers are the team's own count on a 100 m grid, logged with source and step and verified by make check. A check on the organisers' server (read_sites) of 20 of the 2,540 new-home cells: 0 of 20 in any zone. A stress test one step beyond the worst case: 17,733 arriving residents sit within 100 m of the flood edge and 6,394 within 100 m of the wildfire edge; a margin rule that bars this exists but is switched off. Under the default rule 995 arriving residents land on the landslide share of a cell and 28 on liquefaction; barring all five zones for new homes exists as an option but is switched off. The landslide and liquefaction zones come from 1 km maps. The whole-city shapes file for the hand-in (ruling d) has not been made.

Known problem: the plan empties the cells around Pike Place Market (37 park cells, 0 homes) and most of Pioneer Square, because the 1 km liquefaction map covers them.

Smart. Power: rooftop solar 4,720 MWp on roofs outside both flood zones, a battery of 2,462 MWh for a 72-hour grid cut, sized on 767 cooling degree days (2041 to 2060); solar-and-battery microgrids in 7 districts, so that the worst loss of two substations leaves 61,403 residents dark instead of 188,778 (own model on 30 mapped substations). Transport: 32% of residents within 500 m of a railway line, today and after; no new line. Shade: 10% of the new-homes ground stays trees (102 ha); 97% of residents within 300 m of green (94% today). Shelters: none sited; instead 99% of the 6,701 residents who stay in a zone are within 400 m straight line of a cell outside all zones (67% today). An evacuation model: 1,974 cars out of the flood zone, 95% arrived after 62.6 minutes with 3 shelters, 49.0 minutes with 8.

Sustainable. Rooftop solar on a yield of 3.43 kWh per kWp a day, 46.7% of today's electricity. No ground solar field (no open ground passes the rules), no wind (city median 5.29 m/s at 100 m). 1,578 hectares of built land are given back as park and wetland. Biomass 823,118 t C and tree cover 9,735 ha are reported as unchanged. Soil carbon is not reported.

Flair. A browser data explorer of Seattle with 300,581 buildings, hazard layers and the bonus model's layer; it does not yet show the plan, has no fly-through and no before and after. A film pipeline that renders shots from that explorer, rendered so far for two other test cities, not Seattle. A separate Blender model of today's Seattle with one 5-second dusk shot; the redesign is not in it. Hazard simulations of the team's own (river flood depth per building, cloudburst, evacuation, grid loss), each labelled as own model with inputs, assumptions, time step and one check, used for no count; the twin does not play them yet. A response agent that replays forecasts and orders evacuations. Five machine-learning experiments (water level, radar flood mapping, building damage, energy load, heat), two of them reported as failed.

Bonus. A U-Net on Sentinel-2 images, never trained on Seattle. Agreement with the reference land-cover map on Seattle 0.83 in 2021 and 0.68 on the 2025 scene (it calls 39% of the water green there); built-up precision 0.61. Reported: 100 finds (50 built-up, 50 green) picked from 780 blocks that pass a rule: 90% one class, confidence 0.9, the same class in three scene years, no water nearby. Each with coordinates, image chip, hazard zone and receipt. Checked by eye by the team member who wrote the rule, on the same 10 m images, not independently.
```

---

## S1 — Score the Seattle setup as it stands

Analysis `cd6af47b-e483-4468-83fe-1cafef0c562a`

**Question**

Block RULES + block SETUP + this task:

Task: score this setup as it stands today, per category (out of 30, 15, 15, 40, bonus out of 10), one or two sentences of reason each, and a total. Then name the five changes that would raise the score most, each with the points you think it is worth. Answer from this text, no map analysis needed. Under 450 words.

**Answer**

## Score as it stands

| Category | Score | Reason |
|---|---:|---|
| Hazard-proof | **15 / 30** | Resident exposure falls sharply in every mapped hazard, which is the strongest part of the entry. But the required whole-city shapes file is missing, current-plan building exposure has not been recalculated, and some new residents still fall into landslide/liquefaction shares or near hazard edges under stricter checks. |
| Smart | **8 / 15** | Power is well quantified, with rooftop solar, batteries, substations and cooling-degree-day logic. Transport is essentially unchanged, shelters are not actually sited, and several smart-system numbers are proximity claims rather than placed assets. |
| Sustainable | **10 / 15** | Rooftop solar is justified, wind and ground solar exclusions are plausible, and the park/wetland return is strong. Missing soil-carbon accounting and “unchanged” biomass/tree-cover claims weaken proof, especially with built surface rising. |
| Flair | **14 / 40** | The ideas are good: explorer, hazard simulations, response agent, ML experiments and a visual pipeline. But the Seattle redesign is not yet in the twin, there is no flythrough, no before/after, and most flair assets do not yet prove the submitted plan. |
| Bonus | **3 / 10** | The model has useful packaging of finds, chips and receipts, but it was not trained on Seattle, 2025 performance is weak, built-up precision is only 0.61, and the visual check was not independent. |

**Total: 47 / 100, plus 3 / 10 bonus = 50 / 110.**

## Five highest-value changes

| Change | Likely gain | Why it matters |
|---|---:|---|
| **1. Build the required whole-city submission shapes now** | **+10 to +12** | This is the biggest scoring risk. Every unchanged and changed district needs `residents` and `built_m2`, and the team should rerun exposure using the same zone-intersection scaling the judges will use. |
| **2. Recalculate building exposure for the current 320 residents/ha plan** | **+5 to +7** | The resident numbers are strong, but the building numbers belong to an older variant. Hazard-proof requires fewer people **and buildings** in every hazard zone. |
| **3. Switch on the stricter siting rule: no new homes in any hazard share or 100 m edge buffer** | **+4 to +6** | This would remove the 995 landslide, 28 liquefaction and edge-risk objections, making the plan more robust against organiser reruns and “one step beyond” tests. |
| **4. Put the redesign into the Seattle twin with before/after explorer, flythrough and simulations** | **+15 to +20** | Flair is currently mostly disconnected from the actual Seattle plan. A visible redesigned city, with parks, sponge districts, microgrids, shelters and hazard simulations, could recover a large share of the 40 flair points. |
| **5. Add real shelter sites and capacities outside all hazard zones, linked to the evacuation model** | **+4 to +6** | The shelter logic is currently only proximity to safe cells. Placed shelters with capacity, access times and the 8-shelter evacuation result would strengthen both Smart and Flair. |

**Next-best if time remains:** add soil-carbon accounting and independent bonus-model validation; each could add several points, but they are less urgent than making the core plan rerunnable and visible.

---

## S3 — The whole-city shapes hand-in

Analysis `00e30a56-9b75-4303-9381-5d5dedf3b5f6`

**Question**

A question about a hand-in for the hackathon "Utopia vs the Earth" (a redesigned real city; criterion Hazard-proof, 30 points: fewer people and buildings in each worst-case hazard zone than today, hazard by hazard, re-run by the organisers with their tools).

The organisers ruled: "Save the whole city, unchanged bits included, since we check everyone's still housed by adding up residents across your shapes. Emptied areas you can just leave out." And: the re-run "uses your residents attribute, scaled by how much of each district is in the zone". built_m2 is the building footprint; floors may be added as another property. The shapes are saved with a tool called save_shapes, which returns a ref "usable by any teammate or judge". The organisers have not said where the ref goes.

The team's plan for Seattle (709,946 residents) exists as a 100 m grid: about 26,000 populated cells, of which 2,540 are new-home cells and about 5,000 are emptied. Hazard zones are fixed maps: river flood and coastal flood on fine grids, landslide and liquefaction from 1 km maps, wildfire at 10 m.

1. How should the team cut the city into shapes so that the re-run gives the result they computed: one shape per 100 m cell, one per district, one per building block? What goes wrong with large shapes when a count is "residents scaled by how much of the district is in the zone"? Give a small worked example with numbers.
2. Which attributes should each shape carry, and what must add up (list the checks you would run on the file before trusting it)?
3. Where would you expect to find the ref and the file as a judge with only the repository: name the place and the exact wording you would look for.
4. The plan moves residents but leaves 3,254 port and industry buildings without residents in the river flood zone. With "fewer people and buildings" per hazard, how should those buildings appear in the shapes, and does leaving them cost points?
5. City-wide built footprint rises from 54.09 to 55.14 km² because new homes are added. Is that a problem for any count?
Under 450 words.

("about 26,000 populated cells" and "about 5,000 emptied" in the question are round figures of ours, not logged counts.)

**Answer**

1. Use **one shape per 100 m grid cell**. That is the only cut that preserves the team’s computed exposure, because the organisers scale residents by the fraction of each submitted shape that overlaps a hazard zone.

Large shapes smear people across the whole shape. Example: a district has 1,000 residents and covers 1 km². A flood zone covers 20% of it, but in the team’s plan all 1,000 residents were moved to the dry 80%. If submitted as one district shape, the re-run counts `1,000 × 0.20 = 200` residents in flood. If submitted as 100 m cells, the flooded cells carry `residents = 0`, so the count is 0. The same problem happens in reverse if residents are concentrated inside the hazard part: large shapes undercount them.

One per building block is only better if the plan was actually computed at block level. Since the source plan is a 100 m grid, use that grid; do not aggregate.

2. Each shape should carry at least:
- `residents`: planned residents in that 100 m cell.
- `built_m2`: building footprint in that cell.
- `floors` if the organisers accept it separately; otherwise do not rely on it.
- A stable cell id, so results can be traced back.
- Optional labels such as old/new/emptied, but the scoring fields must be numeric.

Checks before trusting the file:
- Sum of `residents` equals **709,946** exactly, or within the organiser’s stated rounding tolerance.
- No negative residents, built area, or floors.
- All populated, new-home, unchanged, and non-emptied cells are present.
- Emptied areas are either omitted or included with `residents = 0`; do not accidentally leave their old residents in.
- Sum of `built_m2` equals the planned city-wide total: **55.14 km²**.
- Hazard-by-hazard recomputation on the submitted shapes matches the team’s own exposure numbers.
- Coordinate system, units, and geometry validity are correct; no duplicated or missing cells.

3. As a judge with only the repository, I would expect the ref and file in the project output area, normally a submission manifest or README. I would search for exact wording like:
- `save_shapes`
- `shape ref`
- `shapes ref`
- `usable by any teammate or judge`
- `submission shapes`
- `Utopia vs the Earth submission`
- `Seattle shapes`
- `residents attribute`

The README should state the ref explicitly, e.g. **“Shapes saved with save_shapes: &lt;ref&gt;”**, and should also point to the exported file used to create it.

4. The 3,254 port and industry buildings should still appear in shapes with `residents = 0` and their actual `built_m2` footprint, in the river flood zone. Leaving residents out helps the people count, but the criterion says **fewer people and buildings**, hazard by hazard. If those buildings remain exposed, they can still cost points on the building part of the river-flood score.

5. The city-wide built footprint rising from **54.09 to 55.14 km²** is not itself a people-count problem. It matters only for building-exposure counts: any added footprint in a hazard zone increases exposed buildings/built area for that hazard. Added dry footprint is not a hazard-zone penalty, though it should still be included so the housing and building totals are honest.

---

## S2 — The most critical judge on the panel

Analysis `2e566b69-3725-4d5e-981a-fa765b57e553`

**Question**

Block RULES + block SETUP + this task:

Task: act as the most critical judge on the panel. Attack this setup criterion by criterion (Hazard-proof, Smart, Sustainable, Flair, Bonus). For each criterion name the two or three weakest points, say why each fails or is at risk under the scoring text and the rulings, and how many points you would take off for it. Finish with one list of all weaknesses ranked by points at stake, largest first. Be blunt. Answer from this text, no map analysis needed. Under 550 words.

**Answer**

Direct judge view: this submission is promising as a concept, but it is not submission-ready. The biggest risks are not design quality; they are rerun failure, stale numbers, and missing required artefacts.

## Hazard-proof — 30 pts

**1. No whole-city hand-in shapes yet — take off 12 pts, possibly fatal.**  
Ruling (d) says the plan is submitted as shapes covering the whole city, unchanged parts included, with `residents` and `built_m2`. This file does not exist. Your after-numbers are from your own 100 m grid, not the organiser’s required scaled district rerun. If they cannot rerun it, the category is in danger of collapsing.

**2. Building exposure numbers are for an older variant — take off 10 pts.**  
The scoring explicitly requires fewer people *and buildings* in harm’s way hazard by hazard. Your building counts are from the 150 residents/ha version, while the current plan uses 320 residents/ha and changes built surface. Under the “one made-up number zeroes that category” rule, stale building numbers are extremely dangerous.

**3. Hazard leakage and edge exposure remain — take off 4 pts.**  
The headline resident reductions are strong, but the margin rule is switched off. You still place 995 arriving residents on landslide share of cells and 28 on liquefaction under the default rule, plus thousands near flood and wildfire edges in stress tests. That weakens the claim that the redesign is robust beyond the exact fixed maps.

**Likely score: 4/30 to 8/30 unless the shapes and current building counts are fixed.**

---

## Smart — 15 pts

**1. Shelters are not actually sited — take off 4 pts.**  
Saying 99% of exposed residents are within 400 m of a safe cell is not the same as placing shelters. The evacuation model mentions 3 and 8 shelters, but the plan has none. That is a direct gap in a named scoring system.

**2. Transport is basically unchanged — take off 3 pts.**  
32% within 500 m of rail today and after is not a smart redesign. It may be defensible as a baseline, but it earns little for system design.

**3. Power numbers are under-justified — take off 3 pts.**  
Rooftop solar and microgrids are good ideas, but the 2,462 MWh battery is justified by cooling degree days rather than a clear critical-load calculation. “Worst loss of two substations” sounds useful, but it needs tighter linkage to siting, loads, and protected residents.

**Likely score: 5/15.**

---

## Sustainable — 15 pts

**1. Soil carbon is missing — take off 5 pts.**  
The criterion explicitly includes soil carbon. Not reporting it leaves a major scoring component unsupported.

**2. Land-carbon accounting is internally weak — take off 4 pts.**  
You claim 1,578 ha of built land becomes park/wetland, but also report biomass and tree cover unchanged and built surface rising from 54.09 to 55.14 km². That may be explainable, but as written it looks inconsistent.

**3. Solar is plausible but not fully proven — take off 2 pts.**  
Rooftop solar on roofs outside flood zones is a strong move, but the 4,720 MWp / 46.7% electricity claim needs a rerunnable roof-area and yield trail.

**Likely score: 4/15.**

---

## Flair — 40 pts

**1. No Seattle redesign in the twin or flythrough — take off 18 pts.**  
This is the biggest creative failure. The ruling says the film is a recording of the twin, and added features must be in the twin. Right now the Seattle redesign is not in the Blender model, and the rendered pipeline has only worked for other cities.

**2. Explorer does not show the actual plan — take off 8 pts.**  
A data explorer with hazards and buildings is useful, but if it does not show the plan, before/after, or flythrough, it does not sell the utopia.

**3. Cool ideas are detached from the scored artefact — take off 6 pts.**  
Flood simulations, grid loss, evacuation, and the response agent are interesting, but they are not integrated into the twin and are not used for official counts. They look like side projects.

**Likely score: 8/40.**

---

## Bonus — 10 pts

**1. The model does not really solve the bonus task — take off 4 pts.**  
The bonus asks for a model that spots what already stands in a hazard zone from imagery alone. This is a U-Net land-cover model, not clearly a hazard-exposed-building detector.

**2. Seattle performance is weak — take off 3 pts.**  
Built-up precision of 0.61 and the 2025 failure where 39% of water is called green are bad signs.

**3. Validation is biased — take off 2 pts.**  
The same team member who wrote the rule checked the samples, on the same 10 m imagery. Judges’ random checks may not reproduce the claimed quality.

**Likely bonus: 1/10 to 3/10.**

---

## Ranked weaknesses by points at stake

1. **No Seattle redesign/flythrough in the actual twin** — 18 pts at risk, Flair.  
2. **Missing required whole-city submission shapes** — 12+ pts at risk, Hazard-proof; potentially fatal.  
3. **Building hazard counts are stale from an old variant** — 10 pts at risk, Hazard-proof.  
4. **Explorer lacks the plan and before/after view** — 8 pts at risk, Flair.  
5. **Detached simulations/agent not integrated into twin** — 6 pts at risk, Flair.  
6. **Soil carbon missing** — 5 pts at risk, Sustainable.  
7. **No real shelter siting** — 4 pts at risk, Smart.  
8. **Land-carbon accounting looks inconsistent** — 4 pts at risk, Sustainable.  
9. **Bonus model not clearly detecting hazard-exposed structures** — 4 pts at risk, Bonus.  
10. **Transport unchanged** — 3 pts at risk, Smart.  
11. **Power sizing not tied tightly enough to critical load** — 3 pts at risk, Smart.  
12. **Weak bonus precision and biased validation** — 5 pts combined at risk, Bonus.

---

## S4 — Pike Place and Pioneer Square: four options

Analysis `31c66cae-36a5-43da-863a-eefb13a44bd9`

**Question**

A design question for the hackathon "Utopia vs the Earth" (redesign a real city; Hazard-proof 30 points: fewer people and buildings in each worst-case hazard zone than today, zones are fixed maps, a hazard that stays the same earns nothing; Flair 40 points: "creativity, going above the bare minimum, presentation, cool out-of-the-box ideas"; the population is fixed).

City: Seattle. The team's solver moves residents out of every hazard zone. The liquefaction zone comes from a 1 km map, so the solver empties whole historic districts on fill: around Pike Place Market 37 cells of 100 m become park and none keeps homes; Pioneer Square is mostly emptied (18 park cells, 14 new-home cells). In the film this would read as "we demolished Pike Place". Citywide the plan lowers liquefaction from 81,020 residents to 673 and landslide from 149,575 to 6,032.

Options:
A. Leave it: every resident and building out of the zone, the historic districts become park.
B. Keep the historic buildings as non-residential (market, museum, workplaces), move only the residents out. Buildings stay in the zone count.
C. Keep residents and buildings in the historic districts and retrofit them (ground improvement, base isolation), argued with data; the zone count there does not fall.
D. Move the historic buildings physically to firm ground nearby.

1. For each option: what happens to the Hazard-proof score, what to the Flair score, in your judgement? Give a rough number of points gained or lost against option A.
2. Which option would you pick as a judge who wants the best total, and what evidence must the repository hold for it?
3. Is a plan that moves 220,858 of 709,946 residents (31%) and gives back 1,578 hectares of built land credible to you as a "utopia", or does its scale itself cost Flair? What would make it credible?
Under 400 words.

**Answer**

Direct answer: I would not leave Option A unchanged. It wins the raw hazard metric, but it likely loses major Flair because it treats Seattle’s historic waterfront fabric as disposable.

| Option | Hazard-proof effect vs A | Flair effect vs A | Rough net vs A | Judgment |
|---|---:|---:|---:|---|
| **A. Empty hazard zones; historic districts become park** | Baseline: likely near-max Hazard-proof | Baseline, but culturally blunt | 0 | Technically strong, narratively weak: “we demolished Pike Place.” |
| **B. Keep historic buildings non-residential; move residents out** | **−2 to −5** | **+8 to +14** | **+5 to +10** | Best balance. It keeps life, jobs, markets, tourism, identity, while sharply reducing life-safety exposure. |
| **C. Keep residents/buildings and retrofit** | **−6 to −12** | **+8 to +16** if well evidenced | **−2 to +6** | Could be elegant, but the rules reward fewer people/buildings in fixed zones. Retrofit resilience may not score much under Hazard-proof. |
| **D. Physically move historic buildings nearby** | **0 to −2** | **+2 to +8**, or negative if gimmicky | **0 to +5** | Spectacular but implausible at district scale. Works for a few landmark structures, not Pike Place/Pioneer Square as urban fabric. |

## 1. Score interpretation

- **A** probably gets the strongest Hazard-proof score because liquefaction drops from **81,020 to 673 residents** and landslide from **149,575 to 6,032**. But Flair suffers because the proposal erases place value.
- **B** sacrifices some building-count reduction, but keeps the historic city legible. This is the strongest “utopia” move: fewer residents at risk, but not a blank park.
- **C** is intellectually defensible, especially for Pioneer Square masonry retrofits, but under these rules it leaves exposure inside the mapped zone.
- **D** is creative, but mass relocation of historic buildings risks feeling like theme-park urbanism unless used selectively.

## 2. Best pick as judge

I would pick **Option B** for best total score.

The repository should contain:

- maps showing residents removed from liquefaction/landslide zones;
- before/after counts for **people and buildings** in each hazard zone;
- a specific inventory of retained historic assets: Pike Place Market, Pioneer Square blocks, key warehouses, market halls, public spaces;
- zoning/programming proof that retained buildings are **non-residential**: market, museum, offices, workshops, civic uses;
- evacuation, shutoff, flood/fire access, and seismic-retrofit notes for those retained buildings;
- receiving-area capacity: where the displaced residents go, at what density, with transit access.

## 3. Is moving 31% of residents credible?

On its face, moving **220,858 of 709,946 residents** and returning **1,578 hectares** of built land is almost too large to read as a practical utopia; it can look like disaster-driven urban cleansing.

It becomes credible if the plan shows:

- phased relocation over decades, not instant clearance;
- abundant replacement housing near light rail, jobs, schools, and services;
- anti-displacement protections;
- preservation of cultural districts as working civic places;
- clear ecological logic for returned land: flood storage, slope buffers, wetlands, firebreaks, shoreline parks;
- a few “hero” districts preserved through adaptive reuse rather than erased.

So: keep the big safety win, but soften the solver’s absolutism. **Option B is the strongest hackathon answer.**

---

## S5 — The three open design decisions

Analysis `c8d8a6ed-8db3-4ba2-a7ee-d5497013f5fc`

**Question**

Three open design decisions of a team in the hackathon "Utopia vs the Earth" (redesign a real city; Hazard-proof 30 points: fewer people and buildings in each worst-case hazard zone than today, hazard by hazard; zones are fixed maps; the organisers re-run the count on the team's shapes, residents "scaled by how much of each district is in the zone"; a rise in any hazard costs points; saying where the plan hits the data's limits counts toward proof). City Seattle, 709,946 residents, all stay. For each decision say which option you would choose as the judge who scores it, with one or two sentences of reason and the points you think are at stake.

Decision 1, where new homes may go. Default: new homes only have to be outside both flood zones. Then 995 arriving residents land on the landslide share of a cell and 28 on the liquefaction share; 6,717 residents are left in any zone; mean move 0.38 km. Option: bar all five zones (floods, liquefaction, landslide, wildfire) for new homes. Then nobody arrives in a zone; 6,716 left; mean move 0.40 km.

Decision 2, a margin. The plan places 17,733 arriving residents within 100 m of the edge of the flood zone and 6,394 within 100 m of the wildfire edge. They are outside the fixed zones, so the scored count does not see them. Option: bar a 100 m margin around both zones. Then 0 and 0 arrive at the edge; 6,725 residents are left in a zone instead of 6,717; mean move 0.44 instead of 0.38 km.

Decision 3, the style. All numbers for residents left in the zones after the plan (today: river flood 11,079, liquefaction 81,020, landslide 149,575, wildfire 15,836).
- Garden city: 4 storeys, 96 residents per hectare, 2,355 ha of new-homes ground of which 1,009 ha stay trees; only 132,264 can move; left: flood 15, liquefaction 3,193, landslide 86,611, wildfire 67; mean move 2.3 km.
- Sponge city: 5 storeys, 160 per hectare, 2,130 ha (237 ha trees); left: 5, 770, 5,788, 22; mean move 0.8 km.
- Compact city: 8 storeys, 320 per hectare, 898 ha (0 trees); left: 3, 676, 6,025, 17; mean move 0.3 km.
- Compact sponge city: 8 storeys, 320 per hectare, 914 ha (102 ha trees), emptied flood land becomes wetland; left: 3, 673, 6,032, 17; mean move 0.4 km.

Then: is there a fourth decision the team has not seen but should make? Under 400 words.

**Answer**

As the hazard-proof judge, I would reward the choices that reduce counted exposure **and** make the proof robust to map-edge/data limits, not just optimize the fixed-zone count.

| Decision | Choice I’d score best | Reason | Points at stake |
|---|---|---|---|
| **1. Where new homes may go** | **Bar all five hazard zones for new homes** | It removes all new arrivals from landslide and liquefaction zones, with almost no cost: only +0.02 km mean move and one fewer resident left in any zone. The default creates avoidable new exposure even if the total looks nearly unchanged. | **~1–2 / 30** |
| **2. 100 m margin** | **Use the 100 m margin around flood and wildfire zones** | The fixed score may not count edge exposure, but 17,733 people near flood edges and 6,394 near wildfire edges is a major proof weakness. The scored penalty is tiny: only 8 more residents left in-zone and +0.06 km mean move. | **~1–3 / 30**, mostly proof/robustness rather than raw count |
| **3. Urban style** | **Compact sponge city** | It is essentially tied with compact city on scored hazard exposure, keeps moves short, preserves some trees, and turns emptied flood land into wetland, which makes the flood-risk argument stronger. Sponge city has slightly fewer landslide-zone residents, but uses much more land and longer moves; garden city is much weaker on landslide exposure and capacity. | **~5–8 / 30** between garden and the compact/sponge options; **<1–2** among sponge, compact, and compact sponge |

### Fourth decision the team should make

They should decide what happens to **buildings and non-residential structures inside hazard zones**, not only residents.

The scoring rule covers **people and buildings**. A plan could move residents out while leaving many exposed buildings, schools, shops, warehouses, or civic facilities in flood, liquefaction, landslide, or wildfire zones. The team should explicitly mark which hazard-zone buildings are removed, converted to low-occupancy uses, hardened, or left in place.  

This could be worth **several points**, because a rise in any hazard category costs points and the organisers may rerun building counts separately from population counts.

---

## S6 — What makes Flair convincing

Analysis `a2212548-959b-4cd5-ad01-afcf58cce65f`

**Question**

A question on Flair, 40 of 100 points in the hackathon "Utopia vs the Earth": "Creativity, looks, the flythrough, and the utopia features added beyond the minimum, each passing the same checks." The organisers added: Flair is "creativity, going above the bare minimum, presentation, cool out-of-the-box ideas"; "The video is a recording of that twin, so add things to the twin, not just the video"; added features "should show justification either in the code or the video that it makes sense, doesnt cause crazy hazard exposure and either adds benefit or is just a cool addition to your utopia". The hand-in is a 3D twin (fly-through, clickable, every project opens to its numbers, every worst case switches on) and a one-minute film; at judging the team flies the judges through the twin for 3 minutes.

What the team has for Seattle, about 16 hours before the deadline:
- A browser explorer (MapLibre and deck.gl) with 300,581 extruded buildings, hazard layers that switch on, and a layer of the team's own satellite model. It does not show the redesign yet, has no camera path and no before and after.
- The redesign as data: 2,540 new-home cells with storeys, about 5,000 emptied cells that become park, wetland or forest, each with numbers and receipts.
- A film pipeline that records shots from the explorer frame by frame (rendered for two test cities, not Seattle).
- A separate Blender model of today's Seattle with an aerial photo on ground and roofs, rendered with a path tracer on cloud GPUs; one 5-second dusk shot; the redesign is not in it. It is not the browser twin.
- Own simulations as files: flood depth per building at three return periods, a cloudburst, an evacuation of 1,974 cars, substation losses with and without microgrids. Not yet playable in the twin.
- A response agent that replays forecasts and issues orders, with a time slider (built for other test cities).
- Ideas not built: a Duwamish estuary park, a heritage trail, cable cars on the slopes, a pump-station café.

1. Does a photoreal Blender film count as "a recording of that twin" if the browser twin looks different? What is the risk, and how would you avoid it?
2. Rank the items above by Flair points per hour of work left, and say which to drop.
3. What are the three things a judge must see in the 3-minute fly-through for Flair above 32 of 40? Be concrete: which scene, which click, which switch.
4. Which single "out-of-the-box idea" from this list, or one of your own that fits Seattle, would you add, and what justification must it carry?
Under 450 words.

("about 16 hours before the deadline" and "about 5,000 emptied cells" in the question are round figures of ours, not logged counts.)

**Answer**

Yes: Flair will be judged mainly inside the **actual 3D twin**, not the standalone film. A photoreal Blender shot is useful only if it clearly represents the same Seattle redesign and the judges can see the same features live in the browser twin.

## 1. Blender film risk and how to avoid it

**Risk:** if the browser twin and Blender film look like different products, judges may treat the Blender sequence as “marketing video,” not “recording of that twin.” That is especially risky because the organisers explicitly said: **add things to the twin, not just the video**.

**Avoid it by:**
- Use the browser twin for the main one-minute film, even if less photoreal.
- If using Blender, label it as a short “cinematic establishing shot,” then immediately cut to browser footage.
- Make the same redesign visible in both: new homes, emptied green cells, flood/worst-case switches, clickable project panels.
- In judging, never rely on the film for proof; click the live twin.

## 2. Flair points per hour: ranking

| Rank | Item | Flair/hour | Reason |
|---|---:|---|---|
| 1 | Add redesign layer to browser twin | Very high | Converts data into visible utopia; essential. |
| 2 | Clickable cells with numbers/receipts | Very high | Shows justification and “beyond minimum” credibility. |
| 3 | Before/after toggle | Very high | Instant visual payoff for judges. |
| 4 | Worst-case hazard switches | High | Already required, but also dramatic. |
| 5 | Add flood/building depth overlays | High | Makes redesign defensible. |
| 6 | Microgrid/substation losses toggle | High | Strong resilience story if simple. |
| 7 | Seattle browser-recorded camera path | High | Needed for one-minute film and judging polish. |
| 8 | Duwamish estuary park | High | Place-specific, beautiful, justified by flood/ecology. |
| 9 | Response agent/time slider | Medium | Cool, but risky if integration is unfinished. |
| 10 | Evacuation of 1,974 cars | Medium-low | Nice animation, but less utopian unless clearly improved. |
| 11 | Heritage trail | Medium | Easy and charming, but lower strategic value. |
| 12 | Cable cars | Low | Cool, but needs slope, station, ridership, hazard logic. |
| 13 | Pump-station café | Low | Cute, but could look unserious under hazard scrutiny. |
| 14 | Photoreal Blender-only film | Lowest | Dangerous if not the same twin. |

**Drop:** cable cars, pump-station café, full response agent integration, and Blender-first presentation. Use Blender only as a 5-second opener if time allows.

## 3. Three things judges must see in the 3-minute fly-through

### Scene 1 — “Seattle before/after reveal”
- Start over downtown/industrial Seattle.
- Switch **Before → Utopia**.
- Show 2,540 new-home cells extruding upward and ~5,000 emptied cells turning green/blue.
- Click one new-home cell: open project numbers, homes, storeys, displaced hazard exposure, receipt.

### Scene 2 — “Worst case on”
- Turn on **flood/cloudburst worst-case layer**.
- Show that new housing is not placed in obviously worse exposed zones.
- Click one removed/converted flood-prone cell: show “emptied → wetland/park/forest” and avoided exposure.

### Scene 3 — “Resilience payoff”
- Toggle **substation loss: without microgrids / with microgrids**.
- Show fewer affected buildings or critical nodes.
- Click one microgrid district/project: show benefit numbers and why it is safer.

## 4. One out-of-the-box idea to add

Add the **Duwamish Estuary Sponge Park**.

It fits Seattle, looks distinctive, and is easy to justify: convert selected low-lying emptied cells along the Duwamish corridor into wetland, tidal park, flood storage, habitat, and public access. It is not just decorative; it explains why some land was emptied.

**Justification it must carry:**
- Reduces flood/cloudburst exposure by absorbing or storing water.
- Avoids putting new homes in the riskiest industrial/low-lying cells.
- Adds cooling, habitat, recreation, and a visible utopian waterfront.
- Include one clickable panel: “homes moved out of risk; wetland/park created; flood depth reduced/avoided; no added hazard exposure.”

---

## S7 — Smart and Sustainable, system by system

Analysis `8d1b70d9-d424-4346-aa8b-42ca70bf145a`

**Question**

Questions on two criteria of the hackathon "Utopia vs the Earth" (redesign a real city). Smart, 15 points: "Each system (power, transport, shade, shelters) cites the numbers that place it. They re-check five." The minimum utopia in the brief: "Sun, wind and the grid, sized for the hottest projected cooling demand; transit and roads where people actually live; shade, trees and water where the heat lands; shelters and routes out on safe ground, close to the people who need them." Sustainable, 15 points: "Clean power sited on the solar and wind atlases, and land kept green or carbon-rich against today (land cover, biomass, soil carbon)." One made-up number zeroes a category.

The team's state for Seattle (709,946 residents; a plan that moves 220,858 residents out of the hazard zones into new 8-storey blocks on 914 hectares and gives back 1,578 hectares of built land as park and wetland):
- Power: rooftop solar 4,720 MWp on roofs outside both flood zones (yield 3.43 kWh per kWp a day), 46.7% of today's electricity (which is a national per-capita figure times residents); battery 2,462 MWh for a 72-hour grid cut on design hot days; cooling demand from 767 cooling degree days (2041 to 2060); microgrids in 7 districts so that the worst loss of two substations leaves 61,403 residents dark instead of 188,778. 4 of 30 substations stand on a cell touched by a flood zone. No ground solar field passes the rules; no wind (city median 5.29 m/s at 100 m).
- Transport: 32% of residents within 500 m of a railway line, today and after. No new line, no stops sited, no roads changed.
- Shade: 10% of the new-homes ground stays trees (102 ha); 97% of residents within 300 m of green (94% today). Seattle has no resident in the heat zone of the data (heat grid 28 km).
- Shelters: none sited. 99% of the 6,701 residents who stay in a zone are within 400 m straight line of a cell outside all zones. An evacuation model with 3 and with 8 assumed shelters.
- Land: biomass 823,118 t C and tree cover 9,735 ha are reported as "unchanged", although 1,578 ha become park, wetland or forest and 914 ha get new blocks; which land cover the new blocks replace was not checked. Soil carbon: not reported (the layer is not live).

1. Smart: score each of the four systems from 0 to 100% as it stands and name the one number per system that is missing most.
2. Transport at "32% today and after": does an unchanged number earn anything? What is the cheapest addition that would?
3. Shelters: is "safe ground within 400 m" acceptable instead of sited shelters? What is the minimum a sited shelter needs (which numbers)?
4. Sustainable: is "biomass unchanged" believable for this plan? What would you check, and what should the team report instead?
5. Which five numbers from this list would you pick to re-check, and which of them is most likely to be judged made up?
Under 450 words.

**Answer**

### 1. Smart scores, as the plan stands

| System | Score | Why | Most missing number |
|---|---:|---|---|
| **Power** | **70%** | Strongest system: cites solar siting, yield, flood-zone exclusion, cooling-degree basis, batteries, substations and microgrids. But the load basis is weak because “today’s electricity” uses a national per-capita figure, not Seattle demand. | **Design hot-day peak and 72-hour critical load in MWh**, including cooling, by district. |
| **Transport** | **10%** | “32% within 500 m of a railway line” is not enough: no new line, no stops, no frequency, no walk network, no road or bus priority changes, and no proof the 220,858 relocated residents are served. | **Share of residents, especially relocated residents, within 500 m walk of an actual frequent transit stop/station.** |
| **Shade / cooling landscape** | **45%** | Green access is reported, but “no one in heat zone” from a 28 km heat grid is not credible for neighborhood heat planning. 10% tree retention in new blocks is thin. | **Population-weighted heat exposure or canopy/shade deficit at block/neighborhood scale.** |
| **Shelters / evacuation** | **15%** | Safe ground nearby is useful, but shelters are not actually sited. The model assumes 3 and 8 shelters without naming them. | **Named shelter locations with capacity, outside hazards, matched to nearby exposed/vulnerable population.** |

### 2. Transport: does “32% today and after” earn anything?

Only minimal credit. It shows a baseline, but an unchanged number does not demonstrate a redesigned city or service where people actually live.

The cheapest addition that would earn real credit: **site frequent bus/tram/BRT stops on existing streets serving the new 8-storey blocks**, then report:

- % of all residents within 500 m walk of frequent transit  
- % of relocated residents within 500 m walk  
- peak service capacity or headway  
- connection to jobs, hospitals, shelters and schools  

A mapped stop plan is cheaper and more defensible than inventing a new rail line.

### 3. Shelters: is “safe ground within 400 m” acceptable?

No — it is an evacuation-access metric, not a shelter system. It can support the shelters score, but cannot replace sited shelters.

Minimum shelter numbers:

- shelter name/location, on safe ground outside all flood/hazard zones  
- capacity: people, beds, cooling spaces, toilets, water  
- catchment: residents within 400–800 m or travel time  
- vulnerable population served: elderly, disabled, low-income, carless  
- backup power/cooling duration, ideally 72 hours  
- safe walking routes from hazard zones  

### 4. Sustainable: is “biomass unchanged” believable?

Not as stated. A plan that converts **1,578 ha of built land to park/wetland/forest** and builds **914 ha of new blocks** should change biomass, tree cover, impervious surface and likely soil carbon.

They should check:

- what land cover the 914 ha of new blocks replace  
- what the 1,578 ha restoration areas replace  
- before/after land-cover transition table  
- tree canopy lost and gained  
- biomass carbon today vs plan, with time horizon  
- soil carbon for wetlands, forests and redeveloped land  

Report instead: **net change in biomass carbon, tree cover, soil carbon and green/carbon-rich land area**, not “unchanged.”

### 5. Five numbers to re-check

I would re-check:

1. **4,720 MWp rooftop solar** — very large; roof-area assumption is critical.  
2. **46.7% of today’s electricity** — based on national per-capita use, not Seattle-specific demand.  
3. **2,462 MWh battery for 72-hour grid cut** — seems small unless only critical loads are counted.  
4. **32% within 500 m of railway line** — railway line is not the same as accessible transit service.  
5. **823,118 t C biomass “unchanged”** — conflicts with major land-cover changes.

Most likely to be judged made up: **“biomass unchanged.”** It is not impossible, but without checking what land the new blocks replace and what the restored land becomes, it looks asserted rather than calculated.


## Round 3

6 December, about 00:15 PT. Source: the Geoffrey loop session (momentum-resilient-city-6a), PangeAI product agent in Felix's Free-plan account, through `mcp__pangeai__start_analysis`. **As stated by the product agent, never the judges' rubric.** These are the supplied loop-session notes, not a complete verbatim response export. The full fresh-chat prompts are preserved as PROMPT-V1, PROMPT-V2 and PROMPT-V3 below; other follow-up prompts and answers retain the notes' summaries and quoted fragments rather than inventing missing transcript text

The local handoff files were `runs/sync/geoffrey-round3-notes.md`, `runs/sync/geoffrey-round3-card-v1.md` and `runs/sync/geoffrey-round3-prompt-v1.txt` / `geoffrey-round3-prompt-v2.txt`, plus `runs/sync/geoffrey-round3-card-v3.md` and `runs/sync/geoffrey-round3-prompt-v3.txt`. Their content is copied here so teammates do not depend on ignored files. Snapshot covers R3-1 through R3-7. The notes' opening time range is retained as supplied, not a verified timestamp for every analysis

### R3-7: headline comparison — v1, v2 and v3 in fresh chats

Felix asked at 01:05 PT: "sind das wirklich faire benchmarks? also unabhängig voneinander und nicht im gleichen chat?" R3-3's variants and R3-5's v2 = 100 were **anchored, same-chat results, not a benchmark**. Every run in the table below used a fresh chat. R3-1 and R3-2 are reused as the two v1 runs; R3-6 added two fresh v2 runs, and R3-7 added two fresh v3 runs. All use the same instruction header; **v3 carries a condensed scoring block, so its scoring text is not byte-identical to v1/v2**. Content, wording and scoring text change together; fresh chats remove the same-chat anchor but do not isolate those changes. Full inputs are archived as **PROMPT-V1**, **PROMPT-V2** and **PROMPT-V3** below

| Card / run | Hazard-proof /30 | Smart /15 | Sustainable /15 | Flair /40 | Bonus /10 | Total /110 |
|---|---:|---:|---:|---:|---:|---:|
| v1, R3-1 | 28 | 14 | 11 | 35 | 8 | 96 |
| v1, R3-2 | 28 | 14 | 12 | 36 | 6 | 96 |
| **v1, mean (min–max; spread)** | **28 (28–28; 0)** | **14 (14–14; 0)** | **11.5 (11–12; 1)** | **35.5 (35–36; 1)** | **7 (6–8; 2)** | **96 (96–96; 0)** |
| v2, R3-6a | 29 | 12 | 11 | 35 | 8 | 95 |
| v2, R3-6b | 29 | 13 | 11 | 36 | 8 | 97 |
| **v2, mean (min–max; spread)** | **29 (29–29; 0)** | **12.5 (12–13; 1)** | **11 (11–11; 0)** | **35.5 (35–36; 1)** | **8 (8–8; 0)** | **96 (95–97; 2)** |
| v3, R3-7a | 22 | 10 | 6 | 21 | 2 | 61 |
| v3, R3-7b | 21 | 8 | 6 | 22 | 3 | 60 |
| **v3, mean (min–max; spread)** | **21.5 (21–22; 1)** | **9 (8–10; 2)** | **6 (6–6; 0)** | **21.5 (21–22; 1)** | **2.5 (2–3; 1)** | **60.5 (60–61; 1)** |

**The v1/v2 difference is not larger than the run-to-run spread:** both total means are 96/110, while the observed total spread is 0 points for v1 and 2 for v2. These two runs per card show no measurable total gain; they do not establish equivalence or predict the judges' scores

**V3's mean is 35.5 points below both v1 and v2**, larger than the observed within-card total spread of 0–2 points. With two runs per card and changed scoring text, this is a descriptive comparison, not a controlled estimate of why the score fell or of what the judges will award

Analysis ids: R3-1 `260337ee-dbdc-4809-a860-90da04f5950e`; R3-2 `c9a9f5ac-5ace-40b5-a0be-c826479ca00d`; R3-6a `47b19b24-7d96-49b1-896a-0680cdc384b2`; R3-6b `9a5dc5e3-91dd-472e-aba7-02ff5a29d8b9`; R3-7a `920e866c-0d47-4912-ad8f-b3a2d94f0e2b`; R3-7b `943de4ae-a810-462f-acec-d2cd9d4c7eaf`

### R3-7: gaps named in the v3 review and the cause hypothesis

V3 was written by the "Codex: scoring card truth audit" session from repository evidence. These are the gaps and possible gains recorded in the product-agent notes, not independently verified current delivery status or promised points:

| Gap named from CARD-V3 | Product-agent estimate |
|---|---|
| Judge access: private repo, no hosted twin, no final accessible film/link and placeholders | +10 to +13 |
| Bonus: AI-only review, no human by-eye check; classes limited to built/green | +6 to +8 |
| Hazard audit trail: upload/read-back call logs absent from `data/calls`, merged 3,173-feature upload, 21 repairs, 15 outside-boundary flags and undecided exposed zero-resident buildings | +6 to +8, specifically recorded for R3-7b |
| Sustainable: the solar figure describes today's roof potential including flood roofs, biomass falls, soil is a proxy and rebuild life-cycle carbon is absent | +5 to +7 |

**Hypothesis — not yet verified:** the drop may combine gaps omitted from v1/v2 with v3's repeated audit wording ("not X, not proof of Y"). The notes connect this to round 1's limits-paragraph result, 64 against 74/79; that observation does not isolate a wording effect from the facts disclosed. The changed scoring block is another uncontrolled difference. To test the hypothesis, score matched repeats of v3's facts in audit and neutral v1-style wording, with the same scoring block in every run and fresh chats. If neutral wording stays similarly low, that would weaken the wording explanation; if only the audit wording scores low, that would weaken a facts-only explanation. That controlled repeat has not been run in these notes

### R3-6: the fresh-chat v1/v2 readings

As stated by the product agent, both fresh v2 runs deducted Smart points for the disclosed shelter gaps (584 residual residents without reachable capacity; one site loaded with 32,781 people against 3,038 places) and straight-line transit access. Smart's mean fell from 14 to 12.5. Both still cited the 2,107 t C biomass loss and 38.7 ha of grassland; Sustainable's mean was 11 against v1's 11.5, so the soil proxy and planted layer did not show a gain. Flair's mean stayed 35.5 with the film still a placeholder. Our reading: this is consistent with H8, where disclosing an unseen weakness can lower the agent's score

Both fresh v2 runs proposed carbon no-loss by moving the grassland build (+4), local shelter capacity for all 6,703 plus walk-network transit with service assumptions (+3), and film plus a blind bonus table (+4). These are the product agent's estimates, not measured improvements or additive promised points

### R3-1 and R3-2: common prompt

Same CARD-V1, two fresh chats. R3-1 analysis `260337ee-dbdc-4809-a860-90da04f5950e`, chat `k9h5nkfjhcl1umfbf5y85zkv`; R3-2 analysis `c9a9f5ac-5ace-40b5-a0be-c826479ca00d`

**Prompt, as supplied**

```
You are reviewing a hackathon submission against the scoring text below. Score each criterion (Hazard-proof /30, Smart /15, Sustainable /15, Flair /40, Bonus /10, total /110), give the reason for each score in 1-3 sentences, then name the three fixes that would raise the total most, each with the points you expect it to add. Be concrete and strict. Answer from the text only; do not compute on map layers.
```

**Block CARD-V1** — full supplied scoring text, organiser rules and Seattle submission card at `ab7e752a`. This is a historical text input; hypothetical changes in the later variants do not alter this card or the submitted plan

```text
SCORING TEXT (from the challenge brief, verbatim):
100 points plus up to 10 bonus.
- Hazard-proof (30): Fewer people and buildings in harm's way than today's city in each worst case, hazard by hazard. PangeAI re-runs it with their tools.
- Smart (15): Each system (power, transport, shade, shelters) cites the numbers that place it. They re-check five.
- Sustainable (15): Clean power sited on the solar and wind atlases, and land kept green or carbon-rich against today (land cover, biomass, soil carbon).
- Flair (40): Creativity, looks, the flythrough, and the utopia features added beyond the minimum, each passing the same checks.
- Bonus: own model (+10): A model we train that spots what already stands in a hazard zone from satellite images alone (buildings, building sites, parks, liveable areas). They check 10 of its finds by eye against the imagery and their hazard layers.
Rules: judges get only the GitHub repo and what it links to. They re-run five random numbers from our tool-call log; one made-up number zeroes that category. Numbers from own data count when the log shows source and step. The twin must open and play the worst cases. Saying where the plan hits the data's limits counts toward proof. Organisers: hazard-proof is scored hazard by hazard, points for each hazard where fewer people and buildings are in the zone than today, none where unchanged, and a rise elsewhere costs points; zones are fixed in the re-run (defences do not change counts but may be argued with data); quake is scored through liquefaction; heat is neutral when city_wide.

SUBMISSION CARD (state of the repository's main branch, every number from a file in the repo with a receipt)

City: Seattle, 709,946 residents (toolkit find_place boundary ref c5eb1ec14f218590, check_city receipt 91365d9e4bb2bf67). Plan: "compact sponge city". 220,858 residents move out of the worst-case zones into 8-storey blocks on 921.6 ha next to today's town, mean move 0.46 km, 99.4% within 3 km. 1,549.7 ha of built land given back as park (1,336.0 ha) and wetland (213.7 ha). New homes stand outside all five zones and 100 m from flood and wildfire zones. Buildings of eight historic districts stay; their residents in a zone move. Whole plan saved with save_shapes, ref 100a3899a9ca918e (21,990 cells of 100 m, residents sum 709,946.2 = check_city), GeoJSON committed.

HAZARD-PROOF (today = toolkit check_city; after = our model on the toolkit's exported 100 m grids, residents per cell x share of cell in zone; receipts per number in results/exposure.csv)
| Hazard | Residents today | After | Built m2 today | After | Buildings today | After |
| River flood 1-in-500 | 11,079 | 3 | 6,632,922 | 4,807,058 | 8,357 | 3,281 |
| Coastal flood (storm tide 2100) | 2,872 | 0 | 1,944,458 | 1,472,256 | 2,022 | 1,108 |
| Landslide | 149,575 | 6,052 | 12,553,120 | 2,297,625 | 70,241 | 5,494 |
| Liquefaction | 81,020 | 654 | 9,613,133 | 4,629,965 | 30,330 | 3,514 |
| Wildfire edge | 15,836 | 19 | 1,650,794 | 180,569 | 9,104 | 665 |
| Heat (28 km cell, no resident over threshold) | 0 | - | shown, not counted (city_wide/none) |
| Shaking >=0.1 g | 709,946 | - | city-wide, scored through liquefaction |
No row rises. Buildings left in zones stand almost all on cells without residents (port, industry, schools): river 3,252 of 3,281, coast 1,107 of 1,108; what happens to them (remove, convert, harden) is not decided, so they are counted as exposed. 20 new-home cells checked with the toolkit's read_sites: 0 of 20 in a zone. One-cell buffer stress test: 46,032 residents near flood zones today, 12,216 in plan, 0 new arrivals.

SMART (four systems)
- Power: rooftop solar outside both flood zones 2,288.2 MWp (2,997.4 MWp on all today's roofs, solar atlas); peak cooling demand 451.1 MW sized from degree days; battery 5,387.7 MWh for a 72-hour grid cut; 4 of 30 substations on a flood cell; own grid simulation: losing the worst substation leaves 95,939 residents dark today, with 7 microgrids (520,882 residents) 0 dark.
- Transport: 31.8% of residents within 500 m of a railway (today 31.8%); 22 sited passenger stops on light rail/tram/monorail reach 141,688 residents within 500 m (today 97,434). GeoJSON committed.
- Shade: 96.8% of residents within 300 m of green (today 93.7%); 102.4 ha reserved for trees in new districts; rooftop panels save 18.41 GWh cooling a year.
- Shelters: 86 shelter sites outside all five zones (GeoJSON), 664,242 residents within 800 m (today 551,516); of 6,703 residents still in a zone, 96.4% within 400 m of ground outside all zones; evacuation simulation: 1,974 cars leave the river flood zone, 95% arrive in 62.6 min with 3 shelters, 49.0 min with 8.

SUSTAINABLE
- New homes built on 921.6 ha: 881.5 ha already built-up, 38.7 ha grassland/cropland, 0 ha tree cover, water or wetland (ESA WorldCover shares per cell).
- Tree cover 9,735.2 ha today and after (0 ha cleared by the rule). Biomass carbon 823,118 t C today (check_city), 821,010 t C after (2,107 t C lost on the grassland built on, upper bound). Planting potential +503.2 ha canopy, +43,487 t C, labelled as an assumption, not counted.
- Clean power: rooftop solar 4,331.8 GWh/yr = 46.7% of today's electricity, from the solar atlas. Wind: city median 5.29 m/s at 100 m; 59.0 ha of open ground have enough wind, 0 ha pass the ground rules (zones, slope, trees, water), so 0 MW built, stated.
- Soil carbon: the toolkit does not serve it (layer pending); stated, with 40.1 ha newly sealed and 1,549.7 ha unsealed.

FLAIR (what exists in the repo)
- 3D digital twin in the browser (local `make dev`): 300,581 buildings, every worst case switches on, today/plan toggle, click any project cell for its numbers and receipts, 180 s camera path; a second "Seattle 2080" before/after 3D view with the redesigned blocks, parks and wetland.
- Own hazard simulations on Seattle's real layers (flood wave, cloudburst, grid cut, evacuation), labelled as ours and kept out of the counts, each with a stated check (water balance, totals equal to check_city).
- Response agent (tide gauge + surge forecast to orders), replayed hour by hour on unseen storms, with human review.
- Heritage rule: historic districts kept, residents moved.
- Autocity page: name any city, agents fetch its toolkit data and tune the solver, plan written with receipts and opened in the twin.
- Rain Grove: a wetland landmark in the redesign.
- Film: one-minute demoreel film is in production; not yet linked in the README.

BONUS
- U-Net land-use model on aerial/satellite imagery, model card with backtests and stated limits; run on Seattle, 69 finds inside hazard zones (43 built-up, 26 green) for the judges' random draw; checked internally against footprints and canopy; independent blind review pending.

LIMITS (each with what we did)
- "After" is our model (the toolkit cannot score a redesign): every after-number has an own receipt with step and source grids; 20 cells checked against the server.
- Liquefaction and landslide are 1 km classes: stated; stress test counts the next class.
- 6,703 residents remain in a zone: named per zone, shelters sited for them.
- Heat is one 28 km cell: shown, not counted; cooling sized from degree days.
```

### Exact fresh-chat inputs: v1 and v2

Prompt provenance, as reported by the Claude session: "rebuilt from the sent header and card, identical up to trailing whitespace". The reconstruction used the same header string and card files from which the tool calls were typed. The byte counts and SHA-256 hashes below identify the rebuilt files copied into these blocks

These are the supplied v1/v2 full prompt files, copied byte for byte inside each block. They preserve the same instruction header and scoring text; only the submission card changes. R3-1/R3-2 use PROMPT-V1 and R3-6a/R3-6b use PROMPT-V2, as recorded in the source notes. This archives historical text inputs, not a verification of every claim in the cards

**Block PROMPT-V1** — `geoffrey-round3-prompt-v1.txt` (7608 bytes; SHA-256 `c13cb2e6f62984757ca6a0033878af80a7054217831c58b09941ada00220cd55`)

```text
You are reviewing a hackathon submission against the scoring text below. Score each criterion (Hazard-proof /30, Smart /15, Sustainable /15, Flair /40, Bonus /10, total /110), give the reason for each score in 1-3 sentences, then name the three fixes that would raise the total most, each with the points you expect it to add. Be concrete and strict. Answer from the text only; do not compute on map layers.

SCORING TEXT (from the challenge brief, verbatim):
100 points plus up to 10 bonus.
- Hazard-proof (30): Fewer people and buildings in harm's way than today's city in each worst case, hazard by hazard. PangeAI re-runs it with their tools.
- Smart (15): Each system (power, transport, shade, shelters) cites the numbers that place it. They re-check five.
- Sustainable (15): Clean power sited on the solar and wind atlases, and land kept green or carbon-rich against today (land cover, biomass, soil carbon).
- Flair (40): Creativity, looks, the flythrough, and the utopia features added beyond the minimum, each passing the same checks.
- Bonus: own model (+10): A model we train that spots what already stands in a hazard zone from satellite images alone (buildings, building sites, parks, liveable areas). They check 10 of its finds by eye against the imagery and their hazard layers.
Rules: judges get only the GitHub repo and what it links to. They re-run five random numbers from our tool-call log; one made-up number zeroes that category. Numbers from own data count when the log shows source and step. The twin must open and play the worst cases. Saying where the plan hits the data's limits counts toward proof. Organisers: hazard-proof is scored hazard by hazard, points for each hazard where fewer people and buildings are in the zone than today, none where unchanged, and a rise elsewhere costs points; zones are fixed in the re-run (defences do not change counts but may be argued with data); quake is scored through liquefaction; heat is neutral when city_wide.

SUBMISSION CARD (state of the repository's main branch, every number from a file in the repo with a receipt)

City: Seattle, 709,946 residents (toolkit find_place boundary ref c5eb1ec14f218590, check_city receipt 91365d9e4bb2bf67). Plan: "compact sponge city". 220,858 residents move out of the worst-case zones into 8-storey blocks on 921.6 ha next to today's town, mean move 0.46 km, 99.4% within 3 km. 1,549.7 ha of built land given back as park (1,336.0 ha) and wetland (213.7 ha). New homes stand outside all five zones and 100 m from flood and wildfire zones. Buildings of eight historic districts stay; their residents in a zone move. Whole plan saved with save_shapes, ref 100a3899a9ca918e (21,990 cells of 100 m, residents sum 709,946.2 = check_city), GeoJSON committed.

HAZARD-PROOF (today = toolkit check_city; after = our model on the toolkit's exported 100 m grids, residents per cell x share of cell in zone; receipts per number in results/exposure.csv)
| Hazard | Residents today | After | Built m2 today | After | Buildings today | After |
| River flood 1-in-500 | 11,079 | 3 | 6,632,922 | 4,807,058 | 8,357 | 3,281 |
| Coastal flood (storm tide 2100) | 2,872 | 0 | 1,944,458 | 1,472,256 | 2,022 | 1,108 |
| Landslide | 149,575 | 6,052 | 12,553,120 | 2,297,625 | 70,241 | 5,494 |
| Liquefaction | 81,020 | 654 | 9,613,133 | 4,629,965 | 30,330 | 3,514 |
| Wildfire edge | 15,836 | 19 | 1,650,794 | 180,569 | 9,104 | 665 |
| Heat (28 km cell, no resident over threshold) | 0 | - | shown, not counted (city_wide/none) |
| Shaking >=0.1 g | 709,946 | - | city-wide, scored through liquefaction |
No row rises. Buildings left in zones stand almost all on cells without residents (port, industry, schools): river 3,252 of 3,281, coast 1,107 of 1,108; what happens to them (remove, convert, harden) is not decided, so they are counted as exposed. 20 new-home cells checked with the toolkit's read_sites: 0 of 20 in a zone. One-cell buffer stress test: 46,032 residents near flood zones today, 12,216 in plan, 0 new arrivals.

SMART (four systems)
- Power: rooftop solar outside both flood zones 2,288.2 MWp (2,997.4 MWp on all today's roofs, solar atlas); peak cooling demand 451.1 MW sized from degree days; battery 5,387.7 MWh for a 72-hour grid cut; 4 of 30 substations on a flood cell; own grid simulation: losing the worst substation leaves 95,939 residents dark today, with 7 microgrids (520,882 residents) 0 dark.
- Transport: 31.8% of residents within 500 m of a railway (today 31.8%); 22 sited passenger stops on light rail/tram/monorail reach 141,688 residents within 500 m (today 97,434). GeoJSON committed.
- Shade: 96.8% of residents within 300 m of green (today 93.7%); 102.4 ha reserved for trees in new districts; rooftop panels save 18.41 GWh cooling a year.
- Shelters: 86 shelter sites outside all five zones (GeoJSON), 664,242 residents within 800 m (today 551,516); of 6,703 residents still in a zone, 96.4% within 400 m of ground outside all zones; evacuation simulation: 1,974 cars leave the river flood zone, 95% arrive in 62.6 min with 3 shelters, 49.0 min with 8.

SUSTAINABLE
- New homes built on 921.6 ha: 881.5 ha already built-up, 38.7 ha grassland/cropland, 0 ha tree cover, water or wetland (ESA WorldCover shares per cell).
- Tree cover 9,735.2 ha today and after (0 ha cleared by the rule). Biomass carbon 823,118 t C today (check_city), 821,010 t C after (2,107 t C lost on the grassland built on, upper bound). Planting potential +503.2 ha canopy, +43,487 t C, labelled as an assumption, not counted.
- Clean power: rooftop solar 4,331.8 GWh/yr = 46.7% of today's electricity, from the solar atlas. Wind: city median 5.29 m/s at 100 m; 59.0 ha of open ground have enough wind, 0 ha pass the ground rules (zones, slope, trees, water), so 0 MW built, stated.
- Soil carbon: the toolkit does not serve it (layer pending); stated, with 40.1 ha newly sealed and 1,549.7 ha unsealed.

FLAIR (what exists in the repo)
- 3D digital twin in the browser (local `make dev`): 300,581 buildings, every worst case switches on, today/plan toggle, click any project cell for its numbers and receipts, 180 s camera path; a second "Seattle 2080" before/after 3D view with the redesigned blocks, parks and wetland.
- Own hazard simulations on Seattle's real layers (flood wave, cloudburst, grid cut, evacuation), labelled as ours and kept out of the counts, each with a stated check (water balance, totals equal to check_city).
- Response agent (tide gauge + surge forecast to orders), replayed hour by hour on unseen storms, with human review.
- Heritage rule: historic districts kept, residents moved.
- Autocity page: name any city, agents fetch its toolkit data and tune the solver, plan written with receipts and opened in the twin.
- Rain Grove: a wetland landmark in the redesign.
- Film: one-minute demoreel film is in production; not yet linked in the README.

BONUS
- U-Net land-use model on aerial/satellite imagery, model card with backtests and stated limits; run on Seattle, 69 finds inside hazard zones (43 built-up, 26 green) for the judges' random draw; checked internally against footprints and canopy; independent blind review pending.

LIMITS (each with what we did)
- "After" is our model (the toolkit cannot score a redesign): every after-number has an own receipt with step and source grids; 20 cells checked against the server.
- Liquefaction and landslide are 1 km classes: stated; stress test counts the next class.
- 6,703 residents remain in a zone: named per zone, shelters sited for them.
- Heat is one 28 km cell: shown, not counted; cooling sized from degree days.
```

**Block PROMPT-V2** — `geoffrey-round3-prompt-v2.txt` (9530 bytes; SHA-256 `3f240e7c085168aede9177bd08f6744e642252b90fd7abb66731bd870ff7dc72`)

```text
You are reviewing a hackathon submission against the scoring text below. Score each criterion (Hazard-proof /30, Smart /15, Sustainable /15, Flair /40, Bonus /10, total /110), give the reason for each score in 1-3 sentences, then name the three fixes that would raise the total most, each with the points you expect it to add. Be concrete and strict. Answer from the text only; do not compute on map layers.

SCORING TEXT (from the challenge brief, verbatim):
100 points plus up to 10 bonus.
- Hazard-proof (30): Fewer people and buildings in harm's way than today's city in each worst case, hazard by hazard. PangeAI re-runs it with their tools.
- Smart (15): Each system (power, transport, shade, shelters) cites the numbers that place it. They re-check five.
- Sustainable (15): Clean power sited on the solar and wind atlases, and land kept green or carbon-rich against today (land cover, biomass, soil carbon).
- Flair (40): Creativity, looks, the flythrough, and the utopia features added beyond the minimum, each passing the same checks.
- Bonus: own model (+10): A model we train that spots what already stands in a hazard zone from satellite images alone (buildings, building sites, parks, liveable areas). They check 10 of its finds by eye against the imagery and their hazard layers.
Rules: judges get only the GitHub repo and what it links to. They re-run five random numbers from our tool-call log; one made-up number zeroes that category. Numbers from own data count when the log shows source and step. The twin must open and play the worst cases. Saying where the plan hits the data's limits counts toward proof. Organisers: hazard-proof is scored hazard by hazard, points for each hazard where fewer people and buildings are in the zone than today, none where unchanged, and a rise elsewhere costs points; zones are fixed in the re-run (defences do not change counts but may be argued with data); quake is scored through liquefaction; heat is neutral when city_wide.

SUBMISSION CARD (state of the repository's main branch, every number from a file in the repo with a receipt)

City: Seattle, 709,946 residents (toolkit find_place boundary ref c5eb1ec14f218590, check_city receipt 91365d9e4bb2bf67). Plan: "compact sponge city". 220,858 residents move out of the worst-case zones into 8-storey blocks on 921.6 ha next to today's town, mean move 0.46 km, 99.4% within 3 km. 1,549.7 ha of built land given back as park (1,336.0 ha) and wetland (213.7 ha). New homes stand outside all five zones and 100 m from flood and wildfire zones. Buildings of eight historic districts stay; their residents in a zone move. Whole plan saved with save_shapes, ref 100a3899a9ca918e (21,990 cells of 100 m, residents sum 709,946.2 = check_city), GeoJSON committed.

HAZARD-PROOF (today = toolkit check_city; after = our model on the toolkit's exported 100 m grids, residents per cell x share of cell in zone; receipts per number in results/exposure.csv)
| Hazard | Residents today | After | Built m2 today | After | Buildings today | After |
| River flood 1-in-500 | 11,079 | 3 | 6,632,922 | 4,807,058 | 8,357 | 3,281 |
| Coastal flood (storm tide 2100) | 2,872 | 0 | 1,944,458 | 1,472,256 | 2,022 | 1,108 |
| Landslide | 149,575 | 6,052 | 12,553,120 | 2,297,625 | 70,241 | 5,494 |
| Liquefaction | 81,020 | 654 | 9,613,133 | 4,629,965 | 30,330 | 3,514 |
| Wildfire edge | 15,836 | 19 | 1,650,794 | 180,569 | 9,104 | 665 |
| Heat (28 km cell, no resident over threshold) | 0 | - | shown, not counted (city_wide/none) |
| Shaking >=0.1 g | 709,946 | - | city-wide, scored through liquefaction |
No row rises. Buildings left in zones stand almost all on cells without residents (port, industry, schools): river 3,252 of 3,281, coast 1,107 of 1,108; what happens to them (remove, convert, harden) is not decided, so they are counted as exposed. 20 new-home cells checked with the toolkit's read_sites: 0 of 20 in a zone. One-cell buffer stress test: 46,032 residents near flood zones today, 12,216 in plan, 0 new arrivals.

SMART (four systems)
- Power: rooftop solar outside both flood zones 2,288.2 MWp (2,997.4 MWp on all today's roofs, solar atlas); peak cooling demand 451.1 MW sized from degree days; battery 5,387.7 MWh for a 72-hour grid cut; 4 of 30 substations on a flood cell; own grid simulation: losing the worst substation leaves 95,939 residents dark today, with 7 microgrids (520,882 residents) 0 dark.
- Transport: 31.8% of residents within 500 m of a railway (today 31.8%); 22 sited passenger stops on light rail/tram/monorail reach 141,688 residents within 500 m (today 97,434). GeoJSON committed. Movers' station access: of the 220,858 movers, 27,338 (12.4%) are within 500 m of existing rail boarding points (agency GTFS, hashes kept) at their old home; 68,492 (31.0%) at their new home with existing stations plus the sited stops. Straight-line estimate, not service capacity.
- Shade: 96.8% of residents within 300 m of green (today 93.7%); 102.4 ha reserved for trees in new districts; rooftop panels save 18.41 GWh cooling a year.
- Shelters: 86 shelter sites outside all five zones (GeoJSON), 664,242 residents within 800 m (today 551,516); of 6,703 residents still in a zone, 96.4% within 400 m of ground outside all zones; building-space capacity per site (toolkit footprint x floors x 50% usable / 4.5 m2 per person, Sphere standard): 36,572 places in total, 2 sites without a building count 0; 20,218 places within 800 m of the residual-zone residents = 3.02 per resident; 6,119 of the 6,703 have a site with capacity within reach, 584 do not; the nearest-site load at one site (32,781) exceeds its 3,038 places, so the surplus is aggregate, not local; evacuation simulation: 1,974 cars leave the river flood zone, 95% arrive in 62.6 min with 3 shelters, 49.0 min with 8.

SUSTAINABLE
- New homes built on 921.6 ha: 881.5 ha already built-up, 38.7 ha grassland/cropland, 0 ha tree cover, water or wetland (ESA WorldCover shares per cell).
- Tree cover 9,735.2 ha today and after (0 ha cleared by the rule). Biomass carbon 823,118 t C today (check_city), 821,010 t C after (2,107 t C lost on the grassland built on, upper bound). Planted, grows by 2050 (separate row, not in the today/after comparison): +503.2 ha canopy, +43,487 t C, a committed mapped design layer (GeoJSON, 11,617 cells, receipt): 102.4 ha reserved in new districts plus 30% canopy on new parks (3-30-300 rule), none on wetland, at the city's own 86.4 t C per ha of tree cover; no growth model, our assumption.
- Clean power: rooftop solar 4,331.8 GWh/yr = 46.7% of today's electricity, from the solar atlas. Wind: city median 5.29 m/s at 100 m; 59.0 ha of open ground have enough wind, 0 ha pass the ground rules (zones, slope, trees, water), so 0 MW built, stated.
- Soil organic carbon 0-30 cm, our proxy (toolkit does not serve it): 1,897,936 t C today, 1,910,014 t C after (+12,078 t C), from UNCCD 2023 class stocks (77.7 / 81.9 / 98.7 / 108.6 t C/ha for built-up / park-grass / tree / wetland) on the land-cover change: 40.1 ha newly sealed, 1,549.7 ha unsealed into park and wetland. Labelled as our assumption with source; no attainment date.

FLAIR (what exists in the repo)
- 3D digital twin in the browser (local `make dev`): 300,581 buildings, every worst case switches on, today/plan toggle, click any project cell for its numbers and receipts, 180 s camera path; a second "Seattle 2080" before/after 3D view with the redesigned blocks, parks and wetland.
- Own hazard simulations on Seattle's real layers (flood wave, cloudburst, grid cut, evacuation), labelled as ours and kept out of the counts, each with a stated check (water balance, totals equal to check_city).
- Response agent (tide gauge + surge forecast to orders), replayed hour by hour on unseen storms, with human review.
- Heritage rule: historic districts kept, residents moved.
- Autocity page: name any city, agents fetch its toolkit data and tune the solver, plan written with receipts and opened in the twin.
- Rain Grove: a wetland landmark in the redesign.
- Own sponge-streets simulation in the cloudburst district (22.6 mm in 1 h): residents in cells over 30 cm water 730 with relocation alone, 375 with finite street/court/basin storage (83,167 m3 used of 132,855 m3 installed); dimensions are assumptions, water balance closes to 0.0034%.
- Phasing plan: receiving blocks built by 2030, 25/50/75/100% of moves by 2036/2050/2065/2080, districts ordered by hazard index, population constant at every phase; an assumed schedule, not a financed programme.
- README opens with a "How to see it" guide (open the twin, switch the worst cases, today/plan toggle and clicking a cell, Seattle 2080 view, response replay, Autocity).
- Film: one-minute demoreel film is in production; README has a placeholder line for its link.

BONUS
- U-Net land-use model on aerial/satellite imagery, model card with backtests and stated limits; run on Seattle, 69 finds inside hazard zones (43 built-up, 26 green) for the judges' random draw; checked internally against footprints and canopy; independent blind review pending.

LIMITS (each with what we did)
- "After" is our model (the toolkit cannot score a redesign): every after-number has an own receipt with step and source grids; 20 cells checked against the server.
- Liquefaction and landslide are 1 km classes: stated; stress test counts the next class.
- 6,703 residents remain in a zone: named per zone, shelters sited for them.
- Heat is one 28 km cell: shown, not counted; cooling sized from degree days.
```

### R3-7: supplied CARD-V3 and PROMPT-V3

The following card and full prompt are copied byte for byte from the supplied files. The instruction header matches v1/v2, while CARD-V3 contains its own condensed scoring text. These are historical review inputs; their contents do not certify current delivery or the judges' procedure

**Block CARD-V3** — `geoffrey-round3-card-v3.md` (14684 bytes; SHA-256 `f4c484668bb459341e51d8aefb3f680d379d5b681967b13185cb84a4ab3f9617`)

```text
SCORING TEXT (scoring descriptions from the challenge brief; rules and organiser clarifications condensed)
100 points plus up to 10 bonus
- Hazard-proof (30): Fewer people and buildings in harm's way than today's city in each worst case, hazard by hazard. PangeAI re-runs it with their tools
- Smart (15): Each system (power, transport, shade, shelters) cites the numbers that place it. They re-check five
- Sustainable (15): Clean power sited on the solar and wind atlases, and land kept green or carbon-rich against today (land cover, biomass, soil carbon)
- Flair (40): Creativity, looks, the flythrough, and the utopia features added beyond the minimum, each passing the same checks
- Bonus: own model (+10): A model we train that spots what already stands in a hazard zone from satellite images alone (buildings, building sites, parks, liveable areas). They check 10 of its finds by eye against the imagery and their hazard layers
Rules: judges get only the GitHub repo and what it links to; inaccessible evidence is not judged. They re-run five random numbers from the tool-call log; one made-up number zeroes that category. Own-data numbers count when source and step are logged; show disagreements with the toolkit. The twin must open and play the worst cases to be judged at all. The live pitch is a 3-minute fly-through ending with worst cases on. Everything is judged inside the city boundary. Stating data limits counts toward proof. Organiser clarifications: scored zones stay fixed; defences do not erase exposed people/buildings; a rise elsewhere can cost points; quake is scored through liquefaction and city-wide heat can be neutral

SUBMISSION CARD (repository evidence audited on 6 December; proposal/model results, not delivered infrastructure or organiser-certified safety)

City: Seattle, 709,946 residents (find_place boundary ref c5eb1ec14f218590; check_city receipt 91365d9e4bb2bf67). Plan: "compact sponge city". The solver relocates 220,858 residents into blocks scored at 8 storeys on 921.6 ha, and converts 1,549.7 ha of freed built footprint into park (1,336.0 ha) and wetland (213.7 ha). Mean move 0.46 km and 99.4% within 3 km are district-flow approximations: moves inside a roughly 2 km solver district count as zero, not measured household journeys. Receiving cells have no share in the five scored zones and exclude one nominal 100 m grid-neighbour ring around flood and wildfire zones, not a surveyed 100 m setback. Buildings in eight historic districts are retained while exposed residents are rehoused under the solver's rules; retaining buildings does not establish safety for workers or visitors

The committed whole-city GeoJSON has 21,990 cell shapes and 709,946.172 summed residents, within the local conservation tolerance of check_city's 709,946.106. The repo reports saved ref 100a3899a9ca918e as a merged 3,173-feature upload, not the identical per-cell representation. Its reported 89 upload calls and the five final-ref read-back call IDs are absent from data/calls; the documented 48 attribute spot checks are not a complete geometry/exposure check. The save notes report repairs to 21 of 26 merged shapes, 15 outside-boundary flags and one returned shape about 63,000 m2 smaller. Their effect on judging is unresolved; the organisers' attribute-based rerun is pending

HAZARD-PROOF (today's residents/built m2 = toolkit check_city; all after values and both building-count columns = our model; rounded display)
| Hazard | Residents today | After | Built m2 today | After | Buildings today | After |
| River flood 1-in-500 | 11,079 | 3 | 6,632,922 | 4,807,058 | 8,357 | 3,281 |
| Coastal flood (storm tide 2100) | 2,872 | 0 | 1,944,458 | 1,472,256 | 2,022 | 1,108 |
| Landslide | 149,575 | 6,052 | 12,553,120 | 2,297,625 | 70,241 | 5,494 |
| Liquefaction | 81,020 | 654 | 9,613,133 | 4,629,965 | 30,330 | 3,514 |
| Wildfire edge | 15,836 | 19 | 1,650,794 | 180,569 | 9,104 | 665 |
| Heat (28 km grid, no resident over threshold) | 0 | - | shown, not counted |
| Shaking >=0.1 g | 709,946 | - | city-wide; quake scored through liquefaction |
After residents/built area use exported 100 m cells and zone shares. Buildings are fractional footprint counts weighted by their cell's zone share; residential removal is proportional, heritage buildings stay. These are not individual engineering assessments. No scored row rises in this local model. The five hazard rows overlap and must not be added as unique people

Buildings on cells with no residents today account for river 3,252 of 3,281 and coast 1,107 of 1,108 remaining exposed buildings; landslide is only 2,236 of 5,494. Zero residential population does not mean zero people at work/school. Their removal, conversion or hardening is undecided. A server sample of 20 receiving cells found 0 in the five scored zones; it did not validate all cells or after population. One-cell flood-buffer sensitivity: 46,032 residents today, 12,216 in plan, 0 new arrivals; this is spatial widening, not a more extreme return period

SMART (four modelled systems)
- Power: potential solar capacity on plan roofs outside both flood zones is 2,288.2 MWp; the comparable dry-roof figure today is 2,997.4 MWp. Cooling peak 451.1 MW; 5,387.7 MWh battery models cooling through a 72-hour grid cut, not all services. 4 of 30 substations are on flood-zone cells. In our graph model, the original worst single loss leaves 95,939 dark today and 104,265 with relocated population before microgrids. Seven microgrids cover 520,882 of today's residents: that selected loss leaves 0 fully dark, but 95,939 on critical supply only. A different selected loss still leaves 32,275 dark today. The plan comparison omits grid assignment for 37,084 residents on previously empty cells, so it is a lower bound, not a universal blackout guarantee
- Transport: 31.8% within 500 m of railway lines today and in plan. The 22 proposed passenger stops reach 141,688 plan residents versus 97,434 today. Among 220,858 modelled movers, 27,338 (12.4%) are within 500 m of existing GTFS rail boarding points at old homes; 68,492 (31.0%) at new homes with existing plus proposed stops. These are straight-line cell-centre estimates, not walk-network access, new operating service or passenger capacity
- Shade: 96.8% within 300 m of green in plan versus 93.7% today is a proximity proxy, not measured tree shade. 102.4 ha are reserved for future trees. Rooftop-panel shading has an estimated 18.41 GWh/year cooling saving; installation and performance are assumptions
- Shelters: 86 proposed site cells outside the five scored zones cover 664,242 plan residents within 800 m versus 551,516 today, straight line. The 6,703 residual residents used here are a maximum-share lower-bound proxy over four ground hazards, not an exact five-hazard union; 96.4% reach ground outside those four zones within 400 m straight line. Capacity assumes clipped footprint x recorded/inferred floors x 50% usable / 4.5 m2/person, citing Sphere: 36,572 estimated places, 2 sites with no building count 0; 20,218 distinct places near residual cells = 3.02 per proxy resident. 6,119 reach a nonzero-capacity site, 584 do not. S01's nearest-site load is 32,781 against 3,038 estimated places. No allocation, availability, suitability, structural-survival or accessible-route survey proves shelter sufficiency. Separate SUMO runs on today's river-flood cohort simulate 1,974 cars: 95% arrive in 62.6 min with 3 assumed shelters, 49.0 min with 8; those are not evacuation times for the new plan or the 86-site scheme

SUSTAINABLE
- New-home footprint allocation: 921.6 ha, including 881.5 ha already built-up, 38.7 ha grass/crop and the remainder bare; 0 ha tree/water/wetland allocated under the WorldCover cell-share rule. That rule does not verify individual tree retention
- Modelled tree cover stays 9,735.2 ha; biomass carbon is 823,118 t C today and 821,010 t C after, a 2,107 t C upper-bound loss on the grass/crop build. This is not carbon no-loss. The illustrated whole-city architectural rebuild has no corresponding demolition/construction life-cycle carbon account
- A committed mapped planting design, separate from current biomass, targets +503.2 ha canopy and +43,487 t C by 2050 across 11,617 cells: 102.4 ha reserve plus assumed 30% canopy on new parks, none on wetland, at today's city ratio 86.4 t C/ha. Applying 3-30-300 to park area, establishment, survival and target growth are assumptions; there is no growth model or present carbon credit
- Solar potential 4,331.8 GWh/year = 46.7% of today's electricity is on all today's roofs, including flood-zone roofs; it is neither plan production nor installed generation. Wind screen: median 5.29 m/s at 100 m, 59.0 ha windy open ground, 0 ha eligible after the ground rules, 0 MW proposed
- Soil organic carbon 0-30 cm is a literature class-stock proxy: 1,897,936 t C today, 1,910,014 after (+12,078), not measured Seattle stocks or toolkit soil output. UNCCD global class coefficients 77.7/81.9/98.7/108.6 t C/ha map to built/park-grass/tree/wetland; 40.1 ha newly sealed and 1,549.7 ha unsealed drive the scenario. There is no attainment date, sequestration rate, construction-stripping or wetland-methane model; do not use it to cancel the biomass loss

FLAIR (implemented tools, illustrative design and unfinished delivery)
- Local browser twin via make dev, Node and uv, with an internet basemap: 300,581 source buildings in the explorer, worst-case layers, Today/Plan, cell numbers/receipts and a 180 s path. There is no README-hosted judge URL; the GitHub repo is private and judge access is unconfirmed
- Seattle 2080 whole-inhabited-city architecture rebuild landed at 659f976f (#i114); it retains analytical cell quantities while drawing illustrative architecture. Rendered heights/roofs are not the scored 8-storey/footprint ledger. One occupied cell with 1.7 planned residents has no modelled new building; its nearest-host association adds no audited housing capacity. Parcel access and inherited transport/building overlaps still need review. Landmark work and a matching final Blender/film export remain open. Rain Grove is a timber-collector landmark study, not proved refuge capacity or flood protection
- Editable 180 s pitch and 60 s film camera routes (#i127) are committed and end on the 500-year river map. They are camera paths, not a delivered video or rehearsed pitch; source-map/evidence/bonus inspections still need the explorer. The newer 0-10 river/coastal severity control draws model scenarios in both cities; its captions distinguish computed runs from interpolated pictures and fixed scored zones
- Own river-wave, coastal-bathtub, cloudburst, grid and evacuation scenarios use real source layers with explicit assumptions and numerical checks, separately from scored zones. Wave timing is assumed; the filmed wave uses the 100-year extent. The separate coastal bathtub still places 934 plan residents in water at its top level and connects lakes across the Locks; defences are not resolved. A balanced model is not a physical safety validation
- Response-agent tide/forecast/order replays exist for Kōchi and San Francisco; Seattle's landslide guardian is a separate rain-based prototype. They are retrospective decision-support experiments, not operational warnings or completed human validation; the optional Claude coastal decision call is documented as not run
- Heritage retention is an implemented rule; workplace safety and building-by-building retrofit remain unresolved. Autocity has a local agent/harness pipeline with toolkit sign-in and credit caps; current country constants support US/Japan and missing hazard coverage can block a run. "Any city" is not demonstrated coverage
- Sponge-street benefit is one Duwamish district test: 22.6 mm over one hour followed by one dry hour; at two hours, 730 plan residents in cells over 30 cm without storage versus 375 with initially empty finite storage, 83,167 m3 used of 132,855 m3 installed, no infiltration credited. Already-full storage leaves 730. Dimensions, facility space and capture are assumptions; no inlet-rate limit or concurrent coastal/river flood is modelled. Maximum absolute water-balance residual across the cases is 0.0034%; scored zones do not change
- Phasing is an assumed population-conserving sequence: receiving blocks/services by 2030, moves 25/50/75/100% by 2036/2050/2065/2080 in hazard-index order. It assumes construction capacity and does not model finance, consent, interim service or disruption
- README now has the local walkthrough. Film: tracked assembly scripts and a local silent 60-second rough cut exist, including demoreel intro/outro; no final zipped MP4 or YouTube link is delivered in README. Earlier assembly has team/org placeholders; the new cut uses low-resolution schematic studies and earlier architecture as well as real city shots. It needs consistent current geometry, final content and music. It is not a hand-in-ready recording of the interactive twin

BONUS
- Our trained U-Net maps land cover from Sentinel-2 imagery with backtests and limitations. The unchanged Seattle judging pool is 69 hazard-zone finds (43 built, 26 green), screened internally with footprints/canopy. A blind full-pool AI review returned 65 agreements, 0 disagreements, 4 uncertain, 0 missing: one AI review, zero human reviews, not independent ground truth. The four uncertain boxes remain in the pool pending a human decision. Built/green does not establish image-only discovery of construction sites, parks or liveable areas; a separate functional-category crop experiment uses supplied boxes and does not close that gap

LIMITS AND HAND-IN GAPS
- After exposure remains our count pending the organisers' rerun on ref 100a3899a9ca918e. read_sites measures today's population under saved polygons and echoes attributes; this is not after confirmation. Upload provenance and boundary/repair discrepancies remain open
- Landslide/liquefaction classes are 1 km; heat is 28 km. Finer display geometry supplies no finer hazard evidence. Unmodelled liquefaction ground is recorded separately, not counted safe; there is no live traffic or sensor validation
- Residual exposure, unresolved exposed buildings, local shelter shortfalls, biomass loss and all future-growth/design assumptions remain real limitations
- Judge repo access, hosted/prebuilt twin delivery, final accessible film, exact team/PangeAI organisation names, human bonus review, live rehearsal and portal submission are not established as complete. The README film link is pending and exact team/org names are absent. Hosting/publication/access/naming and submission require human action or approval
```

**Block PROMPT-V3** — `geoffrey-round3-prompt-v3.txt` (15093 bytes; SHA-256 `00ca0bebff0161ec6e2a407d4d62e07d897f692ca65e21a3fb519c5cc7ecdfd9`)

```text
You are reviewing a hackathon submission against the scoring text below. Score each criterion (Hazard-proof /30, Smart /15, Sustainable /15, Flair /40, Bonus /10, total /110), give the reason for each score in 1-3 sentences, then name the three fixes that would raise the total most, each with the points you expect it to add. Be concrete and strict. Answer from the text only; do not compute on map layers.

SCORING TEXT (scoring descriptions from the challenge brief; rules and organiser clarifications condensed)
100 points plus up to 10 bonus
- Hazard-proof (30): Fewer people and buildings in harm's way than today's city in each worst case, hazard by hazard. PangeAI re-runs it with their tools
- Smart (15): Each system (power, transport, shade, shelters) cites the numbers that place it. They re-check five
- Sustainable (15): Clean power sited on the solar and wind atlases, and land kept green or carbon-rich against today (land cover, biomass, soil carbon)
- Flair (40): Creativity, looks, the flythrough, and the utopia features added beyond the minimum, each passing the same checks
- Bonus: own model (+10): A model we train that spots what already stands in a hazard zone from satellite images alone (buildings, building sites, parks, liveable areas). They check 10 of its finds by eye against the imagery and their hazard layers
Rules: judges get only the GitHub repo and what it links to; inaccessible evidence is not judged. They re-run five random numbers from the tool-call log; one made-up number zeroes that category. Own-data numbers count when source and step are logged; show disagreements with the toolkit. The twin must open and play the worst cases to be judged at all. The live pitch is a 3-minute fly-through ending with worst cases on. Everything is judged inside the city boundary. Stating data limits counts toward proof. Organiser clarifications: scored zones stay fixed; defences do not erase exposed people/buildings; a rise elsewhere can cost points; quake is scored through liquefaction and city-wide heat can be neutral

SUBMISSION CARD (repository evidence audited on 6 December; proposal/model results, not delivered infrastructure or organiser-certified safety)

City: Seattle, 709,946 residents (find_place boundary ref c5eb1ec14f218590; check_city receipt 91365d9e4bb2bf67). Plan: "compact sponge city". The solver relocates 220,858 residents into blocks scored at 8 storeys on 921.6 ha, and converts 1,549.7 ha of freed built footprint into park (1,336.0 ha) and wetland (213.7 ha). Mean move 0.46 km and 99.4% within 3 km are district-flow approximations: moves inside a roughly 2 km solver district count as zero, not measured household journeys. Receiving cells have no share in the five scored zones and exclude one nominal 100 m grid-neighbour ring around flood and wildfire zones, not a surveyed 100 m setback. Buildings in eight historic districts are retained while exposed residents are rehoused under the solver's rules; retaining buildings does not establish safety for workers or visitors

The committed whole-city GeoJSON has 21,990 cell shapes and 709,946.172 summed residents, within the local conservation tolerance of check_city's 709,946.106. The repo reports saved ref 100a3899a9ca918e as a merged 3,173-feature upload, not the identical per-cell representation. Its reported 89 upload calls and the five final-ref read-back call IDs are absent from data/calls; the documented 48 attribute spot checks are not a complete geometry/exposure check. The save notes report repairs to 21 of 26 merged shapes, 15 outside-boundary flags and one returned shape about 63,000 m2 smaller. Their effect on judging is unresolved; the organisers' attribute-based rerun is pending

HAZARD-PROOF (today's residents/built m2 = toolkit check_city; all after values and both building-count columns = our model; rounded display)
| Hazard | Residents today | After | Built m2 today | After | Buildings today | After |
| River flood 1-in-500 | 11,079 | 3 | 6,632,922 | 4,807,058 | 8,357 | 3,281 |
| Coastal flood (storm tide 2100) | 2,872 | 0 | 1,944,458 | 1,472,256 | 2,022 | 1,108 |
| Landslide | 149,575 | 6,052 | 12,553,120 | 2,297,625 | 70,241 | 5,494 |
| Liquefaction | 81,020 | 654 | 9,613,133 | 4,629,965 | 30,330 | 3,514 |
| Wildfire edge | 15,836 | 19 | 1,650,794 | 180,569 | 9,104 | 665 |
| Heat (28 km grid, no resident over threshold) | 0 | - | shown, not counted |
| Shaking >=0.1 g | 709,946 | - | city-wide; quake scored through liquefaction |
After residents/built area use exported 100 m cells and zone shares. Buildings are fractional footprint counts weighted by their cell's zone share; residential removal is proportional, heritage buildings stay. These are not individual engineering assessments. No scored row rises in this local model. The five hazard rows overlap and must not be added as unique people

Buildings on cells with no residents today account for river 3,252 of 3,281 and coast 1,107 of 1,108 remaining exposed buildings; landslide is only 2,236 of 5,494. Zero residential population does not mean zero people at work/school. Their removal, conversion or hardening is undecided. A server sample of 20 receiving cells found 0 in the five scored zones; it did not validate all cells or after population. One-cell flood-buffer sensitivity: 46,032 residents today, 12,216 in plan, 0 new arrivals; this is spatial widening, not a more extreme return period

SMART (four modelled systems)
- Power: potential solar capacity on plan roofs outside both flood zones is 2,288.2 MWp; the comparable dry-roof figure today is 2,997.4 MWp. Cooling peak 451.1 MW; 5,387.7 MWh battery models cooling through a 72-hour grid cut, not all services. 4 of 30 substations are on flood-zone cells. In our graph model, the original worst single loss leaves 95,939 dark today and 104,265 with relocated population before microgrids. Seven microgrids cover 520,882 of today's residents: that selected loss leaves 0 fully dark, but 95,939 on critical supply only. A different selected loss still leaves 32,275 dark today. The plan comparison omits grid assignment for 37,084 residents on previously empty cells, so it is a lower bound, not a universal blackout guarantee
- Transport: 31.8% within 500 m of railway lines today and in plan. The 22 proposed passenger stops reach 141,688 plan residents versus 97,434 today. Among 220,858 modelled movers, 27,338 (12.4%) are within 500 m of existing GTFS rail boarding points at old homes; 68,492 (31.0%) at new homes with existing plus proposed stops. These are straight-line cell-centre estimates, not walk-network access, new operating service or passenger capacity
- Shade: 96.8% within 300 m of green in plan versus 93.7% today is a proximity proxy, not measured tree shade. 102.4 ha are reserved for future trees. Rooftop-panel shading has an estimated 18.41 GWh/year cooling saving; installation and performance are assumptions
- Shelters: 86 proposed site cells outside the five scored zones cover 664,242 plan residents within 800 m versus 551,516 today, straight line. The 6,703 residual residents used here are a maximum-share lower-bound proxy over four ground hazards, not an exact five-hazard union; 96.4% reach ground outside those four zones within 400 m straight line. Capacity assumes clipped footprint x recorded/inferred floors x 50% usable / 4.5 m2/person, citing Sphere: 36,572 estimated places, 2 sites with no building count 0; 20,218 distinct places near residual cells = 3.02 per proxy resident. 6,119 reach a nonzero-capacity site, 584 do not. S01's nearest-site load is 32,781 against 3,038 estimated places. No allocation, availability, suitability, structural-survival or accessible-route survey proves shelter sufficiency. Separate SUMO runs on today's river-flood cohort simulate 1,974 cars: 95% arrive in 62.6 min with 3 assumed shelters, 49.0 min with 8; those are not evacuation times for the new plan or the 86-site scheme

SUSTAINABLE
- New-home footprint allocation: 921.6 ha, including 881.5 ha already built-up, 38.7 ha grass/crop and the remainder bare; 0 ha tree/water/wetland allocated under the WorldCover cell-share rule. That rule does not verify individual tree retention
- Modelled tree cover stays 9,735.2 ha; biomass carbon is 823,118 t C today and 821,010 t C after, a 2,107 t C upper-bound loss on the grass/crop build. This is not carbon no-loss. The illustrated whole-city architectural rebuild has no corresponding demolition/construction life-cycle carbon account
- A committed mapped planting design, separate from current biomass, targets +503.2 ha canopy and +43,487 t C by 2050 across 11,617 cells: 102.4 ha reserve plus assumed 30% canopy on new parks, none on wetland, at today's city ratio 86.4 t C/ha. Applying 3-30-300 to park area, establishment, survival and target growth are assumptions; there is no growth model or present carbon credit
- Solar potential 4,331.8 GWh/year = 46.7% of today's electricity is on all today's roofs, including flood-zone roofs; it is neither plan production nor installed generation. Wind screen: median 5.29 m/s at 100 m, 59.0 ha windy open ground, 0 ha eligible after the ground rules, 0 MW proposed
- Soil organic carbon 0-30 cm is a literature class-stock proxy: 1,897,936 t C today, 1,910,014 after (+12,078), not measured Seattle stocks or toolkit soil output. UNCCD global class coefficients 77.7/81.9/98.7/108.6 t C/ha map to built/park-grass/tree/wetland; 40.1 ha newly sealed and 1,549.7 ha unsealed drive the scenario. There is no attainment date, sequestration rate, construction-stripping or wetland-methane model; do not use it to cancel the biomass loss

FLAIR (implemented tools, illustrative design and unfinished delivery)
- Local browser twin via make dev, Node and uv, with an internet basemap: 300,581 source buildings in the explorer, worst-case layers, Today/Plan, cell numbers/receipts and a 180 s path. There is no README-hosted judge URL; the GitHub repo is private and judge access is unconfirmed
- Seattle 2080 whole-inhabited-city architecture rebuild landed at 659f976f (#i114); it retains analytical cell quantities while drawing illustrative architecture. Rendered heights/roofs are not the scored 8-storey/footprint ledger. One occupied cell with 1.7 planned residents has no modelled new building; its nearest-host association adds no audited housing capacity. Parcel access and inherited transport/building overlaps still need review. Landmark work and a matching final Blender/film export remain open. Rain Grove is a timber-collector landmark study, not proved refuge capacity or flood protection
- Editable 180 s pitch and 60 s film camera routes (#i127) are committed and end on the 500-year river map. They are camera paths, not a delivered video or rehearsed pitch; source-map/evidence/bonus inspections still need the explorer. The newer 0-10 river/coastal severity control draws model scenarios in both cities; its captions distinguish computed runs from interpolated pictures and fixed scored zones
- Own river-wave, coastal-bathtub, cloudburst, grid and evacuation scenarios use real source layers with explicit assumptions and numerical checks, separately from scored zones. Wave timing is assumed; the filmed wave uses the 100-year extent. The separate coastal bathtub still places 934 plan residents in water at its top level and connects lakes across the Locks; defences are not resolved. A balanced model is not a physical safety validation
- Response-agent tide/forecast/order replays exist for Kōchi and San Francisco; Seattle's landslide guardian is a separate rain-based prototype. They are retrospective decision-support experiments, not operational warnings or completed human validation; the optional Claude coastal decision call is documented as not run
- Heritage retention is an implemented rule; workplace safety and building-by-building retrofit remain unresolved. Autocity has a local agent/harness pipeline with toolkit sign-in and credit caps; current country constants support US/Japan and missing hazard coverage can block a run. "Any city" is not demonstrated coverage
- Sponge-street benefit is one Duwamish district test: 22.6 mm over one hour followed by one dry hour; at two hours, 730 plan residents in cells over 30 cm without storage versus 375 with initially empty finite storage, 83,167 m3 used of 132,855 m3 installed, no infiltration credited. Already-full storage leaves 730. Dimensions, facility space and capture are assumptions; no inlet-rate limit or concurrent coastal/river flood is modelled. Maximum absolute water-balance residual across the cases is 0.0034%; scored zones do not change
- Phasing is an assumed population-conserving sequence: receiving blocks/services by 2030, moves 25/50/75/100% by 2036/2050/2065/2080 in hazard-index order. It assumes construction capacity and does not model finance, consent, interim service or disruption
- README now has the local walkthrough. Film: tracked assembly scripts and a local silent 60-second rough cut exist, including demoreel intro/outro; no final zipped MP4 or YouTube link is delivered in README. Earlier assembly has team/org placeholders; the new cut uses low-resolution schematic studies and earlier architecture as well as real city shots. It needs consistent current geometry, final content and music. It is not a hand-in-ready recording of the interactive twin

BONUS
- Our trained U-Net maps land cover from Sentinel-2 imagery with backtests and limitations. The unchanged Seattle judging pool is 69 hazard-zone finds (43 built, 26 green), screened internally with footprints/canopy. A blind full-pool AI review returned 65 agreements, 0 disagreements, 4 uncertain, 0 missing: one AI review, zero human reviews, not independent ground truth. The four uncertain boxes remain in the pool pending a human decision. Built/green does not establish image-only discovery of construction sites, parks or liveable areas; a separate functional-category crop experiment uses supplied boxes and does not close that gap

LIMITS AND HAND-IN GAPS
- After exposure remains our count pending the organisers' rerun on ref 100a3899a9ca918e. read_sites measures today's population under saved polygons and echoes attributes; this is not after confirmation. Upload provenance and boundary/repair discrepancies remain open
- Landslide/liquefaction classes are 1 km; heat is 28 km. Finer display geometry supplies no finer hazard evidence. Unmodelled liquefaction ground is recorded separately, not counted safe; there is no live traffic or sensor validation
- Residual exposure, unresolved exposed buildings, local shelter shortfalls, biomass loss and all future-growth/design assumptions remain real limitations
- Judge repo access, hosted/prebuilt twin delivery, final accessible film, exact team/PangeAI organisation names, human bonus review, live rehearsal and portal submission are not established as complete. The README film link is pending and exact team/org names are absent. Hosting/publication/access/naming and submission require human action or approval
```

### Supplied prompts, answer notes and own reading

The following is the loop session's supplied note snapshot, copied without rewriting its claims. R3-3's variant descriptions record the follow-up input; Q1–Q3 record the answer topics and fragments. R3-4 likewise records the local-hosting, Smart and last-Flair-point topics, not full verbatim prompts. Its analysis is `4a32bcd8-a9c6-49fe-9892-03fa29e4ea40`; R3-3 is `ef2f9d93-315f-4aac-841a-ceb4fb8cc805`, both in R3-1's chat

**Reading note:** R3-3 variants are anchored, same-chat follow-ups, not a benchmark. R3-5 (v2 = 100) is also anchored: chat `z0rrtwsgluukpuxtxz4h46g6` had just scored v1 and seen its change list. Its +4 is superseded as a comparison by R3-6's independent fresh-chat runs above. R3-4 is a same-chat qualitative follow-up, not a new independent card score. The "not yet asked" hosting item in the earlier own-reading section is superseded by R3-4 below. The first two baseline reasons are combined in the source notes; do not attribute an unlabelled shared reason more precisely than the notes allow

**Block NOTES-R3** (SHA-256 `d72147c79df4e677c40f9f6e83dacb4a9ae510d0a6e73b14108dffddd4773434`)

```text
# Geoffrey round 3 — notes from the Claude session (momentum-resilient-city-6a), 6 December 00:15–01:00 PT

Source of every statement: PangeAI's product agent ("Geoffrey") in Felix's account, Free plan, through `mcp__pangeai__start_analysis`. [EVID-1]: "as stated by the product agent", never proof of how the judges score. Text only, no map computation asked.

## The card (v1, state of origin/main at ab7e752a)

Full text sent: `/Users/felix/Code/momentum-resilient-city/runs/sync/geoffrey-round3-card-v1.md` (copy it into the raw file as block CARD-V1). It is the README results section condensed: Seattle, compact sponge, shapes ref 100a3899a9ca918e, five-hazard table (residents, built m², buildings today/after), four Smart systems, Sustainable, Flair list (film "in production, not linked"), Bonus, limits. Prompt above the card: "You are reviewing a hackathon submission against the scoring text below. Score each criterion (Hazard-proof /30, Smart /15, Sustainable /15, Flair /40, Bonus /10, total /110), give the reason for each score in 1-3 sentences, then name the three fixes that would raise the total most, each with the points you expect it to add. Be concrete and strict. Answer from the text only; do not compute on map layers." plus the brief's scoring text and organiser rules.

## R3-1 and R3-2: baseline, two fresh chats

- R3-1 analysis 260337ee-dbdc-4809-a860-90da04f5950e, chat k9h5nkfjhcl1umfbf5y85zkv: Hazard 28, Smart 14, Sustainable 11, Flair 35, Bonus 8 = **96**
- R3-2 analysis c9a9f5ac-5ace-40b5-a0be-c826479ca00d: Hazard 28, Smart 14, Sustainable 12, Flair 36, Bonus 6 = **96**
- Noise: total identical, per category 0 to 2 apart (round 1: 74 vs 79)
- Reasons, both: Hazard −2 for buildings left in zones on cells without residents, use undecided (R3-1) / 6,703 residents left and "after" is own model (R3-2). Smart −1: shelter capacity unspecified (R3-1) / rail share unchanged 31.8% (R3-2). Sustainable: biomass −2,107 t C, soil carbon not quantified, planting not counted. Flair: film not linked, features "less judge-ready". Bonus: blind review pending; classes narrower than "buildings, building sites, parks, liveable areas"
- Top fixes R3-1: (1) carbon: soil-carbon proxy, biomass not below today, canopy as committed layer, +4; (2) film linked + README guide, +3; (3) decide exposed buildings, +2
- Top fixes R3-2: (1) bonus: 10 random finds checked by eye, table with screenshots, +4; (2) film + every flair feature runnable from README, +4; (3) carbon, +3

## R3-3: five variants, each alone, follow-up in chat k9h5nkfjhcl1umfbf5y85zkv (analysis ef2f9d93-315f-4aac-841a-ceb4fb8cc805)

| Variant | Hazard | Smart | Sust. | Flair | Bonus | Total |
|---|---|---|---|---|---|---|
| Baseline (R3-1) | 28 | 14 | 11 | 35 | 8 | 96 |
| V1 zero residual (0 residents in all five zones, +19,353 movers, +78.5 ha, buildings unchanged) | 29 | 14 | 11 | 35 | 8 | 97 |
| V2 every building left in a flood zone gets a stated use (schools out, port/industry non-occupied, wet-floodproofed), counts unchanged | 29 | 14 | 11 | 35 | 8 | 97 |
| V3 carbon closed (38.7 ha grassland out of the build so biomass = today; park canopy 400.8 ha as committed mapped layer, separate row; soil-carbon proxy from literature per class) | 28 | 14 | 14 | 35 | 8 | 99 |
| V4 Flair package (film as zipped MP4 linked on first screen, README guide + screenshots, sponge streets 730 to 375, phasing 2030–2080) | 28 | 14 | 11 | 39 | 8 | 100 |
| V5 bonus: 10 random finds checked by an outsider, 9 of 10 pass | 28 | 14 | 11 | 35 | 9 | 97 |

Its answers:
- Q1 "Yes, a building with 0 residents inside a fixed flood zone still counts against Hazard-proof." A stated non-occupied flood-tolerant use does not change the count but "would improve my Hazard-proof score by +1 point overall"
- Q2 Going from 6,703 to 0 "is worth the extra 19,353 people moved ... does not penalise relocation volume directly". Could only hurt indirectly through Sustainable, Smart access or Flair credibility
- Q3 Best points per hour: V5 (+1) if an outside reviewer is found quickly; else V2 (documentation)

## Own reading (labelled as ours)

- Largest open gain is Flair packaging (+4) and carbon (+3); zero residual and buildings rule +1 each; bonus check +1 (R3-3) to +4 (R3-2)
- The agent cannot open a twin or watch a film, so its Flair figure is about how the README presents them; human judges watch the film
- Not yet asked: hosted twin URL vs local `make dev`; repository visibility; team/org name

## R3-4: twin hosting, Smart, last Flair point (follow-up in chat k9h5nkfjhcl1umfbf5y85zkv, analysis 4a32bcd8-a9c6-49fe-9892-03fa29e4ea40)

- Q4 twin only local (`make dev`): "about 15–25 points, mainly in Flair /40; in the harshest reading, the whole entry risks being treated as not judgeable". Flair would drop to "around 15–20/40". A hosted static copy (GitHub Pages) "would largely remove that risk"; a recorded video is "useful, but not enough by itself"
- Q5 shelter capacity per site from building floor area (footprint x floors / 2 m² per person) plus places per resident for the 6,703 still in zones: "probably the missing Smart point", 14 to 15. Share of the 220,858 movers within 500 m of a rail stop today vs after: "+0 to +1"; both together "clearly supports 15/15"
- Q6 the last Flair point after V4 (39 to 40): one "worst-case day" fly-through centred on Rain Grove as a refuge district: wetland filling, sponge streets storing water with depth markers, microgrid lights on, shaded routes to shelters, capacity-checked shelters, historic districts kept, receipt pop-ups

## R3-5: card v2 after #i128, #i129 and the README guide (follow-up in chat z0rrtwsgluukpuxtxz4h46g6, analysis b390c8e7-6630-4731-b13a-3d52ef0e3b95)

Card v2 = v1 with the updates in runs/sync/geoffrey-round3-card-v2.md (mover transit, shelter capacity, planted layer, soil proxy, sponge streets, phasing, README guide; film still a placeholder, twin still local).

| Card | Hazard | Smart | Sust. | Flair | Bonus | Total |
|---|---|---|---|---|---|---|
| v1 (same chat) | 28 | 14 | 12 | 36 | 6 | 96 |
| v2 | 28 | 15 | 13 | 38 | 6 | 100 |

Its three fixes now: bonus eye-check of 10 random finds (+4); biomass loss of 2,107 t C (move the grassland build onto built-up land, or make 2050 planting countable with a growth assumption) (+2); film linked, hosted or prebuilt twin (+2).

## R3-6: corrected comparison, independent fresh chats (asked by Felix 01:05 PT: "sind das wirklich faire benchmarks? also unabhängig voneinander und nicht im gleichen chat?")

R3-5 (v2 = 100) is ANCHORED: same chat that had just scored v1 and seen the change list. R3-3 variants are anchored too (one chat, follow-ups). Corrected comparison below: every run a fresh chat, prompt = byte-identical instruction header (runs/sync/geoffrey-round3-prompt-header.txt) + card; full texts runs/sync/geoffrey-round3-prompt-v1.txt and -v2.txt. v1 runs are R3-1 and R3-2 (same header word for word, reused).

| Card | Run | Analysis | Hazard | Smart | Sust. | Flair | Bonus | Total |
|---|---|---|---|---|---|---|---|---|
| v1 | R3-1 | 260337ee-dbdc-4809-a860-90da04f5950e | 28 | 14 | 11 | 35 | 8 | 96 |
| v1 | R3-2 | c9a9f5ac-5ace-40b5-a0be-c826479ca00d | 28 | 14 | 12 | 36 | 6 | 96 |
| v1 | mean (range) | | 28 (0) | 14 (0) | 11.5 (1) | 35.5 (1) | 7 (2) | 96 (0) |
| v2 | R3-6a | 47b19b24-7d96-49b1-896a-0680cdc384b2 | 29 | 12 | 11 | 35 | 8 | 95 |
| v2 | R3-6b | 9a5dc5e3-91dd-472e-aba7-02ff5a29d8b9 | 29 | 13 | 11 | 36 | 8 | 97 |
| v2 | mean (range) | | 29 (0) | 12.5 (1) | 11 (0) | 35.5 (1) | 8 (0) | 96 (2) |

Reading: the v1/v2 difference (mean 96 vs 96) is NOT larger than the run-to-run spread (0 to 2). Independently scored, the round-3 changes show no measurable gain. Smart went DOWN (14 to 12.5): both v2 runs cite the disclosed shelter gaps (584 residual residents without reachable capacity, one site loaded 32,781 against 3,038 places) and straight-line transit access. This repeats round 1's H8: a number that reveals a weakness the agent had not seen is counted against us. Sustainable did not move: both still cite the 2,107 t C biomass loss and the 38.7 ha of grassland; the soil proxy and the planted layer did not earn points. Flair did not move: film still a placeholder.

Fixes named in fresh v2 runs: carbon no-loss (move the grassland build, +4 both); shelter local capacity for all 6,703 + walk-network transit with service assumptions (+3 both); film + blind bonus table (+4 both).

## R3-7: card v3 (truth audit of v2 against origin/main, written by "Codex: scoring card truth audit"), two fresh chats

Prompt: same header + card v3 (runs/sync/geoffrey-round3-prompt-v3.txt; card sha256 f4c48466...). Note: card v3 carries its own condensed scoring block, so the scoring text is not byte-identical to v1/v2.

| Card | Run | Analysis | Hazard | Smart | Sust. | Flair | Bonus | Total |
|---|---|---|---|---|---|---|---|---|
| v1 | R3-1 / R3-2 | see R3-6 | 28 / 28 | 14 / 14 | 11 / 12 | 35 / 36 | 8 / 6 | 96 / 96 |
| v2 | R3-6a / R3-6b | see R3-6 | 29 / 29 | 12 / 13 | 11 / 11 | 35 / 36 | 8 / 8 | 95 / 97 |
| v3 | R3-7a | 920e866c-0d47-4912-ad8f-b3a2d94f0e2b | 22 | 10 | 6 | 21 | 2 | 61 |
| v3 | R3-7b | 943de4ae-a810-462f-acec-d2cd9d4c7eaf | 21 | 8 | 6 | 22 | 3 | 60 |
| v3 | mean (range) | | 21.5 (1) | 9 (2) | 6 (0) | 21.5 (1) | 2.5 (1) | 60.5 (1) |

v3 vs v1/v2: −35.5 points, far beyond the 0-2 run spread. Gaps it names (both runs): judge access (private repo, no hosted twin, no final film/link, placeholders) +10 to +13; bonus AI-only review, no human by-eye check, classes only built/green +6 to +8; Hazard audit trail (upload/read-back call logs absent from data/calls, merged 3,173-feature upload, 21 repairs, 15 outside-boundary flags, exposed zero-resident buildings undecided) +6 to +8 (R3-7b); Sustainable: solar figure is today-roof potential incl. flood roofs not plan generation, biomass loss, proxy soil, no life-cycle carbon +5 to +7.

Our reading (hypothesis, not tested): the drop has two causes that this test does not separate: (1) real gaps v1/v2 left out (private repo, film not ready, missing upload call logs, AI-only bonus review, solar = today-roof potential); (2) v3's audit wording ("not X, not proof of Y" in nearly every line), which round 1 showed costs points by itself (limits paragraph 64 vs 74/79). A test that separates them: v3 facts in v1's neutral wording.
```


## Round 4

6 December, source notes headed about 01:45 PT (as supplied, not a verified timestamp for each analysis). Felix's 01:40 PT request is retained in NOTES-R4 below. Source: Geoffrey loop session momentum-resilient-city-6a, PangeAI product agent in Felix's account, three fresh text-only chats with different roles and the same scenario input

**As stated by the product agent, never the judges' rubric.** These are the supplied loop-session notes with analysis ids and selected verbatim fragments, not complete verbatim response exports. Full role-specific prompts and unabridged answers were not supplied; no missing text is reconstructed. No twin, film, shapes or receipts were inspected by these text-only interviews, and no answer supplies a toolkit receipt for our numbers

SCENARIO-R4 is the exact supplied scenario snapshot, described by the source as written from card v3. Its figures are historical test inputs, as heard in the supplied scenario, not a fresh audit of main or an adopted update. In particular #i134 is revising the plan; a mean distance near 500 m does not establish the distance travelled by any household

### SCENARIO-R4

```text
SCENARIO (hackathon entry "Utopia vs the Earth": one real city, unlimited money, everyone stays housed, every hazard at its worst case in PangeAI's data; judged on Hazard-proof 30, Smart 15, Sustainable 15, Flair 40 for creativity, looks, the flythrough and features beyond the minimum, Bonus 10 for an own satellite model; zones are fixed, only where people and buildings sit changes the score)

City: Seattle, 709,946 residents. Hazards in the data: river flood (1-in-500), coastal storm tide 2100, landslide, liquefaction (1 km classes), wildfire edge; heat is one 28 km cell, shaking covers the whole city.
Plan "compact sponge city": a solver moves about 220,000 residents (31%) out of all five zones into 8-storey blocks on about 920 ha next to today's town (mostly already built-up land, 39 ha grassland), mean move about 0.5 km; about 1,550 ha of freed land become park and wetland. Historic districts keep their buildings, their residents move. Phased over 2030-2080. Residents in zones fall 95-100% per hazard in our own count; buildings without residents (port, industry, schools) mostly stay in the flood zones, their use undecided; about 6,700 residents stay in a zone.
Systems: rooftop solar (potential of today's roofs, no plan generation figure), battery and 7 microgrids from our grid model; 22 proposed rail stops; green within 300 m as shade proxy; 86 shelter sites with capacity from building floor area, aggregate surplus but one site overloaded and 584 residents without a site in reach. Sponge streets tested in one district (cloudburst: residents in deep water 730 to 375).
Presentation: a local browser 3D twin (worst-case layers, today/plan toggle, click a cell for numbers and receipts, 180 s camera path), an illustrative "Seattle 2080" architecture model, own flood/cloudburst/grid/evacuation simulations, a response-agent prototype, an "Autocity" page that runs the solver for another city, a 60 s film in rough cut. Bonus: a U-Net on Sentinel-2 finds built-up and green land in hazard zones, reviewed by one AI, no human.
Known gaps: repo private, twin not hosted, film not final, "after" numbers are our own count pending the organisers' re-run, biomass down 2,107 t C, no life-cycle carbon.
```

### NOTES-R4 — supplied answers and loop-session triage

The R4-1, R4-2 and R4-3 sections below retain the source's answer summaries, quoted fragments and analysis ids exactly. Its final Triage section is the supplying Claude session's reading, not Geoffrey's answer

```text
# Geoffrey round 4 — the scenario attacked (Claude session momentum-resilient-city-6a, 6 December ~01:45 PT)

Felix, 01:40 PT (dictated): "lassuns noch intems mit them chanlengen undser szenraio und verbessern. lets go". [EVID-1]: statements of PangeAI's product agent, not the judges' rubric.
Input in every chat: the same short, truthful scenario text runs/sync/geoffrey-r4-scenario.md (written from card v3), three fresh chats, each with a different role. Text only.

## R4-1 hostile hazard expert (analysis 47d6172e-13cd-4f52-912e-8ef3bfee69f4)
Verbatim summary line: "it moves nighttime residential exposure but does not prove that the city can survive, function, evacuate, recover, or remain socially legitimate under Seattle's real compound hazards."
Five attacks, ranked (verbatim titles):
1 "You have not solved Seattle's dominant hazard: earthquake-driven system failure." Fix: seismic resilience as primary design constraint, geotechnical screening of receiving areas, immediate-occupancy design, retrofit, redundant lifelines
2 "Counting only residents is a false safety metric; you leave the city's functions in the hazard zones." Fix: functional exposure metric (population by time of day, jobs, schools, hospitals, emergency facilities, utilities, freight, hazardous sites, wastewater, port)
3 "The relocation geography is physically and socially under-specified." Fix: relocation compact (parcel phasing, temporary housing, right to return/stay, anti-displacement, school/job continuity, capacity tests per receiving neighbourhood)
4 "Several hazard assumptions are too coarse or Seattle-naive." (28 km heat, 1 km liquefaction, landslide runout, groundwater rise, tsunami, smoke, pluvial/CSO, compound events) Fix: Seattle-specific multi-hazard design basis
5 "The sponge-city, shelter, and microgrid claims are not yet city-operability claims." (contaminated lowlands for wetland, one-district sponge test, green-within-300 m proxy, local shelter failure, today-roof solar) Fix: neighbourhood operability standards

## R4-2 strictest judge (analysis 216ba95a-a774-4495-b8bc-abbf110e51f6)
Would not believe / re-check first:
1 "220,000 residents moved, mean move about 0.5 km": wants origin/destination table, median, 90th percentile, max
2 "Residents in zones fall 95–100% per hazard": wants organiser rerun, per-hazard counts, overlap handling, the 6,700 by hazard
3 "8-storey blocks on about 920 ha house about 220,000 residents": wants a land budget (floor area, household size, net density, streets, schools, services)
4 "1,550 ha of freed land become park and wetland": wants freed-land classification (demolished, retained, park, wetland, contaminated/industrial, historic, infeasible) and wetland hydrology/contamination/maintenance
5 shelter aggregate surplus: wants shelters outside zones, walk-time catchments, route survivability, zero unserved
Judge would most miss: (1) "The plan may 'save residents' while leaving the city's functions in hazard zones" (critical facilities layer); (2) "The sustainability story is under-proven" (life-cycle carbon, carbon budget, payback); (3) "The 'own satellite model' bonus is likely over-credited" (labelled validation, confusion matrix, human review)

## R4-3 Flair (analysis 0e353266-a05b-4a1c-98f1-19492a0cca00)
Flair today "about 29/40"; with 10 focused hours "35–36/40". Main risk: judges experience "many models and layers" rather than "one unforgettable urban transformation".
Ranked by points per hour: (1) scripted three-act 3-minute fly-through (Earth attacks / city moves, but barely / worst case on), 2 h, +3 to +3.5; (2) before/after/worst-case scoreboard overlay in the fly-through, 1.5 h, +2 to +2.5; (3) 60 s film as trailer not report, 2 h, +2 to +2.5; (4) label the buildings left in hazard zones visually (no overnight housing, working waterfront, cultural shell, floodable civic landscape...), 1.5 h, +1.5 to +2; (5) one household's journey (old home becomes wetland, new block 500 m away, park, rail, shelter, microgrid), 3 h, +2.
Signature idea: "The 500-Metre Utopia": residents as lights move a short distance, old neighbourhood turns blue-green, then all worst cases switch on. Closing line: "The Earth gets room. Seattle stays home." (film alternative: "We did not defeat the Earth. We gave it room.")
Cut: Autocity to one sentence; response agent to a 5 s cameo; U-Net detail out of the Flair pitch; reframe rooftop solar as "solar-ready roofs and batteries support seven resilience microgrids"; few architecture beauty shots; no "everything is solved" claim.

## Triage (Claude session; our reading)
Holds up and appears in two or three chats: functional/critical-facility exposure (R4-1 #2, R4-2 miss 1, R4-3 #4); relocation proof: move-distance distribution, land budget, freed-land classification (R4-1 #3, R4-2 #1 #3 #4); life-cycle carbon (R4-2 miss 2); Flair story package (R4-3).
Already owned elsewhere: remaining-building uses (#i134), Seattle Fault loss and wildfire spread (#i138), river/coast physical flood (#i139), landslide runout (#i137), bonus outside reviewer (#i135), static twin (#i136), film shots (#i131).
```

### Source integrity

The fenced blocks preserve the supplied UTF-8 files byte for byte, including final newlines

| Block | Supplied local source | Bytes | SHA-256 |
|---|---|---:|---|
| SCENARIO-R4 | `runs/sync/geoffrey-r4-scenario.md` | 2224 | `71494adfa13f7a0cb1eeda051b6b6885de6306a25c4c38e5bb9cd2a363e8d9fd` |
| NOTES-R4 | `runs/sync/geoffrey-round4-notes.md` | 5130 | `702545bd1391be04435b45a04f5f707b2478ac0e561c73d6f1e785791d65cd13` |
