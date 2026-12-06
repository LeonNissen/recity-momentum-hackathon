# Pitch draft — The Earth gets room. Seattle stays home

Draft narration for Felix; #i5 remains a separate spoken rehearsal. The three-act camera route is #i152, revising #i127. Geoffrey's round-four suggestion is feedback from PangeAI's agent, not a new judges' rubric. Felix authorized the scripted fly-through on 6 December; no interactive UI is required

Open `/future.html?path=seattle-pitch-2080&presentation=1`. It starts without interaction, hides the controls, plays 174 authored seconds and holds the final worst-case state. The remaining six seconds are timing headroom, not another shot. The clock includes slow rendering and scenario transitions during playback; cold model loading occurs before playback begins. Measure on the presentation machine with `node future/check-pitch.mjs <base-url> <output-directory>`; local receipts and screenshots go under `runs/flythrough/`

Measured in Chrome 158.0.8127.108 at 1600×1000 on the adopted zero-zone plan and freshly rebuilt model: **175.80 seconds of uninterrupted 1× playback**, all three acts, all five source-zone edges and RP500 retained, zero page/HTTP errors. Navigation-to-ready was **3.56 seconds**, recorded separately with uncontrolled browser cache state; an earlier model run took 37.66 seconds to become ready and 175.00 seconds to play. Preload with `&autoplay=0` before the live pitch, then press Space to start. Latest local receipts and the three established-act stills are in `runs/flythrough/three-act-rebuilt/`; the live URL still autoplays by default

The scoreboard reads `results/numbers.json` at build time. Every resident/building count carries that file's receipt ID, and tests compare it with `results/exposure.csv`. Rebuild after #i134 or any plan change. Read the current screen's quantities aloud rather than copying old plan numbers into the script

The adopted plan has 0 residents in each of the five mapped zones, including landslide, and 0 by the four-ground-zone shelter proxy; 6,052 landslide residents and 6,703 shelter-cohort residents describe the earlier plan, not a different current method. The current counts and receipts are in [`results/numbers.json`](../results/numbers.json); exposed buildings and separate physical flood scenarios still need their own counts

Physical scenario selections also check the manifest's exact style hash. If those files have not caught up with a plan revision, the route substitutes the scored toolkit RP500 river and coastal zone edges with a visible rerun notice; it never labels older retention fields as the new plan. The act timings stay the same

## 0:00–0:48 — Act one: Earth attacks

**Screen:** Today, whole city with all five worst-case source-zone edges and own hydraulic river arrival under assumed forcing; Duwamish with the toolkit 500-year river map at 0:16; West Seattle slopes at 0:32. The scoreboard stays visible throughout and counts toolkit zones, not the physical model's wet area. The storm treatment is illustrative grading

**Say:**

Seattle is already here. So are the river, the coast, unstable slopes, liquefiable ground and the wildfire edge. These are the toolkit's worst-case zones. We have switched them on over today's city, and the scoreboard counts the residents and buildings in each one. The rows overlap, so we do not add them together. Look at the Duwamish, then the slopes. The question is not how to make the Earth stop. It is how to give it room while keeping Seattle home.

## 0:48–1:50 — Act two: The city moves, but barely

**Screen:** Proposed at the same slope camera at 0:48, lights travelling between origin and receiving cells; pull back at 1:10 to see the moves inside Seattle; receiving-city skyline at 1:30. The scoreboard reads current movers, solver mean move and conserved city population from receipts

**Say:**

Now the city moves, but barely. The lights are groups of residents leaving cells that lose people and arriving in cells that gain them. Both ends come from the plan. The light paths are illustrative pairings, not observed journeys or walking routes. The mean on screen comes from the solver's separate district-distance model; moves inside one district count as zero, so it can understate actual travel. Everyone stays inside Seattle. Receiving homes and services must come first. This is the proposed end state, not a claim that construction or consent happens overnight.

## 1:50–2:54 — Act three: Worst case on

**Screen:** Proposed waterfront with all five source-zone edges and own closed-lock hydraulic storm tide at 1:50; Duwamish with the toolkit 500-year river map at 2:08; whole-city closing hold at 2:26 with the declared fully forced physical river scenario. At 2:54 playback stops; all five scored zone edges and the physical river stay on. The scoreboard remains the toolkit-zone comparison throughout

**Say:**

Leave every worst-case zone on. The hazards have not disappeared; the plan changes who and what is exposed. Read today against the proposal, hazard by hazard. Buildings that remain still count. We do not call a retained roof safe because residents moved away. The old neighbourhoods make room for proposed parks, wetland and forest, while the inhabited city stays close. These maps compare exposure; they are not a coupled disaster simulation or an engineering certificate. The Earth gets room. Seattle stays home.

## Evidence and presentation limits

