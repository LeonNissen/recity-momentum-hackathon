# PangeAI toolkit: what we can do with it, tried live

> Written before the Seattle decision of 5 December: current Seattle numbers are in [docs/research/seattle-design.md](seattle-design.md) and [README.md](../../README.md)

5 December 2026, data version `2026-12-02b`, Felix's account (Free plan). Felix: "was können wir durch das mcp machen … mach mal eine session, die einfach bisschen rumprobiert", and later "die frage welche stadt wir nehmen ist welche daten wir von denen haben". So this page has two parts: what each tool really returns, and a **coverage matrix per city**. The city is not decided; the matrix is input.

Every number here comes from a logged call (`data/calls/`, `uv run python tools/calllog.py check`) or is marked as counted by us. 140 finished calls were logged in this run, plus the unfinished "call again" rounds, in about two hours with no quota message. Reference for tools, arguments and layers: [pangeai-mcp.md](pangeai-mcp.md).

## The short version

**What the toolkit does well**

1. **Scores today's city in one call.** `check_city` on a boundary ref returns residents and built m² in each hazard zone, the lock checks, green land and carbon. 15 cities scored so far, by this and an earlier session
2. **Gives the zone maps as a grid we can compute on.** `export_grid` at 100 m: the population band times a hazard's `in_zone` band, summed, is `check_city`'s number exactly (Kōchi: 293,207 residents and 190,122 in the river flood zone, both reproduced). So safe ground, capacity and any redesign can be worked out offline
3. **Reads any site we draw.** `read_sites` on our own polygons, points and lines returns layer statistics, the share of the site inside each zone (`zone_share`) and the distance to the nearest substation, railway or waterway. This is the tool that places a shelter, a route or a solar field "by the numbers"
4. **Hands over the geometry for a twin.** `export_features` returns buildings (with `height_m`, `num_floors`), roads, railways, power and water features as GeoJSON; `export_grid` returns elevation
5. **Finds a clear satellite image.** `find_scenes` returns a public Sentinel-2 true-colour file for the bonus model, no expiry

**What it does not do**

1. **It does not score a redesign.** The residents we place on a shape are echoed back and never counted (test below). The before and after count is ours to compute and to log as our own number
2. **No defences.** Coastal and river zones ignore dikes and walls; only where people and buildings sit changes a count
3. **Building heights outside the US are nearly absent**, and the fallback grid `building_height_100m` never finished in 90 or more attempts across 9 cities
4. **Coastal flood is missing wherever the nearest storm-tide station is more than 25 km away** (Hamburg, half of Rotterdam, most of New Orleans, part of Lisbon)
5. **Four layers are not live:** `night_lights`, `travel_time`, `soil_carbon`, `street_heat` (and `air_quality` per `list_layers`). Soil carbon is one of the three things the brief names for Sustainable
6. **PangeAI's agent answers in general terms, not with our numbers.** Reached through `start_analysis` once the sign-in had the "read write" permission; it gave a judging method and a repository checklist, and did not run `check_city` (below)

## The redesign loop: does the score move?

**No, not through the toolkit.** Test in Kōchi, receipts `53e2ac0e5a592807` (`save_shapes`), `c74f7e7edf95db72` (`read_sites`), `07b5206e563dce81` (`check_city`):

| Step | What we sent | What came back |
|---|---|---|
| `save_shapes` | Two 200 m blocks with `residents: 5000`, `built_m2: 20000` each, one in the river flood zone, one on ground outside every zone; a shelter point; a route line | Ref `921c7352296f0b1e`, 4 features |
| `read_sites` on that ref | 10 layers | Flood block: `residents: 5000` echoed, but `residents_in_zone` **506**, which is today's population on that ground. `zone_share` 1.0, flood depth 3.6 to 7.4 m. Safe block: `zone_share` 0 for both floods, liquefaction and landslide. Route: 54% of its length in the river flood zone, 97% on liquefiable ground |
| `check_city` on that ref | The toy shapes as the boundary | 752 residents: again today's population on the two blocks, not the 10,000 placed |

What this means for Hazard-proof (30 points):

- The number that moves is **ours**: residents placed on each homes polygon times that polygon's `zone_share`, summed per hazard, against `check_city`'s number for today. `zone_share` has a receipt; the product is logged with `calllog own`
- The same count can be made on the 100 m grid: write our own population grid, multiply by the exported `in_zone` band. This is the measure the server itself uses
- How the judges "re-run it with their tools" is therefore still open. Our reading (hypothesis, not confirmed): they read our shapes with `read_sites` and apply the same product. `save_shapes` says a ref is usable by "any teammate or judge", which fits. To be asked of the organisers or of Geoffrey
- The organisers settled one part: the two-hazard lock applies to today's city only ([challenge-brief.md](../challenge-brief.md)), so emptying a zone is allowed

