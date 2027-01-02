"""Runs of plan U1 (PLAN_U1.md). usage: python3 -B run_u1.py tracks|control|draws|variants|scale|formula [original]
The programs of the earlier runs are imported from ../code. The engine is src/boxes.cpp: the engine of those runs plus counting functions
("original" as second word uses ../code/engine instead, for the control)."""
import csv, ctypes as C, json, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); CODE = os.path.join(HERE, "..", "code"); OUT = os.path.join(HERE, "out")
SCRATCH = os.environ.get("CP4_SCRATCH", os.path.join(HERE, "scratch"))
sys.path[:0] = [os.path.join(SCRATCH, "pydeps"), CODE, os.path.join(CODE, "engine")]
import experiment as X
import streams as S
import boxes as B

X.WORK = os.path.join(SCRATCH, "work"); os.makedirs(X.WORK, exist_ok=True); os.makedirs(OUT, exist_ok=True)
ORIGINAL = "original" in sys.argv[2:]
if not ORIGINAL: B.HERE = os.path.join(HERE, "src")
B.build(X.WORK)

SRC, GAP = "aircraft", 900.0
CF = X.CFG[SRC]
DAYS = [(2024, 4, 10), (2024, 10, 10), (2024, 1, 10), (2024, 7, 10)]
STORED = json.load(open(os.path.join(CODE, "stored.json")))
GROWTH = {int(k): v for k, v in STORED["aircraft"]["growth"].items()}
TUNED = json.load(open(os.path.join(HERE, "..", "results", "runs", "result_corner.json")))["tuned_aircraft"]["15.0"]
for k, v in STORED["aircraft"]["tuned"]["15.0"].items(): assert TUNED[k] == v, k


def log(*a): print(time.strftime("%H:%M:%S", time.gmtime()), "cpu %.0f" % time.process_time(), *a, flush=True)


def write_csv(name, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(os.path.join(OUT, name), "w", newline="") as f: w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)


def write_json(name, d): json.dump(d, open(os.path.join(OUT, name), "w"), indent=1, default=lambda v: v.item() if hasattr(v, "item") else str(v))


def dstr(d): return "%04d-%02d-%02d" % d


def tracks():
    old = {r["day"]: r for r in json.load(open(os.path.join(HERE, "..", "results", "runs", "result_aircraft.json")))["days"]}
    info = []
    for d in DAYS:
        tag = "v%d.%02d.%02d-planes-readsb-prod-0" % d
        paths = sorted(os.path.join(SCRATCH, "dl", f) for f in os.listdir(os.path.join(SCRATCH, "dl")) if f.startswith(tag))
        t0 = time.time(); tr = S.aircraft_tracks(paths, d, CF["window"], None); X.save(SRC, d, tr)
        r = dict(day=dstr(d), seconds=round(time.time() - t0, 1), **{("traces" if k == "files" else k): v for k, v in tr["info"].items()})
        r["same_as_stored"] = {k: bool(r[k] == old[r["day"]][k]) for k in ("objects", "reports", "keys", "keys_left_out", "jumps", "traces")}
        info.append(r); write_json("tracks.json", info); log("tracks", json.dumps(r))
        del tr


def methods():
    m = X.methods(SRC, GAP, None, "corner")
    for k, v in m.items():
        if k in TUNED: v.update(TUNED[k])
    return m


def one_day(day, seed, mets):
    ev = X.stream(SRC, [day], GAP, GROWTH, seed)
    rows, st = X.simulate(SRC, ev, GAP, mets, CF["start"], CF["end"], 900.0, 100, 21, CF["sides"])
    tag = dict(day=dstr(day), seed=seed)
    return [dict(tag, **r) for r in rows], [dict(tag, **s) for s in st]


def control():
    """One day, draw 21, three methods: answers and pages of the two engines must be the same."""
    m = methods(); m = {k: m[k] for k in ("rectangle", "core, weighted", "corner points, best path")}
    rows, _ = one_day(DAYS[2], 21, m)
    write_csv("control_%s.csv" % ("original" if ORIGINAL else "copy"), [{k: v for k, v in r.items() if k != "us"} for r in rows]); log("control done", len(rows))


def draws():
    keep = ("rectangle", "rectangle, best path", "shortest side", "shortest side, weighted", "core", "core, weighted", "corner points", "corner points, best path", "time buckets")
    m = {k: v for k, v in methods().items() if k in keep}; rows, st = [], []
    for seed in (21, 22, 23, 24, 25):
        for d in DAYS:
            t0 = time.time(); r, s = one_day(d, seed, m); rows += r; st += s; write_csv("draws_pages.csv", rows); write_csv("draws_structures.csv", st); log("draw", seed, dstr(d), round(time.time() - t0, 1), "s")


