# The experiments behind Seyir: programs, plan, data sources, results

Maintained by Ilkim Aydar, University of the District of Columbia. A manuscript that describes the method is in preparation. Contact: ilkim.aydar@udc.edu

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
| `code/horizon.py`, `code/stored_r2.json` | the last runs, with longer time horizons for every tree, and the stored pages that they are compared with |
| `code/public_tree.py` | our tree without the core against the TPR-tree of libspatialindex |
| `code/analyse.py`, `code/derive.py`, `code/recount.py` | all numbers, intervals and hypotheses from the rows of the runs; the few numbers that need one more step; the same numbers a second time by a program that shares no code with the first |
| `code/make_tables.py` | the tables of `../results_seyir/tables/` from the output of `analyse.py` |
| `code/verify_theory.py`, `code/theory/` | every statement behind the method checked by numbers, in exact arithmetic; seconds |
| `code/tests/` | engine against brute force, property tests, stream code on invented tracks |
| `results/runs/` | raw rows of the runs as CSV and one result file per run with file checksums, growth curves, tuned settings, versions |
| `results/analysis/` | output of `analyse.py`: numbers by key, tables, curves, expectations with PASS or FAIL |
| `results/numbers.json` | the numbers that we state, each with its file |
| `results/logs/` | logs of the runs, the tests and the checks of the statements |
| `upg1/` | later aircraft runs: plan (cleaned copy) and its addendum, programs, the engine with counting functions, every output row |
| `upg2/` | the larger sets of `upg1/` again with own report times for every copy: plan (cleaned copy), program, every output row |
| `later_check.py` | the numbers of `upg1/` and `upg2/` again from their rows; with `--rerun` compares a second run row by row |
| `results/numbers_later.json` | the numbers of `upg1/` and `upg2/`, each with its file |
| `tables/` | rows behind the drawn points; `scale_rows.csv` holds those of the larger sets |
| `plan/` | the plan, its addendum for the short runs, the plans of the later runs (`PLAN_R1.md` for the tree over corner points, `PLAN_R2.md` for the longer horizons), and the checksums that were taken before the runs |

## By hand
```
cd code
python3 -m pytest -q tests                             # engine against brute force
python3 verify_theory.py                               # the statements by numbers
python3 short.py ships --minutes 26                    # ships; aircraft and time are the two other runs; --mock rehearses without network
python3 rival.py pages --minutes 19                    # the tree over corner points on the same streams; rival.py time measures all trees in one session
python3 horizon.py --part ships --minutes 17           # longer time horizons for every tree; --part aircraft for the aircraft
python3 analyse.py ../results/runs ../my_analysis      # all numbers again from the stored rows
python3 recount.py ../results/runs ../results/numbers.json      # the same numbers from a second program
python3 make_tables.py ../my_analysis ../my_tables
```
Python 3.10 or newer, numpy, pyarrow, g++ 13; for `upg1/summary_u1.py` and `upg1/numbers_u1.py` also pandas; for the tests also pytest and hypothesis, for `public_tree.py` Rtree, for faster reading of the aircraft files orjson. Versions of our runs stand in every result file.