- Scoreboard: [`results/numbers.json`](../results/numbers.json), [`results/exposure.csv`](../results/exposure.csv); current toolkit counts today, our model on toolkit grids after the plan, weighted building estimates and exact receipts
- Light endpoints and weights: generated `twin/public/data/seattle/seattle-plan.json` from committed plan cells; nearest available receiving capacity gives an illustrative allocation that conserves the cell totals within rounding tolerance. The animation does not reproduce the LP district transport or measure household distance
- Solver mean: `mean_move_km` receipt in `results/numbers.json`; district-centre straight-line distance, with internal moves counted as zero. Do not equate the light arcs with this quantity or rename it a measured household journey
- [Relocation proof](research/seattle-relocation-proof.md) gives the actual district OD accounting and its limits; the solver contains no household-to-cell matching. The lights' cell pairing remains explicitly illustrative
- All-five overlay: reconstructed toolkit source-zone boundaries from the current model's `boundaries`; toolkit RP500 is shown separately at 0:16 and 2:08. The final physical river uses assumed forcing calibrated against the RP500 comparison target and holds its declared worst-case state, not its first exposure peak. Physical flood counts must not be substituted into the scored table; these are separate questions and are labelled separately on screen
- Remaining-building labels: deliberately omitted unless #i134 supplies explicit per-building use assignments. A park cell, moved household or retained industrial footprint alone does not establish a building's future function
- Architecture, planting and arcs are visual studies. No safety certification, parcel feasibility, consent, construction programme or household route is claimed
- Inspect receipts, saved-shape status and satellite chips in the repository/explorer outside this timed path; the live run does not require page switches. The 60-second film is a separate session and deliverable

Full controls, JSON format and checks: [camera-path guide](../twin/shots/README.md), [twin README](../twin/README.md)

## Current numbers for rehearsal and captions

Rechecked after the adopted zero-zone, built-up-only revision. These are our plan calculations on toolkit data, not a new official server rescore. The script and on-screen scoreboard use this same plan

| Quantity | Revised plan | Source file / field |
|---|---:|---|
| Residents housed | 709,946.1 | [`results/numbers.json`](../results/numbers.json), `residents.value` |
| Residents moving | 240,211.6 (caption: 240,212) | [`data/relocation-proof/summary.json`](../data/relocation-proof/summary.json), `distance.residents_moving` |
| Mean solver move | 0.507 km (507 m) | Same file, `distance.solver_distance_km.mean`; district-centre distance, within-district moves count as zero |
| Receiving ground / cells / floor limit | 1,011.8 ha / 2,859 / 8 storeys | Same file, `receiving_land.style_reported_receiving_ha`, `receiving_cells`, `height_limit_storeys` |
| Built footprint returned to park / wetland | 1,680.8 ha | Same file, `freed_land.freed_footprint_ha`; not the whole area of restoration cells |
| River / coast / landslide / liquefaction / wildfire residents after | 0 / 0 / 0 / 0 / 0 | [`results/exposure.csv`](../results/exposure.csv), the five `scored=yes` rows, `residents_after` |

The mean is not every household's journey or a walk-network distance. Zero describes the five scored zone-weighted resident rows, not lives saved, zero exposed buildings or protection against every physical scenario. Existing-site facility exposure remains in the [functional audit](research/seattle-functional-exposure.md)

## Two minutes of questions

Ten reserve answers; judges choose the questions, so do not try to deliver every answer within the question window. Each answer below is two sentences

### 1. Are you really turning downtown and the working port into wetland?

The plan returns emptied residential ground to park or wetland, while retained physical buildings, including historic fabric, remain counted in the hazard zones. The planning ledger assigns nonoccupied preservation, storage or restricted assets, with exposed school and hospital functions proposed to relocate but destinations unassigned; it does not prove a functioning rebuilt port or completed facility relocation.

