# Landslide guardian for Seattle (#i80)

> **The Seattle plan numbers on this page are from before the plan rules of 5 December about 21:30 PT** (five zones barred for new homes, margin on, historic buildings stay while residents move: [decisions.md](../decisions.md)). Current numbers: `response_agent/results/seattle/landslide.json` and the README's first screen. Refresh of this page: #i109.

The response agent watched a tide gauge. Seattle's risk is slopes: 149,575 residents live in the toolkit's landslide zone today, and the compact sponge plan still leaves 8,698 there. This is the chain that watches them: rain in, tiered orders out, replayed on 26 winters with dated landslides. Code: `response_agent/landslide.py`, `response_agent/rain.py`. Run on 5 December.

## Sources, kept apart

| Kind | What | Where it comes from |
|---|---|---|
| Toolkit, with receipts | The landslide zone, residents per 100 m cell today, roads | `export_grid` and `export_features` calls of Seattle; `call_id`s in `results/seattle/landslide.json` |
| Our plan | Residents per cell after re-housing | `tools/designer.py`, style compact sponge (the style is still a team decision; `--style` changes it) |
| Public data, outside the toolkit | Daily rain 1948 to 22 November 2026 | NOAA GHCN-Daily, station USW00024233 Seattle-Tacoma International Airport; URL and SHA-256 in `response_agent/data/rain_seattle.json` |
| Published science | The rain threshold and the dated landslides | USGS Open-File Report 2006-1064, Chleborad, Baum and Godt, "Rainfall thresholds for forecasting landslides in the Seattle, Washington, area: exceedance and probability" (https://pubs.usgs.gov/of/2006/1064/pdf/of2006-1064.pdf), read in full on 5 December |
| Assumptions | The three tiers, the register, the inspection cycle | Constants at the top of `landslide.py`, listed below |

## The threshold, checked against the report

The ticket named the USGS threshold from memory. Checked ([EVID-1]):

- **Cumulative threshold (CT)**: `P3 = 3.5 - 0.67 * P15` in inches, which is `88.9 - 0.67 * P15` in mm. P3 is the rain of the last 3 days, P15 the rain of the 15 days before those. It was drawn as a lower bound under 91 landslides of 1933 to 1997 that came three or more in three days.
- **What it is worth**, from the report's Table 7: on days the CT was exceeded at one or more of 17 city gauges, one or more landslides happened on 99 of 1,182 days, 8.4%. The report: this "is sufficient cause to alert officials and the public", and more is needed to forecast with confidence.
- **Intensity-duration threshold (ID)**: `I = 82.73 * D^-1.13`, mm per hour over D hours, fitted on storms of about 20 to 55 hours (the report's Figure 3). When it was exceeded, landslides happened on 36 of 120 days, 30%. "Both thresholds must be used in tandem."
- **The landslides**: Table 1 lists 577 landslides with known dates, 1978 to 2003, on 172 days. We read all of them from the PDF (`rain.usgs_table_1`): 577 on 172 days, the same count. File: `response_agent/data/landslides_seattle_usgs.csv`.

## The tiers (ours)

| Tier | Rule | Order |
|---|---|---|
| watch | The CT is within 23.1 mm: one more wet day would cross it (23.1 mm is the 95th percentile of wet days, November to April, in the whole record) | Tell every slope steward; inspect the overdue slopes first, largest first; check drains and culverts |
| advisory | The CT is exceeded, with rain in the 3 days | Warn residents on the slopes; close the roads on the slopes to through traffic; crews on standby |
| evacuate | The CT is exceeded and the day brought 54.7 mm or two days brought 50.0 mm (the ID line at 24 and 48 hours); it holds while the 3 days keep 47.4 mm (the line at 72 hours) | Residents of the slopes go to their shelter; roads on the slopes closed; inspect before return |

The evacuate rule is a proxy. The ID line is defined on hourly storms; we have daily totals, so a storm split over two calendar days is seen late or not at all, and 72 hours is outside the fitted range.

## The slopes and the register

A slope is a connected group of 100 m cells whose plan leaves residents in the landslide zone. Seattle, compact sponge: **68 slopes, 8,698 residents**; the plan moves the rest of today's 149,575 out of the zone. The two largest hold 1,297 and 1,194 residents. Every one of the 688 cells carries a road. Each slope has its nearest shelter from the siting of #i17 (`data/siting/seattle-shelters.geojson`), 0.3 to 0.8 km for the five largest, as a straight line (as of the siting with the second pass for zone residents, #i102).

The register follows the Hong Kong lesson named in the ticket, every slope with an owner and an inspection cycle ([city-lessons.md](city-lessons.md)): each slope has a steward and a last inspection date; the cycle is one year (assumption). The stewards are placeholders ("to be named by the city") and no inspection is on record, so all 68 are overdue and the first watch escalates all of them, largest first. That is the honest starting state, not a finding about Seattle's real inspections.

## Backtest: 1978 to 2003, 9,496 days, 577 landslides

| Tier | Days | Days with a landslide | Share | Days with 3 or more | Landslides |
|---|---|---|---|---|---|
| none | 8,163 | 75 | 0.9% | 3 | 89 |
| watch | 808 | 26 | 3.2% | 1 | 37 |
| advisory | 435 | 37 | 8.5% | 3 | 54 |
| evacuate | 90 | 34 | 37.8% | 14 | 397 |

- **CT exceeded** (advisory or evacuate): 525 days, a landslide on 71 of them, 13.5%. The report's 8.4% is for any of 17 gauges; ours is one station, so the two are not the same measure.
- **Caught**: 78% of the landslides (451 of 577) and 17 of the 21 days with three or more fall on a CT day. Only 41% of landslide days do: 97 of the 101 landslide days without a CT day had one or two landslides. The report notes that most landslides below the CT had a reported human influence.
- **Missed**: 89 landslides on 75 days with no tier at all, 3 of them days with three or more.
- **Warning**: 79 of 89 CT episodes had a watch the day before.
- **The three largest days**: 1 January 1997 (187 landslides): evacuate since 29 December, three days before. 18 January 1986 (71): watch the day before, evacuate on the day. 19 March 1997 (50): evacuate the day before.

**The price in routine**, over 78 wet seasons of the whole record: 29.6 watch days, 20.9 advisory days and 3.3 evacuate days in an average season; at most 62, 57 and 11. An evacuation of the slopes about three days a winter is heavy for 149,575 people and bearable for 8,698: the plan is what makes the order usable.

## Limits

| Limit | What it means |
|---|---|
| Not an independent test | The CT was drawn from landslides of 1933 to 1997 and tested by the USGS on 1978 to 2003; our backtest uses the same years. It shows our tiers reproduce the report on one station, not that they forecast unseen winters. No dated landslides after 2003 are in our data |
| One rule was set after seeing a replay | The hold of an evacuation (47.4 mm in 3 days) was added after the 1996-97 replay showed the tier dropping back the day before the largest event |
| One station, outside the city | Sea-Tac stands in for 17 city gauges. Rain differs across the city; the report counts a day when any gauge exceeds |
| Daily, not hourly | No intensity within a day, no real ID threshold, no antecedent water index |
| Observed rain, no forecast | The watch tier is the only lead time: it says a normal wet day would cross the line. A rain forecast as input is #i39 |
| Zone, not slope stability | A slope is a group of cells in the toolkit's zone. No geology, drainage or retaining walls. The report's landslides sit on coastal bluffs and hillsides; which of our 68 slopes those are was not compared |
| The register is empty | Stewards and inspection dates are placeholders |
| Deaths, damage | Not modelled |

## Files

| Path | What |
|---|---|
| `response_agent/rain.py` | Download of the rain record; reads Table 1 of the report |
| `response_agent/landslide.py` | Threshold, tiers, slopes, register, backtest, replay |
| `response_agent/test_landslide.py` | 16 tests on hand-made rain |
| `response_agent/data/rain_seattle.csv.gz`, `.json` | 28,816 days of rain, 9 gaps (counted as no rain), source and hash |
| `response_agent/data/landslides_seattle_usgs.csv`, `.json` | 172 days with their landslide counts |
| `response_agent/results/seattle/landslide.json` | Settings, backtest, routine, slopes, sources |
| `response_agent/results/seattle/landslide_replay.json` | 22 December 1996 to 5 January 1997, day by day, with the orders |
| `response_agent/results/seattle/slopes.geojson` | 68 slopes as points for the twin: residents, shelter, steward |
| `data/calls/*-own-*.json` | Receipts `seattle.landslide.*` |
