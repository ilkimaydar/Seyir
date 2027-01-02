"""The numbers of the later aircraft runs (PLAN_U1.md, ../upg2/PLAN_U2.md) that we state, and the rows behind drawn points, from the outputs in out/ and the
stored numbers of the earlier runs. ../later_check.py calls numbers(have); rows(folder) writes the rows; recount_u1.py computes the same values again without this program or pandas."""
import hashlib, os
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out"); RUNS = os.path.join(HERE, "..", "results", "runs")
SIDES = (2e4, 5e4, 1e5, 2e5)                                                   # the headline zone sides for aircraft
CORELESS = ("rectangle", "rectangle, best path", "shortest side", "shortest side, weighted")
CORNER = ("corner points", "corner points, best path")
SIZES = (("one", "one day"), ("four", "four days"), ("c5", "copies 5"), ("c22", "copies 22"))
OURS = "core, weighted"


TABLE_ROWS = (("rectangle family", ("rectangle", "rectangle, best path")), ("side family", ("shortest side", "shortest side, weighted")),
              ("time buckets", ("time buckets",)), ("corner family", CORNER), ("core", ("core",)), ("core, weighted", (OURS,)))
CORED = ("core", OURS) + CORNER


def structure_files():
    return sorted(os.path.join(RUNS, f) for f in os.listdir(RUNS) if f.startswith("structures_") and f.endswith(".csv")) + [os.path.join(OUT, f) for f in ("scale_structures.csv", "draws_structures.csv")]


def read(name, sides=SIDES):
    d = pd.read_csv(os.path.join(OUT, name)); return d[d.side.isin(sides)] if sides else d


