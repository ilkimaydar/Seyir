"""recount.py: the printed numbers of our experiments a second time, from the raw rows, with other code than analyse.py (no numpy, no shared function).

  python3 recount.py RUNS NUMBERS.json      NUMBERS.json: the printed numbers by key (paper) or the output of analyse.py
Prints one line per number: PASS if both programs agree to nine digits (whole numbers and shares likewise), FAIL otherwise. Intervals are drawn
again with another random generator and have to agree within a fifth of their width. Exit code 1 if anything fails.
Since PLAN_R1.md also the rival over corner points (pages_corner_*.csv, large_corner_ships.csv): the rows of the two old methods in these files are
compared with the stored ones first."""
import collections, csv, json, os, random, sys

EIGHT = {"rectangle", "rectangle, best path", "shortest side", "shortest side, weighted", "core", "core, weighted", "time buckets", "scan"}
SIDES = {"ships": {"1000.0", "2000.0", "5000.0", "10000.0", "20000.0"}, "aircraft": {"20000.0", "50000.0", "100000.0", "200000.0"}}; LEAST = {"ships": 4, "aircraft": 2}


def rows(folder, name):
    p = os.path.join(folder, name)
    if not os.path.exists(p): return []
    with open(p, newline="", encoding="utf-8") as f: return list(csv.DictReader(f))


def longer(folder):
    """{interval in minutes: trees whose choice changed}, from the result file of plan R2"""
    p = os.path.join(folder, "result_horizon.json"); d = {float(g): set(m) for g, m in json.load(open(p, encoding="utf-8"))["changed"].items()} if os.path.exists(p) else {}
    if 5.0 in d: d[1.0] = d[5.0] & {"rectangle", "rectangle, best path", "core", "core, weighted"}
    return d


def steps(folder, src):
    """intervals in minutes at which the time buckets changed their setting, from the result file of plan R3"""
    p = os.path.join(folder, "result_steps.json" if src == "ships" else "result_steps_%s.json" % src); return {float(g) for g in json.load(open(p, encoding="utf-8")).get("changed_" + src, [])} if os.path.exists(p) else set()


def fresh(d, r):
    m = d.get(float(r["gap_min"]), set()); return r["method"] in m or ("core, weighted" in m and r["method"] not in EIGHT and not r["method"].startswith("corner points"))


