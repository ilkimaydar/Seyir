"""python -m seyir.selftest: builds the index (once, half a minute), then compares every method with a plain loop over all objects."""
import sys

import numpy as np

from . import METHODS, Fleet, __version__, boxes, gulf


def reports(g, n, t):
    """objects that stand, stroll or drive, with errors that grow"""
    k = g.integers(0, 3, n)
    v, a = np.array([0.0, 2.0, 9.0])[k] * g.uniform(0.5, 1.5, n), g.uniform(0, 2 * np.pi, n)
    return np.stack([np.full(n, float(t)), g.uniform(0, 60000, n), g.uniform(0, 60000, n), v * np.cos(a), v * np.sin(a), g.uniform(5, 40, n), np.array([0.05, 0.2, 0.3])[k], np.array([0, 0.05, 0.3])[k], np.array([0, 60, 40])[k]], 1)


def main():
    ok = []

    def check(name, good):
        ok.append(bool(good))
        print(f"{'PASS' if good else 'FAIL'}  {name}", flush=True)
    boxes.build()
    check("the index is built", True)
    n = 4000
    for method in METHODS:
        g = np.random.default_rng(7)
        f, now = Fleet(horizon=60, zone=5000, method=method), np.zeros((n, 9))
        now[:] = reports(g, n, 0)
        f.update(np.arange(n), now)
        same = found = 0
        for step in range(1, 7):
            t = 20.0 * step
            k = g.choice(n, 600, replace=False)
            now[k] = reports(g, 600, t)
            f.update(k, now[k])
            for _ in range(10):
                x, y, w = *g.uniform(0, 55000, 2), 10 ** g.uniform(3, 4.3)
                z = (x, y, x + w, y + w)
                a, (sure, may) = f.ask(z, t + 15), boxes.truth(now.astype(np.float32), z, t + 15)
                same += np.array_equal(a.certain, np.flatnonzero(sure)) and np.array_equal(a.possible, np.flatnonzero(may))
                found += len(a.certain)
        check(f"{method}: {same} of 60 zones with both lists as in the loop, {found} certain answers", same == 60 and found > 0)
    f = Fleet(horizon=1800 / 16, zone=6500)
    f.update(*gulf(), now=7200)
    a = f.ask((15000, 43500, 27000, 55500), 7200)
    check(f"the gulf: {len(a.certain)} ships certainly in the zone, {len(a.possible)} possibly", (len(a.certain), len(a.possible)) == (21, 324))
    f.remove(a.certain)
    check("ships that are taken out are gone", len(f) == 1579 and len(f.ask((15000, 43500, 27000, 55500), 7200).certain) == 0)
    for name, bad in (("a question about the past is refused", lambda: f.ask((0, 0, 1, 1), 0)), ("a report without a place is refused", lambda: f.report([1], 7300, np.nan, 0, error=1))):
        try:
            bad()
            check(name, False)
        except ValueError:
            check(name, True)
    print(f"seyir {__version__}: {sum(ok)} of {len(ok)} checks passed")
    return 0 if all(ok) else 1


if __name__ == "__main__":
    sys.exit(main())
