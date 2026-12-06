# Response agent

A city gets a warning source (a tide gauge), a forecast on top of it, and an agent that turns the forecast into orders: evacuate a zone, close roads, switch off a substation. The whole chain is replayed on storms the forecast has never seen, hour by hour, and scored against what the water really did. Ticket #i25.

The city is an input. Nothing here assumes which city the team picks: the commands below run for every city that has a gauge in `cities.py` and toolkit exports in `data/calls/`.

## The loop

```
tide gauge (hourly, real)                     gauge.py     own data, public source
   │  split into tide and surge               tide.py
   ▼
forecast of the surge, 1 to 24 hours ahead    forecast.py  LightGBM, backtested; Chronos-Bolt beside it
   │  plus the error margin of the backtest
   ▼
what a water level reaches                    impact.py    toolkit data, with receipts
   │  residents, roads, buildings, substations
   ▼
the standing plan                             plan.py      our assumptions, listed in the file
   │  evacuation zones, shelters, walking routes
   ▼
rules: act when the water is due              rules.py     one rule for every asset
   ▼
agent: the cases the rules do not settle      agent.py     options checked by code; Claude optional
   ▼
replay and score                              run.py       results/<city>/timeline.json
```

**The rule.** Every asset has a level at which water reaches it and a time its action needs. The agent acts on an asset when the upper forecast (forecast plus the 90% error margin of the backtest at that lead hour) reaches the asset within that time plus 2 hours of slack, or when the observed level is already there. So the backtest error is a number the decision uses.

**The agent layer.** The rules decide when. They cannot decide what to do when the plan does not fit: a shelter too small for the residents assigned to it, residents no mapped road reaches, a forecast that was too low an hour ago, two forecast models that disagree. `run.py` lists these as open cases. `agent.py` gives each case a short list of allowed options with the facts known at that moment. With `--llm` one Claude call picks an option per case and writes the message residents receive; without it every case takes the rule default and the messages come from a template. The code checks the model's answer: an option that is not on the list falls back to the default, and a text with a number that is not in the facts it was given is replaced by the template. The model cannot move, add or cancel an order.

## Run it

```bash
cd response_agent
uv run python gauge.py san_francisco        # download the gauge once (already in data/)
uv run python forecast.py san_francisco     # train and backtest, about 3 minutes; writes results/<city>/backtest.json
uv run python run.py san_francisco          # replay 10 storms; writes timeline.json, events.json, timeline.png
uv run python agent.py san_francisco        # open cases and messages, no model call; writes agent.json
uv run python agent.py san_francisco --llm  # the same with one Claude call (needs credentials, costs money)
uv run python export_twin.py san_francisco  # the replay for the twin's time slider; writes results/<city>/twin/
uv run python -m unittest                   # tests on synthetic data, part of `make check`
```

Cities with a gauge: `san_francisco`, `kochi`, `hamburg`, `lisbon`. `forecast.py` needs the gauge only; `run.py` also needs the toolkit exports of the city (a grid with elevation, population, `flood_coast` and `water_occurrence`, plus roads, buildings and substations). `model.pkl` and `cache/` are not in git; `forecast.py` rebuilds the model.

## Landslide guardian (Seattle)

Seattle's risk is slopes, not surge. A second chain watches them (#i80): daily rain of a NOAA station, the USGS cumulative rain threshold for Seattle, three tiers of orders (watch, advisory, evacuate) for the slopes that stay inhabited in the plan, and a register that escalates overdue inspections. Replayed on 1978 to 2003 against the 577 dated landslides of the USGS report.

```bash
uv run python rain.py seattle                  # download the rain record once (already in data/)
uv run python landslide.py seattle             # tiers, backtest, slopes, the 1996-97 replay on the screen
uv run python landslide.py seattle --write --log   # results/seattle/landslide.json, landslide_replay.json, slopes.geojson, receipts
```

It needs no gauge and no trained model. Method, results and limits: [docs/research/landslide-guardian.md](../docs/research/landslide-guardian.md).

## Quake response (Seattle)

