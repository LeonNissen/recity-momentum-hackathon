# Agentic design run: seattle

Back-end: claude -p, specialists sonnet, integrator opus. Rounds: 2. Agent cost reported by Claude Code: $1.90. Numbers: our own model on toolkit data (tools/designer.py, tools/scorecard.py); the score proxy is our own weighting, not the judges' score, and leaves Flair out.

## Start against end

| | Start (plan on main) | After the loop |
|---|---|---|
| Residents housed | 709,946 | 709,946 |
| Residents moved | 220,858 | 220,858 |
| Mean move, km | 0.46 | 0.46 |
| Residents in flood_river | 3 | 3 |
| Residents in flood_coast | 0 | 0 |
| Residents in liquefaction | 654 | 654 |
| Residents in landslide | 6,052 | 6,052 |
| Residents in wildfire | 19 | 19 |
| Built m² in flood_river | 4,807,058 | 4,807,058 |
| Built m² in flood_coast | 1,472,256 | 1,472,256 |
| Built m² in liquefaction | 4,629,965 | 4,629,965 |
| Built m² in landslide | 2,297,625 | 2,297,625 |
| Built m² in wildfire | 180,569 | 180,569 |
| Density cap (after the height fit) | 320 | 320 |
| Floors of new blocks, median | 8 | 8 |
| New homes ground, ha | 922 | 922 |
| Trees kept on new ground, ha | 102 | 102 |
| Residents within 800 m of a shelter | 93.6% | 95.7% |
| Zone residents within 800 m of a shelter | 93.9% | 94.0% |
| Residents within 500 m of a stop | 20.0% | 23.7% |
| Residents within 300 m of green | 96.8% | 97.8% |
| Rooftop solar outside floods, GWh/yr | 2,864 | 2,864 |
| Solar fields, GWh/yr | 0.0 | 0.0 |
| Tree cover, ha | 9,735 | 9,735 |
| Biomass, MgC | 823,118 | 823,118 |
| Score proxy: hazard | 23.08 | 23.08 |
| Score proxy: smart | 11.64 | 11.90 |
| Score proxy: sustainable | 15.00 | 15.00 |
| Score proxy: stays_penalty | -0.00 | -0.00 |
| Score proxy: total | 49.72 | 49.98 |

## Rounds

### Round 1: kept integrator

| Agent | Proposal | Checker | Proxy change |
|---|---|---|---|
| hazard | Widen the setback margin from 1 to 2 cells so the 6,052 residents still in landslide zones move out, and add three zero-hazard shelters for people who stay in landslide or liquefaction zones. | refused: flood_river: built m2 rises against the current plan; landslide: residents rise against the current plan (6,052 to 6,069); landslide: built m2 rises against the current plan | +0.033 |
| housing | No change: everyone is housed, moves are short, and the blocks are already mid-rise, so I am leaving the settings alone. | passed | +0.000 |
| smart | Add transit stops where the most residents are still beyond 500 m of one, and two shelters on hazard-free ground. Stop coverage (19.96%) is the weakest Smart number, while green within 300 m is already 96.79%, so I place no parks. | passed | +0.115 |
| sustainable | No change: the Sustainable score proxy is already at its 15.0 maximum, and the available solar-field and park candidates would add little. | passed | +0.000 |
| flair | Add two neighbourhood parks on hazard-free cells in the dense core, which are the best-loved places for the most residents, and leave block form and freed-land settings unchanged because they already pass every lock. | passed | +0.028 |
| integrator | Add four transit stops and two shelters (from Smart) and two parks in the dense core (from Flair), all on hazard-free land, to raise transit, shelter and green access; drop the refused margin widening. | passed | +0.143 |

### Round 2: kept integrator

| Agent | Proposal | Checker | Proxy change |
|---|---|---|---|
| hazard | Leave the setback rules alone, since widening the margin was refused last round for raising landslide and flood_river numbers, and add two shelters on zero-hazard cells to serve residents who stay in landslide and liquefaction zones. | passed | +0.019 |
| housing | No change: everyone is housed, moves are short and the blocks are already mid-rise, so I am leaving the settings alone. | passed | +0.000 |
| smart | Add five transit stops in the biggest uncovered clusters, since stop coverage (22.14%) is the weakest Smart number, plus three hazard-free shelters in separate areas. No parks, because green within 300 m is already 97.54%. | passed | +0.101 |
| sustainable | No change: the Sustainable proxy is already at its 15.0 maximum, tree cover and biomass equal today's, and the solar-field candidates are 0.7 ha each and would add almost nothing. | passed | +0.000 |
| flair | Add two more hazard-free parks in districts away from the dense core (north at park:15597, south-east at park:30791), so each neighbourhood gets its own loved node. Block form and freed-land settings stay as they are, because they already pass every lock. | passed | +0.011 |
| integrator | Add five hazard-free transit stops and four hazard-free shelters to lift the weakest Smart number (stop coverage) and shelter reach, plus two hazard-free parks outside the core, while leaving all style and rule settings unchanged. | passed | +0.116 |

## Final plan settings

```json
{
 "style": {
  "cap": 350,
  "site_coverage": 0.5,
  "max_floors": 8,
  "green_reserve": 0.1,
  "freed_land_becomes": "wetland",
  "freed_dry_land_becomes": "park"
 },
 "rules": {
  "receive_outside": [
   "flood_river",
   "flood_coast",
   "liquefaction",
   "landslide",
   "wildfire"
  ],
  "margin_cells": 1,
  "edge_m": 300
 }
}
```

