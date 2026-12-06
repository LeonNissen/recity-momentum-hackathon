# Seattle: live check against the locks

Live toolkit numbers for Seattle, run on 5 December 2026 (evening PT) at Florian's request, for the city decision (#i2). Seattle was row 2 of the wide shortlist ([city-candidates-wide.md](city-candidates-wide.md)) but had no toolkit numbers until now. Every number below has a receipt; the calls are logged under `seattle.*` in the tool-call log ([tools/README.md](../../tools/README.md)).

**Update, 5 December late evening:** while this check ran, the team chose Seattle — the pick and its reasons are in [city-pick.md](city-pick.md), the design in [seattle-design.md](seattle-design.md). This doc stays as the independent lock check with its own two receipts.

## The calls

| Call | Arguments | Receipt (`call_id`) | Data version |
|---|---|---|---|
| `find_place` | `name=Seattle, country=US` | `628e91e1a3a9bde0` | 2026-12-02b |
| `check_city` | `boundary_ref=c5eb1ec14f218590` | `91365d9e4bb2bf67` | 2026-12-02b |

`find_place` returns the city of Seattle, King County, Washington, at admin level 8: 373.4 km², boundary ref `c5eb1ec14f218590`.

## Verdict: Seattle passes the locks

- **Residents 2025: 709,946** — passes the 100,000 lock
- **Hazards at threshold: 4 of 6** — the lock needs 2; Seattle passes

## Per hazard (residents in the worst-case zone)

| Hazard | Residents in zone | Built m² in zone | Zone share of area | Passes | Note |
|---|---|---|---|---|---|
| `landslide` | 149,575 | 12.55 M | 20.0% | yes | not modelled for 0.01% of residents |
| `liquefaction` | 81,020 | 9.61 M | 10.6% | yes | not modelled for 3.2% of residents |
| `wildfire` | 15,836 | 1.65 M | 5.0% | yes | |
| `flood_river` | 11,079 | 6.63 M | 6.6% | yes | just over the 10,000 threshold |
| `quake_pga` | 709,946 (city-wide) | 54.09 M | 99.97% | yes | comparison "via liquefaction", so it counts once with liquefaction |
| `flood_coast` | 2,872 | 1.94 M | 32.9% | no | **modelled** (storm-tide station 6.3 km, sea-level point 5.6 km); storm tide 2.54 m + sea-level rise 0.98 m = level 3.52 m; the 32.9% zone share counts the sea surface |
| `hot_days` | 0 | 0 | 0 | no | Seattle stays under 30 days above 35 °C |

Land today: 10,666 ha green, 823,118 t biomass carbon (soil carbon: no value).

## What this settles from the wide shortlist

1. **"Flood zones are mostly industrial; residents may fall under 10k"** — half right. Coastal flood holds only 2,872 residents and does not pass. But river flood (Green–Duwamish) holds 11,079 — over the 10,000 line by about 1,000 people, close enough that a boundary tweak could flip it
2. **"Whether `flood_coast` is modelled at all (the 25 km storm-tide station rule)"** — it is modelled: the station is 6.3 km away, `unmodelled_resident_share` is 0. Coastal flood simply fails on residents, not on coverage
3. **The hazard profile is seismic, not flood.** The strong hazards are landslide (149,575), liquefaction (81,020) and city-wide shaking, plus wildfire (15,836). A Seattle design is an earthquake-and-landslide story with a river-flood side plot, not the flood story Kōchi would be
4. **Safe ground matches the desk note**: the glacial hills (Capitol Hill, Queen Anne, Beacon Hill) sit outside the liquefaction and flood zones — the re-housing direction is uphill, same as the desk guess

## Consequences for #i2

- Seattle is **eligible** and gives four counted hazards, the maximum seen so far (Kōchi, San Francisco, Lisbon, Hamburg counts are in [city-candidates.md](city-candidates.md))
- Trade-off against Kōchi: Seattle has no PLATEAU 3D dataset (Japan only); the twin would stand on OSM/Overture heights (good downtown, per the wide shortlist), GlobalBuildingAtlas (CC BY-NC) and USGS/King County LiDAR terrain. Height coverage inside 1 km of the centre should be measured before deciding, the same way `pangeai-mcp.md` reports it for the four current candidates (San Francisco 94%)
- `flood_river` at 11,079 is fragile: a judge re-running with a slightly different boundary could see it drop under 10,000. The safe passing set is landslide + liquefaction (+ quake), with wildfire and river flood as buffer
- The decision itself is a human's ([AUTO-2]); this doc only adds the live numbers

## Not yet done for Seattle

- `export_features` (buildings with height coverage, infrastructure) and `export_grid` (100 m hazard and population rasters): the twin data build (`make twin-data`) covers the four current candidates only
- The 25 km-rule question is settled for Seattle, still open elsewhere ([pangeai-mcp-playground.md](pangeai-mcp-playground.md))
