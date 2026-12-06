# City pick: 18 cities compared, Seattle chosen (#i2)

What the team looked at on 5 December before deciding for Seattle ([decisions.md](../decisions.md)). Inputs: the benchmark of 11 cities ([city-safe-ground.md](city-safe-ground.md)), the worldwide screening ([city-screening-global.md](city-screening-global.md)) and the re-housing solver ([rehousing-solver.md](rehousing-solver.md)) run on all 18 cities that have grids in `data/toolkit/`.

## How the numbers were made

- Grids: the 100 m toolkit grids listed per city in `tools/citybench.py` (`CITIES`), data version 2026-12-02b.
- Solver: `tools/rehousing.py`, rules v2, density caps 100, 150, 200 and 300 residents per hectare of built-up and open ground. The table shows cap 300.
- Our own model on toolkit grids, not toolkit output. Run by the master session on 5 December, in the evening (Pacific time).
- The solver crashes when a city has no rail data (`ZeroDivisionError` in the table print, #i59). The runs used a scratch copy with that one division guarded; the plan itself is unchanged. For the seven screened cities no rail data was loaded, so the rule "rail access kept" did not bind for them.
- "Counted": the zone holds at least 10,000 residents or 5% of the city today. "Emptied": the plan lowers the zone's residents by 90% or more. The 90% bar is ours, not the jury's.
- Brackets: residents in the zone, but under the counting threshold. 0 can mean "not modelled": river catchments under 500 km² (Honolulu), coast further than 25 km from a storm-tide station.

## Hazards and data, city by city

Per hazard: residents in the zone today, and the change at cap 300.

| City | Residents | River flood | Coastal flood (storm tide on 2100 sea level) | Liquefaction | Landslide | Wildfire | Heat | Counted | Emptied | In any zone, today → plan | Coast modelled, share of residents | Buildings with a height |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Kumamoto | 680,153 | 78,056, −100% | 41,330, −100% | 499,000, −45% | 99,482, −100% | 168,428, −100% | none | 5 | 4 | 623,599 → 274,784 | 98.6% | 1.6% (1 km sample) |
| Kōchi | 293,207 | 190,122, −59% | 35,446, −96% | 190,798, −33% | 127,374, −35% | 228,003, −0% | none | 5 | 1 | 291,345 → 286,159 | 100% | 0.2% (whole city) |
| Seattle | 709,946 | 11,079, −100% | (2,872) | 81,020, −99% | 149,575, −96% | 15,836, −100% | none | 4 | 4 | 216,101 → 6,716 | 100% | 72.5% (1 km sample) |
| Maputo | 1,192,471 | 84,532, −100% | 41,399, −100% | 0 | 24,977, −100% | 318,184, −96% | city-wide | 4 | 4 | 365,749 → 11,789 | 100% | 0.1% (1 km sample) |
| Antakya | 525,930 | 40,633, −100% | 0 | 126,013, −99% | 115,599, −100% | 281,112, −97% | city-wide | 4 | 4 | 403,145 → 9,653 | no coast | 0.0% (1 km sample) |
| Honolulu | 438,882 | 0 | 59,521, −98% | 61,116, −100% | 165,304, −95% | 333,306, −36% | none | 4 | 3 | 383,680 → 222,595 | 100% | 59.1% (1 km sample) |
| Nagoya | 2,367,833 | 942,893, −100% | 621,788, −100% | 1,791,016, −67% | (5,648) | 34,802, −100% | 92% | 4 | 3 | 1,836,374 → 597,364 | 100% | 52.7% (1 km sample) |
| Charleston | 145,402 | 9,039, −100% | 45,510, −98% | 119,920, −67% | 0 | 126,014, −38% | city-wide | 4 | 2 | 140,528 → 117,520 | 100% | 82% (2 km sample) |
| Portland | 694,210 | 56,699, −0% | 0 | 108,670, −0% | 77,828, −0% | 262,656, −0% | none | 4 | 0 | 342,874 → 342,874 | 0% | 76.8% (1 km sample) |
| San Francisco | 832,183 | (43) | (2,292) | 92,675, −100% | 318,480, −95% | 86,158, −100% | none | 3 | 3 | 433,374 → 15,439 | 100% | 96% (whole city) |
| Norfolk | 251,383 | 18,197, −100% | 67,232, −97% | 0 | 0 | 13,686, −100% | city-wide | 3 | 3 | 78,752 → 1,947 | 100% | 76% (2 km sample) |
| Valencia | 860,025 | 83,230, −97% | 13,808, −100% | 0 | 0 | 33,610, −100% | city-wide | 3 | 3 | 110,419 → 2,344 | 100% | 0.1% (1 km sample) |
| Vancouver | 732,697 | 11,663, −100% | (3,517) | 212,005, −96% | (1,639) | 151,296, −99% | none | 3 | 3 | 354,644 → 10,281 | 100% | 43.3% (1 km sample) |
| Rotterdam | 407,167 | 198,484, −21% | 163,311, −26% | 0 | 0 | 128,349, −28% | none | 3 | 0 | 293,282 → 257,745 | 53.9% | 5% (2 km sample) |
| New Orleans | 368,943 | 364,152, −0% | 20,685, −0% | 0 | (1,816) | 105,298, −1% | city-wide | 3 | 0 | 365,822 → 364,571 | 5.6% | 71% (2 km sample) |
| Lisbon | 584,017 | (7,144) | (406) | (8,851) | 173,895, −67% | 238,237, −9% | none | 2 | 0 | 363,593 → 273,936 | 66.1% | 16% (whole city) |
| Hamburg | 1,804,404 | 289,234, −0% | 0 | 0 | (1,377) | 1,133,136, −0% | none | 2 | 0 | 1,259,222 → 1,259,222 | 0% | 38% (whole city) |
| Miami | 458,585 | (2,799) | 42,273, −97% | 0 | 0 | (114) | city-wide | 1 | 1 | 43,309 → 1,268 | 100% | 86% (2 km sample) |

Quake shaking (0.1 g or more in 475 years) covers every resident in Kumamoto, Kōchi, Antakya, Seattle, Honolulu, Nagoya, Charleston, Portland, San Francisco, Vancouver and Lisbon, and nobody in the other seven; it is scored through liquefaction. Heat city-wide is neutral according to the organisers ([challenge-brief.md](../challenge-brief.md)).

Building heights: share of Overture buildings with a height, from `export_features`. Whole city for four cities ([toolkit-data-inventory.md](toolkit-data-inventory.md)), otherwise a sample of 1 or 2 km radius around the centre; a sample can differ from the whole city (Hamburg 18% in the sample, 38% whole city). Honolulu (557 of 942) and Portland (755 of 983) were sampled on 5 December in the evening, `call_id` e410e270bc1d8fb6 and ab1b0a2820d38c4a; these two calls and two railway exports (Honolulu 51 features, Seattle 1,003, 15 km radius, `call_id` 08a3c50e5d0ddb45 and 26f8461f83c9fba3) are not in `data/calls/`.

## Seattle

- 709,946 residents, boundary ref `c5eb1ec14f218590`, `check_city` 91365d9e4bb2bf67.
- Four counted hazards: river flood 11,079, liquefaction 81,020, landslide 149,575, wildfire 15,836. Coastal flood 2,872 is under the threshold. No heat zone. Shaking covers the whole city.
- The plan moves 220,858 residents and leaves 6,641 of 216,101 in any zone at cap 150 (−97%); cap 100 gives 6,346. A higher cap does not help further.
- 12,009 ha clear of all five zones; housing everyone there needs 118 residents/ha, the densest 1% of cells hold 233 today ([city-screening-global.md](city-screening-global.md)).
- Heights for 72.5% of buildings in the centre sample (832 of 1,147), coast modelled for all residents, storm-tide station 6.3 km away.
- Weak points: the flood is small (river passes the threshold narrowly, coast fails), so the story is earthquake, liquefaction and landslide. Nothing is built for Seattle yet; the screening estimates 2 to 3 hours to switch (estimate, not measured).
- Outside the toolkit, from memory, not checked: Cascadia tsunami, volcanic mudflows in the region.

## What the comparison does not cover

- Only moving people is modelled. Dikes, building methods, firebreaks and shelters are not in the numbers; whether defences count in the flood zones is an open question to the organisers.
- Tsunami, storm wind, volcanoes and sinking ground are in no toolkit layer.
- How the jury splits Hazard-proof points between hazards is not published.