class Pages:
    """Page counts of one source, indexed by part, gap, look-ahead, kind of question, method, side, day and quarter of an hour."""
    def __init__(self, folder, src, least=None):
        self.src, self.v, self.a, self.live, seen = src, {}, {}, {}, collections.defaultdict(set)
        for r in rows(folder, "pages_%s.csv" % src):
            k = (r["part"], float(r["gap_min"]), float(r["look"])); z = float(r["zones"]); q = (r["query"], r["method"], repr(float(r["side"])), r["day"], r["cp"])
            self.v[k + q] = float(r["pages"]) / z; self.a[k + q] = float(r["answers"]) / z; self.live[k + (r["day"], r["cp"], r["method"], q[2], r["query"])] = float(r["live"])
            if r["method"] in EIGHT: seen[k].add((r["method"], r["day"]))
        old = {(r["part"], r["gap_min"], r["look"], r["query"], r["method"], r["side"], r["day"], r["cp"]): (r["answers"], r["pages"]) for r in rows(folder, "pages_%s.csv" % src)}; extra = rows(folder, "pages_corner_%s.csv" % src) if src == "ships" else []; self.same = [0, 0]      # the later aircraft are another draw, see again()
        for r in extra:                                                                       # the later run: old methods must repeat the stored pages, new ones are added
            if r["method"] in EIGHT: self.same[old.get((r["part"], r["gap_min"], r["look"], r["query"], r["method"], r["side"], r["day"], r["cp"])) != (r["answers"], r["pages"])] += 1; continue
            k = (r["part"], float(r["gap_min"]), float(r["look"])); z = float(r["zones"]); q = (r["query"], r["method"], repr(float(r["side"])), r["day"], r["cp"]); self.v[k + q] = float(r["pages"]) / z; self.a[k + q] = float(r["answers"]) / z
        if extra: print("pages_corner_%s.csv: %d rows of old methods equal to the stored ones, %d different" % (src, *self.same))
        wide = steps(folder, src) if src == "ships" else set(); n = [0, 0]                    # plan R3: the time buckets with longer steps, before the horizons
        for r in rows(folder, "pages_steps_%s.csv" % src) if wide else []:
            k = (r["part"], float(r["gap_min"]), float(r["look"])); z = float(r["zones"]); q = (r["query"], r["method"], repr(float(r["side"])), r["day"], r["cp"]); same = self.a[k + q] == float(r["answers"]) / z
            if r["method"] == "time buckets" and k[1] in wide: self.v[k + q] = float(r["pages"]) / z; n[0] += 1; self.same[1] += not same
            else: n[1] += 1; self.same[1] += not same or self.v[k + q] != float(r["pages"]) / z
        if sum(n): print("pages_steps_%s.csv: %d new rows, %d rows beside them, %d different so far" % (src, *n, self.same[1]))
        self.longer = longer(folder) if src == "ships" else {}; n = [0, 0]                    # plan R2: trees with a longer horizon, their new counts overwrite the old ones
        for r in rows(folder, "pages_horizon_%s.csv" % src) if self.longer else []:
            k = (r["part"], float(r["gap_min"]), float(r["look"])); z = float(r["zones"]); q = (r["query"], r["method"], repr(float(r["side"])), r["day"], r["cp"]); same = self.a[k + q] == float(r["answers"]) / z
            if fresh(self.longer, r): self.v[k + q] = float(r["pages"]) / z; n[0] += 1; self.same[1] += not same
            else: n[1] += 1; self.same[1] += not same or self.v[k + q] != float(r["pages"]) / z
        if sum(n): print("pages_horizon_%s.csv: %d new rows, %d rows of unchanged trees, %d different so far" % (src, *n, self.same[1]))
        self.days = {}
        for k, s in seen.items():
            m = {x for x, _ in s}; d = {y for _, y in s if all((x, y) in s for x in m)}; self.days[k] = d if len(d) >= (LEAST[src] if least is None else least) else set()

    def per_step(self, k, query, method, sides):
        """{(day, quarter): mean over the sides}"""
        t = collections.defaultdict(list)
        for q, x in self.v.items():
            if q[:3] == k and q[3] == query and q[4] == method and q[5] in sides and q[6] in self.days[k]: t[q[6], q[7]].append(x)
        return {i: sum(x) / len(x) for i, x in t.items()}

    def mean(self, k, query, method, sides): t = self.per_step(k, query, method, sides); return sum(t.values()) / len(t) if t else None


def interval(a, b, rnd, n=2000):
    """Percentile interval of the ratio of two sums; days are drawn first if there are at least four, then the quarters of each day."""
    by = collections.defaultdict(list)
    for i in a:
        if i in b: by[i[0]].append((a[i], b[i]))
    days = sorted(by); out = []
    for _ in range(n):
        s = t = 0.0
        for d in ([rnd.choice(days) for _ in days] if len(days) > 3 else days):
            for _ in by[d]: x, y = rnd.choice(by[d]); s += x; t += y
        out.append(s / t)
    out.sort(); return out[int(0.025 * n)], out[int(0.975 * n) - 1]


