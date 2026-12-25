"""analyse.py: numbers, tables and figure data of the manuscript from the CSV files of the runs. Written before the runs (see PLAN.md).
Second version, 2026-12-24, also before any run: it takes the short set (addendum S), in which a time limit may cut off days or report gaps.
Only days with all methods count, and a hypothesis is judged only if all its gaps are there. Third version, 2026-12-24T09:06Z, before any run
of the short set was back: a day that lacks only a variant of the core stays, the variants are compared with our tree on their own days, and a part with
fewer days than addendum S asks for is not reported. Fourth version, 2026-12-24, after the report of a blind reader and PLAN_R1.md, before the runs CP4-R1 were
back: the rival over corner points (files *_corner_*.csv; the two old methods in them must equal the stored rows, or the program stops), the best rival
in the speed zones and in every size of zone by itself, certain answers per query, and the pages with several days laid over one another. All
numbers of the third version stay as they are. Fifth version, after the timing run CP4-R1t was back and before CP4-R1: the times of that session (files
time_corner_ships.csv, structures_time_corner_ships.csv; keys trees.*), in which all trees were measured again together with the new rival. H5 is still
judged by the session of the short set. Sixth version, after CP4-R1 was back: its aircraft are a second draw of the random phases (the parallel reader had
numbered the objects in the order in which its processes delivered them), so its rows stay apart (keys aircraft.again.*) and are only compared with one another.
Seventh version, for PLAN_R2.md and before CP4-R2 was back: a tree that took a longer time horizon has new rows (*_horizon_ships.csv); they replace its old ones.
Eighth version, for PLAN_R3.md and before CP4-R3 was back: the same for the time buckets, which got longer steps and smaller cells (*_steps_*.csv). Their aircraft
belong to the second draw of the report times and stand with the rows of the corner points (keys aircraft.again.*).

  python3 analyse.py RUNS OUT [LEAST]
                                   RUNS holds pages_*.csv, structures_*.csv, tuning_*.csv, truth_*.csv, coverage_*.csv, time_*.csv,
                                   structures_time_*.csv; OUT gets numbers.json (every printed number by key), tables and curves as CSV,
                                   and hypotheses.csv with PASS or FAIL. LEAST: another number of days that a part needs, for rehearsals.
Unit of the resampling is the day, then the quarter of an hour within the day; 10,000 resamples; intervals are percentile intervals.
"""
import csv, functools, hashlib, json, os, sys
import numpy as np

OURS, PLAIN = "core, weighted", "core"
RECT = ("rectangle", "rectangle, best path"); RIVALS = RECT + ("shortest side", "shortest side, weighted")
CORNER = ("corner points", "corner points, best path"); SHARP = "core, weighted, sharper test"      # PLAN_R1.md: a TPR-tree over the moving corner points; our tree with one more test
EIGHT = RIVALS + (PLAIN, OURS, "time buckets", "scan")           # the methods of the main test; every other name is a variant of the core, run last and at one interval
LEAST = dict(ships=4, aircraft=2)                                # days that a part needs (addendum S, section 3)
SIDES = dict(ships=(1e3, 2e3, 5e3, 1e4, 2e4), aircraft=(2e4, 5e4, 1e5, 2e5))
B, SEED = 10000, 20261224


def read(path):
    if not os.path.exists(path): return []
    with open(path, newline="") as f: rows = list(csv.DictReader(f))
    for r in rows:
        for k, v in r.items():
            try: r[k] = float(v)
            except (TypeError, ValueError): pass
    return rows


def whole_days(rows, least=None):
    """Rows of the days on which every method of the same part, gap and look-ahead has all its queries; the time limit of a run may cut others off.
    The variants do not decide about a day. A part with fewer whole days than LEAST goes out (least: another limit, for rehearsals)."""
    n, m, keep = {}, {}, set()
    for r in rows:
        if r["method"] in EIGHT: k = (r["source"], r["part"], r["gap_min"], r["look"]); n.setdefault(k, set()).add((r["day"], r["method"])); m.setdefault(k, set()).add(r["method"])
    for k, c in n.items():
        d = [x for x in {q[0] for q in c} if all((x, y) in c for y in m[k])]
        if len(d) >= (LEAST[k[0]] if least is None else least): keep |= {(*k, x) for x in d}
    return [r for r in rows if (r["source"], r["part"], r["gap_min"], r["look"], r["day"]) in keep]


