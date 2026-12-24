"""short.py: the short set of runs (addendum S of PLAN.md). The same programs and rules as experiment.py; only the order and the amount differ.
Every part is written to out/ as soon as it is over, and a run ends by itself before its limit. What the limit cuts off is left out in whole
parts or whole days, in an order that was fixed before the run.

  python3 short.py ships    --minutes 26    growth curves, truth, tuning, main test at 30, 60, 15 and 5 minutes between reports on eight days;
                                            then at 30 minutes variants, 99 percent boxes and look-ahead, the public tree, and one report a minute
  python3 short.py aircraft --minutes 20    one training day, then the test days one after the other
  python3 short.py time     --minutes 14    microseconds in memory, one to eight days laid over one another (run alone)
  python3 short.py probe                    can the real files be read? training day only, no result of our experiments
Option --mock: invented tracks, a rehearsal without network.
"""
import argparse, json, multiprocessing as mp, os, platform, subprocess, sys, time, traceback
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "engine")]
import experiment as X

S, B, MIN, T0 = X.S, X.B, X.MIN, time.time()
TREES = ("rectangle", "rectangle, best path", "shortest side", "shortest side, weighted", "core", "core, weighted")
RES = {}


def left(): return LIMIT - (time.time() - T0)


def note(**k):
    """Everything known so far, on disk."""
    RES.update(k); RES["seconds"] = round(time.time() - T0, 1); X.write_json("result.json", RES)


def tie(v):
    """One processor per worker, so that the kernel does not put two of them on one."""
    with v.get_lock(): i = v.value; v.value += 1
    c = sorted(os.sched_getaffinity(0)); os.sched_setaffinity(0, {c[i % len(c)]})


def pool(n): return mp.Pool(n, tie, (mp.Value("i", 0),))


def run(name, fn, jobs, take, reserve=25.0, need=0.0):
    """Jobs in their order on all processes. Stops at the limit; says how many ended."""
    t = time.time(); n = 0
    if left() - reserve < need or not jobs: X.log("part left out for want of time:", name, "seconds left", round(left())); RES.setdefault("parts", {})[name] = [0, len(jobs), 0.0]; return 0
    with pool(min(X.JOBS, len(jobs))) as p:
        it = p.imap_unordered(fn, jobs, 1)
        for _ in jobs:
            try: r = it.next(timeout=max(1.0, left() - reserve))
            except mp.TimeoutError: X.log("limit reached in", name); p.terminate(); break
            except Exception as e: RES.setdefault("errors", []).append([name, repr(e)[:300]]); X.log("ERROR in", name); traceback.print_exc(); continue
            take(r); n += 1
    RES.setdefault("parts", {})[name] = [n, len(jobs), round(time.time() - t, 1)]; note(); X.log("part", name, n, "of", len(jobs), "in", round(time.time() - t, 1), "s, left", round(left()), "s"); return n


def tracks(src, days, mock, window, n=4):
    with mp.Pool(n) as p: return p.map(X.prepare, [(src, d, window(d), mock) for d in days], 1)


def curves(a):
    """Growth curves of one level, with their share on the training days."""
    src, days, level, n = a; c = X.CFG[src]; g, p = S.calibrate([X.load(src, d) for d in days], c["classes"], n=n, level=level); return level, g, S.coverage(p, g)


def cov_rows(src, day, w):
    c = X.CFG[src]; return [dict(source=src, day=day, cls=c["classes"][k], bin_min="%g-%g" % (S.BINS[b] / 60, S.BINS[b + 1] / 60), pairs=n, share=v) for k, r in w.items() for b, (n, v) in enumerate(r)]


def held(a):
    src, d, g = a; return cov_rows(src, "%04d-%02d-%02d" % tuple(d), S.coverage(S.sample_pairs(X.load(src, d), 100000, np.random.default_rng(9)), g))


def public(a):
    import public_tree
    return public_tree.compare(a["growth"], X.load, X.stream, a["cfg"], nq=a["nq"], minutes=a["minutes"])


def any_(j): return j[0], dict(cell=X.cell, public=public)[j[0]](j[1])


def cells(src, days, gap, growth, tuned, nq, part="main", **k): return [dict(src=src, day=d, gap=gap, growth=growth, tuned=tuned[gap], part=part, nq=nq, **k) for d in days]