Sources: [README hazard-table notes](../README.md#hazard-proof-who-and-what-stands-in-each-worst-case-zone), [`data/building-uses/seattle-compact_sponge.md`](../data/building-uses/seattle-compact_sponge.md), [functional exposure audit](research/seattle-functional-exposure.md)

### 2. How can a smooth street-level boundary be credible with 1 km landslide data?

It cannot establish street-level safety: landslide and liquefaction are 1 km source classes, inherited by finer cells, and the smooth model edges are explicitly reconstructed illustrations. Geotechnical surveys and building-specific engineering would be required before using those lines to approve a real site.

Sources: [brief limits](challenge-brief.md#scoring), [`twin/future.html`](../twin/future.html), “How to read the model”

### 3. Why does your coastal simulation still reach residents if your headline says zero?

Zero is our resident count inside the toolkit's coastal zone; 814 is the revised plan's population under our wider still-water bathtub at +3.517 m, whose locks/lake boundary is still unvalidated. We show both as different tests and retain that residual exposure instead of declaring the coastline safe.

Sources: [`results/exposure.csv`](../results/exposure.csv), `flood_coast`; [`data/hazards/seattle/coast_flood.json`](../data/hazards/seattle/coast_flood.json), last `design.steps` entry and `check.note`; [simulation method](research/seattle-simulations.md#2-coastal-flood-rising-water-for-the-picture)

### 4. Has PangeAI verified the headline reductions, or did you count them yourselves?

Today's population and zone baseline come from the toolkit; the plan's after-counts are our calculations on exported grids, and the current local shapes are linked below. The earlier saved reference `100a3899a9ca918e` belongs to the superseded plan; check the README's current save status before presenting a reference, since a save is not an official rescore.

Sources: [`results/exposure.csv`](../results/exposure.csv), `after_is`; [README saved shapes](../README.md#shapes-hand-in); [`tools/README.md`](../tools/README.md), “Shapes hand-in” and saved-ref caveats; hand-in checklist

### 5. Who pays, and who agreed to move?

The brief grants unlimited money and no committees, so we have not produced a financed delivery programme or obtained residents' consent. A real programme would need an agreed funding and compensation plan, resident-led relocation decisions and replacement homes and services ready before moves; those are requirements we propose, not completed work.

Sources: [brief task](challenge-brief.md#the-task), [phasing assumptions and exclusions](research/seattle-phasing.md)

### 6. Have you erased Pioneer Square and Pike Place to improve the score?

Historic-district buildings stay standing and continue to count as exposed; residents in hazard-zone homes relocate, and the planning rule assigns vacated exposed heritage buildings to nonoccupied preservation. That preserves fabric without authorising regular workplace, shop or public occupancy, and retrofit or raised entrances do not shrink the toolkit's zones.

Source: [heritage rule and its costs](design/seattle/heritage.md)

### 7. What has actually changed in year ten?

Under our assumed phasing, by 2036 a cumulative 60,052.9 residents have moved, but 108,851.4 still count in the landslide zone. The schedule assumes receiving capacity is built first by 2030; it is an aggregate population sequence with no construction-cost, disruption or household-routing forecast.

Sources: [`data/phasing/seattle.csv`](../data/phasing/seattle.csv), `2036`; [phasing method](research/seattle-phasing.md)

### 8. Are seven microgrids really enough to prevent a blackout?

They preserve modelled critical supply in the selected grid-loss cases under assumptions about islanding, available equipment and reduced load, rather than establishing uninterrupted normal electricity. The network model also leaves 41,883 plan residents on previously empty cells unassigned to substations, making its plan-side blackout count a lower bound.

Sources: [`data/hazards/seattle/compare.md`](../data/hazards/seattle/compare.md), grid rows and basis; [microgrid assumptions](research/seattle-simulations.md); [`data/hazards/seattle/grid_outage.json`](../data/hazards/seattle/grid_outage.json), `design.residents_in_cells_empty_today_not_assigned`; [`data/hazards/seattle/grid_design.json`](../data/hazards/seattle/grid_design.json)

### 9. Is this sustainable once you count demolition, new construction and lost carbon?

The revised land-cover account keeps biomass at 823,118 tonnes of carbon today and after, while the separate life-cycle screening estimates receiving-block construction plus demolition at 4.89–8.60 Mt CO₂e for concrete or 2.96–6.29 Mt for mass timber under its Pacific Northwest A1–A5 factors. Those are scoped ranges, not a whole-city inventory or carbon neutrality; future planting and the sourced soil-stock proxy are separate assumptions, and low-carbon Seattle solar displacement does not repay the screened carbon budget within the assumed PV life.

Sources: [`data/landcarbon/seattle.json`](../data/landcarbon/seattle.json), `styles.compact_sponge.biomass`; [`data/lifecycle-carbon/seattle-compact_sponge.json`](../data/lifecycle-carbon/seattle-compact_sponge.json), `result.construction` and `result.solar.seattle_low.payback`; [life-cycle method and ranges](research/seattle-life-cycle-carbon.md), [soil proxy and limits](research/land-carbon.md)

### 10. Is your bonus model identifying buildings, or just agreeing with another model?

It predicts coarse land-cover classes from imagery and reports 65 screened Seattle blocks, not individual buildings or reliable building-site categories; agreement with WorldCover is a reference comparison between models. Selection was adjusted after inspection and independent Seattle human review is pending, with the training, failure cases and selection history disclosed in the model card.

Sources: [`bonus_model/results/seattle/finds.json`](../bonus_model/results/seattle/finds.json), `summary.counts.reported`; [model card](../bonus_model/MODEL_CARD.md), Seattle selection history and limits
