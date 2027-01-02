"""Every value of numbers_u1.py again, with the csv module alone. usage: recount_u1.recount(have) raises if one value differs."""
import csv, os

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out"); RUNS = os.path.join(HERE, "..", "results", "runs")
HEAD = {20000.0, 50000.0, 100000.0, 200000.0}
PLAIN_TREES = ["rectangle", "rectangle, best path", "shortest side", "shortest side, weighted"]
FOUR = ["corner points", "corner points, best path"]


def table(path):
    with open(path, newline="") as f: return list(csv.DictReader(f))


def mean(x):
    x = list(x); return sum(x) / len(x)


def group(rows, keys, value):
    g = {}
    for r in rows: g.setdefault(tuple(r[k] for k in keys), []).append(value(r))
    return {k: mean(v) for k, v in g.items()}


def recount(have):
    got = {}
    per = lambda r: int(r["pages"]) / int(r["zones"])
    draws = [r for r in table(os.path.join(OUT, "draws_pages.csv")) if float(r["side"]) in HEAD]
    m = group(draws, ("seed", "query", "method"), per); seeds = sorted({k[0] for k in m})
    a = [m[s, "certain", "core, weighted"] / min(m[s, "certain", t] for t in PLAIN_TREES) for s in seeds]
    b = [(m[s, "certain", "core, weighted"] / min(m[s, "certain", t] for t in FOUR) - 1) * 100 for s in seeds]
    c = [(m[s, "possible", "core, weighted"] / min(m[s, "possible", t] for t in PLAIN_TREES[:2]) - 1) * 100 for s in seeds]
    got["draws.n"] = len(seeds)
    d4 = [(m[s, "possible", "core, weighted"] / min(m[s, "possible", t] for t in FOUR) - 1) * 100 for s in seeds]
    for name, x in (("vs_best", a), ("vs_corner", b), ("possible", c), ("possible_vs_corner", d4)): got["draws.%s.low" % name], got["draws.%s.high" % name] = min(x), max(x)
    flat = group(draws, ("query", "method"), per)
    for q in ("certain", "possible"):
        for row, two in (("rectangle family", PLAIN_TREES[:2]), ("side family", PLAIN_TREES[2:]), ("time buckets", ["time buckets"]), ("corner family", FOUR), ("core", ["core"]), ("core, weighted", ["core, weighted"])):
            got["draws.%s.%s" % (q, row)] = min(flat[q, t] for t in two)
    got["draws.plain.more"] = (flat["certain", "core"] / flat["certain", "shortest side, weighted"] - 1) * 100
    upd = group(table(os.path.join(OUT, "draws_structures.csv")), ("method",), lambda r: float(r["reads"]) + float(r["writes"]))
    for row, t in (("core, weighted", "core, weighted"), ("corner", "corner points, best path"), ("rectangle", "rectangle"), ("side", "shortest side, weighted")): got["draws.update_pages." + row] = upd[t,]
    scale = [r for r in table(os.path.join(OUT, "scale_pages.csv")) if float(r["side"]) in HEAD]
    P = {col: group(scale, ("size", "query", "method"), lambda r, col=col: int(r[col]) / int(r["zones"])) for col in ("pages", "miss_50", "miss_500")}
    live = group([r for r in scale if r["method"] == "core, weighted"], ("size",), lambda r: int(r["live"]))
    extra = []
    for short, size in (("one", "one day"), ("four", "four days"), ("c5", "copies 5"), ("c22", "copies 22")):
        got["scale.live." + short] = live[size,]
        for name, t in (("ours", "core, weighted"), ("corner", "corner points, best path"), ("plain", "core"), ("side", "shortest side, weighted"), ("rect", "rectangle")): got["scale.%s.%s" % (short, name)] = P["pages"][size, "certain", t]
        for col, tag in (("pages", "vs"), ("miss_50", "buf50"), ("miss_500", "buf500")):
            got["scale.%s.%s" % (short, tag)] = P[col][size, "certain", "core, weighted"] / min(P[col][size, "certain", "rectangle"], P[col][size, "certain", "shortest side, weighted"])
        extra.append((P["pages"][size, "possible", "core, weighted"] / P["pages"][size, "possible", "rectangle"] - 1) * 100)
        for col, tag in (("miss_50", "corner_buf50"), ("miss_500", "corner_buf500")): got["scale.%s.%s" % (short, tag)] = P[col][size, "certain", "corner points, best path"] / P[col][size, "certain", "core, weighted"]
        got["scale.%s.corner_possible" % short] = P["pages"][size, "possible", "corner points, best path"] / P["pages"][size, "possible", "core, weighted"]
    got["scale.possible.most"], got["scale.possible.least"] = max(extra), min(extra)
    u2 = os.path.join(HERE, "..", "upg2", "out")
    if os.path.exists(os.path.join(u2, "done")):
        R = [r for r in table(os.path.join(u2, "scale_pages.csv")) if float(r["side"]) in HEAD and r["query"] == "certain"]
        T = group(R, ("size", "method"), lambda r: int(r["pages"]) / int(r["zones"]))
        for short, size in (("c5", "copies 5"), ("c22", "copies 22")):
            got["own.%s.ours" % short], got["own.%s.corner" % short] = T[size, "core, weighted"], T[size, "corner points, best path"]
            got["own.%s.vs" % short] = T[size, "core, weighted"] / min(T[size, "rectangle"], T[size, "shortest side, weighted"])
        A = [r for r in table(os.path.join(u2, "scale_pages.csv")) if float(r["side"]) in HEAD and r["query"] == "possible"]
        Q = group(A, ("size", "method"), lambda r: int(r["pages"]) / int(r["zones"]))
        got["own.possible.most"] = max((Q[k, "core, weighted"] / Q[k, "rectangle"] - 1) * 100 for k in ("four days", "copies 5", "copies 22"))
    F = table(os.path.join(OUT, "formula.csv")); q = [float(r["counted_uniform"]) / float(r["formula"]) for r in F]
    got["formula.n"] = len(F); got["formula.within"] = sum(0.98 <= x <= 1.02 for x in q) / len(q); got["formula.off"] = max(abs(x - 1) for x in q) * 100
    h = [r for r in F if r["query"] == "certain" and float(r["side"]) in HEAD]
    for key, col in (("formula.uniform", "formula"), ("formula.objects", "counted_objects")):
        g = group(h, ("method",), lambda r, col=col: float(r[col])); got[key] = g["core, weighted",] / g["rectangle",]
    p = os.path.join(OUT, "formula_se.csv")
    if os.path.exists(p):
        z = [abs(float(r["z"])) for r in table(p)]; got["formula.z"] = max(z); got["formula.z2"] = sum(x <= 2 for x in z) / len(z)
    v = group([r for r in table(os.path.join(OUT, "variants_pages.csv")) if float(r["side"]) in HEAD], ("query", "method"), per)
    over = [x for (q, t), x in v.items() if q == "certain" and (t == "core, weighted" or t.startswith("core, weight "))]
    got["weights.low"], got["weights.high"] = min(over), max(over)
    got["weights.g08.certain"] = v["certain", "core, weight 0.80"]; got["weights.g02.certain"] = v["certain", "core, weighted"]
    got["weights.corner.certain"] = min(m["21", "certain", t] for t in FOUR)
    got["weights.g08.possible"] = (v["possible", "core, weight 0.80"] / v["possible", "core, weighted"] - 1) * 100
    gain = lambda s, g: (1 - have["%s.main.g%d.certain.core, weighted" % (s, g)]["value"] / have["%s.main.g%d.possible.core, weighted" % (s, g)]["value"]) * 100
    got["core.ships.low"] = min(gain("ships", g) for g in (15, 30, 60)); got["core.ships.high"] = max(gain("ships", g) for g in (15, 30, 60)); got["core.aircraft"] = gain("aircraft", 15)
    off = []
    files = [os.path.join(RUNS, f) for f in sorted(os.listdir(RUNS)) if f.startswith("structures_") and f.endswith(".csv")] + [os.path.join(OUT, f) for f in ("scale_structures.csv", "draws_structures.csv")]
    for f in files:
        R = table(f); keys = [k for k in ("part", "gap_min", "size", "copies") if k in R[0]]
        t = group(R, tuple(keys) + ("method",), lambda r: int(r["pages"]))
        for config in {k[:-1] for k in t}:
            here = {k[-1]: x for k, x in t.items() if k[:-1] == config}
            if "rectangle" in here: off += [abs(here[m] / here["rectangle"] - 1) * 100 for m in ("core", "core, weighted", "corner points", "corner points, best path") if m in here]
    got["size.off"] = max(off)
    got["scale.four.saving500"] = (1 - got["scale.four.buf500"]) * 100
    mine = {k[3:] for k in have if k.startswith("up.")}
    assert mine == set(got), ("keys differ", sorted(mine ^ set(got)))
    bad = [(k, have["up." + k]["value"], got[k]) for k in got if abs(have["up." + k]["value"] - got[k]) > 1e-9 * max(1.0, abs(got[k]))]
    assert not bad, bad
    print("upg1: %d values counted a second time, 0 differ" % len(got))