def numbers(have):
    new = {}
    code = hashlib.sha256(open(os.path.join(HERE, "run_u1.py"), "rb").read()).hexdigest()[:16]

    def put(key, value, round_, unit, source): new["up." + key] = dict(value=value, round=round_, unit=unit, source="../upg1/out/" + source if source.endswith(".csv") and not source.startswith("../") else source, code=code)

    # ---- draws of the report times
    d = read("draws_pages.csv"); d = d.assign(v=d.pages / d.zones); m = d.groupby(["seed", "query", "method"]).v.mean()
    best, corner, poss = [], [], []
    for s in sorted(d.seed.unique()):
        c, p = m.loc[s, "certain"], m.loc[s, "possible"]
        best.append(c[OURS] / min(c[k] for k in CORELESS)); corner.append(100 * (c[OURS] / min(c[k] for k in CORNER) - 1))
        poss.append(100 * (p[OURS] / min(p["rectangle"], p["rectangle, best path"]) - 1))
    src = "draws_pages.csv"
    put("draws.n", int(d.seed.nunique()), ",d", "draws", src)
    pcorner = []
    for s in sorted(d.seed.unique()):
        p = m.loc[s, "possible"]; pcorner.append(100 * (p[OURS] / min(p[k] for k in CORNER) - 1))
    # aircraft page counts: means over the five draws; a row with two insertions shows the better one of each column
    g = d.groupby(["query", "method"]).v.mean()
    for q in ("certain", "possible"):
        for row, two in TABLE_ROWS: put("draws.%s.%s" % (q, row), float(min(g[q, k] for k in two)), ".1f", "pages", src)
    # the plain core against the shortest side with our insertion, five-draw means
    put("draws.plain.more", float(100 * (g["certain", "core"] / g["certain", "shortest side, weighted"] - 1)), ".0f", "percent", src)
    # pages read and written per update in the same draws (reads plus writes, mean over days and draws)
    u = read("draws_structures.csv", None); u = (u.reads + u.writes).groupby(u.method).mean()
    for row, k in (("core, weighted", OURS), ("corner", "corner points, best path"), ("rectangle", "rectangle"), ("side", "shortest side, weighted")):
        put("draws.update_pages.%s" % row, float(u[k]), ".1f", "pages", "draws_structures.csv")
    for key, x, r, u in (("draws.vs_best", best, "pct0", "ratio"), ("draws.vs_corner", corner, ".0f", "percent"), ("draws.possible", poss, ".0f", "percent"), ("draws.possible_vs_corner", pcorner, ".0f", "percent")):
        put(key + ".low", min(x), r, u, src); put(key + ".high", max(x), r, u, src)
    # ---- larger sets and a buffer
    d = read("scale_pages.csv"); src = "scale_pages.csv"
    for c in ("pages", "miss_0", "miss_50", "miss_500"): d[c] = d[c] / d.zones
    possible = []
    for short, label in SIZES:
        x = d[d["size"] == label]
        put("scale.live.%s" % short, float(x[x.method == OURS].live.mean()), ",d", "objects", src)
        g = x.groupby(["query", "method"])[["pages", "miss_50", "miss_500"]].mean(); c = g.loc["certain"]
        for name, q in (("ours", OURS), ("corner", "corner points, best path"), ("plain", "core"), ("side", "shortest side, weighted"), ("rect", "rectangle")):
            put("scale.%s.%s" % (short, name), float(c.pages[q]), ".1f", "pages", src)
        for col, tag in (("pages", "vs"), ("miss_50", "buf50"), ("miss_500", "buf500")):
            put("scale.%s.%s" % (short, tag), float(c[col][OURS] / min(c[col]["rectangle"], c[col]["shortest side, weighted"])), "pct0", "ratio", src)
        possible.append(100 * (g.loc["possible"].pages[OURS] / g.loc["possible"].pages["rectangle"] - 1))
        # the corner points against ours: misses with each buffer (certain answers) and pages for possible answers, as ratios (below 1: fewer than ours)
        for col, tag in (("miss_50", "corner_buf50"), ("miss_500", "corner_buf500")): put("scale.%s.%s" % (short, tag), float(c[col]["corner points, best path"] / c[col][OURS]), ".2f", "ratio", src)
        put("scale.%s.corner_possible" % short, float(g.loc["possible"].pages["corner points, best path"] / g.loc["possible"].pages[OURS]), ".2f", "ratio", src)
    put("scale.possible.most", float(max(possible)), ".0f", "percent", src)
    put("scale.possible.least", float(min(possible)), ".0f", "percent", src)
    # ---- plan U2 (../upg2/PLAN_U2.md): the larger sets again, every copy with its own report times; read only once the run is complete
    u2 = os.path.join(HERE, "..", "upg2", "out")
    if os.path.exists(os.path.join(u2, "done")):
        o = pd.read_csv(os.path.join(u2, "scale_pages.csv")); o = o[o.side.isin(SIDES) & (o["query"] == "certain")]; o = o.assign(v=o.pages / o.zones)
        for short, label in (("c5", "copies 5"), ("c22", "copies 22")):
            g = o[o["size"] == label].groupby("method").v.mean(); src2 = "../upg2/out/scale_pages.csv"
            put("own.%s.vs" % short, float(g[OURS] / min(g["rectangle"], g["shortest side, weighted"])), "pct0", "ratio", src2)
            put("own.%s.ours" % short, float(g[OURS]), ".1f", "pages", src2); put("own.%s.corner" % short, float(g["corner points, best path"]), ".1f", "pages", src2)
        a = pd.read_csv(os.path.join(u2, "scale_pages.csv")); a = a[a.side.isin(SIDES)]; a = a.assign(v=a.pages / a.zones); ga = a.groupby(["size", "query", "method"]).v.mean()
        put("own.possible.most", float(max(100 * (ga[k, "possible", OURS] / ga[k, "possible", "rectangle"] - 1) for k in ("four days", "copies 5", "copies 22"))), ".0f", "percent", "../upg2/out/scale_pages.csv")
    # ---- the formula against counted pages
    f = read("formula.csv", None); src = "formula.csv"; r = f.counted_uniform / f.formula
    put("formula.n", int(len(f)), ",d", "comparisons", src)
    put("formula.within", float(r.between(0.98, 1.02).mean()), "pct0", "share", src)
    put("formula.off", float(100 * (r - 1).abs().max()), ".1f", "percent", src)
    h = f[(f["query"] == "certain") & f.side.isin(SIDES)]; g = h.groupby("method")[["formula", "counted_uniform", "counted_objects"]].mean()
    put("formula.uniform", float(g.formula[OURS] / g.formula["rectangle"]), ".2f", "ratio", src)
    put("formula.objects", float(g.counted_objects[OURS] / g.counted_objects["rectangle"]), ".2f", "ratio", src)
    p = os.path.join(OUT, "formula_se.csv")
    if os.path.exists(p):
        z = pd.read_csv(p).z.abs(); put("formula.z", float(z.max()), ".1f", "standard errors", "formula_se.csv"); put("formula.z2", float((z <= 2).mean()), "pct0", "share", "formula_se.csv")
    # ---- aircraft variants (draw 21 of this run)
    v = read("variants_pages.csv"); v = v.assign(x=v.pages / v.zones); m = v.groupby(["query", "method"]).x.mean(); src = "variants_pages.csv"
    e = read("draws_pages.csv"); e = e[e.seed == 21]; e = e.assign(x=e.pages / e.zones).groupby(["query", "method"]).x.mean()
    w = [float(m.loc["certain", k]) for k in m.loc["certain"].index if k == OURS or k.startswith("core, weight ")]
    put("weights.low", min(w), ".1f", "pages", src); put("weights.high", max(w), ".1f", "pages", src)
    put("weights.g08.certain", float(m.loc["certain", "core, weight 0.80"]), ".1f", "pages", src)
    put("weights.g02.certain", float(m.loc["certain", OURS]), ".1f", "pages", src)
    put("weights.corner.certain", float(min(e.loc["certain", k] for k in CORNER)), ".1f", "pages", "draws_pages.csv")
    put("weights.g08.possible", float(100 * (m.loc["possible", "core, weight 0.80"] / m.loc["possible", OURS] - 1)), ".0f", "percent", src)
    # ---- the same tree searched without its cores reads for certain answers what it reads for possible ones (stored numbers of the earlier runs)
    one = lambda s, g, fam: 100 * (1 - have["%s.main.g%d.certain.%s" % (s, g, fam)]["value"] / have["%s.main.g%d.possible.%s" % (s, g, fam)]["value"])
    ships = [one("ships", g, OURS) for g in (15, 30, 60)]
    put("core.ships.low", min(ships), ".0f", "percent", "../runs/pages_ships.csv"); put("core.ships.high", max(ships), ".0f", "percent", "../runs/pages_ships.csv")
    put("core.aircraft", one("aircraft", 15, OURS), ".0f", "percent", "../runs/pages_aircraft.csv")
    # ---- size of the index: all pages, cored trees against the enclosing rectangle, every stored structure of the runs (means over days and checkpoints)
    diff = []
    for f in structure_files():
        t = pd.read_csv(f); keys = [k for k in ("part", "gap_min", "size", "copies") if k in t.columns]
        t = t.groupby(keys + ["method"]).pages.mean() if keys else t.groupby("method").pages.mean()
        for _, x in (t.reset_index().groupby(keys) if keys else [((), t.reset_index())]):
            x = dict(zip(x.method, x.pages))
            if "rectangle" in x: diff += [100 * abs(x[k] / x["rectangle"] - 1) for k in CORED if k in x]
    put("size.off", float(max(diff)), ".0f", "percent", "../upg1/out/scale_structures.csv")
    # ---- the saving with the 500-page buffer on the four recorded days, in percent fewer pages missed
    put("scale.four.saving500", 100 * (1 - new["up.scale.four.buf500"]["value"]), ".0f", "percent", "scale_pages.csv")
    have.update(new); return have


