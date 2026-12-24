"""Property tests with hypothesis: whatever the stream looks like, every kind of index gives the answers of brute force, its bounds hold until the next
update, and an index with outer boxes alone reads the same pages for both kinds of answers. Run: python3 -B -m pytest -q -p no:cacheprovider tests"""
import os, sys
import numpy as np
from hypothesis import given, settings, strategies as st
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "engine"))
import boxes as B

brute_force = B.truth                                       # independent program: every box against the zone in numpy, no index
KINDS = ["outer", "side", "radius", "core", "core1", "inner", "inner1", "corner", "scan", "buckets"]


def draw(rng, n, now, spread, speed, acc, sat, grid):
    """n reports sent within the last minute; grid > 0 puts places and radii on a lattice, so that sides of boxes and zones coincide."""
    r = np.zeros((n, 9), np.float32); r[:, 0] = np.floor((now - rng.uniform(0, 60, n)) * 64) / 64; r[:, 1:3] = rng.uniform(-spread, spread, (n, 2)); r[:, 3:5] = rng.uniform(-speed, speed, (n, 2)); r[:, 5] = rng.uniform(0, 50, n); r[:, 7] = acc * rng.random(n); r[:, 8] = sat
    if grid: r[:, 1:3] = np.round(r[:, 1:3] / grid) * grid; r[:, 3:5] = np.round(r[:, 3:5]); r[:, 5] = grid
    return r


@settings(max_examples=60, deadline=None, derandomize=True)
@given(seed=st.integers(0, 2 ** 32 - 1), n=st.integers(1, 450), spread=st.sampled_from([10.0, 1e3, 1e5]), speed=st.sampled_from([0.0, 3.0, 250.0]), acc=st.sampled_from([0.0, 0.3, 5.0]), sat=st.sampled_from([0.0, 20.0, 600.0]),
       grid=st.sampled_from([0.0, 1.0, 64.0]), group=st.sampled_from([0.0, 0.2, 0.8]), path=st.integers(0, 1), ahead=st.sampled_from([0.0, 1.0, 900.0]))
def test_every_index_equals_brute_force(seed, n, spread, speed, acc, sat, grid, group, path, ahead):
    rng = np.random.default_rng(seed); cur = draw(rng, n, 60.0, spread, speed, acc, sat, grid); alive = np.ones(n, bool)
    I = {k: B.Index(k, H=30.0, Q=max(spread / 4, 1.0), path=path, group=group, cell=max(spread / 5, 1.0)) for k in KINDS}
    for ix in I.values(): ix.update(np.arange(n), cur, 60.0)
    for now in (90.0, 120.0):
        k = np.flatnonzero(rng.random(n) < 0.4); new = draw(rng, len(k), now, spread, speed, acc, sat, grid); g = np.flatnonzero(rng.random(n) < 0.1); cur[k] = new; alive[k] = True; alive[g] = False
        for ix in I.values():
            if len(k): ix.update(k, new, now)
            if len(g): ix.remove(g, now)
        t = now + ahead; live = np.flatnonzero(alive); l, h = B.boxes_at(cur, t)
        for q in range(6):
            i, j = rng.integers(0, n, 2); a = np.minimum(l[i], l[j]) if q % 2 else rng.uniform(-spread, spread, 2); b = np.maximum(h[i], h[j]) if q % 2 else a + rng.uniform(0, spread, 2); z = (*a, *b); c, p = brute_force(cur[live], z, t)
            for name, ix in I.items():
                assert np.array_equal(ix.ids("certain", z, t), live[c]), name
                assert np.array_equal(ix.ids("possible", z, t), live[p]), name
        for name in KINDS[:8]: assert I[name].check(t) == 0, name
        Z = np.array([(*(x := rng.uniform(-spread, spread, 2)), *(x + rng.uniform(0, spread, 2))) for _ in range(20)]); a, b = (I["outer"].query(q, Z, t)[0] for q in ("certain", "possible")); assert np.array_equal(a[:, 1], b[:, 1])
        c, d = (I["core"].query(q, Z, t)[0] for q in ("certain", "possible")); assert np.all(c[:, 1] <= d[:, 1])