## Coverage matrix

Rows are what the twin and the four score categories need. Nine cities: the four from [city-candidates.md](city-candidates.md), Rotterdam, and four US coastal cities (the master session's suggestion: heights are dense in the US). Method: [tools/playground/coverage-protocol.md](../../tools/playground/coverage-protocol.md); raw results with a `call_id` per cell: `data/coverage/<city>.json`; the table is printed by `tools/playground/coverage_matrix.py`. Percentages of residents are our division of two receipt numbers.

| | Kōchi | San Francisco | Lisbon | Hamburg | Rotterdam | Miami | New Orleans | Charleston | Norfolk |
|---|---|---|---|---|---|---|---|---|---|
| **Hazard-proof (30)** | | | | | | | | | |
| Residents 2025 | 293,207 | 832,183 | 584,017 | 1,804,556 | 407,167 | 458,585 | 368,943 | 145,402 | 251,383 |
| In river flood zone (90 m grid) | 190,122 (65%) | 43 (0%) | 7,144 (1%) | 289,234 (16%) | 198,484 (49%) | 2,799 (1%) | 364,152 (99%) | 9,039 (6%) | 18,197 (7%) |
| In coastal flood zone (30 m grid) | 35,446 (12%) | 2,292 (0%) | 249 (0%) | 141 (0%) | 153,037 (38%) | 42,273 (9%) | 18,024 (5%) | 45,510 (31%) | 67,232 (27%) |
| Coastal flood: not modelled | 7% of the area | all modelled | 40% of the area | 76% of the area | 42% of the area | all modelled | 31% of the area | all modelled | all modelled |
| In liquefaction zone (1 km) | 190,798 (65%) | 92,675 (11%) | 8,851 (2%) | 0 (0%) | 0 (0%) | 0 (0%) | 0 (0%) | 119,920 (82%) | 0 (0%) |
| Liquefaction: not modelled | 46% of the area | 80% of the area | 3% of the area | 24% of the area | all modelled | 36% of the area | 44% of the area | 8% of the area | 11% of the area |
| In landslide zone (1 km) | 127,374 (43%) | 318,480 (38%) | 173,895 (30%) | 1,377 (0%) | 0 (0%) | 0 (0%) | 1,816 (0%) | 0 (0%) | 0 (0%) |
| In wildfire zone (10 m) | 228,003 (78%) | 86,158 (10%) | 238,237 (41%) | 1,133,230 (63%) | 128,349 (32%) | 114 (0%) | 105,298 (29%) | 126,014 (87%) | 13,686 (5%) |
| Quake shaking, mean g | 0.750 | 0.409 | 0.156 | 0.000 | 0.021 | 0.000 | 0.018 | 0.286 | 0.016 |
| Days above 35 °C, mean (zone from 30) | 7 | 0 | 1 | 3 | 0 | 56 | 70 | 61 | 40 |
| **3D twin and Flair (40)** | | | | | | | | | |
| Buildings in the city | 120,451 | refused, over 150,000 (at least 158,419) | 59,135 | refused, over 150,000 (at least 150,961) | refused, over 150,000 (at least 155,575) | 72,976 | refused, over 150,000 (at least 152,575) | 50,262 | 83,668 |
| With a height, 2 km around the centre | 6 of 28,935 (0%) | 13,891 of 14,552 (95%) | 573 of 19,446 (3%) | 960 of 5,713 (17%) | 1,062 of 22,060 (5%) | 2,747 of 3,210 (86%) | 6,307 of 8,887 (71%) | 4,810 of 5,895 (82%) | 3,306 of 4,333 (76%) |
| With a floor count, same sample | 0% | 7% | 25% | 52% | 8% | 7% | 10% | 92% | 4% |
| `building_height_100m` grid | did not finish | did not finish | did not finish | did not finish | did not finish | did not finish | did not finish | did not finish | did not finish |
| Roads | 37,885 | 53,920 | 43,315 | refused, over 150,000 (at least 157,712) | 42,531 | 44,899 | 45,349 | 28,296 | 32,093 |
| Railways | 91 | 457 | 598 | 3,443 | 1,547 | 113 | 640 | 87 | 562 |
| Waterways | 348 | 4 | 1 | 445 | 221 | 56 | 195 | 62 | 49 |
| Elevation, mean m | 128 | 11 | 76 | 13 | 1 | 3 | 0 | 6 | 4 |
| Clearest Sentinel-2 scene since 2025 | 2025-03-23 | 2025-03-24 | 2026-09-13 | 2025-03-21 | 2026-11-05 | 2025-01-04 | 2026-10-11 | 2026-10-14 | 2025-01-29 |
| **Smart (15)** | | | | | | | | | |
| Substations | 12 | 86 | 70 | 391 | 135 | 23 | 31 | 24 | 24 |
| Power lines | 75 | 389 | 192 | 615 | 72 | 97 | 131 | 1,181 | 46 |
| Power plants (WRI, sparse) | 1 | 7 | 0 | 7 | 0 | 1 | 1 | 1 | 1 |
| Cooling degree days 2041 to 2060 | 1,527 | 628 | 1,045 | 383 | 329 | 3,616 | 2,583 | 2,253 | 1,772 |
| **Sustainable (15)** | | | | | | | | | |
| Solar yield, kWh per kWp a day | 3.89 | 4.44 | 4.41 | 2.83 | 2.90 | 4.51 | 4.31 | 4.34 | 4.19 |
| Wind speed at 100 m, m/s | 4.5 | 7.1 | 6.5 | 7.6 | 7.2 | 5.6 | 6.4 | 5.9 | 6.8 |
| Tree cover, share of the area | 37% | 3% | 23% | 34% | 25% | 13% | 9% | 44% | 32% |
| Built-up, share of the area | 10% | 15% | 61% | 18% | 46% | 48% | 12% | 10% | 35% |
| Biomass carbon, t | 1,248,872 | 147,155 | 53,461 | 1,962,377 | 155,414 | 44,254 | 451,885 | 1,112,796 | 291,954 |
| Protected areas | 0 | 16 | 17 | 64 | 0 | 1 | 3 | 3 | 1 |

How to read it:

- **Zone counts** come from `read_sites` on the whole boundary and equal `check_city`'s. "Not modelled" is the share of the boundary's area without data for that hazard (for the share of residents see `check_city`: Hamburg's coast is unmodelled for 99.99% of residents)
- **Liquefaction counts 0** in Rotterdam, Miami, New Orleans, Norfolk and Hamburg although the ground class is high: the zone also needs 0.1 g of shaking
- **Heat is a zone only in the four southern US cities**, and there it is city-wide: it counts for the lock but no design can lower it
- **Building heights** are counted by us in a downloaded sample of 2 km around the centre (property `height_m` above 0)
- **Refused** means over 150,000 features in one call; the server then offers 3 or 4 smaller areas, which export fine one by one
- Every raster layer that is live returned values in every city. The differences between cities are in the hazards, the coast model and the building heights, not in sun, wind, land cover or infrastructure

### What stands out, city by city

No ranking: the choice weighs Hazard-proof against the fly-through and is the team's (#i2).

| City | For it, in the data | Against it, in the data |
|---|---|---|
| Kōchi | Four hazards with large counts, two of them fine-grained floods | 6 of 28,935 sampled buildings have a height. Only 412 hectares lie outside all four zones (below) |
| San Francisco | 95% of sampled buildings with a height; best sun and wind pair | Both floods are near zero (43 and 2,292 residents); the counted hazards are 1 km classes, and liquefaction has no data for 80% of the area |
| Lisbon | Landslide and wildfire counts | 3% heights, coast unmodelled for 40% of the area, floods near zero |
| Hamburg | River flood 289,234 | Storm tide not in the data, 17% heights, city too big for one export |
| Rotterdam | Both floods large: 49% and 38% of residents, on fine grids | 5% heights, coast unmodelled for 42% of the area, weak sun |
| Miami | 86% heights; coast fully modelled | One reducible hazard only (coastal flood, 9%) |
| New Orleans | 71% heights | 99% of residents in the river flood zone: no safe ground to move to |
| Charleston | 82% heights, 92% floor counts; both floods count (6% and 31%) and are fully modelled; safe ground exists | Smallest city (145,402); liquefaction and wildfire cover over 80% of residents |
| Norfolk | 76% heights; both floods count (7% and 27%), fully modelled; strongest wind of the US four | Only floods and a small wildfire count; little else to show |

**Finding:** two cities outside the first five have both things the first five lack together, fine-grained flood zones that hold a real share of residents and building heights for most buildings: **Charleston and Norfolk**. Whether that beats Kōchi's larger counts or San Francisco's recognisability is not a data question.

### US scout: eight more cities, `check_city` only

Raw: `data/coverage/us_scout.json`. Hazards that reach the threshold, with residents in the zone.

| City | Residents | Reach the threshold | Missing |
|---|---|---|---|
| Sacramento | 574,813 | River flood 433,553 (75%), liquefaction 154,923 | Coast not modelled (station 63.5 km away) |
| Charleston | 145,402 | River flood 9,039, coastal flood 45,510, liquefaction 119,920, wildfire 126,014 | |
| Norfolk | 251,383 | River flood 18,197, coastal flood 67,232, wildfire 13,686 | |
| Tampa | 412,514 | River flood 13,181, coastal flood 23,164, wildfire 94,514 | Coast unmodelled for 70% of residents |
| Houston | 2,682,235 | River flood 487,801, wildfire 484,898 | Coast 99.99% unmodelled |
| Honolulu | 438,882 | Coastal flood 59,521, liquefaction 61,116, landslide 165,304, wildfire 333,306 | River flood 0 |
| Portland | 694,210 | River flood 56,699, liquefaction 108,670, landslide 77,828, wildfire 262,656 | Coast not modelled (105.5 km) |
| Seattle | 709,946 | River flood 11,079, liquefaction 81,020, landslide 149,575, wildfire 15,836 | Coast 2,872, under the threshold |

Honolulu and Portland each reach four hazards; their building heights were not sampled.

## Safe ground: a check every candidate needs

"Everyone stays" means the residents moved out of a zone need room inside the boundary. From the Kōchi 100 m grid (receipt `4bdada90429129d2`, file `data/toolkit/kochi-grid-4bdada90/`, counted by `tools/playground/safe_ground.py`, logged as own numbers):

| Ground in Kōchi | Hectares | Residents there today |
|---|---|---|
| With a population value (land) | 43,833 | 293,207 |
| Outside both flood zones | 27,502 | 75,170 |
| Outside river flood, coastal flood, liquefaction and landslide zones | 412 | 10,377 |

So Kōchi cannot leave all four zones: 293,207 residents on 412 hectares would be about 710 per hectare. A Kōchi design has to choose which hazards it moves people out of and which it answers in place, and the flood-free ground is mostly hillside in the landslide class. The same count for another city is one `export_grid` call and one script run. Picture of all 17 bands: `data/toolkit/kochi-grid-4bdada90/grid_100m_3ff294c2.png`.

## Tool by tool: a real answer each

| Tool | Tried | Result |
|---|---|---|
| `find_place` | 11 places in this run | Ref, area, admin level, outline. US cities resolve at level 8, Rotterdam at 10. The boundary can be mostly water (San Francisco: 601 km², 80% water) |
| `check_city` | 11 cities and one toy shape set in this run | Answers in seconds. `official_ref` adds `official_cover`, the share of an official boundary our own boundary covers (toy: 0.0026) |
| `export_grid` | Kōchi, 6 layers at 100 m | One GeoTIFF, EPSG:4326, float32, 17 bands named in the band descriptions: class layers become one band per class, hazards add `in_zone`. 354 KB. Opens in `rasterio` |
| `read_sites` | Toy sites; 9 whole boundaries | Polygons: min, mean, max, p90 or class shares, plus an `exposure` block per hazard. Points: one value. Lines: statistics and the share of the length in each zone. `distance_to:<kind>` in km |
| `save_shapes` | 4 features | A ref in under a second. The ref works as a boundary, as sites and as an export area |
| `export_features` | 8 kinds over 9 boundaries, 9 building samples | Count in the answer, file by link. Properties on buildings: `height_m`, `height_source`, `num_floors`, `id`. Big areas answer "pending" first |
| `find_scenes` | 9 cities | Date and a public `TCI.tif` link on AWS for the whole 110 km scene |
| `list_layers` | Earlier, by another session | 40 layers, 35 live |

## The 12 product tools

They belong to PangeAI's product, not to the challenge. None returns a `call_id`, so nothing from them can back a number.

| Tool | Tried | What it adds |
|---|---|---|
| `health`, `get_organization` | Yes | Sign-in check; the organization is "Felix Schäfer's Organization" |
| `list_projects`, `search_chats` | Yes | Both empty: no projects, no chats in the account |
| `search_datasets` | "tsunami inundation depth Japan" | PangeAI's wider catalogue. Besides the global layers it holds regional sets: Hamburg's official flood maps (river and coast, 1 m, including the case that the defences fail), Hamburg and federal heavy-rain depth maps (1 m), Hamburg infiltration classes, landslide warning zones and a 5 m terrain model for Gifu in Japan. No tsunami layer came back |
| `select_dataset`, `get_dataset` | River flood family | The STAC record of a dataset: bands, units, extent. Metadata only; no download link came back |
| `check_viability` | A Kōchi redesign use case | A verdict ("partial") with datasets and gaps. It reported storm tide, liquefaction, landslide and buildings as gaps although the 8 hackathon tools serve all four: it judges the product catalogue, not the hackathon toolkit. Not a guide for us |
| `start_analysis`, `get_analysis`, `get_analysis_artifact`, `answer_prompts` | `start_analysis` twice | Refused: `MCP server "pangeai" needs additional permissions (scope: "read write")` |

The Hamburg sets matter for one question only: if the team wanted Hamburg, PangeAI's catalogue has the storm-tide map the hackathon layers lack, but it is reachable only through an analysis, not through the 8 tools the judges re-run.

## Geoffrey, the judge's agent

**Superseded in part by [geoffrey-interview.md](geoffrey-interview.md) (#i34):** given the brief's scoring text the agent counts hazard by hazard with residents and buildings, and treats the any-zone union below as a tie-breaker only.

Marek Miltner in the organiser chat: "we also get the github + that's what our Geo agent Geoffrey … is exceptional at assessing" ([challenge-brief.md](../challenge-brief.md)). The way to PangeAI's agent over the MCP is `start_analysis` (ask a question) and `get_analysis` (read the answer).

**Reached, one question asked.** `start_analysis` was first refused twice: `needs additional permissions (scope: "read write")`. After Felix signed in again with that permission (`/mcp`, `pangeai`, authenticate), the master session sent the question on 6 December 00:13 UTC, mode `work`. Analysis id `b9cdf637-1d74-4602-8112-730ea196684c`, chat title "Kōchi Flood Relocation & Hazard Audit", status completed, no approval asked, no files, no `call_id`. Read back with `get_analysis` by this session.

The question: as the judge of "Utopia vs the Earth", how would you measure and verify a move of 5,000 Kōchi residents out of the 1-in-500-year river flood zone onto a block outside every zone, per worst case, and what must the repository contain?

**What this is and is not ([EVID-1]).** It is the answer of the product's agent to a plain question. It is **not confirmed** to be the judges' Geoffrey with the judges' instructions: it used none of our numbers, did not call `check_city`, and listed hazards the toolkit does not have (tsunami, lahar, volcanic). Treat it as PangeAI's house view of a sound exposure audit, which is the best guide we have, not as the scoring rule.

What it said it would measure:

| Point | Its words, shortened | Against the written brief |
|---|---|---|
| Main metric | "net reduction in residents exposed to the worst applicable hazard scenario". A resident counts as exposed if the home is inside **any** worst-case zone; someone in two zones counts once | The brief says "hazard by hazard". The union count is new |
| Also reported | Residents in each hazard zone, percent reduction, population moved | Fits the brief |
| Population conserved | Total before equals total after; "the team should not reduce exposure by simply deleting people" | Fits the lock "Everyone stays" |
| No transfer | A move out of a flood zone into a landslide, wildfire or liquefaction zone "should not count as full improvement"; the destination must be outside the union | New, and strict |
| Same units | Baseline and redesigned population on the same blocks, parcels or grid cells | Fits a 100 m grid |
| Buildings | Not mentioned | The brief counts "people and buildings" |

What it wants in the repository: a project summary with the headline result; baseline and redesigned population data on comparable units; the hazard layers used; data sources with dates; assumptions on how population was assigned and moved; a script or notebook that reproduces the count; a results table (exposed before, exposed after, net and percent reduction); a per-hazard breakdown; the any-hazard union count; before and after maps; a change log of which areas lost and gained residents; validation notes (totals conserved, destinations outside the zones). Its seven test questions: where did people live before, where after, which zones were used, how many exposed before, how many after, was anyone moved from one hazard into another, can the result be reproduced from the files.

What follows for us (our reading):

- **Benchmark (#i10) and exposure counter (#i15):** report both counts, per hazard as the brief says and the any-hazard union as this answer says, each before and after, with the population total checked. On the 100 m grid the union is one more product: population times the largest `in_zone` share across hazards
- **Re-housing (#i16):** a destination cell must be outside every zone, not only outside the one being left. Wildfire belongs to the union on the server's list of hazards, heat does not help or hurt (city-wide)
- **City choice:** the union rule rewards cities with ground outside all zones. Kōchi has 412 such hectares; about 283,000 of its 293,207 residents sit on a cell touched by one of the four exported zones (counted by us on the grid, cells partly in a zone taken whole, wildfire not yet included). The same count for the other candidates is not done
- **Pre-judge step:** repeatable in the sense that one `start_analysis` call takes a question and answered without asking for approval (how long it ran was not measured). Not yet a benchmark: it did not read files or shapes in this run. Next test: give it a `save_shapes` ref or the repository's results table and ask for a verdict with numbers; whether it then agrees with `check_city` is open
- `answer_prompts` says plans, areas and anchors are only ever approved by the user, so a run in mode `plan` stops for Felix

### Second question, same chat (5 December, analysis `892ca370-c61a-4489-aab0-d2f0cbd98038`)

Asked by the master session after Felix: "lass uns mal mit geoffrey bisschen chatten". The agent first asked "fresh exploratory analysis or anchor on a previous methodology"; answered "fresh" through `answer_prompts`. Its own statements, not checked further:

- **Does it know the challenge?** No. It has "no independent knowledge" of the hackathon or its scoring beyond what the question said, and is "not automatically the judges' GitHub-assessment agent unless the platform gives me a submitted repository or judging workflow to inspect". So the product agent in our account is not set up as the judge; what the judges' run adds (repository, rubric) is unknown
- **Can it simulate?** No. It cannot recompute a flood with a dike, another return period or sea level. It measures exposure against fixed layers in the platform catalogue or supplied by the user
- **Does it have the toolkit?** No. `check_city`, `read_sites`, `export_grid` and the layer names are "not available to me as named tools in this chat", and it could not open the `save_shapes` ref `921c7352296f0b1e`. It reads shapes selected on the map or uploaded as GeoJSON or CSV
- **What it would accept as a valid move:** origin block inside the zone, destination outside every relevant zone, population conserved, nobody newly placed in a zone. A shelter point and a route line count as Smart evidence, not as reduced exposure

Consequence: a pre-judge test through this agent means uploading our own GeoJSON or results table to it; it does not re-run the toolkit. Whether the judges' procedure is the same stays a question for the organisers.

## Fastest path from a city name to a twin

1. `find_place` with the country → boundary ref. Seconds
2. `check_city` on the ref → today's numbers, the baseline of the whole score. Seconds
3. `export_grid` on the ref at 100 m: `population`, `built_surface`, the hazards, `elevation` (10 layers per call) → one GeoTIFF per call. Download inside 5 minutes
4. `export_features` on the ref for `buildings`, then `roads` and the rest → GeoJSON. Over 150,000 features: export the 3 or 4 child areas it names. A whole city's buildings take a few rounds of "call again"
5. Heights: `height_m` where present (most US buildings); elsewhere `num_floors` times a storey height or outside data. Do not plan on `building_height_100m`
6. Our projects: `save_shapes` → `read_sites` for `zone_share`, layer values and distances; multiply by the residents we place; log with `calllog own`
7. `find_scenes` for the image

Steps 1 to 3 took under two minutes for Kōchi.

## Surprises and gotchas

- **Two slow calls at once per account.** A third answers "you already have 2 slow calls running". Several sessions exporting together queue behind each other; this is the only limit met
- **`building_height_100m` waits on "an Earth Engine export"** and blocks every other layer in the same call. Leave it out of batches
- **`population`, `built_surface` and `biomass` put the polygon's total in the field called `mean`** (`total_units` says so); `max` and `p90` stay per hectare
- **`flood_coast` has no depth:** `read_sites` returns null statistics and only the exposure block; in a grid its band is a share, and open sea counts as in the zone
- **Unfinished answers have `call_id: null`** and a `pending` list; the same arguments resume them
- **`flood_river` can exceed 10 m** (Kōchi up to 12.6 m, New Orleans 10.6 m); the server lists such cells as `suspect`
- **Power plants come from a sparse world database:** 0 in Rotterdam and Lisbon does not mean none
- **Download links** carry an `Expires` stamp about 5 minutes ahead; a logged call without its file cannot be re-fetched, only re-run
- **The answers are long** (a `check_city` reply is mostly a licence list). The helper agents retyped them into the log without the `sources` list; payload and `call_id` are complete. The `PostToolUse` hook proposed in [tools/README.md](../../tools/README.md) would log them whole
