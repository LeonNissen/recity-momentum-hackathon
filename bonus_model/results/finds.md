# Finds inside hazard zones

Made by `finds.py` from the 2025 scenes. Each city was classified by the model that never saw it. Chip: left the Sentinel-2 image, right the model's classes (green, built red, bare sand, water blue; pale outside the hazard zone), yellow box the find (160 m). Receipts are toolkit `call_id`s.

## lisbon

| # | Chip | Class | Hazard | Hazard value | Lat, lon | Area m² | Confidence | WorldCover agrees | Scene (receipt) | Hazard receipt |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | ![lisbon-01](finds/lisbon_01.jpg) | built | landslide | 1.0 | 38.71838, -9.1691 | 19970 | 0.973 | 1.0 | 2025-09-25 (`3aa35c5157c13398`) | `21a8fa08a85bc629` |
| 2 | ![lisbon-02](finds/lisbon_02.jpg) | green | landslide | 1.0 | 38.72988, -9.17917 | 19970 | 0.973 | 1.0 | 2025-09-25 (`3aa35c5157c13398`) | `21a8fa08a85bc629` |
| 3 | ![lisbon-03](finds/lisbon_03.jpg) | built | wildfire | 1.0 | 38.70975, -9.15761 | 19970 | 0.973 | 1.0 | 2025-09-25 (`3aa35c5157c13398`) | `21a8fa08a85bc629` |
| 4 | ![lisbon-04](finds/lisbon_04.jpg) | green | wildfire | 1.0 | 38.73275, -9.19785 | 19970 | 0.973 | 1.0 | 2025-09-25 (`3aa35c5157c13398`) | `21a8fa08a85bc629` |
| 5 | ![lisbon-05](finds/lisbon_05.jpg) | built | landslide | 1.0 | 38.76868, -9.19498 | 19970 | 0.972 | 0.79 | 2025-09-25 (`3aa35c5157c13398`) | `21a8fa08a85bc629` |
| 6 | ![lisbon-06](finds/lisbon_06.jpg) | built | wildfire | 1.0 | 38.70257, -9.19498 | 19970 | 0.972 | 0.95 | 2025-09-25 (`3aa35c5157c13398`) | `21a8fa08a85bc629` |
| 7 | ![lisbon-07](finds/lisbon_07.jpg) | built | liquefaction | 1.0 | 38.74425, -9.15761 | 19970 | 0.972 | 1.0 | 2025-09-25 (`3aa35c5157c13398`) | `21a8fa08a85bc629` |
| 8 | ![lisbon-08](finds/lisbon_08.jpg) | green | landslide | 1.0 | 38.73994, -9.18491 | 19970 | 0.971 | 1.0 | 2025-09-25 (`3aa35c5157c13398`) | `21a8fa08a85bc629` |
| 9 | ![lisbon-09](finds/lisbon_09.jpg) | built | flood_river | 5.31 | 38.72413, -9.11305 | 19970 | 0.97 | 0.94 | 2025-09-25 (`3aa35c5157c13398`) | `21a8fa08a85bc629` |
| 10 | ![lisbon-10](finds/lisbon_10.jpg) | built | flood_coast | 0.98 | 38.70113, -9.17198 | 19346 | 0.933 | 0.81 | 2025-09-25 (`3aa35c5157c13398`) | `21a8fa08a85bc629` |

## hamburg