def joined(P, Q, name):
    """Rows of the stored run and the new methods of the later one. Every method that ran in both must have the same answers and the same pages."""
    key = lambda r: tuple(r.get(k, "") for k in ("part", "copies", "day", "gap_min", "cp", "side", "look", "query", "method")); old = {key(r): (r["zones"], r["answers"], r["pages"], r["live"]) for r in P}; twice = [r for r in Q if r["method"] in EIGHT]
    bad = [key(r) for r in twice if old.get(key(r)) != (r["zones"], r["answers"], r["pages"], r["live"])]; ask = {key(dict(r, method=OURS)): r["answers"] for r in P if r["method"] == OURS}; bad += [key(r) for r in Q if ask.get(key(dict(r, method=OURS))) != r["answers"]]
    if bad or not twice: raise SystemExit("%s: %d rows differ from the stored run, for example %s" % (name, len(bad), bad[:2]))
    print(name, len(twice), "rows of the old methods are equal to the stored ones,", len(Q) - len(twice), "rows are new"); return P + [r for r in Q if r["method"] not in EIGHT]


TREES = RIVALS + (PLAIN, OURS) + CORNER
def moved(runs):
    """PLAN_R2.md: the trees that chose a longer horizon on the training day, by report interval. At one minute every tree has the share of five minutes."""
    p = os.path.join(runs, "result_horizon.json"); c = {float(k): list(v) for k, v in json.load(open(p))["changed"].items()} if os.path.exists(p) else {}
    if 5.0 in c: c[1.0] = [m for m in c[5.0] if m in RECT + (PLAIN, OURS)]
    return c


def renewed(P, H, change, name, count=("zones", "answers", "pages", "live")):
    """The rows of a tree with a longer horizon take the place of its old ones; variants of our tree follow our tree. The unchanged trees of the run must
    repeat the stored rows, every tree must give the stored answers, and no old row of a changed tree may stay."""
    if not H: return P
    key = lambda r: tuple(r.get(k, "") for k in ("part", "copies", "day", "gap_min", "cp", "side", "look", "query", "method")); val = lambda r: tuple(r[k] for k in count if k in r); old = {key(r): val(r) for r in P}
    is_new = lambda r: r["method"] in change.get(r["gap_min"], ()) or (r["method"] not in TREES and OURS in change.get(r["gap_min"], ())); N = [r for r in H if is_new(r)]; ask = {key(r)[:-1]: r["answers"] for r in P if "answers" in r}
    bad = [key(r) for r in H if key(r) not in old or (not is_new(r) and old[key(r)] != val(r)) or ("answers" in r and ask[key(r)[:-1]] != r["answers"])]; put = {key(r) for r in N}; group = {(k[0], k[1], k[3], k[-1]) for k in put}; miss = [k for k in old if (k[0], k[1], k[3], k[-1]) in group and k not in put]
    if bad or miss: raise SystemExit("%s: %d rows differ from the stored run, %d old rows without a new one, for example %s" % (name, len(bad), len(miss), (bad + miss)[:2]))
    print(name, len(H) - len(N), "rows of unchanged trees are equal to the stored ones,", len(N), "rows are new:", sorted({(r["gap_min"], r["method"]) for r in N})); return [r for r in P if key(r) not in put] + N


BUCKETS = "time buckets"
def stepped(runs, src):
    """PLAN_R3.md: the intervals at which the time buckets took a longer step or a smaller cell on the training day."""
    p = os.path.join(runs, "result_steps%s.json" % ("" if src == "ships" else "_" + src)); return {float(g): [BUCKETS] for g in json.load(open(p)).get("changed_" + src, [])} if os.path.exists(p) else {}


def beside(Q, N, name):
    """The time buckets of a later run on the same draw of the report times: its other methods must repeat the rows of that draw, all answers must agree."""
    if not N: return Q
    key = lambda r: tuple(r[k] for k in ("part", "day", "gap_min", "cp", "side", "look", "query", "method")); val = lambda r: tuple(r[k] for k in ("zones", "answers", "pages", "live")); old = {key(r): val(r) for r in Q}; ask = {key(r)[:-1]: r["answers"] for r in Q}
    bad = [key(r) for r in N if ask.get(key(r)[:-1]) != r["answers"] or (r["method"] != BUCKETS and old.get(key(r)) != val(r))]; new = [r for r in N if r["method"] == BUCKETS]
    if bad or len({r["day"] for r in new}) != len({r["day"] for r in Q}): raise SystemExit("%s: %d rows differ from the stored draw, for example %s, or a day is missing" % (name, len(bad), bad[:2]))
    print(name, len(N) - len(new), "rows of old methods are equal to the stored ones,", len(new), "rows are new"); return Q + new


