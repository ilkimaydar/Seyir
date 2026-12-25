"""python -m seyir.selftest: builds the index (once, half a minute), then compares every method with a plain loop over all objects."""
import sys

import numpy as np

from . import METHODS, Fleet, __version__, boxes, gulf


def reports(g, n, t):
    """objects that stand, stroll or drive, with errors that grow"""
    k = g.integers(0, 3, n)
    v, a = np.array([0.0, 2.0, 9.0])[k] * g.uniform(0.5, 1.5, n), g.uniform(0, 2 * np.pi, n)
    return np.stack([np.full(n, float(t)), g.uniform(0, 60000, n), g.uniform(0, 60000, n), v * np.cos(a), v * np.sin(a), g.uniform(5, 40, n), np.array([0.05, 0.2, 0.3])[k], np.array([0, 0.05, 0.3])[k], np.array([0, 60, 40])[k]], 1).astype(np.float32).astype(float)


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
                a, (sure, may) = f.ask(z, t + 15), boxes.truth(now, z, t + 15)
                same += np.array_equal(a.certain, np.flatnonzero(sure)) and np.array_equal(a.possible, np.flatnonzero(may))
                found += len(a.certain)
        check(f"{method}: {same} of 60 zones with both lists as in the loop, {found} certain answers", same == 60 and found > 0)
    f = Fleet(horizon=1800 / 16, zone=6500)
    f.update(*gulf(), now=7200)
    a = f.ask((15000, 43500, 27000, 55500), 7200)
    check(f"the gulf: {len(a.certain)} ships certainly in the zone, {len(a.possible)} possibly", (len(a.certain), len(a.possible)) == (21, 324))
    f.remove(a.certain)
    check("ships that are taken out are gone", len(f) == 1579 and len(f.ask((15000, 43500, 27000, 55500), 7200).certain) == 0)
    clock = Fleet(horizon=60, zone=200)                                  # clock times in seconds since 1970, which 32 bits hold only to 128 seconds
    clock.report([7], 1766640050, x=0, y=0, vx=10, vy=0, error=5)
    lists = [(len(a.certain), len(a.possible)) for a in (clock.ask((500, -100, 700, 100), 1766640050 + s) for s in (10, 60, 90))]
    check(f"clock times since 1970: a ship at 100, 600 and 900 m, a zone from 500 to 700 m: {lists}", lists == [(0, 0), (1, 1), (0, 0)])
    g, far = np.random.default_rng(11), Fleet(horizon=60, zone=500)      # numbers that need more than 32 bits: the lists may only be more careful than the exact ones
    exact = reports(g, 3000, 0) + np.array([1766640000.123456, 500000.1, 5400000.1, 0, 0, 0, 0, 0, 0])
    exact[:, 1:3] = (500000.1, 5400000.1) + g.uniform(0, 3000, (3000, 2))
    far.update(np.arange(3000), exact)
    wrong = sure_ = 0
    for _ in range(200):
        t, (x, y), w = 1766640000.123456 + g.uniform(0, 90), g.uniform(0, 2800, 2) + (500000.1, 5400000.1), g.uniform(50, 400)
        s, m = t - exact[:, 0], np.minimum(t - exact[:, 0], exact[:, 8])
        r = exact[:, 5] + exact[:, 6] * s + exact[:, 7] * m * (2 * s - m) / 2
        l, h = (exact[:, 1:3] + exact[:, 3:5] * s[:, None] + k * r[:, None] for k in (-1, 1))
        a, sure, may = far.ask((x, y, x + w, y + w), t), np.all((l >= (x, y)) & (h <= (x + w, y + w)), 1), np.all((l <= (x + w, y + w)) & (h >= (x, y)), 1)
        wrong += (~sure[a.certain]).sum() + may.sum() - may[a.possible].sum()
        sure_ += len(a.certain)
    check(f"places like 5,400,000.1 and clock times: {sure_} certain answers in 200 zones, {wrong} wrong or missing ones", wrong == 0 and sure_ > 100)
    for name, bad in (("a question about the past is refused", lambda: f.ask((0, 0, 1, 1), 0)), ("a report without a place is refused", lambda: f.report([1], 7300, np.nan, 0, error=1)),
                      ("a name in place of a number is refused", lambda: f.report(["ship7"], 7300, 0, 0, error=1)), ("a zone with three numbers is refused", lambda: f.pages((0, 0, 1), 7300))):
        try:
            bad()
            check(name, False)
        except ValueError as e:
            check(name, len(str(e)) > 20)
    print(f"seyir {__version__}: {sum(ok)} of {len(ok)} checks passed")
    return 0 if all(ok) else 1


if __name__ == "__main__":
    sys.exit(main())