def again(R, U, got, wide, want):
    """The aircraft of the later run: another draw of the random phases, so its methods are compared with one another only."""
    if not R: return
    S = SIDES["aircraft"]; ours, rect, cp = "core, weighted", "rectangle", ("corner points", "corner points, best path"); tag = "aircraft.again.g15"; t = collections.defaultdict(lambda: collections.defaultdict(list)); given = {}
    for r in R:
        assert given.setdefault((r["day"], r["cp"], r["side"], r["query"]), r["answers"]) == r["answers"], "answers differ"
        for name in ([""] if repr(float(r["side"])) in S else []) + [repr(float(r["side"]))]: t[name, r["query"], r["method"]][r["day"], r["cp"]].append(float(r["pages"]) / float(r["zones"]))
    A = {k: {i: sum(v) / len(v) for i, v in x.items()} for k, x in t.items()}; M = lambda *k: sum(A[k].values()) / len(A[k])
    for q in ("certain", "possible"):
        for m in {k[2] for k in A}: got["%s.%s.%s" % (tag, q, m)] = M("", q, m)
        b = min(cp, key=lambda m: M("", q, m)); got["%s.%s.corner family" % (tag, q)] = M("", q, b)
        for n, x, y in (("vs_corner", ours, b), ("vs_rect", ours, rect), ("corner_vs_rect", b, rect), ("sharper", "core, weighted, sharper test", ours)):
            n = "%s.%s%s" % (tag, "possible_" if q == "possible" else "", n); got[n] = M("", q, x) / M("", q, y)
            if n + ".lo" in want: wide[n] = (A["", q, x], A["", q, y])
    for sd in {k[0] for k in A} - {""}: got["%s.s%g.vs_corner_there" % (tag, float(sd))] = M(sd, "certain", ours) / min(M(sd, "certain", m) for m in cp)
    got[tag + ".days"] = len({r["day"] for r in R}); got[tag + ".live"] = sum(float(r["live"]) for r in R) / len(R); w = lambda m: sum(float(r["reads"]) + float(r["writes"]) for r in U if r["method"] == m)
    for m in cp: got["%s.update_ratio.%s" % (tag, m)] = w(ours) / w(m)


def afterwards(folder, got):
    """What the last referee asked for, 26 December 2026: pages per update, the searches that repay an update, the four moments of the merged days, the fitted pairs."""
    sums = {}
    for name, tag in (("structures_ships.csv", "ships.main"), ("structures_corner_ships.csv", "ships.main"), ("structures_aircraft.csv", "aircraft.main"), ("structures_corner_aircraft.csv", "aircraft.again")):
        mine = {}
        for r in rows(folder, name):
            if r["part"] == "main": t = mine.setdefault("%s.g%g.update_pages.%s" % (tag, float(r["gap_min"]), r["method"]), [0, 0.0]); t[0] += 1; t[1] += float(r["reads"]); t[1] += float(r["writes"])
        sums.update(mine)
    got.update({k: total / n for k, (n, total) in sums.items()})
    cost = {(int(float(r["copies"])), r["method"]): float(r["us_per_update"]) for r in rows(folder, "structures_time_corner_ships.csv")}; search, moment = {}, {}
    for r in rows(folder, "time_corner_ships.csv"):
        if r["query"] != "certain" or not 1000 <= float(r["side"]) <= 20000: continue
        c = int(float(r["copies"])); search.setdefault((c, r["method"]), []).append(float(r["us"]))
        if c == 8: moment.setdefault((r["method"], int(float(r["cp"]))), []).append(float(r["pages"]) / float(r["zones"]))
    middle = lambda x: sum(x) / len(x); repay = {}
    for c in sorted({k[0] for k in search}):
        slower = cost[c, "core, weighted"] - cost[c, "rectangle"]; faster = middle(search[c, "rectangle"]) - middle(search[c, "core, weighted"]); repay[c] = slower / faster; got["trees.c%d.g15.repay" % c] = repay[c]
    if repay: got["trees.repay.least"], got["trees.repay.most"] = min(repay.values()), max(repay.values())
    if moment:
        end = max(k[1] for k in moment)
        for m in ("core, weighted", "corner points, best path"): got["trees.c8.g15.last.pages." + m] = middle(moment[m, end]); got["trees.c8.g15.before.pages." + m] = middle([middle(v) for k, v in moment.items() if k[0] == m and k[1] != end])
    for src, names in {"ships": {"0": "still", "1": "slow", "2": "fast"}, "aircraft": {"0": "level", "1": "other", "2": "unknown"}}.items():
        p = os.path.join(folder, "result_%s.json" % src)
        if not os.path.exists(p): continue
        with open(p, encoding="utf-8") as f: d = json.load(f)
        for i, pair in (d.get("result") or d)["growth"].items():
            if i in names: got["%s.fit.%s.alpha" % (src, names[i])], got["%s.fit.%s.sigma" % (src, names[i])] = pair["dv"] / pair["sat"], pair["dv"] / pair["acc"]


