"""How the trees group their objects, against a second program: the expected cost of Proposition 2 in numpy, the split of a full page, the page that a
new object goes to, and the sharper test on a case where it saves a page. Run: python3 -B -m pytest -q -p no:cacheprovider tests"""
import os, sys
import numpy as np, pytest
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "..", "engine"), HERE]
import boxes as B
NODE, WEIGHT = np.polynomial.legendre.leggauss(3)


def moving(rng, n, now, dom=20000.0):
    """n reports of the last ten minutes; some boxes still grow with their acceleration, some no longer."""
    r = np.zeros((n, 9), np.float32); r[:, 0] = np.floor((now - rng.uniform(0, 600, n)) * 64) / 64; r[:, 1:3] = rng.uniform(0, dom, (n, 2)); r[:, 3:5] = rng.normal(0, 6, (n, 2)); r[:, 5] = rng.uniform(5, 300, n); r[:, 7] = rng.uniform(0, 0.03, n); r[:, 8] = rng.choice([60.0, 400.0, 5000.0], n); return r


def sides(r, now):
    """Sides of the boxes, their speeds, the acceleration of the radius, the radius and its slope at time now."""
    r = r.astype(float); d = now - r[:, 0]; m = np.minimum(d, r[:, 8]); rad = r[:, 5] + r[:, 7] * m * (d - m / 2); slope = r[:, 7] * m; c = r[:, 1:3] + r[:, 3:5] * d[:, None]; g = lambda x: x[:, None]
    return dict(lo=c - g(rad), hi=c + g(rad), vlo=r[:, 3:5] - g(slope), vhi=r[:, 3:5] + g(slope), A=np.where(d < r[:, 8], r[:, 7], 0.0), rad=rad, slope=slope)


def cost(b, i, H, Q, group, known=True):
    """(1 - g) P + g C of one page with the objects i, zones of side Q, mean over H seconds. known: the shortest box is known (inside of a leaf page)."""
    q = {k: v[i] for k, v in b.items()}; A = q["A"].max(); out = 0.0
    for s, w in zip((NODE + 1) / 2 * H, WEIGHT / 2):
        lo, hi, L, U = q["lo"].min(0) + q["vlo"].min(0) * s - A * s * s / 2, q["hi"].max(0) + q["vhi"].max(0) * s + A * s * s / 2, q["lo"].max(0) + q["vlo"].max(0) * s, q["hi"].min(0) + q["vhi"].min(0) * s
        P = np.prod(hi - lo + Q); short = 2 * (q["rad"].min() + q["slope"].min() * s) if known else 0.0; C = 0.0 if short > Q else np.prod(np.maximum(0.0, np.minimum(L, hi - short) - np.maximum(U, lo + short) + Q)); out += w * ((1 - group) * P + group * C)
    return out


@pytest.mark.parametrize("group", [0.0, 0.2, 0.8])
@pytest.mark.parametrize("Q", [0.0, 900.0, 6000.0])
def test_split_is_the_best_of_all_cuts(group, Q):
    """One full page and one more object: the two pages of the engine cost as much as the best cut that this program finds."""
    for seed in range(6):
        rng = np.random.default_rng(seed); n, now, H = 101, 50.0, 240.0; r = moving(rng, n, now, 4000.0); ix = B.Index("core", H=H, Q=Q, path=0, group=group); ix.update(np.arange(n), r, now); leaf = ix.leaf_of(np.arange(n)); two = np.unique(leaf); assert len(two) == 2
        b = sides(r, now); K = [b[k][:, j] + b["v" + k][:, j] * H / 2 for k in ("lo", "hi") for j in (0, 1)] + [b[k][:, j] for k in ("vlo", "vhi") for j in (0, 1)]
        best = min(cost(b, o[:m], H, Q, group) + cost(b, o[m:], H, Q, group) for k in K for o in [np.argsort(k, kind="stable")] for m in range(40, n - 39)); assert sum(cost(b, leaf == k, H, Q, group) for k in two) == pytest.approx(best, rel=1e-6)


