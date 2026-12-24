"""recount.py: the printed numbers of our experiments a second time, from the raw rows, with other code than analyse.py (no numpy, no shared function).

  python3 recount.py RUNS NUMBERS.json      NUMBERS.json: the printed numbers by key (paper) or the output of analyse.py
Prints one line per number: PASS if both programs agree to nine digits (whole numbers and shares likewise), FAIL otherwise. Intervals are drawn
again with another random generator and have to agree within a fifth of their width. Exit code 1 if anything fails."""
import collections, csv, json, os, random, sys

EIGHT = {"rectangle", "rectangle, best path", "shortest side", "shortest side, weighted", "core", "core, weighted", "time buckets", "scan"}
SIDES = {"ships": {"1000.0", "2000.0", "5000.0", "10000.0", "20000.0"}, "aircraft": {"20000.0", "50000.0", "100000.0", "200000.0"}}; LEAST = {"ships": 4, "aircraft": 2}


def rows(folder, name):
    p = os.path.join(folder, name)
    if not os.path.exists(p): return []
    with open(p, newline="", encoding="utf-8") as f: return list(csv.DictReader(f))


class Pages:
    """Page counts of one source, indexed by part, gap, look-ahead, kind of question, method, side, day and quarter of an hour."""
    def __init__(self, folder, src, least=None):
        self.src, self.v, self.a, self.live, seen = src, {}, {}, {}, collections.defaultdict(set)
        for r in rows(folder, "pages_%s.csv" % src):
            k = (r["part"], float(r["gap_min"]), float(r["look"])); z = float(r["zones"]); q = (r["query"], r["method"], repr(float(r["side"])), r["day"], r["cp"])
            self.v[k + q] = float(r["pages"]) / z; self.a[k + q] = float(r["answers"]) / z; self.live[k + (r["day"], r["cp"], r["method"], q[2], r["query"])] = float(r["live"])
            if r["method"] in EIGHT: seen[k].add((r["method"], r["day"]))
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


def main(folder, numbers, least=None):
    want = {k: v["value"] for k, v in json.load(open(numbers, encoding="utf-8"))["numbers"].items() if isinstance(v.get("value"), (int, float))}; got, wide = {}, {}; rnd = random.Random(7)
    for src in SIDES:
        P = Pages(folder, src, least)
        if not P.v: continue
        best = {}
        for r in rows(folder, "tuning_%s.csv" % src): k = (float(r["gap_min"]), r["method"]); best[k] = min(best.get(k, 1e99), float(r["pages_per_query"]))
        gaps = sorted(k[1] for k, d in P.days.items() if k[0] == "main" and d); long = [g for g in gaps if g >= 15]; won = [g for g in long if best.get((g, "core, weighted"), 1e99) <= 0.97 * best.get((g, "core"), 0)]; got[src + ".rule.gaps_won"] = len(won); ours = "core, weighted" if len(won) >= min(2, len(long)) else "core"
        up = collections.defaultdict(list); names = {q[4] for q in P.v}
        for r in rows(folder, "structures_%s.csv" % src):
            if r["day"] in P.days.get((r["part"], float(r["gap_min"]), 0.0), ()): up[r["part"], float(r["gap_min"]), r["method"]].append(float(r["reads"]) + float(r["writes"]))
        for k in [k for k, d in P.days.items() if d]:
            part, g, look = k; tag = "%s.%s%s.g%g" % (src, part, "%d" % look if part == "look" else "", g); S = SIDES[src]; M = lambda q, m: P.mean(k, q, m, S); here = {q[4] for q in P.v if q[:3] == k}
            for q in ("certain", "possible"):
                for m in here: got["%s.%s.%s" % (tag, q, m)] = M(q, m)
            two = [m for m in ("rectangle", "rectangle, best path") if m in here]; rect = min(two, key=lambda m: M("possible", m)); four = two + [m for m in ("shortest side", "shortest side, weighted") if m in here]; riv = min(four, key=lambda m: M("certain", m))
            side = [m for m in ("shortest side", "shortest side, weighted") if m in here]
            for q in ("certain", "possible"):
                got["%s.%s.rectangle family" % (tag, q)] = M(q, rect)
                if side: got["%s.%s.side family" % (tag, q)] = M(q, min(side, key=lambda m: M("possible", m)))
            for name, q, a, b, s in (("vs_best", "certain", ours, riv, S), ("vs_rect", "certain", ours, rect, S), ("plain", "certain", "core", rect, S), ("possible", "possible", ours, rect, S), ("possible_plain", "possible", "core", rect, S), ("speed.vs_best", "certain", ours, riv, {"-1.0"}), ("speed.vs_rect", "certain", ours, rect, {"-1.0"}), ("speed.possible", "possible", ours, rect, {"-1.0"})):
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
    for D in (T, L): got.update({k: sum(v) / len(v) for k, v in D.items()})
    for r in rows(folder, "structures_time_ships.csv"): got["time.c%d.g%g.update.%s" % (int(float(r["copies"])), float(r["gap_min"]), r["method"])] = float(r["us_per_update"])
    good = bad = 0; other = []
    for k, v in sorted(want.items()):
        if k in got: ok = abs(got[k] - v) <= 1e-9 * max(1.0, abs(v)); good += ok; bad += not ok; print("PASS" if ok else "FAIL", k, v, "" if ok else got[k])
        elif not k.endswith((".lo", ".hi")): other.append(k)
    for k, (x, y) in sorted(wide.items()): lo, hi = interval(x, y, rnd); a, b = want[k + ".lo"], want[k + ".hi"]; ok = max(abs(lo - a), abs(hi - b)) <= 0.2 * (b - a) + 1e-9; good += ok; bad += not ok; print("PASS" if ok else "FAIL", k, "interval %.4f to %.4f, again %.4f to %.4f" % (a, b, lo, hi))
    print(good, "PASS,", bad, "FAIL,", len(other), "numbers of another kind (not from these rows):", ", ".join(other[:8])); return bad


if __name__ == "__main__": sys.exit(bool(main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else None)))