def grid(rows, sides, **want):
    """Mean over the zone sides of pages per zone, as {method: {(day, cp): value}}."""
    acc = {}
    for r in rows:
        if r["side"] in sides and all(r.get(k) == v for k, v in want.items()): acc.setdefault(r["method"], {}).setdefault((r["day"], r["cp"]), []).append(r["pages"] / r["zones"])
    return {m: {k: float(np.mean(v)) for k, v in d.items()} for m, d in acc.items()}


@functools.lru_cache(maxsize=8)
def draws(keys):
    """Resampled weights: rows of counts per (day, cp), days drawn first, then the checkpoints of each drawn day. With fewer than four days the
    days stay and only their checkpoints are drawn."""
    rng = np.random.default_rng(SEED); days = sorted({k[0] for k in keys}); at = {d: [i for i, k in enumerate(keys) if k[0] == d] for d in days}; W = np.zeros((B, len(keys)), np.int32)
    for b in range(B):
        for d in rng.choice(len(days), len(days)) if len(days) > 3 else range(len(days)): i = at[days[d]]; np.add.at(W[b], rng.choice(i, len(i)), 1)
    return W


def ratio(a, b):
    """Ratio of the means of two methods with a 95 percent interval."""
    k = sorted(set(a) & set(b)); x, y = np.array([a[i] for i in k]), np.array([b[i] for i in k]); W = draws(tuple(k)); r = (W @ x) / (W @ y); return float(x.sum() / y.sum()), float(np.percentile(r, 2.5)), float(np.percentile(r, 97.5))


def share(num, den, day):
    """Share with an interval over days (every day one unit)."""
    num, den = np.asarray(num, float), np.asarray(den, float); d = np.unique(day); n = np.array([num[day == q].sum() for q in d]); m = np.array([den[day == q].sum() for q in d]); i = np.random.default_rng(SEED).integers(0, len(d), (B, len(d))); i = i if len(d) > 3 else np.tile(np.arange(len(d)), (B, 1)); s = n[i].sum(1) / np.maximum(m[i].sum(1), 1e-12)
    return float(n.sum() / max(m.sum(), 1e-12)), float(np.percentile(s, 2.5)), float(np.percentile(s, 97.5))


class Book:
    """Numbers by key, in the format of the audit suite."""
    def __init__(self, code): self.n, self.code = {}, code
    def put(self, key, value, src, rnd=".2f", unit="ratio"): self.n[key] = dict(value=value, round=rnd, unit=unit, source=src, code=self.code)
    def ci(self, key, v, src, rnd=".2f", unit="ratio"):
        for q, x in zip(("", ".lo", ".hi"), v): self.put(key + q, x, src, rnd, unit)


def table(path, rows):
    if rows:
        with open(path, "w", newline="") as f: w = csv.DictWriter(f, list(dict.fromkeys(k for r in rows for k in r))); w.writeheader(); w.writerows(rows)


