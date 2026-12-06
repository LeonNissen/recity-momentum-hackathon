# Safe ground per candidate city: who lives in a hazard zone today, and where is room outside

> Written before the Seattle decision of 5 December: current Seattle numbers are in [docs/research/seattle-design.md](seattle-design.md) and [README.md](../../README.md)

Ticket #i10, first version of the benchmark. 5 December 2026, data version `2026-12-02b`. Felix asked "can we benchmark against their geoffrey agent"; the master session proposed "one session computes, for all candidate cities, residents in any-zone union today and hectares + capacity outside all zones. That is the missing number for the city decision (#i2)", and Felix said "go".

**No city is decided here (#i2 is Felix's).** Every order in this page is an order by one measured number.

Re-run: `uv run python tools/citybench.py` (add `--write` for `data/citybench/cities.json` and `table.md`, `--log` for the receipts of our own numbers). Full tables for all 11 cities: [`data/citybench/table.md`](../../data/citybench/table.md).

## What is a receipt and what is ours ([EVID-1])

| Kind | Where from |
|---|---|
| Residents 2025, residents and built m² per hazard zone | `check_city`, one logged call per city; the `call_id` is in the table |
| Union count, clear ground, hectares, density | Counted by us with `tools/citybench.py` on the logged 100 m grids (`export_grid`), logged as own numbers under the keys `<city>.bench.*` (`uv run python tools/calllog.py get kochi.bench.clear_ha`) |
| Slope limit of 15°, "built-up + open ground can take homes" | Our assumptions, no source |
| Share of buildings with a height | [toolkit-data-inventory.md](toolkit-data-inventory.md) (whole city, four cities) and [pangeai-mcp-playground.md](pangeai-mcp-playground.md) (2 km sample, five cities) |

Check that the grid count is the toolkit's own count: for all 11 cities the population band summed gives `check_city`'s residents, and population times `in_zone` gives `check_city`'s residents in the river flood, liquefaction, landslide and wildfire zones, to the resident (table "Check" in `table.md`; test `RealFiles` in `tools/test_citybench.py`). Two known differences: coastal flood where it is partly not modelled (below), and Hamburg, which misses 152 residents on the island of Neuwerk.

## Per hazard, today: the primary rows

The brief scores "hazard by hazard", people and buildings ([challenge-brief.md](../challenge-brief.md)); PangeAI's agent, once it had read the brief's scoring text, said the same and named a single combined total without per-hazard results as a way to lose points (reported by the session on #i34, `docs/research/geoffrey-interview.md` when pushed; the product agent's statement, not the judges' confirmed procedure). So this table comes first. Residents in the zone, share of the city, built surface in the zone in km². All from `check_city`.

| City | Residents | River flood | Coastal flood | Liquefaction | Landslide | Wildfire | Heat (days above 35 °C) | `call_id` |
|---|---|---|---|---|---|---|---|---|
| Kōchi | 293,207 | 190,122 (65%), 17.1 | 35,446 (12%), 3.6 | 190,798 (65%), 16.7 | 127,374 (43%), 13.1 | 228,003 (78%), 20.6 | 0 | `6c2976cefa52c228` |
| San Francisco | 832,183 | 43 (0%), 0.0 | 2,292 (0%), 1.1 | 92,675 (11%), 5.0 | 318,480 (38%), 13.4 | 86,158 (10%), 3.2 | 0 | `8be3bdb7e45f69b1` |
| Lisbon | 584,017 | 7,144 (1%), 1.1 | 249 (0%), 0.5; **35% of residents not modelled** | 8,851 (2%), 0.3 | 173,895 (30%), 4.4 | 238,237 (41%), 7.6 | 0 | `b8dad2fe8c8d6a78` |
| Hamburg | 1,804,556 | 289,234 (16%), 27.3 | 141; **100% of residents not modelled** | 0 | 1,377 (0%), 0.1 | 1,133,230 (63%), 72.9 | 0 | `24a51e0e543a4348` |
| Rotterdam | 407,167 | 198,484 (49%), 14.0 | 153,037 (38%), 11.1; **49% of residents not modelled** | 0 | 0 | 128,349 (32%), 9.4 | 0 | `e1d4879133584f73` |
| Miami | 458,585 | 2,799 (1%), 0.2 | 42,273 (9%), 2.9 | 0 | 0 | 114 (0%), 0.1 | 458,585 (100%), 29.9 | `a1810bfd3a82a778` |
| New Orleans | 368,943 | 364,152 (99%), 47.7 | 18,024 (5%), 3.4; **95% of residents not modelled** | 0 | 1,816 (0%), 0.1 | 105,298 (29%), 16.6 | 368,943 (100%), 49.2 | `4d5d8a5248f48299` |
| Charleston | 145,402 | 9,039 (6%), 2.1 | 45,510 (31%), 7.8 | 119,920 (82%), 16.6 | 0 | 126,014 (87%), 18.5 | 145,402 (100%), 20.5 | `09d365f4d7450b29` |
| Norfolk | 251,383 | 18,197 (7%), 2.5 | 67,232 (27%), 9.4 | 0 | 0 | 13,686 (5%), 2.0 | 251,383 (100%), 29.1 | `902b5a54056a6027` |
| Honolulu | 438,882 | 0 | 59,521 (14%), 5.4 | 61,116 (14%), 4.4 | 165,304 (38%), 13.5 | 333,306 (76%), 20.3 | 0 | `1aaf7b267d6b8c23` |
| Portland | 694,210 | 56,699 (8%), 20.5 | **not modelled** | 108,670 (16%), 20.9 | 77,828 (11%), 7.7 | 262,656 (38%), 30.0 | 0 | `f0126a48804d4e6c` |

**Heat stands apart.** In Miami, New Orleans, Charleston and Norfolk every resident is in the heat zone, and `check_city` marks the comparison "no, city-wide": no move inside the city changes it. It is listed, never added to the union. In the other seven cities the heat zone is empty.

**Liquefaction counts 0** in five cities because the zone also needs 0.1 g of shaking; shaking itself is compared "via liquefaction" and has no row of its own.

## The union of the five zones, and the ground outside all of them

Extra to the per-hazard rows: PangeAI's agent, asked in general terms, named the net reduction of residents in the union of all zones as a main metric, a resident in two zones counted once, and a destination that must lie outside every zone ([pangeai-mcp-playground.md](pangeai-mcp-playground.md), "Geoffrey, the judge's agent"). Which rule scores is not confirmed.

Our count on the 100 m grid, five zones: river flood, coastal flood, liquefaction, landslide, wildfire.

| City | Residents in the union today | On cells clear of all five | No zone seen, but a hazard not modelled | Clear ground, ha | Of it built-up + open | Of it tree cover | Of it steep, protected or water | Density needed to house everyone on the built-up + open part, residents/ha | Today: residents per built-up ha, city-wide | Today: densest 1% of cells |
|---|---|---|---|---|---|---|---|---|---|---|
| Kōchi | 291,345 to 291,658 (99%) | 383 (0%) | 174 (0%) | 16 | 14 | 1 | 1 | 20,468 | 48 | 95 |
| San Francisco | 433,374 to 433,777 (52%) | 366,622 (44%) | 5,162 (1%) | 3,777 | 3,447 | 291 | 39 | 241 | 94 | 439 |
| Lisbon | 363,593 to 363,892 (62%) | 55,925 (10%) | 148,897 (25%) | 491 | 431 | 46 | 14 | 1,355 | 107 | 475 |
| Hamburg | 1,259,222 to 1,260,840 (70%) | 0 | 490,720 (27%) | 0 | 0 | 0 | 0 | no clear ground | 102 | 162 |
| Rotterdam | 293,282 to 295,093 (72%) | 17,108 (4%) | 51,662 (13%) | 217 | 175 | 42 | 1 | 2,329 | 68 | 149 |
| Miami | 43,309 to 44,610 (9%) | 360,279 (79%) | 11,339 (2%) | 7,345 | 5,695 | 1,616 | 34 | 81 | 66 | 338 |
| New Orleans | 365,822 to 365,868 (99%) | 0 | 759 (0%) | 6 | 4 | 2 | 0 | 87,847 | 33 | 120 |
| Charleston | 140,528 to 140,755 (97%) | 2,958 (2%) | 0 | 1,337 | 71 | 619 | 647 | 2,058 | 40 | 88 |
| Norfolk | 78,752 to 82,780 (31%) | 125,483 (50%) | 1,268 (1%) | 5,075 | 2,667 | 2,403 | 5 | 94 | 41 | 134 |
| Honolulu | 383,680 to 384,802 (87%) | 40,441 (9%) | 122 (0%) | 648 | 590 | 54 | 4 | 744 | 60 | 382 |
| Portland | 342,874 to 343,195 (49%) | 0 | 340,549 (49%) | 0 | 0 | 0 | 0 | no clear ground | 54 | 139 |

How to read it:

- **The union is a range** because inside one 100 m cell the overlap of two zones is not known: the low end takes the largest share per cell, the high end adds the shares up to the whole cell. The two ends differ by under 2% of residents everywhere
- **Clear** means: all five hazards have data in the cell and none is present (share at most 0.001). Residents in the union, on clear cells and on not-modelled cells do not add up to the city: the rest lives on cells touched by a zone, in the part of the cell outside it
- **Not modelled is never counted as safe.** The third column holds residents on cells where no zone is seen but at least one of the five hazards has no data. In Hamburg and Portland that is every such cell, because coastal flood is not modelled anywhere in the city (nearest storm-tide station further than 25 km); in Lisbon and Rotterdam it is a quarter and an eighth of residents. That ground holds 4,585 built-up + open hectares in Hamburg, 4,695 in Portland, 2,048 in Lisbon, 850 in Rotterdam: possibly safe, not shown to be. `check_city` itself counts unknown as outside the zone, so the judges' tool would show these residents as not exposed; we do not rely on that
- **Density needed** puts every resident of the city on the clear built-up + open ground, the strictest reading (everyone outside every zone, green land untouched). Compare it with the two "today" columns of the same city

**Which cities have real safe ground under the union rule, by the numbers:**

- **Room at a density the city already has:** Miami (needed 81 per hectare, the city's built-up land holds 66 today, 79% of residents already on clear cells), Norfolk (94 against 41, half of residents on clear cells), San Francisco (241 against 94; its densest cells hold 439)
- **Some clear ground, too little for everyone:** Honolulu (744 per hectare needed), Lisbon (1,355), Charleston (2,058; half of its clear ground is protected and most of the rest is tree cover), Rotterdam (2,329)
- **Practically none:** Kōchi (16 hectares), New Orleans (6 hectares)
- **Cannot be shown:** Hamburg and Portland, no cell with all five hazards modelled

What a redesign could reach at best, union rule: the union can go to zero only in the first group. In the second group the best case is bounded by what the clear ground can hold at a stated density cap; in Kōchi and New Orleans the union stays near 99% whatever is built, so a design there has to answer hazards in place (which the toolkit does not count: no defences).

### The same without the wildfire zone

Wildfire (the wildland-urban interface, 10 m source) is the widest zone in most cities. If the team treats it as answered in place (fuel breaks, building rules) and counts the other four:

| City | Residents in the union, at least | On clear cells | Clear ha | Of it built-up + open | Density needed there |
|---|---|---|---|---|---|
| Kōchi | 275,340 (94%) | 10,203 (3%) | 331 | 202 | 1,453 |
| San Francisco | 386,866 (46%) | 412,186 (50%) | 4,677 | 4,014 | 207 |
| Lisbon | 189,541 (32%) | 220,298 (38%) | 2,801 | 1,927 | 303 |
| Hamburg | 290,609 (16%) | 0 | 0 | 0 | no clear ground |
| Rotterdam | 290,500 (71%) | 17,133 (4%) | 266 | 197 | 2,062 |
| Miami | 43,204 (9%) | 360,469 (79%) | 7,373 | 5,702 | 80 |
| New Orleans | 364,578 (99%) | 0 | 8 | 6 | 62,232 |
| Charleston | 126,975 (87%) | 10,508 (7%) | 3,500 | 477 | 305 |
| Norfolk | 71,486 (28%) | 131,507 (52%) | 6,041 | 3,110 | 81 |
| Honolulu | 254,135 (58%) | 153,980 (35%) | 2,544 | 2,188 | 201 |
| Portland | 200,962 (29%) | 0 | 0 | 0 | no clear ground |

Lisbon, Honolulu and Charleston move into reach (about 200 to 300 per hectare); Kōchi, Rotterdam and New Orleans do not. Kōchi's 331 hectares is the earlier "412 hectares" of the playground page: that count was in cells, and a cell at Kōchi's latitude is 0.83 hectares.

## Hazard by hazard: room outside one zone at a time

Under the brief's rule each hazard is compared on its own. Buildable ground outside that one zone (flat enough, not protected, not water) and the density needed to house every resident on its built-up + open part:

| City | River flood | Coastal flood | Liquefaction | Landslide | Wildfire |
|---|---|---|---|---|---|
| Kōchi | 3,737 ha, 166/ha | 8,035 ha, 52/ha | 4,451 ha, 108/ha | 4,616 ha, 70/ha | 2,587 ha, 147/ha |
| San Francisco | 10,696 ha, 89/ha | 9,881 ha, 97/ha | 8,552 ha, 113/ha | 6,424 ha, 145/ha | 9,165 ha, 101/ha |
| Lisbon | 6,988 ha, 99/ha | 3,801 ha, 184/ha | 7,245 ha, 95/ha | 5,718 ha, 119/ha | 4,249 ha, 155/ha |
| Hamburg | 39,778 ha, 112/ha | not modelled | 63,671 ha, 53/ha | 63,724 ha, 53/ha | 13,994 ha, 200/ha |
| Rotterdam | 3,381 ha, 155/ha | 271 ha, 2,035/ha | 11,521 ha, 49/ha | 11,521 ha, 49/ha | 5,649 ha, 92/ha |
| Miami | 9,146 ha, 63/ha | 7,620 ha, 78/ha | 8,679 ha, 66/ha | 9,361 ha, 61/ha | 9,165 ha, 62/ha |
| New Orleans | 217 ha, 1,831/ha | 54 ha, 19,800/ha | 25,052 ha, 21/ha | 25,309 ha, 20/ha | 13,655 ha, 36/ha |
| Charleston | 16,948 ha, 29/ha | 11,590 ha, 59/ha | 4,288 ha, 142/ha | 21,304 ha, 23/ha | 4,632 ha, 163/ha |
| Norfolk | 11,150 ha, 38/ha | 6,226 ha, 79/ha | 13,444 ha, 31/ha | 13,835 ha, 30/ha | 11,042 ha, 36/ha |
| Honolulu | 11,415 ha, 46/ha | 7,581 ha, 75/ha | 8,302 ha, 67/ha | 6,220 ha, 76/ha | 3,835 ha, 127/ha |
| Portland | 20,859 ha, 84/ha | not modelled | 20,828 ha, 79/ha | 25,992 ha, 49/ha | 15,644 ha, 81/ha |

What a redesign could reach at best, hazard-by-hazard rule: every single zone can be emptied at under 200 residents per hectare in every city, except river flood in New Orleans, coastal flood in Rotterdam and New Orleans, and coastal flood in Hamburg and Portland where it cannot be counted at all. That is the best case for one hazard taken alone. Emptying two zones at once needs ground outside both, which is what the union table measures: Kōchi can leave the river flood zone at 166 per hectare, but the ground it would move to is mostly landslide or wildfire zone, and a move from one zone into another shows up as a rise in that hazard's row.

## What is not modelled

| City | Hazards with gaps | Residents on a cell where any of the five has no data | Area |
|---|---|---|---|
| Kōchi | liquefaction, landslide | 1% | 14% |
| San Francisco | liquefaction, landslide | 1% | 68% (mostly water inside the boundary) |
| Lisbon | coastal flood, liquefaction | 34% | 41% |
| Hamburg | coastal flood everywhere; liquefaction, landslide in parts | 100% | 100% |
| Rotterdam | coastal flood | 46% | 39% |
| Miami | liquefaction, landslide | 5% | 36% |
| New Orleans | coastal flood, liquefaction, landslide | 94% | 70% |
| Charleston | liquefaction, landslide | 2% | 7% |
| Norfolk | liquefaction, landslide | 3% | 11% |
| Honolulu | liquefaction, landslide | 1% | 5% |
| Portland | coastal flood everywhere | 100% | 100% |

Not in the toolkit at all, for any city: tsunami, defences (dikes, walls, levees), a building-height grid. Share of buildings with a height: San Francisco 96%, Hamburg 38%, Lisbon 16%, Kōchi 0.2% (whole city); Miami 86%, Charleston 82%, Norfolk 76%, New Orleans 71%, Rotterdam 5% (2 km sample); Honolulu and Portland not sampled.

## Method

1. **Inputs.** Per city one `export_grid` at 100 m by boundary ref with `flood_river`, `flood_coast`, `quake_pga`, `liquefaction`, `landslide`, `wildfire`, `hot_days`, `population`, `built_surface`, and one or two more with `slope` and `land_cover`; `export_features` for `protected_areas`; `check_city` for the reference numbers. The `call_id` of every file is in `CITIES` at the top of `tools/citybench.py` and per city in `data/citybench/cities.json`. Seven cities were fetched for this ticket (Rotterdam, Miami, New Orleans, Charleston, Norfolk, Honolulu, Portland), 14 grids and 6 protected-area files
2. **Per hazard.** Residents in a zone = population band times the hazard's `in_zone` band, summed; built m² the same with `built_surface`. `flood_coast` has no `in_zone` band: its own band is the share of the cell's known points in the zone, so where the coast is partly not modelled our count is higher than `check_city`'s (Rotterdam 163,311 against 153,037, New Orleans 20,685 against 18,024, Lisbon 406 against 249). The per-hazard table above uses `check_city`'s numbers
3. **Union.** Per cell the largest share across the five zones (low end) and the sum capped at 1 (high end), times population
4. **Clear ground.** Cells where all five bands have a value and all are at most 0.001. A cell with a missing band and no zone goes to "not modelled"
5. **What can take homes.** Of the clear cells: not steeper than 15° (assumption), not inside a protected area (cell centre inside a polygon of the toolkit's `protected_areas`, from Overture and OpenStreetMap), not water, wetland or mangrove (ESA WorldCover share of the cell). The rest is split by land cover into built-up, open (grassland, cropland, bare, shrubland) and tree cover. The density columns use built-up + open, because the brief's lock says green land must not shrink; `cities.json` also has the figure with tree cover included
6. **Hectares** are true ground area: a grid cell is 100 m north to south and 100 m times the cosine of the latitude east to west (0.83 ha in Kōchi, 0.59 ha in Hamburg). Cells on the boundary's edge are counted whole, so areas are slightly high; residents are not affected (the toolkit counts only the part inside)
7. **Hamburg.** The boundary includes the island of Neuwerk, 100 km to the west, and `export_grid` refuses it at 100 m (`too_many_cells`, 2,474 x 705 cells; this settles the open hypothesis in [toolkit-data-inventory.md](toolkit-data-inventory.md)). The hazard grids are a box; the city is cut out of it with six population grids, one per piece of the boundary that `export_features` had returned as children. Their sum is 1,804,555 residents, `check_city` says 1,804,556; 152 of them live on Neuwerk, outside the box

## Limits

- The liquefaction and landslide zones come from 1 km sources and the heat layer from 28 km cells: "clear" at 100 m is only as fine as the coarsest layer
- Today's density per built-up hectare divides all residents by WorldCover's built-up area, which includes roads, industry and harbours; it is a yardstick for the same city, not a planning norm
- Protected areas are as complete as OpenStreetMap: 0 in Kōchi and Rotterdam does not prove there are none
- No building count per zone yet (only built m²): that is #i15
- A density cap for new housing is not set; the "needed" column says what would be required, not what is acceptable

## Open for Felix

1. **Which count scores**, hazard by hazard or the union: both are in this page; the organisers have not confirmed either beyond the brief's "hazard by hazard". Worth one question in the organiser chat
2. **Is the wildfire zone a zone people must leave**, or one answered in place? It decides whether Lisbon, Honolulu and Charleston have room (tables above)
3. **Does a hazard without data count as safe?** `check_city` treats it so; this page does not. It decides how Hamburg, Portland, Lisbon and Rotterdam look
4. **A density cap** for new homes on clear ground, to turn "needed density" into "residents still in a zone after the redesign"
5. The city itself (#i2)
