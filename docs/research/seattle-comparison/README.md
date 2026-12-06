# Seattle 2080 design review

[Jump to the Queen Anne and northern boundary repairs](#site-comparisons).

## Citywide comparisons

All three columns show the Compact Sponge proposal from matching cameras. The middle column isolates the public space and housing changes. The last column includes the citywide architecture, summer detail, Queen Anne park and terrain repairs. The optional Ring City layer is off. See the [model guide](../seattle-2080-model.md) for the geometry checks and remaining limitations.

Open [index.html](index.html) in a local checkout to drag a divider across each scene. On GitHub, select any image below to inspect it at full size. These compressed screenshots are documentation only and stay outside the viewer bundle.

To repeat the captures, run the following from the repository root with the corresponding model served locally. Substitute your viewer URL and use a separate output directory for each revision. The [capture script](../../../twin/future/spatial-review.mjs) supplies nine standard views and reads the sixteen additional cameras from this folder. Use the current script for all three versions.

```sh
node twin/future/spatial-review.mjs http://localhost:5173 captures standard docs/research/seattle-comparison/additional-cameras.json
```

| View | Before · `ab7e752a` | Public space · `f5e3c519` | Merged design · `2c6d85ca` |
| --- | --- | --- | --- |
| South | ![South before](before/South.webp) | ![South after](after/South.webp) | ![South with citywide architecture](combined/South.webp) |
| Lookout | ![Lookout before](before/Lookout.webp) | ![Lookout after](after/Lookout.webp) | ![Lookout with citywide architecture](combined/Lookout.webp) |
| Housing | ![Housing before](before/Housing.webp) | ![Housing after](after/Housing.webp) | ![Housing with citywide architecture](combined/Housing.webp) |
| Garden | ![Garden before](before/Garden.webp) | ![Garden after](after/Garden.webp) | ![Garden with citywide architecture](combined/Garden.webp) |
| Estuary | ![Estuary before](before/Estuary.webp) | ![Estuary after](after/Estuary.webp) | ![Estuary with citywide architecture](combined/Estuary.webp) |
| Valley | ![Valley before](before/Valley.webp) | ![Valley after](after/Valley.webp) | ![Valley with citywide architecture](combined/Valley.webp) |
| Waterfront | ![Waterfront before](before/Waterfront.webp) | ![Waterfront after](after/Waterfront.webp) | ![Waterfront with citywide architecture](combined/Waterfront.webp) |
| North | ![North before](before/North.webp) | ![North after](after/North.webp) | ![North with citywide architecture](combined/North.webp) |
| Lakeside | ![Lakeside before](before/Lakeside.webp) | ![Lakeside after](after/Lakeside.webp) | ![Lakeside with citywide architecture](combined/Lakeside.webp) |
| Downtown | ![Downtown before](before/Downtown.webp) | ![Downtown after](after/Downtown.webp) | ![Downtown with citywide architecture](combined/Downtown.webp) |
| City | ![City before](before/City.webp) | ![City after](after/City.webp) | ![City with citywide architecture](combined/City.webp) |
| Banks | ![Banks before](before/Banks.webp) | ![Banks after](after/Banks.webp) | ![Banks with citywide architecture](combined/Banks.webp) |
| Grove | ![Grove before](before/Grove.webp) | ![Grove after](after/Grove.webp) | ![Grove with citywide architecture](combined/Grove.webp) |
| Marsh | ![Marsh before](before/Marsh.webp) | ![Marsh after](after/Marsh.webp) | ![Marsh with citywide architecture](combined/Marsh.webp) |
| Woodland | ![Woodland before](before/Woodland.webp) | ![Woodland after](after/Woodland.webp) | ![Woodland with citywide architecture](combined/Woodland.webp) |
| Bridge | ![Bridge before](before/Bridge.webp) | ![Bridge after](after/Bridge.webp) | ![Bridge with citywide architecture](combined/Bridge.webp) |
| Bridge1 | ![Bridge1 before](before/Bridge1.webp) | ![Bridge1 after](after/Bridge1.webp) | ![Bridge1 with citywide architecture](combined/Bridge1.webp) |
| Bridge2 | ![Bridge2 before](before/Bridge2.webp) | ![Bridge2 after](after/Bridge2.webp) | ![Bridge2 with citywide architecture](combined/Bridge2.webp) |
| Lookout1 | ![Lookout1 before](before/Lookout1.webp) | ![Lookout1 after](after/Lookout1.webp) | ![Lookout1 with citywide architecture](combined/Lookout1.webp) |
| Lookout2 | ![Lookout2 before](before/Lookout2.webp) | ![Lookout2 after](after/Lookout2.webp) | ![Lookout2 with citywide architecture](combined/Lookout2.webp) |
| Garden1 | ![Garden1 before](before/Garden1.webp) | ![Garden1 after](after/Garden1.webp) | ![Garden1 with citywide architecture](combined/Garden1.webp) |
| Garden2 | ![Garden2 before](before/Garden2.webp) | ![Garden2 after](after/Garden2.webp) | ![Garden2 with citywide architecture](combined/Garden2.webp) |
| Crossing | ![Crossing before](before/Crossing.webp) | ![Crossing after](after/Crossing.webp) | ![Crossing with citywide architecture](combined/Crossing.webp) |
| Crossing1 | ![Crossing1 before](before/Crossing1.webp) | ![Crossing1 after](after/Crossing1.webp) | ![Crossing1 with citywide architecture](combined/Crossing1.webp) |
| Crossing2 | ![Crossing2 before](before/Crossing2.webp) | ![Crossing2 after](after/Crossing2.webp) | ![Crossing2 with citywide architecture](combined/Crossing2.webp) |

## Site comparisons

These four pairs isolate the last landscape changes. Both sides use the rebuilt architecture and summer renderer. The left column uses the intermediate export before the Queen Anne redesign, regional terrain repair and final street furniture placement check. The right column uses the same release as the citywide comparisons. To repeat these views, pass [site-cameras.json](site-cameras.json) as the last argument in the capture command above.

| Location | Earlier export | Merged design |
| --- | --- | --- |
| Queen Anne hillside | ![Earlier hillside](sites/hill-before.webp) | ![New hillside](sites/hill-after.webp) |
| Island lake | ![Earlier lake site](sites/lake-before.webp) | ![New island lake](sites/lake-after.webp) |
| Overlook | ![Earlier overlook site](sites/overlook-before.webp) | ![New overlook](sites/overlook-after.webp) |
| Northern boundary | ![Regional terrain obscures buildings](sites/edge-before.webp) | ![Exposed buildings and street access](sites/edge-after.webp) |

The nearly blank northern view records the original rendering defect. The regional terrain covered the detailed street and building geometry. The repair joins the two surfaces along the city grid and keeps the entrance walk on the detailed terrain.
