# City candidates: swarm desk verification

> Written before the Seattle decision of 5 December: current Seattle numbers are in [docs/research/seattle-design.md](seattle-design.md) and [README.md](../../README.md)

5 December 2026, evening. Desk research by five parallel agents (Japan; North America; Latin America and Caribbean; Europe, Mediterranean, Middle East; a sweep of South Asia, Southeast Asia, Africa, Oceania plus the cross-cutting heat and wildfire questions). It extends [city-candidates.md](city-candidates.md) (live toolkit numbers) and [city-candidates-wide.md](city-candidates-wide.md) (first wide search).

**Nothing in this file comes from the PangeAI toolkit.** VERIFIED means checked against a cited source this pass; HYPOTHESIS means desk inference. No number here may go into the twin, the film or the call log. A candidate is only real once `find_place` and `check_city` have run on it.

## Headline findings

1. **Kōchi stays #1 and its one weakness is closed.** The PLATEAU dataset `plateau-39201-kouchi-shi-2023` (spec v4.1, updated 21 March 2025) is VERIFIED: licence free for any use including commercial, CC BY 4.0-compatible, attribution required ([PLATEAU site policy](https://www.mlit.go.jp/plateau/site-policy/)). Downloads: CityGML zip ~1.2 GB (buildings LOD0/1/2 with `measuredHeight`, land use, official flood-risk polygons for the Kagamigawa and Kokubugawa, urban facilities, DEM) ([dataset page](https://www.geospatial.jp/ckan/dataset/plateau-39201-kouchi-shi-2023), [ckan mirror](https://search.ckan.jp/datasets/www.geospatial.jp__ckan__dataset:plateau-39201-kouchi-shi-2023)) and 3D Tiles + MVT zip ~327 MB. Cesium ion also serves pre-tiled PLATEAU buildings as a shortcut ([Cesium blog](https://cesium.com/blog/2024/06/03/japan-3d-buildings/)).
2. **No city found anywhere demonstrably beats Kōchi's live profile** (4 of 6 scenarios pass; 65% of residents in the 90 m river zone; 12% in the 30 m coastal zone). The challengers below all carry open questions only `check_city` can settle.
3. **Kumamoto is the only challenger worth toolkit calls.** Verified: population ~733k on 390 km²; Midorikawa catchment 1,100 km² (≥500 rule cleared); PLATEAU `plateau-43100-kumamoto-shi-2022` v4; safe ground clearly better than Kōchi (castle plateau, eastern terraces). Open: the nearest long-record gauge (JMA Misumi, ~10–12 km) is not a PSMSL station, so coastal modelling is unverified; the central Shirakawa (480 km²) is under the catchment cut, so river exposure concentrates on the Midorikawa corridor.
4. **Shizuoka is the only candidate with a storm-tide gauge verified inside its own boundary** (PSMSL Shimizu-Minato, data 1957–2024). Abe catchment 567 km² clears the cut but barely; safe ground good (upper Abe fan, Nihondaira); PLATEAU `plateau-22100-shizuoka-shi-2023` v4 with direct 3D Tiles. Costs: 1,412 km² boundary, 76% mountain.
5. **New finds worth knowing:** Valencia and Málaga (the only European cities where BOTH counted hazards would be fine-grid movable floods, with in-city gauges verified), San Diego (the only plausible North American match for Kōchi's two-fine-flood structure), Acapulco (Papagayo catchment 7,067 km² verified, tide gauge inside the bay, the Otis story), Da Nang, Davao, Chittagong, Newcastle NSW.
6. **Heat lock:** Nagoya is the best heat wildcard (the only heat candidate with PLATEAU, a jury link, an in-port gauge and a ≥500 km² river). Houston and Sacramento plausibly pass the heat lock but lose heavily on Flair. Caveat from the sweep agent: the "52–61 days ≥35 °C" Japan/Taipei numbers may be days ≥30 °C; verify before claiming heat lock for Nagoya or Kumamoto.
7. **Africa has no candidate that passes the lock cleanly** (Maputo closest: coast + river hypothesis + real plateau safe ground, quake too weak). South Asia's structural match Chittagong and Southeast Asia's Davao plausibly profile 3–4 of 6 but have the weakest 3D data and no jury familiarity.

## Challenger table (all desk numbers, none toolkit)

| City | Verified this pass | Expected counted (of 6) | Movable fine-grid | Main risk |
|---|---|---|---|---|
| **Kumamoto** | Midorikawa 1,100 km²; PLATEAU 2022 v4; ~733k, 390 km²; strong safe ground | 3–4 (quake/liq, river, ±coast, ±landslide) | river 90 m, ±coast 30 m | Coastal modelling unverified (Misumi not PSMSL); Shirakawa under cut |
| **Shizuoka** | Abe 567 km²; PSMSL Shimizu-Minato in city; PLATEAU 2023 v4; ~693k, 1,412 km² | 3–5 (quake/liq, river, coast, landslide) | river, coast | Abe borderline; huge boundary |
| **Valencia** | Turia 6,393 km²; ~978k residents on the 1,440 km² Turia floodplain (100-yr, Olcina 2009); PSMSL gauge in port; ~800k, 134 km² | 2 (river, coast) | BOTH floods | Safe ground thin (flat plain); quake ~0.05 g fails; DANA 2024 killer flood was Rambla del Poyo (~400 km², under the toolkit cut — the toolkit shows the Turia instead) |
| **Málaga** | Guadalhorce 3,150 km²; 23% of urban area (96 neighbourhoods) in the 500-yr river zone (city indicators); ~590k | 2–3 (river, coast, ±quake) | river 90 m | Partial safe ground; weaker story |
| **Acapulco** | Papagayo 7,067 km² (La Sabana only 296 km², fails); UNAM tide gauge in the bay; 779,566 (INEGI 2020), ~1,884 km² | 3–4 (river, coast, quake/liq, landslide) | river, coast | Worst 3D data of the challengers; coastal strip thin |
| **San Diego** | San Diego River 1,109 km² through built Mission Valley; NOAA gauge at Navy Pier inside city; 1.39M, 965 km² | 2–3 (river, coast, ±quake Rose Canyon) | river, coast | Everything else unverified; wildfire story |
| **Nagoya** | Shōnai 1,010 km²; PSMSL gauge in port; PLATEAU 2022 v4; ~2.3M | 3–5 (heat, river, coast, quake/liq) | river, coast | Flood-exposure share far below Kōchi's 65%; heat number needs verification |
| **Da Nang** | Vu Gia–Thu Bon ~10,350 km²; typhoon floods (Noru 2022); gauge at Son Tra | 2 (river, coast) | BOTH floods | Quake low; 3D weak |
| **Chittagong** | Karnaphuli ~50,000 km²; cyclone surge 6.8 m (100-yr) documented; PSHA 0.11–0.19 g | 3–4 | river, coast | Worst 3D data; everyone-stays at 2.6M needs safe-ground export |
| **Davao** | Five active faults + liquefaction zones documented; Davao River; gulf coast; 1.78M, 2,443 km² | 3–4 | river, coast | 3D weak; no PLATEAU; huge boundary |
| **Newcastle NSW** | Hunter River ~21,500 km² reaches the coast at the city; tide gauge; 1989 quake site PGA est. 0.24 g (national design maps ~0.08 g, toolkit threshold uncertain); ~165k LGA, 187 km² | 2–3 (river, coast, ±quake) | river, coast | Quake at the 0.1 g toolkit threshold is the open question |
| **Houston** | Buffalo Bayou ~1,295 km² + Greens 549 km²; Harris County 500-yr plain = 31% of county; NOAA Manchester gauge inside city; heat 31→~85 days ≥95 °F by 2040–59 | 2–3 (river, heat, ±coast) | river, coast | Huge and flat, costliest twin; heat not reducible |
| **Sacramento** | American 5,440 km² + Sacramento 67,000 km²; Natomas ~100k residents behind levees (1-in-500 layer ignores levees → counts); city plan 44→69 days ≥95 °F | 2 (river, heat) | river | Worst Flair and 3D; no coast (nearest gauge 75–120 km) |
| **Antakya** | Orontes basin >22,000 km²; Feb 2023 liquefaction certainty under worst-hit districts; post-quake population exists (299,586 in 2024, TÜİK, still ≥100k); HOT/Yer Çizenler mapped 1.6M+ buildings, footprints good | 3–4 (river, quake/liq, landslide, ±wildfire) | river 90 m through centre | No coast (~20–25 km inland, no gauge); heights absent; Foster+Partners masterplan is differentiation risk or benchmark; sensitivity: 20k+ deaths, film must be rebuilding, not utopia |
| **Wakayama** | Kinokawa 1,750 km²; PSMSL gauge in city at the river mouth; PLATEAU 2023 v4 | 3–4 | river, coast | Kōchi-shaped with weaker story; backup only |

## Confirmed rejects (new this pass)

- **Japan:** Kagoshima (rivers <500 km²), Nagasaki (short rivers, no PLATEAU for Nagasaki-shi), Kobe (no ≥500 km² river, Rokko wall), Sendai (Nanakita 256 km², Hirose 90 km², coast emptied after 2011). Tokushima stays rejected on safe-ground capacity, not hazards.
- **North America:** New Orleans, Miami, Norfolk, Richmond BC (no safe ground); Boston (PGA <0.1 g); Anchorage; Tacoma; Vancouver; Los Angeles (scale); Portland (nearest primary gauge Astoria ~150 km → coast not modelled); Oakland (SF minus skyline and river); Seattle (fine floods mostly industrial, counts thin); Honolulu (all streams <500 km² → no river; quake PGA on Oahu uncertain); Victoria BC and Hilo (under 100k).
- **Latin America:** Rio (scale), Barranquilla (nearest gauge Santa Marta ~75 km, no safe ground), Santiago (no coast, boundary problem), Manta (no river), Bahía de Caráquez (~85k), Cartagena, Colón, Kingston, Santo Domingo, Antofagasta, Valparaíso proper (94% of urban land is the landslide cerros), Lima districts (borough question unanswered).
- **Europe:** Rotterdam, Genoa, Venice, Ravenna (no safe ground); İzmir Bayraklı/Karşıyaka (Gediz does not flow through the districts, no big river, coarse hazards only); Catania (Simeto skirts the city, thin); Messina; Thessaloniki, Naples, Palermo, Alicante, Marseille, Split, Chania, Haifa, Beirut (movable hazards thin or none); Larnaca/Limassol (size/rivers); Porto (same profile as Valencia, less story); Athens (quake + heat, nothing movable); Seville/Córdoba (heat + river only: Guadalquivir qualifies, quake ~0.07 g fails, coast ~80 km → one movable hazard); Istanbul (scale).
- **Rest of world:** Mumbai, Dhaka, Chennai, Kolkata, Surat, Karachi, Delhi (scale or no safe ground; Karachi/Delhi structurally strong but ~15–18M); Kochi, India (backwaters, fails everyone-stays); Visakhapatnam, Mangalore (reserve); Padang, Marikina, Medan, Semarang, Palembang, Can Tho, Hat Yai, Hai Phong, Yangon; Cebu (reserve: quake + coast + landslide, rivers <500 km²); Cape Town (1 of 6), Dar es Salaam, Lagos, Alexandria, Mombasa, Durban; Brisbane, Cairns (reserve: 2 of 6), Gold Coast, Darwin, Wollongong; Muscat (reserve: quake + coast + heat, wadi catchments uncertain), Jeddah, Aqaba, Dubai.

## Heat lock (30+ days ≥35 °C, 2041–2060 high emissions; a lock, never Hazard-proof points)

| City | Heat evidence | Also movable + safe ground? | Verdict |
|---|---|---|---|
| **Nagoya** | 52–61 days ≥35 °C (2025, needs verification, may be ≥30 °C) | Yes: river, coast, PLATEAU, jury link | Best heat check |
| Houston | 31 days ≥95 °F today → ~85 by 2040–59 (Rasmussen et al.) | Yes: river, coast | Strong combo, Flair cost |
| Sacramento | City plan: 44 → 69 days ≥95 °F by the 2050s | Yes: river | Strong combo, worst Flair |
| Seville/Córdoba | Seville ~44 days ≥35 °C baseline, +15–25 by 2050 | River only | One movable hazard |
| Baghdad, Muscat | >100 days (hypothesis) | River/coast uncertain | Reserve |
| Karachi, Delhi, Dhaka | 120→150+ days by 2050 (World Bank); Dhaka +36 (RCP8.5) | Yes but scale rejects | Out on scale |
| Phoenix, Las Vegas, Riyadh, Kuwait City | >100 days | No movable hazard | Lock filler only, reject |
| Taipei, Kyoto, Gifu, Kumamoto | Numbers may be days ≥30 °C — verify before claiming | See challenger table | Reserve |

## Wildfire story (10 m layer, Flair/story only — must also pass 2 of the six scored worst cases)

Top pair: **Viña del Mar** (Feb 2024, 131+ dead, ~29,000 ha; likely 3 of 6: quake, coast, landslide — but its safe ground is the burned cerros and the river fails) and **Christchurch** (Port Hills 2017/2024; likely 3 of 6: quake/liq, coast, landslide; weak 2D building data). Oakland (1991 Tunnel Fire) is an SF-adjacent duplicate. Cape Town, Canberra, Halifax, Kelowna fail the lock.

## What would settle it (toolkit calls, in priority order)

Estimated ~10–14 `find_place` + `check_city` pairs; each converts hypotheses to receipts:

1. **Kumamoto** — the only challenger that could beat Kōchi's live numbers (river-zone residents, coastal modelling)
2. **Shizuoka** — gauge verified in city; does the borderline Abe carry ≥10k residents
3. **Nagoya** — if the team wants the heat story; verify the days-≥35 °C figure first
4. **Acapulco** — the best jury story outside Japan; does the Papagayo zone reach built Diamante
5. **San Diego** — the only Kōchi-structured NA city; all exposure unverified
6. **Valencia** — if a European pick is wanted; the unique two-movable-floods profile
7. Optional: Málaga, Da Nang, Chittagong, Davao, Newcastle

For every coastal candidate the open fact is whether PangeAI's COAST-RP station set includes a station within ~25 km; desk research can verify a gauge exists but not the toolkit's station list (Hamburg failed at 28.8 km). For Chittagong and Davao, an `export_grid` of safe ground is needed before any commitment.

## Sources

Per-region source lists are in the agents' reports; key ones: PLATEAU via [site policy](https://www.mlit.go.jp/plateau/site-policy/) and [ckan](https://search.ckan.jp/datasets/www.geospatial.jp__ckan__dataset:plateau-39201-kouchi-shi-2023); PSMSL stations [808 Shimizu-Minato](https://psmsl.org/data/obtaining/stations/808.php), [816 Wakayama](https://psmsl.org/data/obtaining/stations/816.php), [115 Messina](https://psmsl.org/data/obtaining/stations/115.php); Valencia Turia/flood exposure [hal.science](https://shs.hal.science/halshs-05324994/file/echogeo-30425.pdf); Málaga indicators [sto.malaga.eu](https://sto.malaga.eu/export/sites/sto-malaga/indicadores/.galleries/Documentos-indicadores/cambio-climatico-EN.pdf); Acapulco gauge [UNAM mareográfico](https://www.mareografico.unam.mx/estaciones/?estacion=41), Papagayo catchment [UNAM thesis](https://tesiunamdocumentos.dgb.unam.mx/ptb2010/junio/0659096/0659096_A1.pdf); Antakya post-quake population [Springer](https://link.springer.com/article/10.1007/s11069-026-08016-w), liquefaction [MDPI](https://www.mdpi.com/2072-4292/15/17/4190), Foster plan [fosterandpartners.com](https://www.fosterandpartners.com/news/a-new-vision-for-turkish-region-devastated-by-2023-earthquake); Houston gauges [NOAA 8770777](https://tidesandcurrents.noaa.gov/), Natomas [USACE](https://www.spk.usace.army.mil/), Sacramento heat [city SacAdapt](https://www.cityofsacramento.gov/), heat projections [UNDP Human Climate Horizons](https://horizons.hdr.undp.org/); Chittagong PSHA per Bangladesh BNBC documents; Newcastle Hunter River [NSW SES](https://www.ses.nsw.gov.au/sites/default/files/2024-02/maitland-city-lfp-endorsed-may-2022.pdf); Da Nang floods [MDPI](https://www.mdpi.com/2071-4050/15/10/8203).
