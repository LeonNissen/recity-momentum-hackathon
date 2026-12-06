# Flair: futuristic building concepts for Seattle

> **The Seattle plan numbers on this page are from before the plan rules of 5 December about 21:30 PT** (five zones barred for new homes, margin on, historic buildings stay while residents move: [decisions.md](../decisions.md)). Current numbers: `data/flair/seattle.md` and the README's first screen. Refresh of this page: #i109.

Agent swarm research, 5 December 2026, asked for by Florian: "futuristic building concepts to match the benchmarks of the project, especially the flair value". Five web-research agents each took one angle. This page is the synthesis; the full reports with every source are in [flair-buildings/](flair-buildings/):

| Report | Angle | Concepts |
|---|---|---|
| [hazard-adaptive.md](flair-buildings/hazard-adaptive.md) | Floating, raised, base-isolated, landslide-safe, refuge buildings | 11 |
| [seismic-timber.md](flair-buildings/seismic-timber.md) | Mass timber and seismic systems with visual flair | 11 |
| [envelopes.md](flair-buildings/envelopes.md) | Roofs and façades that make power, store water, grow food | 12 |
| [landmarks.md](flair-buildings/landmarks.md) | Iconic landmarks that do infrastructure work, plus an avoid list | 10 |
| [measure-render.md](flair-buildings/measure-render.md) | Building-level flair measures and how to draw it in deck.gl | scorecard S1–S8 |

It builds on [flair-criteria.md](flair-criteria.md) (the rubric: A creativity, B looks L1–L6, C flythrough T1–T6, D beyond-minimum B1–B5) and [flair-showpieces.md](flair-showpieces.md) (precedents already covered, not repeated here). Sources were read as search summaries and abstracts. Figures not confirmed in a source are marked **unverified** in the reports ([EVID-1]); the candidate sites were then checked against the five worst-case zones (section **Site check**, below).

## The rules every concept has to live with

- **Each Flair feature passes the same checks** as the minimum: outside each worst-case zone or shown working in it, with a `call_id`. One made-up number zeroes the 40 points.
- **No new homes in either flood zone** (plan rules v2). Floating and amphibious buildings are therefore offices, civic platforms and pavilions, never homes. Residents on water inside a flood zone still count as exposed. [measure-render.md](flair-buildings/measure-render.md) lists "floating homes in the Duwamish" as an example type; that conflicts with this rule and is not adopted.
- **8-storey cap** of the compact sponge style. Washington's Type IV-C (since 1 July 2019) allows up to 9 storeys and 85 ft of exposed mass timber, so the block is legal as timber; storey height in the twin must stay at or under about 3.2 m (our arithmetic). Any taller landmark is a stated exception.
- **Heat is not a counted hazard** in Seattle (no resident in the `hot_days` zone). Envelope features score under Smart (peak cooling 451.1 MW, battery 3,267 MWh in `data/energy/seattle.md`) and Sustainable, not Hazard-proof.
- **Where building flair earns hazard points:** the buildings the plan keeps in zones — about 3,254 port and industry buildings on the Duwamish, and the historic districts (6,426 residents on liquefaction, 8,698 in the landslide zone after the heritage rule).

## The recommendation: one building family, three landmarks

Two agents arrived independently at rocking timber walls and at a base-isolated resilience hub; the landmark and envelope agents arrived at the same "only building still lit" closing shot. That convergence is the core of the proposal.

### 1. The citywide block: Heartwood-style rocking timber with a sponge roof

Every new 8-storey block of the compact sponge style, one coherent look (L2 coherence) that serves all four criteria.

