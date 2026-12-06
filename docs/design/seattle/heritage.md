# Heritage rule: Seattle's historic districts stay standing, residents in a zone move

Made by `tools/heritage.py` (#i76). The toolkit has no historic layer, so the districts are own data: City of Seattle, Historic and Special Review Districts (Seattle GeoData, layer 23 of Zoning_Overlays-Historic-Special_Review_Districts), [source](https://services.arcgis.com/ZOyb2t4B0UYuYNYH/arcgis/rest/services/Zoning_Overlays-Historic-Special_Review_Districts/FeatureServer/23), Public Domain Dedication and License (PDDL), as listed on catalog.data.gov/dataset/historic-and-special-review-districts. The city states this is not an official zoning map. Properties cut to name, code, type and code chapter; geometry unchanged.

A 100 m cell belongs to a district when the district covers 20% of it or more (our choice). **The buildings stay, the residents move:** the solver keeps every building of those cells and adds no new homes there, and it re-houses the residents who live in a worst-case zone like everyone else in that zone. Vacated buildings in scored zones are nonoccupied preservation assets under the #i134 planning rule, pending site assessment. No regular shop, workplace or public use is authorised there; workers and visitors are not measured by the resident grid. Without the rule the plan removes the buildings with their residents, because the landslide and liquefaction zones come from 1 km maps and take in whole districts. A cell counts as emptied when the plan removes more than half of its built m².

| District | Cells | Residents | Zones covering 10% or more | Measure | Why |
|---|---|---|---|---|---|
| Ballard Avenue Landmark District | 14 | 210 | flood river 19% | **raise** | 19% of it lies in a flood zone: raise ground floors and entrances above the flood level, keep the fronts |
| Columbia City Landmark District | 21 | 401 | none | **keep** | outside every worst-case zone: stays as it is |
| Fort Lawton Landmark District | 43 | 24 | landslide 56%, wildfire 100% | **keep and retrofit** | on a landslide slope and the wildfire edge: drainage and retaining of the slope, cleared fuel next to the houses; the buildings stay |
| Harvard-Belmont Landmark District | 26 | 1,194 | landslide 100% | **keep and retrofit** | on a landslide slope: drainage and retaining of the slope; the buildings stay |
| International Special Review District | 113 | 3,933 | landslide 64%, liquefaction 53% | **keep and retrofit** | on liquefiable ground and a landslide slope: seismic retrofit and ground improvement, drainage and retaining of the slope; the buildings stay |
| Pike Place Market Historical District | 12 | 651 | liquefaction 100% | **keep and retrofit** | on liquefiable ground: seismic retrofit and ground improvement; the buildings stay |
| Pioneer Square Preservation District | 78 | 2,655 | flood river 26%, liquefaction 55% | **raise** | 26% of it lies in a flood zone: raise ground floors and entrances above the flood level, keep the fronts; also on liquefiable ground: seismic retrofit and ground improvement |
| Sand Point Naval Air Station Landmark District | 75 | 833 | none | **keep** | outside every worst-case zone: stays as it is |

No district is demolished: none lies mostly in a flood zone. The measure says what happens to the buildings; it is a first sorting by zone, a real decision is made building by building. Zone shares are the toolkit's worst-case zones on our 100 m grid.

Checked against sources ([EVID-1]): Pioneer Square stands on filled tideflats (the city's industrial-lands environmental statement describes artificial fill over tideflat deposits; [Cascade PBS, 2014](https://www.cascadepbs.org/politics/2014/12/will-bertha-crack-open-pioneer-squares-urban-renew/)). For Pike Place Market we found no source that it stands on fill; the toolkit puts it in the liquefaction zone, and that layer is a 1 km map, so the 100% is one coarse class and not a finding about the Market's ground.

## What the rule saves and what it costs, per style

Residents:

| Style | Residents in the districts today | Of them moved out | Landslide zone, residents: without the rule | with | Liquefaction: without | with | River flood: without | with | Residents moved: without | with |
|---|---|---|---|---|---|---|---|---|---|---|
| Garden city | 9,651 | 5,767 | 105,539 | 105,588 | 12,919 | 14,335 | 35 | 37 | 102,342 | 100,833 |
| Sponge city | 9,651 | 7,782 | 6,163 | 6,163 | 628 | 628 | 2 | 2 | 220,858 | 220,858 |
| Compact city | 9,651 | 7,782 | 6,060 | 6,060 | 654 | 654 | 3 | 3 | 220,858 | 220,858 |
| Compact sponge city | 9,651 | 7,782 | 0 | 0 | 0 | 0 | 0 | 0 | 240,212 | 240,212 |

Buildings (built m², footprint):

| Style | District cells emptied without the rule | With it | Built m² kept in the districts: without | with | Landslide zone, built m²: today | without | with | Liquefaction: today | without | with | River flood: today | without | with |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Garden city | 103 | 0 | 505,063 | 679,033 | 12,553,120 | 8,953,245 | 8,994,227 | 9,613,133 | 5,075,786 | 5,287,608 | 6,632,922 | 4,784,686 | 4,810,869 |
| Sponge city | 174 | 0 | 368,720 | 679,033 | 12,553,120 | 2,188,407 | 2,332,699 | 9,613,133 | 4,462,707 | 4,625,737 | 6,632,922 | 4,780,763 | 4,806,972 |
| Compact city | 174 | 0 | 361,464 | 679,033 | 12,553,120 | 2,160,771 | 2,297,592 | 9,613,133 | 4,466,936 | 4,629,965 | 6,632,922 | 4,780,849 | 4,807,058 |
| Compact sponge city | 175 | 0 | 356,251 | 679,033 | 12,553,120 | 1,768,791 | 1,910,316 | 9,613,133 | 4,422,871 | 4,585,901 | 6,632,922 | 4,780,436 | 4,806,645 |

The cost is honest and it is in the buildings rows: the districts' built m² stays in the zones it stands in and counts there. In-place measures (retrofit, raised entrances) do not change the toolkit's maps. The residents rows are close to the plan without the rule; they differ because the districts take no new homes.

Numbers per district and style: `data/heritage/seattle.json`.
