"""python -m pytest tests: both lists against a plain loop over all objects, for fleets, later reports and zones that hypothesis draws, and the pages of every method against stored numbers."""
import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from seyir import METHODS, Fleet, gulf
from seyir.boxes import truth


def reports(g, n, t):
    """rows t, x, y, vx, vy, error, growth, acceleration, until, in small fractions that 32 bits hold exactly: rounding decides nothing here"""
    r = lambda a, b, part: g.integers(a * part, b * part + 1, n) / part
    return np.stack([np.full(n, float(t)), r(0, 4096, 1), r(0, 4096, 1), r(-12, 12, 8), r(-12, 12, 8), r(0, 40, 4), r(0, 1, 16), r(0, 1, 16), r(0, 60, 1)], 1)


def plain_loop(rows, zone, t):
    """the definition: the box of an object lies in the zone, or touches it"""
    x1, y1, x2, y2 = zone
    certain, possible = [], []
    for i, (t0, x, y, vx, vy, error, growth, acceleration, until) in rows.items():
        s = t - t0
        m = min(s, until)
        r = error + growth * s + acceleration * m * (2 * s - m) / 2
        x_, y_ = x + vx * s, y + vy * s
        if x1 <= x_ - r and x_ + r <= x2 and y1 <= y_ - r and y_ + r <= y2:
            certain.append(i)
        if x_ - r <= x2 and x_ + r >= x1 and y_ - r <= y2 and y_ + r >= y1:
            possible.append(i)
    return certain, possible


stories = dict(seed=st.integers(0, 2**32 - 1), n=st.integers(1, 300), steps=st.integers(0, 4), ahead=st.integers(0, 40))


@pytest.mark.parametrize("method", METHODS)
@settings(max_examples=25, deadline=None)
@given(**stories)
def test_both_lists_equal_the_loop(method, seed, n, steps, ahead):
    g = np.random.default_rng(seed)
    fleet, last = Fleet(horizon=30, zone=500, method=method), {}

    def write(ids, t):
        rows = reports(g, len(ids), t)
        fleet.update(ids, rows, now=t)
        last.update(zip(ids.tolist(), rows.tolist()))

    write(np.arange(n), 0)
    now = 0
    for _ in range(steps):                                                # some objects report again, some leave
        now += int(g.integers(1, 30))
        write(g.choice(n, int(g.integers(1, n + 1)), replace=False), now)
        gone = g.choice(sorted(last), min(len(last) - 1, 3), replace=False)
        fleet.remove(gone, now)
        for i in gone.tolist():
            del last[i]
    assert len(fleet) == len(last)
    for _ in range(8):
        x, y, side = (int(v) for v in (*g.integers(-100, 4096, 2), g.integers(0, 2000)))
        zone, t = (x, y, x + side, y + side), now + ahead
        a, (certain, possible) = fleet.ask(zone, t), plain_loop(last, zone, t)
        assert a.certain.tolist() == fleet.certain(zone, t).tolist() == sorted(certain)
        assert a.possible.tolist() == sorted(possible)
    ids = np.array(sorted(last))                                          # the loop in numpy that the larger checks of this repository use, on zones that touch a box
    rows = np.array([last[i] for i in ids.tolist()])
    for x, y, r in rows[:5, [1, 2, 5]]:
        zone = (x - r, y - r, x + r, y + r)
        assert [ids[m].tolist() for m in truth(rows, zone, now)] == [sorted(v) for v in plain_loop(last, zone, now)]


@settings(max_examples=60, deadline=None)
@given(seed=st.integers(0, 2**32 - 1), start=st.sampled_from([0.0, 1766640000.123456, -9e8 - 0.3]), far=st.sampled_from([0.0, 500000.1, 5400000.1]))
def test_rounding_never_makes_an_answer_certain(seed, start, far):
    """clock times since 1970 and far places need more digits than the index keeps: a list may then be more careful than the exact one, never less"""
    g = np.random.default_rng(seed)
    rows = np.column_stack([start + g.uniform(0, 5, 200), far + g.uniform(0, 2000, (200, 2)), g.uniform(-9, 9, (200, 2)), g.uniform(0, 30, 200), g.uniform(0, 1, 200), g.uniform(0, 0.3, 200), g.uniform(0, 60, 200)])
    fleet = Fleet(horizon=30, zone=400)
    fleet.update(np.arange(200), rows)
    for _ in range(10):
        x, y = far + g.uniform(0, 1800, 2)
        zone, t = (x, y, x + 300, y + 300), start + 5 + g.uniform(0, 60)
        a, (certain, possible) = fleet.ask(zone, t), plain_loop(dict(enumerate(rows.tolist())), zone, t)
        assert set(a.certain.tolist()) <= set(certain)
        assert set(a.possible.tolist()) >= set(possible)


PAGES = {"core, weighted": [977, 2189, 926, 3249], "core": [1152, 2237, 1124, 3327], "rectangle": [2237, 2237, 3327, 3327], "rectangle, best path": [2514, 2514, 3564, 3564], "shortest side": [2007, 2237, 2336, 3327],
         "shortest side, weighted": [1930, 2342, 2202, 3450], "corner points": [919, 2358, 920, 4006], "corner points, best path": [899, 2251, 884, 3722], "core and side, weighted": [975, 2189, 873, 3249],
         "core above leaves only": [977, 2189, 926, 3249], "centres and radii": [2084, 3640, 1756, 4261], "time buckets": [3612, 7200, 3004, 7200], "scan": [4800] * 4}


@pytest.mark.parametrize("method", METHODS)
def test_the_example_gives_the_stored_pages(method):
    """1,600 invented ships and 300 zones, at the last report and five minutes later: pages for the certain and for the possible ones"""
    ids, rows = gulf()
    g = np.random.default_rng(3)
    side = g.choice([1000, 5000, 20000], 300)[:, None]
    corner = rows[g.integers(0, 1600, 300), 1:3] - side / 2 + g.uniform(-500, 500, (300, 2))
    zones = np.hstack([corner, corner + side])
    fleet = Fleet(horizon=112, zone=5000, method=method)
    fleet.update(ids, rows, now=7200)
    read = [int(fleet.pages(zones, t)[k].sum()) for t in (7200, 7500) for k in ("certain", "possible")]
    assert read == pytest.approx(PAGES[method], rel=0.01)
    assert tuple(int(v[0]) for v in fleet.pages(zones[:1], 7200).values()) == fleet.ask(zones[0], 7200).pages
    for bad in (zones[:, :3], zones[:, [2, 3, 0, 1]], np.vstack([zones, zones[:1, [2, 1, 0, 3]]])):
        with pytest.raises(ValueError):
            fleet.pages(bad, 7200)


@pytest.mark.parametrize("ask", [lambda f: f.ask((0, 0, 1, 1), 5), lambda f: f.ask((1, 0, 0, 1), 20), lambda f: f.report([1], 9, 0, 0, error=1), lambda f: f.report([1], 11, 0, 0, error=-1), lambda f: f.report(["a"], 11, 0, 0, error=1),
                                 lambda f: f.report([1, 1], 11, 0, 0, error=1), lambda f: f.report([3, 4], [11, 12], 0, 0, error=1, now=11.5), lambda f: Fleet(method="best"), lambda f: Fleet(zone=0)])
def test_a_question_that_cannot_be_answered_is_refused(ask):
    fleet = Fleet()
    fleet.report([1, 2], 10, [0, 5], [0, 5], error=1)
    with pytest.raises(ValueError):
        ask(fleet)


def test_the_self_test_passes():
    from seyir import selftest
    assert selftest.main() == 0
