# Ring City in Seattle 2080

Asked for by Florian on 5 December 2026: "think of ideas from EPCOT like underground transportation, vehicles and trucks separated, trains that run all the time", then "adjust the other futuristic buildings and design principles from the research and build the new model directly in our app". It is a **layer over the Compact Sponge proposal** in the Seattle 2080 viewer (`twin/future.html`, button **Show Ring City layer**). It reuses the Flair concepts of [flair-buildings.md](flair-buildings.md) and the principles of [city-design-principles.md](city-design-principles.md). The first EPCOT notes are in the same Flair doc (section "Design inspiration: Walt Disney's EPCOT (1966)").

## Current viewer

Open `future.html#sky-rail` for the station, `#commons` for the Powerhouse or `#ring-city` for the network. Use **Visit a Sky Rail station** in the Ring City panel to follow each service in stop order. The optional layer uses the buildings, canopies, transport and water meshes in the exported proposal. The solver and the Today model stay unchanged.

| Element | How placement works |
|---|---|
| Elevated metro | The northern trunk continues onto the Lake branch on one guideway. Where a raised route cannot serve two accessible platforms, the proposal continues underground. Curves bend around tall buildings. Both ends of each span clear the highest projected obstruction across its width. The vertical profile limits grade to 5.5%. Piers shift along or beside the line to find vacant ground. |
| Stations | Each raised platform has a lift and a paved approach to a street or path. Glazed terminal walls and canopies enclose the buffers. Extra transfer stations have X identifiers and do not change the original planning inputs. The overview shows schematic underground services in blue and station connections in gold. Reach uses straight-line distance from population cells to displayed entrances. |
| Trains | One four-car shuttle per raised stretch stops at every platform and reverses at the two terminal platforms. Passengers change services at underground connections. Three shorter trains circulate on the continuous monorail loop. The loop searches for low corridors near Westlake, Seattle Center and South Lake Union. |
| Commons | The tower and ribbed vault share a fitted plot near S01. The earlier bridges to approximate housing cell centres are omitted because those points do not identify roof landings. |
| Valley and cable car | The Heron Line links observation decks. Freight runs above the retained industrial blocks. Cable spans allow for sag and the suspended cabins. |

The fitted scene is an architectural study. Exact parcels, subsurface connections, foundation design, accessible walking routes and service capacity remain unverified. The exporter reports actual counts and distances in the Ring City JSON.

## Earlier concept

The design notes, reach figures and stills below describe the original concept. The current viewer recomputes placement and reach on export.

![Original Powerhouse and Commons at dusk](img/ring-city-commons-dusk.jpg)

![Original raised metro at dusk](img/ring-city-sky-rail-dusk.jpg)

## Principles from the research, applied

| Principle | Where it comes from | What the layer does with it |
|---|---|---|
| Avoid first, then retreat (H1, H2) | city-design-principles, hazard-proof | Nothing is added to a hazard cell that the design does not answer; stations, halls and the tower are asserted clear |
| Homes never in a flood zone (plan rule) | flair-buildings.md | The Freight Gate and Pump Grove stand where the plan keeps no resident |
| Every new block near transit (S-transit) | Smart criteria | Reach is computed, see below |
| Services in step with people (R4) | Re-housing principles | The 86 halls double as cooling, smoke and blackout refuges, the Flair F04 concept |
| Keep landmarks and heritage (Flair identity) | flair-buildings, heritage rule | The raised metro is kept out of historic-district cells (the solver's heritage mask). Stops and halls themselves are **not** tested against the districts yet, so a hall could stand in one. Open item |
| One story for the fly-through | design principles, page 1 | Camera buttons **Ring City**, **Commons**, **Sky rail** and **Valley**; trains move along the sky stretches and the monorail |

## The honest finding: the 22 plan stops are not enough

Share of residents within walking reach of a station, our own arithmetic on the plan's cells:

| Reach | Today | Proposal |
|---|---|---|
| 500 m | 14% | 20% |
| 1 km | 31% | 37% |

The plan's siting picks 22 stops for the residents each one adds, not for a city-wide network. The ITDP people-near-transit metric the research cites targets far more than 20% at 500 m, so a real Ring City needs many more stations, or a different one-per-village rule. This is the first thing to change before anyone shows the figure as a strength. The layer prints it as it is.

## Path-traced stills

Real Cycles renders (not viewer screenshots) of the same files the viewer loads: the proposal, plus the Ring City layer, under a low-sun sky with haze and bloom, on the realistic materials of the viewer proposal. Rails, stations and the Powerhouse windows are emissive. Each shot is 1920x1080 at 160 samples and takes about 15 s on an Apple M5 Pro (Metal GPU), plus a few seconds to load the 280 MB proposal.

![Powerhouse tower and Commons, low sun](img/ring-city-render-commons.jpg)

![The raised metro through the U District, low sun](img/ring-city-render-sky.jpg)

![Downtown and the northern sky rail from Elliott Bay](img/ring-city-render-overview.jpg)

Reproduce one frame (needs `make twin-data` first, uses `bpy` from PyPI, no Blender install):

```bash
make ring-still RING_SHOT=sky ARGS="--res 1920x1080 --samples 160 --out runs/ring/sky.png"
```

Shots: `commons`, `sky`, `overview`, `valley`, plus `commons_blue` and `sky_blue` (a lit blue-hour look; with the realistic materials the city is too dark there to show, so no stills are kept of it). Code: [tools/model3d/ring_render.py](../../tools/model3d/ring_render.py), which reuses the sky, haze and compositor of `render.py`. Far views lose the thin Ring lines in haze or in the dark; a rail is a few metres wide.

## Rebuild and check

Run `make future-export` for the full model. With the prepared terrain and current proposal already present, rebuild just the optional layer and inspect the saved geometry with

```bash
uv run python tools/model3d/ring_export.py
uv run python tools/model3d/check_ring.py
cd twin
npm run future:portable
```

The audit compares projected Ring triangles with the city meshes and checks the train corridor against the layer itself. Water contact at foundations is allowed. The audit follows shared three-dimensional vertices from every entrance through lifts, boarding points and underground links. It checks terminal stopping distances, street landing heights, rail grade and loop closure. Underground alignments and transfers are illustrative and trains are animated above ground only. It does not certify engineering feasibility or every contact between decorative elements.
