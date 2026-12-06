# Worldwide city screening (#i2)

> Written before the Seattle decision of 5 December: current Seattle numbers are in [docs/research/seattle-design.md](seattle-design.md) and [README.md](../../README.md)

Written 5 December, about 18:30 PT, by session `momentum-resilient-city-bd`. Felix asked why the choice was limited to the four downloaded cities. This doc widens the field: 40 more cities tried worldwide, 35 with a complete `check_city` answer, 9 of them measured for safe ground with `tools/citybench.py`.

**This is research, not a decision.** The city choice stays with Felix.

## How to read the numbers ([EVID-1])

- **Toolkit**: `check_city` answers, data version 2026-12-02b, rounded to whole residents here. Exact values and receipts are in `data/calls/` (call ids in the tables).
- **Own count**: union of zones, clear ground and density needed come from `tools/citybench.py` on 100 m grids (`data/citybench/table.md`, now 20 cities). Our grid count matches `check_city` for all nine new cities, hazard by hazard.
- **Desk**: story lines and tide-gauge remarks are from general knowledge, not checked against a source today. They are marked "desk".
- **Estimate**: the switch cost in hours is a judgement, not a measurement.

Ranking frame, from peers and organisers:

- Wildfire counts as a zone people must leave. The organisers said at 17:55 that the zone is fixed in the re-run and firebreaks do not change the count (`docs/challenge-brief.md`).
- PangeAI's agent "Geoffrey" said Hazard-proof points are split evenly over the counted hazards and a hazard whose count does not fall earns nothing (`docs/research/geoffrey-interview.md`). This is not the judges' confirmed procedure. If it holds, a city-wide heat hazard is a lost share, and a city scores well only when every counted hazard can fall, which needs ground clear of all zones.

## Ranked: the nine measured cities, with the current two for comparison

"Needed density" is all residents on the built-up and open ground that is clear of all five zones (river flood, coastal flood, liquefaction, landslide, wildfire). "Densest 1%" is what the city's densest cells hold today, as a sanity bar.

| Rank | City | Residents | Counted hazards | In the union of five zones | Clear ha (built-up + open) | Needed residents/ha | Today per built-up ha / densest 1% | Heat counted | Heights in a 1 km sample | Storm-tide station |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Seattle | 709,946 | 4 | 30% | 12,009 (6,005) | 118 | 65 / 233 | no | 72.5% | 6.3 km |
| 2 | Valencia | 860,025 | 4 | 13% | 5,407 (4,894) | 176 | 183 / 467 | yes, city-wide | 0.1% | 1.8 km |
| 3 | Maputo | 1,192,471 | 5 | 31% | 10,062 (7,826) | 152 | 106 / 358 | yes, city-wide | 0.1% | 2.7 km |
| 4 | Kumamoto | 680,153 | 5 | 92% | 1,685 (1,314) | 518 | 48 / 108 | no | 1.6% | 20.7 km |
| 5 | Antakya (district) | 525,930 | 5 | 77% | 6,031 (5,268) | 100 | 119 / 326 | yes, city-wide | 0.0% | inland in effect, coast 0 |
| 6 | Vancouver | 732,697 | 3 | 48% | 4,508 (3,019) | 243 | 116 / 445 | no | 43.3% | 10.6 km |
| 7 | Nagoya | 2,367,833 | 5 | 78% | 6,778 (5,836) | 406 | 88 / 185 | yes, 92% of residents | 52.7% | 3.1 km |
| 8 | Málaga | 608,183 | 5 | 80% | 914 (857) | 709 | 102 / 297 | yes, city-wide | 0.2% | 0.9 km |
| 9 | Wakayama | 298,181 | 5 | 98 to 99% | 1 (0) | not possible | 38 / 94 | no | 11.8% | 17.2 km |
| ref | San Francisco | 832,183 | see `city-safe-ground.md` | 52% | 3,777 (3,447) | 241 | 94 / 439 | no | 96% | see there |
| ref | Kōchi | 293,207 | see `city-safe-ground.md` | 99% | 16 (15) | 20,468 | 48 / 95 | no | low | see there |

