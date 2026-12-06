# Seattle life-cycle carbon — our order-of-magnitude estimate

#i151, 6 December 2026. Requested after Geoffrey round four's sustainability attack; Geoffrey is PangeAI's product agent, not the judges' rubric. **Our screening estimate**, not a toolkit result, engineering bill of quantities or RICS-compliant whole-life assessment.

## What the current plan costs

The receiving blocks have a carbon cost of millions of tonnes. Mass timber reduces the sourced construction comparison, but its broader life-cycle range overlaps concrete. Solar potential does not establish carbon neutrality: the low-carbon Seattle counterfactual does not repay this debt within one PV life under these assumptions.

Current snapshot: `seattle/compact_sponge`, 2,859 receiving cells, 240,212 movers; 8-storey limit. Hashes in the [input snapshot](../../data/lifecycle-carbon/seattle-compact_sponge-inputs-723fc4af77bbc76c.json) identify this exact plan. **Check freshness before quoting**: `uv run python tools/lifecycle_carbon.py --check-current`. No #i134 data or results-generator files are changed by this tool.

| Quantity | Our scenario range | Basis |
|---|---:|---|
| New receiving-block floor | 19.97–20.24 million m² | All receiving residents, incumbents included; occupied-floor demand to full maximum-height plate |
| Existing floor demolished | 21.79–55.40 million m² | Freed footprint × 1–3 equivalent storeys, plus existing residential floor at receiving sites |
| Demolition A5.1 | 0.38–2.91 Mt CO₂e | UK RICS default ±50%, our transfer assumption |
| Biomass stock loss | 0–0 t C | Current land-carbon upper bound; zero to complete oxidation scenario |
| Biomass release | 0.00–0.00 thousand t CO₂ | Stock loss × release share × 44/12; not measured emissions |

| New construction boundary | Concrete, Mt CO₂e | Mass timber, Mt CO₂e |
|---|---:|---:|
| PNW A1–A5 construction only | 4.51–5.69 | 2.58–3.39 |
| PNW A1–A5 construction only + demolition + biomass | 4.89–8.60 | 2.96–6.29 |
| Broader A–C life-cycle sensitivity, Australia | 6.13–12.51 | 3.91–11.94 |
| Broader A–C life-cycle sensitivity, Australia + demolition + biomass | 6.51–15.41 | 4.30–14.85 |

Independent CLF multifamily structure/enclosure/interiors cross-check, all materials: A1–A5 5.79–9.92 Mt; A–C 8.19–12.55 Mt. These replace construction factors for comparison; never add the three studies together. Their scopes differ and none supplies a complete city inventory.

## Rooftop potential and conditional payback

The **current plan's dry-roof potential** is 2,218.6 MWp / 2,777.2 GWh/year before this sensitivity's degradation. It is neither installed generation nor the README's today's-roofs potential. We assume 50–100% deployment additional to a no-new-PV baseline. PV life-cycle cost is 0.82–2.83 Mt CO₂e, charged in full at the start, including the reference inverter replacement and end-of-life.

For the README reference, **today's roofs** offer 4,331.8 GWh/year / 3,461.7 MWp of potential, including roofs in flood zones and roofs the plan removes. Hypothetically deploying 50–100% would gross-avoid 21.43–85.73 thousand t CO₂e/year under the low Seattle factors, or 473.25–1,893.00 thousand under the higher-emissions sensitivity. **That is potential, not plan generation, and is never credited in the plan payback below.**

| Displaced supply assumption | Gross avoided first-year emissions, thousand t CO₂e/year |
|---|---:|
| seattle_low | 13.74–54.96 |
| unspecified_supply_sensitivity | 303.41–1,213.63 |
| zero_carbon_supply | 0.00–0.00 |
| no_deployment | 0.00–0.00 |

Gross avoids grid emissions; it does not subtract PV embodied cost. Payback below **does** charge PV cost plus demolition, construction and biomass. Starting full operation in 2030 is our illustration, not the plan schedule. Each endpoint evaluates all cost/deployment/grid corners with the same PV share used in both cost and generation. Null means no payback within 30 operating years, through 2059; never extrapolate free electricity beyond panel life.

