# Independent stored-receipt replay, 6 December 2026

Seed 202612061045; uniform sample 25 of 147 README/results keys. 25 match, 0 misses

| # | Key | Kind | Shown / rederived | Receipt | Reproduction |
|---|---|---|---|---|---|
| 1 | `seattle.why.compact_sponge.trees_ha.plan` | own | 112.4 / 112.4 | `20261206T111527Z-own-981935` | uv run python tools/rationale.py --city seattle --styles compact_sponge |
| 2 | `seattle.exposure.compact_sponge.flood_coast.buildings_after` | own | 1108.4 / 1108.4 | `20261206T111138Z-own-cadf69` | uv run python tools/buildings_after.py --city seattle --style compact_sponge |
| 3 | `seattle.energy.clean_share_of_electricity` | own | 0.467 / 0.467 | `20261206T105603Z-own-d1c4a1` | uv run python tools/energy.py --city seattle |
| 4 | `seattle.exposure.quake_pga.buildings_today` | own | 300577.0 / 300577.0 | `20261206T052621Z-own-99d753` | uv run python tools/exposure.py --city seattle |
| 5 | `seattle.smart_capacity.compact_sponge.transport.old_home_near_existing` | own | 28765.118495147675 / 28765.118495147675 | `20261206T105850Z-own-e6384b` | uv run python tools/smart_capacity.py |
| 6 | `seattle.smart_capacity.compact_sponge.shelters.zone_residents_with_nonzero_capacity_in_reach` | own | 0.0 / 0.0 | `20261206T105850Z-own-e6384b` | uv run python tools/smart_capacity.py |
| 7 | `seattle.why.compact_sponge.dry_rooftop_mwp.today` | own | 2997.4 / 2997.4 | `20261206T111527Z-own-981935` | uv run python tools/rationale.py --city seattle --styles compact_sponge |
| 8 | `seattle.energy.wind_median_ms` | own | 5.29 / 5.29 | `20261206T105603Z-own-d1c4a1` | uv run python tools/energy.py --city seattle |
| 9 | `seattle.why.compact_sponge.mean_move_km.plan` | own | 0.51 / 0.51 | `20261206T111527Z-own-981935` | uv run python tools/rationale.py --city seattle --styles compact_sponge |
| 10 | `seattle.landcarbon_commitments.compact_sponge.soil.today_t_c` | own | 1897936.3 / 1897936.3 | `20261206T123246Z-own-7c6304` | uv run python tools/landcarbon_commitments.py --city seattle --style compact_sponge |
| 11 | `seattle.siting.compact_sponge.shelters.count` | own | 86 / 86 | `20261206T105618Z-own-af7282` | uv run python tools/siting.py --city seattle --style compact_sponge |
| 12 | `seattle.exposure.compact_sponge.landslide.buildings_after` | own | 2638.3 / 2638.3 | `20261206T111138Z-own-cadf69` | uv run python tools/buildings_after.py --city seattle --style compact_sponge |
| 13 | `seattle.siting.compact_sponge.stops.count` | own | 22 / 22 | `20261206T105618Z-own-af7282` | uv run python tools/siting.py --city seattle --style compact_sponge |
| 14 | `seattle.why.compact_sponge.floors.plan` | own | 8 / 8 | `20261206T111527Z-own-981935` | uv run python tools/rationale.py --city seattle --styles compact_sponge |
| 15 | `seattle.residents_2025` | toolkit | 709946.1059659275 / 709946.1059659275 | `91365d9e4bb2bf67` | Read response/payload/population_2025 in data/calls/20261206T031634Z-check_city-3daacd.json |
| 16 | `seattle.why.compact_sponge.stress_flood_margin_all.plan` | own | 10949 / 10949 | `20261206T111527Z-own-981935` | uv run python tools/rationale.py --city seattle --styles compact_sponge |
| 17 | `seattle.why.compact_sponge.dry_rooftop_mwp.plan` | own | 2218.6 / 2218.6 | `20261206T111527Z-own-981935` | uv run python tools/rationale.py --city seattle --styles compact_sponge |
| 18 | `seattle.quake_pga.residents` | toolkit | 709946.1059659275 / 709946.1059659275 | `91365d9e4bb2bf67` | Read response/payload/hazards/2/residents_in_zone in data/calls/20261206T031634Z-check_city-3daacd.json |
| 19 | `seattle.why.compact_sponge.battery_mwh.plan` | own | 5858.6 / 5858.6 | `20261206T111527Z-own-981935` | uv run python tools/rationale.py --city seattle --styles compact_sponge |
| 20 | `seattle.why.compact_sponge.arrived_in_flood.plan` | own | 0 / 0 | `20261206T111527Z-own-981935` | uv run python tools/rationale.py --city seattle --styles compact_sponge |
| 21 | `seattle.landcarbon.compact_sponge.tree_cover.with_planting_at_maturity_ha` | own | 10287.7 / 10287.7 | `20261206T123157Z-own-f89e93` | uv run python tools/landcarbon.py --city seattle --styles compact_sponge |
| 22 | `seattle.building_uses.compact_sponge.flood_tolerant_nonoccupied_storage.unique_footprints` | own | 1136 / 1136 | `20261206T112151Z-own-31da9e` | uv run --with networkx python tools/receipt_replay.py (Counter of planning_use_class in receipt-hashed data/building-uses/seattle-compact_sponge.csv; aggregate replay, not full ledger regeneration) |
| 23 | `seattle.exposure.compact_sponge.landslide.buildings_stay_empty` | own | 2638.3 / 2638.3 | `20261206T111138Z-own-cadf69` | uv run python tools/buildings_after.py --city seattle --style compact_sponge |
| 24 | `seattle.landcarbon.compact_sponge.tree_cover.today_ha` | own | 9735.2 / 9735.2 | `20261206T123157Z-own-f89e93` | uv run python tools/landcarbon.py --city seattle --styles compact_sponge |
| 25 | `seattle.sim.grid_design.n1_today.design.residents_on_critical_supply_only` | own | 95939 / 95939 | `20261206T105744Z-own-4492b8` | uv run --with networkx python tools/receipt_replay.py (grid_outage.study -> all N-1 graph outages -> grid_design.worst/states; no battery solve/output writes) |

Broader replay: 501 own keys rederived, including 114 of the displayed README/results keys; 0 mismatches

## Every miss

[]

## Limits

- No toolkit call was repeated externally; toolkit values were independently resolved from stored responses
- One sample is an aggregate recounted from a hashed ledger, not a full footprint-ledger regeneration
- Existing tools/audit.py own_verdict only traces hashes and a stated step; it does not re-execute calculations
- Broader replay covers supported own keys shown by results/numbers.json, not every prose/twin/forecast number
- Receipt agreement proves reproducibility, not correctness of physical assumptions or organiser acceptance
