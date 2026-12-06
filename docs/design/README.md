# Why each measure: design rationale per city

One folder per city, one file per style: `docs/design/<city>/<style>.md`. Each file takes the plan of `tools/designer.py` apart into decisions (leave the zone most residents leave, what emptied land becomes, grow from the old town, rail access, block height, roofs, no new danger, stress test, trees kept, historic districts, those who stay, what is not solved). For each decision it gives:

- **What** we do and **why**: the principle and the source behind it
- the criterion it scores (Hazard-proof, Smart, Sustainable, Flair)
- the numbers **today**, in the **plan**, and **without** the rule: the same plan solved again with that one rule switched off. That column shows the rule is doing work. Kōchi, compact sponge: without the rail rule, 24% of residents live near a railway instead of 38%; without the flood rule, 75,450 new residents would arrive in a flood zone instead of 0. Seattle, compact sponge: without the rail rule 30.3% instead of 31.8%, without the edge rule 39 new-home cells far from town; the flood rule changes nothing there
- a caption of at most seven words and a camera position (the densest matching district) for the film

The same content is machine-readable in `data/design/<city>/<style>.json` for the film and the twin. Every number there is `{"value", "unit", "receipt"}`, and `make check` verifies each receipt against the call log.

**Whenever a city's plan changes, regenerate it** (#i57, #i64):

```bash
uv run python tools/rationale.py --city <key> --write --log
uv run python tools/stress.py --city <key> --write --log     # <city>/stress-test.md
```

Which style the film tells is a team decision; [research/seattle-design.md](../research/seattle-design.md) recommends the compact sponge city for Seattle, as [research/styles.md](../research/styles.md) did for Kōchi.

## Stress test (#i64)

`<city>/stress-test.md` counts each style's plan one tier beyond the worst case: one cell (100 m) around the flood and wildfire zones, the whole cell where the river flood touches it, and the next class down of the liquefaction and landslide maps. The tiers are our own widening of the toolkit's zones, not a second hazard map. Each rationale carries the result as a decision ("Still dry at the next level", or where the plan is thin).

Seattle: the margin rule is on since 5 December about 21:30 PT (`margin_cells` 1 under `by_city` in `tools/styles.json`; [decisions.md](../decisions.md)), so in every Seattle style 0 arriving residents land within 100 m of the flood or the wildfire edge. Before the rule, compact sponge placed 17,733 there at the flood edge and 6,394 at the wildfire edge. Cost in compact sponge: mean move 0.46 instead of 0.42 km. Kōchi's plans keep the rule off. One class lower, liquefaction and landslide cover 79% and 92% of Seattle's residents today (1,890 and 1,869 of 11,469 ha of built-up + open ground lie outside): no plan inside the boundary avoids that tier.

| City | Styles |
|---|---|
| **Seattle** (the team's city) | [garden](seattle/garden.md), [sponge](seattle/sponge.md), [compact](seattle/compact.md), [compact sponge](seattle/compact_sponge.md); [stress test](seattle/stress-test.md) |
| Kōchi | [garden](kochi/garden.md), [sponge](kochi/sponge.md), [compact](kochi/compact.md), [compact sponge](kochi/compact_sponge.md); [stress test](kochi/stress-test.md) |

**Server check** (#i63): [seattle/server-check.md](seattle/server-check.md) asks the toolkit's `read_sites` about 20 new-home cells of Seattle's compact sponge style, one receipt per cell (sent again after the plan rules of 5 December about 21:30 PT changed the cells). 20 of 20 lie in no flood, landslide, liquefaction or wildfire zone. It is a sample, and it checks the ground, not the resident counts; made by `tools/server_check.py`, cited by the decision "no one moved into new danger". After a plan change the cells differ and the check must be sent again ([tools/README.md](../../tools/README.md)).

**Heritage rule** (#i76): [seattle/heritage.md](seattle/heritage.md). The buildings of Seattle's eight historic districts (city open data) stay and take no new homes; their residents who live in a zone move like everyone else (7,782 of 9,651 in compact sponge). Without the rule the compact sponge plan clears 174 district cells of their buildings. Each district gets keep, keep and retrofit, or raise. The cost is in the buildings rows: 679,033 m² of built surface stay in the districts instead of 359,379 m², 141,526 m² of it more in the landslide zone and 163,029 m² more on liquefiable ground; the residents rows are the same as without the rule. Made by `tools/heritage.py`; the rule is on whenever `data/heritage/<city>-districts.geojson` exists.

**Those who stay** (#i65): the decision "Those who stay: safe ground in reach" measures the residents a plan leaves in a flood, landslide or liquefaction zone and how many of them are within 400 m, straight line, of ground outside all four zones, plus the ring of wild vegetation at the wildfire edge. Made by `tools/protect.py`; in-place measures change no hazard row of the toolkit.

| City, style | Residents in a ground zone, today | In the plan | Within 400 m of safe ground, today | In the plan | Wildfire-zone residents in the plan | Edge ring |
|---|---|---|---|---|---|---|
| Seattle, garden | 211,573 | 107,473 | 67% | 81% | 74 | 32 ha |
| Seattle, sponge | 211,573 | 6,783 | 67% | 85% | 16 | 1 ha |
| Seattle, compact | 211,573 | 6,711 | 67% | 95% | 18 | 1 ha |
| Seattle, compact sponge (adopted revision) | 211,573 | 0 | 67% | n/a (empty cohort) | 0 | 0 ha |
| Kōchi, garden | 275,340 | 264,079 | 12% | 16% | 228,003 | 3,323.7 ha |
| Kōchi, sponge | 275,340 | 242,302 | 12% | 19% | 228,003 | 2,695.7 ha |
| Kōchi, compact | 275,340 | 201,090 | 12% | 23% | 228,003 | 898.5 ha |
| Kōchi, compact sponge | 275,340 | 209,696 | 12% | 23% | 228,003 | 1,691.2 ha |

The adopted Seattle compact-sponge row comes from [`data/design/seattle/compact_sponge.json`](../../data/design/seattle/compact_sponge.json), decision `protect_stay`: zero remaining ground-zone residents, undefined reach share for the empty cohort, and zero wildfire edge ring. All five scored resident after-rows are zero in [`results/exposure.csv`](../../results/exposure.csv). The other rows above preserve the earlier 5 December comparison and are not alternative measurements of the adopted plan. The dominant-zone proxy is a lower bound over four ground hazards, not an exact population union; straight-line refuge reach is not a shelter-capacity or walking-route guarantee