## What to know about the runs
- **Four sets of runs.** The first set (`plan/PLAN.md`, `plan/PLAN_ADDENDUM_S.md`; files `pages_`, `structures_`, `truth_` and `time_` in `results/runs`) tested what we had expected. The tree over corner points came later, after a reader had asked for it, with a plan of its own (`plan/PLAN_R1.md`, files with `corner` in the name). Two of the earlier methods ran again as a check: for ships all 8,736 rows of pages and answers equal the stored ones, and all 960 rows of the timing stream. The longer horizons came third (`plan/PLAN_R2.md`, files with `horizon` in the name). Last came longer steps and smaller cells for the time buckets, and the levels of the trees with eight days laid over one another (`plan/PLAN_R3.md`, `code/steps.py`, files with `steps` or `levels` in the name).
- **Aircraft of the later run.** They are a second draw of the report times. The parallel reader numbered the aircraft in the order in which its processes delivered them, and the random time of the first report follows this number; files, objects and reports are the same. The two runs are therefore compared only within themselves (keys `aircraft.again.*`). `streams.py` now keeps the order of the archive.
- **Times.** The times that we state come from the later session (`time_corner_ships.csv`, keys `trees.*`), in which all trees were measured together. The first session (`time_ships.csv`, keys `time.*`) decides the row H5 of `../results_seyir/tables/expected.csv`. The ratios between the methods agree: our tree against the rectangle 0.42 and 0.44 for the certain list, 1.01 and 1.07 for the possible one, 1.87 and 1.86 for updates.
- **Settings.** Every tree first got five time horizons (0, 1/32, 1/16, 1/8, 1/4 of the interval between two reports), the time buckets four lengths and four cell sizes, the corner points also two sides of the zone in their cost. The choice was made on 20 July 2024 by the pages for both lists together; `tuning_*.csv` holds every setting that was tried.
- **Longer horizons.** The shortest side had taken the end of this grid at 15 and 30 minutes, so all trees later also got 1/2, 1 and 2 intervals on the same day. At 15, 30 and 60 minutes for ships and at 15 minutes for aircraft (`tuning_horizon_aircraft.csv`) no tree chose a longer one. For ships at 5 minutes four trees did: rectangle 150 seconds, shortest side 150, shortest side with our weight 300, core with the weight 600. As the plan says, their new rows replace the old ones (`analyse.py`), and the control at one minute takes the same shares of the interval. With the choice from the short grid our tree had read 0.88 in place of 0.97 times the pages of the better rectangle for the certain list at 5 minutes, and 1.01 in place of 1.07 times for the possible one; at one minute it was 0.95 in place of 0.99. We state the later numbers. The aircraft at 5 minutes keep the short grid. All 180 old settings gave the stored pages again.
- **A sharper test.** No box is ever shorter than the core was when it was drawn, so a page could also be skipped if the zone is shorter than that. On the ships at 30 and 60 minutes and on the aircraft this saved not one page, and we do without it (method `core, weighted, sharper test`).

## Later aircraft runs (`upg1/`, `upg2/`)
The front page of the repository states the results and gives the commands. What to know:
- **Engine.** `upg1/src/boxes.cpp` is `code/engine/boxes.cpp` with added functions that record the pages a query reads. Before the other steps, one day is run with both engines; they returned the same answers and page counts (`upg1/out/control_original.csv`, `control_copy.csv`). In `upg2/`, the size without copies returned the rows of `upg1/` exactly (`upg2/out/control.json`).
- **Readings that the plans fixed.** Held: in every draw our tree read less than 0.6 of the certain pages of the best tree without cores, and the tree over corner points read fewer than ours; with own report times the saving still grows with the number of aircraft, and shared times do not favour cores by more than the margin of 0.05. Missed: with 500 pages of buffer our tree does not miss fewer pages on one day; the formula is within 2 percent in 95 percent of the comparisons, not in all; a zone side five times larger does not remove half of the gap to the corner points. `upg1/PLAN_U1_ADDENDUM.md` was written after the result of the formula was seen and is exploratory.
- **Names.** The programs and plans use the short names U1 and U2 for the two runs, and `CP4_SCRATCH` for the folder that holds the data. `upg1/SHA256SUMS` lists the checksums of the six archive files.
- **Differences from the programs as run.** Only paths and words in comments and messages.
- **Test readers.** The test readers named in the two plans are AI sessions of our own, and not those of a journal or a conference.

## Data
All data are public and are fetched from their official addresses with size and SHA-256 (`data_files.csv`). No track is stored here except the extract behind the two figures that explain the method. See `DATA_SOURCES.md`. The programs drop ship numbers, names and transponder addresses while they read.

## Licence
Programs: MIT. Texts, plans and results: CC BY 4.0. See the front page of the repository; the data keep the licences of their owners.

## How this was made
Claude (Anthropic), a generative artificial intelligence system, wrote and ran the programs under the direction of the authors, who take full responsibility for the content.
