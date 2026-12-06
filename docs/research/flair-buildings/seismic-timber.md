# Swarm 2: seismic and mass-timber concepts with visual flair

Web research, 5 December 2026. Angle: tall and mid-rise mass timber, rocking walls, base isolation, diagrid frames, self-centering systems, Pacific Northwest timber culture, carbon storage. Extends `docs/research/flair-showpieces.md`, which already holds Modulus Matrix (row 6). Nothing here repeats it.

Rubric ids are from `docs/research/flair-criteria.md`: A (creativity), L1 to L6 (looks), T1 to T6 (flythrough), B1 to B5 (beyond the minimum). Dual-use count = how many of Hazard-proof, Smart, Sustainable, Flair a concept serves.

Sources were read as search summaries and project pages, not full papers. **unverified** marks any figure we did not see in a source. "Our arithmetic" marks a number we computed from sourced inputs; it must go in the call log as a computed step, not as a fact.

## Two facts that frame everything below

- **Washington allows tall timber in its normal code.** ESB 5450 (2018) told the State Building Code Council to write mass timber rules; the amendments took effect 1 July 2019. Three new types: IV-A up to 18 storeys and 270 ft (timber fully protected), IV-B up to 12 storeys and 180 ft, IV-C up to 9 storeys and 85 ft (timber may be left exposed). Before this, mass timber was capped at 6 storeys. Sources: [Construction Specifier](https://www.constructionspecifier.com/washington-first-to-allow-tall-wood-buildings/), [WA Senate final bill report](https://lawfilesext.leg.wa.gov/Biennium/2017-18/Htm/Bill%20Reports/Senate/5450.E%20SBR%20FBR%2018.htm), [SBCC mass timber package](https://sbcc.wa.gov/sites/default/files/2019-12/Mass%20Timber%20Complete.pdf). **Our 8-storey blocks fit Type IV-C with exposed wood.**
- **Cascadia shakes for a long time.** A Washington Emergency Management Division loss estimate says an M9 Cascadia event would give "3–6 minutes" of strong shaking ([WA EMD](https://mil.wa.gov/asset/6912665c3d9d6/WA-State-CSZ-Tsunami-Loss-Estimate.pdf)). UW's 50 simulations give about 100 seconds of strong shaking on average in Seattle, about four times Nisqually 2001 ([UW News 2017](https://www.washington.edu/news/2017/10/23/50-simulations-of-the-really-big-one-show-how-a-9-0-cascadia-earthquake-could-play-out/)). Quote the source with its number; the two measure different things.

**Fit with our plan.** The compact sponge plan bars new homes from liquefaction and landslide cells (seattle-design.md). So nothing below places new homes on liquefiable ground. City-wide shaking still hits every block, which is where the timber concepts earn their place.

---

## 1. Heartwood Blocks: the 8-storey Seattle timber block, already built

- **Precedent:** Heartwood, atelierjones (Susan Jones), Capitol Hill, Seattle. Owner Community Roots Housing, builder Swinerton, engineer DCI. Started 2019, opened 2024 per [Mass Timber Conference case study](https://masstimberconference.com/wp-content/uploads/2024/12/MT2024_CaseStudy_24_Heartwood.pdf).
- **Number:** 8 storeys, 126 apartments, 67,500 sq ft; "the first Type IV-C multifamily mass timber housing project in Seattle"; permitted "without requiring discretionary approval" ([USDA Forest Service FS-1161(y), Oct 2023](https://fs.usda.gov/sites/default/files/usfs-heartwood-mar24.pdf)).
- **Hazard answered:** city-wide shaking (light frame, code-conforming); fits every new block outside the hazard cells. Architectural Record and a search summary mention a steel lattice for extra seismic support (**unverified** detail, [Architectural Record](https://www.architecturalrecord.com/articles/16874-in-seattle-mass-timber-tackles-the-workforce-housing-crunch)).
- **Rubric:** A (fit: it is *our* storey count, built in *our* city), L1 (human scale), L2 (coherence), B2 (mixed use: retail at ground floor).
- **Dual use:** Hazard-proof, Sustainable, Flair (3).
- **Twin + beat:** colour all new 8-storey blocks warm timber (e.g. `[200,149,90]`) against grey existing stock. Beat: street-level dolly past a block's glazed ground floor showing exposed CLT ceilings, card "Heartwood, Seattle, 8 storeys, built 2024". Worst case on: the blocks stay timber-coloured while the shaking overlay plays.
- **Risk:** proves buildability and permitting, not a seismic performance number. Do not claim drift values for Heartwood.

## 2. Rocking Spines: self-centering CLT walls that sway and stand back up

- **Precedent:** Peavy Hall, Oregon State University, Michael Green Architecture, Corvallis (opened 2020/21): post-tensioned CLT rocking shear walls, described as the first in North America, engineered by Equilibrium, built by DR Johnson ([Architizer](https://architizer.com/projects/oregon-state-university-forest-science-complex), [Architect's Newspaper](https://issuu.com/archpaper/docs/an_0321_v03/24)). Research partner: NHERI TallWood 10-storey, 34 m (113 ft) test building at UC San Diego, 2023.
- **Number:** the NHERI TallWood building took "about 240 earthquakes", magnitude 4.0 to 8.0, and "suffered virtually no structural damage" in the first 150 ([Oregon State Engineering](https://engineering.oregonstate.edu/all-stories/rigorous-tests-show-resilience-tall-mass-timber-buildings)). The 2017 two-storey predecessor survived a Northridge M6.7 replay over 14 tests "structurally damage-free with no residual deformation" ([NSF](https://www.nsf.gov/science-matters/earthquake-tests-could-help-wooden-structures)). The 10-storey design target: minor damage at 475-year shaking, repairable at 975-year and beyond ([Pei et al. 2024 via NSF PAR](https://par.nsf.gov/servlets/purl/10554862)). Peak drift numbers: **unverified** (not read).
- **Hazard answered:** city-wide Cascadia and Seattle Fault shaking; "functional recovery" means people go home, not to shelters.
- **Rubric:** A (novelty high: almost no one has seen a building designed to rock), T3 (normal, then working in the hazard), T4 (card with test count), B4 (shelter-in-place reduces shelter demand).
- **Dual use:** Hazard-proof, Sustainable, Flair, Smart if instrumented with drift sensors (4, the fourth only if we show sensors honestly as a proposal).
- **Twin + beat:** each block gets one or two slim full-height "spine" prisms on the facade in ember orange. Beat (worst case on, last 30 s): camera at 45° pitch over a street of timber blocks; spines pulse in time with a ground-motion trace; card "240 quakes, M4–M8, virtually no structural damage". deck.gl cannot rock an extruded polygon, so we pulse colour or a thin line offset; say "illustrative motion".
- **Risk:** a University of Washington dissertation notes these systems were not yet recognised by US design codes, so they need performance-based design and peer review ([UW ResearchWorks](https://digital.lib.washington.edu/researchworks/bitstreams/8a157f13-b586-41af-9a54-488b46ff9aeb/download)). Interior partitions in the test were damaged at low drift, about 0.10% (search summary of a companion NSF PAR paper, **unverified** until read). Never say "no damage".

## 3. Fuse Façade: replaceable steel fuses shown like jewellery behind glass

- **Precedent:** Pres-Lam, University of Canterbury. NMIT Arts & Media Building, Nelson NZ, Irving Smith Jack Architects + Aurecon, opened January 2011: paired LVL walls post-tensioned with steel tendons, U-shaped flexural steel plates (UFPs) between panels as fuses, so "the primary structure [can] remain essentially undamaged" ([Pres-Lam NMIT](https://pres-lam.com/projects/nmit/), [UC repository](https://ir.canterbury.ac.nz/items/9a5da7d0-707b-43a1-b7f5-386069e96e12)). Then Trimble Navigation office, Christchurch, opened April 2014, first Pres-Lam building of the post-quake rebuild ([IStructE award 2014](https://www.istructe.org/structural-awards/projects/2014/trimble-navigation-s-office/), [Pres-Lam Trimble](https://pres-lam.com/projects/trimble/)).
- **Number:** NMIT 3 storeys, about 3,000 m²; Trimble 6,000 m² total floor area (sources above).
- **Hazard answered:** shaking; the repair story after Cascadia (swap fuses, reopen). Christchurch is the emotional precedent: a city that rebuilt in timber after losing its centre.
- **Rubric:** A (novelty: the safety device is the ornament), L1 (transparency), L2 (legibility), T3.
- **Dual use:** Hazard-proof, Flair, Sustainable (3).
- **Twin + beat:** ground-floor transparency band on resilience hubs, coloured steel-blue with a small icon layer of "U" glyphs. Beat: close-up push-in, card "After the quake: unbolt the fuse, bolt a new one, open Monday". Worst case on: fuses turn red, frame stays timber colour.
- **Risk:** low-rise precedents (3 storeys, 2 storeys of frames at Trimble). "Open Monday" is a story line, not a sourced time; label it as the design intent of Pres-Lam, not a measured downtime.

## 4. Floating Hub: a base-isolated timber resilience hub

- **Precedent:** Port Plus, Obayashi, Yokohama, 2022: 11 storeys, 44 m, Japan's first all-timber fire-resistant high-rise, seismically isolated at basement level; 1,990 m³ of wood said to store about 1,652 t CO2 ([Obayashi design stories](https://www.obayashi.co.jp/en/thinking/detail/focus05.html), [WoodSolutions](https://www.woodsolutions.com.au/case-studies/port-plus)). Local link: Washington State Emergency Operations Center near Olympia (KPFF, designed from 1995) was the first base-isolated building in Washington ([DJC](https://www.djc.com/news/ae/11193029.html)).
- **Number:** 1,652 t CO2 stored in 1,990 m³ (Obayashi). That is about 0.83 t CO2 per m³ (our arithmetic).
- **Hazard answered:** shaking at critical facilities (hub keeps power, water, clinic open). Place on firm ground outside liquefaction cells: isolation helps short-period shaking; on soft soil long-period motion is a known concern (engineering judgement, no number, flag to judges as such).
- **Rubric:** A, B4 (resilience hub on safe ground), T3, T4.
- **Dual use:** Hazard-proof, Smart (hub sensors, outage island), Sustainable, Flair (4).
- **Twin + beat:** draw a dark 1–2 m "moat" ring polygon around each hub footprint at ground level and a glowing seam. Beat at worst case: the whole city's shaking overlay flashes, hubs stay steady white with a "lights on" halo, card "Isolated hub: Port Plus, Yokohama, 11 storeys timber".
- **Risk:** cost. Obayashi says timber buildings like this cost 30–40% more than steel ([Japan Times via search](https://www.japantimes.co.jp/business/2023/11/16/wooden-high-rise-buildings)). A search found no built base-isolated mass timber building in the US ([UVic thesis](https://dspace.library.uvic.ca/handle/1828/13882) calls isolation in wood "practically stationary"), so say "novel for the US". Use only for a few hubs.

## 5. Timber Diagrid Hall: the lattice that carries gravity and quake load

- **Precedent:** Te Whare Nui o Tuteata, Scion Innovation Hub, Rotorua NZ, RTA Studio, completed about 2020/21: three-level LVL diagrid "addressing both gravity and lateral forces" ([Scion](https://www.scionresearch.com/about-us/news-and-events/news/2019/scions-new-innovation-hub-is-taking-shape), [Archello](https://archello.com/project/the-scion-timber-innovation-hub)). Ornament reference: Shigeru Ban's Swatch HQ, Biel, lattice with 2,800 diamond-shaped elements ([RIBAJ](https://ribaj.com/products/swatch-hq-biel-switzerland-shigeru-ban-architects-roofiing)).
- **Number:** 3 levels, 1,800 m² diagrid (Scion).
- **Hazard answered:** shaking; good for low, long-span civic halls (market halls, cooling centres for the 2041–60 heat).
- **Rubric:** A, L2 (complexity), L6 (adds a mid-range texture to the skyline), B1 (market in each district), B4.
- **Dual use:** Hazard-proof, Flair, Sustainable (3); add Smart only if it is a hub.
- **Twin + beat:** extrusions cannot show a lattice. Use a deck.gl `ScenegraphLayer` glTF for 2–3 halls or a `PathLayer` of diagonals on the façade. Beat: golden hour low orbit, lattice shadows on a plaza, card "Diagrid carries gravity and quake load".
- **Risk:** extra modelling work; only 3 storeys proven; must stay under 8 storeys anyway.

## 6. Carbon Vault Colour Ramp: buildings coloured by CO2 stored

- **Precedents:** Sara Kulturhus, Skellefteå, White Arkitekter, 2021: 20 storeys, about 9,000 t stored, "double" its construction emissions per the architects ([WSP](https://www.wsp.com/en-us/projects/sara-kulturhus-skelleftea), [Dezeen](https://www.dezeen.com/2023/03/31/sara-kulturhus-centre-white-arkitekter-timber-revolution/amp/)); sources disagree whether the unit is carbon or CO2, so quote as "9,000 tonnes (unit as stated by WSP)". Brock Commons Tallwood House, UBC Vancouver, Acton Ostry, 2017: 18 storeys, 2,432 t CO2 benefit (stored plus avoided, Wood Carbon Calculator) on 15,120 m² gross ([ThinkWood](https://www.thinkwood.com/construction-projects/brock-commons-tallwood-house), [UBC](https://www.livinglabs.ubc.ca/sites/default/files/2022-08/Design%20and%20Pre-Construction%20Overview%20%5B2017%5D.pdf)).
- **Number:** Brock Commons about 161 kg CO2 per m² of floor (our arithmetic: 2,432 t / 15,120 m²; stored plus avoided, not stored alone).
- **Hazard answered:** none directly; serves the Sustainable criterion's carbon-rich materials.
- **Rubric:** A, T4 (click a block, see tonnes), B (as a layer), L-none.
- **Dual use:** Sustainable, Flair, Smart (data layer) (3).
- **Twin + beat:** `getFillColor` ramp from pale birch to deep cedar by estimated tonnes; toggle "carbon" layer. Beat: top-down over the district, layer fades in block by block, counter ticks. Only show a city total if we compute it from a logged per-m² factor.
- **Risk:** stored carbon is not net avoided carbon; forest accounting is contested; units differ across sources. One wrong unit could zero Flair. Safest: show Port Plus's 0.83 t CO2/m³ and Brock Commons's 161 kg/m² as **precedent examples**, not as our numbers, unless we log the step.

## 7. Feather-light on the edge: timber where the ground is weak

- **Precedent:** project comparisons of timber against concrete. WoodWorks' study of the UMass Olver Design Building, Amherst (Leers Weinzapfel, 2017) says it would have been six times heavier in concrete; general sources put mass timber at one-fifth to one-quarter the weight of concrete ([search summary of WoodWorks and others](https://continuingeducation.bnpmedia.com/courses/think-wood/design-and-construction-of-taller-wood), [EurekAlert](https://www.eurekalert.org/news-releases/1033126)).
- **Number:** "one-fifth to one-quarter of the weight" (range across sources; **unverified** for any one Seattle block).
- **Hazard answered:** shaking forces scale with mass; smaller foundations near (not in) liquefaction and landslide edges and on fill outside mapped cells. Fits the cells the solver puts next to hazard zones.
- **Rubric:** A (fit), B4.
- **Dual use:** Hazard-proof, Sustainable, Flair (3).
- **Twin + beat:** side-by-side split view of one block: concrete version vs timber version with a weight bar. Beat (T6 before/after): slider on the same block.
- **Risk:** cores and podiums are often concrete, so the gain is partial; our plan already keeps homes off liquefaction cells, so do not imply timber makes those cells safe.

## 8. Forest-to-Frame Line: wildfire thinning becomes city structure

- **Precedent:** Katerra CLT plant, Spokane Valley, opened 2019, 270,000 sq ft, described as the largest in North America, designed to use small-diameter trees from Eastern Washington forests ([WA Commerce](https://www.commerce.wa.gov/?p=21071), [BD+C](https://www.bdcnetwork.com/building-sector-reports/industrial-facilities/news/55162778/katerras-new-mass-timber-factory-will-produce-the-largest-volume-of-clt-in-north-america)); Vaagen Timbers, Colville ([Spokesman-Review](https://www.spokesman.com/stories/2019/feb/17/rising-up-local-factories-part-of-tall-wood-buildi)). Katerra went bankrupt in 2021 (**unverified**, from memory; check before use).
- **Number:** 270,000 sq ft plant (WA Commerce).
- **Hazard answered:** wildfire (forest fuel thinning), indirectly; the city's own wildfire zone is the wildland-urban edge.
- **Rubric:** A (novelty: hazard reduction upstream feeds the build), B5-like regional resilience, T1 (paths: the supply arc as a Lynch path).
- **Dual use:** Hazard-proof (wildfire), Sustainable, Flair (3).
- **Twin + beat:** deck.gl `ArcLayer` from the Colville/Spokane area to new blocks, green-to-timber gradient. Beat: zoom-out opening shot, arcs fall into the city like rain, then the camera dives to a block.
- **Risk:** outside the city boundary; plant closures show supply fragility; "thinning reduces wildfire" needs its own source before we claim a number.

## 9. Four-storey Jumps: the build sequence as a flythrough device

- **Precedent:** Mjøstårnet, Brumunddal, Norway, Voll Arkitekter, 2019: 18 storeys, 85.4 m (CTBUH), glulam by Moelven, assembled in five stages, four storeys at a time, without external scaffolding ([Wikipedia](https://en.wikipedia.org/wiki/Mj%C3%B8st%C3%A5rnet), [Dezeen](https://www.dezeen.com/2019/03/19/mjostarne-worlds-tallest-timber-tower-voll-arkitekter-norway/)). Also the earlier tall-timber record holder before Ascent.
- **Number:** 85.4 m, 18 storeys.
- **Hazard answered:** none; it is a presentation device. Keep it short.
- **Rubric:** T2 (a reveal), T6 (before/after), L-none.
- **Dual use:** Flair (1), Sustainable if paired with the carbon layer (2).
- **Twin + beat:** animate `getElevation` from 0 to 4 storeys to 8 in two jumps with `transitions`. Beat: 6 seconds over an emptied hazard cell's neighbour where a new block rises.
- **Risk:** low; just do not imply our blocks are 18 storeys.

## 10. Lantern Tower: one tall timber landmark (variant only)

- **Precedent:** Ascent, Milwaukee, Korb + Associates, 2022: 25 storeys, 86.6 m (284 ft), 19 timber storeys on a 6-storey concrete podium, glulam frame and CLT floors; the developer says the timber equals taking 2,400 cars off the road for a year ([USDA Forest Service](https://www.fs.usda.gov/inside-fs/delivering-mission/apply/worlds-tallest-timber-building-opens), [Dezeen](https://www.dezeen.com/2022/08/03/ascent-tower-milwaukee-worlds-tallest-timber-building/amp/)).
- **Number:** 25 storeys, 86.6 m. Washington allows Type IV-A up to 18 storeys / 270 ft (see top).
- **Hazard answered:** shaking only if paired with concept 2 or 4.
- **Rubric:** L6 (skyline fractal: one peak), T1 (landmark), A.
- **Dual use:** Flair, Sustainable (2).
- **Twin + beat:** single glowing amber tower at a transit hub; opening hero shot.
- **Risk:** **breaks our 8-storey lock.** Only show as an optional variant or if the team changes the lock. "2,400 cars" is a developer claim; no tonnage published.

## 11. Cascadia Clock: the worst-case finale timed to real shaking

- **Precedent:** NHERI@UC San Diego outdoor shake table, public test programme 2023 (concept 2); WA EMD scenario numbers.
- **Number:** 3–6 minutes of strong shaking (WA EMD); about 100 seconds average strong shaking in Seattle (UW). Both sourced above.
- **Hazard answered:** frames all of the above in the required worst-case ending.
- **Rubric:** T3 (worst case at the end, required by the brief), T4, A.
- **Dual use:** Hazard-proof, Smart (scenario timer), Flair (3).
- **Twin + beat:** last 30 s: on-screen timer counts "Seattle strong shaking, about 100 s (UW 2017)" while the shaking overlay plays; rocking spines pulse, hubs stay lit, timber blocks stay standing. Do not show collapse of existing buildings as a modelled result unless we model it.
- **Risk:** must not show a timer longer than the film allows without saying it is compressed.

---

## An 8-storey timber block for our compact sponge style

**What it looks like.** A perimeter block at 50% site coverage, the other half a sunken rain garden courtyard (sponge). Eight storeys, exposed CLT soffits and glulam columns visible through a tall glazed ground floor with shops or a market (Heartwood model). One or two slim rocking-wall spines per block, read on the façade as vertical ember-coloured strips. Hub blocks: one per district on firm ground, base-isolated with a visible moat seam, Pres-Lam fuses in the glazed ground floor, roof solar. In the twin: timber colour for new blocks, orange spines, white hub halo, carbon ramp as a toggle.

**What we can honestly claim (each with its receipt):**

1. Washington's code already allows mass timber of this height with the wood exposed: Type IV-C, up to 9 storeys and 85 ft, effective 1 July 2019 ([Construction Specifier](https://www.constructionspecifier.com/washington-first-to-allow-tall-wood-buildings/)).
2. Seattle has built one: Heartwood, 8 storeys, 126 homes, permitted without discretionary approval ([USDA FS](https://fs.usda.gov/sites/default/files/usfs-heartwood-mar24.pdf)).
3. Height check: 85 ft / 8 storeys = about 3.2 m floor-to-floor at most (our arithmetic). Our block height in the twin should use ≤ 3.2 m per storey, or we exceed IV-C.
4. Rocking CLT walls were tested at full scale on the world's largest outdoor shake table: about 240 simulated quakes, M4 to M8, virtually no structural damage in the first 150 ([OSU](https://engineering.oregonstate.edu/all-stories/rigorous-tests-show-resilience-tall-mass-timber-buildings)).
5. Timber is much lighter than concrete (one-fifth to one-quarter by the sources found), which lowers seismic mass; quote as a range, not as our number.
6. Carbon: show precedents (Port Plus 0.83 t CO2/m³, Brock Commons about 161 kg CO2e/m² stored plus avoided) and only claim a district total if we log the per-m² factor, the floor area and the step in the call log.

**What we must not claim:** a drift value for our blocks; "no damage"; "earthquake-proof"; a carbon total without a logged step; that rocking walls are in US prescriptive code; that base isolation is proven for US timber; that timber makes liquefaction cells safe (we keep homes off them anyway).

---

## Ranked top 3

1. **Rocking Spines (2)**: highest novelty with a hard test number (240 quakes, M4–M8), makes the required worst-case ending a hero moment, and serves up to 4 criteria. Cheap in deck.gl (thin prisms that pulse).
2. **Heartwood Blocks (1) with the honest 8-storey claim**: the strongest fit we have. Our exact storey count, built in Seattle, legal under Type IV-C. It turns the plan's mass of new blocks into one coherent warm-timber look (L2) at zero risk.
3. **Floating Hub (4) with Fuse Façade (3) folded in**: one resilience hub per district that stays lit at worst case; 4-criteria dual use and a clear B4 story. Keep to a few hubs because of cost and US novelty.

Runner-up for the film only: Four-storey Jumps (9) and Cascadia Clock (11) as flythrough devices.
