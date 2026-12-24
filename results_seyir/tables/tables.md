# Our tables
Written by `export_seyir_tables.py` from the files in this folder. "open": this run was not finished when the version was made.

**pages per query, means over the test days and zones** (`pages.csv`)

| method | ships, certain, 15 min | ships, certain, 30 min | ships, certain, 60 min | ships, possible, 15 min | ships, possible, 30 min | ships, possible, 60 min | aircraft, certain, 15 min | aircraft, possible, 15 min |
|---|---|---|---|---|---|---|---|---|
| enclosing rectangle | 5.7 | 7.5 | 10.5 | 5.7 | 7.5 | 10.5 | 21.8 | **21.8** |
| shortest side | 5.1 | 5.5 | 5.9 | 5.8 | 7.5 | 10.6 | 8.2 | 22.4 |
| time buckets | 8.9 | 7.5 | 6.5 | 20.7 | 24.5 | 31.6 | 9.1 | 85.6 |
| scan | 142.1 | 145.6 | 148.8 | 142.1 | 145.6 | 148.8 | 119.4 | 119.4 |
| core, plain | 4.8 | 5.3 | 6.9 | 5.8 | 7.6 | 10.9 | 8.7 | 23.3 |
| core, weighted | **3.6** | **3.8** | **3.6** | **5.5** | **7.2** | **10.1** | **4.1** | 24.2 |

**pages of our tree relative to the others, 95 percent intervals** (`ratios.csv`)

| stream | minutes between two reports | best tree without cores | certain list, to the best tree without cores | certain list, to the enclosing rectangle | possible list, to the enclosing rectangle |
|---|---|---|---|---|---|
| ships | 1 | rectangle, best path | 0.95 [0.94, 0.97] | 0.95 [0.94, 0.97] | 1.02 [1.00, 1.04] |
| ships | 5 | rectangle, best path | 0.88 [0.86, 0.90] | 0.88 [0.86, 0.90] | 1.01 [0.99, 1.03] |
| ships | 15 | shortest side, weighted | 0.71 [0.69, 0.74] | 0.63 [0.61, 0.66] | 0.97 [0.95, 0.98] |
| ships | 30 | shortest side, weighted | 0.69 [0.67, 0.72] | 0.51 [0.49, 0.53] | 0.96 [0.93, 1.00] |
| ships | 60 | shortest side, weighted | 0.61 [0.59, 0.64] | 0.34 [0.32, 0.37] | 0.95 [0.93, 0.98] |
| aircraft | 5 | shortest side, weighted | 0.54 [0.52, 0.56] | 0.46 [0.44, 0.49] | 0.96 [0.94, 0.98] |
| aircraft | 15 | shortest side, weighted | 0.50 [0.47, 0.53] | 0.19 [0.18, 0.20] | 1.11 [1.09, 1.13] |

**a TPR-tree over the corner points of the boxes, which stores the same entries, beside our tree: pages per query, ratio with 95 percent interval** (`corner_points.csv`)

| stream | minutes between two reports | list | corner points | core, weighted | core, weighted to corner points |
|---|---|---|---|---|---|
| ships | 15 | certain | 3.9 | 3.6 | 0.93 [0.91, 0.96] |
| ships | 30 | certain | 3.8 | 3.8 | 1.01 [0.96, 1.07] |
| ships | 60 | certain | 3.5 | 3.6 | 1.03 [0.98, 1.08] |
| aircraft | 15 | certain | 3.4 | 4.2 | 1.22 [1.12, 1.32] |
| ships | 15 | possible | 6.1 | 5.5 | 0.90 [0.89, 0.92] |
| ships | 30 | possible | 7.9 | 7.2 | 0.92 [0.89, 0.95] |
| ships | 60 | possible | 10.9 | 10.1 | 0.92 [0.90, 0.95] |
| aircraft | 15 | possible | 21.3 | 24.7 | 1.16 [1.13, 1.18] |

**microseconds per query and per update and pages per query, eight days of ships laid over one another** (`times.csv`)