| Supply | Building budget boundary/material | First full payback year, range | No-payback corners |
|---|---|---|---:|
| seattle_low | a1_a5.concrete | none within PV life | 16/16 |
| seattle_low | a1_a5.mass_timber | none within PV life | 16/16 |
| seattle_low | a_c.concrete | none within PV life | 16/16 |
| seattle_low | a_c.mass_timber | none within PV life | 16/16 |
| unspecified_supply_sensitivity | a1_a5.concrete | 2035–no payback within PV life | 2/16 |
| unspecified_supply_sensitivity | a1_a5.mass_timber | 2033–2058 | 0/16 |
| unspecified_supply_sensitivity | a_c.concrete | 2036–no payback within PV life | 5/16 |
| unspecified_supply_sensitivity | a_c.mass_timber | 2034–no payback within PV life | 4/16 |
| zero_carbon_supply | a1_a5.concrete | none within PV life | 16/16 |
| zero_carbon_supply | a1_a5.mass_timber | none within PV life | 16/16 |
| zero_carbon_supply | a_c.concrete | none within PV life | 16/16 |
| zero_carbon_supply | a_c.mass_timber | none within PV life | 16/16 |

No deployment means no avoided emissions and no payback. Corner counts describe a sensitivity grid, **not probabilities**. A–C payback is a **budget-equivalent** comparison that charges future building embodied impacts at year zero, not a construction cash-flow trajectory. A1–A5 payback covers only that narrower construction scope. Solar could also be installed without relocation: these are gross bundle comparisons, not proof that the relocation causes the solar benefit.

## Method, factors and sources

The tool reads `data/styles/<city>.json`, `<city>-<style>.geojson`, `data/landcarbon/<city>.json` and the separate today's-roofs reference in `data/energy/<city>.json`. It checks receiving-cell count, moved residents and matching land areas before computing. It never invokes the solver. For existing source hashes, changes require a rerun; the immutable receipt snapshot preserves what was actually calculated.

New floor low = Σ receiving residents × the plan's residential m²/person. New floor high = receiving ha × 10,000 × residential share × site coverage × maximum storeys. This conservative maximum plate avoids inventing per-cell site areas missing from GeoJSON. Both endpoints include incumbents: using movers alone would omit rebuilt housing already on receiving sites. It assumes replacement of all receiving residential floor; a vertical-extension/reuse scheme needs its own inventory.

Demolition floor = freed built footprint × assumed equivalent old storeys + receiving incumbents × residential m²/person. The freed footprint is a ground/footprint proxy, **never floor area by itself**. Source blocks and receiving blocks are separate sets. One–three storeys is our sensitivity, not an upper bound; vacant/non-residential receiving-site floor and retained heritage need a building inventory. Partial footprint reduction is treated as equivalent demolition area, not an assertion that every old building is removed.

Building carbon = floor × intensity / 1,000 (kg to tonnes). Biomass = stock loss × release share × 44/12. PV debt = deployed MWp × 1,000 × 976 kWh/kWp/year × 30 years × PV g/kWh / 1,000,000. This translates the reference LCA to debt per installed kWp; it does not apply Swiss yield to Seattle generation. Annual gross avoided t = plan potential GWh × deployment × 1,000 × displaced kg/kWh × (1 − 0.007 × elapsed years). Payback is the first full calendar year when accumulated gross avoided tonnes meet all charged debt. Grid factors are frozen; no transmission losses, export curtailment or additional battery emissions are hidden in the equation.

