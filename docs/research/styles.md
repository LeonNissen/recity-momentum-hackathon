# City styles and the designer loop: what Kōchi looks like under four ways of re-housing it

> Written before the Seattle decision of 5 December: current Seattle numbers are in [docs/research/seattle-design.md](seattle-design.md) and [README.md](../../README.md)

Ticket #i53, 5 December 2026, session momentum-resilient-city-03 with Leon. Kōchi is the test city; **no city and no style is decided here**: which style the twin and the film show is a product decision for the team ([AUTO-2]). This page gives the numbers and a recommendation.

**The city is Seattle since 5 December evening: its styles, with a different result (density is not the lever there, and the garden city does not fit), are in [seattle-design.md](seattle-design.md).** This page stays as the method and the Kōchi comparison.

Re-run: `uv run python tools/designer.py` (table), `--write` for `data/styles/`, `--maps` for the picture below, `--log` for the receipts (`kochi.styles.<style>.*`). A new style is one entry in `tools/styles.json`.

![Kōchi under four styles](img/styles-kochi.png)

New blocks coloured by storeys (orange 4, red 6); emptied land dark green forest, blue wetland, light green park; black the railway lines; cyan the 1-in-500-year river flood.

## The loop

```
styles.json ──▶ rehousing.py (rules v2) ──▶ scorecard.py ──▶ heights, land use ──▶ table, map, GeoJSON
     ▲                                                                                     │
     └──────────── the designer reads the table and the map, changes or adds a style ◀─────┘
```

One run of all four styles takes about 20 seconds and makes no server call. The designer can be a person or Claude. This page is one turn of that loop: three styles from the research, then a fourth that combines the best of two.

Every style keeps the same locks as #i54: everyone stays, no hazard row rises for residents or built m², residents within 500 m of a railway line do not fall, new homes only outside both flood zones. New in this ticket, for all styles: **new districts grow from the edge of today's town**, within 300 m of a cell with at least 20 residents today. Without it the solver opened an isolated block in the hills north of the city. With it that block and 191 other far cells are gone, at a cost of about ten points of the coastal-flood reduction (cap 150: −83% → −73%).

## The styles

| Style | Density cap, per ha of new homes ground | Blocks | New ground kept as trees | Emptied land becomes | Benchmark |
|---|---|---|---|---|---|
| Garden city | 130 | 4 storeys, 30% site coverage | 30% | forest | Freiburg Vauban 125 to 135 p/ha; Pattern Language's four-storey limit; 3-30-300 canopy |
| Sponge city | 200 | 4 to 5 storeys, 40% | 10% | flood land wetland, dry land park | UN-Habitat 150 to 600 p/ha; London Plan 4 to 5 storeys; Rotterdam, Copenhagen, Nijmegen |
| Compact city | 350 | 6 to 8 storeys, 50% | 0% | park | Barcelona Eixample about 360 p/ha gross with 6 to 8 storeys |
| **Compact sponge city** | 350 | 6 to 8 storeys, 50% | 10% | flood land wetland, dry land park | the loop's combination of the two rows above |

Benchmarks with their sources: [city-design-principles.md](city-design-principles.md) and [rehousing-verification.md](rehousing-verification.md).

