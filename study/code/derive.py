"""derive.py: the printed numbers that need one more step after analyse.py: the better insertion of each rival, extremes over all settings,
differences in percent, inner pages, and the comparison with the public tree. The manuscript and the notebook use the same function.

  python3 derive.py RUNS NUMBERS.json OUT.json      adds them to the output of analyse.py"""
import csv, json, os, re, sys

SIDES = dict(ships=(1e3, 2e3, 5e3, 1e4, 2e4), aircraft=(2e4, 5e4, 1e5, 2e5)); FAMILY = (("Enclosing rectangle", ("rectangle", "rectangle, best path")), ("Shortest side", ("shortest side", "shortest side, weighted")), ("Corner points", ("corner points", "corner points, best path")), ("Time buckets", ("time buckets",)), ("Scan", ("scan",)), ("Core, plain", ("core",)), ("Core, weighted", ("core, weighted",)))


def derive(have, runs, code=""):
    """Adds the derived numbers to have (key: dict with value, round, unit, source) and returns it."""
    for f, two in (("rectangle family", FAMILY[0][1]), ("side family", FAMILY[1][1]), ("corner family", FAMILY[2][1])):                                                 # in every column the member with fewer pages for this kind of answer: the best that the rival can do
        for a in ("certain", "possible"):
            for k in [k for k in list(have) if any(k.endswith(".%s.%s" % (a, q)) for q in two) and ".variant." not in k]:
                b = k[:k.rindex(".%s." % a)]; have["%s.%s.%s" % (b, a, f)] = min((have["%s.%s.%s" % (b, a, q)] for q in two if "%s.%s.%s" % (b, a, q) in have), key=lambda v: v["value"])
    for k in have:
        if k.endswith(".held"): have[k] = dict(have[k], round="pct2")                                                             # 99.945 and 99.95 percent are told apart
    for k in [k for k in have if re.search(r"\.truth\.g\d+\.half_width_median$", k)]: v = have[k]["value"] / 1000; have[k + ".km"] = dict(have[k], value=v, round=".2f" if v < 1 else ".1f" if v < 100 else ".0f", unit="km")      # the half side of a box in kilometers
    for s in SIDES:                                                                                                                    # pages above the leaves, root included
        p = os.path.join(runs, "structures_%s.csv" % s); T = [r for r in csv.DictReader(open(p)) if r["part"] == "main" and float(r["gap_min"]) == 15] if os.path.exists(p) else []
        for m in ("rectangle", "core, weighted"):
            v = [float(r["pages"]) - float(r["leaves"]) for r in T if r["method"] == m]
            if v: have["%s.main.g15.inner.%s" % (s, m)] = dict(value=sum(v) / len(v), round=".0f", unit="pages", source="../runs/structures_%s.csv" % s, code=code)
    worst = lambda s, k: max((v["value"] for n, v in have.items() if n.startswith(s + ".truth.g") and n.endswith("." + k)), default=None)                      # over all intervals and zone sizes
    for s in SIDES:
        for k in ("certain_wrong", "possible_missed"):
            if worst(s, k) is not None: have["%s.truth.worst.%s" % (s, k)] = dict(value=worst(s, k), round="pct2", unit="share", source="../runs/truth_%s.csv" % s, code=code)
    for k, f, v in (("certain_wrong", max, "worst"), ("possible_missed", max, "worst")):                                                  # both streams together
        x = [have["%s.truth.worst.%s" % (s, k)] for s in SIDES if "%s.truth.worst.%s" % (s, k) in have]
        if x: have["both.truth.worst.%s" % k] = f(x, key=lambda q: q["value"])
    H = [v for k, v in have.items() if re.search(r"\.truth\.g\d+\.held$", k)]
    if H: have["both.truth.held.least"], have["both.truth.held.most"] = min(H, key=lambda q: q["value"]), max(H, key=lambda q: q["value"])
    if os.path.exists(os.path.join(runs, "public_tree.json")):                                                                        # our tree without the core against the TPR-tree of libspatialindex
        q = json.load(open(os.path.join(runs, "public_tree.json"))); t = {k: sum(r[k] for r in q) for k in ("public", "own", "own_best_path")}
        for k, v in (("public.plain_more", 100 * (t["own"] / t["public"] - 1)), ("public.best_fewer", 100 * (1 - t["own_best_path"] / t["public"])), ("public.other_answers", 100 * (1 - sum(r["same_answers"] for r in q) / sum(r["zones"] for r in q)))): have[k] = dict(value=v, round=".0f", unit="percent", source="../runs/public_tree.json", code=code)
    W = [re.compile(r"(\w+)\.main\.g30\.variant\.core, weight [\d.]+\.(certain|possible)$").match(k) for k in have]                             # the largest change by another weight, and changes in percent
    for s, q in sorted({m.groups() for m in W if m}): have["%s.weights.%s.most" % (s, q)] = dict(value=max(100 * abs(have[m.group(0)]["value"] - 1) for m in W if m and m.groups() == (s, q)), round=".1f", unit="percent", source="../runs/pages_%s.csv" % s, code=code)
    for k in [k for k in list(have) if re.search(r"\.variant\..*\.(certain|possible)$|\.look\d+\.g30\.possible$|\.(plain_vs_best|corner_vs_best|vs_corner|possible_vs_corner)(\.lo|\.hi)?$", k)]: have[k + ".more"] = dict(have[k], value=100 * (have[k]["value"] - 1), round=".0f", unit="percent")
    for k in [k for k in list(have) if re.search(r"\.(vs_corner|vs_corner_there|possible_vs_corner|plain|vs_best_there)$", k)]: have[k + ".fewer"] = dict(have[k], value=100 * (1 - have[k]["value"]), round=".0f", unit="percent")
    for s, name, n in (("ships", "plain", (15, 30, 60)), ("ships", "vs_corner", (15, 30, 60)), ("ships", "possible_vs_corner", (15, 30, 60))):      # the smallest and the largest saving over the three longest intervals, in percent
        x = [have["%s.main.g%d.%s.fewer" % (s, g, name)] for g in n if "%s.main.g%d.%s.fewer" % (s, g, name) in have]
        if len(x) == len(n): have["%s.%s.fewer.least" % (s, name)], have["%s.%s.fewer.most" % (s, name)] = min(x, key=lambda q: q["value"]), max(x, key=lambda q: q["value"])
    x = [have["ships.main.g%d.vs_corner" % g] for g in (15, 30, 60) if "ships.main.g%d.vs_corner" % g in have]                            # our tree against the corner points, the range over the three intervals
    if len(x) == 3: have["ships.vs_corner.low"], have["ships.vs_corner.high"] = min(x, key=lambda q: q["value"]), max(x, key=lambda q: q["value"])
    x = [v for k, v in have.items() if re.search(r"^(ships\.main\.g(15|30|60)|aircraft\.main\.g15)\.certain\.scan$", k)]                          # all reports, in pages, over the columns of the main table
    if x: have["both.scan.least"], have["both.scan.most"] = (dict(f(x, key=lambda q: q["value"]), round=".0f") for f in (min, max))
    for s in ("time", "trees"):                                                                                                          # the two timing sessions
        a, b = (have.get("%s.c8.g15.update.%s" % (s, m)) for m in ("core, weighted", "rectangle"))
        if a and b: have[s + ".c8.g15.update_ratio"] = dict(a, value=a["value"] / b["value"], round=".1f", unit="ratio")
    for k in ("update", "certain", "possible", "pages.certain", "pages.possible"):                                                      # the better insertion of the corner points, by itself in every column
        x = [have["trees.c8.g15.%s.%s" % (k, m)] for m in FAMILY[2][1] if "trees.c8.g15.%s.%s" % (k, m) in have]
        if x: have["trees.c8.g15.%s.corner family" % k] = min(x, key=lambda q: q["value"])
    for k, word, sign in (("certain", "more", 1), ("possible", "fewer", -1)):                                                        # our tree against the corner points with eight days laid over one another, in percent
        a, b = (have.get("trees.c8.g15.pages.%s.%s" % (k, m)) for m in ("core, weighted", "corner family"))
        if a and b: have["trees.c8.g15.pages.%s.vs_corner.%s" % (k, word)] = dict(a, value=100 * sign * (a["value"] / b["value"] - 1), round=".0f", unit="percent")
    a, b = (have.get("time.c8.g15.pages.certain.%s" % m) for m in ("core, weighted", "shortest side, weighted"))
    if a and b: have["time.c8.g15.pages.vs_side"] = dict(a, value=a["value"] / b["value"], round="pct0", unit="ratio")
    later(have, runs, code)
    return have


