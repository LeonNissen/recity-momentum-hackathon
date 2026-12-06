# Flair: scientific criteria to score our city

Web research on 5 December 2026. Florian asked for "criteria to score a city which has flair according to the benchmark of the hackathon", preferably scientific. Companion to [city-design-principles.md](city-design-principles.md), section 5, which lists showpiece projects. This doc says how to **measure** them.

Sources were read as abstracts and search summaries, not in full. Figures that we did not see confirmed in a source are marked **unverified**.

## What the judges actually score

The brief gives Flair 40 points: "Creativity, looks, the flythrough, and the utopia features added beyond the minimum, each passing the same checks" ([challenge site](../raw/pangeai-challenge-site.md), line 172). There are no published sub-weights and no formula, so the judges will rate it by eye. Three rules still apply:

- "Each passing the same checks": a Flair feature must respect the locks, survive the worst cases and cite its numbers
- One made-up number from the call log zeroes the category. With 40 points, Flair is the most expensive category to lose
- Judges see a 3-minute flythrough that ends with the worst cases switched on, plus a 1-minute film

**How to use this doc.** We cannot predict the judges' marks. We can (1) make every Flair claim a measured number with a receipt and (2) use established measures to pick and tune features. That way an "it looks nice" moment comes with "and here is the measure".

## The rubric: four parts, each with a scientific measure

The split into four parts follows the wording of the brief. **The 10 points per part are our assumption**, not the organisers'.

| Part | Our weight | Scientific basis | What we measure | Compared against |
|---|---|---|---|---|
| A. Creativity | 10 | Consensual Assessment Technique (Amabile); creativity defined as novelty plus usefulness | Blind ratings of each feature for novelty and fit, 1 to 7, with inter-rater agreement | Precedent list in city-design-principles F1 to F14 |
| B. Looks | 10 | Ewing and Handy's five urban design qualities; Kaplan preference matrix; Place Pulse 2.0 and ScenicOrNot perception; Green View Index; fractal skyline | Per street segment and per rendered view, today versus utopia | Today's city in the same twin |
| C. Flythrough | 10 | Lynch's five elements of the city image; Cullen's serial vision | A scripted tour that covers all five elements, worst case at the end, technical floor met | Checklist |
| D. Beyond the minimum | 10 | Jacobs's four conditions (tested by De Nadai et al.); 15-minute access (Abbiasov et al.); scenic beauty and wellbeing (Seresinhe et al.) | Measurable benefit per feature, hazard check passed, receipt | Today's city |

### A. Creativity: novelty and fit, rated blind

