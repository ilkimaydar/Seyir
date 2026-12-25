# Seyir

**Answers which ships, cars or planes are certainly in a zone and which ones may be there, while their last reports grow old.**

Kept by Ilkim Aydar, University of the District of Columbia. A manuscript that describes the method is in preparation.

<!-- project: badges -->
[![Code: MIT](https://img.shields.io/badge/Code-MIT-blue.svg)](LICENSE)
[![verification](https://github.com/ilkimaydar/Seyir/actions/workflows/ci.yml/badge.svg)](https://github.com/ilkimaydar/Seyir/actions/workflows/ci.yml)
[![Quickstart in Colab](https://img.shields.io/badge/Colab-Quickstart-F9AB00)](https://colab.research.google.com/github/ilkimaydar/Seyir/blob/main/Seyir_Quickstart.ipynb)
[![Benchmarks in Colab](https://img.shields.io/badge/Colab-Benchmarks-F9AB00)](https://colab.research.google.com/github/ilkimaydar/Seyir/blob/main/Seyir_Benchmarks.ipynb)
[![Demo](https://img.shields.io/badge/Hugging_Face-Demo-FFD21E)](https://huggingface.co/spaces/ilkimaydar/Seyir-demo)
<!-- end -->

**Seyir** (Turkish for "voyage") keeps objects that report their place from time to time, such as ships or aircraft. Between two reports nobody knows exactly where they are, and the region where they can be grows. Ask who is in a zone and you therefore get two lists: whoever is there for certain, and whoever may be there.

1. **Two lists for one zone** (`Fleet.ask`). A report carries the error of the place, the error of the speed and the largest acceleration. The list of certain objects holds whatever happened since the last report.
2. **A bound from the inside** (the core). Trees for moving objects remember a group by the rectangle around it. That says which objects may be in a zone, but not that any of them is certainly there. The core is a second, smaller box that moves and grows with the group and stays valid until the next update. Pages without a certain answer stay closed.

## Installation and quick start

```bash
pip install git+https://github.com/ilkimaydar/Seyir      # Python 3.10 or newer, numpy, and g++ on Linux
python -m seyir.selftest  # builds the index at the first use (about ten seconds), then seconds
```

```python
from seyir import Fleet, gulf

ids, reports = gulf()                                                    # 1,600 invented ships, the last report of each, one every 30 minutes
fleet = Fleet(horizon=1800 / 16, zone=6500)                              # seconds ahead, metres
fleet.update(ids, reports, now=7200)

zone = (15000, 43500, 27000, 55500)                                      # x1, y1, x2, y2 in metres
for minutes in (0, 2, 5):
    a = fleet.ask(zone, 7200 + 60 * minutes)
    print(f"{minutes} minutes later: {len(a.certain)} ships are certainly in the zone, {len(a.possible)} may be")

fleet.report([7], 7260, x=20000, y=50000, vx=4.0, vy=1.5, error=20, acceleration=0.25, until=16)      # a new report of ship 7
print(7 in fleet.ask(zone, 7260).certain)
```

### In place of another index: the same zones for every method

All methods that we compare with are part of the package and give the same lists. They differ in the pages of 4,096 bytes that they open:

```python
import numpy as np
from seyir import METHODS, Fleet, gulf

ids, reports = gulf()
g = np.random.default_rng(1)
corner = reports[g.integers(0, len(ids), 200), 1:3] - g.uniform(0, 12000, (200, 2))
zones = np.hstack([corner, corner + 12000])
for method in ("core, weighted", "corner points, best path", "rectangle", "shortest side", "time buckets", "scan"):
    fleet = Fleet(horizon=1800 / 16, zone=6500, method=method)
    fleet.update(ids, reports, now=7200)
    p = fleet.pages(zones, 7200)
    print(f"{method:24s} {p['certain'].mean():5.1f} pages for the certain list, {p['possible'].mean():5.1f} for the possible one")
```

## Notebooks for Google Colab

`Seyir_Quickstart.ipynb` shows how both lists change while the reports grow old. `Seyir_Benchmarks.ipynb` repeats our measurements: it runs the tests, checks the statements in exact arithmetic, computes the printed numbers again from the rows of the runs and repeats one test day of ships from the public file, one line each, PASS or FAIL. A processor is enough, and no sign-in to any service is needed.

## Repeating the experiments

### Hardware

| part | machine | time |
|---|---|---|
| package, verification, tables, figures | any Linux computer with g++ | minutes |
| all runs | Google Colab, high-memory runtime without a graphics processor: 8 virtual processors (AMD EPYC 7B12), 51 GB of memory, Python 3.13, g++ 13.3 | 51 minutes together |

No graphics processor was used.

### 1. Set-up and verification

```bash
git clone https://github.com/ilkimaydar/Seyir && cd Seyir
pip install ".[dev]"
python verify_seyir_theory.py       # the statements behind the method in exact arithmetic
python verify_seyir_harness.py      # all methods against a loop over all objects, sources, unit tests, our numbers again from the raw rows, tables, figures
```

### 2. The runs

`python run_seyir_benchmarks.py --list` names every run with its command, `--run NAME` starts one inside `study/`, the complete archive of the experiments. The tracks come from their public addresses with checksums.

| run | what | minutes |
|---|---|---|
| ships | eight test days of ships, five report gaps, all methods | 17.9 |
| aircraft | four test days of aircraft | 10.1 |
| time | times in memory, up to 8 days laid over one another (the machine must be alone) | 4.0 |
| corner | the TPR-tree over corner points on the same days of ships, and on aircraft | 9.4 |
| corner_time | times of all trees in one session (the machine must be alone) | 3.4 |
| horizon | longer time horizons for every tree, and the test days again for the trees that chose one | 5.0 |
| horizon_aircraft | the same horizons for aircraft on the training day (no tree chose a longer one) | 1.4 |

### 3. Tables and figures from the stored results

```bash
python export_seyir_tables.py       # results_seyir/tables/tables.md
python plot_seyir_figures.py        # results_seyir/figures/*.pdf and *.png
```

## Results in this repository

* `results_seyir/tables/`: pages, ratios, the tree over corner points beside ours, times, errors against the true places, and what we had expected before the runs, as CSV and in `tables.md`.
* `results_seyir/figures/`: two figures that explain the method on real ships near Gothenburg, and two with the measurements.
* `study/results/runs/`: the raw rows of every run (not only means), one row per day, quarter of an hour, zone size and method, with checksums of the public files, tuned settings and versions; `study/results/numbers.json` names the file behind each number.

## What we measured

Ships in United States waters on eight days of 2024 and aircraft on four days, thinned to one report every 1 to 60 minutes. The places in between are the truth. All methods run in one program and count pages of 4 KB.

* **Who is certainly in the zone.** With one report every 15 minutes the core opens 71 percent of the pages of the best tree without cores (95 percent interval 69 to 74), with one per hour 61 percent (59 to 64), and for aircraft at 15 minutes 50 percent (47 to 53).
* **The core pays only if the boxes are grouped for it.** With the usual insertion into rectangles a tree with the same core opens 0.94, 0.96 and 1.17 times the pages of the best tree without cores for the certain ships at 15, 30 and 60 minutes, and 1.06 times for aircraft at 15 minutes. Two ways of grouping reach the gain. One is our insertion, which weighs both lists. The other is a TPR-tree that takes the lower and the upper sides of a box for one moving point in four dimensions; it stores the same entries. We measured it later, after a reader had asked for it. For the certain ships it does about as well: with one report every 15, 30 and 60 minutes our tree opens 0.93, 1.01 and 1.03 times its pages. For aircraft it does better (see below). Both are in the package.
* **Who may be there.** For ships this list takes 0.95 to 1.07 times the pages of the enclosing rectangle, the most with one report every five minutes.
* **The same chance for every tree.** The insertion of each tree looks ahead over a time horizon that we chose on another day. One rival had taken the longest horizon that we first tried, so we later gave every tree three longer ones, up to two report intervals. With reports every 15, 30 and 60 minutes no tree chose one of them. Every five minutes four trees did, ours too, and our lead over the rectangle there fell from 12 to 3 percent. All tables, figures and numbers here are those after this run.
* **Right or wrong.** On days that were not used for the settings at most 0.015 percent of the certain answers were wrong and at most 0.009 percent of the objects in a zone were missing from the longer list.
* **Two expectations failed.** The longer list of aircraft at 15 minutes takes 1.11 times the pages of the rectangle, and we had allowed 1.10. One extrapolated place per ship errs for 4.6 percent of the ships in zones of 5 km at 30 minutes, and we had expected 5 percent or more. `results_seyir/tables/expected.csv` lists all twelve rows of our plan; the aircraft at 15 minutes stand in two of them.

## Structure

* `seyir/`: the package. `fleet.py` (reports, zones, answers), `boxes.py` and `engine/boxes.cpp` (one tree with seven kinds of entry, the TPR-tree over corner points, time buckets, scan; pages of 4 KB in memory), `data/` (the invented gulf), `selftest.py`.
* `study/`: programs, plan, tests and results of the experiments; start with `study/README.md` and `study/DATA_SOURCES.md` (addresses, checksums and licences of all public data).
* `project.json` with name, author, version and addresses; `sync_metadata.py` writes them into all other files.
* `verify_seyir_theory.py`, `verify_seyir_harness.py`, `run_seyir_benchmarks.py`, `export_seyir_tables.py`, `plot_seyir_figures.py`, `figures/`.

## Where it does not help

* **Objects that report often or lie far apart.** Their boxes are small compared with the region of a page, and the core saves hardly anything: 3 percent of the pages with one report every five minutes and 1 percent with one per minute, where the 95 percent interval (0.94 to 1.04 times the pages) allows for no gain at all. The possible list costs up to 7 percent more pages there. Enclosing rectangles are then the simpler choice.
* **Only the possible objects are asked for.** The enclosing rectangle alone answers that question. For the state in 15 minutes the core even reads 9 percent more pages for this list.
* **Aircraft.** With one report every 15 minutes our tree opens 22 percent more pages than the TPR-tree over corner points for the certain list (12 to 32), and 16 percent more for the possible one. Take `method="corner points, best path"` there.
* **Many updates, few questions.** An update takes 25.1 microseconds in place of 13.5 with the usual insertion into rectangles (112,418 ships in memory).
* **The word certain is a promise about the errors that you state.** It holds as far as the reported errors, growth and acceleration cover the truth. With settings from other days, our boxes held between 99.84 and 99.95 percent of the true places.
* The index lives in memory. It counts pages of 4 KB as a disk would read them, but it does not write them to a disk.

## Citation

<!-- project: citation -->
```bibtex
@software{aydar2026seyir,
  author = {Aydar, Ilkim},
  title = {Seyir: which moving objects are certainly in a zone and which ones may be there},
  year = {2026},
  version = {0.1.0},
  url = {https://github.com/ilkimaydar/Seyir},
  note = {a manuscript that describes the method is in preparation}
}
```
<!-- end -->

## Licence

Programs: [MIT](LICENSE). Texts, plans, figures and results: [CC BY 4.0](LICENSE-TEXTS.md). `THIRD_PARTY.md` names the data of others.

## How it was made

Claude (Anthropic), a generative artificial intelligence system, wrote and ran the programs under the direction of the authors, who take full responsibility for the content.