def again(bk, Q, st, S, src, f, out):
    """A later run on another draw of the random phases: means of its own methods and the ratios among them. All of them had to give the same answers."""
    ask = {}; bad = [r for r in Q if ask.setdefault((r["day"], r["gap_min"], r["cp"], r["side"], r["query"]), r["answers"]) != r["answers"]]
    if bad: raise SystemExit("%s: answers differ" % f)
    for g in sorted({r["gap_min"] for r in Q}):
        tag = "%s.again.g%g" % (src, g); G = {q: grid(Q, S, gap_min=g, query=q) for q in ("certain", "possible")}; mean = {q: {m: float(np.mean(list(v.values()))) for m, v in G[q].items()} for q in G}; best = {q: min((m for m in CORNER if m in mean[q]), key=mean[q].get) for q in G}; bk.put(tag + ".days", len({r["day"] for r in Q if r["gap_min"] == g}), f, "d", "days"); bk.put(tag + ".live", float(np.mean([r["live"] for r in Q if r["gap_min"] == g])), f, ",d", "objects")
        for q in G:
            for m, v in mean[q].items(): bk.put("%s.%s.%s" % (tag, q, m), v, f, ".1f", "pages")
            for k, a, b in (("vs_corner", OURS, best[q]), ("vs_rect", OURS, RECT[0]), ("corner_vs_rect", best[q], RECT[0]), ("sharper", SHARP, OURS)): bk.ci("%s.%s%s" % (tag, "possible_" if q == "possible" else "", k), ratio(G[q][a], G[q][b]), f)
        for sd in sorted({r["side"] for r in Q}): z = grid(Q, (sd,), gap_min=g, query="certain"); cn = min(CORNER, key=lambda m: np.mean(list(z[m].values()))); bk.ci("%s.s%g.vs_corner_there" % (tag, sd), ratio(z[OURS], z[cn]), f)
        u = {m: np.mean([r["reads"] + r["writes"] for r in st if r["gap_min"] == g and r["method"] == m]) for m in (OURS, RECT[0]) + CORNER}
        for m in CORNER: bk.put("%s.update_ratio.%s" % (tag, m), float(u[OURS] / u[m]), "structures_corner_%s.csv" % src)