| Layer | Concept | Precedent and number | Report |
|---|---|---|---|
| Structure | 8-storey mass-timber block | Heartwood, Seattle, 2024: 8 storeys, 126 homes, the city's first Type IV-C building | seismic-timber §1 |
| Seismic | Rocking spines: self-centring CLT walls | NHERI TallWood, 10 storeys, 34 m, about 240 simulated quakes M4–M8 in 2023, "virtually no structural damage" in the first 150 (Oregon State); Peavy Hall 2020 | seismic-timber §2, hazard-adaptive §1 |
| Roof | Blue-green sponge roof with solar raised over the green | RESILIO Amsterdam: 58–85% more rain retained; biosolar roofs Sydney: +4.5% PV output | envelopes §1–2 |
| Energy | Every block a microgrid node | Miller Community Center, Seattle, 2022: 800 kWh battery, 16 h backup | envelopes §6 |
| Receiving blocks only | Vertical forest and coloured solar on south-west faces | Trudo Eindhoven 2021: 125 trees on 125 social homes; Copenhagen International School: about 300 MWh a year | envelopes §3, §5 |

What we can claim honestly: the block type is built and legal in Seattle, the wall system survived a shake table, and the roof numbers are from other cities. Do not say "no damage" (partition damage at small drift is reported, **unverified**), and do not claim a district carbon total without a logged per-m² step (Brock Commons works out to about 161 kg CO2 per m², our arithmetic on a figure that mixes stored and avoided carbon).

### 2. Three landmarks (Lynch landmarks for T1 and L2)

