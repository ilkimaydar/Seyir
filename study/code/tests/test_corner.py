"""Tests of the rival over corner points and of the sharper test (PLAN_R1.md). Run: python3 -B -m pytest -q -p no:cacheprovider tests"""
import itertools, os, sys
import numpy as np, pytest
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "..", "engine"), HERE]
import boxes as B
from test_engine import reports, zones


def grown(kind, seed, N=5000, **k):
    rng = np.random.default_rng(seed); cur = reports(rng, N, 0.0); cur[:, 0] = -np.floor(rng.uniform(0, 300, N) * 64) / 64; ix = B.Index(kind, **k); ix.update(np.arange(N), cur, 0.0)
    for s in range(1, 7): j = rng.choice(N, 700, replace=False); cur[j] = reports(rng, 700, 10.0 * s); ix.update(j, cur[j], 10.0 * s)
    return rng, cur, ix


@pytest.mark.parametrize("path", [0, 1])
@pytest.mark.parametrize("Q", [0.0, 5000.0])
def test_entry_is_the_rectangle_of_the_corner_points(path, Q):
    """In four dimensions the entry of a leaf page is the smallest rectangle around the moving points (lower x, lower y, upper x, upper y)."""
    rng, cur, ix = grown("corner", 3, H=60.0, Q=Q, path=path); t = 60.0; leaf = ix.leaf_of(np.arange(len(cur))); l, h = B.boxes_at(cur, t); W = ix.leaf_bounds(t); W = W[W[:, 10] == t]; assert len(W) > 5 and ix.check(t + 500.0) == 0
    P = np.hstack([l, h]); own = {tuple(np.round(np.r_[P[leaf == k].min(0)[:2], P[leaf == k].max(0)[2:], P[leaf == k].max(0)[:2], P[leaf == k].min(0)[2:]], 1)) for k in np.unique(leaf)}
    assert all(min(np.abs(np.array(o) - w[:8]).max() for o in own) < 0.5 for w in W)


def test_split_is_the_best_of_all_cuts_in_four_dimensions():
    """101 points that do not move and one full page: the two pages of the engine cost as much as the best cut that a second program finds."""
    for seed in range(12):
        rng = np.random.default_rng(seed); n = 101; Q = float(rng.choice([0.0, 300.0])); r = np.zeros((n, 9), np.float32); r[:, 1:3] = rng.uniform(0, 1000, (n, 2)); r[:, 5] = rng.uniform(1, 400, n); ix = B.Index("corner", H=0.0, Q=Q, path=0); ix.update(np.arange(n), r, 0.0); leaf = ix.leaf_of(np.arange(n)); assert len(np.unique(leaf)) == 2
        P = np.hstack([r[:, 1:3] - r[:, 5:6], r[:, 1:3] + r[:, 5:6]]).astype(float); cost = lambda i: np.prod(np.ptp(P[i], axis=0) + Q)
        best = min(cost(o[:m]) + cost(o[m:]) for d in range(4) for o in [np.argsort(P[:, d], kind="stable")] for m in range(40, n - 39)); mine = sum(cost(np.flatnonzero(leaf == k)) for k in np.unique(leaf)); assert mine == pytest.approx(best, rel=1e-6)


@pytest.mark.parametrize("group", [0.0, 0.2])
def test_sharper_test_keeps_every_answer_and_reads_no_more(group):
    rng, cur, a = grown("core", 4, H=30.0, Q=4000.0, path=0, group=group); _, _, b = grown("core", 4, H=30.0, Q=4000.0, path=0, group=group, sharp=True); Z = zones(rng, 400); fewer = 0
    for t in (60.0, 300.0, 1500.0):
        x, _ = a.query("certain", Z, t); y, _ = b.query("certain", Z, t); assert np.array_equal(x[:, 0], y[:, 0]) and np.all(y[:, 1] <= x[:, 1]); fewer += int((x[:, 1] - y[:, 1]).sum()); u, _ = a.query("possible", Z, t); v, _ = b.query("possible", Z, t); assert np.array_equal(u, v)
        for z in Z[:40]: assert np.array_equal(b.ids("certain", z, t), np.flatnonzero(B.truth(cur, z, t)[0]))
    assert fewer >= 0


def test_aircraft_are_numbered_in_the_order_of_the_archive(tmp_path):
    """The number of an object decides about its random phase, so a parallel reader has to deliver the files in their order."""
    import gzip, io, json, multiprocessing as mp, tarfile
    sys.path.insert(0, os.path.join(HERE, "..")); import streams as S
    t0 = float(np.datetime64("2024-04-10T00:00:00").astype("datetime64[s]").astype(int)); rng = np.random.default_rng(2); p = str(tmp_path / "a.tar")
    with tarfile.open(p, "w") as t:
        for i in range(400):
            tr = [[20.0 * k, 40 + 0.001 * k + i * 0.01, -70 + 0.002 * k, 30000, 400.0, 60.0, 0, 0, None] for k in range(int(rng.integers(5, 400)))]; b = gzip.compress(json.dumps(dict(timestamp=t0, trace=tr)).encode()); q = tarfile.TarInfo("traces/00/trace_full_%06d.json" % i); q.size = len(b); t.addfile(q, io.BytesIO(b))
    one = S.aircraft_tracks([p], (2024, 4, 10), (0, 86400))
    with mp.Pool(2) as pool: two = S.aircraft_tracks([p], (2024, 4, 10), (0, 86400), pool)
    assert one["info"]["objects"] == 400 and all(np.array_equal(one[k], two[k]) for k in ("obj", "t", "x", "y", "vx", "vy", "cls", "eps"))
