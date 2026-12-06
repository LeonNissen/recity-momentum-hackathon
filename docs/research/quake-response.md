# Quake response for Seattle: the seconds and the days after (#i81)

> **The Seattle plan numbers on this page are from before the plan rules of 5 December about 21:30 PT** (five zones barred for new homes, margin on, historic buildings stay while residents move: [decisions.md](../decisions.md)). Current numbers: `response_agent/results/seattle/quake.json`. Refresh of this page: #i109.

Shaking covers every resident of Seattle (709,946 of 709,946 in the toolkit's quake zone) and cannot be left. So the city has to act: in the seconds before the shaking, and in the days after. Code: `response_agent/quake.py`. Run on 5 December on the compact sponge plan as it stands after the heritage rule (#i76).

## The seconds: how much warning Seattle gets

The ticket named the US West Coast early-warning system from memory. Checked ([EVID-1]) against USGS Open-File Report 2021-1026, McGuire and others, "Expected warning times from the ShakeAlert earthquake early warning system for earthquakes in the Pacific Northwest" (https://pubs.usgs.gov/of/2021/1026/ofr20211026_v1.1.pdf), read on 5 December:

- ShakeAlert messages are issued by the USGS; "alert delivery to devices that trigger automated actions has been underway in California, Oregon, and Washington since 2018". The report names "slowing trains, shutting water supplies, and opening firehouse doors" and closing valves as such actions.
- The first message goes out 4 to 20 seconds after the quake starts. Telemetry takes 1 to 2 seconds; machine-to-machine delivery can take under 1 second, phone alerts up to tens of seconds.
- Most alerts in Seattle will come from nearby shallow and deep quakes, not from the megathrust, and "users will only have a few seconds of warning before strong shaking begins".

| Quake | What the report says for Seattle | Warning we use (typical, best) |
|---|---|---|
| Shallow crustal quake under the city (Seattle Fault, about M7) | The regions closest to the fault receive no warning; the late-alert zone reaches a few tens of km around the epicentre | 0 s, 0 s |
| Deep quake under Puget Sound (like Nisqually 2001, M6.8) | First alert 11 s after the rupture begins; at most about 15 s in the regions of strong shaking, and half of the users 10 s or less | 10 s, 15 s |
| Offshore megathrust (Cascadia, M9) | Seattle receives less than 50 s at the lowest alert level; users alerted only for damage "typically less than 30 seconds" | 30 s, 50 s |

These are upper figures. We take 3 seconds off for telemetry and delivery. The report warns that the system could not yet size an M9 rupture when it was written, so the megathrust figures are the least certain.

## What the agent finishes in time

The agent starts every action the moment the message is in. How long each needs is our assumption (constants in `quake.py`): a message 1 s, blocking substation switching 2 s, opening fire-station doors 10 s, shutting gas valves 10 s, braking a light-rail train from 80 km/h at 1.3 m/s² 17 s.

| Quake | Usable seconds (typical, best) | Finished when the shaking starts (typical) | Train speed at shaking (typical, best) |
|---|---|---|---|
| Seattle Fault | 0, 0 | Nothing | 80 km/h, 80 km/h |
| Deep quake | 7, 12 | Message, substations. With the best case also doors and valves | 47 km/h, 24 km/h |
| Cascadia M9 | 27, 47 | Everything; trains stand | 0 km/h, 0 km/h |

**What follows from it.** For the quake under the city, nothing can be automated in time: that case has to be carried by the buildings and by where people live, which is what the plan does. The warning pays in the deep quake (trains slowed to about half speed, people warned) and fully only in the megathrust. An agent that promises more than this would be wrong.

**Assets the toolkit can list**: 712 grid cells under passenger rail, 210 of them in the liquefaction zone; 30 substations, 5 in the zone. Fire stations, gas valves and lifts are not in the toolkit's data: the action list names them, a city register would have to fill them in.

## The days after: triage

After the shaking, buildings on liquefiable ground are inspected before people go back in. The queue is the 100 m cells of the liquefaction zone that still carry residents, most residents first, with the footprints of #i48 that touch the zone on them.

| | Residents in the zone | Cells | Footprints to inspect | Days at 500 inspections a day |
|---|---|---|---|---|
| Today's city | 81,020 | 3,294 | 27,501 | 56 |
| Compact sponge plan | 6,426 | 168 | 243 | 1 |

500 a day is an assumption (50 teams, 10 outside inspections each). The plan's footprints are today's footprints on the cells that keep residents; new buildings of the plan are not drawn yet (#i99 counts buildings after the plan). The point holds either way: moving people off the fill shrinks the inspection queue from about eight weeks to a day.

## The days after: barge docks

Seattle is a port. Anna Hinge's safe-to-fail idea ([sea-the-change-thesis.md](sea-the-change-thesis.md)): plan in advance where prefabricated housing lands by water. A dock here is a shore cell (land next to a cell at least half water) on buildable ground outside the liquefaction and landslide zones: 685 candidates. Chosen by greedy coverage (the method of #i17) of the 6,426 residents who stay in the liquefaction zone, within 3 km as a straight line, a further dock only if it reaches 100 residents no other reaches.

| Dock | Lon, lat | Residents within 3 km | Added | Share of the cell in the coastal flood zone |
|---|---|---|---|---|
| D01 | -122.33841, 47.60307 | 5,786 | 5,786 | 0.06 |
| D02 | -122.33572, 47.62733 | 1,743 | 343 | 0.00 |
| D03 | -122.36626, 47.58151 | 129 | 113 | 0.10 |

Three docks reach 6,242 of the 6,426 (97%). D01 lies on the central waterfront and carries 90% alone; D02 is the second landing if D01 fails.

## Limits

| Limit | What it means |
|---|---|
| Warning seconds are the report's ranges, not a simulation | No epicentre, no wave travel time per cell; one figure for the whole city per quake type |
| Action times are assumptions | 10 s for doors and valves and the braking rate are ours; no operator data |
| No message feed is connected | The tool replays scenarios; it does not listen to ShakeAlert. Becoming a technical partner is an agreement with the USGS, not code |
| Docks: water depth, piers, cranes unknown | A shore cell says the ground is firm and wet next door, nothing about whether a barge can land. D02's coordinates lie at the south end of Lake Union by its position: reaching it by water needs the ship canal and the locks, which the toolkit data does not show (hypothesis, not checked against a chart) |
| Firm ground by zone only | "Outside the liquefaction zone" is the toolkit's zone on a 100 m cell; old fill under a single quay is not resolved |
| Triage counts footprints, not floor area or use | A tower and a shed count the same |
| Deaths, injuries, fire after the quake | Not modelled |

## Files

| Path | What |
|---|---|
| `response_agent/quake.py`, `test_quake.py` | The tool and 7 tests |
| `response_agent/results/seattle/quake.json` | Scenarios, settings, assets, triage, docks, sources and `call_id`s |
| `response_agent/results/seattle/quake_replay.json` | Per quake type, second by second from the message to the shaking |
| `response_agent/results/seattle/quake_docks.geojson` | The three docks as points for the twin |
| `data/calls/*-own-*.json` | Receipts `seattle.quake.*` |