| method | session | ships | certain list | possible list | update | pages, certain list | pages, possible list |
|---|---|---|---|---|---|---|---|
| core, weighted | all trees | 112,418 | 3.3 | 9.4 | 25.1 | 7.4 | 20.0 |
| core | all trees | 112,418 | 5.3 | 9.6 | 12.1 | 12.5 | 20.1 |
| corner points | all trees | 112,418 | 3.8 | 10.8 | 20.3 | 8.7 | 23.5 |
| corner points, best path | all trees | 112,418 | **3.2** | 9.7 | 27.6 | **6.8** | 20.3 |
| rectangle | all trees | 112,418 | 7.5 | **8.9** | 13.5 | 18.6 | **18.6** |
| rectangle, best path | all trees | 112,418 | 7.7 | 9.0 | 26.5 | 19.3 | 19.3 |
| shortest side, weighted | all trees | 112,418 | 5.9 | 9.8 | 32.8 | 13.3 | 20.2 |
| time buckets | earlier | 112,418 | 41.3 | 727.7 | 1.5 | 16.9 | 59.1 |
| scan | earlier | 112,418 | 457.5 | 457.4 | **0.1** | 1124.8 | 1124.8 |

**the two lists against the true places, percent of the objects inside** (`truth.csv`)

| stream | minutes between two reports | side of the zone in km | wrong among the certain ones | missing among the possible ones | one extrapolated place: wrong or missing | last reported place: wrong or missing | named as certain | possible ones for each object inside |
|---|---|---|---|---|---|---|---|---|
| ships | 1 | 1 | 0.000 | 0.003 | 0.7 | 1.3 | 44.3 | 1.6 |
| ships | 1 | 2 | 0.001 | 0.002 | 0.3 | 0.7 | 60.5 | 1.3 |
| ships | 1 | 5 | 0.001 | 0.001 | 0.2 | 0.4 | 79.6 | 1.2 |
| ships | 1 | 10 | 0.001 | 0.001 | 0.1 | 0.3 | 88.9 | 1.1 |
| ships | 1 | 20 | 0.000 | 0.001 | 0.1 | 0.1 | 94.4 | 1.0 |
| ships | 5 | 1 | 0.013 | 0.001 | 2.0 | 3.5 | 20.9 | 2.4 |
| ships | 5 | 2 | 0.000 | 0.000 | 1.2 | 2.3 | 30.2 | 1.8 |
| ships | 5 | 5 | 0.000 | 0.001 | 0.7 | 1.4 | 51.1 | 1.4 |
| ships | 5 | 10 | 0.000 | 0.001 | 0.4 | 0.9 | 71.3 | 1.2 |
| ships | 5 | 20 | 0.000 | 0.000 | 0.2 | 0.6 | 84.8 | 1.1 |
| ships | 15 | 1 | 0.000 | 0.001 | 4.7 | 5.1 | 8.1 | 5.2 |
| ships | 15 | 2 | 0.000 | 0.003 | 3.7 | 4.6 | 12.1 | 3.6 |
| ships | 15 | 5 | 0.000 | 0.002 | 2.3 | 3.3 | 20.6 | 2.3 |
| ships | 15 | 10 | 0.002 | 0.002 | 1.5 | 2.3 | 33.0 | 1.7 |
| ships | 15 | 20 | 0.002 | 0.002 | 0.9 | 1.5 | 55.4 | 1.4 |
| ships | 30 | 1 | 0.000 | 0.004 | 7.3 | 6.3 | 4.4 | 8.7 |
| ships | 30 | 2 | 0.015 | 0.001 | 6.1 | 6.3 | 6.3 | 5.9 |
| ships | 30 | 5 | 0.004 | 0.005 | 4.6 | 5.3 | 10.8 | 3.4 |
| ships | 30 | 10 | 0.001 | 0.006 | 3.3 | 3.9 | 17.3 | 2.3 |
| ships | 30 | 20 | 0.004 | 0.004 | 2.1 | 2.8 | 30.4 | 1.7 |
| ships | 60 | 1 | 0.000 | 0.000 | 10.1 | 6.8 | 2.3 | 14.8 |
| ships | 60 | 2 | 0.000 | 0.005 | 8.8 | 7.7 | 3.3 | 9.8 |
| ships | 60 | 5 | 0.000 | 0.007 | 7.3 | 7.4 | 5.7 | 5.5 |
| ships | 60 | 10 | 0.000 | 0.008 | 5.8 | 6.0 | 9.0 | 3.4 |
| ships | 60 | 20 | 0.004 | 0.009 | 4.1 | 4.3 | 16.0 | 2.3 |
| aircraft | 5 | 20 | 0.000 | 0.000 | 31.6 | 93.7 | 11.7 | 12.5 |
| aircraft | 5 | 50 | 0.000 | 0.007 | 17.2 | 66.7 | 17.3 | 5.5 |
| aircraft | 5 | 100 | 0.000 | 0.000 | 8.9 | 39.5 | 25.8 | 2.9 |
| aircraft | 5 | 200 | 0.000 | 0.001 | 4.0 | 22.3 | 42.9 | 1.8 |
| aircraft | 15 | 20 | 0.000 | 0.000 | 89.8 | 130.0 | 5.2 | 68.3 |
| aircraft | 15 | 50 | 0.000 | 0.007 | 58.8 | 108.7 | 6.9 | 22.2 |
| aircraft | 15 | 100 | 0.000 | 0.000 | 35.2 | 84.9 | 9.8 | 9.0 |
| aircraft | 15 | 200 | 0.000 | 0.000 | 18.1 | 59.8 | 16.1 | 4.3 |

