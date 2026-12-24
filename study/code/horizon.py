"""horizon.py: longer time horizons for every tree (plan/PLAN_R2.md). The horizons tried so far end at a quarter of the report interval, and the shortest
side took this end at 15 and 30 minutes. Here every tree also gets one half, one and two intervals on the same training day; every tree whose choice
changes runs the test days again. Everything else (tracks, streams, zones, seeds, pages, growth curves) is that of the short set.

  python3 horizon.py --minutes 21        ships: training day at 5, 15, 30 and 60 minutes, then the test days of the changed trees, eight days laid over
                                         one another, then aircraft (training day; the test days only if a longer horizon is chosen there)
Option --mock: invented tracks, a rehearsal without network.
"""
import argparse, json, os, platform, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "engine")]
import experiment as X
import short as K
import rival as V

MIN, B = X.MIN, X.B; TREES = K.TREES; CORNER = V.CORNER; OURS, SHARP = "core, weighted", V.SHARP
OLD, NEW = (0.0, 1 / 32, 1 / 16, 1 / 8, 1 / 4), (1 / 2, 1.0, 2.0)
KNOWN = json.load(open(os.path.join(HERE, "stored_r2.json")))
FEW = ("rectangle", "rectangle, best path", "core", OURS)        # the trees that ran at one report a minute


def tune(src, growth, gaps, nq, p, corner_from=15.0):
    """All horizons, old and new, for every tree on the training day; the corner points with both sides of the zone in their cost, as in rival.py.
    Returns the rows, the best old setting and the best of all, by pages rounded to four places, then by the text of the setting."""
    J = [(src, g, growth, m, dict(H=f * g), nq) for g in gaps for m in TREES for f in OLD + NEW] + [(src, g, growth, m, dict(H=f * g, Q=q), nq) for g in gaps if g >= corner_from * MIN for m in CORNER for f in OLD + NEW for q in (0.0, X.CFG[src]["Q"] * 1.3)]
    J.sort(key=lambda j: j[1]); rows, old, best = [], {}, {}
    for s, g, m, o, v in p.imap_unordered(X.tune_cell, J, 1):
        new = o["H"] > g / 4 + 1e-9; v = round(v, 4); rows.append(dict(source=s, gap_min=g / MIN, method=m, pages_per_query=v, new=int(new), **o))
        for d in ([best] if new else [best, old]):
            if (g, m) not in d or (v, str(o)) < (d[g, m][0], str(d[g, m][1])): d[g, m] = (v, o)
    return rows, old, best


def same_as_stored(rows):
    """How many of the old settings give the stored pages on the training day."""
    a = {(g, m, round(h, 4), q): v for g, m, h, q, v in KNOWN["rows"]}; b = {(r["gap_min"], r["method"], round(r["H"], 4), r.get("Q")): r["pages_per_query"] for r in rows if not r["new"]}
    both = set(a) & set(b); return dict(stored=len(a), compared=len(both), equal=sum(a[k] == b[k] for k in both), different=[[*map(str, k), a[k], b[k]] for k in sorted(both, key=str) if a[k] != b[k]][:20])


FORCE = ()                                                       # rehearsals only: trees that are treated as changed
def changed(old, best, g): return [m for m in TREES + CORNER if (g, m) in best and (best[g, m][0] < old[g, m][0] or m in FORCE)]


def large(a):
    src = "ships"; c = X.CFG[src]; t = time.time(); m = {k: v for k, v in X.methods(src, a["gap"], a["tuned"], "corner").items() if k in a["only"]}; ev = X.stream(src, a["days"], a["gap"], a["growth"], 31)
    r, s = X.simulate(src, ev, a["gap"], m, c["start"], c["start"] + 1800.0, 600.0, 200, 31, c["sides"]); tag = dict(source=src, copies=len(a["days"]), gap_min=a["gap"] / MIN); X.log("large", tag, "live", r[-1]["live"], "seconds", round(time.time() - t, 1)); return [dict(tag, **q) for q in r], [dict(tag, **q) for q in s]


def job(j): return j[0], dict(cell=X.cell, large=large)[j[0]](j[1])


