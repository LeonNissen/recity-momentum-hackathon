# City candidates: live numbers and desk comparison

> Written before the Seattle decision of 5 December: current Seattle numbers are in [docs/research/seattle-design.md](seattle-design.md) and [README.md](../../README.md)

Ticket #i9, 5 December 2026. **The section "Live numbers" is from the PangeAI toolkit**, each number with its receipt in `data/calls/` (`uv run python tools/calllog.py get <key>`). Everything from "Desk comparison" down is the earlier desk research: no number there comes from the toolkit, so none of it may appear in the twin or the film.

## Live numbers (toolkit, data version 2026-12-02b, 5 December about 15:15 PT)

Read with `check_city` on the boundary `find_place` returned. Frame: the six worst-case scenarios of the brief first ([decisions.md](../decisions.md)), wildfire after. Storm tide and sea level are one layer, `flood_coast`. A scenario "passes" when at least 10,000 residents (or 5% of the city) are in its zone.

### Residents in each worst-case zone today

| | Hamburg | San Francisco | Lisbon | Kōchi |
|---|---|---|---|---|
| `check_city` receipt | `24a51e0e543a4348` | `8be3bdb7e45f69b1` | `b8dad2fe8c8d6a78` | `6c2976cefa52c228` |
| Boundary (`find_place`) | 981 km², admin level 4 (the state, with Neuwerk island) | 601 km², admin level 6 (city and county, mostly water) | 87 km², admin level 7 | 576 km², admin level 7 (with sea) |
| Residents 2025 | 1,804,556 | 832,183 | 584,017 | 293,207 |
| River flood, 1 in 500 years | **289,234** (16%) | 43 | 7,144 | **190,122** (65%) |
| Storm tide plus sea level 2100 | 141; **not modelled for 99.99% of residents** | 2,292 | 249; not modelled for 35% of residents | **35,446** (12%) |
| Quake shaking (0.1 g or more) | 0 | 832,183 (all) | 584,017 (all, city-wide) | 293,207 (all) |
| Liquefaction, the compared part of quake | 0 | **92,675** (11%) | 8,851 | **190,798** (65%) |
| Landslide | 1,377 | **318,480** (38%) | **173,895** (30%) | **127,374** (43%) |
| Heat, 30 or more days above 35 °C | 0, not in the zone | 0, not in the zone | 0, not in the zone | 0, not in the zone |
| Of the six scenarios, pass the lock | **1** (river flood) | **2** (quake, landslide) | **2** (quake, landslide) | **4** (river flood, coastal flood, quake, landslide) |
| Wildfire (not one of the six) | 1,133,230 (63%) | 86,158 (10%) | 238,237 (41%) | 228,003 (78%) |
| Hazards counted by `check_city` for the lock | 2 of 6 | 3 of 6 | 3 of 6 | 5 of 6 |
| Green land today | 52,583 ha | 2,965 ha | 3,170 ha | 23,967 ha |
| Biomass carbon today | 1,962,377 t | 147,155 t | 53,461 t | 1,248,872 t |

Bold: passes the threshold. Percentages are our division of the two receipt numbers. `check_city` reports built m² per zone, not a building count; the m² values are in the log under `<city>.<layer>.built_m2`.

**Wellington has no live numbers.** `find_place` resolves only the Wellington region (15,941 km², over the 10,000 km² limit, receipt `a445f76ce1454b0e`); no city boundary exists at admin level 6 or 7. It would need an own boundary drawn and saved with `save_shapes`. Not done: it is a reserve.

### What the numbers say