| # | Chip | Class | Hazard | Hazard value | Lat, lon | Area m² | Confidence | WorldCover agrees | Scene (receipt) | Hazard receipt |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | ![hamburg-01](finds/hamburg_01.jpg) | green | flood_river | 3.7 | 53.51399, 10.01118 | 15212 | 0.973 | 1.0 | 2025-06-12 (`75a6a7d6f7f1fe1d`) | `2de94acbb507b0e3` |
| 2 | ![hamburg-02](finds/hamburg_02.jpg) | green | wildfire | 1.0 | 53.50968, 10.01262 | 15212 | 0.97 | 1.0 | 2025-06-12 (`75a6a7d6f7f1fe1d`) | `2de94acbb507b0e3` |
| 3 | ![hamburg-03](finds/hamburg_03.jpg) | built | wildfire | 1.0 | 53.50105, 9.93357 | 15212 | 0.966 | 1.0 | 2025-06-12 (`75a6a7d6f7f1fe1d`) | `2de94acbb507b0e3` |
| 4 | ![hamburg-04](finds/hamburg_04.jpg) | green | flood_river | 5.53 | 53.51399, 10.00687 | 15212 | 0.965 | 1.0 | 2025-06-12 (`75a6a7d6f7f1fe1d`) | `2de94acbb507b0e3` |
| 5 | ![hamburg-05](finds/hamburg_05.jpg) | green | flood_river | 2.41 | 53.50537, 9.97813 | 15212 | 0.963 | 1.0 | 2025-06-12 (`75a6a7d6f7f1fe1d`) | `2de94acbb507b0e3` |
| 6 | ![hamburg-06](finds/hamburg_06.jpg) | built | flood_river | 2.95 | 53.5298, 9.94938 | 15212 | 0.946 | 1.0 | 2025-06-12 (`75a6a7d6f7f1fe1d`) | `2de94acbb507b0e3` |
| 7 | ![hamburg-07](finds/hamburg_07.jpg) | green | wildfire | 1.0 | 53.51399, 10.0155 | 15212 | 0.923 | 1.0 | 2025-06-12 (`75a6a7d6f7f1fe1d`) | `2de94acbb507b0e3` |
| 8 | ![hamburg-08](finds/hamburg_08.jpg) | built | wildfire | 1.0 | 53.56286, 9.9307 | 15212 | 0.921 | 0.99 | 2025-06-12 (`75a6a7d6f7f1fe1d`) | `2de94acbb507b0e3` |
| 9 | ![hamburg-09](finds/hamburg_09.jpg) | built | flood_river | 3.15 | 53.5183, 10.004 | 15212 | 0.921 | 1.0 | 2025-06-12 (`75a6a7d6f7f1fe1d`) | `2de94acbb507b0e3` |
| 10 | ![hamburg-10](finds/hamburg_10.jpg) | green | wildfire | 0.98 | 53.50393, 9.94507 | 14855 | 0.89 | 0.92 | 2025-06-12 (`75a6a7d6f7f1fe1d`) | `2de94acbb507b0e3` |

## san_francisco

| # | Chip | Class | Hazard | Hazard value | Lat, lon | Area m² | Confidence | WorldCover agrees | Scene (receipt) | Hazard receipt |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | ![san_francisco-01](finds/san_francisco_01.jpg) | built | landslide | 1.0 | 37.80299, -122.41055 | 20235 | 0.973 | 1.0 | 2025-03-24 (`e28b59ade8fb7617`) | `98189a794210f0e0` |
| 2 | ![san_francisco-02](finds/san_francisco_02.jpg) | green | landslide | 1.0 | 37.7685, -122.44073 | 20235 | 0.973 | 1.0 | 2025-03-24 (`e28b59ade8fb7617`) | `98189a794210f0e0` |
| 3 | ![san_francisco-03](finds/san_francisco_03.jpg) | built | liquefaction | 1.0 | 37.80299, -122.43786 | 20235 | 0.973 | 1.0 | 2025-03-24 (`e28b59ade8fb7617`) | `98189a794210f0e0` |
| 4 | ![san_francisco-04](finds/san_francisco_04.jpg) | green | landslide | 1.0 | 37.74119, -122.44217 | 20235 | 0.972 | 1.0 | 2025-03-24 (`e28b59ade8fb7617`) | `98189a794210f0e0` |
| 5 | ![san_francisco-05](finds/san_francisco_05.jpg) | built | landslide | 1.0 | 37.79868, -122.41055 | 20235 | 0.972 | 1.0 | 2025-03-24 (`e28b59ade8fb7617`) | `98189a794210f0e0` |
| 6 | ![san_francisco-06](finds/san_francisco_06.jpg) | built | liquefaction | 1.0 | 37.80299, -122.44361 | 20235 | 0.972 | 1.0 | 2025-03-24 (`e28b59ade8fb7617`) | `98189a794210f0e0` |
| 7 | ![san_francisco-07](finds/san_francisco_07.jpg) | green | liquefaction | 1.0 | 37.79293, -122.44792 | 20235 | 0.953 | 1.0 | 2025-03-24 (`e28b59ade8fb7617`) | `98189a794210f0e0` |
| 8 | ![san_francisco-08](finds/san_francisco_08.jpg) | built | flood_coast | 1.0 | 37.78, -122.38611 | 20235 | 0.952 | 1.0 | 2025-03-24 (`e28b59ade8fb7617`) | `98189a794210f0e0` |
| 9 | ![san_francisco-09](finds/san_francisco_09.jpg) | green | liquefaction | 1.0 | 37.80443, -122.43067 | 19445 | 0.916 | 1.0 | 2025-03-24 (`e28b59ade8fb7617`) | `98189a794210f0e0` |
| 10 | ![san_francisco-10](finds/san_francisco_10.jpg) | green | flood_coast | 0.8 | 37.73831, -122.37605 | 12963 | 0.691 | 0.11 | 2025-03-24 (`e28b59ade8fb7617`) | `98189a794210f0e0` |

