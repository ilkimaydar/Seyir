# The experiments behind Seyir: programs, plan, data sources, results

Kept by Ilkim Aydar, University of the District of Columbia. A manuscript that describes the method is in preparation. Contact: ilkim.aydar@udc.edu

This folder holds what is behind our measurements: the index and all rival methods, the programs that load the public tracks, the runs, the raw result of every run, and the plan that was fixed before the runs.

## Start here
The notebook `Seyir_Benchmarks.ipynb` at the top of the repository repeats the main measurements and says PASS or FAIL for each number: it runs the tests, computes our numbers again from the stored rows, and repeats one test day of ships from the public file. `python verify_seyir_theory.py` and `python verify_seyir_harness.py` do the same without the public file.

## Folders
| folder | content |
|---|---|
| `code/engine/` | `boxes.cpp` the index in memory with pages of 4 KB: one tree with seven kinds of entry (rectangle, shortest side, core, and four variants), a column scan, time buckets; `boxes.py` its Python side with an independent reference in numpy |
| `code/streams.py`, `code/read_ais.py` | public tracks of ships and aircraft, growth curves of the position error, thinned reports |
| `code/experiment.py`, `code/short.py` | the measurements and the order in which they were run |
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
| `plan/` | the plan, its addendum for the short runs, and the checksums that were taken before the runs |

## By hand
```
cd code
python3 -m pytest -q tests                             # engine against brute force
python3 verify_theory.py                               # the statements by numbers
python3 short.py ships --minutes 26                    # ships; aircraft and time are the two other runs; --mock rehearses without network
python3 analyse.py ../results/runs ../my_analysis      # all numbers again from the stored rows
python3 recount.py ../results/runs ../results/numbers.json      # the same numbers from a second program
python3 make_tables.py ../my_analysis ../my_tables
```
Python 3.10 or newer, numpy, pyarrow, g++ 13; for the tests also pytest and hypothesis, for `public_tree.py` Rtree, for faster reading of the aircraft files orjson. Versions of our runs stand in every result file.

## Data
All data are public and are fetched from their official addresses with size and SHA-256 (`data_files.csv`). No track is stored here except the extract behind the two figures that explain the method. See `DATA_SOURCES.md`. The programs drop ship numbers, names and transponder addresses while they read.

## Licence
Programs: MIT. Texts, plans and results: CC BY 4.0. See the front page of the repository; the data keep the licences of their owners.

## How this was made
Claude (Anthropic), a generative artificial intelligence system, wrote and ran the programs under the direction of the authors, who take full responsibility for the content.