| Factor | Value / source and transfer limitation |
|---|---|
| construction_a1_a5_kgco2e_m2 | `{"concrete": [226.0, 281.4], "mass_timber": [129.1, 167.3]}`; [Puettmann et al. 2021, Sustainability 13, 13987, Table 5, PNW 8/12/18-storey designs; min/max across designs, NOT confidence intervals](https://corrim.org/wp-content/uploads/2021/12/sustainability-13-13987-v2.pdf#page=10). A1-A5 only, excludes B/C/D; biogenic storage separate, no negative timber credit. Applying 8-18-storey cases to current <=8-storey plan is our transfer assumption |
| construction_a_c_kgco2e_m2 | `{"concrete": [307.0, 618.0], "mass_timber": [196.0, 590.0]}`; [Robati and Oldfield 2022, Building and Environment 214, 108944, abstract: uncertainty ranges over A-C, structure/substructure/facade/finishes, Australian mid-rise designs](https://doi.org/10.1016/j.buildenv.2022.108944). Separate broader life-cycle sensitivity, REPLACES A1-A5 factor rather than adding to it. Includes uncertain biogenic emissions and end-of-life; not Seattle inventory. Future embodied costs charged at year zero conservatively for budget-equivalent payback |
| clf_crosscheck_kgco2e_m2 | `{"a1_a5": [290.0, 490.0], "a_c": [410.0, 620.0]}`; [CLF Embodied Carbon Benchmark Report April 2025, Table 1: multifamily 25th-75th percentile, structure/enclosure/interiors, A-C with A5, 60-year reference life; not material-specific; excludes MEP and biogenic carbon](https://static1.squarespace.com/static/65b3f498e829cb3ebab8ccd0/t/69c7056ea2ba2c13d296d501/1774650745954/The-Embodied-Carbon-Benchmark-Report_2025-04-23.pdf#page=5). Independent cross-check, not stacked with material-specific factors |
| demolition_kgco2e_m2 | `{"range": [17.5, 52.5], "benchmark": 35.0}`; [RICS WLCA 2nd edition September 2023, section 5.1.4, printed p81, A5.1: UK pre-construction demolition including waste transport/processing/disposal 35 kgCO2e per m2 GIA](https://www.rics.org/content/dam/ricsglobal/documents/standards/Whole_life_carbon_assessment_PS_Sept23.pdf.#page=89). Our +/-50% sensitivity around a UK default transferred to Seattle; NOT a sourced range or use of obsolete C1-only 3.4 factor. No recycling benefit or extra C1-C4 added |
| existing_freed_storeys | `{"range": [1.0, 3.0]}`; Our assumption: no floor inventory in style outputs; one-to-three equivalent storeys on freed footprint, not an inventory bound. Source footprint: current style freed_built_ha. Receiving-site existing residential area separately uses residents_today times plan floor_m2_per_person; commercial receiving demolition is unquantified |
| pv_lifecycle_gco2e_kwh | `{"range": [25.2, 43.6], "reference_lifetime_years": 30, "reference_lifetime_average_yield_kwh_kwp_year": 976.0, "annual_linear_degradation": 0.007}`; [IEA PVPS May 2024 fact sheet, 2023 data update, slides 4/7: residential rooftop technologies CdTe/mono-Si/CIS/multi-Si span 25.2-43.6 gCO2e/kWh; reference lifetime-average yield 976 kWh/kWp/year including 0.7%/year linear degradation, 30-year panels, 15-year inverter](https://iea-pvps.org/wp-content/uploads/2024/05/Slides_IEA-PVPS-T12_Fact-Sheet-update-2023_v2.0.pdf#page=7). Transfer assumption: derive total PV life-cycle debt per kWp from reference yield/life, then use Seattle potential for generation. Includes future PV/inverter/end-of-life costs at year zero; no battery included |
| grid/seattle_low | `{"range": [0.0098952107357, 0.0197904214714]}`; [Seattle Ordinance 126959, Table B for 22.925.070, printed p18: City Light baseline 0.0058 and provisional 2031-35 0.0029 kgCO2e/kBtu, multiplied by 3.412141633 kBtu/kWh](https://clerk.seattle.gov/~archives/Ordinances/Ord_126959.pdf#page=18). Frozen accounting-factor sensitivity, not measured marginal avoided emissions, current legal advice or future grid forecast |
| grid/unspecified_supply_sensitivity | `{"range": [0.2185, 0.437]}`; [Washington Ecology 2025 rule text, WAC 173-424-630(3): unspecified electricity 0.437 tCO2e/MWh. Our sensitivity allows 0-50% reduction from that benchmark](https://lawfilesext.leg.wa.gov/law/wsr/2025/21/25-21-106.htm). Higher-emissions counterfactual ONLY; not Seattle supply or verified marginal displacement |
| grid/zero_carbon_supply | `{"range": [0.0, 0.0]}`; Our limiting-case assumption: generation displaces zero-carbon supply. No avoided operational emissions, no carbon payback |
| deployment_share | `{"range": [0.5, 1.0]}`; Our sensitivity, not a commitment: half to all of current plan dry-roof PV potential installed, additional to a no-new-PV baseline, all output displaces the selected supply; zero deployment is reported separately. Uses power.rooftop_gwh_outside_flood_zones and rooftop_mwp_outside_flood_zones in data/styles, not today's README potential and not proposed plan generation |
| biomass_release_share | `{"range": [0.0, 1.0]}`; Our release sensitivity: zero to all of current data/landcarbon biomass.lost_upper_bound_mgc oxidises; t C times 44/12 molecular mass ratio gives t CO2. Carbon-stock loss is not measured atmospheric flux; no soil/canopy offset, methane or timber-storage credit |
| start_year | `{"value": 2030}`; Our illustration only: all works and PV costs charged before first full generation year 2030; no construction or deployment schedule agreed.  |

Plan inputs and the residential-floor assumption are from [designer.py](../../tools/designer.py), [energy constants](../../tools/energy_constants.json) and [land carbon](land-carbon.md). The 62.4 m²/person input is the plan's national residential assumption, not a Seattle GIA measurement. Atomic carbon-to-CO₂ conversion is stoichiometry, not a sequestration forecast. We apply residential floor as an approximate benchmark reference unit without a gross/net-area conversion; this can undercount shared circulation, parking and services.

## Limits and what to improve

This is an order-of-magnitude screen. No promised carbon-neutral year follows from it. Material study ranges are design/uncertainty envelopes, not confidence intervals for our Seattle blocks. A–C includes life-cycle embodied stages in the cited study; it does not cover all operational energy or a complete city system. The PNW and Australian figures have different system boundaries; timber forest regrowth, harvest leakage and eventual release are not a new negative credit here.

Unquantified: non-residential replacement, remaining-city/illustrative 3D rebuild, infrastructure/roads/transit, geotechnical works, contaminated soil remediation, actual heritage retention, heat/water/whole-building operational changes, relocation travel, battery production/replacement and wetland methane. Soil-stock and 2050 planting potentials stay separate and are never subtracted. Preserving/reusing existing structure, avoiding whole-city demolition, procuring lower-carbon concrete and using timber only with defensible forest/end-of-life accounting deserve a detailed design comparison. Source-specific floor inventories and verified hourly marginal grid displacement would most improve this estimate.

## Reproduce and receipts

```sh
uv run python tools/lifecycle_carbon.py --write --log
uv run python tools/lifecycle_carbon.py --check-current
uv run python -m unittest tools/test_lifecycle_carbon.py
```

Outputs: [JSON](../../data/lifecycle-carbon/seattle-compact_sponge.json), [input snapshot](../../data/lifecycle-carbon/seattle-compact_sponge-inputs-723fc4af77bbc76c.json), [factors](../../tools/lifecycle_carbon_factors.json). Every numeric input/result has an own-receipt key `seattle.lifecycle_carbon.compact_sponge.*` in `data/calls/`; the result JSON lists the keys. Receipts hash the calculation, factors and content-addressed snapshot, so a concurrent #i134 plan update does not silently relabel this estimate or invalidate unrelated gates. `--check-current` detects a changed upstream plan; rerun and commit outputs/receipts/doc together after #i134 lands. Old input snapshots remain to keep prior own receipts valid.