## new_orleans

| # | Chip | Class | Hazard | Hazard value | Lat, lon | Area m² | Confidence | WorldCover agrees | Scene (receipt) | Hazard receipt |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | ![new_orleans-01](finds/new_orleans_01.jpg) | green | flood_river | 6.97 | 29.9987, -90.09635 | 22178 | 0.972 | 0.71 | 2025-12-20 (`7d8ae54f1f52dadd`) | `9c1e6eaa3c252e30` |
| 2 | ![new_orleans-02](finds/new_orleans_02.jpg) | built | flood_river | 2.43 | 29.94408, -90.06904 | 22178 | 0.971 | 1.0 | 2025-12-20 (`7d8ae54f1f52dadd`) | `9c1e6eaa3c252e30` |
| 3 | ![new_orleans-03](finds/new_orleans_03.jpg) | built | flood_river | 2.88 | 29.94696, -90.07479 | 22178 | 0.969 | 1.0 | 2025-12-20 (`7d8ae54f1f52dadd`) | `9c1e6eaa3c252e30` |
| 4 | ![new_orleans-04](finds/new_orleans_04.jpg) | green | wildfire | 1.0 | 30.00301, -90.09348 | 22178 | 0.966 | 1.0 | 2025-12-20 (`7d8ae54f1f52dadd`) | `9c1e6eaa3c252e30` |
| 5 | ![new_orleans-05](finds/new_orleans_05.jpg) | green | flood_river | 5.39 | 29.98864, -90.09635 | 22178 | 0.962 | 1.0 | 2025-12-20 (`7d8ae54f1f52dadd`) | `9c1e6eaa3c252e30` |
| 6 | ![new_orleans-06](finds/new_orleans_06.jpg) | green | flood_river | 6.24 | 29.98433, -90.09635 | 22178 | 0.956 | 1.0 | 2025-12-20 (`7d8ae54f1f52dadd`) | `9c1e6eaa3c252e30` |
| 7 | ![new_orleans-07](finds/new_orleans_07.jpg) | green | wildfire | 1.0 | 29.9254, -90.03455 | 22178 | 0.937 | 1.0 | 2025-12-20 (`7d8ae54f1f52dadd`) | `9c1e6eaa3c252e30` |
| 8 | ![new_orleans-08](finds/new_orleans_08.jpg) | built | wildfire | 1.0 | 29.98433, -90.03598 | 22178 | 0.932 | 0.54 | 2025-12-20 (`7d8ae54f1f52dadd`) | `9c1e6eaa3c252e30` |
| 9 | ![new_orleans-09](finds/new_orleans_09.jpg) | built | wildfire | 1.0 | 29.92109, -90.03742 | 22178 | 0.932 | 0.95 | 2025-12-20 (`7d8ae54f1f52dadd`) | `9c1e6eaa3c252e30` |
| 10 | ![new_orleans-10](finds/new_orleans_10.jpg) | green | wildfire | 1.0 | 29.99583, -90.0906 | 22178 | 0.904 | 1.0 | 2025-12-20 (`7d8ae54f1f52dadd`) | `9c1e6eaa3c252e30` |

