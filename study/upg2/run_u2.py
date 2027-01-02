"""Run of plan U2 (PLAN_U2.md): the scale run of U1 again, with every copy drawing its own report times.
usage: python3 -B run_u2.py SCRATCH   (SCRATCH holds dl/ with the archive parts; work/ is made there)
Programs: ../code (earlier runs), ../upg1/src/boxes.cpp (engine with counting functions). walk, buffered and the methods are those of
../upg1/run_u1.py, copied here so that the run stands alone."""
import csv, ctypes as C, json, os, resource, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); CODE = os.path.join(HERE, "..", "code"); U1 = os.path.join(HERE, "..", "upg1"); OUT = os.path.join(HERE, "out")
SCRATCH = os.path.abspath(sys.argv[1])
sys.path[:0] = [CODE, os.path.join(CODE, "engine")] + [p for p in os.environ.get("PYDEPS", "").split(":") if p]
import experiment as X
import streams as S
import boxes as B

X.WORK = os.path.join(SCRATCH, "work"); os.makedirs(X.WORK, exist_ok=True); os.makedirs(OUT, exist_ok=True)
B.HERE = os.path.join(U1, "src"); B.build(X.WORK)

SRC, GAP = "aircraft", 900.0
CF = X.CFG[SRC]
DAYS = [(2024, 4, 10), (2024, 10, 10), (2024, 1, 10), (2024, 7, 10)]
STORED = json.load(open(os.path.join(CODE, "stored.json")))
GROWTH = {int(k): v for k, v in STORED["aircraft"]["growth"].items()}
TUNED = json.load(open(os.path.join(HERE, "..", "results", "runs", "result_corner.json")))["tuned_aircraft"]["15.0"]
for k, v in STORED["aircraft"]["tuned"]["15.0"].items(): assert TUNED[k] == v, k
BUFFERS = (0, 50, 500)
NAMES = ("rectangle", "shortest side, weighted", "core", "core, weighted", "corner points, best path")
SIDES = (2e4, 5e4, 1e5, 2e5)


def log(*a): print(time.strftime("%H:%M:%S", time.gmtime()), "cpu %.0f" % time.process_time(), "peak %.0f MB" % (resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024), *a, flush=True)


def write_csv(name, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(os.path.join(OUT, name), "w", newline="") as f: w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)


def tracks():
    old = {r["day"]: r for r in json.load(open(os.path.join(HERE, "..", "results", "runs", "result_aircraft.json")))["days"]}
    info = []
    for d in DAYS:
        tag = "v%d.%02d.%02d-planes-readsb-prod-0" % d
        paths = sorted(os.path.join(SCRATCH, "dl", f) for f in os.listdir(os.path.join(SCRATCH, "dl")) if f.startswith(tag))
        t0 = time.time(); tr = S.aircraft_tracks(paths, d, CF["window"], None); X.save(SRC, d, tr)
        r = dict(day="%04d-%02d-%02d" % d, seconds=round(time.time() - t0, 1), **{("traces" if k == "files" else k): v for k, v in tr["info"].items()})
        r["same_as_stored"] = {k: bool(r[k] == old[r["day"]][k]) for k in ("objects", "reports", "keys", "keys_left_out", "jumps", "traces")}
        assert all(r["same_as_stored"].values()), r
        info.append(r); json.dump(info, open(os.path.join(OUT, "tracks.json"), "w"), indent=1); log("tracks", r["day"], "equal to stored")
        del tr


def methods():
    m = X.methods(SRC, GAP, None, "corner")
    for k, v in m.items():
        if k in TUNED: v.update(TUNED[k])
    return {k: v for k, v in m.items() if k in NAMES}