The seconds before the shaking and the days after (#i81): warning seconds per quake type from the USGS ShakeAlert report, which automated actions finish in time, the inspection queue for the liquefaction zone, and barge docks on firm shore for prefabricated housing.

```bash
uv run python quake.py seattle                 # tables on the screen
uv run python quake.py seattle --write --log   # results/seattle/quake.json, quake_replay.json, quake_docks.geojson, receipts
```

Method, sources and limits: [docs/research/quake-response.md](../docs/research/quake-response.md).

## Weekly drill

`drill.py` (#i82) tests alerts, orders, shelters, escape routes and power as one system: it reads the result files of the chains above and of `tools/siting.py`, `tools/escape.py` and `tools/hazards/grid_outage.py`, and lists what fails or cannot be tested.

```bash
uv run python drill.py seattle --date 2026-12-05                 # both scenarios on the screen
uv run python drill.py seattle --date 2026-12-05 --write --log   # results/seattle/drill.json, drill_log.json, receipts
```

Method and the first report: [docs/research/drills.md](../docs/research/drills.md).

## Three kinds of numbers

They are kept apart in `timeline.json` under `sources`, and should stay apart wherever they are shown.

| Kind | What | Where it comes from |
|---|---|---|
| Toolkit, with receipts | elevation, population, the `flood_coast` zone, permanent water, roads, buildings, substations | `export_grid` and `export_features` calls in `data/calls/`; the `call_id`s are in `timeline.json` |
| Forecast, with backtest error | the water level 1 to 24 hours ahead and its error margin | our model on a public gauge; error measured on years the model never saw |
| Assumptions | everything in the plan and the scenario | `ASSUMPTIONS` in `plan.py`, `SLACK_H` in `rules.py`, listed again in `timeline.json` |

The gauge data is the University of Hawaii Sea Level Center's Fast Delivery hourly series ("may be used and redistributed for free"). Each file in `data/` has a `.json` beside it with the source URL and the SHA-256 of the download.

## The forecast and its backtest

The level is split into the tide (36 harmonic constituents, fitted on the 366 days before each calendar year, so nothing from the future enters) and the rest, the surge. The forecast predicts the surge; the tide is known ahead.

Trained on the hours up to 2015, tuned and given its error margins on 2016 to 2018, tested on 2019 to October 2026. A test forecast is made every 3 hours (every hour would count nearly the same forecast several times).

Mean absolute error of the level forecast in centimetres, on the test years:

| Gauge | Lead | Tide table only | Last value kept | Chronos-Bolt-small, untrained | LightGBM |
|---|---|---|---|---|---|
| San Francisco (13,466 forecasts) | 1 h | 7.6 | 1.8 | 1.7 | **1.3** |
| | 6 h | 7.6 | 4.1 | 3.2 | **2.4** |
| | 24 h | 7.6 | 3.8 | 3.9 | **3.5** |
| Kushimoto, stand-in for Kōchi (17,049) | 1 h | 7.9 | 1.0 | 0.9 | **0.7** |
| | 6 h | 7.9 | 3.8 | 3.0 | **2.4** |
| | 24 h | 8.0 | 4.5 | 4.3 | **4.1** |
| Cuxhaven, for Hamburg (21,314) | 1 h | 28.6 | 10.3 | 9.6 | **4.0** |
| | 6 h | 28.6 | 26.2 | 19.8 | **14.6** |
| | 24 h | 28.6 | 27.1 | 25.7 | **22.1** |

- LightGBM is one model per lead hour on the gauge's own past (lags, tide phase, season). It beats keeping the last value by 26% to 38% in root-mean-square error at 1 to 12 hours in San Francisco, and by 6% at 24 hours.
- Chronos-Bolt-small is Amazon's pretrained time-series model, used as it comes, with no training on our data. In San Francisco it beats keeping the last value at 1 to 12 hours; it loses to LightGBM at every gauge and lead. It runs in the replay as a second opinion.
- The 90% error margin, measured on 2016 to 2018, covers 91% to 94% of the test errors in San Francisco, 90% to 92% at Kushimoto and 88% to 89% at Cuxhaven.
- High-water warnings (the level passes the mark that 999 of 1,000 hours of the training years stay below; warn when forecast plus margin passes it): in San Francisco the forecast catches 16 of 17 events 6 hours ahead and 15 of 17 at 24 hours, with 3 to 4 warnings in 10 false; the tide table alone catches 3 of 17. At Kushimoto 9 of 11 at 6 hours. At Cuxhaven 18 of 21 at 1 hour, 4 of 15 at 6 hours and none at 24 hours: a North Sea surge is made by wind that the gauge has not felt yet. That needs a weather forecast as input (#i39).

Full tables: `results/<city>/backtest.json`.

## The replay

**Scenario.** The brief asks for the worst case, and no storm in the test years reaches it. So the scenario is a real storm of the test years with its surge multiplied by a factor until the peak equals the city's worst-case level; the tide and the timing stay real. The worst-case level is the still-water level whose flooded area matches the toolkit's `flood_coast` zone best. Forecast and error margin are multiplied by the same factor: an error of 3 cm in the real storm counts as 3 cm times the factor. The agent sees only the gauge up to the current hour.

**Outcome of an order.** In time: ordered at least as early as the action needs. Late: ordered, but with less time than needed. Missed, false alarm, not needed: as the words say. Assets under water in the first 12 hours of a scenario are left out.

Largest storm of the test years per city, LightGBM forecast:

| | San Francisco | Kōchi, centre box, 20 m grid |
|---|---|---|
| Storm (peak, UTC) | 14 February 2019 10:00 | 12 October 2019 04:00, at Kushimoto |
| Surge measured, factor applied | 0.68 m, × 3.65 | 0.59 m, × 3.77 |
| Worst-case level, overlap with the toolkit zone | 2.8 m, 0.87 | 2.5 m, 0.90 |
| Zones ordered in time / late / false alarm | 3 / 1 / 0 | 3 / 0 / 1 |
| Residents ordered in time / late | 3,606 / 100 | 26,552 / 0 |
| Substations switched off in time / late / false alarm | 22 / 1 / 5 | 1 / 0 / 0 |
| Road groups closed in time / false alarm | 9 / 1 | 6 / 0 |
| Shelters over capacity | 0 | 30 |
| Walk to a shelter, 9 in 10 residents within | 13 to 17 minutes | 63 to 78 minutes |

The false alarm in Kōchi is the band above the worst case (2.5 to 3.0 m, 19,280 residents): the upper forecast reached it, the water did not.

Ten largest storms per city, residents of the zones the water reached, by how their order came:

| Forecast the agent acts on | San Francisco, in time / late | Kōchi, in time / late |
|---|---|---|
| Tide table only (no forecast) | 0 / 33,688 | 0 / 242,393 |
| Last value kept | 27,862 / 5,826 | 185,864 / 56,529 |
| Chronos-Bolt-small | 24,984 / 8,704 | 160,854 / 81,539 |
| LightGBM, 90% margin | 28,593 / 5,095 | 197,856 / 44,537 |
| LightGBM, 99% margin | 30,079 / 3,609 | 217,383 / 25,010 |
| Perfect forecast | 33,688 / 0 | 242,393 / 0 |

Without a forecast every order comes when the water is already there. The wider margin moves 19,527 residents in Kōchi from late to in time and raises false alarms from 57,840 to 77,120 resident-orders over the ten storms.

## In the twin

The largest storm of each city plays in the data explorer as a time slider (#i38): water on the flood-level raster, zones that change colour when ordered, shelters that open, substations that switch off, closed roads, and every order with the rule that fired. `export_twin.py` writes what the app needs beside `timeline.json`: every asset of the plan with its place (also the ones never ordered), the flood level per cell as a picture, and the road segments of the road groups. It copies orders, hours and outcomes from `timeline.json` and stops when the plan it rebuilds is another one. How to open it, what is drawn and the limits: [twin/README.md](../twin/README.md), "Replay of the response agent".

## What the replay found

- **The error margin is too narrow in a storm.** In the amplified San Francisco storm the level was above the upper forecast of the hour before in 25 of 84 hours; a calibrated 90% margin would give about 8. The margin is measured on all hours, calm ones included. This is one of the open cases the agent decides (keep the margin or widen it), and the 99% row above shows what widening buys.
- **Coastal flooding is a small part of San Francisco and a large part of central Kōchi.** 3,706 residents in the scored zones against 26,552 (plus 19,280 in the band above), in a box that covers only the centre of Kōchi.
- **Central Kōchi has too few large dry buildings.** 22 candidate shelters in the box, 30 zone-shelter pairs over capacity, and 9 in 10 residents need up to 78 minutes on foot. San Francisco has 1,705 candidates within reach and none over capacity. A design for Kōchi has to add shelter where this plan runs out.
- **A gauge alone does not warn Hamburg in time.** See the Cuxhaven row above.

## Limits

- The flood model is a bathtub on the toolkit's elevation: no flow, no defences, no drainage. The elevation is a surface model, so features take the lowest of the 3 by 3 cells around them.
- The gauge level above its mean of the year before is read as height above the elevation model's zero. The two are not tied to one datum.
- The Kōchi replay uses the Kushimoto gauge, about 200 km east on the same coast. The UHSLC list has 22 Japanese stations and none at Kōchi; a Japan Meteorological Agency series would replace it.
- Hamburg has no `flood_coast` data in the toolkit, so its replay needs a level given by hand (`--level`) and was not run. Lisbon's gauge (Cascais) has no data from 2014 to 2019, which the fixed split cannot use.
- Shelters are large existing buildings on dry ground, sized by floor area. No toolkit layer names real shelters.
- Each resident hangs on the nearest substation; the toolkit has no distribution network.
- The surge factor is an assumption that turns a storm that happened into the worst case.
- The Claude call in `agent.py` is written and its checks are tested with made-up answers, but it has not been run: that needs an API key (#i40).

## Files

| File | What |
|---|---|
| `cities.py` | Gauge per city; finds the city's toolkit exports through the call log |
| `gauge.py` | Downloads and loads a gauge series |
| `tide.py` | Tide and surge |
| `forecast.py`, `chronos_model.py` | Features, training, backtest; Chronos runs in its own process |
| `impact.py` | Flood level per cell and per feature |
| `plan.py` | Zones, shelters, routes, substation areas |
| `rules.py` | The rule and the outcome of an order |
| `run.py` | Scenario, replay, scoring |
| `agent.py` | Open cases, options, messages, the checks on the model |
| `export_twin.py` | The replay for the twin: assets with their places, flood level per cell, road segments (#i38) |
| `data/` | Gauge series with source and checksum |
| `results/<city>/` | `backtest.json`, `timeline.json` (every order of the largest storm), `events.json` (ten storms, six forecasts), `agent.json`, `timeline.png`, `twin/` (the files of the time slider) |
