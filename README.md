# Seyir

**Answers which ships or planes are certainly in a zone and which ones may be there, while their last reports grow old.**

Maintained by Ilkim Aydar, University of the District of Columbia. A manuscript that describes the method is in preparation.

<!-- project: badges -->
[![Website](https://img.shields.io/badge/Website-open-1f4b7a)](https://ilkimaydar.github.io/Seyir/)
[![Code: MIT](https://img.shields.io/badge/Code-MIT-blue.svg)](LICENSE)
[![verification](https://github.com/ilkimaydar/Seyir/actions/workflows/ci.yml/badge.svg)](https://github.com/ilkimaydar/Seyir/actions/workflows/ci.yml)
[![Quickstart in Colab](https://img.shields.io/badge/Colab-Quickstart-F9AB00)](https://colab.research.google.com/github/ilkimaydar/Seyir/blob/main/Seyir_Quickstart.ipynb)
[![Benchmarks in Colab](https://img.shields.io/badge/Colab-Benchmarks-F9AB00)](https://colab.research.google.com/github/ilkimaydar/Seyir/blob/main/Seyir_Benchmarks.ipynb)
[![Demo](https://img.shields.io/badge/Hugging_Face-Demo-FFD21E)](https://huggingface.co/spaces/ilkimaydar/Seyir-demo)
<!-- end -->

**Seyir** (Turkish for "voyage") keeps objects that report their place from time to time, such as ships or aircraft. Between two reports nobody knows exactly where they are, and the region where they can be grows. Ask who is in a zone and you therefore get two lists: whoever is there for certain, and whoever may be there.

<p align="center"><img src="results_seyir/figures/idea.png" width="820" alt="Left: the region where one ship can be grows from minute to minute. Middle: boxes that lie wholly in a zone are certain, boxes that touch it are possible. Right: one page of the index with its outer box and the core, the part that all its boxes share."></p>

1. **Two lists for one zone** (`Fleet.ask`). A report carries the error of the place, the error of the speed and the largest acceleration. The list of certain objects holds as long as each object stays within the errors that its report states.
2. **A bound from the inside** (the core). Trees for moving objects remember a group by the rectangle around it. That says which objects may be in a zone, but not that any of them is certainly there. The core is a second, smaller box that moves and grows with the group. It stays valid until the next update if the growth of the regions never slows down. Pages that the core rules out stay closed.

**Older work.** The outer rectangle over boxes that widen since the last report was published as TPRU-tree (B. Lin, H. Mokhtar, R. Pelaez-Aguilera and J. Su, 2003, [doi 10.1109/VETECF.2003.1286090](https://doi.org/10.1109/VETECF.2003.1286090)). The nearest index that we know is the TPU-tree (X.-F. Ding and others, 2008, [doi 10.3724/SP.J.1001.2008.02696](https://doi.org/10.3724/SP.J.1001.2008.02696)): it keeps a second rectangle, drawn round inner parts of the regions, and can be asked for any level of probability, which Seyir cannot. For the certain list, the core of the same group of boxes closes every page that this second rectangle would close; we did not run the TPU-tree.

## Installation and quick start

```bash
# Python 3.10 or newer, numpy, and g++ on Linux
pip install git+https://github.com/ilkimaydar/Seyir
# builds the index at the first use (about ten seconds), then seconds
python -m seyir.selftest
```

```python
from seyir import Fleet, gulf

# 1,600 invented ships, the last report of each, one every 30 minutes
ids, reports = gulf()
# a sixteenth of the time between two reports, usual side of a zone: they steer the speed,
# never the answer
fleet = Fleet(horizon=1800 / 16, zone=6500)
fleet.update(ids, reports, now=7200)

# x1, y1, x2, y2 in metres
zone = (15000, 43500, 27000, 55500)
for minutes in (0, 2, 5):
    a = fleet.ask(zone, 7200 + 60 * minutes)
    print(f"{minutes} minutes later: {len(a.certain)} ships are certainly in the zone, "
          f"{len(a.possible)} may be")

# a new report of ship 7
fleet.report([7], 7260, x=20000, y=50000, vx=4.0, vy=1.5,
             error=20, acceleration=0.25, until=16)
print("ship 7 is certainly there:", 7 in fleet.ask(zone, 7260).certain)
```

prints

```text
0 minutes later: 21 ships are certainly in the zone, 324 may be
2 minutes later: 15 ships are certainly in the zone, 349 may be
5 minutes later: 6 ships are certainly in the zone, 375 may be
ship 7 is certainly there: True
```

The older the reports, the fewer ships are certain. Places are plane coordinates in one unit, so project longitude and latitude first (for example with pyproj to UTM), and give speeds in metres per second. Times are seconds; clock times since 1970 are fine. What the 32-bit numbers of the index cannot hold makes a box larger, never smaller.

### In place of another index: the same zones for every method

All methods that we compare with are part of the package and give the same lists. They differ in the pages of 4,096 bytes that they open:

```python
import numpy as np
from seyir import METHODS, Fleet, gulf

ids, reports = gulf()
g = np.random.default_rng(1)
corner = reports[g.integers(0, len(ids), 200), 1:3] - g.uniform(0, 12000, (200, 2))
zones = np.hstack([corner, corner + 12000])
for method in ("core, weighted", "corner points, best path", "rectangle",
               "shortest side", "time buckets", "scan"):
    fleet = Fleet(horizon=1800 / 16, zone=6500, method=method)
    fleet.update(ids, reports, now=7200)
    p = fleet.pages(zones, 7200)
    print(f"{method:24s} {p['certain'].mean():5.1f} pages for the certain list, "
          f"{p['possible'].mean():5.1f} for the possible one")
```

prints

```text
core, weighted             3.9 pages for the certain list,   8.2 for the possible one
corner points, best path   3.3 pages for the certain list,   8.2 for the possible one
rectangle                  8.6 pages for the certain list,   8.6 for the possible one
shortest side              7.7 pages for the certain list,   8.6 for the possible one
time buckets              22.0 pages for the certain list,  24.0 for the possible one
scan                      16.0 pages for the certain list,  16.0 for the possible one
```

"Core, weighted" is our tree. "Corner points, best path" is a TPR-tree over the corners of the same boxes; it stores the same core, and on this small invented fleet it opens fewer pages than ours. On real ships the two are level, on aircraft it is better (see below). The core pays against trees that store the enclosing rectangle alone.

## What we measured

Ships in United States waters outside Alaska, three hours on each of eight days of 2024, thinned to one report every 1 to 60 minutes, and aircraft, two hours on each of four days, thinned to one report every 5 or 15 minutes (the table shows the longer gaps). Aircraft never ran with more than 15 minutes between two reports, so nothing here says what happens then. The places in between are the truth. All methods run in one program, and each is tuned on another day. Pages of 4,096 bytes that a zone opens for its certain objects:

| tree | ships, 15 min | ships, 30 min | ships, 60 min | aircraft, 15 min |
|---|---|---|---|---|
| enclosing rectangle (as in the TPR-tree and the TPRU-tree) | 5.7 | 7.5 | 10.5 | 21.8 |
| shortest side (the rule of the U-tree) | 5.1 | 5.5 | 5.9 | 8.2 |
| time buckets (in the style of the Bx-tree) | 6.2 | 6.3 | 6.0 | 9.1 |
| **core, weighted (ours)** | 3.6 | 3.8 | 3.6 | 4.1 |
| core in a TPR-tree over corner points | 3.9 | 3.8 | 3.5 | 3.4 (ours 4.2 on the same draw) |

* **Against the best tree without cores,** each tuned like ours, our tree opens 71 percent of the pages for ships at 15 minutes (95 percent interval 69 to 74), 61 at 60 minutes (59 to 64) and 50 for aircraft at 15 minutes (47 to 53). For aircraft the tree over corner points, which also stores the core, does better than ours (last row of the table).
* **Two ways of grouping reach the gain of the core.** Bounds of this kind are long known for rectangles at rest (QSF-trees, PostgreSQL, Apache Lucene); what we add is to carry them over to boxes that move and grow. For growth at a steady rate, a TPR-tree over corner points already gives them. With cores and the usual insertion a tree opens 0.94, 0.96 and 1.17 times the pages of the best tree without cores for ships at 15, 30 and 60 minutes. Our insertion weighs both lists, and it also makes the possible list a little cheaper for ships. The tree over corner points gains about the same for the certain ships and more for aircraft.
* **The list of possible objects** took 0.95 to 1.11 times the pages of the enclosing rectangle in the runs of this table. In the [later aircraft runs](#later-aircraft-runs) it took up to about a quarter more pages than with rectangles.
* **Right or wrong.** At most 0.015 percent of the certain answers were wrong, and at most 0.009 percent of the objects in a zone were missing from the longer list.

Before the runs we had written down seven expectations with their limits ([plan](study/plan/PLAN.md)). Two limits were missed, both by a little. For aircraft the list of possible objects costs 1.11 times the pages of the enclosing rectangle, and we had allowed 1.10. A server that simply extrapolates the last report errs for 4.6 percent of the ships inside the zone (zones of 5 kilometres, a report every 30 minutes), and we had expected at least 5. [`expected.csv`](results_seyir/tables/expected.csv) has rows of its own for each fleet, so the miss for aircraft stands there twice.

All tables with intervals: [`results_seyir/tables/tables.md`](results_seyir/tables/tables.md).

## Where it does not help

* **Objects that report often or lie far apart.** Their boxes are small compared with the region of a page, and the core saves hardly anything: 3 percent of the pages for ships with one report every five minutes, and with one per minute nothing that we could show. The possible list costs up to 7 percent more pages there. Enclosing rectangles are then the simpler choice.
* **Only the possible objects are asked for.** The enclosing rectangle alone answers that question.
* **Both lists at once.** A search for the possible objects finds the certain ones as well, so the core saves pages only if the certain list is asked for alone (`Fleet.certain`).
* **Aircraft.** Take `method="corner points, best path"`: with one report every 15 minutes our tree opens 22 percent more pages for the certain list and 16 percent more for the possible one. With the report times drawn anew five times ([later aircraft runs](#later-aircraft-runs)) it was 22 to 27 and 14 to 17 percent.
* **Many updates, few questions.** An update takes 25.1 microseconds in place of 13.5 with the usual insertion into rectangles (112,418 ships in memory). It takes 2.7 searches for certain ships per update to make up for that.
* **The word certain is a promise about the errors that you state.** It holds as far as the reported errors, growth and acceleration cover the truth. The bounds of the core also need growth that never slows down, as under a limit on acceleration; for boxes that grow like the square root of time they could lose certain objects. With settings from other days, our boxes held between 99.84 and 99.95 percent of the true places.
* **A large buffer in memory.** With 500 pages held in memory, our tree missed 3 percent fewer pages than the better of the two trees without cores on the four days of aircraft put together, and 14 percent more on the one day run alone, where the whole tree fits in the buffer ([later aircraft runs](#later-aircraft-runs)).
* **The certain list is proof, not a count.** With a report every 30 minutes it names 11 percent of the ships inside zones of 5 kilometres; for aircraft with a report every 15 minutes and zones of 100 kilometres it is 10 percent.
* The index lives in memory. It counts pages of 4 KB as a disk would read them, but it does not write them to a disk; the buffer above is simulated.

## Later aircraft runs

These runs came after the ones above. They use aircraft with a report every 15 minutes on the same four test days, with the growth curves and tuned settings of the earlier runs. Their plans were written before they ran ([`study/upg1/PLAN_U1.md`](study/upg1/PLAN_U1.md), [`study/upg2/PLAN_U2.md`](study/upg2/PLAN_U2.md); cleaned copies). The aircraft column of the table above comes from one draw of the random report times, so its numbers differ a little from the five draws below. The ships were not run again.

**Five draws of the report times** (`study/upg1/run_u1.py draws`), mean pages that a zone opens, over zones of 20, 50, 100 and 200 kilometres. For a family of trees with two ways of inserting, each column shows the better one:

| tree | certain | possible |
|---|---|---|
| enclosing rectangle | 22.2 | 22.2 |
| shortest side | 8.4 | 22.3 |
| time buckets | 9.2 | 85.8 |
| core in a TPR-tree over corner points | 3.4 | 21.3 |
| core, plain | 8.8 | 23.6 |
| **core, weighted (ours)** | 4.2 | 24.6 |

In every draw our tree read 49 to 53 percent of the certain pages of the best tree without cores, and 22 to 27 percent more than the tree over corner points. For possible objects it read 10 to 12 percent more than the enclosing rectangle and 14 to 17 percent more than the tree over corner points.

**Larger sets and a buffer** (`study/upg1/run_u1.py scale`, `study/upg2/run_u2.py`). The four days are laid over one another, and copies of that stream are moved east or west by up to 500 kilometres, so the two largest sets are partly synthetic. In `upg1` a copy keeps the report times of its original; in `upg2` every copy draws its own. Certain list, our tree as a share of the better of rectangle and shortest side (the only trees without cores in this run), in percent:

| aircraft on average | no buffer | 500 pages of buffer |
|---|---|---|
| 8,830 (one day) | 40 | 114 |
| 47,200 (four days) | 41 | 97 |
| 235,998 (5 copies) | 31, own times 34 | 43, own times 48 |
| 1,038,114 (22 copies) | 13, own times 16 | 12, own times 15 |

* The share falls only on the sets that are mostly shifted copies. From one day to four recorded days it does not.
* With 50 pages of buffer, emptied before each 100 questions, our tree missed fewer pages than both trees without cores at every size. The tree over corner points missed fewer than ours at every size with either buffer.
* The possible list cost our tree 5 to 19 percent more pages than the enclosing rectangle, and up to 23 percent with own report times.

**Variants** (`run_u1.py variants`, one draw). Weights from 0.05 to 0.8 in our insertion gave 5.6 to 3.5 pages for the certain list (the stored weight 0.2 gave 4.2). The weight 0.8 comes close to the tree over corner points (3.4) for 3 percent more pages on the possible list. The stored setting was not changed. We had guessed that the zone size assumed by our insertion explains the gap to the corner points: a size five times larger removed only a small part of it, so the guess is not supported.

**The formula for the expected number of pages** (`run_u1.py formula` and `formula_se`). For zones spread evenly it was within 2 percent of the counted pages in 95 percent of 1,440 comparisons. Our rule asked for all of them, so it was missed. The largest difference was 3.4 percent, and a count added after that result was seen finds each within 2.8 standard errors of the sample of zones. In zones drawn round objects our tree read 0.15 times the pages of the rectangle below the root for the certain list, where the formula for evenly spread zones gives 0.35.

**Check or repeat.** From the top of the repository:

```bash
cd study
# the numbers above again from the stored rows (seconds; the second program runs if pandas is installed)
python3 later_check.py

# a second run, in a copy so that the stored outputs stay
pip install numpy pyarrow pandas            # and g++; orjson reads the files faster
cp -r . /tmp/later && rm -r /tmp/later/upg1/out /tmp/later/upg2/out
export CP4_SCRATCH=$HOME/cp4 && mkdir -p "$CP4_SCRATCH/dl"
# the six archive files of the four test days from adsb.lol, 8.3 GB
awk -F, '$1=="aircraft" && $2!="2024-07-20" {print $4}' data_files.csv | (cd "$CP4_SCRATCH/dl" && xargs -n1 curl -LO)
(cd "$CP4_SCRATCH/dl" && sha256sum -c) < upg1/SHA256SUMS
STUDY=$PWD && cd /tmp/later/upg1
python3 run_u1.py tracks                    # reads the archives
python3 run_u1.py control original          # one day with the engine of the earlier runs
python3 run_u1.py control                   # the same with counting functions, then scale, formula, draws, variants
python3 run_u1.py formula_se
python3 summary_u1.py                       # the readings that the plan fixed
cd ../upg2 && python3 run_u2.py "$CP4_SCRATCH"
cd "$STUDY"
python3 later_check.py --rerun /tmp/later   # every output row against the stored ones
```

The runs need the six archive files from their public addresses (about 8.3 GB) and under 2.5 GB of memory. The second run that we made from a copy of this folder took 26 minutes on two shared processors and gave every stored output row again. No times from them are stated here: they ran on a shared machine.

## Notebooks for Google Colab

[`Seyir_Quickstart.ipynb`](Seyir_Quickstart.ipynb) shows how both lists change while the reports grow old. [`Seyir_Benchmarks.ipynb`](Seyir_Benchmarks.ipynb) repeats our measurements: it runs the tests, checks the statements in exact arithmetic, computes the printed numbers again from the rows of the runs and repeats one test day of ships from the public file, one line each, PASS or FAIL. The notebooks do not repeat the later aircraft runs. A processor is enough, and no sign-in to any service is needed.

## Repeating the experiments

### Hardware

| part | machine | time |
|---|---|---|
| package, verification, tables, figures | any Linux computer with g++ | minutes |
| the runs of `results_seyir/runs.md` | Google Colab, high-memory runtime without a graphics processor: 8 virtual processors (AMD EPYC 7B12), 51 GB of memory, Python 3.13, g++ 13.3 | 71 minutes together |
| the [later aircraft runs](#later-aircraft-runs) | a Linux computer with 2 processors and 7 GB of memory | 26 minutes after the download |

No graphics processor was used.

### 1. Set-up and verification

```bash
git clone https://github.com/ilkimaydar/Seyir && cd Seyir
pip install ".[dev]"
# the statements behind the method in exact arithmetic
python verify_seyir_theory.py
# all methods against a loop over all objects, sources, unit tests, our numbers again from
# the raw rows, tables, figures
python verify_seyir_harness.py
```

### 2. The runs

[`results_seyir/runs.md`](results_seyir/runs.md) is the table of the 9 runs with their commands and minutes, 71 minutes together. The [later aircraft runs](#later-aircraft-runs) are started by hand and are not in that table. `python run_seyir_benchmarks.py --run NAME` starts one inside [`study/`](study), the complete archive of the experiments. The tracks come from their public addresses with checksums.

### 3. Tables and figures from the stored results

```bash
python export_seyir_tables.py       # results_seyir/tables/tables.md
python plot_seyir_figures.py        # results_seyir/figures/*.pdf and *.png
```

## Results in this repository

* [`results_seyir/tables/`](results_seyir/tables): pages, ratios, the tree over corner points beside ours, times, errors against the true places, and what we had expected before the runs, as CSV and in `tables.md`.
* [`results_seyir/figures/`](results_seyir/figures): two figures that explain the method on real ships near Gothenburg, and two with the measurements.
* [`study/results/runs/`](study/results/runs): the raw rows of every run (not only means), one row per day, quarter of an hour, zone size and method, with checksums of the public files, tuned settings and versions; [`study/results/numbers.json`](study/results/numbers.json) names the file behind each number.
* [`study/upg1/out/`](study/upg1/out) and [`study/upg2/out/`](study/upg2/out): the rows of the later aircraft runs; [`study/results/numbers_later.json`](study/results/numbers_later.json) names the file behind each of their numbers.

## Structure

* [`seyir/`](seyir): the package. `fleet.py` (reports, zones, answers), `boxes.py` and `engine/boxes.cpp` (one tree with seven kinds of entry, the TPR-tree over corner points, time buckets, scan; pages of 4 KB in memory), `data/` (the invented gulf), `selftest.py`.
* [`study/`](study): programs, plan, tests and results of the experiments; start with [`study/README.md`](study/README.md) and [`study/DATA_SOURCES.md`](study/DATA_SOURCES.md) (addresses, checksums and licences of all public data).
* [`project.json`](project.json) with name, author, version and addresses; [`sync_metadata.py`](sync_metadata.py) writes them into all other files.
* [`verify_seyir_theory.py`](verify_seyir_theory.py), [`verify_seyir_harness.py`](verify_seyir_harness.py), [`run_seyir_benchmarks.py`](run_seyir_benchmarks.py), [`export_seyir_tables.py`](export_seyir_tables.py), [`plot_seyir_figures.py`](plot_seyir_figures.py), [`figures/`](figures), [`tests/`](tests) (both lists against a plain loop over all objects, on fleets and zones that hypothesis draws, `python -m pytest tests`).

## Questions and faults

Open an issue at https://github.com/ilkimaydar/Seyir/issues with the command, its whole output and the versions of Python, numpy and g++, or write to ilkim.aydar@udc.edu.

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

Programs: [MIT](LICENSE). Texts, plans, figures and results: [CC BY 4.0](LICENSE-TEXTS.md). The counts from aircraft contain information from adsb.lol, made available under the Open Database License 1.0; [`THIRD_PARTY.md`](THIRD_PARTY.md) names all data of others.

## How it was made

Claude (Anthropic), a generative artificial intelligence system, wrote and ran the programs under the direction of the authors, who take full responsibility for the content.
