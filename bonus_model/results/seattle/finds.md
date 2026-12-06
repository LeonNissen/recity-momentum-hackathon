# Seattle: finds inside hazard zones

Publication choice: exclude seattle-071, -088, -089 and -094 after the AI review found dominant cover uncertain. No replacements. [Policy](../../../data/bonus/seattle-publication-exclusions.json). The original 69-case blind experiment is historical, not the judging pool.

Made by `seattle.py finds` from the Sentinel-2 scene of 2025-06-08 (`find_scenes` receipt `c11dd9ed08710aef`), classified by the model trained on 8 other cities. Rule: a 160 m block, at least 90% of its cells one class and inside a toolkit hazard zone, mean confidence at least 0.9, same class in the 2018 and 2021 scenes on at least 90% of the block, at most 1% model water across years per block within a 2-block tile neighbourhood. 780 blocks pass. We shortlisted 100 by class and hazard in turn, at least 2 blocks apart. Only the 65 below are reported. IDs retain the shortlist rank. Each overlaps the Seattle grid. Built requires a footprint ratio of at least 15%. Green requires no footprint centre and mean canopy of at least 10 m. [Checks and exclusions](../../../data/bonus/seattle-finds-check.md). WorldCover gives the same class for 64 of the 65 listed and 771 of the 780 passing (agreement of two models, not ground truth).

Chip: left the Sentinel-2 image, right the model's classes (green, built red, bare sand, water blue; pale outside the hazard zone), yellow box the find.