**Storeys** come from the same arithmetic as the capacity check in city-design-principles.md: floor area = residents × 40 m² per person (Japan, an assumption of `tools/energy_constants.json`, #i47); footprint = buildable ground × (1 − trees kept) × 0.5 for homes (the rest streets and squares) × site coverage. At its cap each style lands on its benchmark's height: garden 3.5 → 4, sponge 4, compact 5.6 → 6 storeys; a test checks it for every style.

## Result

Our own model on toolkit data, `data/styles/kochi.md`.

| | Today | Garden | Sponge | Compact | **Compact sponge** |
|---|---|---|---|---|---|
| Storeys of the new blocks | | 4 | 4 | 6 | **6** |
| New homes ground, ha | | 680 | 741 | 517 | **474** |
| Residents moved | 0 | 47,291 | 106,107 | 156,290 | **140,573** |
| Mean move, km; movers within 3 km | | 2.5; 61% | 2.1; 69% | 2.7; 57% | **2.8; 56%** |
| River flood | 190,122 | −21% | −46% | −62% | **−59%** |
| Coastal flood | 35,446 | −53% | −81% | −97% | **−96%** |
| Liquefaction | 190,798 | −14% | −26% | −27% | **−28%** |
| Landslide | 127,374 | −4% | −8% | −48% | **−39%** |
| Wildfire | 228,003 | 0% | 0% | 0% | **0%** |
| Largest rise of any row, residents or built m² | | 0.0 | 0.0 | 0.0 | **0.0** |
| Rooftop solar outside both flood zones, MWp | 623 | 945 | 1,271 | 1,515 | **1,468** |
| Battery for a 72 h grid cut, MWh | 792 | 754 | 723 | 710 | **713** |
| Built land given back, ha (in a flood zone) | | 567 (473) | 1,126 (917) | 1,637 (1,186) | **1,476 (1,132)** |
| Residents within 300 m of green | 62% | 83% | 92% | 93% | **93%** |
| Residents within 500 m of a railway line | 38% | 38% | 38% | 38% | **38%** |

What the comparison says:

1. **Density buys hazard reduction.** From garden to compact the river-flood row goes from −21% to −62% and landslide from −4% to −48%, because denser blocks fit more people on the little dry, flat ground Kōchi has. The price is people moved: 47,000 against 156,000
2. **Garden is pleasant and weak on the score.** Four storeys among trees moves a sixth of the city and leaves four in five flood residents where they are. Its green access (83%) is understated: the trees kept inside the new blocks do not count as "green within 300 m" under the scorecard's rule (a cell half under tree cover)
3. **Sponge moves people the shortest way** (2.1 km, 69% within 3 km) and gives the film its scene: the emptied flood plain is wetland that fills when the worst case is switched on
4. **What emptied land becomes is free.** It changes no hazard row, so it can follow the story: compact sponge keeps nearly all of compact's reduction and takes sponge's wetland

## A measure for every emptied cell (#i77)

Emptied land was one or two uses per style (wetland, park, forest). Since 5 December each emptied cell also carries the measure of the hazard it was emptied for, from the table `_shared.measures` in `tools/styles.json`. Generalised from the placement rules of Anna Hinge's Marina thesis ([sea-the-change-thesis.md](sea-the-change-thesis.md)) and rules 5 and 6 of [city-lessons.md](city-lessons.md).

| Emptied for | Measure | What it does | Seattle, ha of built land (compact sponge) | Kōchi, ha (compact sponge) |
|---|---|---|---|---|
| flood river | wetland and pond chain | Flood plain as wetland with a chain of ponds that fills when the river rises | 139 | 872 |
| flood coast | tidal marsh | Marsh that takes the storm tide and its waves; the first row can be opened to the sea later | 27 | 81 |
| liquefaction | groundwater canals and ponds | Open canals and ponds that hold the groundwater down in old fill | 398 | 212 |
| liquefaction at the water | salt marsh | Liquefiable fill that the coastal flood also reaches: a salt marsh at the water's edge | 5 | 75 |
| landslide | root forest with terraces | Forest whose roots hold the slope, with terraces and trails | 876 | 230 |
| wildfire | firebreak orchard and meadow | Low, watered planting between the wild vegetation and the homes | 42 | 7 |
| no zone reaches half the cell | the style's own use | park, wetland or forest as before | park 60 | park 0 |

- **Rule (ours).** The hazard with the largest share of the 100 m cell names the measure, if that share is at least 0.5; equal shares go to the earlier of coastal flood, river flood, liquefaction, landslide, wildfire. Liquefiable ground that the coastal flood also touches becomes salt marsh (Seattle: the Duwamish mouth and SoDo, 5 ha).
- **No groundwater layer.** The thesis places ponds and canals by groundwater depth (0 to 0.5 m: pond; 1 to 2 m: canal). The toolkit's `list_layers` for Seattle returns 11 layers (floods, sea level, storm tide, landslide, liquefaction, quake, wildfire, hot days) and none for groundwater (call `a453cb4bd9b84973`). Liquefiable ground stands in for shallow groundwater; canal versus pond is not decided per cell.
- **No hazard row changes.** The toolkit's maps do not count a marsh or a forest, so the measure adds nothing to Hazard-proof. It is material for Sustainable and Flair, and for #i96 (land carbon) and #i84 (the Duwamish estuary showpiece).
- **Where it shows.** `data/styles/<city>-<style>.geojson`: emptied cells keep `kind` (park, wetland, forest) and gain `measure` and `emptied_for`. `data/styles/<city>.json` and `.md`: hectares per measure. `docs/design/<city>/<style>.md`: decision "Each emptied zone gets its own cure", with sources. Receipt keys `<city>.styles.<style>.measure.*` and `<city>.why.<style>.measure_*`.
- **Salt marsh is placed by zone only.** Anna Hinge (5 December, [sea-the-change-thesis.md](sea-the-change-thesis.md), answers): a salt marsh needs a flat slope, shallow water and sediment supply. The rule here does not test slope or shoreline, so the salt-marsh cells are candidates, not sites; the terrain check is open (#i74 gives 20 m terrain). She confirms the groundwater rules carry over to Seattle's liquefaction areas, and names Watson 2023 for Duwamish groundwater (abstract, not checked by us).
- **Not done.** The twin still colours by `kind` (#i56); the measures are not drawn as shapes (ponds, canals, terraces); no cost and no carbon per measure.

## Recommendation (for the team to decide)

**Compact sponge city**, for three reasons in the order of the scoring:

- Hazard-proof (30): it is within three points of the best style on every row (river flood −59% against −62%, landslide −39% against −48%) and far ahead of sponge and garden
- Flair (40): six-storey perimeter blocks along the railway, and a flood plain that turns into wetland, are the two pictures the fly-through needs: dense, admired mid-rise (Eixample) and water filling where people used to live
- Smart and Sustainable: the most rooftop solar on dry roofs after compact, the battery shrinks, 1,476 ha of built land go back to wetland and park

Against it: 140,573 residents move, almost half the city, a mean 2.8 km. The brief allows it ("unlimited money"); whether it reads as a utopia or as an upheaval is a judgement for the team. Sponge is the gentler alternative: 106,107 moved, shortest moves, at about 13 points less river-flood reduction.

## Files

| File | What |
|---|---|
| `tools/styles.json` | The styles and the shared settings, each value with its benchmark or the label `assumption` |
| `data/styles/kochi.json`, `kochi.md` | The comparison, every number of every style |
| `data/styles/kochi-<style>.geojson` | For the twin: one 100 m polygon per new-homes cell (`residents`, `residents_today`, `floors`, `height_m`) and per emptied cell (`kind`: wetland, park or forest; `built_m2_freed`; `flood_share`) |
| `docs/research/img/styles-kochi.png` | The map above |

## Limits

- **Cells, not buildings.** Heights are per 100 m cell and say how tall the blocks must be on average, not where each building stands. Drawing them as blocks in the twin is a follow-up ticket
- **40 m² per person** is an assumption (#i47); at Vienna's 35 m² every style needs 12% less floor. Where a person has more floor (United States 62.4 m²) the designer lowers a style's cap until its blocks fit its height limit (`fit_height_limit`); Kōchi's caps stand
- **The edge rule's 300 m and 20 residents** are assumptions; 500 m gives the same picture, 1,000 m lets 51 far cells back in
- **Green access counts tree cover and new parks, not trees inside new blocks**, which undercounts the garden city
- The styles are four points in a continuous space; the loop can search between them (cap, coverage, green reserve) once the team has said what matters most
