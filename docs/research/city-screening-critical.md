# Critical-city screening: where the most people are at stake

Written 5 December, about 22:10 PT, by Leon's session. Question asked: which cities would be **more critical** to investigate than the ones already screened? Earlier screens ([city-screening-global.md](city-screening-global.md), [city-pick.md](city-pick.md)) ranked cities by whether a plan can empty every zone. This pass ranks them by **how many people the toolkit puts in harm's way today**. It started from the insurer top lists in [city-risk-rankings.md](city-risk-rankings.md), which had never been run through the toolkit.

**This is research, not a decision.** The city is Seattle ([decisions.md](../decisions.md), 5 December). A switch is a product decision for the team ([AUTO-2]).

## How to read the numbers ([EVID-1])

- Every number below is a `check_city` answer, data version 2026-12-02b, rounded. Receipts are in `data/calls/` (written by `tools/log_session_calls.py`), and each call id is in the table.
- "fails" means the count is under the lock threshold (10,000 residents, or 5% of the city if that is less).
- The boundary is whatever `find_place` returned. Several are much bigger or smaller than the city people mean (see Boundary).
- Nothing here has been through `tools/citybench.py` or the re-housing solver. Clear ground and needed density are **not measured**.
- Desk remarks (history, why a place is known as risky) are general knowledge, not checked today. They are marked "desk".

## Results: 11 new cities

| City (boundary) | Residents | River | Coast | Liquefaction | Landslide | Wildfire | Heat | Counted | `check_city` |
|---|---|---|---|---|---|---|---|---|---|
| Kobe (city, 851 km²) | 1,371,568 | 116,232 | 88,893 | 294,817 | 402,493 | 745,418 | 256,876, **not city-wide** (20% of area) | **6** | a2b67b51a98505a0 |
| Padang (city, 694 km²) | 1,228,085 | 87,298 | 23,170 | 933,766 | 189,262 | 665,003 | 1,227,733 (81% of area) | **6** | c4017056e36e0a2d |
| Osaka (city, 290 km²) | 2,408,714 | 1,086,449 | 929,796 | 2,352,090 | 42,213 | 73 (fails) | city-wide | 5 | 8b49fbbdd25152fe |
| Jakarta (province, 6,590 km² incl. sea) | 11,144,011 | 742,091 | 191,880 | 11,100,521 | 0 | 22,246 | city-wide | 5 | 62d1f789751c226f |
| Dhaka (district, 1,440 km²) | 19,035,554 | 9,353,526 | not modelled (storm-tide station 63.8 km) | 19,030,011 | 0 | 949,154 | city-wide | 4 | 338b32c6c6e56e86 |
| Port-au-Prince (arrondissement, 727 km²) | 1,569,856 | 2,849 (fails) | 25,357 | 177,690 | 819,166 | 917,576 | 0 | 4 | cfb888ee057ff464 |
| Tehran (central section, 631 km²) | 7,668,077 | 230 (fails) | inland | 0 | 347,285 | 875,133 | city-wide | 4 | 05238ecf0cb27f26 |
| Manila (city, 179 km²) | 1,750,060 | 1,309,652 | 146,081 | 1,674,350 | 663 (fails) | 0 | 0 | 3 | 72c1aaebd81e9c3e |
| Lima (province, 2,702 km²) | 10,436,501 | 195,220 | 2,700 (fails) | 4,052 (fails) | 4,467,303 | 434 (fails) | 0 | 3 | 3a8e526486b34f21 |
| Quito (canton, 4,212 km²) | 2,932,132 | 4,800 (fails) | inland | 43,711 | 1,715,468 | 2,161,875 | 0 | 3 | 5b7da4041783cb0e |

Quake shaking (0.1 g or more in 475 years) covers every resident, or nearly every one, in all eleven. It is scored through liquefaction. Not checked because the only match is over the 10,000 km² limit: Istanbul (province, 11,283 km²), Izmir (province, 15,624 km²). Both need a district boundary or our own shape via `save_shapes`.