def main(folder, numbers, least=None):
    want = {k: v["value"] for k, v in json.load(open(numbers, encoding="utf-8"))["numbers"].items() if isinstance(v.get("value"), (int, float))}; got, wide = {}, {}; rnd = random.Random(7); bad_rows = 0
    for src in SIDES:
        P = Pages(folder, src, least)
        if not P.v: continue
        best = {}
        for r in rows(folder, "tuning_%s.csv" % src) + rows(folder, "tuning_corner_%s.csv" % src) + (rows(folder, "tuning_horizon_ships.csv") if src == "ships" else []): k = (float(r["gap_min"]), r["method"]); best[k] = min(best.get(k, 1e99), float(r["pages_per_query"]))
        gaps = sorted(k[1] for k, d in P.days.items() if k[0] == "main" and d); long = [g for g in gaps if g >= 15]; won = [g for g in long if best.get((g, "core, weighted"), 1e99) <= 0.97 * best.get((g, "core"), 0)]; got[src + ".rule.gaps_won"] = len(won); wrong = P.same[1]; bad_rows = bad_rows + wrong; four4 = ("corner points", "corner points, best path"); cw = [g for g in long if (g, four4[0]) in best and best[g, "core, weighted"] <= 0.97 * min(best[g, m] for m in four4)]; got[src + ".rule.corner_won"] = len(cw); ours = "core, weighted" if len(won) >= min(2, len(long)) else "core"
        up = collections.defaultdict(list); names = {q[4] for q in P.v}
        later = {(r["part"], r["gap_min"], r["day"], r["method"]): r for r in rows(folder, "structures_horizon_%s.csv" % src) if P.longer and fresh(P.longer, r)}
        for r in rows(folder, "structures_%s.csv" % src):
            r = later.get((r["part"], r["gap_min"], r["day"], r["method"]), r)
            if r["day"] in P.days.get((r["part"], float(r["gap_min"]), 0.0), ()): up[r["part"], float(r["gap_min"]), r["method"]].append(float(r["reads"]) + float(r["writes"]))
        for k in [k for k, d in P.days.items() if d]:
            part, g, look = k; tag = "%s.%s%s.g%g" % (src, part, "%d" % look if part == "look" else "", g); S = SIDES[src]; M = lambda q, m: P.mean(k, q, m, S); here = {q[4] for q in P.v if q[:3] == k}
            for q in ("certain", "possible"):
                for m in here: got["%s.%s.%s" % (tag, q, m)] = M(q, m)
            two = [m for m in ("rectangle", "rectangle, best path") if m in here]; rect = min(two, key=lambda m: M("possible", m)); four = two + [m for m in ("shortest side", "shortest side, weighted") if m in here]; riv = min(four, key=lambda m: M("certain", m))
            side = [m for m in ("shortest side", "shortest side, weighted") if m in here]
            for q in ("certain", "possible"):
                got["%s.%s.rectangle family" % (tag, q)] = min(M(q, m) for m in two)
                if side: got["%s.%s.side family" % (tag, q)] = min(M(q, m) for m in side)
                if part == "main" and four4[0] in here: got["%s.%s.corner family" % (tag, q)] = min(M(q, m) for m in four4)
            more = []
            if part == "main":
                more.append(("plain_vs_best", "certain", "core", riv, S))
                if four4[0] in here: cc, cp = (min(four4, key=lambda m: M(q, m)) for q in ("certain", "possible")); more += [("vs_corner", "certain", ours, cc, S), ("possible_vs_corner", "possible", ours, cp, S), ("corner_vs_best", "certain", cc, riv, S), ("plain_vs_corner", "certain", "core", cc, S)]
                for sd in sorted({q[5] for q in P.v if q[:3] == k}):
                    n = "speed" if sd == "-1.0" else "s%g" % float(sd); w = [v for q, v in P.a.items() if q[:3] == k and q[3:6] == ("certain", ours, sd) and q[6] in P.days[k]]; got["%s.%s.answers" % (tag, n)] = sum(w) / len(w); more.append((n + ".vs_best_there", "certain", ours, min(four, key=lambda m: P.mean(k, "certain", m, {sd})), {sd}))
                    if four4[0] in here: more.append((n + ".vs_corner_there", "certain", ours, min(four4, key=lambda m: P.mean(k, "certain", m, {sd})), {sd}))
            for name, q, a, b, s in (("vs_best", "certain", ours, riv, S), ("vs_rect", "certain", ours, rect, S), ("plain", "certain", "core", rect, S), ("possible", "possible", ours, rect, S), ("possible_plain", "possible", "core", rect, S), ("speed.vs_best", "certain", ours, riv, {"-1.0"}), ("speed.vs_rect", "certain", ours, rect, {"-1.0"}), ("speed.possible", "possible", ours, rect, {"-1.0"}), *more):
                x, y = P.per_step(k, q, a, s), P.per_step(k, q, b, s)
                if x and y:
                    got["%s.%s" % (tag, name)] = sum(x.values()) / sum(y.values())
                    if "%s.%s.lo" % (tag, name) in want: wide["%s.%s" % (tag, name)] = (x, y)
            for m in here - EIGHT:
                for q in ("certain", "possible"): x, y = P.per_step(k, q, m, S), P.per_step(k, q, ours, S); c = set(x) & set(y); got["%s.variant.%s.%s" % (tag, m, q)] = sum(x[i] for i in c) / sum(y[i] for i in c)
                got["%s.variant.%s.days" % (tag, m)] = len({i[0] for i in x})
            got[tag + ".days"] = len(P.days[k]) if part != "look" else got.get(tag + ".days", len(P.days[k])); w = [v for i, v in P.live.items() if i[:3] == k and i[3] in P.days[k]]; got[tag + ".live"] = sum(w) / len(w); small = min(S, key=float)
            w = [v for q, v in P.a.items() if q[:3] == k and q[3:6] == ("possible", ours, small) and q[6] in P.days[k]]; got[tag + ".over_a_point"] = sum(w) / len(w)
            if up.get((part, g, ours)) and up.get((part, g, rect)): a, b = up[part, g, ours], up[part, g, rect]; got[tag + ".update_ratio"] = (sum(a) / len(a)) / (sum(b) / len(b))
        if src == "aircraft": later = rows(folder, "pages_corner_aircraft.csv"); more = rows(folder, "pages_steps_aircraft.csv"); at = lambda r: (r["day"], r["cp"], r["side"], r["query"], r["method"]); had = {at(r): (r["answers"], r["pages"]) for r in later}; bad_rows += sum(had[at(r)] != (r["answers"], r["pages"]) for r in more if r["method"] != "time buckets"); again(later + [r for r in more if r["method"] == "time buckets"], rows(folder, "structures_corner_aircraft.csv"), got, wide, want)
        T = collections.defaultdict(list)
        for r in rows(folder, "truth_%s.csv" % src): T[float(r["gap_min"]), repr(float(r["side"]))].append(r)
        for (g, sd), R in T.items():
            s = lambda *c: sum(float(r[x]) for r in R for x in c); tag = "%s.truth.g%g" % (src, g)
            if sd == "0.0":
                got[tag + ".held"] = s("held") / s("live")
                for c in ("half_width_median", "half_width_90", "age_median", "error_mean", "error_last"): got["%s.%s" % (tag, c)] = s(c) / len(R)
            elif sd in SIDES[src]:
                for n, a, b in (("certain_wrong", ["certain_wrong"], "certain"), ("possible_missed", ["possible_missed"], "truly_inside"), ("dead", ["dead_wrong", "dead_missed"], "truly_inside"), ("last", ["last_wrong", "last_missed"], "truly_inside"), ("certain_found", ["certain"], "truly_inside"), ("possible_per_true", ["possible"], "truly_inside")): got["%s.s%g.%s" % (tag, float(sd), n)] = s(*a) / max(s(b), 1e-12)
    T = collections.defaultdict(list); L = collections.defaultdict(list)
    for r in rows(folder, "time_ships.csv"):
        if repr(float(r["side"])) in SIDES["ships"]: k = "time.c%d.g%g" % (int(float(r["copies"])), float(r["gap_min"])); T["%s.%s.%s" % (k, r["query"], r["method"])].append(float(r["us"])); L[k + ".live"].append(float(r["live"]))
    G = collections.defaultdict(list); stored = {(r["copies"], r["cp"], r["side"], r["query"], r["method"]): (r["answers"], r["pages"]) for r in rows(folder, "time_ships.csv")}
    for name in ("time_ships.csv", "large_corner_ships.csv"):
        for r in rows(folder, name):
            if name != "time_ships.csv" and r["method"] in EIGHT: bad_rows += stored.get((r["copies"], r["cp"], r["side"], r["query"], r["method"])) != (r["answers"], r["pages"]); continue
            if repr(float(r["side"])) in SIDES["ships"]: G["time.c%d.g%g.pages.%s.%s" % (int(float(r["copies"])), float(r["gap_min"]), r["query"], r["method"])].append(float(r["pages"]) / float(r["zones"]))
    H = collections.defaultdict(list)
    for r in rows(folder, "time_corner_ships.csv"):                                          # the timing session with the new rival
        if r["method"] in EIGHT: bad_rows += stored.get((r["copies"], r["cp"], r["side"], r["query"], r["method"])) != (r["answers"], r["pages"])
        if repr(float(r["side"])) in SIDES["ships"]: k = "trees.c%d.g%g." % (int(float(r["copies"])), float(r["gap_min"])); H[k + "%s.%s" % (r["query"], r["method"])].append(float(r["us"])); H[k + "pages.%s.%s" % (r["query"], r["method"])].append(float(r["pages"]) / float(r["zones"])); H[k + "live"].append(float(r["live"]))
    late, F = longer(folder), collections.defaultdict(list)
    for r in rows(folder, "large_horizon_ships.csv"):                                        # eight days laid over one another, trees with a longer horizon
        if not fresh(late, r): bad_rows += stored.get((r["copies"], r["cp"], r["side"], r["query"], r["method"])) != (r["answers"], r["pages"])
        elif repr(float(r["side"])) in SIDES["ships"]: [F["%s.c%d.g%g.pages.%s.%s" % (h, int(float(r["copies"])), float(r["gap_min"]), r["query"], r["method"])].append(float(r["pages"]) / float(r["zones"])) for h in ("time", "trees")]
    for D in (T, L, G, H, F): got.update({k: sum(v) / len(v) for k, v in D.items()})
    for r in rows(folder, "structures_time_corner_ships.csv"): got["trees.c%d.g%g.update.%s" % (int(float(r["copies"])), float(r["gap_min"]), r["method"])] = float(r["us_per_update"])
    for k in ("update", "certain", "possible", "pages.certain", "pages.possible"):
        x = [got["trees.c8.g15.%s.%s" % (k, m)] for m in ("corner points", "corner points, best path") if "trees.c8.g15.%s.%s" % (k, m) in got]
        if x: got["trees.c8.g15.%s.corner family" % k] = min(x)
    for k in ("certain", "possible"):
        if "trees.c8.g15.pages.%s.corner family" % k in got: got["trees.c8.g15.pages.%s.vs_corner" % k] = got["trees.c8.g15.pages.%s.core, weighted" % k] / got["trees.c8.g15.pages.%s.corner family" % k]
    if "trees.c8.g15.update.rectangle" in got: got["trees.c8.g15.update_ratio"] = got["trees.c8.g15.update.core, weighted"] / got["trees.c8.g15.update.rectangle"]
    for r in rows(folder, "structures_time_ships.csv"): got["time.c%d.g%g.update.%s" % (int(float(r["copies"])), float(r["gap_min"]), r["method"])] = float(r["us_per_update"])
    for k, v in list(got.items()): got[k + ".more"], got[k + ".fewer"] = 100 * (v - 1), 100 * (1 - v)            # differences in percent, as the text prints them
    for name in ("plain", "vs_corner", "possible_vs_corner"):
        x = [got["ships.main.g%d.%s.fewer" % (g, name)] for g in (15, 30, 60) if "ships.main.g%d.%s.fewer" % (g, name) in got]
        if len(x) == 3: got["ships.%s.fewer.least" % name], got["ships.%s.fewer.most" % name] = min(x), max(x)
    x = [got["ships.main.g%d.vs_corner" % g] for g in (15, 30, 60) if "ships.main.g%d.vs_corner" % g in got]
    if len(x) == 3: got["ships.vs_corner.low"], got["ships.vs_corner.high"] = min(x), max(x)
    x = [got[k] for k in ("ships.main.g15.certain.scan", "ships.main.g30.certain.scan", "ships.main.g60.certain.scan", "aircraft.main.g15.certain.scan") if k in got]
    if x: got["both.scan.least"], got["both.scan.most"] = min(x), max(x)
    u = "time.c8.g15."
    if u + "live" in got: got[u + "update_ratio"] = got[u + "update.core, weighted"] / got[u + "update.rectangle"]; got[u + "pages.vs_side"] = got[u + "pages.certain.core, weighted"] / got[u + "pages.certain.shortest side, weighted"]
    if os.path.exists(os.path.join(folder, "public_tree.json")):
        q = json.load(open(os.path.join(folder, "public_tree.json"))); n = {c: sum(r[c] for r in q) for c in ("public", "own", "own_best_path", "same_answers", "zones")}; got["public.plain_more"] = 100 * (n["own"] - n["public"]) / n["public"]; got["public.best_fewer"] = 100 * (n["public"] - n["own_best_path"]) / n["public"]; got["public.other_answers"] = 100 * (n["zones"] - n["same_answers"]) / n["zones"]
    afterwards(folder, got)
    good, bad = 0, bad_rows; other = []
    if bad_rows: print("FAIL", bad_rows, "rows of the later run differ from the stored ones")
    for k, v in sorted(want.items()):
        if k in got: ok = abs(got[k] - v) <= 1e-9 * max(1.0, abs(v)); good += ok; bad += not ok; print("PASS" if ok else "FAIL", k, v, "" if ok else got[k])
        elif not k.endswith((".lo", ".hi")): other.append(k)
    for k, (x, y) in sorted(wide.items()): lo, hi = interval(x, y, rnd); a, b = want[k + ".lo"], want[k + ".hi"]; ok = max(abs(lo - a), abs(hi - b)) <= 0.2 * (b - a) + 1e-9; good += ok; bad += not ok; print("PASS" if ok else "FAIL", k, "interval %.4f to %.4f, again %.4f to %.4f" % (a, b, lo, hi))
    print(good, "PASS,", bad, "FAIL,", len(other), "numbers of another kind (not from these rows):", ", ".join(other[:8])); return bad


if __name__ == "__main__": sys.exit(bool(main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else None)))