1. **Hamburg's storm tide is not in the data.** The coastal layer is "not modelled for 99.99% of residents: nearest storm-tide station 28.8 km away (limit 25 km) (and 6 other reasons)". The city's signature hazard therefore cannot be scored, and Hamburg passes the two-hazard lock only through river flood and wildfire. Of the six scenarios only one counts. **Hypothesis, not verified:** a smaller own boundary along the Elbe would not change this, because the limit is the distance from each place to the nearest storm-tide station; what would falsify it is a `check_city` on such a boundary that shows coastal residents
2. **Heat counts nowhere.** No candidate reaches 30 days above 35 °C, so heat cannot be one of the lock hazards in any of them. It stays a design topic (cooling demand, shade), not a counted one
3. **Shaking is city-wide in all three quake cities.** The server counts it for the lock, but marks the comparison "via liquefaction": what a design can reduce is the residents on liquefiable ground
4. **Kōchi is the only candidate where the fine-grained hazards carry people:** 65% of residents in the river flood zone (90 m grid) and 12% in the coastal zone (30 m grid). San Francisco's and Lisbon's counted hazards are the 1 km classes (landslide, liquefaction), where a design moves people only block by coarse block
5. **Lisbon's quake does not compare:** only 8,851 residents on liquefiable ground, under the threshold. Its one comparable scenario of the six is landslide

### Which scenarios a design can reduce, per city

By the zone rules in [pangeai-mcp.md](pangeai-mcp.md): a count falls when residents and built surface sit outside the zone. Whether a defence in place (a dike, a retrofit) counts is still an open question to the organisers.

| City | Scenarios of the six that pass and can be reduced | At what grain |
|---|---|---|
| Kōchi | River flood 190,122; coastal flood 35,446; liquefaction 190,798; landslide 127,374 | 90 m, 30 m, 1 km, 1 km |
| San Francisco | Liquefaction 92,675; landslide 318,480 | 1 km, 1 km |
| Lisbon | Landslide 173,895 | 1 km |
| Hamburg | River flood 289,234 | 90 m |

### Buildings with a height, for the 3D twin

One `export_features` sample per city, buildings within 1 km of the centre. The share is counted by us in the downloaded file (property `height_m`), so it is our number from toolkit data, and it describes the centre only.

| | Hamburg | San Francisco | Lisbon | Kōchi |
|---|---|---|---|---|
| Receipt | `7a0bdbae9859aa89` | `788d955841b0232f` | `2571a3a51d520376` | `839e5f9414398ab6` |
| Buildings in the sample | 1,800 | 3,306 | 6,092 | 7,200 |
| With `height_m` | 318 (18%) | 3,095 (94%) | 107 (2%) | 0 (0%) |
| With `num_floors` | 993 (55%) | 200 | 1,365 (22%) | 10 |

Outside San Francisco the twin needs another height source: the toolkit's `building_height_100m` grid (JRC, 2018, coarse), floor counts where they exist, or outside data (Hamburg's LoD2 model, Japan's PLATEAU; neither checked).

Exports for a whole city: every boundary is under the 2,500 km² limit of `export_features`, so one call by area. The building count of a whole city was not measured; above 150,000 the server splits the area into 4. The first call of a sample took about a minute before the file was ready.

### Recommendation after the live numbers

Hamburg first does **not** hold. Ranking on what the brief scores:

1. **Kōchi.** Four of the six scenarios pass, two of them floods on fine grids, and two thirds of the city sit in a zone today, so the measured reduction against today's city (Hazard-proof, 30 points) has the most room. PangeAI has Japanese customers. Costs: no building heights in the toolkit, so the fly-through (Flair, 40 points) depends on a second height source, and the city is not widely known. Open: how much safe ground lies inside the boundary, since nobody may be moved out; an `export_grid` of the hazard zones answers that
2. **San Francisco.** Best 3D data by far (94% of central buildings with a height), known to every judge, 2 of the six pass with large counts. Costs: both are 1 km classes, the coastal flood counts only 2,292 residents, and it is probably the most common pick
3. **Lisbon.** Like San Francisco with worse data: one comparable scenario, 2% heights
4. **Hamburg.** One scenario, its storm tide missing from the data

The choice between 1 and 2 is the trade between the Hazard-proof count and the fly-through, and it is a human's (#i2). Marek Miltner of PangeAI said in the organiser chat that the idea is "more about improving resilience of existing cities/places" ([challenge-brief.md](../challenge-brief.md)), which fits a design that reworks the existing city and is measured against it.

