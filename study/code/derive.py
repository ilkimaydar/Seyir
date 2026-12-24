"""derive.py: the printed numbers that need one more step after analyse.py: the better insertion of each rival, extremes over all settings,
differences in percent, inner pages, and the comparison with the public tree. The manuscript and the notebook use the same function.

  python3 derive.py RUNS NUMBERS.json OUT.json      adds them to the output of analyse.py"""
import csv, json, os, re, sys

SIDES = dict(ships=(1e3, 2e3, 5e3, 1e4, 2e4), aircraft=(2e4, 5e4, 1e5, 2e5)); FAMILY = (("Enclosing rectangle", ("rectangle", "rectangle, best path")), ("Shortest side", ("shortest side", "shortest side, weighted")), ("Time buckets", ("time buckets",)), ("Scan", ("scan",)), ("Core, plain", ("core",)), ("Core, weighted", ("core, weighted",)))


def derive(have, runs, code=""):
    """Adds the derived numbers to have (key: dict with value, round, unit, source) and returns it."""
    for f, two in (("rectangle family", FAMILY[0][1]), ("side family", FAMILY[1][1])):                                                 # in every column the member with fewer pages for this kind of answer: the best that the rival can do
        for a in ("certain", "possible"):
            for k in [k for k in list(have) if any(k.endswith(".%s.%s" % (a, q)) for q in two) and ".variant." not in k]:
                b = k[:k.rindex(".%s." % a)]; have["%s.%s.%s" % (b, a, f)] = min((have["%s.%s.%s" % (b, a, q)] for q in two if "%s.%s.%s" % (b, a, q) in have), key=lambda v: v["value"])
    for k in have:
        if k.endswith(".held"): have[k] = dict(have[k], round="pct2")                                                             # 99.945 and 99.95 percent are told apart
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
        for k, v in (("public.plain_more", 100 * (t["own"] / t["public"] - 1)), ("public.best_fewer", 100 * (1 - t["own_best_path"] / t["public"]))): have[k] = dict(value=v, round=".0f", unit="percent", source="../runs/public_tree.json", code=code)
    W = [re.compile(r"(\w+)\.main\.g30\.variant\.core, weight [\d.]+\.(certain|possible)$").match(k) for k in have]                             # the largest change by another weight, and changes in percent
    for s, q in sorted({m.groups() for m in W if m}): have["%s.weights.%s.most" % (s, q)] = dict(value=max(100 * abs(have[m.group(0)]["value"] - 1) for m in W if m and m.groups() == (s, q)), round=".1f", unit="percent", source="../runs/pages_%s.csv" % s, code=code)
    for k in [k for k in list(have) if re.search(r"\.variant\..*\.(certain|possible)$|\.look\d+\.g30\.possible$", k)]: have[k + ".more"] = dict(have[k], value=100 * (have[k]["value"] - 1), round=".0f", unit="percent")
    return have


def example(path):
    """The four ships of Fig. 1 (c): width of their outer box and of their core from west to east, now and two minutes later."""
    E = list(csv.DictReader(open(path))); at = lambda s, k: [float(r[k]) for r in E if float(r["later_s"]) == s]
    v = {"example.outer_km": max(at(0, "hi_x")) - min(at(0, "lo_x")), "example.core_km": min(at(0, "hi_x")) - max(at(0, "lo_x")), "example.core_later_km": min(at(120, "hi_x")) - max(at(120, "lo_x"))}
    return {k: dict(value=x / 1000, round=".1f", unit="km", source="results/example_page.csv", code="pilot/make_example2.py") for k, x in v.items()}


if __name__ == "__main__":
    d = json.load(open(sys.argv[2])); d["numbers"] = derive(d["numbers"], sys.argv[1], d.get("code_hash", "")); json.dump(d, open(sys.argv[3], "w"), indent=1); print(len(d["numbers"]), "numbers")
