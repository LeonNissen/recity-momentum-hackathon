# Weekly drills: does the response system hold as one system (#i82)

Los Angeles 2025: alerts, hydrants and water failed together; the lesson in [city-lessons.md](city-lessons.md) is "test hydrants, water and alerts as one system". A city scores on Smart when it proves its systems work, not only that it has them. `response_agent/drill.py` is that proof run: it takes a scenario, walks the chain from alert to shelter, and writes what failed.

## What a drill is here

Nothing is simulated in the drill itself. It reads the results the response chains left in the repository (the same files the twin shows) and asks of each link whether it holds. A check ends as **pass**, **fail** or **untested**. Untested is a finding too: the system exists on paper only.

| System | Check | Reads |
|---|---|---|
| data | Every chain has been run | The six result files below |
| alerts | The rain record is at most 2 days old (assumption); every quake type leaves usable seconds | `landslide.json`, `quake.json` |
| orders | Every slope has a named steward and an inspection within the cycle; every automated action has its assets listed | `slopes.geojson`, `quake.json` |
| shelters | Every slope has a shelter within the siting reach (800 m); every shelter stands outside all five zones; every shelter has room | `slopes.geojson`, `data/siting/seattle.json` |
| routes | Every new block has two ways out and a refuge | `data/escape/seattle.json` (#i78) |
| power | No substation stands in the scenario's zone; the pumps' substations stay on | `data/hazards/seattle/grid_outage.json` |
| water | Hydrants and pressure hold | Nothing: not in the toolkit's data |

Two scenarios: a wet-season storm in which the landslide guardian (#i80) orders the slopes evacuated, and a deep quake with an early-warning message and liquefaction (#i81).

## The first drill, 5 December 2026

Compact sponge plan. Landslide scenario: 7 pass, 6 fail, 3 untested. Quake scenario: 7 pass, 4 fail, 3 untested.

| System | Check | Result | Measured |
|---|---|---|---|
| alerts | Rain record at most 2 days old | fail | Last day 22 November, 13 days before the drill |
| alerts | Every quake type leaves usable seconds | fail | 2 of 3: none for the quake under the city |
| orders | Every slope has a named steward | fail | 0 of 68 |
| orders | Every slope inspected within 365 days | fail | 0 of 68 |
| orders | Every automated action has its assets listed | fail | Fire-station doors and gas valves have no asset list |
| shelters | Every slope has a shelter within 800 m | fail | 37 of 68; 31 slopes with 1,850 residents are farther, up to 1.79 km |
| shelters | Every shelter outside all five zones | pass | 69 of 69 |
| shelters | Every shelter has room | untested | No capacity on record; the largest load is 22,343 residents |
| routes | Every new block has two ways out and a refuge | fail | 99.5% of arriving residents do; 1,034 on 20 cells do not |
| power | No substation in the landslide zone | fail | 6 in the zone; 139,706 residents dark in the plan if they are lost |
| power | No substation in the liquefaction zone | fail | 5 in the zone; 47,290 residents dark in the plan if they are lost |
| power | The pumps' substations stay on | untested | No pump data |
| water | Hydrants and pressure hold | untested | No hydrant or water-network data |

**What the drill found that no single chain showed.** The shelters of #i17 were placed to cover 90% of all residents; the landslide guardian of #i80 sends 68 slopes to their nearest shelter. Put together, 31 slopes have no shelter within reach. Each tool was right on its own; the gap sits between them. That is the Los Angeles lesson in small, and it is filed as #i102.

The other fails are honest states of a design, not of a running city: the register has no names and no inspections yet, the rain download is a one-off, substations stand where the toolkit's zones are.

## After the fix (#i102), same day

`tools/siting.py` got a second pass: after the 90% run it adds sites for the residents who stay in the landslide or liquefaction zone. 27 sites more (96 in all). The drill rerun: 57 of 68 slopes have a shelter within 800 m, 11 small slopes with 80 residents do not (each under the 25-resident floor for a further site). The check still fails, by 80 residents instead of 1,850. Counts stay 7 pass, 6 fail, 3 untested, because a check is pass or fail, not a degree; the measured column carries the progress. `results/seattle/drill.json` holds this rerun; the table above is the first run.

## Every week

```bash
cd response_agent
uv run python drill.py seattle --date 2026-12-12 --write --log
```

`results/seattle/drill.json` holds the latest report with the failed items by name; `drill_log.json` keeps one line per drill and scenario, so the counts can be followed week by week. Nothing schedules it: this repository deploys nothing, so the weekly run is a command, not a service.

## Limits

| Limit | What it means |
|---|---|
| A drill of files, not of hardware | No siren sounds and no valve moves. It tests whether the plan is complete and consistent, which is what a design can be tested on |
| It trusts the result files | A chain that ran on an older plan passes the "has been run" check. The grid-loss file names `seattle-plan-v2.tif` as its plan, which may be older than the current compact sponge plan (not checked) |
| Thresholds | 2 days for the rain record is ours; 800 m is the siting reach of #i17; "no substation in the zone" is strict, a hardened substation would still fail |
| Not in the twin's interface | The report is a file; the twin shows the shelters and the quake steps (#i101) but has no drill view |

## Files

| Path | What |
|---|---|
| `response_agent/drill.py`, `test_drill.py` | The drill and 7 tests |
| `response_agent/results/seattle/drill.json` | The latest report, both scenarios, failed items by name |
| `response_agent/results/seattle/drill_log.json` | One line per drill and scenario |
| `data/calls/*-own-*.json` | Receipts `seattle.drill.2026-12-05.*` |
