"""rival.py: the nearest rival, a TPR-tree over the moving corner points of the boxes (plan/PLAN_R1.md). Its entries are those of the core; it groups
the boxes as points in four dimensions (lower and upper side on both axes) by the usual cost, split and reinsertion.

  python3 rival.py pages --minutes 19    ships at 30, 60 and 15 minutes on the eight test days, eight days laid over one another, then aircraft at
                                         15 minutes on four days. Growth curves and settings of the other methods are those of the short set
                                         (stored.json), so tracks, streams, zones and pages are the same; two of the old methods run again as a check.
  python3 rival.py time  --minutes 9     microseconds in memory as in "short.py time", with the rival (run alone)
Option --mock: invented tracks, a rehearsal without network. --part ships|aircraft: only this part.
"""
import argparse, json, os, platform, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "engine")]
import experiment as X
import short as K                                                # pool, tracks, tables and the time limit of the short set

MIN, B = X.MIN, X.B; CORNER = ("corner points", "corner points, best path"); CHECK = ("rectangle", "core, weighted"); SHARP = "core, weighted, sharper test"
STORED = json.load(open(os.path.join(HERE, "stored.json")))
num = lambda d: {int(k): v for k, v in d.items()}


def setting(src): return {float(k) * MIN: v for k, v in STORED[src]["tuned"].items()}


def tune(src, growth, gaps, nq, p):
    """Horizon, as for every tree, and the side of the zones in the cost, the usual one or zero (then the cost is the plain volume), on the training day."""
    J = [(src, g, growth, m, dict(H=h, Q=q), nq) for g in gaps for m in CORNER for h in (0.0, g / 32, g / 16, g / 8, g / 4) for q in (0.0, X.CFG[src]["Q"] * 1.3)]; best, rows = {}, []
    for s, g, m, o, v in p.imap_unordered(X.tune_cell, J, 1):
        rows.append(dict(source=s, gap_min=g / MIN, method=m, pages_per_query=round(v, 4), **o))
        if (g, m) not in best or (v, str(o)) < (best[g, m][0], str(best[g, m][1])): best[g, m] = (v, o)
    return {g: {m: best[g, m][1] for m in CORNER} for g in gaps}, rows


def large(a):
    """Pages with eight days laid over one another, the stream of the timing run, one pass."""
    src = "ships"; c = X.CFG[src]; t = time.time(); m = {k: v for k, v in X.methods(src, a["gap"], a["tuned"], "corner").items() if k in CORNER + CHECK}; ev = X.stream(src, a["days"], a["gap"], a["growth"], 31)
    r, s = X.simulate(src, ev, a["gap"], m, c["start"], c["start"] + 1800.0, 600.0, 200, 31, c["sides"]); tag = dict(source=src, copies=len(a["days"]), gap_min=a["gap"] / MIN); X.log("large", tag, "live", r[-1]["live"], "seconds", round(time.time() - t, 1)); return [dict(tag, **q) for q in r], [dict(tag, **q) for q in s]


def job(j): return j[0], dict(cell=X.cell, large=large)[j[0]](j[1])


def ships(a):
    src = "ships"; c = X.CFG[src]; day0, test = c["train"][1], c["test"]; g = num(STORED[src]["growth"]); gaps = [30 * MIN, 60 * MIN, 15 * MIN]; tuned = setting(src); w = (c["start"] - 2.6 * 3600, c["start"] + 2000.0); far = X.WORK + "_large"
    info = K.tracks(src, [day0] + test, a.mock, lambda d: c["window"] if d == day0 else c["test_window"]); K.note(days=info, growth_ships=STORED[src]["growth"])
    pages, stru, tun, big, bigs = K.Table("pages_corner_ships.csv"), K.Table("structures_corner_ships.csv"), K.Table("tuning_corner_ships.csv"), K.Table("large_corner_ships.csv"), K.Table("structures_large_corner_ships.csv")
    with K.pool(X.JOBS) as p: new, rows = tune(src, g, gaps, a.nq, p)
    tun.add(rows); [tuned[q].update(new[q]) for q in gaps]; K.note(tuned_ships={str(k / MIN): tuned[k] for k in gaps}); X.log("tuned", json.dumps(K.RES["tuned_ships"]))
    take = lambda r: (pages.add(r[1][0]), stru.add(r[1][1])) if r[0] == "cell" else (big.add(r[1][0]), bigs.add(r[1][1]))
    K.run("ships", job, [("cell", q) for z in gaps for q in K.cells(src, test, z, g, tuned, a.nq, extra="corner", only=CHECK + CORNER + ((SHARP,) if z > 15 * MIN else ()))], take)
    X.WORK = far; os.makedirs(far, exist_ok=True)                 # the timing run cut the tracks to another window; the downloaded files are read again
    for f in os.listdir(far[:-6]):
        if ".csv.zst" in f: os.symlink(os.path.join(far[:-6], f), os.path.join(far, f))
    if K.left() > 60: K.note(days_large=K.tracks(src, test, a.mock, lambda d: w)); K.run("large", job, [("large", dict(gap=15 * MIN, growth=g, days=test, tuned=dict(num_time(), **new[15 * MIN])))], take, need=60)
    X.WORK = far[:-6]


def num_time(): return STORED["time"]["tuned"]["15.0"]


