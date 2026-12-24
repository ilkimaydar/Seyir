# The experiments behind Seyir: programs, plan, data sources, results

Kept by Ilkim Aydar, University of the District of Columbia. A manuscript that describes the method is in preparation. Contact: ilkim.aydar@udc.edu

This folder holds what is behind our measurements: the index and all rival methods, the programs that load the public tracks, the runs, the raw result of every run, and the plan that was fixed before the runs.

## Start here
The notebook `Seyir_Benchmarks.ipynb` at the top of the repository repeats the main measurements and says PASS or FAIL for each number: it runs the tests, computes our numbers again from the stored rows, and repeats one test day of ships from the public file. `python verify_seyir_theory.py` and `python verify_seyir_harness.py` do the same without the public file.

## Folders
| folder | content |
|---|---|
| `code/engine/` | `boxes.cpp` the index in memory with pages of 4 KB: one tree with seven kinds of entry (rectangle, shortest side, core, and four variants), the TPR-tree over corner points (the entries of the core, grouped in four dimensions), a column scan, time buckets; `boxes.py` its Python side with an independent reference in numpy |
| `code/streams.py`, `code/read_ais.py` | public tracks of ships and aircraft, growth curves of the position error, thinned reports |
| `code/experiment.py`, `code/short.py` | the measurements and the order in which they were run |
| `code/rival.py`, `code/stored.json` | the later runs with the TPR-tree over corner points, and the growth curves, settings and checksums of the first runs that they use |
| `code/public_tree.py` | our tree without the core against the TPR-tree of libspatialindex |
| `code/analyse.py`, `code/derive.py`, `code/recount.py` | all numbers, intervals and hypotheses from the rows of the runs; the few numbers that need one more step; the same numbers a second time by a program that shares no code with the first |
| `code/make_tables.py` | the tables of `../results_seyir/tables/` from the output of `analyse.py` |
| `code/verify_theory.py`, `code/theory/` | every statement behind the method checked by numbers, in exact arithmetic; seconds |
| `code/tests/` | engine against brute force, property tests, stream code on invented tracks |
| `results/runs/` | raw rows of the runs as CSV and one result file per run with file checksums, growth curves, tuned settings, versions |
| `results/analysis/` | output of `analyse.py`: numbers by key, tables, curves, expectations with PASS or FAIL |
| `results/numbers.json` | the numbers that we state, each with its file |
| `results/logs/` | logs of the runs, the tests and the checks of the statements |
| `tables/` | rows behind the drawn points |
| `plan/` | the plan, its addendum for the short runs, the plan of the later runs (`PLAN_R1.md`), and the checksums that were taken before the runs |

## By hand
```
cd code
python3 -m pytest -q tests                             # engine against brute force
python3 verify_theory.py                               # the statements by numbers
python3 short.py ships --minutes 26                    # ships; aircraft and time are the two other runs; --mock rehearses without network
python3 rival.py pages --minutes 19                    # the tree over corner points on the same streams; rival.py time measures all trees in one session
python3 analyse.py ../results/runs ../my_analysis      # all numbers again from the stored rows
python3 recount.py ../results/runs ../results/numbers.json      # the same numbers from a second program
python3 make_tables.py ../my_analysis ../my_tables
```
Python 3.10 or newer, numpy, pyarrow, g++ 13; for the tests also pytest and hypothesis, for `public_tree.py` Rtree, for faster reading of the aircraft files orjson. Versions of our runs stand in every result file.

## What to know about the runs
- **Two sets of runs.** The first set (`plan/PLAN.md`, `plan/PLAN_ADDENDUM_S.md`; files `pages_`, `structures_`, `truth_` and `time_` in `results/runs`) tested what we had expected. The tree over corner points came later, after a reader had asked for it, with a plan of its own (`plan/PLAN_R1.md`, files with `corner` in the name). Two of the earlier methods ran again as a check: for ships all 8,736 rows of pages and answers equal the stored ones, and all 960 rows of the timing stream.
- **Aircraft of the later run.** They are a second draw of the report times. The parallel reader numbered the aircraft in the order in which its processes delivered them, and the random time of the first report follows this number; files, objects and reports are the same. The two runs are therefore compared only within themselves (keys `aircraft.again.*`). `streams.py` now keeps the order of the archive.
- **Times.** The times that we state come from the later session (`time_corner_ships.csv`, keys `trees.*`), in which all trees were measured together. The first session (`time_ships.csv`, keys `time.*`) decides the row H5 of `../results_seyir/tables/expected.csv`. The ratios between the methods agree: our tree against the rectangle 0.42 and 0.44 for the certain list, 1.01 and 1.07 for the possible one, 1.87 and 1.86 for updates.
- **Settings.** Every tree got five time horizons (0, 1/32, 1/16, 1/8, 1/4 of the interval between two reports), the time buckets four lengths and four cell sizes, the corner points also two sides of the zone in their cost. The choice was made on 20 July 2024 by the pages for both lists together; `tuning_*.csv` holds every setting that was tried.
- **A sharper test.** No box is ever shorter than the core was when it was drawn, so a page could also be skipped if the zone is shorter than that. On the ships at 30 and 60 minutes and on the aircraft this saved not one page, and we do without it (method `core, weighted, sharper test`).

## Data
All data are public and are fetched from their official addresses with size and SHA-256 (`data_files.csv`). No track is stored here except the extract behind the two figures that explain the method. See `DATA_SOURCES.md`. The programs drop ship numbers, names and transponder addresses while they read.

## Licence
Programs: MIT. Texts, plans and results: CC BY 4.0. See the front page of the repository; the data keep the licences of their owners.

## How this was made
Claude (Anthropic), a generative artificial intelligence system, wrote and ran the programs under the direction of the authors, who take full responsibility for the content.
