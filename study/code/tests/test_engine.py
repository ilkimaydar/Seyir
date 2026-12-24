"""Tests of the index engine against brute force. Run: python3 -B -m pytest -q -p no:cacheprovider tests"""
import os, sys
import numpy as np, pytest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "engine"))
import boxes as B

TREES = ["outer", "side", "radius", "core", "core1", "inner", "inner1", "corner"]


def reports(rng, n, t, dom=60000.0, origin=0.0):
    cls = rng.integers(0, 3, n); sp = np.array([0.0, 2.0, 9.0])[cls] * rng.uniform(0.5, 1.5, n); a = rng.uniform(0, 2 * np.pi, n)
    r = np.empty((n, 9), np.float32)
    r[:, 0] = np.floor(t * 64) / 64; r[:, 1:3] = origin + rng.uniform(0, dom, (n, 2)); r[:, 3] = sp * np.cos(a); r[:, 4] = sp * np.sin(a)
    r[:, 5] = rng.uniform(5, 40, n); r[:, 6] = np.array([0.05, 0.2, 0.3])[cls]; r[:, 7] = np.array([0.0, 0.05, 0.3])[cls]; r[:, 8] = np.array([0.0, 60.0, 40.0])[cls]
    return r


def zones(rng, n, dom=60000.0, origin=0.0):
    s = 10 ** rng.uniform(2.0, 4.3, (n, 1)); p = origin + rng.uniform(-1000, dom, (n, 2)); return np.hstack([p, p + s])


@pytest.mark.parametrize("kind", TREES + ["scan", "buckets"])
@pytest.mark.parametrize("seed,origin", [(1, 0.0), (2, -1.3e7)])
def test_answers_equal_brute_force(kind, seed, origin):
    rng = np.random.default_rng(seed); N = 6000; cur = np.zeros((N, 9), np.float32); alive = np.zeros(N, bool)
    ix = B.Index(kind, path=seed % 2, reinsert=1)
    ids = np.arange(N); cur[ids] = reports(rng, N, 0.0, origin=origin); cur[:, 0] = -np.floor(rng.uniform(0, 300, N) * 64) / 64; alive[:] = True; ix.update(ids, cur, 0.0)
    for step in range(1, 13):
        now = 10.0 * step; k = rng.choice(N, 500, replace=False); r = reports(rng, 500, now - 0.5, origin=origin); cur[k] = r; alive[k] = True; ix.update(k, r, now)
        g = rng.choice(N, 40, replace=False); alive[g] = False; ix.remove(g, now)
        assert ix.check(now) == 0 and ix.check(now + 200.0) == 0
        assert ix.stats()["objects"] == alive.sum()
        t = now + float(rng.choice([0.0, 30.0, 300.0])); Z = zones(rng, 40, origin=origin); live = np.flatnonzero(alive)
        T = [B.truth(cur[live], z, t) for z in Z]
        for q, z in enumerate(Z[:12]):
            assert np.array_equal(ix.ids("certain", z, t), live[T[q][0]]); assert np.array_equal(ix.ids("possible", z, t), live[T[q][1]])
        for w, kd in enumerate(("certain", "possible")):
            c, _ = ix.query(kd, Z, t); assert np.array_equal(c[:, 0], [x[w].sum() for x in T])


def test_zone_sides_exactly_on_corners():
    """Zones whose sides are the corners of stored boxes: the hardest case for rounding."""
    rng = np.random.default_rng(5); N = 3000; cur = reports(rng, N, 0.0, origin=-1.2e7); cur[:, 0] = -np.floor(rng.uniform(0, 200, N) * 64) / 64
    T = {k: B.Index(k) for k in TREES}
    for ix in T.values(): ix.update(np.arange(N), cur, 0.0)
    for t in (0.0, 17.0, 400.0):
        l, h = B.boxes_at(cur, t)
        for i in rng.choice(N, 60, replace=False):
            j = rng.integers(N)
            for z in ((*l[i], *h[i]), (*h[i], *(h[i] + 500)), (*(l[i] - 500), *l[i]), (*np.minimum(l[i], l[j]), *np.maximum(h[i], h[j]))):
                c, p = B.truth(cur, z, t); assert c[i] or p[i]
                for ix in T.values(): assert np.array_equal(ix.ids("certain", z, t), np.flatnonzero(c)); assert np.array_equal(ix.ids("possible", z, t), np.flatnonzero(p))


def test_same_pages_for_both_lists_with_outer_boxes_only():
    rng = np.random.default_rng(6); cur = reports(rng, 8000, 0.0); ix = B.Index("outer"); ix.update(np.arange(8000), cur, 0.0); Z = zones(rng, 300)
    a, _ = ix.query("certain", Z, 50.0); b, _ = ix.query("possible", Z, 50.0); assert np.array_equal(a[:, 1], b[:, 1])
    iy = B.Index("core"); iy.update(np.arange(8000), cur, 0.0); c, _ = iy.query("certain", Z, 50.0); d, _ = iy.query("possible", Z, 50.0); assert np.all(c[:, 1] <= d[:, 1]) and c[:, 1].sum() < d[:, 1].sum()


def test_empty_and_single():
    for k in TREES + ["scan", "buckets"]:
        ix = B.Index(k); assert ix.ids("possible", (0, 0, 1, 1), 0.0).size == 0
        r = np.array([[0, 5, 5, 0, 0, 1, 0, 0, 0]], np.float32); ix.update([7], r, 0.0); assert list(ix.ids("certain", (4, 4, 6, 6), 10.0)) == [7]; assert ix.ids("certain", (4.5, 4, 6, 6), 10.0).size == 0
        ix.remove([7], 0.0); ix.remove([7], 0.0); assert ix.stats()["objects"] == 0


def test_pages_of_time_buckets_are_a_lower_bound():
    rng = np.random.default_rng(8); N = 5000; cur = reports(rng, N, 0.0); cur[:, 0] = -np.floor(rng.uniform(0, 900, N) * 64) / 64
    ix = B.Index("buckets", dt=120.0, cell=3000.0); ix.update(np.arange(N), cur, 0.0); Z = zones(rng, 50)
    for kd in ("certain", "possible"):
        n, _ = ix.query(kd, Z, 5.0); p = ix.pages(kd, Z, 5.0); assert np.all(p >= 1) and np.all(p <= 2 + N / 70 + 60) and np.all(p - 1 >= n[:, 0] / 71)