def variants():
    m = X.methods(SRC, GAP, None, True); ours = TUNED["core, weighted"]["H"]
    keep = [k for k in m if k.startswith("core, weight ") or k.startswith("core, zones") or k in ("core and side, weighted", "core above leaves only", "centres and radii", "core, weighted", "corner points")]
    m = {k: m[k] for k in keep}
    for v in m.values(): v["H"] = ours
    rows, st = [], []
    for d in DAYS:
        t0 = time.time(); r, s = one_day(d, 21, m); rows += r; st += s; write_csv("variants_pages.csv", rows); write_csv("variants_structures.csv", st); log("variants", dstr(d), round(time.time() - t0, 1), "s")


# ------------------------------------------------------------------------------------------------ own loop: the loop of experiment.simulate with a hook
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


BUFFERS = (0, 50, 500)


def buffered(x, kind, Z, t):
    L = B._lib; f = L.idx_buffered; f.restype = None; f.argtypes = [C.c_void_p, C.c_int, C.c_long, C.c_void_p, C.c_void_p, C.c_int, C.c_void_p, C.c_void_p]
    z = np.ascontiguousarray(Z, float); tt = np.full(len(z), float(t)); bs = np.array(BUFFERS, np.int64); miss = np.zeros(len(bs) + 1, np.uint64)
    f(x.h, B.KIND[kind], len(z), z.ctypes.data, tt.ctypes.data, len(bs), bs.ctypes.data, miss.ctypes.data); return miss.astype(np.int64)


def copies_stream(k, seed=21):
    """The four days laid over one another, and k - 1 copies of that stream moved east or west by up to 500 km (same latitudes)."""
    T, I, R, n = X.stream(SRC, DAYS, GAP, GROWTH, seed)
    if k == 1: return T, I, R, n
    rng = np.random.default_rng(5); off = np.r_[0.0, rng.uniform(-5e5, 5e5, k - 1)]; m = len(T)
    TT = np.tile(T, k); II = np.concatenate([I + c * n for c in range(k)]); RR = np.tile(R, (k, 1))
    for c in range(1, k): RR[c * m:(c + 1) * m, 1] = (RR[c * m:(c + 1) * m, 1].astype(float) + off[c]).astype(np.float32)
    o = np.argsort(TT, kind="stable"); return TT[o], II[o], RR[o], n * k


def scale():
    names = ("rectangle", "shortest side, weighted", "core", "core, weighted", "corner points, best path")
    m = {k: v for k, v in methods().items() if k in names}; rows, st = [], []; c_all = time.process_time()
    plan = [("one day", None, 1), ("four days", DAYS, 1), ("copies 5", DAYS, 5), ("copies 22", DAYS, 22)]
    for label, days, k in plan:
        if label == "copies 22" and time.process_time() - c_all > 1800: log("size dropped", label); write_json("scale_dropped.json", [label]); continue
        t0 = time.time()
        ev = X.stream(SRC, [DAYS[2]], GAP, GROWTH, 21) if days is None else copies_stream(k)
        big = k >= 22; end = CF["start"] + (600.0 if big else 1800.0)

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

        walk(ev, m, CF["start"], end, 600.0, 100, 21, CF["sides"], hook)
        log("size done", label, round(time.time() - t0, 1), "s")


def entries(x, t):
    L = B._lib; f = L.idx_entries; f.restype = C.c_long; f.argtypes = [C.c_void_p, C.c_double, C.c_void_p, C.c_long]
    n = f(x.h, float(t), None, 0); a = np.empty((n, 9)); f(x.h, float(t), a.ctypes.data, n); return a