@pytest.mark.parametrize("kind,group", [("outer", 0.0), ("side", 0.0), ("core", 0.0), ("core", 0.2), ("core", 0.8)])
@pytest.mark.parametrize("path", [0, 1])
def test_a_new_object_goes_where_the_sum_grows_least(kind, group, path):
    seen = 0
    for seed in range(4):
        rng = np.random.default_rng(100 + seed); N, now, H, Q = 900, 0.0, 240.0, 3000.0; r = moving(rng, N + 60, now); ix = B.Index(kind, H=H, Q=Q, path=path, group=group); ix.update(np.arange(N), r[:N], now); assert ix.stats()["height"] == 2
        for new in range(N, N + 60):
            leaf = ix.leaf_of(np.arange(new)); b = sides(r[:new + 1], now); K = np.unique(leaf); W = [np.flatnonzero(leaf == k) for k in K]; old = np.array([cost(b, i, H, Q, group, known=False) for i in W]); inc = np.array([cost(b, np.r_[i, new], H, Q, group, known=False) for i in W]) - old
            o = np.argsort(inc); w = o[0]; clear = inc[o[1]] - inc[w] > 1e-5 * old.max() and len(W[w]) < 100; ix.update([new], r[new:new + 1], now)      # a box that lies inside of two pages is a tie
            if clear: assert ix.leaf_of([new])[0] == K[w]; seen += 1
    assert seen > 60


def test_sharper_test_saves_a_page():
    """Hundred long boxes in one page drift apart: after ten seconds the core has shrunk to a point, but no box is shorter than the core was."""
    n = 100; near = np.zeros((n, 9), np.float32); near[:, 5] = 100.0; near[:, 3] = np.where(np.arange(n) % 2, 10.0, -10.0); far = near.copy(); far[:, 1:3] = 1e6; far[:, 1] += np.arange(n); z = [[-25.0, -500.0, 25.0, 500.0]]
    A, S = (B.Index("core", H=0.0, Q=0.0, path=0, sharp=s) for s in (False, True))
    for ix in (A, S): ix.update(np.arange(2 * n), np.vstack([near, far]), 0.0); assert len(np.unique(ix.leaf_of(np.arange(n)))) == 1 and ix.stats()["leaves"] == 2
    (a, _), (s, _) = A.query("certain", z, 10.0), S.query("certain", z, 10.0); assert a[0].tolist()[:2] == [0, 2] and s[0].tolist()[:2] == [0, 1]
    wide = [[-400.0, -500.0, 400.0, 500.0]]; assert A.query("certain", wide, 10.0)[0][0].tolist()[:2] == S.query("certain", wide, 10.0)[0][0].tolist()[:2] == [n, 2]


PAGES = {                                                       # certain, possible, pages of the index, height
    ("outer", 0, 0.0): [4747, 4747, 134, 3], ("outer", 1, 0.0): [4537, 4537, 134, 3], ("side", 0, 0.0): [4936, 4990, 138, 3], ("side", 0, 0.2): [4779, 4866, 133, 3], ("radius", 0, 0.0): [10383, 15197, 141, 3],
    ("core", 0, 0.0): [3053, 4946, 138, 3], ("core", 0, 0.2): [2484, 4839, 129, 3], ("core", 1, 0.2): [2330, 4513, 124, 3], ("core1", 0, 0.2): [2632, 4816, 130, 3], ("inner", 0, 0.2): [2463, 4691, 123, 3],
    ("corner", 0, 0.0): [2573, 5121, 131, 3], ("corner", 1, 0.0): [2343, 4653, 128, 3], ("buckets", 0, 0.0): [7283, 11547, 2225, 0]}


@pytest.mark.parametrize("kind,path,group", list(PAGES))
def test_pages_on_a_fixed_stream(kind, path, group):
    """The page counts of our experiments come from this program. Any change of the grouping, the split, the reinsertion or the search shows here, on 9,000
    objects with 10,000 updates and 200 zones. The numbers were counted on 25 December 2026 with the program of the runs."""
    rng = np.random.default_rng(11); N = 9000; u = lambda n, a, b: a + (b - a) * rng.random(n)

    def rep(n, now):
        r = np.zeros((n, 9), np.float32); r[:, 0] = np.floor((now - u(n, 0, 600)) * 64) / 64
        for c, a, b in ((1, 0, 6e4), (2, 0, 6e4), (3, -9, 9), (4, -9, 9), (5, 10, 60), (7, 0, 0.02)): r[:, c] = u(n, a, b)
        r[:, 8] = 60 + 60 * np.floor(u(n, 0, 6)); return r
    ix = B.Index(kind, H=300.0, Q=4000.0, path=path, group=group, dt=300.0, cell=3000.0); ix.update(np.arange(N), rep(N, 0.0), 0.0)
    for s in range(1, 5): k = np.argsort(rng.random(N), kind="stable")[:2500]; ix.update(k, rep(2500, 100.0 * s), 100.0 * s)
    a = np.c_[u(200, 0, 5e4), u(200, 0, 5e4)]; z = np.hstack([a, a + u(200, 500, 9000)[:, None]]); q = ix.stats(); assert [int(ix.pages(w, z, 700.0).sum()) for w in ("certain", "possible")] + [q["pages"], q["height"]] == PAGES[kind, path, group]