def main(runs, out, least=None):
    os.makedirs(out, exist_ok=True); code = hashlib.sha256(open(os.path.abspath(__file__), "rb").read()).hexdigest()[:16]; bk, hyp, curves, main_t, parts, days = Book(code), [], [], [], [], []
    def test(name, ok, text): hyp.append(dict(hypothesis=name, result="PASS" if ok else "FAIL", text=text)); print(name, hyp[-1]["result"], text)
    for src in ("ships", "aircraft"):
        f = "pages_%s.csv" % src; P = read(os.path.join(runs, f)); st = read(os.path.join(runs, "structures_%s.csv" % src)); tun = read(os.path.join(runs, "tuning_%s.csv" % src))
        if not P: continue
        Q = read(os.path.join(runs, "pages_corner_%s.csv" % src)); new = {r["method"] for r in Q} - set(EIGHT)
        if src == "aircraft" and Q: Q = beside(Q, read(os.path.join(runs, "pages_steps_aircraft.csv")), "pages_steps_aircraft.csv"); again(bk, Q, read(os.path.join(runs, "structures_corner_%s.csv" % src)), SIDES[src], src, "pages_corner_%s.csv" % src, out); Q = []
        if Q: P = joined(P, Q, "pages_corner_%s.csv" % src); st = st + [r for r in read(os.path.join(runs, "structures_corner_%s.csv" % src)) if r["method"] in new]; tun = tun + read(os.path.join(runs, "tuning_corner_%s.csv" % src))
        if src == "ships": P = renewed(P, read(os.path.join(runs, "pages_steps_ships.csv")), stepped(runs, src), "pages_steps_ships.csv"); st = renewed(st, read(os.path.join(runs, "structures_steps_ships.csv")), stepped(runs, src), "structures_steps_ships.csv", ("updates", "objects"))      # before the horizons, because the rectangle beside them ran with its old one
        if src == "ships": P = renewed(P, read(os.path.join(runs, "pages_horizon_ships.csv")), moved(runs), "pages_horizon_ships.csv"); st = renewed(st, read(os.path.join(runs, "structures_horizon_ships.csv")), moved(runs), "structures_horizon_ships.csv", ("updates", "reads", "writes", "objects", "pages", "leaves")); tun = tun + read(os.path.join(runs, "tuning_horizon_ships.csv"))
        P = whole_days(P, least); st = [r for r in st if (r["part"], r["gap_min"], r["day"]) in {(q["part"], q["gap_min"], q["day"]) for q in P}]
        S, gaps = SIDES[src], sorted({r["gap_min"] for r in P if r["part"] == "main"}); R = {}
        # rule R1: does the weighted insertion stay? decided on the training day
        best = {}
        for r in tun: k = (r["gap_min"], r["method"]); best[k] = min(best.get(k, 1e99), r["pages_per_query"])
        won = [g for g in gaps if g >= 15 and best.get((g, OURS), 1e99) <= 0.97 * best.get((g, PLAIN), 0)]; ours = OURS if len(won) >= min(2, len([g for g in gaps if g >= 15])) else PLAIN; bk.put("%s.rule.gaps_won" % src, len(won), "tuning_%s.csv" % src, "d", "count"); print(src, "method:", ours, "gaps won on the training day", won)
        if any((g, m) in best for g in gaps for m in CORNER): cw = [g for g in gaps if g >= 15 and best.get((g, OURS), 1e99) <= 0.97 * min(best.get((g, m), 1e99) for m in CORNER)]; bk.put("%s.rule.corner_won" % src, len(cw), "tuning_corner_%s.csv" % src, "d", "count"); print(src, "gaps won against the corner points on the training day", cw, {g: [round(best[g, m], 3) for m in (OURS,) + CORNER] for g in gaps if (g, CORNER[0]) in best})
        for part, lk in [("main", 0.0), ("level", 0.0), ("look", 0.0), ("look", 300.0), ("look", 900.0)]:
            for g in sorted({r["gap_min"] for r in P if r["part"] == part}):
                tag = "%s.%s%s.g%g" % (src, part, "" if part != "look" else "%d" % lk, g); G = {q: grid(P, S, part=part, gap_min=g, query=q, look=lk) for q in ("certain", "possible")}
                if ours not in G["certain"]: continue
                mean = {q: {m: float(np.mean(list(v.values()))) for m, v in G[q].items()} for q in G}; rect = min((m for m in RECT if m in mean["possible"]), key=lambda m: mean["possible"][m]); riv = min((m for m in RIVALS if m in mean["certain"]), key=lambda m: mean["certain"][m])
                c = dict(vs_best=ratio(G["certain"][ours], G["certain"][riv]), vs_rect=ratio(G["certain"][ours], G["certain"][rect]), plain=ratio(G["certain"][PLAIN], G["certain"][rect]), possible=ratio(G["possible"][ours], G["possible"][rect]), possible_plain=ratio(G["possible"][PLAIN], G["possible"][rect]))
                for k, v in c.items(): bk.ci("%s.%s" % (tag, k), v, f)
                cor = {q: min((m for m in CORNER if m in mean[q]), key=lambda m: mean[q][m], default=None) for q in G} if part == "main" else dict(certain=None)
                if cor["certain"]:                                             # the better of its two insertions for each kind of answer, as for the other rivals
                    for k, q in (("vs_corner", "certain"), ("possible_vs_corner", "possible")): bk.ci("%s.%s" % (tag, k), ratio(G[q][ours], G[q][cor[q]]), "pages_corner_%s.csv" % src)
                    bk.ci(tag + ".corner_vs_best", ratio(G["certain"][cor["certain"]], G["certain"][riv]), "pages_corner_%s.csv" % src); bk.ci(tag + ".plain_vs_corner", ratio(G["certain"][PLAIN], G["certain"][cor["certain"]]), "pages_corner_%s.csv" % src)
                if part == "main":
                    bk.ci(tag + ".plain_vs_best", ratio(G["certain"][PLAIN], G["certain"][riv]), f)
                    for sd in sorted({r["side"] for r in P if r["part"] == part and r["gap_min"] == g}):      # every size of zone by itself (-1: the ten speed zones), with the rivals that are best there
                        z = grid(P, (sd,), part=part, gap_min=g, query="certain", look=lk); av = {m: float(np.mean(list(v.values()))) for m, v in z.items()}; name = tag + (".speed" if sd < 0 else ".s%g" % sd); there = min((m for m in RIVALS if m in av), key=av.get); cn = min((m for m in CORNER if m in av), key=av.get, default=None)
                        if ours not in z: continue
                        bk.ci(name + ".vs_best_there", ratio(z[ours], z[there]), f); bk.put(name + ".answers", float(np.mean([r["answers"] / r["zones"] for r in P if r["part"] == part and r["gap_min"] == g and r["side"] == sd and r["query"] == "certain" and r["method"] == ours])), f, ".1f", "objects"); bk.n[name + ".vs_best_there"]["note"] = "best rival there: " + there
                        if cn: bk.ci(name + ".vs_corner_there", ratio(z[ours], z[cn]), "pages_corner_%s.csv" % src)
                R[part, lk, g] = c; bk.put(tag + ".days", len({r["day"] for r in P if r["part"] == part and r["gap_min"] == g}), f, "d", "days"); live = float(np.mean([r["live"] for r in P if r["part"] == part and r["gap_min"] == g])); bk.put(tag + ".live", live, f, ",d", "objects"); point = [r["answers"] / r["zones"] for r in P if r["part"] == part and r["gap_min"] == g and r["side"] == S[0] and r["query"] == "possible" and r["method"] == ours and r["look"] == lk]; bk.put(tag + ".over_a_point", float(np.mean(point)), f, ".1f", "objects")
                curves.append(dict(source=src, part=part, look=lk, gap_min=g, live=live, over_a_point=float(np.mean(point)), best_rival=riv, rectangle=rect, **{"%s_%s" % (k, q): x for k, v in c.items() for q, x in zip(("r", "lo", "hi"), v)}))
                for q in G:
                    for m, v in mean[q].items():
                        a = [r["answers"] / r["zones"] for r in P if r["part"] == part and r["gap_min"] == g and r["query"] == q and r["method"] == m and r["side"] in S and r["look"] == lk]; bk.put("%s.%s.%s" % (tag, q, m), v, f, ".1f", "pages"); main_t.append(dict(source=src, part=part, look=lk, gap_min=g, query=q, method=m, pages=v, answers=float(np.mean(a))))
                for sd in sorted({r["side"] for r in P if r["part"] == part and r["gap_min"] == g}):
                    for q in ("certain", "possible"):
                        for m, v in grid(P, (sd,), part=part, gap_min=g, query=q, look=lk).items(): parts.append(dict(source=src, part=part, look=lk, gap_min=g, side=sd, query=q, method=m, pages=float(np.mean(list(v.values())))))
                for m in sorted(set(G["certain"]) - set(EIGHT)):               # a variant against our tree, on the days that the variant has
                    for q in G: bk.ci("%s.variant.%s.%s" % (tag, m, q), ratio(G[q][m], G[q][ours]), f)
                    bk.put("%s.variant.%s.days" % (tag, m), len({k[0] for k in G["certain"][m]}), f, "d", "days")
                if src == "ships" and part == "main":                          # the ten official speed zones, against the same two rivals
                    Z = {q: grid(P, (-1.0,), part=part, gap_min=g, query=q, look=lk) for q in G}
                    if ours in Z["certain"]: bk.ci(tag + ".speed.vs_best", ratio(Z["certain"][ours], Z["certain"][riv]), f); bk.ci(tag + ".speed.vs_rect", ratio(Z["certain"][ours], Z["certain"][rect]), f); bk.ci(tag + ".speed.possible", ratio(Z["possible"][ours], Z["possible"][rect]), f)
                u = {m: np.mean([r["reads"] + r["writes"] for r in st if r["part"] == part and r["gap_min"] == g and r["method"] == m]) for m in (ours, rect)} if st else {}
                if u: bk.put(tag + ".update_ratio", float(u[ours] / u[rect]), "structures_%s.csv" % src)
        M = lambda g: R["main", 0.0, g]; val = lambda k: bk.n[k]["value"]
        has = lambda *g: all(("main", 0.0, q) in R for q in g)
        if src == "ships":
            for g in (15.0, 30.0, 60.0):
                if has(g): test("H1 ships %g min" % g, M(g)["vs_best"][0] <= 0.75, "pages for certain queries, ours / best rival %.3f [%.3f, %.3f], limit 0.75" % M(g)["vs_best"])
            for g in (30.0, 60.0):
                if has(g): test("H1r ships %g min" % g, M(g)["vs_rect"][0] <= 0.60, "ours / rectangle %.3f [%.3f, %.3f], limit 0.60" % M(g)["vs_rect"])
            if has(1.0, 5.0, 15.0, 60.0): test("H3 ships", M(1.0)["vs_rect"][0] >= 0.85 and all(M(a)["vs_rect"][0] > M(b)["vs_rect"][0] for a, b in ((1.0, 5.0), (5.0, 15.0), (15.0, 60.0))), "ours / rectangle at %s min: " % ", ".join("%g" % g for g in gaps) + ", ".join("%.3f" % M(g)["vs_rect"][0] for g in gaps))
        elif has(15.0): test("H6 aircraft 15 min", M(15.0)["vs_best"][0] <= 0.75 and M(15.0)["possible"][0] <= 1.10, "certain %.3f, possible %.3f, limits 0.75 and 1.10" % (M(15.0)["vs_best"][0], M(15.0)["possible"][0]))
        test("H2 %s" % src, all(M(g)["possible"][0] <= 1.10 for g in gaps) and all(val("%s.main.g%g.update_ratio" % (src, g)) <= 1.10 for g in gaps), "possible queries, ours / rectangle at %s min: %s; pages per update: %s; limit 1.10" % (", ".join("%g" % g for g in gaps), ", ".join("%.3f" % M(g)["possible"][0] for g in gaps), ", ".join("%.3f" % val("%s.main.g%g.update_ratio" % (src, g)) for g in gaps)))
        for g in gaps:                                           # every day for itself, shown beside the interval
            for q in ("certain", "possible"):
                D = grid(P, S, part="main", gap_min=g, query=q, look=0.0); rect = curves[[(c["source"], c["part"], c["gap_min"]) for c in curves].index((src, "main", g))]["rectangle"]
                for d in sorted({k[0] for k in D[ours]}): one = lambda m: float(np.mean([v for k, v in D[m].items() if k[0] == d])); days.append(dict(source=src, gap_min=g, query=q, day=d, ours=one(ours), rectangle=one(rect), ratio=one(ours) / one(rect)))
        T = read(os.path.join(runs, "truth_%s.csv" % src)); f = "truth_%s.csv" % src
        if T:
            ok, rows = True, []
            for g in sorted({r["gap_min"] for r in T}):
                a = [r for r in T if r["gap_min"] == g and r["side"] == 0]; day = np.array([r["day"] for r in a]); held = share([r["held"] for r in a], [r["live"] for r in a], day); bk.ci("%s.truth.g%g.held" % (src, g), held, f, "pct1", "share"); ok &= held[0] >= 0.995
                for k in ("half_width_median", "half_width_90", "age_median", "error_mean", "error_last"): bk.put("%s.truth.g%g.%s" % (src, g, k), float(np.mean([r[k] for r in a])), f, ",d", "s" if "age" in k else "m")
                for sd in S:
                    b = [r for r in T if r["gap_min"] == g and r["side"] == sd]; day = np.array([r["day"] for r in b]); q = lambda k: [r[k] for r in b]; e = lambda n, d: share(np.sum([q(x) for x in n], 0), q(d), day)
                    v = dict(certain_wrong=e(["certain_wrong"], "certain"), possible_missed=e(["possible_missed"], "truly_inside"), dead=e(["dead_wrong", "dead_missed"], "truly_inside"), last=e(["last_wrong", "last_missed"], "truly_inside"), certain_found=e(["certain"], "truly_inside"), possible_per_true=e(["possible"], "truly_inside")); rows.append(dict(source=src, gap_min=g, side=sd, **{"%s%s" % (k, z): x for k, y in v.items() for z, x in zip(("", "_lo", "_hi"), y)}))
                    for k, y in v.items(): bk.ci("%s.truth.g%g.s%g.%s" % (src, g, sd, k), y, f, "pct1", "share")
            table(os.path.join(out, "answers_%s.csv" % src), rows); w = lambda k: max(r[k] for r in rows); d = [r["dead"] for r in rows if r["gap_min"] >= (30 if src == "ships" else 15) and r["side"] in S[:3]]
            test("H4 %s" % src, ok and w("certain_wrong") <= 0.005 and w("possible_missed") <= 0.005 and min(d) >= 0.05, "boxes hold the truth in at least 99.5 percent: %s; most wrong certain answers %.4f, most missed %.4f (limit 0.005); dead reckoning wrong or missing at least %.3f (limit 0.05)" % (ok, w("certain_wrong"), w("possible_missed"), min(d)))
    T = read(os.path.join(runs, "time_ships.csv")); f = "time_ships.csv"; many = joined(T, read(os.path.join(runs, "large_corner_ships.csv")), "large_corner_ships.csv") if os.path.exists(os.path.join(runs, "large_corner_ships.csv")) else T; far = read(os.path.join(runs, "large_horizon_ships.csv")); many = [r for r in many if r["copies"] != 8 or not far] + renewed([r for r in many if r["copies"] == 8], far, moved(runs), "large_horizon_ships.csv") if far else many
    for c, g, k, m in sorted({(r["copies"], r["gap_min"], r["query"], r["method"]) for r in many}): bk.put("time.c%d.g%g.pages.%s.%s" % (c, g, k, m), float(np.mean([r["pages"] / r["zones"] for r in many if (r["copies"], r["gap_min"], r["query"], r["method"]) == (c, g, k, m) and r["side"] in SIDES["ships"]])), f if m in EIGHT else "large_corner_ships.csv", ".1f", "pages")
    if T:
        rows, lim = [], True
        for c, g in sorted({(r["copies"], r["gap_min"]) for r in T}):
            q = [r for r in T if r["copies"] == c and r["gap_min"] == g and r["side"] in SIDES["ships"]]; live = float(np.mean([r["live"] for r in q])); us = {(k, m): float(np.mean([r["us"] for r in q if r["query"] == k and r["method"] == m])) for k in ("certain", "possible") for m in {r["method"] for r in q}}
            for (k, m), v in us.items(): rows.append(dict(copies=c, gap_min=g, live=live, query=k, method=m, us=v)); bk.put("time.c%d.g%g.%s.%s" % (c, g, k, m), v, f, ".1f", "us")
            bk.put("time.c%d.g%g.live" % (c, g), live, f, ",d", "objects")
            if c >= 4 and g == 15: lim &= us["certain", OURS] <= 0.75 * us["certain", "rectangle"] and us["possible", OURS] <= 1.10 * us["possible", "rectangle"] and us["possible", OURS] <= 0.5 * us["possible", "time buckets"]
        table(os.path.join(out, "time.csv"), rows); many = sorted({int(r["copies"]) for r in T if r["copies"] >= 4 and r["gap_min"] == 15})
        if many: test("H5 ships", lim, "time at %s days laid over one another, reports every 15 minutes: certain at most 0.75, possible at most 1.10 of the rectangle, possible at most 0.5 of the time buckets" % ", ".join(map(str, many)))
        for r in read(os.path.join(runs, "structures_time_ships.csv")): bk.put("time.c%d.g%g.update.%s" % (r["copies"], r["gap_min"], r["method"]), r["us_per_update"], "structures_time_ships.csv", ".1f", "us")
    T, U = read(os.path.join(runs, "time_corner_ships.csv")), read(os.path.join(runs, "time_ships.csv")); f = "time_corner_ships.csv"
    if T:                                                                      # the session with the rival over corner points: the same streams and zones, so the pages of the old methods must be the stored ones
        joined(U, T, f); rows = []
        for c, g in sorted({(r["copies"], r["gap_min"]) for r in T}):
            q = [r for r in T if r["copies"] == c and r["gap_min"] == g and r["side"] in SIDES["ships"]]; live = float(np.mean([r["live"] for r in q])); bk.put("trees.c%d.g%g.live" % (c, g), live, f, ",d", "objects")
            for k in ("certain", "possible"):
                for m in sorted({r["method"] for r in q}):
                    z = [r for r in q if r["query"] == k and r["method"] == m]; us, pg = float(np.mean([r["us"] for r in z])), float(np.mean([r["pages"] / r["zones"] for r in z])); rows.append(dict(copies=c, gap_min=g, live=live, query=k, method=m, us=us, pages=pg)); bk.put("trees.c%d.g%g.%s.%s" % (c, g, k, m), us, f, ".1f", "us"); bk.put("trees.c%d.g%g.pages.%s.%s" % (c, g, k, m), pg, f, ".1f", "pages")
        for r in {(r["copies"], r["gap_min"], r["query"], r["method"]) for r in far if r["method"] in moved(runs).get(r["gap_min"], ())}:      # pages with the longer horizon; the microseconds of these trees belong to the horizon that they had before
            bk.put("trees.c%d.g%g.pages.%s.%s" % r, bk.n["time.c%d.g%g.pages.%s.%s" % r]["value"], "large_horizon_ships.csv", ".1f", "pages")
        table(os.path.join(out, "time_trees.csv"), rows)
        for r in read(os.path.join(runs, "structures_time_corner_ships.csv")): bk.put("trees.c%d.g%g.update.%s" % (r["copies"], r["gap_min"], r["method"]), r["us_per_update"], "structures_time_corner_ships.csv", ".1f", "us")
    table(os.path.join(out, "curves.csv"), curves); table(os.path.join(out, "main.csv"), main_t); table(os.path.join(out, "by_side.csv"), parts); table(os.path.join(out, "hypotheses.csv"), hyp); table(os.path.join(out, "by_day.csv"), days)
    json.dump(dict(schema="paper_audit/numbers/1", code_hash=code, numbers=bk.n), open(os.path.join(out, "numbers.json"), "w"), indent=1, sort_keys=True); print(len(bk.n), "numbers"); return hyp


if __name__ == "__main__": main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else None)