def formula():
    names = ("rectangle", "core", "core, weighted", "corner points, best path")
    m = {k: v for k, v in methods().items() if k in names}; rows = []
    for d in DAYS:
        t0 = time.time(); ev = X.stream(SRC, [d], GAP, GROWTH, 21)

        def hook(ix, Z, now, cp, live, d=d):
            E = {name: entries(x, now) for name, x in ix.items()}
            lo = np.min([e[:, 0:2].min(0) for e in E.values()], 0); hi = np.max([e[:, 2:4].max(0) for e in E.values()], 0)
            rng = np.random.default_rng([97, cp, d[1]])
            for sd in CF["sides"]:
                s = sd * 1.3; a, b = lo - s, hi; F = float(np.prod(b - a)); c = a + rng.random((20000, 2)) * (b - a); uz = np.hstack([c, c + s])
                for name, x in ix.items():
                    e = E[name]
                    P = float(np.prod(s + e[:, 2:4] - e[:, 0:2], 1).sum() / F); Cc = float(np.prod(np.maximum(s + e[:, 4:6] - e[:, 6:8], 0), 1).sum() / F)
                    zero = float(np.mean(np.any(s + e[:, 4:6] - e[:, 6:8] <= 0, 1)))
                    for kind, want in (("possible", P), ("certain", Cc)):
                        got = float(x.query(kind, uz, now)[0][:, 1].mean() - 1.0)
                        data = int(x.query(kind, Z[sd], now)[0][:, 1].sum()) - len(Z[sd])
                        rows.append(dict(day=dstr(d), cp=cp, live=live, side=sd, query=kind, method=name, entries=len(e), formula=want, counted_uniform=got, uniform_zones=len(uz), counted_objects=data / len(Z[sd]), zero_share=zero))

        walk(ev, m, CF["start"], CF["end"], 900.0, 100, 21, CF["sides"], hook)
        write_csv("formula.csv", rows); log("formula", dstr(d), round(time.time() - t0, 1), "s")


# addendum, after the results of formula()
def formula_se():
    names = ("rectangle", "core", "core, weighted", "corner points, best path")
    m = {k: v for k, v in methods().items() if k in names}; rows = []
    for d in DAYS:
        t0 = time.time(); ev = X.stream(SRC, [d], GAP, GROWTH, 21)

        def hook(ix, Z, now, cp, live, d=d):
            E = {name: entries(x, now) for name, x in ix.items()}
            lo = np.min([e[:, 0:2].min(0) for e in E.values()], 0); hi = np.max([e[:, 2:4].max(0) for e in E.values()], 0)
            rng = np.random.default_rng([97, cp, d[1]])
            for sd in CF["sides"]:
                s = sd * 1.3; a, b = lo - s, hi; F = float(np.prod(b - a)); c = a + rng.random((20000, 2)) * (b - a); uz = np.hstack([c, c + s])
                for name, x in ix.items():
                    e = E[name]
                    P = float(np.prod(s + e[:, 2:4] - e[:, 0:2], 1).sum() / F); Cc = float(np.prod(np.maximum(s + e[:, 4:6] - e[:, 6:8], 0), 1).sum() / F)
                    zero = float(np.mean(np.any(s + e[:, 4:6] - e[:, 6:8] <= 0, 1)))
                    for kind, want in (("possible", P), ("certain", Cc)):
                        per = x.query(kind, uz, now)[0][:, 1].astype(float); got = float(per.mean() - 1.0); se = float(per.std(ddof=1) / len(per) ** 0.5)
                        data = int(x.query(kind, Z[sd], now)[0][:, 1].sum()) - len(Z[sd])
                        rows.append(dict(day=dstr(d), cp=cp, live=live, side=sd, query=kind, method=name, entries=len(e), formula=want, counted_uniform=got, uniform_zones=len(uz), counted_objects=data / len(Z[sd]), zero_share=zero, se=se, z=(got - want) / se))

        walk(ev, m, CF["start"], CF["end"], 900.0, 100, 21, CF["sides"], hook)
        write_csv("formula_se.csv", rows); log("formula_se", dstr(d), round(time.time() - t0, 1), "s")


if __name__ == "__main__":
    # a finished step leaves a mark; "control" runs the other steps after itself, so that one hold of the shared lock serves them all
    step = sys.argv[1]; mark = os.path.join(OUT, "done_" + step)
    if os.path.exists(mark) and not ORIGINAL: log("already done", step); sys.exit(0)
    t0 = time.time(); dict(tracks=tracks, control=control, draws=draws, variants=variants, scale=scale, formula=formula, formula_se=formula_se)[step]()
    log("done", step, round(time.time() - t0, 1), "s")
    if not ORIGINAL: open(mark, "w").close()
    if step == "control" and not ORIGINAL:
        import subprocess
        for s in ("scale", "formula", "draws", "variants"):
            with open(os.path.join(OUT, s + ".run.log"), "w") as f: code = subprocess.call([sys.executable, "-B", os.path.abspath(__file__), s], stdout=f, stderr=subprocess.STDOUT)
            log(s, "return code", code)