## What stands out

**Kobe and Padang join Davao and Guayaquil as the only screened cities where all six hazards count.** In Kobe and Padang, as in Davao, heat counts but is **not** flagged city-wide. Guayaquil's heat is city-wide.

- Kobe: heat zone 20% of the area, 256,876 residents.
- Padang: heat zone 81% of the area.
- Davao (earlier screen): heat zone 60% of the area.

This bears on the open hypothesis in [city-screening-global.md](city-screening-global.md): a heat count that is not city-wide might fall when people move. If so, these are the only cities where every Hazard-proof share could move, Geoffrey's split included ([geoffrey-interview.md](geoffrey-interview.md)). Not verified.

**Kobe is the strongest "critical and still workable" find.**

- Six counted hazards, about 1.4 million residents.
- A 3.95 m storm tide (1 in 1000 years) on 1.46 m of sea-level rise (2100), 5.41 m in all. The storm-tide station is 12.8 km away, so the coast is modelled.
- Nagoya-class building data is likely (desk: Japan's big cities have Overture heights, PLATEAU 3D models).
- Desk: the 1995 Great Hanshin earthquake killed about 6,400 people, and Port Island and Rokkō Island are reclaimed land that liquefied. That is a ready-made story.
- Weak points: wildfire covers 54% of residents (it sits on the Rokkō mountains' slopes), and nothing is measured for room yet.

**Osaka** is the biggest double flood after Nagoya: 1.09 million people in the river zone and 930,000 in the coast zone, with liquefaction for 98%. But heat is city-wide and the boundary is very dense (2.4 million on 290 km²). Likely Nagoya's problem: no clear ground.

**The megacities are the most critical, and the least workable.**

- Dhaka: 9.35 million in the river zone and 19 million on liquefiable ground.
- Jakarta: 11.1 million on liquefiable ground.
- Lima: 4.5 million in the landslide zone.

All three are an order of magnitude beyond Seattle. Housing everyone off these zones inside the same boundary looks unlikely, and heat is city-wide in Dhaka and Jakarta. They make a strong "why this matters" frame for the pitch, not a workable design city. Hypothesis, to be tested with `citybench.py`.

**Port-au-Prince and Quito are landslide and wildfire cities.**

- Port-au-Prince: 52% of residents in the landslide zone, 58% in the wildfire zone, no heat.
- Quito: 59% in the landslide zone, 74% in the wildfire zone.

Strong quake stories (desk: Haiti 2010), but the river flood fails in both, and building heights are probably near zero (as in Maputo and Antakya).

**Manila** has no heat and a huge river flood (1.31 million of 1.75 million residents), but only three hazards count and it is very dense. **Tehran** has no liquefaction zone in the data despite its quake reputation, so the quake share would rest on shaking alone, which does not count.

## Boundary caveats

- Jakarta is the province including the Thousand Islands sea area. Dhaka is the district, which is more than the city corporations. Lima is the province, which is the metro area.
- Tehran is only the "central section", and Osaka is only the city, not the prefecture.
- Each boundary changes the counts by a factor. A real pick would draw the boundary on purpose.

## If the team wants to follow up

1. Run Kobe (and Padang as the runner-up) through `tools/citybench.py` and `tools/rehousing.py`: clear ha, needed density, how far each zone can fall. Takes about an hour, an estimate, not measured.
2. Ask the organisers, or Geoffrey, whether a heat zone that is not city-wide counts as reducible. Kobe decides on this.
3. Use the Dhaka, Jakarta and Lima numbers as context in the pitch ("what is at stake worldwide"), with their call ids. This works without switching city.

## Toolkit calls used

15 `find_place` (12 first tries and 3 retries at another admin level, 1 of them refused; Istanbul, Izmir, Dhaka division and Lima region were over the limit) and 16 `check_city` (11 finished, 5 "call again" repeats). All are logged in `data/calls/`. No rate-limit message, no `ok: false` apart from the one `place_not_found`.