Projects added by agents: 19

- r1-merge-1 transit_stop (cell 31547), by integrator:smart+flair: This is the candidate that adds the most residents in stop reach (4421.6). It has zone_share_max 0.0, so it sits outside every hazard zone. It targets stop_share of 0.1996. [Smart: People Near Frequent Transit (500 m), Smart: Transit off the hazard footprint]
- r1-merge-2 transit_stop (cell 27539), by integrator:smart+flair: It adds 4039.2 residents in reach in a different part of the city from the first stop, so the two do not overlap much. It has zone_share_max 0.0. [Smart: People Near Frequent Transit (500 m), Smart: Transit off the hazard footprint]
- r1-merge-3 transit_stop (cell 36877), by integrator:smart+flair: It adds 3712.7 residents in the south of the city, where the other chosen stops do not reach. It has zone_share_max 0.0. [Smart: People Near Frequent Transit (500 m), Smart: Transit off the hazard footprint]
- r1-merge-4 transit_stop (cell 28988), by integrator:smart+flair: It adds 3290.3 residents on the dense central corridor. It has zone_share_max 0.0. [Smart: Corridors on density, Smart: People Near Frequent Transit (500 m)]
- r1-merge-5 shelter (cell 10015), by integrator:smart+flair: It adds 3237.4 residents within 800 m. It has zone_share_max 0.0, so it is outside every hazard zone. It targets shelter_share of 0.9356. [Smart: Walk to safety in time (800 m), Smart: Shelters outside every hazard]
- r1-merge-6 shelter (cell 16899), by integrator:smart+flair: It adds 3070.6 residents within 800 m in the west of the city. It has zone_share_max 0.0 and sits away from the first shelter. [Smart: Walk to safety in time (800 m), Smart: Shelters outside every hazard]
- r1-merge-7 park (cell 28464), by integrator:smart+flair: This is the highest-reach candidate. It has no hazard-zone share and low tree cover, so a new park adds the most shade and green to a dense, treeless area. Make it a sponge garden with a sunken rain basin, so it is a cloudburst park as well as a place to meet. It serves as a 15-minute-city node and a landmark for the area. [F7, F4, F13, F1]
- r1-merge-8 park (cell 28111), by integrator:smart+flair: This cell is next to the first park and also hazard-free. Together they form a short green chain that works as a path in Lynch's sense, and it ties the dense blocks to the shared open space. It adds a second activity pocket within walking distance of many homes and doubles as quake-day open ground. [F9, F1, F6]
- r2-merge-1 transit_stop (cell 28453), by integrator:smart+hazard+flair: It adds the most residents of any stop candidate (2,987.0) and sits on hazard-free ground (zone_share_max 0.0). [Smart: ITDP People Near Frequent Transit, Smart: Off the hazard footprint]
- r2-merge-2 transit_stop (cell 17469), by integrator:smart+hazard+flair: It adds 2,636.5 residents in the north-east, away from the downtown stop. Its zone_share_max is 0.0. [Smart: ITDP People Near Frequent Transit, Smart: Off the hazard footprint]
- r2-merge-3 transit_stop (cell 24973), by integrator:smart+hazard+flair: It adds 2,100.7 residents in the mid-city. Its zone_share_max is 0.0. [Smart: ITDP People Near Frequent Transit, Smart: Off the hazard footprint]
- r2-merge-4 transit_stop (cell 47789), by integrator:smart+hazard+flair: It adds 1,644.7 residents in the south, where no other candidate overlaps it. Its zone_share_max is 0.0. [Smart: ITDP People Near Frequent Transit, Smart: Off the hazard footprint]
- r2-merge-5 transit_stop (cell 8622), by integrator:smart+hazard+flair: It adds 1,533.0 residents in the north. Its zone_share_max is 0.0. [Smart: ITDP People Near Frequent Transit, Smart: Off the hazard footprint]
- r2-merge-6 shelter (cell 19901), by integrator:smart+hazard+flair: Zero-hazard cell (zone_share_max 0.0) with the largest number of added residents served, so it reaches more people who stay in landslide or liquefaction zones. It does not add a building to any zone. [H10, H1]
- r2-merge-7 shelter (cell 31526), by integrator:smart+hazard+flair: It adds 2,793.9 residents in the downtown core. Its zone_share_max is 0.0. [Smart: Walk to safety in time, Smart: Shelters outside every hazard]
- r2-merge-8 shelter (cell 13288), by integrator:smart+hazard+flair: It adds 2,491.0 residents in the north-west, away from the other two shelters. Its zone_share_max is 0.0. [Smart: Walk to safety in time, Smart: Shelters outside every hazard]
- r2-merge-9 shelter (cell 18945), by integrator:smart+hazard+flair: Zero-hazard cell with no tree cover, so no trees are lost. It is the second-largest in residents served, and it adds capacity for zone residents without moving anyone into a hazard. [H10, H1]
- r2-merge-10 park (cell 15597), by integrator:smart+hazard+flair: A northern park gives that district its own green node, and it is a hazard-free cell with no tree loss. Spreading parks beyond the core keeps the city from reading as one centre only. [F1, F7]
- r2-merge-11 park (cell 30791), by integrator:smart+hazard+flair: A south-east park makes a neighbourhood common on hazard-free ground, so the nearby residents can reach green space on foot. It also works as open space after a quake. [F7, F6]