def ships(a):
    src = "ships"; c = X.CFG[src]; day0, test = c["train"][1], c["test"]; g = V.num(V.STORED[src]["growth"]); g99 = V.num(KNOWN["growth_99"]); gaps = [q * MIN for q in a.gaps]; tuned = V.setting(src); w = (c["start"] - 2.6 * 3600, c["start"] + 2000.0); far = X.WORK + "_large"
    K.note(days=K.tracks(src, [day0] + test, a.mock, lambda d: c["window"] if d == day0 else c["test_window"]))
    tun, pages, stru, big, bigs = K.Table("tuning_horizon_ships.csv"), K.Table("pages_horizon_ships.csv"), K.Table("structures_horizon_ships.csv"), K.Table("large_horizon_ships.csv"), K.Table("structures_large_horizon_ships.csv")
    with K.pool(X.JOBS) as p: rows, old, best = tune(src, g, gaps, a.nq, p)
    tun.add(rows); ch = {q: changed(old, best, q) for q in gaps}; K.note(same_as_stored=same_as_stored(rows), old={"%g|%s" % (q / MIN, m): v for (q, m), v in old.items()}, best={"%g|%s" % (q / MIN, m): v for (q, m), v in best.items()}, changed={str(q / MIN): v for q, v in ch.items()}); X.log("changed", json.dumps(K.RES["changed"]), "same", json.dumps(K.RES["same_as_stored"])[:300])
    check = {}
    for q in gaps:                                                # settings of the test runs: old choices, new ones for the changed trees; one or two unchanged trees run beside them as a check
        tuned.setdefault(q, {}).update({m: old[q, m][1] for m in TREES + CORNER if (q, m) in old and (a.mock or m in CORNER)}); tuned[q].update({m: best[q, m][1] for m in ch[q]}); check[q] = [m for m in ("rectangle", OURS, "rectangle, best path", "core") if m not in ch[q]][:2]
    if 5 * MIN in gaps: tuned[MIN] = {m: dict(H=tuned[5 * MIN][m]["H"] / 5) for m in FEW}; ch[MIN] = [m for m in ch[5 * MIN] if m in FEW]; check[MIN] = [m for m in FEW if m not in ch[MIN]][:1]
    K.note(tuned_ships={str(q / MIN): tuned[q] for q in tuned}); take = lambda r: (pages.add(r[1][0]), stru.add(r[1][1])) if r[0] == "cell" else (big.add(r[1][0]), bigs.add(r[1][1])); J = []; mid = 30 * MIN; variants = [k for k in X.methods(src, mid, None, True) if k not in X.methods(src, mid)]
    for q in sorted(gaps, key=lambda q: [30, 15, 60, 5].index(q / MIN) if q / MIN in (30, 15, 60, 5) else 9):
        if not ch[q]: continue
        only = ch[q] + check[q] + ((variants if q == mid else []) + ([SHARP] if q >= mid else []) if OURS in ch[q] else []); J += [("cell", z) for z in K.cells(src, test, q, g, tuned, a.nq, extra="corner", only=only)]
        if q == mid: few = [m for m in ch[q] + check[q] if m in TREES]; J += [("cell", z) for part, grow in (("level", g99), ("look", g)) for z in K.cells(src, test, q, grow, tuned, a.nq, part, only=few)] if set(few) - set(check[q]) else []
    if J: K.run("ships", job, J, take)
    if ch.get(MIN): K.run("one minute", job, [("cell", z) for d in test[:4] for m in ch[MIN] + check[MIN] for z in K.cells(src, [d], MIN, g, tuned, a.nq, extra=False, only=[m], end=(c["start"] + c["end"]) / 2)], take, need=120)
    if ch.get(15 * MIN) and K.left() > 90:
        X.WORK = far; os.makedirs(far, exist_ok=True)             # the timing run cut the tracks to another window; the downloaded files are read again
        for f in os.listdir(far[:-6]):
            if ".csv.zst" in f and not os.path.exists(os.path.join(far, f)): os.symlink(os.path.join(far[:-6], f), os.path.join(far, f))
        K.note(days_large=K.tracks(src, test, a.mock, lambda d: w)); K.run("large", job, [("large", dict(gap=15 * MIN, growth=g, days=test, tuned=tuned[15 * MIN], only=[m])) for m in ch[15 * MIN] + check[15 * MIN]], take, need=60); X.WORK = far[:-6]