def aircraft(a):
    src = "aircraft"; c = X.CFG[src]; day0 = (2024, 7, 20); test = [(2024, 4, 10), (2024, 10, 10), (2024, 1, 10), (2024, 7, 10)][:2 if a.mock else 4]; c["train"] = [day0, day0]; g = num(STORED[src]["growth"]); gap = 15 * MIN; tuned = setting(src); slow = 0.0
    def get(d):
        nonlocal slow
        t = time.time(); r = X.prepare((src, d, c["window"], a.mock)); slow = max(slow, time.time() - t); K.note(days_aircraft=K.RES.get("days_aircraft", []) + [r])
    pages, stru, tun = K.Table("pages_corner_aircraft.csv"), K.Table("structures_corner_aircraft.csv"), K.Table("tuning_corner_aircraft.csv"); get(day0)
    with K.pool(X.JOBS) as p: new, rows = tune(src, g, [gap], a.nq, p)
    tun.add(rows); tuned[gap].update(new[gap]); K.note(tuned_aircraft={"15.0": tuned[gap]}); X.log("tuned", json.dumps(K.RES["tuned_aircraft"])); todo = []
    for i, d in enumerate(test):
        if K.left() < 1.3 * slow + 60: X.log("no time for the day", d); break
        get(d); todo.append(d)
        if i % 2 or i == len(test) - 1: K.run("aircraft %d" % i, job, [("cell", q) for q in K.cells(src, todo, gap, g, tuned, a.nq, extra="corner", only=CHECK + CORNER + (SHARP,))], lambda r: (pages.add(r[1][0]), stru.add(r[1][1]))); todo = []
    if todo: K.run("aircraft last", job, [("cell", q) for q in K.cells(src, todo, gap, g, tuned, a.nq, extra="corner", only=CHECK + CORNER + (SHARP,))], lambda r: (pages.add(r[1][0]), stru.add(r[1][1])))


def pages(a):
    if a.part in ("all", "ships"): ships(a)
    if a.part in ("all", "aircraft") and K.left() > 150: aircraft(a)


def measure(a):
    """short.py time with the rival among the methods: the same days, stream, zones and passes."""
    src = "ships"; c = X.CFG[src]; day0, test = c["train"][1], c["test"]; gap = 15 * MIN; w = (c["start"] - 2.6 * 3600, c["start"] + 2000.0); g = num(STORED[src]["growth"])
    K.note(days=K.tracks(src, [day0] + test, a.mock, lambda d: c["window"] if d == day0 else w))
    with K.pool(X.JOBS) as p: new, rows = tune(src, g, [gap], a.nq, p)
    X.write_csv("tuning_time_corner_ships.csv", rows); tuned = dict(num_time(), **new[gap]); K.note(tuned={"15.0": tuned}, load_before=os.getloadavg()); keep = ("rectangle", "rectangle, best path", "shortest side, weighted", "core", "core, weighted") + CORNER; R, S = [], []
    for copies in (1, 4, 8, 2):
        if copies > len(test) or K.left() < 60: X.log("copies left out", copies); continue
        t = time.time(); m = {k: v for k, v in X.methods(src, gap, tuned, "corner").items() if k in keep}; ev = X.stream(src, test[:copies], gap, g, 31); r, s = X.simulate(src, ev, gap, m, c["start"], c["start"] + 1800.0, 600.0, 200, 31, c["sides"], timing=True)
        tag = dict(source=src, copies=copies, gap_min=gap / MIN); R += [dict(tag, **q) for q in r]; S += [dict(tag, **q) for q in s]; X.write_csv("time_corner_ships.csv", R); X.write_csv("structures_time_corner_ships.csv", S); X.log("time", tag, "live", r[-1]["live"], "seconds", round(time.time() - t, 1)); K.note()
    K.note(load_after=os.getloadavg())


if __name__ == "__main__":
    P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); P.add_argument("command", choices=("pages", "time")); P.add_argument("--minutes", type=float, default=19); P.add_argument("--jobs", type=int, default=0); P.add_argument("--nq", type=int, default=100); P.add_argument("--part", default="all"); P.add_argument("--mock", action="store_true"); a = P.parse_args()
    K.LIMIT = 60 * a.minutes; X.JOBS = a.jobs or min(8, len(os.sched_getaffinity(0))); os.makedirs(X.OUT, exist_ok=True); os.makedirs(X.WORK, exist_ok=True); os.environ.setdefault("BOXES_BUILD", X.WORK); B.build()
    if a.mock:
        for c in X.CFG.values(): c["start"], c["end"], c["window"], c["test_window"], c["test"] = 15 * 3600.0, 15 * 3600.0 + 1801, (12.5 * 3600, 15.75 * 3600), (12.5 * 3600, 15.75 * 3600), c["test"][:2]
    cpu = [x.split(":")[1].strip() for x in open("/proc/cpuinfo") if x.startswith("model name")]; K.note(command=" ".join(sys.argv[1:]), engine_sha256=B.build().source_sha256, cpu=cpu[0] if cpu else platform.processor(), threads=os.cpu_count(), jobs=X.JOBS, python=sys.version.split()[0], numpy=np.__version__, mock=a.mock, limit_minutes=a.minutes, load_at_start=os.getloadavg())
    dict(pages=pages, time=measure)[a.command](a); K.note(finished=True); X.log("done", K.RES["seconds"], "s", "errors", len(K.RES.get("errors", []))); sys.exit(bool(K.RES.get("errors")))