def walk(ev, mets, start, end, every, nq, seed, sides, hook, step=10.0):
    T, I, R, n = ev; tmax = max(2.5 * GAP, 600.0); now = T[0] - 1e-9 if start - tmax < T[0] else start - tmax; now = max(np.floor(now / step) * step, 0.0); p = int(np.searchsorted(T, now, side="right"))
    ix = {k: B.Index(**v) for k, v in mets.items()}; cur = np.zeros((n, 9), np.float32); last = np.full(n, -1e9); alive = np.zeros(n, bool); cp, tq = 0, start
    while now < end:
        now += step; q = int(np.searchsorted(T, now, side="right")); ids, rep = I[p:q], R[p:q]; p = q
        if len(ids): j = len(ids) - 1 - np.unique(ids[::-1], return_index=True)[1]; ids, rep = ids[j], rep[j]; cur[ids] = rep; last[ids] = rep[:, 0]; alive[ids] = True
        old = np.flatnonzero(alive & (last < now - tmax)); alive[old] = False
        for k, x in ix.items():
            if len(ids): x.update(ids, rep, now)
            if len(old): x.remove(old, now)
        if now >= tq:
            tq += every; cp += 1; live = np.flatnonzero(alive)
            if not len(live): continue
            L = cur[live]; k0 = X.scale_at(L[:, 2]); rng = np.random.default_rng([seed, cp])
            Z = {sd: X.plane_zones(rng, L, now, sd, nq, k0) for sd in sides}
            hook(ix, Z, now, cp, len(live))


def buffered(x, kind, Z, t):
    L = B._lib; f = L.idx_buffered; f.restype = None; f.argtypes = [C.c_void_p, C.c_int, C.c_long, C.c_void_p, C.c_void_p, C.c_int, C.c_void_p, C.c_void_p]
    z = np.ascontiguousarray(Z, float); tt = np.full(len(z), float(t)); bs = np.array(BUFFERS, np.int64); miss = np.zeros(len(bs) + 1, np.uint64)
    f(x.h, B.KIND[kind], len(z), z.ctypes.data, tt.ctypes.data, len(bs), bs.ctypes.data, miss.ctypes.data); return miss.astype(np.int64)


def stream_own(k, seed=21):
    """The four days laid over one another, k times. Copy 0 is the stream of the earlier runs; copy c >= 1 thins the tracks with its own random
    phases and is moved east or west by the same distance as in run U1."""
    rng5 = np.random.default_rng(5); off = np.r_[0.0, rng5.uniform(-5e5, 5e5, k - 1)] if k > 1 else np.zeros(1)
    Ts, Is, Rs, n_one = [], [], [], None
    for c in range(k):
        T, I, R, n = [], [], [], 0
        for q, d in enumerate(DAYS):
            tr = X.load(SRC, d); g = np.random.default_rng([seed, q, int(GAP)] if c == 0 else [seed, q, int(GAP), c]); m = S.thin(tr, GAP, g); r = S.reports(tr, GROWTH, m)
            T.append(r[:, 0].astype(float)); I.append(tr["obj"][m] + n); R.append(r); n += int(tr["obj"].max()) + 1
        T, I, R = np.concatenate(T), np.concatenate(I), np.concatenate(R)
        assert n_one in (None, n); n_one = n
        if c: R[:, 1] = (R[:, 1].astype(float) + off[c]).astype(np.float32)
        Ts.append(T); Is.append(I + c * n); Rs.append(R)
    T = np.concatenate(Ts); del Ts; I = np.concatenate(Is); del Is; R = np.concatenate(Rs); del Rs
    o = np.argsort(T, kind="stable"); T = T[o]; I = I[o]; R = R[o]
    return T, I, R, n_one * k