**Basis.** The Consensual Assessment Technique (CAT) asks independent judges with domain knowledge to rate products against each other. Research treats it as the "gold standard" for creativity ratings, with inter-rater reliability usually 0.80 to 0.90. Non-expert raters agree less well ([Baer and Kaufman, Rider](https://www.rider.edu/sites/default/files/2024-05/GoldStandard.pdf); [Cseh and Jeffries critique](https://knowledge.lancashire.ac.uk/id/eprint/28402/1/28402%20CsehJeffries_A%20scattered%20CAT%20A%20critical%20evaluation%20of%20the%20Consensual%20Assessment%20Technique%20for%20creativity%20research.pdf)). Most creativity research uses the standard definition: an idea must be **novel** and also **useful** (or appropriate).

**Our procedure**

1. List every Flair feature as an anonymous one-line card with its picture
2. Have at least 5 raters score each card for **novelty** (seen it before?) and **fit** (does it solve a real problem in this city's hazards?), 1 to 7. Raters can be teammates, other hackathon teams and several LLM raters scored separately
3. Report the mean and the agreement (ICC or Cronbach's α). Keep features scoring at least 5 on both. Rework or drop features that are novel but don't fit
4. **Dual-use count, our own measure:** the number of the four criteria (Hazard-proof, Smart, Sustainable, Flair) that a feature serves. The design-principles doc argues that the most-loved spaces are disguised infrastructure, so features that serve 3 or 4 criteria come first

### B. Looks: measurable urban aesthetics

| ID | Measure | Basis | How we compute it in the twin |
|---|---|---|---|
| L1 | **Enclosure, human scale, transparency, complexity and imageability** | Ewing and Handy 2009, *J. Urban Design* 14(1): an expert panel rated filmed streets. These five qualities could be measured from physical features of streets ([summary](https://housingandcommunityregeneration.nd.edu/research/measuring-the-unmeasurable-urban-design-qualities-related-to-walkability/), [field manual](https://activelivingresearch.org/sites/activelivingresearch.org/files/FieldManual_071605.pdf)) | From buildings with heights: street-wall share, height-to-width ratio, visible sky share, building count and height variety per segment. Item list to check against the field manual. Active ground floors, windows and street furniture are design inputs we declare, not data |
| L2 | **Coherence, legibility, complexity, mystery** | Kaplan and Kaplan preference matrix: environments are liked when they are easy to understand (coherence, legibility) and invite exploration (complexity, mystery) ([overview](https://www.doc.cc/articles/landscape-theory)) | Legibility: share of the city within sight of a landmark (viewshed from L5 landmarks). Mystery: curved or deflected paths, partly hidden views along the tour |
| L3 | **Perceived beauty and liveliness** | Place Pulse 2.0: 1.17 M pairwise votes on 111 k street images from 56 cities on six scales (safe, lively, beautiful, wealthy, boring, depressing); CNNs predict them ([Dubey et al., ECCV 2016](https://arxiv.org/abs/1608.01769)) | Score the same street-level twin frames before and after. Use a pretrained Place Pulse model or a vision-language model. GPT-4o reached Spearman ρ = 0.76 against Place Pulse attractiveness in one study ([MDPI Buildings 2025](https://mdpi.com/2075-5309/15/16/2970)). **Caveat:** models agree less with people on synthetic images ([arXiv 2509.14574](https://arxiv.org/html/2509.14574v2)), and Place Pulse models transfer badly to cities unlike their training set. This is supporting evidence, not proof |
| L4 | **Scenicness** | ScenicOrNot: 1.5 M ratings of 200 k British outdoor photos, predicted by a CNN ([Seresinhe et al. 2017, R. Soc. Open Sci.](https://pmc.ncbi.nlm.nih.gov/articles/PMC5541537)). People report more happiness in scenic places, including built-up areas and after controlling for green space ([Seresinhe et al. 2019, Sci. Rep.](https://pubmed.ncbi.nlm.nih.gov/30872776/)) | Same frames as L3, scenicness before versus after |
| L5 | **Green View Index (GVI)** | Share of green pixels in street-level images, from Li et al. 2015 and MIT's Treepedia ([code](https://github.com/mittrees/Treepedia_Public); [deep-learning version](https://ar5iv.arxiv.org/html/1912.02109)) | Segment twin street frames, or compute from real street imagery for today. Links to the 3-30-300 tree rule (city-design-principles, Smart) |
| L6 | **Skyline fractal dimension** | People prefer mid-range fractal dimension, D ≈ 1.3 to 1.5, and Taylor reports lower stress ([Taylor 2006](https://is.muni.cz/el/phil/podzim2015/DU2727/Taylor_Reduction_Stress_Using_Fractal_Art_and_Architecture_2006.pdf)). **Caveat:** shown mostly with patterns on screens, other studies find a peak of 1.17 to 1.38, and the "60% less stress" figure traces to one source ([review](https://pmc.ncbi.nlm.nih.gov/articles/PMC8416160)) | Box-counting on the rendered skyline silhouette from the tour's key viewpoints, before versus after. Treat it as a design target, not a claim of a health effect |

### C. Flythrough: the 3 minutes the judges see

**Basis.** Lynch's *The Image of the City* (1960) found that people remember cities by **paths, edges, districts, nodes and landmarks**. Cullen's *Townscape* (1961), in his "serial vision", explains that a walk feels rich when views are revealed one after another. Both are classic design theory, not statistical findings.

| ID | Criterion | Pass condition |
|---|---|---|
| T1 | Lynch coverage | The tour shows at least one of each of the five elements, labelled on screen |
| T2 | Serial vision | A revealed view comes at least every ~20 s (**our choice**): a turn, a gap, then the showpiece |
| T3 | Day then worst case | Each showpiece is shown in normal use, then working during its hazard. The last 30 s run all worst cases (required by the brief) |
| T4 | Every stop opens its numbers | Clicking opens the project card with its `call_id`. Judges may click |
| T5 | Technical floor | The twin opens from the repo link, holds a smooth frame rate on a laptop and plays the worst cases. If it does not open, nothing is judged |
| T6 | Before/after device | Slider or toggle between today and the utopia on the same view, as the team discussed (transcript 4) |

### D. Features beyond the minimum: proven benefit, passed checks

Each feature gets a card with four fields. If any field is empty, the feature stays out.

1. **Check passed:** outside each worst-case zone, or shown to work in it, with the toolkit `call_id`
2. **Benefit measure** from the literature (table below), as a before/after number
3. **Receipt:** the source and step of that number in the call log
4. **Limit:** where the data stops (28 km heat grid, 1 km landslide and liquefaction classes, no traffic data). The brief counts this toward proof

| ID | Benefit measure | Evidence | Computable here |
|---|---|---|---|
| B1 | **15-minute access:** share of residents within a 15-minute walk of daily services | Abbiasov et al. 2024, *Nat. Hum. Behav.* 8:445–455: across 40 M US devices, access explained about 80% of the variation in local trip share between metros and 74% within them; median resident makes 12% of trips locally (NBER version). Caveat: more local use correlates with more experienced segregation for low-income residents ([paper](https://senseable.mit.edu/papers/pdf/20240205_Abbiasov-etal_15-minuteCity_NatureHB.pdf)) | Walking isochrones on the street network from homes to services, today versus utopia |
| B2 | **Jacobs's vitality conditions:** mixed use, short blocks, buildings of mixed age, density | De Nadai et al., WWW 2016: mobile phone activity in six Italian cities supports Jacobs's four conditions ([arXiv 1603.04012](https://arxiv.org/abs/1603.04012)) | Land-use mix entropy, block length, density per district from our re-housing plan. Building age where data allows |
| B3 | **Scenic and green exposure where people live** | L4 and L5 above, weighted by residents | GVI and scenicness per resident, today versus utopia |
| B4 | **Resilience hubs that are also civic places** | city-design-principles F7 | Residents within walking range of a hub on safe ground (also counts for Smart, shelters) |
| B5 | **Defensive scenarios beyond nature**, for example grid outage | Issue board, grid-attack item: residents left without power, before versus microgrids | N-1 and N-k removal on toolkit substations |

## One number for the pitch: the Flair index

To show "more flair than today" in the same before/after form as the other criteria:

**Flair index = mean of the normalised changes against today** for L1 to L6 and B1 to B3, each scaled 0 to 1 between today's value and a stated target. A target can be a GVI of 30% (**unverified** as a standard; Treepedia reports city values for comparison). Show the index next to its parts, never alone. Every part links to its receipt. The weights are equal, and saying so is more honest than tuning them.

## Risks

- **A made-up number zeroes Flair.** Aesthetic model scores (L3, L4) are our own computations. Log the model, the input frames and the step, as the brief requires for own data
- **Model scores on renders are weak evidence.** Present them as "a model trained on human ratings scores our streets higher", with the caveat on screen
- **Rated creativity is ours, not the judges'.** Use it to choose features. Don't pitch our own ratings as proof
- Lynch, Cullen and Kaplan are design theory with mixed empirical support. Ewing and Handy, Place Pulse, ScenicOrNot, GVI, De Nadai and Abbiasov are measured studies

## Open points

- Ask the organisers whether Flair has sub-weights, and whether the 1-minute film is scored or only shown
- Pick the L3/L4 model: pretrained Place Pulse CNN (open weights needed) or a vision-language model with a fixed prompt, logged
- Check the L1 item list against the Ewing and Handy field manual before building the measure
