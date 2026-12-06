# Published city risk rankings: Swiss Re, Lloyd's, Munich Re

> Written before the Seattle decision of 5 December: current Seattle numbers are in [docs/research/seattle-design.md](seattle-design.md) and [README.md](../../README.md)

Three insurers have published rankings of cities by natural-hazard risk. The tables are copied into machine-readable files in [`city-risk-rankings/`](city-risk-rankings/), so we can test our own numbers (toolkit exposure counts, the twin, the bonus model) against them later. Each value below was read from the publisher's own document or a reprint of its table; the source of each is under **Sources**. Nothing here is from press coverage.

## The three at a glance

| | Swiss Re, *Mind the risk* | Lloyd's City Risk Index | Munich Re |
|---|---|---|---|
| Year | 2013 (PDF dated 2014) | 2015 edition (2015–2025), 2018 edition | 2003 index, *Megacities – Megarisks* 2004; today's product: Location Risk Intelligence |
| Cities | 616 metro areas | 301 (2015), 279 (2018) | 50 megacities |
| Hazards | 5: earthquake, storm, storm surge, river flood, tsunami | 18 (2015) or 22 (2018), natural and man-made (market crash, war, pandemic, cyber …) | Earthquake, storm, flood, other natural perils; volcano, bush fire and frost ignored |
| Metric | (1) people potentially affected, (2) value of working days lost, global index, (3) the same relative to the national economy | GDP@Risk: probability-weighted loss of economic output, USD | Risk index = hazard × vulnerability × exposed values, each 0–10, so 0–1,000 |
| Published depth | Top 10 per peril and per metric (18 lists), aggregate top 10 ×3 | 2015: top 50 by USD and by % of GDP; 2018: top 20 | Top 18 with the three components; the other 32 only as bubbles on a map |
| File | [swissre-mind-the-risk-2013.csv](city-risk-rankings/swissre-mind-the-risk-2013.csv), 180 rows | [lloyds-city-risk-index.csv](city-risk-rankings/lloyds-city-risk-index.csv), 118 rows | [munichre-megacities-2003.csv](city-risk-rankings/munichre-megacities-2003.csv), 18 rows |

## Swiss Re, *Mind the risk* (2013)

Method: the CatNet hazard layers are overlaid with population per metro area. "Potentially affected" counts fatalities, injuries, evacuations, damaged homes and people cut off from work. The working-days metric is the GDP not produced while a share of the population cannot work. Swiss Re gives no USD values, only a rank and an index: 0 to 1 per peril, and summed over the five perils, so at most 5.

Aggregate over all five perils (Table 5 of the report):

| # | People potentially affected | Working days lost, global | Working days lost, relative to national economy |
|---|---|---|---|
| 1 | Tokyo-Yokohama 57.1 mn | Tokyo-Yokohama 4.50 | Manila 1.95 |
| 2 | Manila 34.6 | Osaka-Kobe 2.71 | Amsterdam-Rotterdam 1.31 |
| 3 | Pearl River Delta 34.5 | Nagoya 2.69 | Tokyo-Yokohama 1.29 |
| 4 | Osaka-Kobe 32.1 | Pearl River Delta 1.78 | San José (Costa Rica) 1.26 |
| 5 | Jakarta 27.7 | Amsterdam-Rotterdam 0.96 | Guayaquil 1.20 |
| 6 | Nagoya 22.9 | Los Angeles 0.93 | Taipei 1.02 |
| 7 | Kolkata 17.9 | New York-Newark 0.62 | N'Djamena 1.00 |
| 8 | Shanghai 16.7 | San Francisco 0.47 | Nagoya 0.97 |
| 9 | Los Angeles 16.4 | Paris 0.46 | Tainan-Kaohsiung 0.90 |
| 10 | Tehran 15.6 | Taipei 0.39 | Lima 0.90 |

