#!/usr/bin/env python3
"""Checks the later aircraft runs (upg1/, upg2/).

python3 later_check.py                  computes the later numbers again from the stored rows and compares them with results/numbers_later.json. One program
                                        (upg1/recount_u1.py) needs only Python; the other (upg1/numbers_u1.py) also runs if pandas is installed.
python3 later_check.py --rerun FOLDER   also compares the output files of a second run with the stored ones. FOLDER is a copy of study/ in which the
                                        programs of upg1/ and upg2/ have run. Times in microseconds are not compared.
Writes nothing. Ends with 1 if anything differs."""
import csv
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(HERE, "upg1"))


def numbers(*p):
    with open(os.path.join(HERE, *p), encoding="utf-8") as f:
        return json.load(f)["numbers"]


def rows(path):
    with open(path, newline="") as f:
        return [{k: v for k, v in r.items() if k not in ("us", "us_per_update")} for r in csv.DictReader(f)]


def main():
    main_numbers, later = numbers("results", "analysis", "numbers.json"), numbers("results", "numbers_later.json")
    bad = 0
    import recount_u1
    recount_u1.recount({**main_numbers, **later})                      # stops with an error if one value or one key differs
    if importlib.util.find_spec("pandas"):
        import numbers_u1
        new = {k: v for k, v in numbers_u1.numbers(dict(main_numbers)).items() if k.startswith("up.")}
        far = [k for k in set(new) | set(later) if k not in new or k not in later or abs(new[k]["value"] - later[k]["value"]) > 1e-9 * max(1.0, abs(later[k]["value"]))]
        print(f"numbers_u1.py: {len(later)} stored values computed again, {len(far)} differ {sorted(far)[:10] if far else ''}")
        bad += len(far)
    else:
        print("numbers_u1.py: skipped, pandas is not installed")
    if "--rerun" in sys.argv:
        other = os.path.abspath(sys.argv[sys.argv.index("--rerun") + 1])
        for run in ("upg1", "upg2"):
            for name in sorted(os.listdir(os.path.join(HERE, run, "out"))):
                if not name.endswith(".csv"):
                    continue
                q = os.path.join(other, run, "out", name)
                if not os.path.exists(q):
                    print(f"{run}/out/{name}: not in {other}")
                    bad += 1
                    continue
                a, b = rows(os.path.join(HERE, run, "out", name)), rows(q)
                n = abs(len(a) - len(b)) + sum(x != y for x, y in zip(a, b))
                print(f"{run}/out/{name}: {len(a)} stored rows, {n} differ")
                bad += n
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
