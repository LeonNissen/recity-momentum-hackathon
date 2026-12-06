# Inside Seattle 2080

The left image shows the regular map. The right reveals proposed timber shear walls in orange and concrete cores in blue. Only the inspection views use these colors.

![Neighborhood and X-ray](Neighborhood.png)

![Two buildings with their outer walls opened for inspection](Cutaway.png)

Download [Compare.html](Compare.html) and open it locally to slide between matched views, including the exterior with reinforcement off and on. The file works offline.

## Blender

- Open [Reinforcement detail.blend](Reinforcement%20detail.blend) to inspect one example of each assembly side by side.
- [Reinforcement.blend](Reinforcement.blend) contains the editable citywide collection at the film snapshot's exact coordinates. Enable the monitor for **Seismic reinforcement** in the Outliner. Leave **Components** disabled. To inspect one tile, select it and use Local View (Numpad /).
- For the matching film city, append **Collection → Seismic reinforcement** under **Proposed**. Check the collection's `modelId` against the city's embedded plan first. The snapshot starts with `77c254b1`. Skip this step if the collection is already present.
- For the current city, run `make future-export` at the repository root. The exporter fits new positions from that city's roofs and uses only the four reusable storey assemblies from the library. Open `runs/seattle-2080/Seattle-2080.blend`. The layer starts disabled for both viewport and render. The browser map and Today comparison are unchanged.

## Scope

The pictured film snapshot has 85,673 timber assemblies and 41,175 concrete cores across 463,473 storeys. That covers 126,848 of 174,908 proposed building records, or about 64% when including 24,822 retained footprints. Counts can change with the plan. The point attribute `plan_row` indexes the embedded architecture table from zero.

The fitter matches top roofs by elevation and position, skips ambiguous or undersized matches, and checks the assembly footprint against the roof boundary and courtyard holes. These are illustrative seismic concepts. No structural analysis, soil assessment, occupancy guarantee or change to hazard scores is implied.