def aircraft(a):
    """The later runs of aircraft are another draw of the random phases (PLAN_HASH.txt), so all trees run here on one draw and are compared with one another."""
    src = "aircraft"; c = X.CFG[src]; day0 = (2024, 7, 20); test = [(2024, 4, 10), (2024, 10, 10), (2024, 1, 10), (2024, 7, 10)][:2 if a.mock else 4]; c["train"] = [day0, day0]; g = V.num(V.STORED[src]["growth"]); gap = 15 * MIN; tuned = V.setting(src); slow = 0.0
    def get(d):
        nonlocal slow
        t = time.time(); r = X.prepare((src, d, c["window"], a.mock)); slow = max(slow, time.time() - t); K.note(days_aircraft=K.RES.get("days_aircraft", []) + [r])
    get(day0)
    with K.pool(X.JOBS) as p: rows, old, best = tune(src, g, [gap], a.nq, p)
    K.Table("tuning_horizon_aircraft.csv").add(rows); ch = changed(old, best, gap); K.note(old_aircraft={m: v for (q, m), v in old.items()}, best_aircraft={m: v for (q, m), v in best.items()}, changed_aircraft=ch); X.log("aircraft changed", ch)
    if not ch: return
    tuned[gap].update({m: best[gap, m][1] for m in TREES + CORNER}); pages, stru = K.Table("pages_horizon_aircraft.csv"), K.Table("structures_horizon_aircraft.csv")
    for i, d in enumerate(test):
        if K.left() < 1.3 * slow + 60: X.log("no time for the day", d); break
        get(d); K.run("aircraft %d" % i, job, [("cell", q) for w in (TREES[:4], TREES[4:] + CORNER) for q in K.cells(src, [d], gap, g, tuned, a.nq, extra="corner", only=w)], lambda r: (pages.add(r[1][0]), stru.add(r[1][1])))


if __name__ == "__main__":
    P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); P.add_argument("--minutes", type=float, default=21); P.add_argument("--jobs", type=int, default=0); P.add_argument("--nq", type=int, default=100); P.add_argument("--gaps", default="30,15,60,5"); P.add_argument("--part", default="all"); P.add_argument("--mock", action="store_true"); P.add_argument("--force", default=""); a = P.parse_args(); FORCE = tuple(q for q in a.force.split(";") if q) if a.mock else ()
    K.LIMIT = 60 * a.minutes; X.JOBS = a.jobs or min(8, len(os.sched_getaffinity(0))); a.gaps = [float(q) for q in a.gaps.split(",")]; os.makedirs(X.OUT, exist_ok=True); os.makedirs(X.WORK, exist_ok=True); os.environ.setdefault("BOXES_BUILD", X.WORK); B.build()
    if a.mock:
        for c in X.CFG.values(): c["start"], c["end"], c["window"], c["test_window"], c["test"] = 15 * 3600.0, 15 * 3600.0 + 1801, (12.5 * 3600, 15.75 * 3600), (12.5 * 3600, 15.75 * 3600), c["test"][:2]
    cpu = [x.split(":")[1].strip() for x in open("/proc/cpuinfo") if x.startswith("model name")]; K.note(command=" ".join(sys.argv[1:]), engine_sha256=B.build().source_sha256, cpu=cpu[0] if cpu else platform.processor(), threads=os.cpu_count(), jobs=X.JOBS, python=sys.version.split()[0], numpy=np.__version__, mock=a.mock, limit_minutes=a.minutes, load_at_start=os.getloadavg())
    if a.part in ("all", "ships"): ships(a)
    if a.part in ("all", "aircraft") and K.left() > 240: aircraft(a)
    K.note(finished=True); X.log("done", K.RES["seconds"], "s", "errors", len(K.RES.get("errors", []))); sys.exit(bool(K.RES.get("errors")))