## kochi

| # | Chip | Class | Hazard | Hazard value | Lat, lon | Area m² | Confidence | WorldCover agrees | Scene (receipt) | Hazard receipt |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | ![kochi-01](finds/kochi_01.jpg) | built | flood_river | 5.51 | 33.5757, 133.54669 | 21332 | 0.973 | 1.0 | 2025-03-23 (`e61b402eb8364a47`) | `bbdae5f79685c7ed` |
| 2 | ![kochi-02](finds/kochi_02.jpg) | built | landslide | 1.0 | 33.57426, 133.53232 | 21332 | 0.973 | 1.0 | 2025-03-23 (`e61b402eb8364a47`) | `bbdae5f79685c7ed` |
| 3 | ![kochi-03](finds/kochi_03.jpg) | green | landslide | 1.0 | 33.60588, 133.50501 | 21332 | 0.973 | 1.0 | 2025-03-23 (`e61b402eb8364a47`) | `bbdae5f79685c7ed` |
| 4 | ![kochi-04](finds/kochi_04.jpg) | built | liquefaction | 1.0 | 33.57283, 133.51651 | 21332 | 0.973 | 1.0 | 2025-03-23 (`e61b402eb8364a47`) | `bbdae5f79685c7ed` |
| 5 | ![kochi-05](finds/kochi_05.jpg) | built | wildfire | 1.0 | 33.56995, 133.53088 | 21332 | 0.973 | 1.0 | 2025-03-23 (`e61b402eb8364a47`) | `bbdae5f79685c7ed` |
| 6 | ![kochi-06](finds/kochi_06.jpg) | green | wildfire | 1.0 | 33.60301, 133.574 | 21332 | 0.973 | 1.0 | 2025-03-23 (`e61b402eb8364a47`) | `bbdae5f79685c7ed` |
| 7 | ![kochi-07](finds/kochi_07.jpg) | green | liquefaction | 1.0 | 33.53402, 133.54813 | 21332 | 0.972 | 1.0 | 2025-03-23 (`e61b402eb8364a47`) | `bbdae5f79685c7ed` |
| 8 | ![kochi-08](finds/kochi_08.jpg) | built | flood_coast | 0.95 | 33.57139, 133.55819 | 19999 | 0.959 | 0.99 | 2025-03-23 (`e61b402eb8364a47`) | `bbdae5f79685c7ed` |
| 9 | ![kochi-09](finds/kochi_09.jpg) | green | flood_river | 8.71 | 33.56852, 133.57831 | 21332 | 0.848 | 1.0 | 2025-03-23 (`e61b402eb8364a47`) | `bbdae5f79685c7ed` |
| 10 | ![kochi-10](finds/kochi_10.jpg) | green | flood_coast | 1.0 | 33.57714, 133.57688 | 19915 | 0.697 | 1.0 | 2025-03-23 (`e61b402eb8364a47`) | `bbdae5f79685c7ed` |

## jakarta