def scale():
    m = methods(); rows, st = [], []
    for label, k in (("four days", 1), ("copies 5", 5), ("copies 22", 22)):
        t0 = time.time(); ev = stream_own(k); log("stream", label, len(ev[0]), "reports")
        if k == 1:
            ref = X.stream(SRC, DAYS, GAP, GROWTH, 21); assert all(np.array_equal(a, b) for a, b in zip(ev[:3], ref[:3])), "copy 0 differs from the stream of the earlier runs"; del ref
        end = CF["start"] + (600.0 if k >= 22 else 1800.0)

        def hook(ix, Z, now, cp, live, label=label, k=k):
            for sd, z in Z.items():
                for kind in ("certain", "possible"):
                    ref = None
                    for name, x in ix.items():
                        res = x.query(kind, z, now)[0]
                        if ref is None: ref = res[:, 0]
                        assert np.array_equal(ref, res[:, 0]), (name, kind, sd)
                        miss = buffered(x, kind, z, now); assert miss[-1] + len(z) == res[:, 1].sum()
                        rows.append(dict(size=label, copies=k, cp=cp, live=live, side=sd, query=kind, method=name, zones=len(z), answers=int(ref.sum()), pages=int(res[:, 1].sum()),
                                         **{"miss_%d" % b: int(miss[i]) for i, b in enumerate(BUFFERS)}))
            for name, x in ix.items():
                a = x.stats(); st.append(dict(size=label, cp=cp, method=name, **{q: a[q] for q in ("objects", "pages", "leaves", "height", "leaf_cap", "cap1")}))
            write_csv("scale_pages.csv", rows); write_csv("scale_structures.csv", st); log("checkpoint", label, cp, "live", live, round(time.time() - t0, 1), "s")

        walk(ev, m, CF["start"], end, 600.0, 100, 21, CF["sides"], hook); del ev
        log("size done", label, round(time.time() - t0, 1), "s")
        if k == 1: control()


def read(path): return list(csv.DictReader(open(path)))


def control():
    key = lambda r: (r["cp"], float(r["side"]), r["query"], r["method"])
    a = {key(r): r for r in read(os.path.join(U1, "out", "scale_pages.csv")) if r["size"] == "four days"}
    b = {key(r): r for r in read(os.path.join(OUT, "scale_pages.csv")) if r["size"] == "four days"}
    assert set(a) == set(b), (len(a), len(b))
    bad = [k for k in a for c in ("live", "zones", "answers", "pages", "miss_0", "miss_50", "miss_500") if int(float(a[k][c])) != int(float(b[k][c]))]
    json.dump(dict(rows=len(a), differing=len(bad)), open(os.path.join(OUT, "control.json"), "w")); log("control", len(a), "rows,", len(bad), "differ")
    assert not bad, bad[:5]


def means(path):
    got = {}
    for r in read(path):
        if float(r["side"]) in SIDES:
            for c in ("pages", "miss_50", "miss_500"): got.setdefault((r["size"], r["query"], r["method"], c), []).append(float(r[c]) / float(r["zones"]))
    return {k: float(np.mean(v)) for k, v in got.items()}


def summary():
    own, shared = means(os.path.join(OUT, "scale_pages.csv")), means(os.path.join(U1, "out", "scale_pages.csv")); out = {}
    for label in ("four days", "copies 5", "copies 22"):
        for name, src in (("own", own), ("shared", shared)):
            r = {}
            for c in ("pages", "miss_50", "miss_500"):
                x = lambda m, q="certain": src[label, q, m, c]
                r[c] = dict(ours=x("core, weighted"), corner=x("corner points, best path"), rectangle=x("rectangle"), side=x("shortest side, weighted"), plain=x("core"),
                            ours_over_coreless=x("core, weighted") / min(x("rectangle"), x("shortest side, weighted")), corner_over_ours=x("corner points, best path") / x("core, weighted"),
                            possible_over_rectangle=x("core, weighted", "possible") / x("rectangle", "possible"))
            out["%s, %s" % (label, name)] = r
    four = out["four days, own"]["pages"]["ours_over_coreless"]; c5 = out["copies 5, own"]["pages"]["ours_over_coreless"]; c22 = out["copies 22, own"]["pages"]["ours_over_coreless"]
    out["reading_A_saving_grows"] = bool(c5 < four and c22 < c5)
    out["reading_B_shared_times_favour_cores"] = bool(any(out["%s, own" % l]["pages"]["ours_over_coreless"] - out["%s, shared" % l]["pages"]["ours_over_coreless"] > 0.05 for l in ("copies 5", "copies 22")))
    json.dump(out, open(os.path.join(OUT, "summary.json"), "w"), indent=1)
    for k, v in out.items():
        print(k, v if isinstance(v, bool) else {c: {q: round(w, 3) for q, w in d.items()} for c, d in v.items()})


if __name__ == "__main__":
    log("start"); tracks(); scale(); summary(); log("done")
    open(os.path.join(OUT, "done"), "w").close()
