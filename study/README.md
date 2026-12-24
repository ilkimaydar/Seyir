# The experiments behind Seyir: programs, plan, data sources

Kept by Ilkim Aydar, University of the District of Columbia. A manuscript that describes the method is in preparation. Contact: ilkim.aydar@udc.edu

This folder holds what is behind our measurements: the index and all rival methods, the programs that load the public tracks, the runs, and the plan that was fixed before the runs. **The results of the three runs follow**; each is added when it has been read.

## Start here
`python verify_seyir_theory.py` and `python verify_seyir_harness.py` at the top of the repository run the tests. A notebook that repeats the measurements comes with the results.

## Folders
| folder | content |
|---|---|
| `code/engine/` | `boxes.cpp` the index in memory with pages of 4 KB: one tree with seven kinds of entry (rectangle, shortest side, core, and four variants), a column scan, time buckets; `boxes.py` its Python side with an independent reference in numpy |
| `code/streams.py`, `code/read_ais.py` | public tracks of ships and aircraft, growth curves of the position error, thinned reports |
| `code/experiment.py`, `code/short.py` | the measurements and the order in which they are run |
| `code/public_tree.py` | our tree without the core against the TPR-tree of libspatialindex |
| `code/analyse.py`, `code/recount.py` | all numbers, intervals and hypotheses from the rows of the runs; the same numbers a second time by a program that shares no code with the first |
| `code/verify_theory.py`, `code/theory/` | every statement behind the method checked by numbers, in exact arithmetic; seconds |
| `code/tests/` | engine against brute force, property tests, stream code on invented tracks |
| `plan/` | the plan, its addendum for the short runs, and the checksums that were taken before the runs |

## By hand
```
cd code
python3 -m pytest -q tests                             # engine against brute force
python3 verify_theory.py                               # the statements by numbers
python3 short.py ships --minutes 26                    # ships; aircraft and time are the two other runs; --mock rehearses without network
```
Python 3.10 or newer, numpy, pyarrow, g++ 13; for the tests also pytest and hypothesis, for `public_tree.py` Rtree, for faster reading of the aircraft files orjson.

## Data
All data are public and are fetched from their official addresses with size and SHA-256. No track is stored here except the extract behind the two figures. See `DATA_SOURCES.md`. The programs drop ship numbers, names and transponder addresses while they read.

## Licence
Programs: MIT. Texts, plans and results: CC BY 4.0. See the front page of the repository; the data keep the licences of their owners.

## How this was made
Claude (Anthropic), a generative artificial intelligence system, wrote and ran the programs under the direction of the authors, who take full responsibility for the content.