class Table:
    """Rows of a CSV file that is written again after every part."""
    def __init__(self, name): self.name, self.rows = name, []
    def add(self, r): self.rows += r; X.write_csv(self.name, self.rows)


def ships(a):
    src = "ships"; c = X.CFG[src]; train, test = c["train"], c["test"]
    bg = {n: subprocess.Popen(q, stdout=open(os.path.join(X.OUT, n + ".log"), "w"), stderr=subprocess.STDOUT, cwd=HERE) for n, q in dict(
        theory=[sys.executable, "-B", "theory/check_theory.py"], theory_moving=[sys.executable, "-B", "theory/check_moving.py"] + ([] if a.mock else ["--big"]), tests=[sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"]).items()}
    info = tracks(src, train + test, a.mock, lambda d: c["window"] if d in train else c["test_window"]); note(days=info, classes=c["classes"], weight=X.G)
    lv = {}; cov = Table("coverage_ships.csv"); run("curves", curves, [(src, train, q, a.pairs) for q in (0.999, 0.99)], lambda r: lv.update({r[0]: r[1:]})); g, g99 = lv[0.999][0], lv.get(0.99, [None])[0]; cov.add(cov_rows(src, "training", lv[0.999][1])); note(growth=g, growth_99=g99)
    gaps = [q * MIN for q in a.gaps]; truth, pages, stru, tun = Table("truth_ships.csv"), Table("pages_ships.csv"), Table("structures_ships.csv"), Table("tuning_ships.csv"); both = lambda r: (pages.add(r[0]), stru.add(r[1]))
    run("held", held, [(src, d, g) for d in test], cov.add); run("truth", X.truth_cell, [(src, d, q, g, a.nq, 11) for q in gaps + [MIN] for d in test], truth.add)
    with pool(X.JOBS) as p: tuned, allr = X.tune(src, g, gaps, a.nq, p)
    tun.add(allr); note(tuned={str(k / MIN): v for k, v in tuned.items()}); X.log("tuned", json.dumps(RES["tuned"]))
    run("main", X.cell, [j for q in gaps for j in cells(src, test, q, g, tuned, a.nq, extra=False)], both)
    mid = 30 * MIN if 30 * MIN in gaps else gaps[0]; base = set(X.methods(src, mid)); more = [k for k in X.methods(src, mid, None, True) if k not in base]; few = TREES[:2] + TREES[4:]; pub = []
    J = [("cell", j) for j in cells(src, test, mid, g, tuned, a.nq, extra=True, only=more)] + [("public", dict(growth=g, cfg=dict(c, test=[test[min(3, len(test) - 1)]] * 4), nq=a.nq, minutes=30 if not a.mock else 10))]
    J += [("cell", j) for j in cells(src, test, mid, g99, tuned, a.nq, "level", only=TREES)] if g99 else []
    # one report a minute, the published stream: the first four test days, the first half of the three hours, two trees per process. Every tree takes the
    # share of the interval as its horizon that was best for it at the shortest interval that was tuned.
    low = min(gaps); tuned[MIN] = {n: dict(H=tuned[low][n]["H"] * MIN / low) for n in few}; note(tuned={str(k / MIN): v for k, v in tuned.items()})
    J += [("cell", j) for d in test[:4] for w in (few[:2], few[2:]) for j in cells(src, [d], MIN, g, tuned, a.nq, extra=False, only=w, end=(c["start"] + c["end"]) / 2)]
    J += [("cell", j) for j in cells(src, test, mid, g, tuned, a.nq, "look", only=TREES)]
    run("more", any_, J, lambda r: dict(cell=both, public=pub.extend)[r[0]](r[1]), need=60)
    if pub: X.write_json("public_tree.json", pub)
    share = [np.bincount(np.asarray(X.load(src, d)["cls"]), minlength=len(c["classes"])).tolist() for d in test]; note(reports_per_class=share)
    for n, p in bg.items(): p.wait(); RES.setdefault("checks", {})[n] = dict(code=p.returncode, tail=open(os.path.join(X.OUT, n + ".log")).read()[-600:])


def aircraft(a):
    src = "aircraft"; c = X.CFG[src]; day0 = (2024, 7, 20); test = [(2024, 4, 10), (2024, 10, 10), (2024, 1, 10), (2024, 7, 10)][:2 if a.mock else 4]; c["train"] = [day0, day0]; gaps = [q * MIN for q in a.gaps]
    slow = 0.0
    def get(d):
        nonlocal slow
        t = time.time(); r = X.prepare((src, d, c["window"], a.mock)); slow = max(slow, time.time() - t); return r
    info = [get(day0)]; note(days=info, classes=c["classes"], weight=X.G); lv = {}; run("curves", curves, [(src, [day0], 0.999, a.pairs // 2)], lambda r: lv.update({r[0]: r[1:]})); g = lv[0.999][0]; cov = Table("coverage_aircraft.csv"); cov.add(cov_rows(src, "training", lv[0.999][1])); note(growth=g)
    truth, pages, stru, tun = Table("truth_aircraft.csv"), Table("pages_aircraft.csv"), Table("structures_aircraft.csv"), Table("tuning_aircraft.csv"); both = lambda r: (pages.add(r[0]), stru.add(r[1]))
    with pool(X.JOBS) as p: tuned, allr = X.tune(src, g, gaps, a.nq, p)
    tun.add(allr); note(tuned={str(k / MIN): v for k, v in tuned.items()}); todo = []
    for i, d in enumerate(test):
        if left() < 1.3 * slow + 100: X.log("no time for the day", d); break
        info.append(get(d)); note(days=info); todo.append(d)
        if i == 0: continue                                      # the first two days together: more work at one time
        run("held %d" % i, held, [(src, x, g) for x in todo], cov.add); run("truth %d" % i, X.truth_cell, [(src, x, q, g, a.nq, 11) for q in gaps for x in todo], truth.add)
        run("main %d" % i, X.cell, [y for q in gaps for y in cells(src, todo, q, g, tuned, a.nq, extra=False)], both); todo = []
    if todo: run("held 0", held, [(src, x, g) for x in todo], cov.add); run("truth 0", X.truth_cell, [(src, x, q, g, a.nq, 11) for q in gaps for x in todo], truth.add); run("main 0", X.cell, [y for q in gaps for y in cells(src, todo, q, g, tuned, a.nq, extra=False)], both)


def measure(a):
    src = "ships"; c = X.CFG[src]; train, test = c["train"], c["test"]; gap = a.gaps[0] * MIN; w = (c["start"] - 2.6 * 3600, c["start"] + 2000.0)
    info = tracks(src, train + test, a.mock, lambda d: c["window"] if d in train else w); note(days=info, weight=X.G); lv = {}; run("curves", curves, [(src, train, 0.999, a.pairs)], lambda r: lv.update({r[0]: r[1:]})); g = lv[0.999][0]; note(growth=g)
    with pool(X.JOBS) as p: tuned, allr = X.tune(src, g, [gap], a.nq, p)
    X.write_csv("tuning_time_ships.csv", allr); note(tuned={str(k / MIN): v for k, v in tuned.items()}, load_before=os.getloadavg()); keep = ("rectangle", "rectangle, best path", "shortest side, weighted", "core", "core, weighted", "time buckets", "scan"); rows, st = [], []
    for copies in (1, 4, 8, 2):
        if copies > len(test) or left() < 60: X.log("copies left out", copies); continue
        t = time.time(); m = {k: v for k, v in X.methods(src, gap, tuned[gap]).items() if k in keep}; ev = X.stream(src, test[:copies], gap, g, 31); r, s = X.simulate(src, ev, gap, m, c["start"], c["start"] + 1800.0, 600.0, 200, 31, c["sides"], timing=True)
        tag = dict(source=src, copies=copies, gap_min=gap / MIN); rows += [dict(tag, **q) for q in r]; st += [dict(tag, **q) for q in s]; X.write_csv("time_ships.csv", rows); X.write_csv("structures_time_ships.csv", st); X.log("time", tag, "live", r[-1]["live"], "seconds", round(time.time() - t, 1)); note()
    note(load_after=os.getloadavg())


def probe(a):
    """Reads one day of ships and the beginning of one day of aircraft (both training days) and times the steps."""
    d = (2024, 7, 20); c = X.CFG["ships"]; r = dict(ships=X.prepare(("ships", d, c["window"], a.mock))); note(**r); t = time.time(); _, g, w = curves(("ships", [d], 0.999, 40000)); r["curves_s"] = round(time.time() - t, 1); r["growth"] = g; r["training_share"] = w; note(**r); t = time.time()
    r["tune_cell"] = [X.tune_cell(("ships", 30 * MIN, g, n, dict(H=60.0), 20))[4] for n in ("rectangle", "core")]; r["tune_cell_s"] = round(time.time() - t, 1); note(**r); X.log(json.dumps(r, default=str)[:1500])
    if a.mock: return
    import tarfile, urllib.request, io, itertools
    y, m, q = d; tag = "v%d.%02d.%02d-planes-readsb-prod-0" % d; t = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(S.ADSB_API.format(y=y, m=m, d=q), headers={"User-Agent": "research-notebook"}), timeout=60) as f: r["assets"] = [(z["name"], z["size"]) for z in json.load(f)["assets"]]
    except Exception as e: r["assets"] = repr(e)[:200]
    X.log("aircraft parts", r["assets"]); url = "https://github.com/adsblol/globe_history_%d/releases/download/%s/%s.tar.aa" % (y, tag, tag); names, took, rows, size = [], 0.0, 0, 0; t = time.time()
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-notebook"}), timeout=60) as f, tarfile.open(fileobj=io.BufferedReader(f, 1 << 20), mode="r|") as tar:
        for z in itertools.islice(tar, 1500):
            if z.isfile() and "trace_full" in z.name and z.name.endswith(".json"):
                raw = tar.extractfile(z).read(); size += len(raw); u = time.time(); v = S.read_trace(raw, float(np.datetime64("2024-07-20T00:00:00").astype("datetime64[s]").astype(int)), X.CFG["aircraft"]["window"]); took += time.time() - u; rows += 0 if v is None else len(v); names.append(v is not None)
    r["aircraft"] = dict(files=len(names), with_rows=sum(names), rows=rows, bytes=size, parse_s=round(took, 2), all_s=round(time.time() - t, 1), reader=S.loads.__module__); note(**r); X.log(json.dumps(r["aircraft"]))


if __name__ == "__main__":
    P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); P.add_argument("command", choices=("ships", "aircraft", "time", "probe")); P.add_argument("--minutes", type=float, default=26); P.add_argument("--jobs", type=int, default=0); P.add_argument("--nq", type=int, default=100); P.add_argument("--gaps", default=""); P.add_argument("--mock", action="store_true"); a = P.parse_args()
    LIMIT = 60 * a.minutes; X.JOBS = a.jobs or min(8, len(os.sched_getaffinity(0))); a.pairs = 24000 if a.mock else 400000; a.gaps = [float(q) for q in (a.gaps or dict(ships="30,60,15,5", aircraft="15,5", time="15", probe="30")[a.command]).split(",")]
    os.makedirs(X.OUT, exist_ok=True); os.makedirs(X.WORK, exist_ok=True); os.environ.setdefault("BOXES_BUILD", X.WORK); B.build()
    if a.mock:
        for c in X.CFG.values(): c["start"], c["end"], c["window"], c["test_window"], c["test"] = 15 * 3600.0, 15 * 3600.0 + 1801, (12.5 * 3600, 15.75 * 3600), (12.5 * 3600, 15.75 * 3600), c["test"][:2]
    cpu = [x.split(":")[1].strip() for x in open("/proc/cpuinfo") if x.startswith("model name")]; note(command=" ".join(sys.argv[1:]), engine_sha256=B.build().source_sha256, cpu=cpu[0] if cpu else platform.processor(), threads=os.cpu_count(), jobs=X.JOBS, python=sys.version.split()[0], numpy=np.__version__, mock=a.mock, limit_minutes=a.minutes, load_at_start=os.getloadavg())
    dict(ships=ships, aircraft=aircraft, time=measure, probe=probe)[a.command](a); note(finished=True); X.log("done", RES["seconds"], "s", "errors", len(RES.get("errors", []))); sys.exit(bool(RES.get("errors")))
