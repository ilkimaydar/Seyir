"""Reads the outputs of run_u1.py and prints every fixed reading of PLAN_U1.md. usage: python3 -B summary_u1.py  (writes out/summary.json)"""
import json, os
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out")
SIDES = (2e4, 5e4, 1e5, 2e5)
CORELESS = ("rectangle", "rectangle, best path", "shortest side", "shortest side, weighted")
CORNER = ("corner points", "corner points, best path")
have = {}


def path(n): return os.path.join(OUT, n)


def headline(f):
    """pages per zone, mean over the headline sides, days and checkpoints: one row per (keys, query, method)"""
    d = pd.read_csv(path(f)); d = d[d.side.isin(SIDES) & (d.look == 0)].copy(); d["v"] = d.pages / d.zones
    return d


def draws():
    d = headline("draws_pages.csv"); m = d.groupby(["seed", "query", "method"]).v.mean(); out = []
    for seed in sorted(d.seed.unique()):
        r = dict(seed=int(seed), days=int(d[d.seed == seed].day.nunique()))
        for q in ("certain", "possible"):
            x = m.loc[seed, q]; ours = x["core, weighted"]
            core_less = min(CORELESS, key=lambda k: m.loc[seed, "certain"][k]); corner = min(CORNER, key=lambda k: x[k])
            rect = min(("rectangle", "rectangle, best path"), key=lambda k: x[k])
            r.update({q + "_ours": ours, q + "_corner": x[corner], q + "_corner_over_ours": x[corner] / ours, q + "_rect": x[rect], q + "_ours_over_rect": ours / x[rect],
                      q + "_core_plain": x["core"], q + "_buckets": x["time buckets"]})
            if q == "certain": r.update(coreless=core_less, certain_ours_over_coreless=ours / x[core_less], certain_corner_over_coreless=x[corner] / x[core_less])
        out.append(r)
    have["draws"] = out


def variants():
    d = headline("variants_pages.csv"); m = d.groupby(["query", "method"]).v.mean()
    e = headline("draws_pages.csv"); e = e[e.seed == 21].groupby(["query", "method"]).v.mean()
    have["variants"] = {q: {k: float(v) for k, v in m.loc[q].items()} for q in ("certain", "possible")}
    for q in ("certain", "possible"):
        for k, v in e.loc[q].items(): have["variants"][q]["draws21:" + k] = float(v)


def scale():
    d = pd.read_csv(path("scale_pages.csv")); d = d[d.side.isin(SIDES)].copy()
    for c in ("pages", "miss_0", "miss_50", "miss_500"): d[c] = d[c] / d.zones
    m = d.groupby(["size", "query", "method"])[["pages", "miss_0", "miss_50", "miss_500", "live"]].mean()
    have["scale"] = [dict(size=s, query=q, method=k, **{c: float(v) for c, v in r.items()}) for (s, q, k), r in m.iterrows()]


def formula():
    d = pd.read_csv(path("formula.csv")); d["ratio"] = d.counted_uniform / d.formula
    g = d.groupby(["method", "side", "query"])
    t = g.agg(ratio_min=("ratio", "min"), ratio_max=("ratio", "max"), formula=("formula", "mean"), counted=("counted_uniform", "mean"), objects=("counted_objects", "mean"), zero=("zero_share", "mean"), n=("ratio", "size"))
    have["formula"] = [dict(method=a, side=b, query=c, **{k: float(v) for k, v in r.items()}) for (a, b, c), r in t.iterrows()]
    within = d.ratio.between(0.98, 1.02)
    have["formula_all"] = dict(rows=len(d), within=int(within.sum()), ratio_min=float(d.ratio.min()), ratio_max=float(d.ratio.max()),
                               by_kind={q: dict(rows=int((d["query"] == q).sum()), within=int(within[d["query"] == q].sum()), ratio_min=float(d.ratio[d["query"] == q].min()), ratio_max=float(d.ratio[d["query"] == q].max())) for q in ("certain", "possible")})


def structures():
    d = pd.read_csv(path("scale_structures.csv")); have["scale_structures"] = d.groupby(["size", "method"]).mean(numeric_only=True).reset_index().to_dict("records")


for f in (draws, variants, scale, formula, structures):
    try: f()
    except FileNotFoundError as e: print("not there yet:", e.filename)
json.dump(have, open(path("summary.json"), "w"), indent=1, default=float)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30); pd.set_option("display.max_rows", 500)
for k, v in have.items():
    print("==", k); print(pd.DataFrame(v).to_string() if k != "formula_all" else json.dumps(v, indent=1))