TREES = ("rectangle", "rectangle, best path", "shortest side", "shortest side, weighted", "core", "core, weighted", "corner points", "corner points, best path")


def later(have, runs, code=""):
    """Counted afterwards from the stored rows (questions of the last referee, 26 December 2026): pages that an update reads and writes, the searches that repay
    a slower insertion, the four moments with eight days merged into one, and the fitted pairs of the largest change of the velocity per second and its time."""
    table = lambda n: list(csv.DictReader(open(os.path.join(runs, n)))) if os.path.exists(os.path.join(runs, n)) else []
    for n, tag, gaps in (("structures_ships.csv", "ships.main", (15, 30, 60)), ("structures_corner_ships.csv", "ships.main", (15, 30, 60)), ("structures_aircraft.csv", "aircraft.main", (15,)), ("structures_corner_aircraft.csv", "aircraft.again", (15,))):
        T = [r for r in table(n) if r["part"] == "main"]
        for g in gaps:
            for m in TREES:
                v = [float(r["reads"]) + float(r["writes"]) for r in T if float(r["gap_min"]) == g and r["method"] == m]
                if v: have["%s.g%d.update_pages.%s" % (tag, g, m)] = dict(value=sum(v) / len(v), round=".1f", unit="pages", source="../runs/" + n, code=code)
    for c in (1, 2, 4, 8):                                              # searches for certain answers per update that make up for our insertion, against the rectangle with the usual one
        u, v, q, w = (have.get("trees.c%d.g15.%s" % (c, k)) for k in ("update.core, weighted", "update.rectangle", "certain.rectangle", "certain.core, weighted"))
        if u and v and q and w: have["trees.c%d.g15.repay" % c] = dict(value=(u["value"] - v["value"]) / (q["value"] - w["value"]), round=".1f", unit="searches", source="../runs/time_corner_ships.csv", code=code)
    x = [have["trees.c%d.g15.repay" % c] for c in (1, 2, 4, 8) if "trees.c%d.g15.repay" % c in have]
    if len(x) == 4: have["trees.repay.least"], have["trees.repay.most"] = (f(x, key=lambda q: q["value"]) for f in (min, max))
    T = [r for r in table("time_corner_ships.csv") if float(r["copies"]) == 8 and r["query"] == "certain" and float(r["side"]) in SIDES["ships"]]; last = max((float(r["cp"]) for r in T), default=0)
    for name, own in (("last", lambda r: float(r["cp"]) == last), ("before", lambda r: float(r["cp"]) < last)):      # the last of the four moments, at which our tree has one level more than the corner points (levels_ships.csv), and the three before it
        for m in ("core, weighted", "corner points, best path"):
            v = [float(r["pages"]) / float(r["zones"]) for r in T if r["method"] == m and own(r)]
            if v: have["trees.c8.g15.%s.pages.%s" % (name, m)] = dict(value=sum(v) / len(v), round=".1f", unit="pages", source="../runs/time_corner_ships.csv", code=code)
    places = dict(still=(".3f", ".0f"), slow=(".2f", ".0f"), fast=(".2f", ".0f"), level=(".1f", ".0f"), other=(".1f", ".0f"), unknown=(".0f", ".1f"))      # two digits
    for s, names in (("ships", ("still", "slow", "fast")), ("aircraft", ("level", "other", "unknown"))):      # classes in the order of streams.py; ships without a speed take the pair of the fast ones
        p = os.path.join(runs, "result_%s.json" % s)
        if os.path.exists(p):
            G = json.load(open(p)); G = G.get("result", G)["growth"]
            for i, n in enumerate(names):
                for k, q, r, unit in (("alpha", "acc", places[n][0], "m/s2"), ("sigma", "sat", places[n][1], "s")): have["%s.fit.%s.%s" % (s, n, k)] = dict(value=G[str(i)][q], round=r, unit=unit, source="../runs/result_%s.json" % s, code=code)


def example(path):
    """The four ships of Fig. 1 (c): width of their outer box and of their core from west to east, now and two minutes later."""
    E = list(csv.DictReader(open(path))); at = lambda s, k: [float(r[k]) for r in E if float(r["later_s"]) == s]
    v = {"example.outer_km": max(at(0, "hi_x")) - min(at(0, "lo_x")), "example.core_km": min(at(0, "hi_x")) - max(at(0, "lo_x")), "example.core_later_km": min(at(120, "hi_x")) - max(at(120, "lo_x"))}
    return {k: dict(value=x / 1000, round=".1f", unit="km", source="results/example_page.csv", code="pilot/make_example2.py") for k, x in v.items()}


if __name__ == "__main__":
    d = json.load(open(sys.argv[2])); d["numbers"] = derive(d["numbers"], sys.argv[1], d.get("code_hash", "")); json.dump(d, open(sys.argv[3], "w"), indent=1); print(len(d["numbers"]), "numbers")
