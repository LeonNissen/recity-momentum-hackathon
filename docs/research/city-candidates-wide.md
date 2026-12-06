# City candidates, wide search

> Written before the Seattle decision of 5 December: current Seattle numbers are in [docs/research/seattle-design.md](seattle-design.md) and [README.md](../../README.md)

5 December 2026, evening. Desk research by five parallel agents (US and Canada; Asia-Pacific; Latin America; Europe, Middle East, Africa and South Asia; heat and 3D data across regions), merged here. It extends [city-candidates.md](city-candidates.md), which holds the live toolkit numbers for Hamburg, San Francisco, Lisbon, Kōchi and Wellington.

**Nothing in this file comes from the PangeAI toolkit.** Exposure counts are from city plans, papers or the agents' own estimates, and most are hypotheses. No number here may go into the twin, the film or the call log. A candidate is only real once `find_place` and `check_city` have run on it.

## The finding that changes the current pick

**Japan's PLATEAU 3D city model covers Kōchi** (dataset `plateau-39201-kouchi-shi-2023`, LoD0 to LoD2 buildings plus flood-risk layers, updated 21 March 2025 to spec v4; [catalogue](https://search.ckan.jp/datasets/www.geospatial.jp__ckan__dataset:plateau-39201-kouchi-shi-2023), [coverage list](https://www.mlit.go.jp/plateau/open-data/)). Two agents found it independently. Kōchi's main cost in the live ranking, no building heights in the toolkit, has an open fix. Licence and download not yet checked.

## Shortlist across all regions

Ranked by what the brief scores: residents in fine-grained zones a design can empty (Hazard-proof, 30), safe ground inside the boundary to rehouse them (everyone stays), 3D data and looks (Flair, 40). "Likely to count" = the agent expects ≥10,000 residents or 5% in the zone; all hypotheses.

| # | City | Residents, area | Likely to count | Safe ground | 3D data | Main risk |
|---|---|---|---|---|---|---|
| 1 | **Kumamoto**, Japan | ~738k, 390 km² | River (Midorikawa, ~1,100 km² catchment), coast (Ariake Sea), liquefaction, landslide, maybe heat | Castle and Takuma terraces, already urban | PLATEAU 2022 | The central Shirakawa is ~480 km², under the 500 km² cut, so river exposure may be thin |
| 2 | **Seattle**, US | 737k, 217 km² land | Coast (gauge <5 km), river (Green–Duwamish ~1,274 km²), liquefaction, landslide | Glacial hills: Capitol Hill, Queen Anne, Beacon Hill | Good OSM heights downtown, King County LiDAR | Flood zones are mostly industrial; residents may fall under 10k |
| 3 | **Shizuoka**, Japan | ~680k, 1,412 km² | River (Abe ~567 km², just over), coast (Suruga Bay), liquefaction (Tōkai/Nankai), landslide | Plenty, some on landslide slopes | PLATEAU 2023 | Abe catchment borderline; 76% of the area is mountain forest |
| 4 | **Antakya**, Türkiye | ~399k (pre-2023), 703 km² | River (Orontes ~23,000 km²), liquefaction, maybe landslide, wildfire, heat | High plateaus north and east | Weak; OSM out of date after the 2023 quake | Population data predates the quake; sensitive topic; Foster + Partners already published a masterplan |
| 5 | **Acapulco**, Mexico | ~780k, ~1,880 km² (unverified) | Coast, river (Papagayo; La Sabana borderline), liquefaction, landslide | Mid-slope terraces, inland plateau | Partial OSM heights | Whether the river layer reaches built Diamante |
| 6 | **Guayaquil**, Ecuador | 2.75M, ~4,830 km² | Coast (if COAST-RP reaches the estuary), river (Guayas ~30,000 km²), liquefaction, maybe heat | Northern and north-western hills | Sparse | Open coast is 60 to 70 km away; huge dataset |
| 7 | **Oakland**, US | 441k, 145 km² land | Coast (gauge ~5 km), liquefaction, landslide, wildfire | Mid-elevation flats | Good | Close to San Francisco in character; no river |
| 8 | **Wakayama**, Japan | ~355k, 209 km² | River (Kinokawa ~1,750 km²), coast, liquefaction, landslide | Izumi foothills, moderate | PLATEAU 2023 | A Kōchi-like delta city; a backup rather than an upgrade |