**the streams of reports, means over the test days** (`streams.csv`)

| stream | minutes between two reports | objects | boxes that meet a point | median half side of a box in m | true places inside the box, percent |
|---|---|---|---|---|---|
| ships | 1 | 11,602 | 13.9 | 140 | 99.84 |
| ships | 5 | 13,528 | 19.8 | 897 | 99.93 |
| ships | 15 | 14,168 | 43.8 | 3,256 | 99.95 |
| ships | 30 | 14,507 | 74.7 | 6,767 | 99.95 |
| ships | 60 | 14,826 | 132.8 | 13,761 | 99.95 |
| aircraft | 5 | 9,378 | 41.9 | 39,779 | 99.89 |
| aircraft | 15 | 11,891 | 314.0 | 131,209 | 99.94 |

**what we expected before the runs, and what came** (`expected.csv`)

| expectation | held | measured |
|---|---|---|
| H1 ships 15 min | yes | pages for certain queries, the core / best tree without cores 0.711 [0.686, 0.738], limit 0.75 |
| H1 ships 30 min | yes | pages for certain queries, the core / best tree without cores 0.693 [0.666, 0.716], limit 0.75 |
| H1 ships 60 min | yes | pages for certain queries, the core / best tree without cores 0.611 [0.587, 0.636], limit 0.75 |
| H1r ships 30 min | yes | the core / rectangle 0.508 [0.488, 0.528], limit 0.60 |
| H1r ships 60 min | yes | the core / rectangle 0.343 [0.323, 0.365], limit 0.60 |
| H3 ships | yes | the core / rectangle at 1, 5, 15, 30, 60 min: 0.952, 0.879, 0.633, 0.508, 0.343 |
| H2 ships | yes | possible queries, the core / rectangle at 1, 5, 15, 30, 60 min: 1.018, 1.011, 0.969, 0.965, 0.954; pages per update: 0.995, 0.987, 0.920, 0.943, 0.941; limit 1.10 |
| H4 ships | no | boxes hold the truth in at least 99.5 percent: True; most wrong certain answers 0.0001, most missed 0.0001 (limit 0.005); extrapolation wrong or missing at least 0.046 (limit 0.05) |
| H6 aircraft 15 min | no | certain 0.503, possible 1.110, limits 0.75 and 1.10 |
| H2 aircraft | no | possible queries, the core / rectangle at 5, 15 min: 0.957, 1.110; pages per update: 0.878, 0.968; limit 1.10 |
| H4 aircraft | yes | boxes hold the truth in at least 99.5 percent: True; most wrong certain answers 0.0000, most missed 0.0001 (limit 0.005); extrapolation wrong or missing at least 0.352 (limit 0.05) |
| H5 ships | yes | time at 4, 8 days laid over one another, reports every 15 minutes: certain at most 0.75, possible at most 1.10 of the rectangle, possible at most 0.5 of the time buckets |