| # | Chip | Class | Hazard | Hazard value | Lat, lon | Area m² | Confidence | WorldCover agrees | Scene (receipt) | Hazard receipt |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | ![jakarta-01](finds/jakarta_01.jpg) | built | liquefaction | 1.0 | -6.13729, 106.84248 | 25454 | 0.973 | 1.0 | 2025-08-26 (`b503775985deed0c`) | `fef47284b3832f01` |
| 2 | ![jakarta-02](finds/jakarta_02.jpg) | built | liquefaction | 1.0 | -6.14448, 106.82235 | 25454 | 0.973 | 1.0 | 2025-08-26 (`b503775985deed0c`) | `fef47284b3832f01` |
| 3 | ![jakarta-03](finds/jakarta_03.jpg) | green | liquefaction | 1.0 | -6.12435, 106.83673 | 25454 | 0.966 | 0.99 | 2025-08-26 (`b503775985deed0c`) | `fef47284b3832f01` |
| 4 | ![jakarta-04](finds/jakarta_04.jpg) | built | flood_river | 1.08 | -6.12867, 106.84679 | 25454 | 0.957 | 1.0 | 2025-08-26 (`b503775985deed0c`) | `fef47284b3832f01` |
| 5 | ![jakarta-05](finds/jakarta_05.jpg) | built | flood_river | 0.95 | -6.13154, 106.85685 | 25454 | 0.951 | 1.0 | 2025-08-26 (`b503775985deed0c`) | `fef47284b3832f01` |
| 6 | ![jakarta-06](finds/jakarta_06.jpg) | green | liquefaction | 1.0 | -6.14016, 106.84679 | 25454 | 0.945 | 0.21 | 2025-08-26 (`b503775985deed0c`) | `fef47284b3832f01` |
| 7 | ![jakarta-07](finds/jakarta_07.jpg) | green | flood_river | 1.71 | -6.13585, 106.8511 | 23565 | 0.936 | 0.91 | 2025-08-26 (`b503775985deed0c`) | `fef47284b3832f01` |
| 8 | ![jakarta-08](finds/jakarta_08.jpg) | built | flood_coast | 1.0 | -6.12435, 106.85972 | 25255 | 0.853 | 0.92 | 2025-08-26 (`b503775985deed0c`) | `fef47284b3832f01` |
| 9 | ![jakarta-09](finds/jakarta_09.jpg) | green | flood_coast | 0.95 | -6.13298, 106.82523 | 22372 | 0.88 | 0.88 | 2025-08-26 (`b503775985deed0c`) | `fef47284b3832f01` |
| 10 | ![jakarta-10](finds/jakarta_10.jpg) | green | flood_river | 2.44 | -6.12435, 106.85254 | 21477 | 0.905 | 0.63 | 2025-08-26 (`b503775985deed0c`) | `fef47284b3832f01` |

## wellington

| # | Chip | Class | Hazard | Hazard value | Lat, lon | Area m² | Confidence | WorldCover agrees | Scene (receipt) | Hazard receipt |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | ![wellington-01](finds/wellington_01.jpg) | built | landslide | 1.0 | -41.29439, 174.77227 | 19237 | 0.973 | 0.96 | 2025-02-21 (`1c40e16dbde54215`) | `7376b8a6b8f5035e` |
| 2 | ![wellington-02](finds/wellington_02.jpg) | green | landslide | 1.0 | -41.24408, 174.76365 | 19237 | 0.973 | 1.0 | 2025-02-21 (`1c40e16dbde54215`) | `7376b8a6b8f5035e` |
| 3 | ![wellington-03](finds/wellington_03.jpg) | built | liquefaction | 1.0 | -41.31451, 174.81683 | 19237 | 0.973 | 0.97 | 2025-02-21 (`1c40e16dbde54215`) | `7376b8a6b8f5035e` |
| 4 | ![wellington-04](finds/wellington_04.jpg) | green | liquefaction | 1.0 | -41.25845, 174.75646 | 19237 | 0.973 | 1.0 | 2025-02-21 (`1c40e16dbde54215`) | `7376b8a6b8f5035e` |
| 5 | ![wellington-05](finds/wellington_05.jpg) | built | wildfire | 1.0 | -41.29007, 174.77658 | 19237 | 0.973 | 1.0 | 2025-02-21 (`1c40e16dbde54215`) | `7376b8a6b8f5035e` |
| 6 | ![wellington-06](finds/wellington_06.jpg) | green | wildfire | 1.0 | -41.24839, 174.75646 | 19237 | 0.973 | 1.0 | 2025-02-21 (`1c40e16dbde54215`) | `7376b8a6b8f5035e` |
| 7 | ![wellington-07](finds/wellington_07.jpg) | built | landslide | 1.0 | -41.29439, 174.78664 | 19237 | 0.973 | 0.98 | 2025-02-21 (`1c40e16dbde54215`) | `7376b8a6b8f5035e` |
| 8 | ![wellington-08](finds/wellington_08.jpg) | green | landslide | 1.0 | -41.24839, 174.76077 | 19237 | 0.973 | 1.0 | 2025-02-21 (`1c40e16dbde54215`) | `7376b8a6b8f5035e` |
| 9 | ![wellington-09](finds/wellington_09.jpg) | built | flood_river | 0.71 | -41.32888, 174.8082 | 16682 | 0.729 | 0.73 | 2025-02-21 (`1c40e16dbde54215`) | `7376b8a6b8f5035e` |
| 10 | ![wellington-10](finds/wellington_10.jpg) | built | flood_coast | 1.0 | -41.31163, 174.79814 | 15404 | 0.683 | 0.63 | 2025-02-21 (`1c40e16dbde54215`) | `7376b8a6b8f5035e` |

