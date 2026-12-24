# Seyir

**Answers which ships, cars or planes are certainly in a zone and which ones may be there, while their last reports grow old.**

Kept by Ilkim Aydar, University of the District of Columbia. A manuscript that describes the method is in preparation.

<!-- project: badges -->
[![Code: MIT](https://img.shields.io/badge/Code-MIT-blue.svg)](LICENSE)
[![verification](https://github.com/ilkimaydar/Seyir/actions/workflows/ci.yml/badge.svg)](https://github.com/ilkimaydar/Seyir/actions/workflows/ci.yml)
[![Quickstart in Colab](https://img.shields.io/badge/Colab-Quickstart-F9AB00)](https://colab.research.google.com/github/ilkimaydar/Seyir/blob/main/Seyir_Quickstart.ipynb)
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
for method in ("core, weighted", "rectangle", "shortest side", "time buckets", "scan"):
    fleet = Fleet(horizon=1800 / 16, zone=6500, method=method)
    fleet.update(ids, reports, now=7200)
    p = fleet.pages(zones, 7200)
    print(f"{method:16s} {p['certain'].mean():5.1f} pages for the certain list, {p['possible'].mean():5.1f} for the possible one")
```

## Notebooks for Google Colab

`Seyir_Quickstart.ipynb` shows how both lists change while the reports grow old.

## Repeating the experiments

### Hardware

| part | machine | time |
|---|---|---|
| package, verification, figures | any Linux computer with g++ | minutes |
| all runs | Google Colab, high-memory runtime without a graphics processor: 8 virtual processors (AMD EPYC 7B12), 51 GB of memory, Python 3.13, g++ 13.3 | see the table below |

No graphics processor was used.

### 1. Set-up and verification

```bash
git clone https://github.com/ilkimaydar/Seyir && cd Seyir
pip install ".[dev]"
python verify_seyir_theory.py       # the statements behind the method in exact arithmetic
python verify_seyir_harness.py      # all methods against a loop over all objects, sources, unit tests, figures
```

### 2. The runs

`python run_seyir_benchmarks.py --list` names every run with its command, `--run NAME` starts one inside `study/`, the complete archive of the experiments. The tracks come from their public addresses with checksums.

| run | what | minutes |
|---|---|---|
| ships | eight test days of ships, five report gaps, all methods | follows |
| aircraft | four test days of aircraft | follows |
| time | times in memory, up to 32 days laid over one another (the machine must be alone) | 4.0 |

### 3. Figures from the stored results

```bash
python plot_seyir_figures.py        # results_seyir/figures/*.pdf and *.png
```

## Results in this repository

* `results_seyir/figures/`: two figures that explain the method on real ships near Gothenburg; `results_seyir/tables/`: the places behind them.
* **The results of our three runs follow.** What each run measures and what we expect of it was written down before it started (`study/plan/`, with checksums). Its result is added when it has been read, whatever it says.

## Structure

* `seyir/`: the package. `fleet.py` (reports, zones, answers), `boxes.py` and `engine/boxes.cpp` (one tree with seven kinds of entry, time buckets, scan; pages of 4 KB in memory), `data/` (the invented gulf), `selftest.py`.
* `study/`: programs, plan and tests of the experiments; start with `study/README.md` and `study/DATA_SOURCES.md` (addresses, checksums and licences of all public data).
* `project.json` with name, author, version and addresses; `sync_metadata.py` writes them into all other files.
* `verify_seyir_theory.py`, `verify_seyir_harness.py`, `run_seyir_benchmarks.py`, `plot_seyir_figures.py`, `figures/`.

## Where it does not help

* **Objects that report often or lie far apart.** Their boxes are small compared with the region of a page, and the core saves hardly anything. Enclosing rectangles are then the better choice.
* **Only the possible objects are asked for.** The enclosing rectangle alone answers that question.
* **The word certain is a promise about the errors that you state.** It holds as far as the reported errors, growth and acceleration cover the truth; how often they do on recorded tracks is one of the things that our runs measure.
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