Kōchi, for comparison, has live numbers: 4 of the 6 worst-case scenarios pass, 65% of residents in the river zone, 12% coastal ([city-candidates.md](city-candidates.md)). No candidate above has been shown to beat that; Kumamoto and Shizuoka are the ones that might, with better safe ground.

## Heat as an extra hazard

Heat counts for the lock but not for the hazard-by-hazard comparison: the whole city is in or out, so a design cannot reduce it. It is a lock and design topic, not Hazard-proof points. No city checked so far reaches it. Candidates where it is likely (current station counts; the toolkit's 28 km model cell can read cooler than a station):

| City | Evidence | Other hazards |
|---|---|---|
| Houston | ~31 days ≥95 °F a year today, rising sharply under high emissions | Coastal (Galveston Bay), river |
| Seville, Córdoba | July highs ~36 to 37 °C | Guadalquivir river flood; Seville likely no coastal station |
| Sacramento | ~23 days ≥100 °F today, record 45 in 2024 | Very large river zone (Natomas ~100k residents), wildfire; no coast |
| Taipei | 61 days ≥35 °C at the station in 2014 | River (behind levees, not modelled), landslide; little safe ground |
| Nagoya, Kyoto, Gifu | 52 to 61 days ≥35 °C in 2025, ~24 in 2020 | Nagoya: Ise Bay coast, river, liquefaction; all on PLATEAU |
| Kumamoto | A month with 26 days ≥35 °C on record | See shortlist |

## Regional runners-up and rejects

- **US and Canada:** Los Angeles (possibly all 6 hazards, but too big to redesign and fly through); Honolulu (best looks, 3 solid hazards, ~28,000 residents in the sea-level exposure area); Portland (river, liquefaction, landslide, wildfire, no coast). Rejected: New Orleans, Miami, Norfolk, Richmond BC (no safe ground), Boston (shaking under 0.1 g), Anchorage, Tacoma, Vancouver
- **Asia-Pacific:** Taipei (many hazards, but the safe ground is the landslide hills); Christchurch (best wildfire story: Port Hills fires 2017 and 2024; weak river, 2D-only buildings); Sendai (coast emptied after 2011). Rejected: Tokushima (no safe ground), Kagoshima, Nagasaki, Kobe (no PLATEAU, short rivers), Napier (under 100k), Marikina, Brisbane, Busan, Padang
- **Latin America:** Viña del Mar (2024 fire burned 34% of the comuna, a 10 m layer; but only 122 km² to rehouse in); Rio de Janeiro (iconic, but huge); San Juan, Puerto Rico (about 3 hazards). Weak: Barranquilla
- **Europe, Middle East, Africa, South Asia:** İzmir as one district, Bayraklı or Karşıyaka (the metropolitan area is 11,891 km², over the limit); Catania (Etna backdrop, counts may be under 10k); Messina (little safe ground); Durban (too big). Rejected: Seville on this slice's frame (only river and heat, PGA ~0.07 g), Rotterdam (no safe ground), Genoa (rivers under 500 km²), Venice, Mumbai, Dhaka, Chennai

## What would settle it

1. Run `find_place` and `check_city` on Kumamoto, Shizuoka and Seattle, then on Antakya and Acapulco. That is about 10 calls. **Seattle done 5 December: passes, 4 of 6 hazards — see [seattle-check.md](seattle-check.md)**
2. For each, check the two make-or-break facts: river residents with the 500 km² catchment rule (Kumamoto, Shizuoka, Seattle), and whether `flood_coast` is modelled at all (the 25 km storm-tide station rule; unknown everywhere, since no agent could read the COAST-RP station list). **Seattle: river flood passes with 11,079; coastal is modelled (station 6.3 km) but holds only 2,872 residents**
3. Check PLATEAU's licence and download for Kōchi, which keeps Kōchi first unless a candidate clearly beats its live numbers