## cape_town

| # | Chip | Class | Hazard | Hazard value | Lat, lon | Area m² | Confidence | WorldCover agrees | Scene (receipt) | Hazard receipt |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | ![cape_town-01](finds/cape_town_01.jpg) | built | landslide | 1.0 | -33.9344, 18.45238 | 21240 | 0.973 | 0.99 | 2025-05-04 (`a51fd7a89e3f874a`) | `cd6670d2d3b2e360` |
| 2 | ![cape_town-02](finds/cape_town_02.jpg) | green | landslide | 1.0 | -33.95596, 18.44807 | 21240 | 0.973 | 1.0 | 2025-05-04 (`a51fd7a89e3f874a`) | `cd6670d2d3b2e360` |
| 3 | ![cape_town-03](finds/cape_town_03.jpg) | built | wildfire | 1.0 | -33.92865, 18.45526 | 21240 | 0.973 | 1.0 | 2025-05-04 (`a51fd7a89e3f874a`) | `cd6670d2d3b2e360` |
| 4 | ![cape_town-04](finds/cape_town_04.jpg) | green | wildfire | 1.0 | -33.97177, 18.4452 | 21240 | 0.973 | 1.0 | 2025-05-04 (`a51fd7a89e3f874a`) | `cd6670d2d3b2e360` |
| 5 | ![cape_town-05](finds/cape_town_05.jpg) | green | landslide | 1.0 | -33.96458, 18.43945 | 21240 | 0.973 | 1.0 | 2025-05-04 (`a51fd7a89e3f874a`) | `cd6670d2d3b2e360` |
| 6 | ![cape_town-06](finds/cape_town_06.jpg) | built | wildfire | 1.0 | -33.93009, 18.46101 | 21240 | 0.973 | 1.0 | 2025-05-04 (`a51fd7a89e3f874a`) | `cd6670d2d3b2e360` |
| 7 | ![cape_town-07](finds/cape_town_07.jpg) | green | wildfire | 1.0 | -33.97608, 18.44089 | 21240 | 0.973 | 1.0 | 2025-05-04 (`a51fd7a89e3f874a`) | `cd6670d2d3b2e360` |
| 8 | ![cape_town-08](finds/cape_town_08.jpg) | built | landslide | 1.0 | -33.9344, 18.4452 | 21240 | 0.972 | 1.0 | 2025-05-04 (`a51fd7a89e3f874a`) | `cd6670d2d3b2e360` |
| 9 | ![cape_town-09](finds/cape_town_09.jpg) | built | flood_coast | 0.98 | -33.92003, 18.44376 | 20742 | 0.936 | 0.83 | 2025-05-04 (`a51fd7a89e3f874a`) | `cd6670d2d3b2e360` |
| 10 | ![cape_town-10](finds/cape_town_10.jpg) | green | flood_coast | 1.0 | -33.93152, 18.47826 | 21240 | 0.905 | 0.91 | 2025-05-04 (`a51fd7a89e3f874a`) | `cd6670d2d3b2e360` |

Hazard value per hazard:

- `flood_river`: mean depth in m, 1-in-500-year river flood
- `flood_coast`: share of the block below the 2100 storm-tide level
- `landslide`: share of the block in class moderate or above (1 km data)
- `liquefaction`: share of the block in class high or very high with 0.1 g shaking (1 km data)
- `wildfire`: share of the block in a wildland-urban-interface class or burned 2017 to 2024
