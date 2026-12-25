"""steps.py: longer steps and smaller cells for the time buckets, and the levels of the trees among many ships (plan/PLAN_R3.md). On the training day the
time buckets took the longest step (half a report interval) and the smallest cell of their grid at every interval. Here the steps reach two intervals and
the cells a quarter of the old smallest one; if another setting is best, the test days run again with it. Everything else (tracks, streams, zones,
seeds, pages, growth curves) is that of the stored runs. One old method runs beside as a check and has to repeat the stored pages.

  python3 steps.py ships    --minutes 17    training day at 5, 15, 30 and 60 minutes, the eight test days, then five to eight days laid over one another
                                            at 15 minutes with the height of every tree at every query time
  python3 steps.py aircraft --minutes 16    training day at 15 minutes, then the four test days, on the draw of the report times of rival.py
Option --mock: invented tracks, a rehearsal without network.
"""
import argparse, json, os, platform, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "engine")]
import experiment as X
import short as K
import rival as V

MIN, B = X.MIN, X.B; NAME = "time buckets"; OLD_STEP, NEW_STEP = (1 / 16, 1 / 8, 1 / 4, 1 / 2), (1.0, 2.0)
KNOWN = json.load(open(os.path.join(HERE, "stored_r3.json")))
LEVELS = ("rectangle", "core", "core, weighted") + V.CORNER; CORNER_15 = {m: dict(H=0.0, Q=6500.0) for m in V.CORNER}      # the settings of the timing run CP4-R1t (runs/result_corner_time.json)


def tune(src, growth, gaps, nq, p):
    """All steps and cells, old and new, on the training day. Returns the rows, the best old setting and the best of all, by pages rounded to four
    places, then by the text of the setting, as in experiment.tune."""
    old = X.CFG[src]["cells"]; cells = [q * 1.3 for q in [min(old) / 4, min(old) / 2] + old]; J = [(src, g, growth, NAME, dict(dt=f * g, cell=q), nq) for g in gaps for f in OLD_STEP + NEW_STEP for q in cells]
    J.sort(key=lambda j: j[1]); rows, first, best = [], {}, {}
    for s, g, m, o, v in p.imap_unordered(X.tune_cell, J, 1):
        new = o["dt"] > g / 2 + 1e-9 or o["cell"] < min(old) * 1.3 - 1e-9; v = round(v, 4); rows.append(dict(source=s, gap_min=g / MIN, method=m, pages_per_query=v, new=int(new), **o))
        for d in ([best] if new else [best, first]):
            if g not in d or (v, str(o)) < (d[g][0], str(d[g][1])): d[g] = (v, o)
    a = {(s, g, round(t, 4), round(q, 4)): v for s, g, t, q, v in KNOWN["rows"] if s == src}; b = {(r["source"], r["gap_min"], round(r["dt"], 4), round(r["cell"], 4)): r["pages_per_query"] for r in rows if not r["new"]}; both = set(a) & set(b)
    return rows, first, best, dict(compared=len(both), equal=sum(a[k] == b[k] for k in both), different=[[*map(str, k), a[k], b[k]] for k in sorted(both) if a[k] != b[k]][:20])


def settings(src, gaps, growth, a):
    with K.pool(X.JOBS) as p: rows, first, best, same = tune(src, growth, gaps, a.nq, p)
    K.Table("tuning_steps_%s.csv" % src).add(rows); changed = [g for g in gaps if best[g][0] < first[g][0]]; K.note(**{"same_as_stored_" + src: same, "old_" + src: {str(g / MIN): v for g, v in first.items()}, "best_" + src: {str(g / MIN): v for g, v in best.items()}, "changed_" + src: [g / MIN for g in changed]}); X.log(src, "changed", [g / MIN for g in changed], "same", json.dumps(same)[:300]); return changed, best


def levels(a):
    """The stream of the timing run with the state of every tree at every query time: one tree, one number of days."""
    src = "ships"; c = X.CFG[src]; t = time.time(); m = {k: v for k, v in X.methods(src, a["gap"], a["tuned"], "corner").items() if k == a["only"]}; ev = X.stream(src, a["days"], a["gap"], a["growth"], 31); state = []; one = B.Index.query

    def query(self, kind, zones, t):                              # the state is written down at the first question of each query time
        if not state or state[-1][0] != t: q = self.stats(); state.append((t, q["height"], q["pages"], q["leaves"], q["objects"]))
        return one(self, kind, zones, t)
    B.Index.query = query
    try: r, s = X.simulate(src, ev, a["gap"], m, c["start"], c["start"] + 1800.0, 600.0, 200, 31, c["sides"], check=False)
    finally: B.Index.query = one
    tag = dict(source=src, copies=len(a["days"]), gap_min=a["gap"] / MIN); X.log("levels", tag, a["only"], "live", r[-1]["live"], "heights", [q[1] for q in state], "seconds", round(time.time() - t, 1))
    return [dict(tag, **q) for q in r], [dict(tag, method=a["only"], cp=i + 1, height=q[1], pages=q[2], leaves=q[3], objects=q[4]) for i, q in enumerate(state)]