| # | Chip | Class | Hazard zones (value) | Lat, lon | Area m² | Confidence | Same class 2018, 2021 | WorldCover same class | Hazard receipt |
|---|---|---|---|---|---|---|---|---|---|
| 1 | ![seattle-001](finds/seattle_001.jpg) | green | landslide (1.0), wildfire (1.0) | 47.56005, -122.35836 | 17288 | 0.973 | 1.0 | 1.0 | `cf791b96b8271796` |
| 2 | ![seattle-002](finds/seattle_002.jpg) | green | wildfire (1.0) | 47.55861, -122.37417 | 17288 | 0.973 | 1.0 | 1.0 | `cf791b96b8271796` |
| 4 | ![seattle-004](finds/seattle_004.jpg) | green | landslide (1.0), wildfire (1.0) | 47.55573, -122.37273 | 17288 | 0.973 | 1.0 | 1.0 | `cf791b96b8271796` |
| 5 | ![seattle-005](finds/seattle_005.jpg) | green | landslide (1.0), wildfire (1.0) | 47.5543, -122.35117 | 17288 | 0.973 | 1.0 | 1.0 | `cf791b96b8271796` |
| 6 | ![seattle-006](finds/seattle_006.jpg) | green | landslide (1.0) | 47.55142, -122.34973 | 17288 | 0.973 | 1.0 | 1.0 | `cf791b96b8271796` |
| 7 | ![seattle-007](finds/seattle_007.jpg) | green | landslide (1.0) | 47.54855, -122.3483 | 17288 | 0.973 | 1.0 | 1.0 | `cf791b96b8271796` |
| 8 | ![seattle-008](finds/seattle_008.jpg) | green | landslide (1.0), wildfire (0.55) | 47.54423, -122.3483 | 17288 | 0.973 | 1.0 | 1.0 | `cf791b96b8271796` |
| 9 | ![seattle-009](finds/seattle_009.jpg) | green | landslide (1.0), wildfire (0.72) | 47.54136, -122.34686 | 17288 | 0.973 | 1.0 | 1.0 | `cf791b96b8271796` |
| 10 | ![seattle-010](finds/seattle_010.jpg) | green | landslide (1.0) | 47.53561, -122.34111 | 17288 | 0.973 | 1.0 | 1.0 | `cf791b96b8271796` |
| 11 | ![seattle-011](finds/seattle_011.jpg) | green | landslide (1.0) | 47.5313, -122.33967 | 17288 | 0.973 | 1.0 | 1.0 | `cf791b96b8271796` |
| 12 | ![seattle-012](finds/seattle_012.jpg) | green | landslide (1.0), wildfire (0.79) | 47.52842, -122.33967 | 17288 | 0.973 | 1.0 | 1.0 | `cf791b96b8271796` |
| 13 | ![seattle-013](finds/seattle_013.jpg) | green | landslide (1.0), wildfire (1.0) | 47.52555, -122.33823 | 17288 | 0.973 | 1.0 | 1.0 | `cf791b96b8271796` |
| 14 | ![seattle-014](finds/seattle_014.jpg) | green | landslide (1.0), wildfire (1.0) | 47.52268, -122.3368 | 17288 | 0.973 | 1.0 | 1.0 | `cf791b96b8271796` |
| 23 | ![seattle-023](finds/seattle_023.jpg) | green | landslide (1.0) | 47.57604, -122.40139 | 17260 | 0.973 | 1.0 | 1.0 | `3648b18713990039` |
| 24 | ![seattle-024](finds/seattle_024.jpg) | green | landslide (1.0) | 47.6364, -122.31093 | 17260 | 0.973 | 1.0 | 1.0 | `23fc5cbfc3a5660e` |
| 26 | ![seattle-026](finds/seattle_026.jpg) | green | landslide (1.0) | 47.59903, -122.2908 | 17260 | 0.973 | 1.0 | 1.0 | `fc25a0f6e26aabe8` |
| 27 | ![seattle-027](finds/seattle_027.jpg) | green | wildfire (1.0) | 47.66389, -122.41576 | 17232 | 0.973 | 1.0 | 1.0 | `058a9d7c5c483ce1` |
| 28 | ![seattle-028](finds/seattle_028.jpg) | green | wildfire (1.0) | 47.66389, -122.41288 | 17232 | 0.973 | 1.0 | 1.0 | `058a9d7c5c483ce1` |
| 29 | ![seattle-029](finds/seattle_029.jpg) | green | landslide (1.0), wildfire (1.0) | 47.66245, -122.41863 | 17232 | 0.973 | 1.0 | 1.0 | `058a9d7c5c483ce1` |
| 30 | ![seattle-030](finds/seattle_030.jpg) | green | wildfire (1.0) | 47.66245, -122.41001 | 17232 | 0.973 | 1.0 | 1.0 | `058a9d7c5c483ce1` |
| 31 | ![seattle-031](finds/seattle_031.jpg) | green | landslide (1.0), wildfire (1.0) | 47.66102, -122.40714 | 17232 | 0.973 | 1.0 | 1.0 | `058a9d7c5c483ce1` |
| 38 | ![seattle-038](finds/seattle_038.jpg) | green | liquefaction (1.0) | 47.51118, -122.26781 | 17288 | 0.972 | 1.0 | 1.0 | `92c787864e8727e2` |
| 40 | ![seattle-040](finds/seattle_040.jpg) | green | landslide (1.0), liquefaction (1.0) | 47.51261, -122.27643 | 17288 | 0.97 | 1.0 | 1.0 | `92c787864e8727e2` |
| 42 | ![seattle-042](finds/seattle_042.jpg) | green | liquefaction (1.0), wildfire (1.0) | 47.72426, -122.31955 | 17232 | 0.969 | 1.0 | 1.0 | `d086785d2baae9b7` |
| 46 | ![seattle-046](finds/seattle_046.jpg) | green | landslide (1.0), liquefaction (0.56) | 47.5198, -122.28218 | 17288 | 0.967 | 1.0 | 1.0 | `92c787864e8727e2` |
| 47 | ![seattle-047](finds/seattle_047.jpg) | built | liquefaction (1.0) | 47.63784, -122.35692 | 17260 | 0.967 | 1.0 | 1.0 | `23fc5cbfc3a5660e` |
| 51 | ![seattle-051](finds/seattle_051.jpg) | built | landslide (1.0) | 47.62778, -122.34686 | 17260 | 0.964 | 1.0 | 0.96 | `23fc5cbfc3a5660e` |
| 52 | ![seattle-052](finds/seattle_052.jpg) | built | landslide (1.0), liquefaction (1.0) | 47.59759, -122.32386 | 17260 | 0.964 | 1.0 | 1.0 | `23fc5cbfc3a5660e` |
| 53 | ![seattle-053](finds/seattle_053.jpg) | green | liquefaction (0.94), wildfire (1.0) | 47.67826, -122.25487 | 17232 | 0.964 | 0.984 | 1.0 | `c43d631a6c9dc877` |
| 54 | ![seattle-054](finds/seattle_054.jpg) | built | liquefaction (1.0) | 47.64215, -122.37417 | 17260 | 0.958 | 1.0 | 0.93 | `23fc5cbfc3a5660e` |
| 55 | ![seattle-055](finds/seattle_055.jpg) | built | liquefaction (1.0) | 47.62634, -122.35548 | 17260 | 0.958 | 1.0 | 0.94 | `23fc5cbfc3a5660e` |
| 56 | ![seattle-056](finds/seattle_056.jpg) | built | landslide (1.0) | 47.55573, -122.31668 | 17288 | 0.953 | 1.0 | 0.83 | `cf791b96b8271796` |
| 57 | ![seattle-057](finds/seattle_057.jpg) | built | liquefaction (1.0) | 47.63928, -122.3756 | 17260 | 0.951 | 1.0 | 0.89 | `23fc5cbfc3a5660e` |
| 58 | ![seattle-058](finds/seattle_058.jpg) | built | liquefaction (1.0) | 47.59759, -122.32674 | 17260 | 0.951 | 1.0 | 1.0 | `23fc5cbfc3a5660e` |
| 59 | ![seattle-059](finds/seattle_059.jpg) | built | landslide (1.0) | 47.66533, -122.30086 | 17232 | 0.951 | 0.996 | 0.94 | `c43d631a6c9dc877` |
| 61 | ![seattle-061](finds/seattle_061.jpg) | built | flood_river (2.83), liquefaction (1.0) | 47.52699, -122.32674 | 17288 | 0.949 | 1.0 | 0.94 | `cf791b96b8271796` |
| 62 | ![seattle-062](finds/seattle_062.jpg) | built | landslide (1.0) | 47.59903, -122.31236 | 17260 | 0.949 | 1.0 | 0.98 | `23fc5cbfc3a5660e` |
| 63 | ![seattle-063](finds/seattle_063.jpg) | built | landslide (1.0) | 47.62634, -122.34398 | 17260 | 0.948 | 1.0 | 1.0 | `23fc5cbfc3a5660e` |
| 64 | ![seattle-064](finds/seattle_064.jpg) | built | landslide (1.0) | 47.53417, -122.38701 | 17288 | 0.946 | 1.0 | 0.88 | `c28d911c41797ba7` |
| 65 | ![seattle-065](finds/seattle_065.jpg) | built | flood_river (1.94) | 47.54711, -122.31811 | 17288 | 0.946 | 1.0 | 0.99 | `cf791b96b8271796` |
| 66 | ![seattle-066](finds/seattle_066.jpg) | built | landslide (1.0) | 47.59759, -122.31524 | 17260 | 0.946 | 1.0 | 0.95 | `23fc5cbfc3a5660e` |
| 69 | ![seattle-069](finds/seattle_069.jpg) | built | flood_river (1.99), liquefaction (1.0) | 47.54711, -122.32386 | 17288 | 0.942 | 1.0 | 0.99 | `cf791b96b8271796` |
| 70 | ![seattle-070](finds/seattle_070.jpg) | built | landslide (1.0) | 47.56597, -122.39851 | 17260 | 0.941 | 1.0 | 0.82 | `3648b18713990039` |
| 72 | ![seattle-072](finds/seattle_072.jpg) | built | landslide (1.0) | 47.64071, -122.4057 | 17260 | 0.939 | 1.0 | 0.82 | `3648b18713990039` |
| 73 | ![seattle-073](finds/seattle_073.jpg) | built | landslide (1.0) | 47.68689, -122.3942 | 17232 | 0.939 | 1.0 | 0.4 | `058a9d7c5c483ce1` |
| 74 | ![seattle-074](finds/seattle_074.jpg) | built | liquefaction (1.0) | 47.58035, -122.3138 | 17125 | 0.946 | 1.0 | 0.99 | `23fc5cbfc3a5660e` |
| 75 | ![seattle-075](finds/seattle_075.jpg) | built | landslide (1.0) | 47.59759, -122.31811 | 17260 | 0.938 | 1.0 | 1.0 | `23fc5cbfc3a5660e` |
| 76 | ![seattle-076](finds/seattle_076.jpg) | built | liquefaction (1.0) | 47.64503, -122.3756 | 17260 | 0.937 | 1.0 | 0.89 | `23fc5cbfc3a5660e` |
| 77 | ![seattle-077](finds/seattle_077.jpg) | built | flood_river (2.31), liquefaction (1.0) | 47.57316, -122.32817 | 17260 | 0.937 | 1.0 | 0.98 | `23fc5cbfc3a5660e` |
| 79 | ![seattle-079](finds/seattle_079.jpg) | built | landslide (1.0), liquefaction (1.0) | 47.62634, -122.36123 | 17260 | 0.935 | 1.0 | 0.79 | `23fc5cbfc3a5660e` |
| 80 | ![seattle-080](finds/seattle_080.jpg) | built | landslide (1.0) | 47.63065, -122.34686 | 17260 | 0.935 | 0.992 | 0.98 | `23fc5cbfc3a5660e` |
| 81 | ![seattle-081](finds/seattle_081.jpg) | built | liquefaction (1.0) | 47.56885, -122.38989 | 17260 | 0.932 | 1.0 | 0.61 | `3648b18713990039` |
| 82 | ![seattle-082](finds/seattle_082.jpg) | built | flood_river (2.3), liquefaction (0.75) | 47.54136, -122.32242 | 17288 | 0.93 | 1.0 | 0.99 | `cf791b96b8271796` |
| 83 | ![seattle-083](finds/seattle_083.jpg) | built | flood_river (1.92), landslide (1.0), liquefaction (1.0) | 47.5861, -122.32242 | 17260 | 0.929 | 1.0 | 1.0 | `23fc5cbfc3a5660e` |
| 84 | ![seattle-084](finds/seattle_084.jpg) | built | flood_river (3.42), liquefaction (1.0) | 47.5543, -122.33392 | 17288 | 0.928 | 1.0 | 1.0 | `cf791b96b8271796` |
| 85 | ![seattle-085](finds/seattle_085.jpg) | built | flood_river (2.14), liquefaction (1.0) | 47.52555, -122.32961 | 17288 | 0.928 | 1.0 | 0.97 | `cf791b96b8271796` |
| 86 | ![seattle-086](finds/seattle_086.jpg) | built | flood_river (2.29), liquefaction (1.0) | 47.58466, -122.32674 | 17260 | 0.928 | 1.0 | 1.0 | `23fc5cbfc3a5660e` |
| 87 | ![seattle-087](finds/seattle_087.jpg) | built | flood_river (5.93), flood_coast (0.69), liquefaction (1.0) | 47.58035, -122.35117 | 17260 | 0.928 | 1.0 | 1.0 | `23fc5cbfc3a5660e` |
| 90 | ![seattle-090](finds/seattle_090.jpg) | built | liquefaction (1.0) | 47.60047, -122.32817 | 17260 | 0.926 | 1.0 | 1.0 | `23fc5cbfc3a5660e` |
| 91 | ![seattle-091](finds/seattle_091.jpg) | built | liquefaction (1.0) | 47.56292, -122.38845 | 17288 | 0.925 | 1.0 | 0.87 | `c28d911c41797ba7` |
| 92 | ![seattle-092](finds/seattle_092.jpg) | built | flood_river (2.05) | 47.54998, -122.31955 | 17288 | 0.925 | 1.0 | 1.0 | `cf791b96b8271796` |
| 93 | ![seattle-093](finds/seattle_093.jpg) | built | flood_river (3.18), liquefaction (1.0) | 47.58322, -122.33392 | 17260 | 0.925 | 1.0 | 0.98 | `23fc5cbfc3a5660e` |
| 96 | ![seattle-096](finds/seattle_096.jpg) | built | flood_river (3.53), liquefaction (1.0) | 47.55142, -122.33392 | 17288 | 0.921 | 1.0 | 0.93 | `cf791b96b8271796` |
| 97 | ![seattle-097](finds/seattle_097.jpg) | built | flood_river (1.16), liquefaction (1.0) | 47.54998, -122.32386 | 17288 | 0.921 | 1.0 | 0.97 | `cf791b96b8271796` |
| 99 | ![seattle-099](finds/seattle_099.jpg) | built | flood_river (4.22), liquefaction (1.0) | 47.56741, -122.3253 | 17260 | 0.92 | 1.0 | 0.98 | `23fc5cbfc3a5660e` |

Hazard value per hazard:

- `flood_river`: mean depth in m, 1-in-500-year river flood
- `flood_coast`: share of the block below the 2100 storm-tide level
- `landslide`: share of the block in class moderate or above (1 km data)
- `liquefaction`: share of the block in class high or very high with 0.1 g shaking (1 km data)
- `wildfire`: share of the block in a wildland-urban-interface class or burned 2017 to 2024