Residents per zone (toolkit; "fails" means under the lock's 10,000 or 5%):

| City | River flood | Coastal flood | Liquefaction | Landslide | Wildfire | Heat | `check_city` |
|---|---|---|---|---|---|---|---|
| Seattle | 11,079 | 2,872 (fails) | 81,020 | 149,575 | 15,836 | 0 | 91365d9e4bb2bf67 |
| Valencia | 83,230 | 13,808 | 0 | 0 | 33,610 | 860,025 | 9924905561477caa |
| Maputo | 84,532 | 41,399 | 0 | 24,977 | 318,184 | 1,192,471 | 30dc1dda4d5321e1 |
| Kumamoto | 78,056 | 41,330 | 499,000 | 99,482 | 168,428 | 0 | e73eabdc48a73968 |
| Antakya | 40,633 | 0 | 126,013 | 115,599 | 281,112 | 525,930 | da45b5e6a5d998af |
| Vancouver | 11,663 | 3,517 (fails) | 212,005 | 1,639 (fails) | 151,296 | 0 | 30ded74426047f59 |
| Nagoya | 942,893 | 621,788 | 1,791,016 | 5,648 (fails) | 34,802 | 2,175,165 | 7613c1da46aa390d |
| Málaga | 86,100 | 1,132 (fails) | 41,206 | 182,151 | 392,523 | 608,183 | 5554a35cedf62228 |
| Wakayama | 221,816 | 21,091 | 219,420 | 62,671 | 135,401 | 0 | b394a8c90d731b9c |

Side view only, wildfire left out (four zones): needed density drops to Kumamoto 216, Nagoya 368, Valencia 165, Málaga 132, Wakayama 414, Seattle 113, Maputo 73, Antakya 60, Vancouver 177 residents/ha. Per the organisers' answer this is not how the re-run counts.

## Top 3, with reasons

**1. Seattle.** The only new city where every counted hazard can fall and the target density is ordinary: 118 residents/ha on clear ground, half of what its densest cells hold today. No heat hazard, so no lost share under the Geoffrey reading. Building heights in 72.5% of the sample (San Francisco 96%). It beats San Francisco on the same terms: three times the clear ground, half the needed density. Weak point: the flood is small (river 11,079 passes the lock narrowly, coast fails), so the story is earthquake, liquefaction and landslide, not water. Story (desk): the Cascadia fault, the port and industrial flats on fill, slide-prone hillsides.

**2. Valencia.** The strongest flood story of all candidates (desk: the October 2024 flood disaster south of the city). Only 13% of residents sit in any of the five zones and 81% already live on clear cells, so the plan moves about 110,000 people and the needed density (176/ha) equals today's (183/ha). Weak points: heat is counted and city-wide, which is one of four shares that cannot fall under the Geoffrey reading; no quake at all; building heights in 0.1% of the sample (floor counts in 38%).

**3. Maputo.** Both floods count (river 84,532, coast 41,399), there is the most clear ground of any flood city (10,062 ha) and the needed density is moderate (152/ha against 358 in the densest cells). A city in the global south is a different story from every other team's likely pick (desk: cyclone and river floods, low-lying informal districts). Weak points: heat city-wide, one of five shares lost; building heights 0.1%; desk data outside the toolkit will be thin.

Why not the others:

- **Kumamoto** has the best hazard mix (both floods, liquefaction, landslide, wildfire, no heat, five counted) but housing everyone clear of all five needs 518/ha on 1,314 ha, five times its densest cells today. It works only if partial reduction scores.
- **Antakya** has the strongest rebuild story (desk: 2023 earthquake) and room at 100/ha, but heat is city-wide, no building has a height, the coast does not count and the boundary is a 659 km² district.
- **Vancouver** is San Francisco again: 243/ha, three counted hazards, no flood.
- **Nagoya** has by far the biggest floods (943,000 river, 622,000 coast) but 2.4 million people, 406/ha needed, and heat for 92%.
- **Málaga** and **Wakayama** have no room; Wakayama is Kōchi again.

## Switch cost from San Francisco or Kōchi (estimate)

The 100 m grids for all nine cities are already in `data/toolkit/` and registered in `tools/citybench.py`. A switch still needs the district and building exports for the whole city, the exposure run and the solver re-run, plus new story material.

| To | Estimate | Why |
|---|---|---|
| Seattle | 2 to 3 hours | Same toolchain as San Francisco, heights present, US data sources carry over |
| Valencia, Maputo | 3 to 5 hours | No building heights: floors or a default must stand in; new desk sources for the story |
| Kumamoto | 4 to 6 hours | Heights only through PLATEAU outside the toolkit (desk, see `city-candidates-wide.md`); the density problem needs a design answer |

Not measured: whole-city building exports queue behind other users (a 1 km sample took up to four calls about a minute apart tonight).

## All screened cities

Residents in zone from `check_city`. "Counted" is the toolkit's hazard count for the lock (quake and liquefaction count once). All 35 pass the lock. `soil_carbon_t` is null everywhere.

| City (boundary) | Residents | River | Coast | Liquefaction | Landslide | Wildfire | Heat | Counted | Note | `check_city` |
|---|---|---|---|---|---|---|---|---|---|---|
| Kumamoto | 680,153 | 78,056 | 41,330 | 499,000 | 99,482 | 168,428 | 0 | 5 | measured | e73eabdc48a73968 |
| Shizuoka | 282,747 | 27,831 | 3,553 | 210,290 | 91,057 | 203,392 | 0 | 4 | residents far below the desk figure of about 690,000 for a 1,863 km² boundary; not explained, treat as unverified | 3bdb65eb20163c23 |
| Nagoya | 2,367,833 | 942,893 | 621,788 | 1,791,016 | 5,648 | 34,802 | 2,175,165 | 5 | measured | 7613c1da46aa390d |
| Wakayama | 298,181 | 221,816 | 21,091 | 219,420 | 62,671 | 135,401 | 0 | 5 | measured | b394a8c90d731b9c |
| Seattle | 709,946 | 11,079 | 2,872 | 81,020 | 149,575 | 15,836 | 0 | 4 | measured | 91365d9e4bb2bf67 |
| San Diego | 1,486,809 | 14,459 | 7,487 | 0 | 405,439 | 464,445 | 0 | 4 | wildfire and landslide city, floods small | 4ee550699c86ae37 |
| Houston | 2,682,235 | 487,801 | 255 | 0 | 0 | 484,898 | all | 3 | coast 99.99% not modelled (station 30.0 km); heat city-wide | cd0c816a14df662c |
| Sacramento | 574,813 | 433,553 | not modelled | 154,923 | 0 | 1,923 | all | 3 | 75% in the river zone; heat city-wide | 1954376c367432ce |
| Oakland | 402,407 | 495 | 568 | 29,752 | 72,982 | 118,325 | 0 | 3 | no flood | 361de7508840e721 |
| Acapulco (municipality) | 877,626 | 10,369 | 2,343 | 129,068 | 491,624 | 821,029 | 868,050 | 5 | 94% in the wildfire zone, heat nearly city-wide | a66e04e8fcc80835 |
| Mexicali (municipality) | 1,002,628 | 177,932 | about 0 | 475,390 | 422 | 2,773 | 1,002,623 | 3 | 9,971 km², coast 99% not modelled | b3eee14647b1ef52 |
| Guayaquil | 3,087,490 | 1,137,552 | 98,745 | 1,709,419 | 632,096 | 1,169,295 | all | 6 | coast 40% not modelled; heat city-wide; 3.1 million | 92bff8042b82cde2 |
| Viña del Mar | 288,291 | 298 | 304 | 0 | 113,966 | 179,062 | 0 | 3 | no flood | c443868640a6fb97 |
| San Juan | 302,455 | 0 | 1,029 | 175,779 | 19,462 | 44,053 | 0 | 3 | no flood in the toolkit | 7256c9662f25dd5f |
| Valencia | 860,025 | 83,230 | 13,808 | 0 | 0 | 33,610 | all | 4 | measured | 9924905561477caa |
| Málaga | 608,183 | 86,100 | 1,132 | 41,206 | 182,151 | 392,523 | all | 5 | measured | 5554a35cedf62228 |
| Seville | 720,761 | 39,346 | not modelled | 0 | 0 | 4,791 | all | 2 | minimum for the lock, one of the two is city-wide heat | cd8735ca71319957 |
| Naples | 922,644 | 235 | 747 | 40,204 | 372,167 | 100,748 | all | 4 | no flood; heat city-wide | cfacea31d68c9d8d |
| Catania | 288,741 | 4,759 | 429 | 3,633 | 20,249 | 87,063 | 0 | 3 | small counts | 62da7d2d4f7890c3 |
| Thessaloniki (municipality) | 323,480 | 9,076 | 6,616 | 0 | 21,569 | 189,937 | all | 4 | 21 km² only; floods fail | b0d9058f187eac45 |
| Athens (municipality) | 634,334 | 0 | 0 | 0 | 72,009 | 37,967 | all | 4 | 38 km² only; no flood | 2f7b6fa49bf9077f |
| Antakya (district) | 525,930 | 40,633 | 0 | 126,013 | 115,599 | 281,112 | all | 5 | measured | da45b5e6a5d998af |
| Adana (Seyhan district) | 429,339 | 3,416 | 0 | 253,084 | 0 | 2,168 | all | 2 | minimum for the lock | e432cb5219eac0ca |
| Bergen | 308,170 | 500 | 11,640 | 0 | 217,381 | 295,950 | 0 | 3 | 96% in the wildfire zone | a7576a3cf5a11c33 |
| Funchal | 125,437 | 0 | 58 | 0 | 81,166 | 122,800 | 0 | 2 | 98% in the wildfire zone | 71e4df0beeda6c8f |
| Muscat (governorate) | 1,812,556 | 148,568 | 7,609 | 0 | 422,158 | 1,190 | 1,812,552 | 3 | 4,048 km²; heat city-wide | 0004e45476d6f840 |
| Maputo | 1,192,471 | 84,532 | 41,399 | 0 | 24,977 | 318,184 | all | 5 | measured | 30dc1dda4d5321e1 |
| Davao City | 2,177,648 | 284,808 | 79,081 | 957,820 | 377,914 | 1,479,843 | 1,760,325 | 6 | 2,487 km²; heat zone covers 60% of the area, not city-wide | e756056d20de2893 |
| Cebu City | 1,139,251 | 0 | 34,600 | 513,044 | 288,407 | 643,866 | 0 | 4 | liquefaction not modelled for 14% | a591a4ab8cc927be |
| Taipei | 2,451,644 | 1,332,917 | 12,105 | 2,111,565 | 849,580 | 1,802,578 | 0 | 5 | largest river flood without heat; room not measured, likely little | a0a17b23399fb4a4 |
| Kathmandu | 1,672,462 | 186,392 | inland | 917,213 | 134,643 | 192,819 | 0 | 4 | 50 km², very dense | ca02046b72ce9c40 |
| Christchurch (urban area) | 378,638 | 4,175 | 5,174 | 309,109 | 27,265 | 184,427 | 0 | 3 | floods fail; boundary not the council area | 19b9c4517f704fcd |
| Newcastle NSW | 173,347 | 12,420 | 2,985 | 0 | 6,078 | 108,111 | 0 | 2 | minimum for the lock | 597ca10242407b22 |
| Cairns (council area) | 179,419 | 39,246 | 1,048 | 0 | 46,650 | 164,612 | 0 | 3 | 3,366 km² | 41e8ea682f6c435e |
| Almaty | 2,344,178 | 379 | inland | 1,994 | 113,712 | 535,234 | 1,316,503 | 4 | heat zone covers 37% of the area, not city-wide | 70d7a8d0bdf5fc48 |
| Vancouver | 732,697 | 11,663 | 3,517 | 212,005 | 1,639 | 151,296 | 0 | 3 | measured | 30ded74426047f59 |

Not resolved by `find_place` under the size limit, so not checked: Da Nang (only a 15,974 km² match), Chittagong (only the division), Wellington City (no polygon), Ahmedabad (only the 7,099 km² district).

## What the screening shows

- **Heat counts in 18 of the 35 cities**, and in 16 of them it covers all or nearly all residents. Davao and Almaty are the two where the heat zone covers only part of the area. Hypothesis, not verified: there a plan could lower the heat count by moving people. What would falsify it: `check_city` listing heat as "not reducible" regardless of the zone share.
- **Big flood and room rarely come together.** Cities with a flood count over 20% of residents (Nagoya, Wakayama, Sacramento, Taipei, Guayaquil, Kōchi) have little or no clear ground, or city-wide heat. Valencia and Maputo are the exceptions with a mid-size flood and room.
- **Building heights outside North America and Japan's big cities are close to zero** in Overture: Valencia 0.1%, Málaga 0.2%, Maputo 0.1%, Antakya 0.0%, Kumamoto 1.6%, Wakayama 11.8%, against Nagoya 52.7%, Vancouver 43.3%, Seattle 72.5%.
- **Tide gauges** were not checked in this pass. The table gives the distance to the toolkit's storm-tide station, which decides whether the coast is modelled (limit 25 km). Desk: Seattle has a long-running NOAA gauge; the others need a look.

## Not done

- Protected areas were not exported for the nine new cities, so "clear ha" may be slightly high for them.
- `tools/exposure.py` was not run on any new city.
- No second safe-ground pass on Taipei, Cebu, San Diego or Davao.

## Toolkit calls used

By this session and its two helpers, all logged in `data/calls/` by `tools/log_session_calls.py`: 45 `find_place` answers (20 more calls ended without a result), 36 `check_city` answers (18 "call again" repeats), 18 `export_grid` at 100 m, 9 `export_features` building samples of 1 km radius (14 repeats while cells were read). No rate-limit message and no `ok: false`.

Grid receipts (hazard grid, slope and land-cover grid): Kumamoto c06050b8bc5b98b2, d28d8ae27897440d · Nagoya dd51772ed2052d78, 776d70d9e93e6916 · Valencia dba444a548790489, 0f4d2f9f350bf0e1 · Málaga c81cb427c7124bd8, e14dced7093f1738 · Wakayama e3b0b5bc6ee63e18, d5d8c0ce0d671a77 · Seattle 8057e9fd01d762ba, 708d7abb87db6deb · Maputo a0ec15e4dbd2444e, 1a615c60833182a1 · Antakya 8b907bac37efae1b, bf91bb681e2e301c · Vancouver bab4757b87c6fca9, 7eadb7d95f65c48e

Building samples: Kumamoto 2a5450d9a4f88411 (53 of 3,292 with height) · Nagoya 939cd8920c0773ab (2,518 of 4,775) · Valencia 3d2d4bf02d6f30da (6 of 4,799) · Málaga 57c3d211840737a6 (7 of 4,142) · Wakayama 67603b16a85324c1 (798 of 6,791) · Seattle 8b6fedfbc4a2b492 (832 of 1,147) · Maputo d494530258eae0e8 (3 of 4,516) · Antakya cd5422a1be1a54bd (1 of 6,291) · Vancouver 97511d2bc5781ffe (578 of 1,334)