def rows(folder):
    """results/scale_rows.csv: one line per size, checkpoint, zone side, kind of question and method, per query."""
    d = read("scale_pages.csv", None); live = d[d.method == OURS].groupby("size").live.mean()
    names = {"rectangle": "Enclosing rectangle", "shortest side, weighted": "Shortest side", "core": "Core, plain", OURS: "Core, weighted", "corner points, best path": "Corner points"}
    out = pd.DataFrame(dict(size=d["size"], cp=d.cp, aircraft_k=d["size"].map(live) / 1000, side_km=d.side / 1000, used=d.side.isin(SIDES).astype(int), query=d["query"], method=d.method.map(names),
                            pages=d.pages / d.zones, miss50=d.miss_50 / d.zones, miss500=d.miss_500 / d.zones))
    out.to_csv(os.path.join(folder, "scale_rows.csv"), index=False); print("results/scale_rows.csv", len(out), "rows")
    # aircraft page counts: every row of the five draws under one name per family of trees, with the insertion that is better there
    d = read("draws_pages.csv", None); used = d[d.side.isin(SIDES)]; g = used.assign(v=used.pages / used.zones).groupby(["query", "method"]).v.mean()
    printed = {"rectangle family": "Enclosing rectangle", "side family": "Shortest side", "time buckets": "Time buckets", "corner family": "Corner points", "core": "Core, plain", "core, weighted": "Core, weighted"}
    parts = []
    for q in ("certain", "possible"):
        for row, two in TABLE_ROWS:
            k = min(two, key=lambda k: g[q, k]); x = d[(d["query"] == q) & (d.method == k)]
            parts.append(pd.DataFrame(dict(seed=x.seed, day=x.day, cp=x.cp, side_km=x.side / 1000, used=x.side.isin(SIDES).astype(int), query=q, method=printed[row], pages=x.pages / x.zones)))
    out = pd.concat(parts); out.to_csv(os.path.join(folder, "draw_rows.csv"), index=False); print("results/draw_rows.csv", len(out), "rows")
