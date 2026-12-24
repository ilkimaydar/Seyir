"""Writes the tables of this repository, one CSV per table, from the output of analyse.py. Nothing is measured here.

  python3 make_tables.py ANALYSIS OUT      ANALYSIS: results/analysis or a folder that analyse.py has filled; OUT: any folder"""
import csv
import json
import os
import sys

OTHERS = (("enclosing rectangle", ("rectangle", "rectangle, best path")), ("shortest side", ("shortest side", "shortest side, weighted")), ("time buckets", ("time buckets",)), ("scan", ("scan",)))
OURS = (("core, plain", ("core",)), ("core, weighted", ("core, weighted",)))
STREAMS = (("ships", (1, 5, 15, 30, 60)), ("aircraft", (5, 15)))


def main(folder, out):
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(folder, "numbers.json"), encoding="utf-8") as f:
        n = {k: v["value"] for k, v in json.load(f)["numbers"].items()}

    def rows(name):
        with open(os.path.join(folder, name), newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    def write(name, lines):
        with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, list(lines[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(lines)
        print(name, len(lines), "rows")

    # the streams: means over the test days
    write("streams.csv", [{"stream": s, "minutes": g, "objects": n[f"{s}.main.g{g}.live"], "overlap": n[f"{s}.main.g{g}.over_a_point"], "half_side_m": n[f"{s}.truth.g{g}.half_width_median"], "held": n[f"{s}.truth.g{g}.held"]}
                          for s, gaps in STREAMS for g in gaps])
    # pages of a query; a method with two insertions stands with the better one in every column
    cells = [("ships", q, g) for q in ("certain", "possible") for g in (15, 30, 60)] + [("aircraft", q, 15) for q in ("certain", "possible")]
    write("pages.csv", [{"method": name, **{f"{s}_{q}_{g}": min(n[f"{s}.main.g{g}.{q}.{m}"] for m in members) for s, q, g in cells}} for name, members in (*OTHERS, *OURS)])
    # our tree against the others, with 95 percent intervals
    C = [r for r in rows("curves.csv") if r["part"] == "main" and float(r["look"]) == 0]
    write("ratios.csv", [{"stream": r["source"], "minutes": int(float(r["gap_min"])), "best_other": r["best_rival"],
                          **{a + ("_" + e if e != "r" else ""): r[f"{b}_{e}"] for a, b in (("certain_best", "vs_best"), ("certain_rectangle", "vs_rect"), ("possible_rectangle", "possible")) for e in ("r", "lo", "hi")}} for r in C])
    # the lists against the true places
    T = rows("answers_ships.csv") + rows("answers_aircraft.csv")
    write("truth.csv", [{"stream": r["source"], "minutes": int(float(r["gap_min"])), "zone_km": f"{float(r['side']) / 1000:g}", "certain_wrong": r["certain_wrong"], "possible_missed": r["possible_missed"], "extrapolated": r["dead"], "last_place": r["last"], "certain_found": r["certain_found"], "possible_per_true": r["possible_per_true"]} for r in T])
    # time in main memory, eight days of ships laid over one another
    write("times.csv", [{"method": m, "ships": n["time.c8.g15.live"], **{q: n[f"time.c8.g15.{q}.{m}"] for q in ("certain", "possible", "update") if f"time.c8.g15.{q}.{m}" in n}}
                        for m in ("core, weighted", "rectangle", "rectangle, best path", "shortest side, weighted", "time buckets", "scan")])
    # what we expected before the runs, and what came
    write("expected.csv", [{"expectation": r["hypothesis"], "held": {"PASS": "yes", "FAIL": "no"}[r["result"]], "measured": r["text"].replace("ours", "the core").replace("dead reckoning", "extrapolation")} for r in rows("hypotheses.csv")])


if __name__ == "__main__":
    main(*sys.argv[1:3])
