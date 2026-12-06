# Simulation experiments: what the open-source simulators really do

> Written before the Seattle decision of 5 December: current Seattle numbers are in [docs/research/seattle-design.md](seattle-design.md) and [README.md](../../README.md)

5 December 2026, ticket #i23. Felix: "lass uns mal paar open source repos runterladen mit denen man simulationen ausführen kann und wenn die auch so models haben, um zu schauen was die alles so können. einfach mal rumprobieren und experimente durchführen." Later the same day: "lass uns auch echte angriffsszenarien mit reinnehmen, e.g. auch manipulation von einem anderen staat, e.g. elektrizität grid angegriffen" (ticket #i24).

This closes the gap of [open-source-solutions.md](open-source-solutions.md), where nothing was installed or run. Here everything in the tables was installed and run, or it says why not.

**No city is decided (#i2).** The test area is a box around Kōchi, picked only because its flood layers are the finest of the candidates. Every script takes its input files as arguments and runs on any city.

## How to read the numbers ([EVID-1], [CHK-2])

- **Run times:** measured once, on Felix's MacBook (Apple silicon, 15 cores) unless fwork is named. Wall-clock of the whole script or of the part named
- **Toolkit inputs:** five logged calls, receipts in `data/calls/`, files in `data/toolkit/` (table below)
- **Results of the simulations are not facts about a city.** They come from our own models with assumptions that are named in each script. The brief only accepts numbers that trace to the toolkit, or own data where "the log shows the source and the step". None of the numbers below has been logged as an own-data number; before one is shown in the twin it needs `calllog.py own` and a second look at the assumptions
- **Residents** are sums of the toolkit's population band over a mask. That part does trace to the toolkit

## Summary

1. **We can run simulations today, on toolkit data alone.** A flood raster, a road network and a power grid from `export_grid` and `export_features` were enough for five working simulations. No second data source was needed
2. **Best result: the rising-water animation.** A plain "bathtub" model on the toolkit's elevation band reproduces the toolkit's own coastal flood zone (overlap 0.896 at +2.5 m) and renders 25 frames in 3 seconds. It gives the fly-through its strongest picture and its numbers per frame are toolkit sums
3. **Evacuation is the second-best visual and gives a Smart number.** SUMO moved 4,000 cars out of the flood zone on a network built from the toolkit's roads: with 3 shelters 95% arrived after 91 minutes, with 8 shelters after 59 minutes
4. **The attacked-grid scenario works as an outage study** on the toolkit's substations and power lines, and the microgrid answer can be sized in under a second with PyPSA. The toolkit's grid data is thin: 4 of 13 substations in the test box have no mapped line
5. **Nothing with released weights for city planning was usable.** The reinforcement-learning planner ships no weights and trains too slowly on a CPU. CityLearn ships small trained building models inside its dataset, which is the only "model" that ran
6. **Micropolis was not run** (time). Its engine has no browser dependency, so a headless run in Node looks possible; that is a hypothesis

## What ran

| Tool | Version, licence | Kind | Machine | Time to first result | What came out | Verdict |
|---|---|---|---|---|---|---|
| Bathtub flood (own, numpy and scipy) | no repo | Sea rises, connected low ground floods | Mac | 3 s for 25 levels with frames | Residents under water per level, an animation, overlap 0.896 with the toolkit's coastal zone | **Use** |
| [landlab](https://github.com/landlab/landlab) OverlandFlow | 2.12.0, MIT | Shallow-water flow on a raster | Mac | 26 to 38 s for 2 simulated hours on 261,000 cells | Depth every 10 minutes, 27,930 residents in water over 0.3 m after a 100 mm cloudburst | **Use for one scene**, with the limits below |
| [pysheds](https://github.com/pysheds/pysheds) | 0.5, GPL-3.0 | Height above nearest drainage (HAND) | Mac | 3 s, after a shim for numpy 2 | A river flood screen; overlap with the toolkit's river zone 0.59 at 3 m, 0.71 at 8 m | **Drop** (the toolkit's map is better, GPL) |
| [SUMO](https://github.com/eclipse-sumo/sumo) | 1.29.0, EPL-2.0 | Microscopic traffic | Mac | 48 s network build, 35 to 90 s per run | Arrival curve of 4,000 evacuating cars, 3 against 8 shelters | **Use** |
| [PyPSA](https://github.com/PyPSA/PyPSA) with HiGHS | 1.4.0, MIT | Power system sizing | Mac | 0.4 s per solve | Solar and battery size for a district that must survive a 24 h and a 72 h grid cut | **Use** |
| [CityLearn](https://github.com/citylearn-project/citylearn) | 3.9.3, MIT | Building energy with batteries, built-in outage mode | Mac | 8 s for four one-week runs | Unserved energy during a 24 h outage: 66% of demand | **Borrow** the outage metric, drop the tool |
| Grid outage N-1 and N-2 (own, networkx) | no repo | Which substation loss darkens most residents | Mac | 0.2 s | Residents dark per lost substation, a map | **Use**, after the data gap is handled |
| [DRL-urban-planning](https://github.com/tsinghua-fib-lab/DRL-urban-planning) | commit of 2025-01-03, MIT | Reinforcement-learning land-use planner | fwork | Third install attempt; baselines 3 s each | Three rule baselines wrote a plan; training reached no checkpoint in the time box | **Drop** |
| [micropolisJS](https://github.com/graememcc/micropolisJS) | GPL-3.0 | SimCity-style city builder | Mac | cloned and read, not run | Nothing | **Open** |

Not tried: CityFlow (needs a C++ build with cmake, which fwork lacks; SUMO covers traffic), ANUGA and LISFLOOD-FP (landlab covers the shallow-water case), gym-city (needs GTK and swig, not on fwork).

## Toolkit calls behind the experiments

| Call | `call_id` | What |
|---|---|---|
| `export_grid`, box 133.48 to 133.60 E, 33.52 to 33.59 N, 20 m | `06fb292fefabdd74` | elevation, flood_river with its zone, rp10, rp100, flood_coast, population, water_occurrence: 669 x 391 cells, 87 km², 208,716 residents |
| `export_grid`, box 133.42 to 133.68 E, 33.48 to 33.64 N, 100 m | `86df161902726679` | population: 290 x 179 cells, 428 km², 371,435 residents |
| `export_features` substations, same large box | `67278030bffd1ded` | 13 substations, 6 with a name, 4 with a voltage |
| `export_features` power_lines, same large box | `88d7d5626750e375` | 83 lines: 33 at 66 kV, 9 at 187 kV, 4 at 110 kV, 37 without a voltage |
| `export_features` roads, box 133.515 to 133.565 E, 33.545 to 33.575 N | `b85be5addf55e5a9` | 10,477 road segments in 15 km², attributes `class`, `id`, `name` only |

What we learned about the toolkit on the way:

- `building_height_100m` in an `export_grid` call stayed "waiting on an Earth Engine export" for four calls over about five minutes, and blocked the other seven layers of that call. Ask for it in a call of its own
- With three sessions calling at once the server answered "you already have 2 slow calls running". Retry after 10 seconds
- `export_features` returns whole features, so a power line runs past the box it was asked for
- The elevation layer is a surface model: it includes buildings and trees. Water in our models flows around buildings but also around tree crowns
- `tools/calllog.py` failed its first real download with HTTP 403 (the CDN refuses urllib's default User-Agent); fixed on `main` by the calllog session

## 1. Flood on a raster

Script: [`tools/experiments/flood_on_toolkit_raster.py`](../../tools/experiments/flood_on_toolkit_raster.py). Input: one `export_grid` GeoTIFF. Wall-clock for all three models with all frames: 64 s.

### Bathtub: the sea rises

A cell floods when it lies below the water level and is connected to permanent water (the toolkit's own rule: water in 75% of months or more).

![Sea level +2.5 m](img/sim-bathtub-250.png)

Animation of all 25 levels: [img/sim-bathtub.gif](img/sim-bathtub.gif).

| Sea level | Residents under water (of 208,716 in the box) | Overlap with the toolkit's `flood_coast` zone |
|---|---|---|
| +0 m | 4,045 | 0.331 |
| +1 m | 8,264 | 0.524 |
| +2 m | 28,308 | 0.853 |
| +2.5 m | 34,816 | 0.896 |
| +3 m | 54,096 | 0.735 |
| +4 m | 75,034 | 0.606 |
| +6 m | 106,710 | 0.480 |

Overlap is intersection over union of the two masks. The best match at +2.5 m says the toolkit's worst-case coastal zone (1-in-1000-year storm tide on 2100 sea level) behaves like a still water level of about 2.5 m in this box. That is our reading, not a toolkit statement, and the toolkit also lowers the level by 0.5 m per km inland, which the bathtub does not.

Why this is the one to build in: the final frame can be the toolkit's own zone, so the animation ends on a number with a receipt, and every frame before it is a sum of the toolkit's population band. It needs no solver and no second data source.

### landlab OverlandFlow: a cloudburst

100 mm of rain in one hour on every cell, two hours simulated, Manning's n 0.05, on the box reprojected to 20 m UTM cells. 4,982 time steps on 261,000 cells in 26 s (38 s on the first run).

![Cloudburst after two hours](img/sim-overland-120.png)

Animation: [img/sim-overland.gif](img/sim-overland.gif). Residents in water deeper than 0.3 m: 460 after 10 minutes, 12,164 after 30, 27,681 after 60, 27,930 after 120.

Limits: no drains, no infiltration, no river inflow from upstream, and the surface model makes every tree a wall. The maximum depth of 13.4 m sits in pits of the surface model and is an artefact. Good for a film scene that shows where water collects; not a number to score with. The scored flood numbers stay the toolkit's.

### pysheds: height above nearest drainage

pysheds 0.5 crashes on numpy 2.4 (`module 'numpy' has no attribute 'in1d'`); one line in our script works around it. Channels were defined as cells draining more than 2,000 cells.

![HAND against the toolkit](img/sim-hand-vs-toolkit.png)

| HAND below | Overlap with the toolkit's `flood_river` zone | Residents |
|---|---|---|
| 1 m | 0.324 | 49,079 |
| 3 m | 0.592 | 112,586 |
| 5 m | 0.685 | 142,093 |
| 8 m | 0.714 | 164,113 |

The toolkit's river zone holds 145,907 residents in this box. HAND is a rough screen and never matches better than 0.71; it adds nothing the toolkit's 90 m river map does not already give.

## 2. Evacuation with SUMO

Script: [`tools/experiments/sumo_evacuation.py`](../../tools/experiments/sumo_evacuation.py). `pip install eclipse-sumo sumolib` brings the binaries; no system install.

The toolkit's roads were enough to build a network: 10,477 segments, of them the drivable classes, became 4,443 junctions and 12,956 directed edges (688 lane-km) through `netconvert` in 48 s. The toolkit gives no lanes, speed limits or one-way flags, so these are assumed per road class in the script and every road is two-way.

Demand: 15,538 residents live in the toolkit's coastal flood zone inside the road box. At 2.5 residents per car (assumption) that is 6,215 cars; 4,000 were simulated (64%) to keep a run short. All leave within 30 minutes and drive to the nearest shelter. Shelters are edges beside dry ground at 8 m or higher, spread far apart by a simple rule.

![SUMO evacuation](img/sim-sumo-evacuation.png)

| | 3 shelters | 8 shelters |
|---|---|---|
| Cars arrived within 3 hours | 3,993 of 4,000 | 3,988 of 3,995 |
| Minutes until 50% arrived | 41.0 | 25.7 |
| Minutes until 95% arrived | 90.6 | 58.5 |
| Mean trip | 30.1 min, 2.92 km | 12.8 min, 1.40 km |
| Mean time lost in traffic | 25.8 min | 10.6 min |
| Wall-clock of the run | 90 s | 35 s |

Seven cars in each run had not arrived when the three simulated hours ended. The last arrival at 178.8 minutes is therefore the cut-off, not a result.

What this gives the project: a "why here" number for shelter siting (Smart 15) and a film scene, since SUMO writes every car's position per second (`--fcd-output`, not switched on here) and deck.gl's TripsLayer can replay it. Hypothesis, not tried: the same run with flooded roads closed.

## 3. Power: an attacked grid and a microgrid answer

Felix asked for man-made scenarios, his example an attacked electricity grid. It is modelled from the defender's side only: what goes dark when parts fail, and what keeps a district lit. The brief does not score it under Hazard-proof; it counts as a Flair feature "beyond the minimum" and under Smart (power).

### Which substation loss darkens most residents

Script: [`tools/experiments/grid_outage_nk.py`](../../tools/experiments/grid_outage_nk.py). A graph of the toolkit's 13 substations and 83 power lines. Each 100 m population cell hangs on its nearest substation (assumption: the toolkit has no distribution network). Power enters at the 187 kV substation and wherever a line leaves the box.

![Grid outage map](img/sim-grid-outage.png)

| Case | Residents dark (of 371,435) |
|---|---|
| Nothing removed | 108,840 (29%): substations 5, 6, 10 and 11 touch no mapped line |
| Worst single loss (substation 8, 66 kV) | 148,771 (40%), of which 39,931 are added by the loss |
| Worst pair (substations 3 and 8) | 188,375 (51%), of which 79,535 are added |

The first row is the finding: the method works in 0.2 s, but in this box 29% of residents hang on substations that the data does not connect to anything. Only 45 of 83 lines pass within 300 m of a substation. So the darkened share is a statement about OpenStreetMap coverage as much as about the grid. For the chosen city, check this row first; a US or German city is likely better mapped (not verified).

In this graph no single substation cuts off another one: each loss darkens only its own area. Real redundancy cannot be read from this data.

### What keeps a district lit: PyPSA

Script: [`tools/experiments/pypsa_microgrid.py`](../../tools/experiments/pypsa_microgrid.py). One bus, a district with 10 MW peak load, at most 25 MW of rooftop solar, a battery, the grid, and load shedding priced at 10,000 € per MWh. Two weeks at hourly steps. **Every input is an assumption** named at the top of the script.

![PyPSA microgrid](img/sim-pypsa-microgrid.png)

| Grid cut | Solar | Battery | Load served during the cut | Solve time |
|---|---|---|---|---|
| none | 25 MW | 26.9 MWh | no cut | 0.42 s |
| 24 hours | 25 MW | 88.8 MWh | 100% | 0.41 s |
| 72 hours | 25 MW | 212.2 MWh | 100% | 0.39 s |

The tool does what #i18 needs: change one number and the storage size follows. With real inputs (the toolkit's `solar_pvout`, roof area from exported buildings, a sourced load) the output becomes "this district stays lit for 72 hours with X MWh", which is the before and after of #i24.

### CityLearn: buildings through an outage

Script: [`tools/experiments/citylearn_outage.py`](../../tools/experiments/citylearn_outage.py). The 2023 challenge dataset: 3 buildings with solar, batteries and heat pumps, and a small trained neural network per building for indoor temperature (needs PyTorch, 6.6 s to load). One week, with and without a 24-hour grid outage in hours 48 to 71.

| Controller | Grid | Net grid energy | Unserved share of demand in the outage | Share of hours with discomfort |
|---|---|---|---|---|
| Business as usual | on | 542.1 kWh | 0 | 0.056 |
| Business as usual | cut 24 h | 468.0 kWh | 0.656 | 0.169 |
| Rule-based | on | 1,114.9 kWh | 0 | 0.883 |
| Rule-based | cut 24 h | 951.4 kWh | 0.674 | 0.764 |

The stochastic outage model drew no outage in a week, so the outage was set by a small subclass. The built-in rule-based controller is worse than doing nothing on this dataset. The tool wants per-building load, weather and device data that the toolkit does not have. Borrow the metric "unserved energy during an outage"; do not build on the tool.

## 4. A planner with a model: DRL-urban-planning

Script: [`tools/experiments/fwork_drl_urban_planning.sh`](../../tools/experiments/fwork_drl_urban_planning.sh), on fwork in `~/experiments/drl-urban-planning`, tmux session `mrc-sim-drl`.

- **No trained weights are released.** The repo ships training code, three test communities as pickle files and two finished plans as GeoJSON
- Install took three attempts: uv refused `setuptools==59.5.0` when the PyTorch index was given alongside PyPI, then `libpysal` failed on a new scipy (`cannot import name 'inf' from 'scipy'`). Working set: Python 3.10, torch 1.13.1 CPU, numpy below 1.24, scipy below 1.11, shapely below 2, geopandas below 0.13
- The three rule baselines (centralized, decentralized, geometric set coverage) each ran in 3 s on the HLG community and wrote a plan file. They print no score
- Training with 8 workers: after 5 minutes 45 seconds each worker had finished about 108 episodes of the 500 one iteration asks for, and the config asks for 1,000 iterations. **INCONCLUSIVE** as a result, clear as a verdict: not trainable on fwork this weekend
- Its input is a hand-prepared community of blocks and roads, with no hazard mask, populations or heights

Verdict: drop, as [open-source-solutions.md](open-source-solutions.md) guessed. What to borrow is its reward: share of homes within walking distance of each service ("life circle") and share near green space. Both can be computed on our redesign as Smart and Sustainable numbers.

## 5. City builder: Micropolis, not run

[micropolisJS](https://github.com/graememcc/micropolisJS) was cloned and read. Checked in the source: the engine files (`simulation.js`, `mapGenerator.js`, `gameTools.js`, `disasterManager.js`) import no browser objects; disasters include flood, fire, earthquake, meltdown and plane crash; the flood spreads from a random water tile for 30 cycles by chance, with no elevation. Not done: a headless run. Whether Node runs the TypeScript parts without a build is not verified.

Even if it runs, it is a game on a random 120 x 100 tile map with no link to a real city, so it could only serve as a toy benchmark for an agent. Low priority.

## What is worth building into the project

| Piece | From | Earns | Effort (estimate) |
|---|---|---|---|
| Water-level animation in the twin: the bathtub frames as a draped image or a rising plane, ending on the toolkit's zone | section 1 | Flair 40 | 2 to 3 h in the twin |
| Evacuation scene and shelter numbers: SUMO on toolkit roads, before and after our shelter plan | section 2 | Smart 15, Flair | 3 to 4 h, feeds #i17 |
| Grid-loss scene: districts going dark, microgrids staying lit, storage sized by PyPSA | section 3 | Flair, Smart | 3 to 4 h, #i24 and #i18 |
| Cloudburst scene from landlab, shown as illustration without a scored number | section 1 | Flair | 1 h |

For each, the residents count is a toolkit sum; the travel times, storage sizes and depths are our own model output and need the `calllog.py own` route with source and step before they appear anywhere.

## Reproduce

```bash
uv venv --python 3.12 /tmp/sim && uv pip install --python /tmp/sim/bin/python \
  landlab pysheds rasterio matplotlib imageio scipy geopandas networkx pypsa highspy eclipse-sumo sumolib
T=data/toolkit
G=$T/20261205T233332Z-export_grid-865ac9/grid_20m_d70abd34.tif
/tmp/sim/bin/python tools/experiments/flood_on_toolkit_raster.py $G /tmp/out/flood
/tmp/sim/bin/python tools/experiments/sumo_evacuation.py \
  $T/20261205T233945Z-export_features-aedf17/roads_f02fe5e8.geojson $G flood_coast /tmp/out/sumo
/tmp/sim/bin/python tools/experiments/grid_outage_nk.py \
  $T/20261205T233654Z-export_features-ba0c0c/substations_552728fd.geojson \
  $T/20261205T233654Z-export_features-73d5ed/power_lines_b2476778.geojson \
  $T/20261205T233714Z-export_grid-bb5fba/grid_100m_34b50195.tif /tmp/out/grid
/tmp/sim/bin/python tools/experiments/pypsa_microgrid.py /tmp/out/pypsa
```

CityLearn needs its own environment (Python 3.11, `CityLearn` and `torch`). The scripts are experiments, not part of `make check`.