Across all 616 areas: river flood threatens 379 mn people, earthquake 283 mn, wind storm 157 mn, storm surge 33 mn, tsunami 12 mn (Table 4). The per-peril top 10s from the appendix (Tables 11–15), with each area's km² and population, are in the CSV.

Errata in the source, corrected in the CSV's `iso3` column: Jakarta printed as IND (is IDN), N'Djamena TCL (TCD), Bangkok THL (THA), Baghdad IRK (IRQ), Amsterdam-Rotterdam NDL (NLD). Storm, relative, rank 10 (Osaka-Kobe) has no population printed, so the cell is empty.

## Lloyd's City Risk Index (Cambridge Centre for Risk Studies)

Method: each threat gets three scenarios (small, moderate, severe) with a probability per city; loss of output over the first five years after an event, times probability, summed. The 2018 edition changed the method and the city set, so its ranks do not compare with 2015 (Lloyd's says so itself).

**2018, annual GDP@Risk, top 20** (Cambridge launch slides, 20 June 2018): Tokyo 24.31 bn USD, New York 14.83, Manila 13.27, Taipei 12.88, Istanbul 12.74, Osaka 12.42, Los Angeles 11.56, Shanghai 8.48, London 8.43, Baghdad 7.91, Mexico City 7.78, Seoul 7.13, São Paulo 6.55, Hangzhou 6.45, Jakarta 6.29, Moscow 6.27, Nagoya 6.15, Paris 5.94, Cairo 5.73, Suzhou 5.73. The CSV also has each city's top threat and its share; for 13 of the 20 the top threat is man-made (interstate conflict, market crash or civil conflict), so this index does **not** measure natural hazards alone.

**2015, GDP@Risk over 2015–2025, top 50**, in USD and as % of GDP (Cambridge *World City Risk 2025 Part I*, Figures 3 and 4): top 5 in USD are Taipei 202 bn, Tokyo 183, Seoul 137, Manila 114, Tehran 109. In % of GDP: Manila 5.0%, Rosario 4.9%, Taipei 4.5%, Xiamen 4.2%, Kabul 4.1%.

Errata in the 2015 source: rank 35 is missing from both top-50 lists, so the CSV skips it. London printed as "United States", Bangkok as "China", Quito as "Peru"; `iso3` is corrected, `country_as_printed` keeps the original. Rosario is printed as Philippines and left as is.

The full city list: the index site `cityriskindex.lloyds.com` no longer resolves (DNS, 5 Dec 2026), and no CSV or XLSX download was found. The 2015 regional reports and city factsheets were PDFs on that site.

## Munich Re

**Published ranking: the natural hazard risk index for megacities (2003).** Shown in *Megacities – Megarisks* (2004) only as a bubble map (Figure 12). The table with values, first in Munich Re's *Topics: Annual Review Natural Catastrophes 2002*, is reprinted in Masuda et al. (2009, Figure 1). Top of it: Tokyo-Yokohama 710, San Francisco Bay 167, Los Angeles 100, Osaka-Kobe-Kyoto 92, Miami 45, New York 42. The components multiply to the index; for Osaka-Kobe-Kyoto (90 vs 92) and Washington-Baltimore (14.3 vs 16) the product of the printed, rounded components is short of the printed index. Places 19–50 (Istanbul, Tehran, Lima, Santiago, Sydney and others) are on the map without a value.

**Location Risk Intelligence is not a ranking.** It is Munich Re's current scoring product: per address or coordinate, an overall score and 15 hazard scores (river flood, flash flood, storm surge, tropical cyclone, extratropical storm, hail, tornado, lightning, earthquake, volcano, tsunami, wildfire, subsidence, avalanche, landslide), plus a Climate Change Edition with RCP/SSP projections for 2030, 2050 and 2080. Munich Re has published no city ranking from it. Access is a paid annual subscription or pay-per-use credits, with API access through a customer success manager; no free trial was found. Under [AUTO-2] in `CLAUDE.md`, creating an account or spending credits needs a human first.

## Our candidate cities in these rankings

| City | Swiss Re | Lloyd's | Munich Re 2003 |
|---|---|---|---|
| San Francisco | #8 working days lost, all perils (0.47); #3 earthquake working days (0.40) | 2015: #38, 42 bn USD | #2, index 167 (hazard 6.7) |
| Hamburg | #8 storm surge working days lost (0.09) | not in a published top list | not in the top 18 |
| Kōchi | not listed; Japanese peers Shizuoka (#8 earthquake, #7 tsunami working days) and Kagoshima (#6 tsunami working days) | not listed | not listed |
| Lisbon | not listed | not listed | not listed |

Kōchi has no published rank in any of the three because each covers only big metro areas (Kōchi has 293,207 residents). These rankings cannot confirm or refute Kōchi; they can only check the method on cities they do list.

## How to test against them

- **Rank agreement.** Run the same toolkit call for the cities on a list, rank by our count, and compare with Spearman's ρ or top-k overlap. The best match is Swiss Re "people potentially affected" per peril against `check_city` residents per hazard zone: both count people, not money. Use the per-peril lists, not the aggregate, because Swiss Re adds perils together and the toolkit reports each separately.
- **Different units.** Swiss Re counts people (mn) and a 0–1 index, Lloyd's counts USD, and Munich Re uses a product of three 0–10 grades. Compare ranks, never the raw values.
- **Different boundaries.** All three use metro areas ("Tokyo-Yokohama", "Pearl River Delta", "San Francisco Bay"); `find_place` returns admin boundaries. A mismatch here moves counts by a factor, so record which boundary each test used.
- **Different hazards.** Lloyd's mixes in man-made threats, so it is the weakest benchmark for hazard-proof work. Swiss Re has no heat or landslide; Munich Re has no heat and no sea level.
- **Age.** The data is from 2003, 2013, 2015 and 2018 respectively. A gap against 2025 population or a 2100 sea level is expected and is not a bug.

## Sources

- Swiss Re (2013), *Mind the risk – A global ranking of cities under threat from natural disasters*, Sundermann, Schelske, Hausmann; Tables 3, 4, 5, 11–15. Original `media.swissre.com/documents/Swiss_Re_Mind_the_risk.pdf` is gone; read from the Internet Archive copy: <http://web.archive.org/web/20220831234839/https://media.swissre.com/documents/Swiss_Re_Mind_the_risk.pdf>
- Cambridge Centre for Risk Studies (2018), Lloyd's City Risk Index 2018 launch slides, slide "Top 20 Cities at Risk": <https://www.jbs.cam.ac.uk/wp-content/uploads/2020/08/180620-slides-copic.pdf>
- Cambridge Centre for Risk Studies (2015), *Cambridge Risk Atlas Part I: Overview and Results* (World City Risk 2025), Figures 3 and 4: <https://www.jbs.cam.ac.uk/wp-content/uploads/2020/08/crs-lloydsworldcities-pt1-overviewresults.pdf>
- Lloyd's (2015), *City Risk Index 2015–2025 Executive Summary*, method and threat totals: <https://www.jbs.cam.ac.uk/wp-content/uploads/2020/08/crs-lloydscityriskindex-execsummary.pdf>
- Munich Re (2004), *Megacities – Megarisks*, pp. 40–41 (method, Figure 12): <https://www.unisdr.org/files/646_10363.pdf>
- Masuda et al. (2009), "Discussion about 'A natural hazard index for megacities'", AIJ J. Technol. Des. 15(31), 833–838, Figure 1 (reprinted Munich Re table): <https://www.jstage.jst.go.jp/article/aijt/15/31/15_31_833/_pdf>
- Munich Re, Location Risk Intelligence product pages: <https://www.munichre.com/rmp/en/products/location-risk-intelligence.html>, Natural Hazards Edition: <https://www.munichre.com/rmp/en/products/location-risk-intelligence/natural-hazards-edition.html>; API access: <https://docs.risksuite.munichre.com/annex-b>
