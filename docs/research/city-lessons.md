# Lessons from 24 cities: what works, what fails, and the city that combines it

> Written before the Seattle decision of 5 December: current Seattle numbers are in [docs/research/seattle-design.md](seattle-design.md) and [README.md](../../README.md)

Ticket #i21, 5 December 2026. Two kinds of evidence, never mixed:

- **Toolkit numbers** (residents in each hazard zone) come from `check_city`, data version 2026-12-02b, each with its `call_id` in `data/calls/` ([#i7](../../tools/README.md)). They may be cited.
- **Everything else** (what a city built, what failed, costs, deaths) is desk research from web search summaries, made by five research agents on one fixed template ([city-lessons/SCHEMA.md](city-lessons/SCHEMA.md)). Each claim and its URL are in the fact sheets: [coastal](city-lessons/coastal.md), [river and heat](city-lessons/river-heat.md), [quake](city-lessons/quake.md), [landslide and wildfire](city-lessons/slide-fire.md), [the five candidates](city-lessons/candidates.md). "(from memory)" there marks what no source confirmed. None of it may appear in the twin as our number ([EVID-1]).

Builds on [city-adaptation.md](city-adaptation.md) (#i11) and [city-candidates.md](city-candidates.md) (#i9). Does not repeat the academic literature of #i20.

## What we found

1. **The toolkit does not model defences.** Every coastal answer carries the caveat "defences not modelled". Rotterdam, with the Maeslant barrier and the Room for the River programme, still counts 198,484 residents in the river-flood zone (`e1d4879133584f73`). Hamburg's dikes are not in the data either. So in PangeAI's own measure, **only where people live changes the count**. This is the strongest evidence yet for the location hypothesis in city-candidates.md; the organisers have still not confirmed it.
2. **The cities that did best moved people or gave water space, and made the cleared land public.** Nijmegen (dike moved 350 m inland, a river park in its place), Christchurch (about 5,500 properties bought out, a 602 ha river corridor), Medellín's Moravia, Hamburg's HafenCity (raised ground, promenades built to flood). In PangeAI's measure only these moves score; walls do not.
3. **The cities that did worst defended ground that was sinking or unregulated.** Jakarta and Bangkok built walls while groundwater pumping lowered the land; Mexico City has the same pumping problem. Istanbul gave amnesty to 317,000 unsafe buildings, and Mexico City saw more than 40 buildings collapse through corruption. LA's alerts and hydrants failed in the January 2025 fires.
4. **Warnings save lives but do not move anyone.** Rio's 162 sirens and Medellín's 1,200 community sensors cut deaths sharply, yet people stay on the slopes: 27 died in the Granizal slide (Bello, on Medellín's hillside) in 2025.
5. **Heat is answered by access to cool places, not by greening alone.** Singapore's large green plan is modelled at about 0.13 °C island-wide. Paris opens schoolyards to everyone, and Phoenix keeps cooling centres open at night. In the toolkit, heat is one value per 28 km cell: a design cannot move anyone out of it.

## How the scores work

**Table A** (how well a real city handles its hazards). Each jury criterion is scored 0 to 3 from the fact sheets: 0 absent or failed, 1 plans or partial, 2 built and working in part, 3 built, tested by a real event, and held. I calibrated the agents' proposed scores to one standard: a score that rested on memory was lowered (Tokyo Smart, Singapore Flair), and a single park counts as 2, not 3, for Flair (Bangkok). The weighted score uses the jury's weights, (Hazard-proof × 30 + Smart × 15 + Sustainable × 15 + Flair × 40) / 3, out of 100. It is a judgement on desk evidence, not a measurement.

**Table B** (how good a city is as *our* pick). From the toolkit only, plus one judgement column:

| Part | Points | Rule |
|---|---|---|
| Movable hazards | 0 to 3 | Hazards that pass the lock (10,000 residents or 5%) in a zone a design can leave: river flood, coastal flood, liquefaction, landslide. City-wide zones (quake shaking, heat) cannot be left |
| Room to move | 0 to 2 | Share of residents in the largest movable zone: under 30% is 2, 30 to 60% is 1, over 60% is 0. "Everyone stays", so people need safe ground inside the boundary |
| Flythrough | 1 to 2 | Judgement: 2 for an iconic skyline or relief |
| Tool fit | 0 to 1 | 1 if the city has at most 2 million residents and at most 2,500 km² (one `export_features` call takes 2,500 km² and 150,000 buildings) |

Wildfire is left out of the movable hazards: the layer is the wildland-urban interface, which covers 63% of Hamburg and 84% of Hong Kong, and it is not one of the brief's six worst cases. It still counts in `check_city`'s own lock, which all 22 checked cities pass.

## Table A: real-world resilience

| # | City | Hazard-proof | Smart | Sustainable | Flair | Weighted | In one line |
|---|---|---|---|---|---|---|---|
| 1 | Nijmegen | 3 | 2 | 2 | 3 | 90 | Moved the dike, a river park took its place, flood level down 27 to 35 cm |
| 1 | Hamburg | 3 | 2 | 2 | 3 | 90 | HafenCity on raised ground stayed dry in 2007 and in the 2022 Zeynep surge |
| 3 | Copenhagen | 2 | 2 | 2 | 3 | 80 | Cloudburst parks that double as skate parks; less than half done |
| 4 | Rotterdam | 3 | 2 | 2 | 2 | 77 | Maeslant barrier closed in real storms; water squares mixed |
| 5 | Medellín | 1 | 3 | 2 | 3 | 75 | Community sensors, Metrocable, green corridors; slides still kill |
| 6 | Paris | 1 | 2 | 2 | 3 | 70 | OASIS schoolyards open to all; still high heat deaths |
| 7 | Tokyo | 2 | 2 | 1 | 2 | 62 | Underground discharge channel works; super levees about 15% built |
| 7 | San Francisco | 2 | 2 | 1 | 2 | 62 | 4,700+ soft-story retrofits; seawall unbuilt, fill still sinks |
| 9 | Christchurch | 3 | 1 | 2 | 1 | 58 | Buyout of liquefied land; slow and unequal |
| 9 | Hong Kong | 3 | 2 | 1 | 1 | 58 | 60,000 slopes registered and upgraded since 1977 |
| 11 | Singapore | 1 | 2 | 2 | 2 | 57 | S$100 bn fund for 100 years; little built and tested |
| 12 | New York | 1 | 2 | 1 | 2 | 52 | Post-Sandy defences mostly unbuilt a decade on |
| 12 | Bangkok | 1 | 1 | 2 | 2 | 52 | Centenary Park retention; wall on sinking ground |
| 14 | Kōchi | 2 | 2 | 1 | 1 | 48 | Triple protection 69% built; plans for weeks of flooding |
| 15 | Venice | 2 | 2 | 0 | 1 | 43 | MOSE holds, but only for under 60 cm of sea-level rise |
| 15 | Mexico City | 2 | 2 | 0 | 1 | 43 | Good code and early warning; corruption and sinking ground |
| 15 | Wellington | 2 | 1 | 1 | 1 | 43 | Legal deadlines for weak buildings, then extended |
| 18 | Phoenix | 1 | 2 | 1 | 1 | 38 | Heat office and 24/7 cooling; 400 to 600 deaths a year |
| 18 | Rio de Janeiro | 1 | 2 | 1 | 1 | 38 | Operations centre and sirens; no escape routes |
| 18 | Los Angeles | 1 | 1 | 2 | 1 | 38 | Cool pavement measured; 2025 fire alerts failed |
| 18 | Athens | 1 | 2 | 1 | 1 | 38 | Europe's first heat officer; Mati's dead-end streets |
| 18 | Lisbon | 1 | 1 | 2 | 1 | 38 | Drainage tunnels late; no retrofit mandate |
| 23 | Istanbul | 1 | 1 | 0 | 0 | 15 | 924,000 units rebuilt, 600,000 urgent left, amnesty |
| 24 | Jakarta | 0 | 1 | 0 | 0 | 5 | Wall against a city sinking up to 28 cm a year |

## Table B: fit as our project city

All counts from `check_city`. "Movable" lists the passing hazards a design can leave; the share is that of the largest movable zone.

| # | City | Residents | Six worst cases passing | Movable hazards | Largest movable zone | City-wide zones | Fit | call_id |
|---|---|---|---|---|---|---|---|---|
| 1 | New York | 8,459,932 | 3 | river, coast, landslide | 10% | none | 7 | `d13f33687cb14339` |
| 1 | Venice | 261,998 | 2 | river, coast | 12% | none | 7 | `cfd6485b740a304d` |
| 3 | San Francisco | 832,183 | 2 | liquefaction, landslide | 38% | quake | 6 | `8be3bdb7e45f69b1` |
| 3 | Lisbon | 584,017 | 2 | landslide | 30% | quake | 6 | `b8dad2fe8c8d6a78` |
| 3 | Athens | 634,334 | 3 | landslide | 11% | quake, heat | 6 | `2f7b6fa49bf9077f` |
| 3 | Phoenix | 1,932,467 | 3 | river, landslide | 7% | heat | 6 | `b0ddec488b559a6a` |
| 3 | Rio de Janeiro | 7,059,844 | 4 | river, coast, landslide | 40% | none | 6 | `31d23b412a785d99` |
| 3 | Singapore | 6,098,208 | 3 | coast, landslide | 4% | heat | 6 | `03bc8ab400d30b21` |
| 3 | Los Angeles | 3,946,655 | 3 | river, liquefaction, landslide | 15% | quake | 6 | `8477343c3e211fcc` |
| 3 | Paris | 2,257,012 | 2 | river, landslide | 7% | none | 6 | `69f4d7371a7d800f` |
| 11 | Kōchi | 293,207 | 4 | river, coast, liquefaction, landslide | 65% | quake | 5 | `6c2976cefa52c228` |
| 11 | Tokyo (23 wards) | 9,170,637 | 4 | river, coast, liquefaction, landslide | 97% | quake | 5 | `6b69d314e80bd477` |
| 11 | Rotterdam | 407,167 | 2 | river, coast | 49% | none | 5 | `e1d4879133584f73` |
| 11 | Hamburg | 1,804,556 | 1 | river | 16% | none | 5 | `24a51e0e543a4348` |
| 11 | Copenhagen | 688,626 | 1 | coast | 4% | none | 5 | `ac5930b971cc8d74` |
| 11 | Mexico City | 7,781,528 | 3 | river, liquefaction, landslide | 48% | quake | 5 | `0dd960435859f635` |
| 11 | Hong Kong | 7,483,911 | 3 | river, coast, landslide | 75% | none | 5 | `1059bed427d29864` |
| 18 | Medellín | 2,319,061 | 2 | liquefaction, landslide | 60% | quake | 4 | `1a559c544c80c4e7` |
| 18 | Christchurch (Central) | 378,638 | 2 | liquefaction, landslide | 82% | quake | 4 | `19b9c4517f704fcd` |
| 18 | Nijmegen | 187,773 | 1 | river | 33% | none | 4 | `f4430b50dda0837f` |
| 18 | Bangkok | 12,370,720 | 4 | river, coast, landslide | 79% | heat | 4 | `560965e82c15a000` |
| 18 | Jakarta (province) | 11,144,011 | 4 | river, coast, liquefaction | 100% | quake, heat | 4 | `62d1f789751c226f` |
| | Istanbul | | | | | | not checked | boundary 11,283 km², over the 10,000 km² limit (`735d4759e4d4eeca`) |
| | Wellington | | | | | | not checked | no city boundary resolves (also #i9) |

How to read it:

- **Venice** is the surprise: a compact municipality with two movable flood zones, only 12% of residents in the larger one, and the mainland (Mestre) as safe ground. It is a Flair magnet too. Its weakness is Table A: everything it built is defence, which the toolkit does not count.
- **New York** has the most room to move, but 8.5 million residents make the twin and the exports heavy. A borough would fit the tools better if a borough may be the "city" (open question to the organisers in city-candidates.md).
- **Kōchi** has the most hazards to improve (4 movable) but 65% of residents in the river zone. Rehousing that many inside the boundary is the hardest "Everyone stays" problem in the list. This metric favours room to move; the ranking in city-candidates.md favours hazard count. Both are fair; the choice is #i2.
- **Hamburg, Copenhagen and Nijmegen**, the best real-world adapters, are weak picks: only one of the six worst cases passes, because the toolkit has no storm tide for them (Hamburg, Nijmegen) or no river (Copenhagen).
- Boundaries that are not the city: Jakarta resolved to the province (sea included), Christchurch to "Christchurch Central" (295 km²), Tokyo to the 23 wards, Hong Kong to 2,755 km² with sea. Their counts describe those areas.
- Sun and wind are not scored: they come from the solar and wind atlases, not from `check_city`. Next step for the top picks.

## Good and bad, city by city

Each table gives what works and what fails, with the evidence in short; the full claim, its number and its URL are in the linked fact sheet. The toolkit line gives the residents `check_city` counts in each zone today.

### Nijmegen, Netherlands · [river-heat](city-lessons/river-heat.md)

| Good | Bad |
|---|---|
| Dike moved about 350 m inland, bypass channel takes about a third of high flow; flood level down about 27 cm (design), 35 cm (reported) | Lent residents opposed the move; homes cleared and compensated |
| Works by location, not a higher wall | Final cost or overrun not found (€351 m listed) |
| Social cost-benefit positive by over USD 295 m | Environmental groups objected to landscape change |
| Spiegelwaal river park flooded as designed in the January 2018 high water | Not tested by a record flood |

Lesson: set the flood strip aside as a park and bypass before houses go there; move people early and pay fairly. Toolkit: river flood 62,360 of 187,773 (`f4430b50dda0837f`); coast not modelled.

### Hamburg, Germany · [candidates](city-lessons/candidates.md)

| Good | Bad |
|---|---|
| HafenCity on a terrace about 8 m above sea level, promenades built to flood; dry in 2007 and in the 2022 Zeynep surge (3.75 m) | About 14 km² more sealed surface 2018 to 2024, up in 56 of 63 districts (secondary source) |
| Developers pay for parcel-level protection; residential blocks run and test their own gates | Heat plan came late (not before mid-2024) |
| About €6 bn invested 1959 to 2007 after the 1962 flood | Dike raising is squeezed by space; HafenCity is safe "for this century" |
| Green roofs 138 to 168 ha against a 100 ha target | Toolkit has no storm tide for Hamburg (station 28.8 km away) |

Lesson: raise the ground and let the edge flood instead of walling the water out, and cap new sealing at the same time. Toolkit: river flood 289,234 of 1,804,556 (`24a51e0e543a4348`); coastal not modelled for 99.99%.

### Copenhagen, Denmark · [coastal](city-lessons/coastal.md)

| Good | Bad |
|---|---|
| Cloudburst plan after the 2011 flood (DKK 5 to 6 bn damage): about 300 projects ranked by flood maps and cost-benefit | Due 2032, less than halfway, "no end date now" |
| Enghave Park and basins double as skate parks and amphitheatres | Cloudburst roads stalled by mains and cables underground |
| Estimated to avoid about DKK 16 bn of damage over 100 years | Lynetteholm island: lawsuits, environmental doubts, cost DKK 13 to 70 bn by source |

Lesson: build rain defence as many small multi-use parks tied to hazard maps, and budget for what lies underground and for twice the time. Toolkit: coast 30,259 of 688,626 (`ac5930b971cc8d74`); no river zone.

### Rotterdam, Netherlands · [coastal](city-lessons/coastal.md)

| Good | Bad |
|---|---|
| Maeslant barrier (surge up to 5 m) closed in real storms in 2007 and 2018 | Bloemhof water-square pilot failed without residents' support |
| Benthemplein water square: 1,800 m³ storage and a sports court | Water squares expensive; reviewed as "mixed success" |
| Green roofs counted by detection: 360,000 m² | Adaptation linked to rising rents and displacement in south Rotterdam |
| | Outside-dike port land exposure rises; barrier replacement after 2070 unpriced |

Lesson: put the barrier around the city, and make plazas, roofs and parks water stores designed with the people who use them. Toolkit: river 198,484, coast 153,037 of 407,167 (`e1d4879133584f73`), "defences not modelled".

### Medellín, Colombia · [quake](city-lessons/quake.md)

| Good | Bad |
|---|---|
| SIATA: about 1,200 sensors, most looked after by residents; 78% of slide units flagged high before a 2025 event | 27 dead in the 2025 Granizal slide on the hillside despite warnings |
| Metrocable cut hillside trips from 2 hours to 30 minutes | Moravia eviction halted by a court in 2022; people rebuild |
| Green corridors: surface 40.5 to 30.2 °C in corridor spots (city data) | Corridor numbers mostly from the city; council asked for clarity |
| Moravia: dump turned into a garden, about 1,700 families relocated | Villatina 1987: about 500 dead on an unstable slope |

Lesson: put sensing, transit and cool green where the poorest live, but still move people off the steepest slopes. Toolkit: landslide 1,398,365, liquefaction 466,883 of 2,319,061 (`1a559c544c80c4e7`).

### Paris, France · [river-heat](city-lessons/river-heat.md)

| Good | Bad |
|---|---|
| OASIS: schoolyards unsealed, planted, open to neighbours; 75 to 208 done, all 770 by 2050 | Highest heat-wave excess deaths among capitals in one 2025 study |
| 140 green spaces open 24 h during heat alerts, cool rooms | Heat exposure follows income (Banque de France paper) |
| Heat vulnerability mapped at fine scale | Seine flood funding "not commensurate with the stakes" (OECD) |

Lesson: give every neighbourhood a cool refuge within walking distance, and retrofit the hot buildings where vulnerable people sleep. Toolkit: river 160,400, landslide 25,689 of 2,257,012 (`69f4d7371a7d800f`).

### Tokyo, Japan · [quake](city-lessons/quake.md)

| Good | Bad |
|---|---|
| Underground discharge channel (about ¥230 bn) used in over 100 events, credited in Typhoon Hagibis 2019 | Super levees about 15% of the 1987 plan; "too slow" |
| Quake-resistant housing 81% to 92%; worst-case deaths estimate 9,600 to 6,100 | 1.5 million people still in zero-metre zones |
| Compacted ground (Tokyo Disneyland) liquefied far less than Urayasu in 2011 | Urayasu liquefaction repairs about ¥73.4 bn |
| Dense wooden districts tracked (8,600 ha) with a target of zero | Elderly residents resist redevelopment |

Lesson: build discharge capacity and improve the ground before housing, because retrofitting defences around millions takes decades. Toolkit: liquefaction 8,919,667, river 2,673,423, coast 1,043,287 of 9,170,637 (`6b69d314e80bd477`).

### San Francisco, USA · [candidates](city-lessons/candidates.md)

| Good | Bad |
|---|---|
| Mandatory soft-story retrofit: 4,700+ buildings (figure undated) | Millennium Tower on bay mud sank and tilted |
| Enforcement: only 18 scofflaws two years in | Seawall estimate $13.6 bn (2024) to $17.8 bn (2026 dollars), federal share open |
| Improved ground on Treasure Island held in 1989 while fill nearby failed | Retrofit uptake lower in poorer and older stock; soil not addressed |
| Seawall staged against measured sea-level rise | Mission Bay fill reported sinking |

Lesson: do not build on liquefiable fill; improve the ground under new blocks and retrofit old stock by tier with deadlines. Toolkit: landslide 318,480, liquefaction 92,675 of 832,183 (`8be3bdb7e45f69b1`).

### Christchurch, New Zealand · [quake](city-lessons/quake.md)

| Good | Bad |
|---|---|
| Red zone from land-damage maps: over 8,000 properties bought, about 5,500 in the river corridor | Offers to uninsured owners ruled unlawful by the Supreme Court |
| About 80% of owners accepted an offer | Insurance and EQC settlements delayed for years |
| 602 ha back in public hands, NZ$316 m committed to the corridor | Regeneration plan called "unachievable"; empty houses drew crime |

Lesson: draw the no-build line from mapped ground damage, pay fast and fairly, and fund the cleared land's new use at the same time. Toolkit (Christchurch Central): liquefaction 309,109, landslide 27,265 of 378,638 (`19b9c4517f704fcd`).

### Hong Kong · [slide-fire](city-lessons/slide-fire.md)

| Good | Bad |
|---|---|
| Slope register of about 60,000 slopes, each with an owner | Redhill 2023 slide exposed illegal works and slack enforcement |
| HK$30.3 bn spent, about 6,852 government slopes upgraded by March 2025 | Mangkhut 2018: record surges; Tai O at 3.73 m against 3.8 m protection |
| After the 2008 storm (1,000+ slides) natural hillsides were added | Defence needs upkeep forever; private owners carry the bill |

Lesson: give every slope and sea wall a named owner, a register and a funded inspection cycle. Toolkit: landslide 5,600,301, river 249,511, coast 201,783 of 7,483,911 (`1059bed427d29864`).

### Singapore · [river-heat](city-lessons/river-heat.md)

| Good | Bad |
|---|---|
| Dedicated fund: S$5 bn seeded, S$100 bn+ over 100 years | Green plan models only about 0.13 °C island-wide cooling |
| Cooling Singapore digital twin used for siting | No stop-work orders for migrant workers in the 2022 hot spell |
| Park within 10 minutes of every home by 2030; 300+ ha skyrise greenery | Long Island coastal reclamation still a study |

Lesson: ring-fence long-term adaptation money, and protect outdoor workers by rule, not guidance. Toolkit: landslide 247,853, coast 46,584 of 6,098,208, heat city-wide (`03bc8ab400d30b21`).

### New York City, USA · [coastal](city-lessons/coastal.md)

| Good | Bad |
|---|---|
| First East Side Coastal Resiliency section built, park raised 8 to 10 ft | ESCR $1.9 bn: 13.3% spent by 2022; Raise Shorelines 0.3% |
| Floodplain buildings and value tracked yearly | Floodplain property value up 44% in ten years: exposure grows |
| 73% of federal recovery funds spent | Lower Manhattan funded, other districts without plans |

Lesson: stop adding value in the floodplain, and fund the full protection up front and equally. Toolkit: river 883,203, landslide 294,103, coast 222,261 of 8,459,932 (`d13f33687cb14339`).

### Bangkok, Thailand · [river-heat](city-lessons/river-heat.md)

| Good | Bad |
|---|---|
| Groundwater pumping curbed in 1977: sinking from about 3 to about 1 cm a year | 2011: about 815 dead, USD 46.5 bn; defences failed |
| Centenary Park holds about 1 million gallons in a dense district | Inner city kept dry, outer districts flooded |
| 88 km floodwall held one later high water with 70 cm to spare | Post-2011 schemes delayed or abandoned |

Lesson: never put a sinking city behind one wall; stop pumping, protect the whole basin, spread retention parks. Toolkit: river 9,717,999 of 12,370,720, heat city-wide (`560965e82c15a000`).

### Kōchi, Japan · [candidates](city-lessons/candidates.md)

| Good | Bad |
|---|---|
| Urado Bay triple protection 69% built, progress published | Lines 2 and 3 at 44%, done not before FY2031 |
| Plans for long inundation: pump routes, road opening | Without defences about 1.5 months of flooding, 120,000 evacuees (prefecture estimate) |
| Refuge buildings to be stocked for the rescue wait | Some towers in the prefecture below revised wave heights |
| Damage estimates updated by plan phase | Population shrinking and ageing |

Lesson: plan for how long the ground stays flooded, not only the wave. Toolkit: river 190,122, liquefaction 190,798, landslide 127,374, coast 35,446 of 293,207 (`6c2976cefa52c228`).

### Venice, Italy · [coastal](city-lessons/coastal.md)

| Good | Bad |
|---|---|
| MOSE raised 100 times by March 2025, an estimated €2.6 bn damage avoided (government figure) | Cost about USD 2 bn to 6 bn; about USD 1 bn lost to corruption; 2014 arrests |
| 2019-level tides (187 cm) now blocked | Designed for under 60 cm of sea-level rise; at +70 cm closed more than open |
| Ships pass when gates are open | No plan B; lagoon harmed by frequent closure |

Lesson: a movable barrier buys decades; put the second plan (raise, relocate) in the same budget. Toolkit: coast 30,165, river 10,658 of 261,998 (`cfd6485b740a304d`).

### Mexico City, Mexico · [quake](city-lessons/quake.md)

| Good | Bad |
|---|---|
| Post-1985 code; most 2017 collapses predated 1987 | Corruption behind more than 40 collapses in 2017 |
| SASMEX early warning: 12 to 48 s lead time | Some residents got no warning in 2017 |
| Deaths 2017 (hundreds) far below 1985 (thousands) | Ground sinks up to about 35 to 50 cm a year from pumping |

Lesson: a code is only as safe as its independent inspection, and no pumping under a lakebed city. Toolkit: liquefaction 3,721,258, landslide 1,454,231, river 609,399 of 7,781,528 (`0dd960435859f635`).

### Wellington, New Zealand · [candidates](city-lessons/candidates.md)

| Good | Bad |
|---|---|
| Legal deadlines and public register for 598 quake-prone buildings | Deadlines extended 4 years nationally in 2024 |
| Statistics House failure in 2016 investigated, rules revised | Modern buildings failed in 2016 despite good ratings |
| Plan discourages building in high-hazard areas | No landslide overlay found; NZ$4 to 5 m a year on walls |

Lesson: dated deadlines for weak buildings, and keep the growth plan off slip and low-lying land. Toolkit: no boundary resolves.

### Phoenix, USA · [river-heat](city-lessons/river-heat.md)

| Good | Bad |
|---|---|
| First publicly funded heat office (USD 2.8 m) and yearly plan | 645 heat deaths in 2023, 602 in 2024, 425 (preliminary) in 2025, about half homeless |
| 24/7 cooling centres after a third of 911 heat calls came out of hours | Cool pavement raises the heat a pedestrian feels by about 5.5 °F (ASU) |
| Shade plan counts built shade, not only trees | Shade goal far off: median tract 11% canopy |

Lesson: keep cooling open when people die, at night, and test cool surfaces on pedestrians before paving. Toolkit: river 142,593, landslide 91,521 of 1,932,467, heat city-wide (`b0ddec488b559a6a`).

### Rio de Janeiro, Brazil · [slide-fire](city-lessons/slide-fire.md)

| Good | Bad |
|---|---|
| Operations centre (COR) joins agencies and cameras | Sirens triggered by rain gauges after manual sign-off |
| 162 sirens in 103 mapped risk areas; 4 deaths in monitored areas since 2011 | Fewer sirens working in 2024 than in 2011 (one investigation) |
| | No escape routes or rehousing; resettlement called eviction |

Lesson: pair every alarm with a drained, signed escape route and a home to move to. Toolkit: wildfire 4,111,729, landslide 2,802,665, heat 1,162,474 of 7,059,844 (`31d23b412a785d99`).

### Los Angeles, USA · [slide-fire](city-lessons/slide-fire.md)

| Good | Bad |
|---|---|
| Soft-story ordinance 2015, modelled $1.3 bn cost against $41 bn losses avoided | 2025 fires: missing or late alerts; Altadena alert over an hour late |
| Cool pavement 175+ lane miles, up to 5 °C surface cooling measured | Hydrants ran dry; reservoir drained without telling firefighters |
| | Most of burned Altadena lay outside mapped high-risk zones |

Lesson: test hydrants, water and alerts as one system, and map fire for ember spread into the city. Toolkit: wildfire 608,202, landslide 573,161, river 215,738, liquefaction 139,739 of 3,946,655 (`8477343c3e211fcc`).

### Athens, Greece · [slide-fire](city-lessons/slide-fire.md)

| Good | Bad |
|---|---|
| 112 alerts: 45 areas evacuated in the 2024 Attica fire | Mati 2018: 104 dead in a dead-end grid with one exit |
| First Chief Heat Officer in Europe (2021), cooling centres in all 7 districts | Only 10 of 21 defendants convicted, on misdemeanours |
| Midday closures and outdoor-work bans in heat waves | Six tourist deaths in the June 2024 heat wave |

Lesson: design streets, exits and refuges for evacuation before the first fire. Toolkit (Municipality of Athens): landslide 72,009 of 634,334; quake and heat city-wide (`2f7b6fa49bf9077f`).

### Lisbon, Portugal · [candidates](city-lessons/candidates.md)

| Good | Bad |
|---|---|
| Pombaline timber frame: a deliberate quake design after 1755 | No retrofit duty for private buildings; works rarely checked |
| Drainage tunnels about €250 m, 5 km tunnel bored in about 18 months | Tunnel six months late; some flooding stays |
| 100,000+ trees planted; elderly near water had lower heat mortality | Private-building seismic support not started by June 2025 |

Lesson: require a seismic check at every renovation, and pair tunnels with permeable ground. Toolkit: wildfire 238,237, landslide 173,895 of 584,017; quake city-wide (`b8dad2fe8c8d6a78`).

### Istanbul, Türkiye · [quake](city-lessons/quake.md)

| Good | Bad |
|---|---|
| 924,000+ housing units rebuilt since 2012 | 317,000 Istanbul buildings used the 2018 amnesty |
| Post-1999 rules: 98 collapses among 29,997 inspected buildings in Hatay (2023) | About 600,000 homes still need urgent work |
| | Evacuation green space built over; critics see risk as a pretext for redevelopment |

Lesson: no amnesty for unsafe buildings, protect evacuation space by law, rebuild the riskiest districts first. Toolkit: boundary too large to check.

### Jakarta, Indonesia · [coastal](city-lessons/coastal.md)

| Good | Bad |
|---|---|
| Groundwater ban for large buildings announced | North sinks up to about 28 cm a year; about 40% below sea level |
| 8 of 29 miles of coastal wall built | Coastal wall collapsed in 2007; 66 dead in the 2020 floods |
| | Mangroves from about 2,700 to 60 acres; capital moving to Borneo |

Lesson: stop the sinking before building a wall, and keep people off ground falling below the sea. Toolkit (province): river 742,091, coast 191,880 of 11,144,011; quake and heat city-wide (`62d1f789751c226f`).

## What generalises

| Works | Fails |
|---|---|
| Give water and ground room: move the dike, buy out the zone, keep the cleared land public and green (Nijmegen, Christchurch, Moravia) | Defend sinking or unregulated ground (Jakarta, Bangkok, Mexico City) |
| Raise the ground and let the edge flood (HafenCity) | One wall or barrier with no plan B (Venice, Bangkok) |
| Many small multi-use stores for water: parks, squares, roofs (Copenhagen, Rotterdam, Bangkok's Centenary Park) | Building without the residents (Bloemhof, Lent, Moravia evictions) |
| A register with named owners and a funded cycle (Hong Kong slopes, Wellington buildings) | Amnesty, corruption, unenforced codes (Istanbul, Mexico City) |
| Community sensing and one operations room (Medellín SIATA, Rio COR) | Alerts without routes or water (Mati, LA 2025, Rio's slopes) |
| Cool refuges within walking distance, open when people die (Paris OASIS, Phoenix 24/7) | Counting modelled greening as the heat answer (Singapore 0.13 °C) or paving that heats pedestrians (Phoenix) |
| Improving the ground before building (Tokyo Disneyland, Treasure Island) | Adding value in the floodplain (New York +44%) |
| Measured, published progress (Kōchi 69%, Hong Kong slope counts) | Plans that stall for a decade (New York ESCR, Tokyo super levees, Copenhagen) |

## The blueprint: one city from all of it

Generic: not tied to a city until #i2 decides. Each rule names where it was proven and the criterion it serves. In the toolkit's measure only rules that change *where* people and buildings are can lower a Hazard-proof count; the rest earn Smart, Sustainable and Flair.

### Where people live (Hazard-proof, 30)

1. **No homes in a movable hazard zone.** Read river flood, coastal flood, liquefaction and landslide zones from the toolkit; homes inside are rebuilt on safe ground inside the boundary (Christchurch's red zone, Nijmegen's Lent, Moravia). Nobody leaves the city
2. **Rehouse close by, fast and fairly**: the new district is ready before the old one empties, same neighbourhood ties, no difference for the uninsured (Christchurch's court ruling, Moravia's halted eviction)
3. **Build up on safe ground** to fit everyone: the room-to-move share in Table B says how much denser the safe ground must get
4. **Improve the ground under anything that must stay** near water or fill: ports, stations (Tokyo Disneyland, Treasure Island)

### What the emptied zones become (Sustainable, 15; Flair, 40)

5. **River and coastal zones become parks that flood**: bypass channels, wetland, tidal marsh, promenades built to go under (Spiegelwaal, HafenCity, Enghave Park)
6. **Landslide zones become forest**: roots hold soil, biomass and carbon rise, measured against today's `land_today`
7. **Many small water stores in the city too**: squares, roofs, schoolyards (Benthemplein, Centenary Park, OASIS), each designed with its users

### How the city runs (Smart, 15)

8. **Shelters and routes on safe ground, sized and placed by the zone counts**, stocked for days (Kōchi's refuge buildings); every alert has a mapped route (the opposite of Mati)
9. **One operations room and community sensors** (Rio COR, Medellín SIATA), with warning chains tested every year
10. **Transit where people live after the move**, including cable cars up the hills (Metrocable)
11. **Shade and cool refuges within a short walk of every home, open around the clock in heat**, placed where the heat layer and density meet (OASIS, Phoenix); built shade where trees cannot grow fast enough
12. **Power from the place**: solar and wind sited on the atlases, sized for the hottest projected cooling demand, with storage (not yet researched here; #i18)

### Rules that keep it true (shown in the twin as policy cards)

13. **A register with a named owner** for every slope, wall, pump and shelter, with a funded inspection cycle (Hong Kong)
14. **No groundwater pumping under soft ground; no amnesty; independent inspection** (Jakarta, Bangkok, Mexico City, Istanbul)
15. **Defences as a second layer, labelled honestly**: a barrier or levee may be shown, but the toolkit does not count it ("defences not modelled")
16. **Progress published as numbers** (Kōchi, Hong Kong), which is also how the brief judges

## Limits

- Desk facts come from search summaries, not full pages; disputed figures are kept as ranges in the fact sheets
- Table A scores are judgements on uneven evidence: cities with more press (Rotterdam, Copenhagen) have more documented good and bad
- Table B uses residents only; `built_m2_in_zone` was logged only for the four candidates. Sun and wind, building heights and boundary choice are not in it
- Heat counts as city-wide wherever it passes; the 28 km grid means no design can change it
- The wildfire layer marks the wildland-urban interface and counts large shares of almost every city; it was left out of "movable"
- Istanbul and Wellington have no toolkit numbers