| Rank | Landmark | Where | What it does | Precedent and number | Dual use |
|---|---|---|---|---|---|
| 1 | **Duwamish Sponge Delta**: cloudburst marsh, the "Heron Line" raised skywalk, the "Pump Grove" of supertree-shaped pump and vent towers whose crowns show the live water level at night | The emptied SoDo and Duwamish fill | Flood storage, habitat, park; built parts stay light and unoccupied because the ground liquefies | Enghaveparken Copenhagen 22,600 m³; Little Island NYC 2.4 acres on 132 pots; Gardens by the Bay 18 supertrees, 25–50 m; Seattle's Overlook Walk 2024 | 4/4 |
| 2 | **Resilience hub**: base-isolated timber hub per district, one of them a slim energy-positive "Powerhouse" tower as the skyline marker | Checked safe ground, one per district | Cooling, smoke and blackout shelter that keeps working after a quake; the only building lit in the grid-cut finale | Waipapa hospital Christchurch, 129 isolators, 3 days self-sufficient; Port Plus Yokohama 11 storeys; Brattørkaia Trondheim about 500,000 kWh a year from about 3,000 m² of PV (architect's own figure); Sea-Tac 108 °F in 2021 | 4/4 |
| 3 | **Hill-to-harbour cable car** with green lids over I-5 | Forested hills to the new blocks and the waterfront | The Lynch path that ties forest, blocks, heritage and water; best opening camera move | Medellín Line K: about 2 km, 3,000 passengers an hour each way | 3/4 |

The Powerhouse tower (about 85 m, like Ascent MKE at 86.6 m) breaks the 8-storey cap: show it as a stated exception or keep the hubs at 8 storeys. Cable-car capacity is small; it needs backup power before any evacuation claim.

### 3. Hazard-specific features where buildings stay in zones

| Hazard | Feature | Precedent and number | Report |
|---|---|---|---|
| Landslide (largest: 149,575 residents today) | **Yesler Terrace pile spine**: hillside blocks on a pile wall | Yesler Terrace, Seattle: 48 piles, each 2.5 m wide, under a 7-storey building | hazard-adaptive §2 |
| Liquefaction in heritage districts | Base isolators under Pioneer Square buildings | Wellington Town Hall (isolator count conflicts, 148 vs 165, **unverified**) | hazard-adaptive §3 |
| Flood and 2100 sea level, Duwamish industry | Raised plinth "warft" quarter for workplaces | HafenCity Hamburg, plinths at least 7.5 m above sea level | hazard-adaptive §5 |
| Flood, 2100 | Floating offices and a floating civic platform (market, farm) that rise with the sea | Floating Office Rotterdam, 2021, on concrete barges; Floating Farm Rotterdam, 32 cows, 2019; OCEANIX Busan is a design, not built | hazard-adaptive §6–7 |
| Flood, wetlands | Amphibious park pavilions; lookout towers as refuges | Tokeland, Washington, 2022: 386 people at 50 ft | hazard-adaptive §8, §10 |
| Wildfire edge | 5-ft noncombustible skirt around buildings | IBHS: about halves ignition risk | hazard-adaptive §11 |

Caveat for the floating concepts: a Seattle Fault tsunami in Elliott Bay is outside our hazard data. Say so on screen.

## Design inspiration: Walt Disney's EPCOT (1966)

Added at Florian's request. EPCOT, the "Experimental Prototype Community of Tomorrow", was the planned city Walt Disney presented in a film shot in October 1966, shortly before his death that December. It was never built: after his death the company dropped the city, and the theme park that opened in 1982 kept only the name, the monorail and the underground service tunnels ("utilidors") ([Wikipedia](https://en.wikipedia.org/wiki/EPCOT_(concept)); [American Heritage](https://www.americanheritage.com/content/disney-utopia-never-was); [D23](https://d23.com/a-world-of-tomorrow-inside-walts-last-dream/)). It is a vision, not a precedent with measured performance. It counts toward Flair as creativity and looks, never as a hazard number.

The plan:

- **Radial city.** A dense, covered centre, then a greenbelt, then rings of homes. This is Ebenezer Howard's garden city in one diagram.
- **Transit.** Electric PeopleMovers ran from the centre to the home rings. A monorail crossed the city.
- **Traffic below.** Cars and trucks drove under the city, so the streets above were for people.

Sources: [Wikipedia](https://en.wikipedia.org/wiki/EPCOT_(concept)), [ArchDaily](https://www.archdaily.com/987892/epcot-walt-disneys-new-urbanist-city), [Planetizen](https://planetizen.com/blogs/119115-epcot-original-smart-city).

Two often-repeated figures are shaky:

- **The dome over the whole city is a myth.** Only the retail and recreation core was to be covered, and neither Disney nor the film's narrator mentioned a city-wide bubble ([Yesterland](https://www.yesterland.com/domedcity.html)). The often-quoted "50 acres" for the covered centre is **unverified**.
- **The 20,000 residents** appear in one secondary source only. Treat that figure as **unverified**.

**What we borrow, mapped to our plan**

| EPCOT idea | Our version | Where it already sits in this doc | Check |
|---|---|---|---|
| Covered, climate-controlled centre | Each district's resilience hub as a covered public hall: cooling in heat, clean air in wildfire smoke, light in a blackout | Landmark 2, sites F03 and F04 | **Pass** (no zone) |
| Radial rings with a greenbelt | Each hub as the node of its district, the emptied land as the greenbelt (wetland and park) | Compact sponge style; Duwamish Sponge Delta, F02 | Delta structures on the 559 clear cells only |
| PeopleMover and monorail | The hill-to-harbour cable car, plus Seattle's own monorail | Landmark 3, stations F06, F16, F17 | **Pass** |
| Traffic and utilities below ground | Underground service corridors for the district heat and power networks; streets above for people | Envelopes concepts 6–8 (microgrid, sewer and data-centre heat) | No site drawn yet. Tunnels in the liquefaction zone would need their own check |

**The Seattle link.** Seattle built its own "city of tomorrow" first. The Century 21 Exposition of 1962 gave the city the Space Needle and the Alweg monorail, and both still stand. The monorail carried 7.4 million riders during the fair, over 90% of visitors ([HistoryLink](https://www.historylink.org/file/2524); [seattle.gov](https://seattle.gov/cityarchives/exhibits-and-education/online-exhibits/the-city-and-the-worlds-fair)). A flythrough beat that ties the two together: open at the Space Needle and the 1962 monorail ("the city of tomorrow, 1962"), then pull out to the plan's hub, greenbelt and cable car ("tomorrow, built to survive the worst case"). This also serves Lynch's landmark and path elements (T1).

**What not to copy:**

- **A sealed dome over the city.** Disney never proposed one. It would also be a single point of failure in a quake.
- **Car-free surface streets with all freight in tunnels on liquefiable ground,** unless the tunnels pass the same check.
- **Social control.** Disney's plan is often described as having no home owners and no voters; we have not checked this against a source (**unverified**). Our lock is the opposite: everyone stays.

## The flythrough beats these give us (rubric C)

1. **Opening:** cable car from the forested hills down to the timber blocks, golden hour (T1 path and landmark).
2. **Blocks rise four storeys at a time** (Mjøstårnet build sequence) to show the plan replacing today's city (T6 before/after).
3. **Duwamish reveal:** the Heron Line skywalk over the marsh, the Pump Grove crowns glowing with water level (T2 serial vision).
4. **Storm day:** sponge roofs filling, the floating platform rising while the fixed pier floods (T3 working during its hazard).
5. **Finale, worst cases on:** a "Cascadia clock" counting about 100 s of strong shaking in Seattle (UW); the rocking spines pulse and re-centre; the grid cuts and the city goes dark except the teal-lit hubs (T3, required ending).

## How to score and draw them (from measure-render.md)

- **Building flair scorecard S1–S8**, today versus plan per building type: height variety, roofline and skyline fractal, façade complexity in a mid band, green on and around the building, biophilic patterns (Terrapin 14), materials and colour, active frontage, landmark salience. S1, S2, S4, S7, S8 compute from the twin; S3 and S6 need rendered frames; S5 and parts of S6 and S7 are declared design inputs and must be labelled so.
- **Height data gap:** a third of Seattle's footprints have no height, which biases the "today" value of S1, S2 and S8. Say so.
- **Rendering:** keep the 300k base buildings on MapLibre tiles (under 8 ms a frame measured on the M5 Pro; about 8 ms left at 60 fps; weaker laptops not measured). Draw stepped towers as one deck.gl layer per tier, green roofs as thin slabs, 5 to 30 hero buildings as glTF through `ScenegraphLayer`, repeated modules through `SimpleMeshLayer`, one layer per building type for its own material. deck.gl lighting does not light MapLibre's buildings; light the two paths separately. MapLibre's roof-colour and roof-height properties are in the spec but not implemented. A bloom pass for night glow in luma.gl is **unverified**.
- **Raised bases** (plinths, isolated hubs, floating platforms) need a deck.gl check: polygon base elevation or a separate plinth layer.

## Avoid (from landmarks.md)

The Line (cut from 170 km to about 2.4 km, construction suspended), Telosa (renders only), Callebaut's Lilypad and Dragonfly (no performance data), floating housing in a flood zone (still counts as exposed), sculpture-only objects such as the Vessel, tall glass towers on the fill, and tree-covered towers claimed as cooling.

## Site check: the candidate sites against the five worst-case zones

`tools/flair_sites.py` reads each candidate site of [`data/flair/seattle-sites.json`](../../data/flair/seattle-sites.json) against the toolkit's five worst-case zones on the 100 m grid and the compact sponge plan. It is our own model on toolkit data, receipts `seattle.flair_sites.compact_sponge.*` (own record `20261206T045913Z-own-445ab2`). Hand-drawn outlines are approximate. A cell counts as touched by any part of a site and as in a zone at any share. Each site declares which hazards its design is built for. It **passes** when none of its cells lies in a zone it does not answer, new homes touch no flood zone, and open ground keeps no residents. A pass says the design fits its ground; it takes nobody out of the exposure count. Full table: [`data/flair/seattle.md`](../../data/flair/seattle.md).

| Site | Concept | Cells (clear) | Result |
|---|---|---|---|
| F03 | Powerhouse hub tower on shelter site S01 | 1 (1) | **Pass**, no zone |
| F04 | Base-isolated hubs on all 96 shelter sites | 96 (96) | **Pass**, no zone |
| F06, F16, F17 | Cable car stations: Seattle Center, Queen Anne and the waterfront | 1 (1) each | **Pass**. The first Queen Anne (F05) and waterfront (F07) points fell in liquefaction and river flood. Moved 270 m and 120 m to the nearest clear cells, they pass |
| F09 | Yesler Terrace pile spine | 84 (84) | **Pass**: it sits in the landslide and liquefaction zones the piles are built for; 5,455 residents in the plan |
| F01 | Rocking timber blocks, every new-home cell | 2,514 (2,451) | **Fail on 63 cells**: 61 touch the landslide zone and 2 liquefaction, with 6,426 plan residents on those cells (whole cells, not the zone's share). The rocking walls answer shaking, not ground failure. Fix: bar new homes from all five zones, which [seattle-design.md](seattle-design.md) already recommends at almost no cost |
| F02 | Duwamish Sponge Delta: emptied valley floor | 983 (559) | **Marsh passes, structures restricted**: no resident on it in the plan. 419 cells touch the 1 km landslide class and 48 the wildfire zone. The pump towers and skywalk piers go on the 559 clear cells |
| F12 | Warft quarter: kept workplaces in a flood zone | 2,443 (1,779) | **Plinths on 1,779 cells**: 664 cells also touch landslide and 21 wildfire, which plinths do not answer |
| F10 | Isolators under Pioneer Square | 101 (52) | **Fail**: 46 cells touch the river flood and 16 the coastal flood; 254 plan residents on those cells. Isolators alone are not enough: these cells also need flood-proofed ground floors |
| F11 | Isolators under Pike Place Market | 18 (17) | **Fail on 1 cell** at the coastal-flood edge; 0 residents on it |
| F14 | Floating pavilion on Lake Union (water cells only) | 85 (79) | **Fail on 6 shore cells** in landslide; the floating pieces belong on the 79 clear water cells |
| F13 | Floating offices on the Duwamish Waterway | 0 | **Cannot be placed**: at 100 m every waterway cell holds a building or a resident, so the grid cannot isolate the water. Drop it, or keep it as a design idea without a number |
| F08 | Cable car line (aerial) | 40 (27) | Reported: it crosses river-flood and liquefaction cells. Its towers need the same check once drawn |
| F15 | Ember-proof skirt (retrofit) | 583 (285) | Reported: 744 residents in the plan on cells that keep buildings in the wildfire zone |

What this changes:

- **Ready for the twin and film:** the resilience hubs and the Powerhouse (F03, F04), the cable-car stations (F06, F16, F17) and Yesler Terrace (F09).
- **Ready with a stated restriction:** the delta structures (559 clear cells), Warft plinths (1,779) and the Lake Union pavilion (79).
- **Needs a design change:** the timber blocks (bar all five zones) and the Pioneer Square isolators (add flood-proofing).
- **Dropped:** floating offices on the Duwamish.
- **Data limit:** landslide and liquefaction come from 1 km classes. A hilltop cell (F05) reads as liquefiable, and the valley floor (F02) reads as landslide. The check follows the data as it is and says so.
- **Not yet done:** a server check of these sites with the toolkit's `read_sites`, as `tools/server_check.py` does for new-home cells. The PangeAI connector was not running in this session.

## Open points for the team

- Which landmark set the twin and film show is a product decision ([AUTO-2]); the recommendation is the block family plus landmarks 1 and 2.
- Confirm the chosen sites with the toolkit's `read_sites` and log the `call_id` before a site's number goes into the twin or film.
- Decide whether the Powerhouse tower is an exception to the 8-storey cap or stays at 8 storeys.
- Check the **unverified** figures listed in each report before using them on screen.