Toolkit use for this section: 24 calls on the Free plan (3 at sign-in, 8 `find_place` of which 3 refused for Wellington, 5 `check_city` of which 1 "call again", 8 `export_features` of which 4 "call again"). No limit was reported.

## Desk comparison (before the sign-in, superseded where the live numbers differ)

## What the brief makes a good city

From [challenge-brief.md](../challenge-brief.md) and [pangeai-mcp.md](pangeai-mcp.md):

1. **Passes the locks:** at least 100,000 residents and two hazards with at least 10,000 residents (or 5%) in the zone. Quake shaking and liquefaction count as one
2. **Has something to win:** Hazard-proof (30 points) is "fewer people and buildings in harm's way than today's city in each worst case", so a city with many people in the zones today can show a large reduction
3. **Has somewhere to go:** nobody may be moved out, so safe ground must exist inside the boundary
4. **Fits the tools:** 10,000 km² for `check_city`; 2,500 km² and 150,000 buildings per `export_features` call
5. **Runs on its place:** strong sun or wind for Smart and Sustainable (15 points each)
6. **Looks good from the air:** Flair is 40 points. Building heights in the data and a recognisable shape help
7. **Means something to the jury:** PangeAI's own case studies are in Hamburg and Japan

## The question that decides the ranking

**Hypothesis; the zone rules are now read from the live server and support it, the organisers have not confirmed it:** PangeAI re-runs the score by counting residents and buildings of our design inside each hazard zone, with the same zone rules `check_city` uses on today's city.

If that is right, the resolution of each hazard layer decides what a design can change:

| Hazard layer | Resolution | Can a design move people out of the zone inside the city? |
|---|---|---|
| Coastal flood | 30 m | Yes, street by street |
| River flood | 90 m | Yes |
| Wildfire | 10 m | Yes |
| Landslide, liquefaction | 1 km classes | Only coarsely |
| Quake shaking | 5 km | Probably not: the whole city is usually one zone |
| Scorching days | about 28 km | No: one value for the city |

Under this hypothesis a city whose two lock hazards are both floods can show a large measured reduction, while a quake city can only show it for its second hazard. Whether protection in place (a dike, a retrofitted building) counts, or only location, is not in the brief.

**What falsifies it:** `list_layers` returns "the zone rule for hazards"; if a zone rule depends on something a design can change other than location, or if the organisers say defences count, the ranking below shifts towards the quake cities. Check on the live server first, and ask the organisers.

## Candidates

| | Hamburg | San Francisco | Lisbon | Wellington | Kōchi |
|---|---|---|---|---|---|
| Residents | about 1.9 million (from memory) | about 0.8 million (from memory) | 548,703 (2022) | 203,000 to 215,000 | about 0.32 million (from memory) |
| Area | about 755 km² (from memory) | about 121 km² land (from memory) | 100 km² | 290 km² | about 309 km² (from memory) |
| Lock hazard 1 | Storm tide plus sea level: one sixth of the city flooded in 1962, 60,000 homeless | Quake shaking, city-wide; 12% of residents exposed to liquefaction in a M7.0 Hayward quake | Quake shaking (1755: 85% of buildings destroyed) | Quake shaking; over 75% of residents within 10 km of the Wellington Fault | Quake shaking (Nankai Trough, from memory) |
| Lock hazard 2 | River flood on the Elbe (expected in the JRC layer, not checked) | Coastal flood: about 37,200 residents in the zone of a 100-year flood with 66 inches of sea-level rise (city assessment 2020) | Coastal flood along the Tagus; river and urban flood rated very low | Landslide on steep slopes; coastal flood in low-lying parts | River flood and storm tide in a low delta (from memory) |
| Both lock hazards movable by design (hypothesis above) | Yes, both floods | One of two | One of two | One of two, landslide only coarsely | One or two of three |
| Safe ground inside the boundary | Yes: the higher ground north and south of the Elbe marsh (from memory) | Yes: hills | Yes: hills | Yes, but steep | Limited: the centre sits in the delta (from memory) |
| Tool fit | Large: several `export_features` calls, building count not checked | Good: compact | Good: compact | Good: small | Good |
| Sun and wind | Strong wind, modest sun (from memory) | Good sun, moderate wind (from memory) | Strong sun (from memory) | Very strong wind (from memory) | Good sun (from memory) |
| From the air | Harbour, Elbe, HafenCity; flat | Iconic, hilly, the jury's own city | Hills and river, striking | Harbour and hills, striking | Not widely known |
| Jury link | PangeAI's BVE housing study is in Hamburg | The hackathon is here; likely the most-picked city | None known | None known | PangeAI's Japanese customers and case studies |
| Extra 3D data | The city publishes an LoD2 building model; licence and download not confirmed | Not checked | Not checked | Not checked | Japan's PLATEAU models may cover it, not checked |

