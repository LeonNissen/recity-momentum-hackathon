# Smart criterion: verification and deepening pass

Second research pass, 5 December 2026. Verifies and extends Section 3 of [city-design-principles.md](city-design-principles.md). Desk research only — receipts are still toolkit `call_id`s.

## 1. Verification verdicts

| # | Claim | Verdict | Correct number | Source |
|---|---|---|---|---|
| a1 | ITDP "People Near Transit" distance | **Correction: it's 1 km** (2016 original). The separate, newer "People Near **Frequent** Transit" indicator uses 500 m network walking distance | PNT (2016) = 1 km to high-quality rapid transit; PNFT (2019+) = 500 m street-network walk to a stop served ≥5×/hour 7am–9pm | [ITDP PNT](https://itdp.org/pnt/), [Indicators for Sustainable Mobility](https://itdp.org/wp-content/uploads/2019/01/Indicators-for-Sustainable-Mobility.pdf) |
| a2 | Seattle 25%→68% | **Confirmed** | 25% → 68% (2016–2018), near *frequent* transport | [ITDP 2024](https://itdp.org/2024/07/24/our-cities-need-more-people-near-frequent-and-rapid-public-transport/) |
| a3 | Bogotá ~85% | **Misattributed — do not cite as a PNT score.** Traces to a 2009 TransMilenio full-build-out planning target (85% of city *area* within 500 m of trunk). ITDP's 2024 Atlas ranks Bogotá/Soacha 4th globally on People Near Frequent Transport, no 85% figure | Use the 2009 attribution or drop | [ITDP Indonesia 2009](https://itdp-indonesia.org/2009/01/if-bogota-can-do-it-surely-we-can/) |
| b | 3-30-300 rule | **Confirmed**: 3 trees visible from every home/school/workplace; ≥30% canopy per neighbourhood; ≤300 m to nearest public green space | Original paper | [J. Forestry Research](https://link.springer.com/article/10.1007/s11676-022-01523-z) |
| c | Sphere 3.5 m²; Japan Dec 2024 | **Both confirmed.** Sphere: 3.5 m² covered living space/person excluding cooking/bathing/sanitation (4.5–5.5 in cold). Japan Cabinet Office revised guidelines Dec 2024 to 3.5 m² + 1 toilet per 20 people. **Date-stamp it**: Japan's pre-2024 allocation was ≈1.65 m²/person | [Sphere](https://hspstandards.org/foundations/), [Nippon.com](https://www.nippon.com/en/articles/-/16395) |
| d | FEMA refuge areas | **Confirmed with caveats.** Tsunami vertical refuge: 10 sq ft/occupant (30 for medical beds) — FEMA P-646. Tornado: FEMA P-320 *recommends* 5 sq ft, but binding ICC 500 residential minimum is **3 sq ft**; community hurricane shelters **20 sq ft** (40 bed-ridden) | [FEMA HMA Guide](https://www.fema.gov/sites/default/files/documents/fema_hma_guide_08232023_v1.pdf), [FEMA P-320](https://www.weather.gov/media/bis/FEMA_P-320_2014_508.pdf) |
| e | IEA cooling shares | **Confirmed, conservative.** ~10% of global electricity; **>70% of peak** in the hottest regions; ~14% global average peak share | [IEA](https://www.iea.org/commentaries/keeping-cool-in-a-hotter-world-is-using-more-energy-making-efficiency-more-important-than-ever) |
| f | Hospital 96 h backup | **Misattributed — not NFPA 99/110.** NFPA 110 classes top out at 48 h + Class X. The 96 h comes from the CMS Emergency Preparedness Rule (42 CFR §482.15(e), 2016) and California HSC §1814.22. NFPA 110's hard number is Type 10 = restore within 10 s | [HCAI](https://hcai.ca.gov/document/can-2022-building-code-2-108-temporary-structures-and-uses/), [DOE report](https://science.osti.gov/-/media/sbir/pdf/Application_Resources/2024/DOE-Market-Research-Report-Battery-Storage-121823.pdf) |

## 2. New citable numbers

| Topic | Number | Source |
|---|---|---|
| Shelter catchment (Japan/FDMA) | ~500 m evacuation distance; walking speed 1.0 m/s, 0.5 m/s mobility-impaired | [World Bank/GFDRR](https://documents1.worldbank.org/curated/en/374111492595494835/pdf/114386-WP-PUBLIC-121516-drmhubtokyo-Preparedness-Map-for-Community-Resilience-Earthquakes.pdf) |
| Shelter siting (US ARC 4496) | Outside 100-year flood area, avoid 500-year area | [summary PDF](https://pdfs.semanticscholar.org/5c2c/6cb8421f337dc4074db95b3428790b0d0229.pdf) |
| Canopy target, Sacramento (adopted Jun 2025) | ≥25% citywide by 2030, ≥35% by 2045; residential 40%, streets 50%, parking 50% | [SUFP](https://www.cityofsacramento.gov/content/dam/portal/pw/mas/climate-action/urban-forestry/SUFP%20Adopted%20Plan%20250624%20%281%29.pdf) |
| Canopy target, Los Angeles | 25% by 2035 **plus 15% minimum in every neighbourhood** | [LA UFMP](https://www.venicenc.org/assets/documents/5/meeting6afcdad91a4b8.pdf) |
| Canopy target, Fort Worth (Jun 2024) | 30% by 2050, from 19% today | [KERA](https://www.keranews.org/environment-nature/2025-04-04/fort-worth-seeks-to-protect-more-tree-species-increase-penalties-for-illegal-tree-removal) |
| Rooftop solar yield (NREL Gagnon 2016) | 26% of small-building roof area suitable, 49% medium, 66% large; **1.486 kW per 100 sq ft ≈ 160 W/m²** | [OSTI](https://www.osti.gov/biblio/1236153) |
| Peak cooling sensitivity (IEA) | Texas: each +1 °C above 24 °C daily average → ~4% demand rise; 2025 heatwaves: France evening peak +25%, New York +90% | [IEA](https://www.iea.org/commentaries/staying-cool-without-overheating-the-energy-system) |
| Peak forecast method (ERCOT) | 90th-percentile-temperature peak ≈5.5% above 50/50 base | [ERCOT via regulations.gov](https://downloads.regulations.gov/EPA-HQ-OW-2008-0667-0430/content.pdf) |

## 3. New precedents (systems placed by published numeric rules)

1. **Singapore Green Plan 2030 / City in Nature**: every household within 10-min walk of a park by 2030; 1 M more trees; 200 ha skyrise greenery; 500 km park connectors. [Green Plan](https://www.greenplan.gov.sg/targets/), [NParks](https://www.nparks.gov.sg/who-we-are/city-in-nature-key-strategies)
2. **Phoenix Cooling Ordinance**: rentals must cool habitable rooms to ≤82 °F (AC) / ≤86 °F (evaporative); 2025 Heat Response Plan with 24/7 heat-respite centre sited on vulnerability data. [Ordinance flyer](https://www.phoenix.gov/heatsite/Documents/6-3-22%20Cooling%20Ordinance%20Flyer%20English%20and%20Spanish_-combined.pdf), [2025 Plan](https://www.phoenix.gov/content/dam/phoenix/heatsite/documents/FINAL%20-%202025%20HEAT%20RESPONSE%20PLAN.pdf)
3. **Athens Chief Heat Officer**: ≥7 cool centres during heatwaves; goal 5,000 trees/yr (7,600 planted 2024). [C40 Cool Cities Accelerator](https://www.c40.org/wp-content/uploads/2025/12/C40-Cool-Cities-Accelerator-Launch-Report_V2.pdf)
4. **Sacramento and Los Angeles** (numbers above): binding-style canopy percentage targets, LA adds a per-neighbourhood equity floor — exactly the "cite the numbers" mechanism the judges want.
