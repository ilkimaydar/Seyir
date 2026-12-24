"""public_tree.py: is our plain tree a fair stand-in for the TPR-tree? The same stream goes into the TPR-tree of libspatialindex (Python
package Rtree), with the same number of entries per page. That library knows edges that move on lines only, so the boxes grow at the highest
speed of their class here. Its page reads are counted in its storage layer, with a buffer of one page, the least it accepts.
The library sometimes misses an entry that it should delete, because it compares shapes in floating point; left_overs counts such entries in
the answers. They are few and do not matter for the pages."""
import numpy as np
import boxes as B


def storage():
    from rtree import index

    class Counting(index.CustomStorage):
        def __init__(self): super().__init__(); self.p, self.reads, self.writes, self.n = {}, 0, 0, 0
        def create(self, e): pass
        def destroy(self, e): pass
        def flush(self, e): pass
        def loadByteArray(self, page, e):
            self.reads += 1
            if page in self.p: return self.p[page]
            e.contents.value = self.InvalidPageError
        def storeByteArray(self, page, data, e):
            self.writes += 1
            if page == self.NewPage: page = self.n; self.n += 1
            self.p[page] = data; return page
        def deleteByteArray(self, page, e): self.p.pop(page, None)
    return Counting()


class Public:
    def __init__(self, horizon):
        from rtree import index
        p = index.Property(); p.type = index.RT_TPRTree; p.dimension = 2; p.tpr_horizon = horizon; p.leaf_capacity, p.index_capacity, p.fill_factor = 100, 84, 0.4; p.buffering_capacity = 1; p.writethrough = True
        self.s = storage(); self.i = index.Index(self.s, properties=p, interleaved=True); self.rec, self.t = {}, -np.inf
    def update(self, k, r, now):
        now = max(float(now), self.t)
        if k in self.rec:                                        # delete with the shape as the library sees it now; every step moves its clock by 1e-10 s
            c, v, ti = self.rec.pop(k); self.i.delete(k, (tuple(a + b * (now - ti) for a, b in zip(c, v)), v, (now, now + 1e-10))); now += 1e-10
        s = now - r[0]; e = r[5] + r[6] * s; x, y = r[1] + r[3] * s, r[2] + r[4] * s; c = (x - e, y - e, x + e, y + e); v = (r[3] - r[6], r[4] - r[6], r[3] + r[6], r[4] + r[6]); self.i.insert(k, (c, v, now)); self.rec[k] = (c, v, now); self.t = now
    def possible(self, z, t):
        r0 = self.s.reads; t = max(t, self.t); ids = sorted(self.i.intersection((tuple(z), (0.0,) * 4, (t, t + 1e-6)))); return ids, self.s.reads - r0


def compare(growth, load, stream, cfg, nq=100, gap=900.0, minutes=30, seed=41):
    T, I, R, n = stream("ships", [cfg["test"][3]], gap, growth, seed); R = R.astype(np.float32).copy(); R[:, 6] = R[:, 7] * R[:, 8]; R[:, 7:] = 0; start = cfg["start"]; now = start - gap; p = 0; pub = Public(max(gap / 8, 61.0)); own = B.Index("outer", H=gap / 8, Q=cfg["Q"] * 1.3, path=0); own2 = B.Index("outer", H=gap / 8, Q=cfg["Q"] * 1.3, path=1)
    q = int(np.searchsorted(T, now, side="right")); j = len(I[:q]) - 1 - np.unique(I[:q][::-1], return_index=True)[1]; j = j[T[j] >= now - 2.5 * gap]; cur = np.zeros((n, 9), np.float32); alive = np.zeros(n, bool); np.random.default_rng(seed).shuffle(j); rows, w0 = [], None
    batch = [(I[j], R[j])]; p = q
    while True:
        for ids, rep in batch:
            cur[ids] = rep; alive[ids] = True; own.update(ids, rep, now); own2.update(ids, rep, now)
            for k, r in zip(ids.tolist(), rep.astype(float).tolist()): pub.update(k, r, now)
        if now >= start and int(now - start) % 600 == 0:
            live = np.flatnonzero(alive); rng = np.random.default_rng([seed, int(now)])
            for side in (2e3, 1e4, 5e4):
                i = rng.choice(live, nq); c = cur[i, 1:3] + cur[i, 3:5] * (now - cur[i, 0:1]); a = side * np.cosh(cur[i, 2:3].astype(float) / 6378137.0); Z = np.hstack([c - a / 2, c + a / 2]); got = [pub.possible(z, now) for z in Z]; x, y = own.query("possible", Z, now)[0], own2.query("possible", Z, now)[0]
                rows.append(dict(minute=(now - start) / 60, side=side, zones=nq, live=len(live), public=int(sum(g[1] for g in got)), own=int(x[:, 1].sum()), own_best_path=int(y[:, 1].sum()), same_answers=int(sum(len(set(g[0])) == k for g, k in zip(got, x[:, 0]))), left_overs=int(sum(len(g[0]) - len(set(g[0])) for g in got))))
        if now >= start + 60 * minutes: break
        now += 10.0; q = int(np.searchsorted(T, now, side="right")); ids, rep = I[p:q], R[p:q]; p = q; batch = []
        if len(ids): j = len(ids) - 1 - np.unique(ids[::-1], return_index=True)[1]; batch = [(ids[j], rep[j])]
    return rows