## Recommendation (desk, superseded by the live recommendation above)

1. **Hamburg**, if the hypothesis holds. Both lock hazards are floods with fine-grained zones, so the before and after can be shown per street and per building, which is exactly how PangeAI's own Hamburg study works. Wind carries the energy story. Costs: the city is large (many exports, long calls) and flat, so the fly-through needs the harbour and the water to carry the picture
2. **San Francisco** as the safe alternative. Compact, strong in 3D, known to every judge, coastal flood passes the lock on the city's own figure. Costs: probably the most common pick, and its main hazard, the quake, may be one city-wide zone that no design can leave
3. **Lisbon** if the team wants hills and sun and a less common city. Same structure as San Francisco: one city-wide quake zone plus a coastal strip

Wellington and Kōchi stay as reserves: Wellington for a small, dramatic, wind-rich city; Kōchi if a Japanese city is wanted for the jury.

## What the live numbers have to confirm

Per candidate, with `call_id` in the log (#i7):

- `find_place`: does the boundary resolve at city level, and what is its area
- `check_city`: residents 2025, which hazards pass the lock, residents and buildings in each zone, green cover and carbon today
- `list_layers`: the zone rule of every hazard, to test the hypothesis above
- `export_features` on a small test area: how many buildings carry a height, and how many calls the whole city needs
- For Hamburg: that the Elbe appears in `flood_river` and that the coastal layer floods the marsh districts

Questions for the organisers, to be asked by a human: whether defences in place count towards Hazard-proof or only location, and whether a borough of a larger city (for example Hamburg-Mitte) may be the "city".

## Sources

- [Lisbon: population and area](https://Www.Wikipedia.org/wiki/Lisbon), [ThinkHazard Lisboa](https://thinkhazard.org/en/report/24830-portugal-lisboa-lisboa)
- [Hamburg 1962 storm flood figures, Land Schleswig-Holstein](https://www.schleswig-holstein.de/DE/landesregierung/themen/kueste-wasser-meer/wasserstarkSH/sturmflut)
- [Hamburg 3D city model, LGV](https://www.hamburg.de/politik-und-verwaltung/behoerden/behoerde-fuer-stadtentwicklung-und-wohnen/aemter-und-landesbetrieb/landesbetrieb-geoinformation-und-vermessung/produkte-und-dienstleistungen/geodaten-des-lgv/3d-stadtmodell-244116)
- [San Francisco Sea Level Rise Vulnerability and Consequences Assessment](https://default.sfplanning.org/plans-and-programs/planning-for-the-city/sea-level-rise/SLRVCA_Report_Full_Report.pdf), [San Francisco hazards and climate resilience chapter](https://www.onesanfrancisco.org/sites/default/files/2021-10/Ch5_%20HCR_200326.pdf)
- [Wellington: WREMO](https://www.wremo.nz/your-area), [Te Ara](https://teara.govt.nz/mi/node/17028), [Wikipedia](https://www.wikipedia.org/wiki/Welington)

The figures were read from search summaries of these pages, not from the pages themselves.