def job(j): return j[0], dict(cell=X.cell, levels=levels)[j[0]](j[1])


def ships(a):
    src = "ships"; c = X.CFG[src]; day0, test = c["train"][1], c["test"]; g = V.num(V.STORED[src]["growth"]); gaps = [q * MIN for q in (5, 15, 30, 60)]; tuned = V.setting(src); w = (c["start"] - 2.6 * 3600, c["start"] + 2000.0); far = X.WORK + "_large"
    K.note(days=K.tracks(src, [day0] + test, a.mock, lambda d: c["window"] if d == day0 else c["test_window"]))
    ch, best = settings(src, gaps, g, a); pages, stru, big, lev = K.Table("pages_steps_ships.csv"), K.Table("structures_steps_ships.csv"), K.Table("large_levels_ships.csv"), K.Table("levels_ships.csv")
    for q in ch: tuned[q][NAME] = best[q][1]
    take = lambda r: (pages.add(r[1][0]), stru.add(r[1][1])) if r[0] == "cell" else (big.add(r[1][0]), lev.add(r[1][1]))
    if ch: K.run("ships", job, [("cell", z) for q in sorted(ch, reverse=True) for z in K.cells(src, test, q, g, tuned, a.nq, extra=False, only=("rectangle", NAME))], take)
    X.WORK = far; os.makedirs(far, exist_ok=True)                 # the timing run cut the tracks to another window; the downloaded files are read again
    for f in os.listdir(far[:-6]):
        if ".csv.zst" in f and not os.path.exists(os.path.join(far, f)): os.symlink(os.path.join(far[:-6], f), os.path.join(far, f))
    if K.left() > 90: K.note(days_large=K.tracks(src, test, a.mock, lambda d: w)); K.run("levels", job, [("levels", dict(gap=15 * MIN, growth=g, days=test[:n], tuned=dict(V.num_time(), **CORNER_15), only=m)) for n in ((8, 7, 6, 5) if not a.mock else (2,)) for m in LEVELS], take, need=60)
    X.WORK = far[:-6]


def aircraft(a):
    src = "aircraft"; c = X.CFG[src]; day0 = (2024, 7, 20); test = [(2024, 4, 10), (2024, 10, 10), (2024, 1, 10), (2024, 7, 10)][:2 if a.mock else 4]; c["train"] = [day0, day0]; g = V.num(V.STORED[src]["growth"]); gap = 15 * MIN; tuned = V.setting(src); slow = 0.0
    def get(d):
        nonlocal slow
        t = time.time(); r = X.prepare((src, d, c["window"], a.mock)); slow = max(slow, time.time() - t); K.note(days_aircraft=K.RES.get("days_aircraft", []) + [r])
    get(day0); ch, best = settings(src, [gap], g, a)
    if not ch: return
    tuned[gap][NAME] = best[gap][1]; pages, stru = K.Table("pages_steps_aircraft.csv"), K.Table("structures_steps_aircraft.csv")
    for i, d in enumerate(test):
        if K.left() < 1.3 * slow + 60: X.log("no time for the day", d); break
        get(d); K.run("aircraft %d" % i, job, [("cell", q) for m in ("rectangle", "core, weighted", NAME) for q in K.cells(src, [d], gap, g, tuned, a.nq, extra=False, only=(m,))], lambda r: (pages.add(r[1][0]), stru.add(r[1][1])))


if __name__ == "__main__":
    P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); P.add_argument("command", choices=("ships", "aircraft")); P.add_argument("--minutes", type=float, default=17); P.add_argument("--jobs", type=int, default=0); P.add_argument("--nq", type=int, default=100); P.add_argument("--mock", action="store_true"); a = P.parse_args()
    K.LIMIT = 60 * a.minutes; X.JOBS = a.jobs or min(8, len(os.sched_getaffinity(0))); os.makedirs(X.OUT, exist_ok=True); os.makedirs(X.WORK, exist_ok=True); os.environ.setdefault("BOXES_BUILD", X.WORK); B.build()
    if a.mock:
        for c in X.CFG.values(): c["start"], c["end"], c["window"], c["test_window"], c["test"] = 15 * 3600.0, 15 * 3600.0 + 1801, (12.5 * 3600, 15.75 * 3600), (12.5 * 3600, 15.75 * 3600), c["test"][:2]
    cpu = [x.split(":")[1].strip() for x in open("/proc/cpuinfo") if x.startswith("model name")]; K.note(command=" ".join(sys.argv[1:]), engine_sha256=B.build().source_sha256, cpu=cpu[0] if cpu else platform.processor(), threads=os.cpu_count(), jobs=X.JOBS, python=sys.version.split()[0], numpy=np.__version__, mock=a.mock, limit_minutes=a.minutes, load_at_start=os.getloadavg())
    dict(ships=ships, aircraft=aircraft)[a.command](a); K.note(finished=True); X.log("done", K.RES["seconds"], "s", "errors", len(K.RES.get("errors", []))); sys.exit(bool(K.RES.get("errors")))
