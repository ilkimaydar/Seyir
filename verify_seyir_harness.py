#!/usr/bin/env python3
"""Checks the software and the numbers: self test with all methods, sources equal to those of the experiments, their unit tests, all numbers again from the raw rows of the runs and of the later aircraft runs, tables, figures. Two to three minutes."""
import importlib
import json
import os
import pkgutil
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.abspath(__file__))
DONE = []


def check(name, good, more=""):
    DONE.append(bool(good))
    print(f"{'PASS' if good else 'FAIL'}  {name} {more}", flush=True)


def run(*cmd, cwd=ROOT):
    return subprocess.run([sys.executable, "-B", *cmd], cwd=cwd, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))


def text(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


def main():
    r = run("-m", "seyir.selftest")
    check("self test", r.returncode == 0, r.stdout.strip().split("\n")[-1] + r.stderr[-400:])
    r = run("-m", "pytest", "-q", "-p", "no:cacheprovider", "tests")
    check("both lists against a plain loop over all objects, on fleets and zones that hypothesis draws", r.returncode == 0, r.stdout.strip().split("\n")[-1] + (r.stdout[-800:] + r.stderr[-400:] if r.returncode else ""))
    r = run("sync_metadata.py", "--check")
    check("name, author, version and addresses are the same in all files", r.returncode == 0, r.stdout.strip())
    import seyir as package
    names = [m.name for m in pkgutil.walk_packages(package.__path__, "seyir.") if not m.name.endswith("selftest")]
    check("every module of the package can be loaded", all(importlib.import_module(n) for n in names), f"{len(names)} modules")
    check("the C++ source equals that of the experiments", text("seyir", "engine", "boxes.cpp") == text("study", "code", "engine", "boxes.cpp"))
    r = run("-m", "pytest", "-q", "-p", "no:cacheprovider", "tests", cwd=os.path.join(ROOT, "study", "code"))
    check("unit tests of the experiments", r.returncode == 0, r.stdout.strip().split("\n")[-1] + (r.stdout[-800:] if r.returncode else ""))
    code, runs = os.path.join(ROOT, "study", "code"), os.path.join(ROOT, "study", "results", "runs")
    with tempfile.TemporaryDirectory() as d:
        r = run("analyse.py", runs, os.path.join(d, "analysis"), cwd=code)
        new, old = (json.loads(text(p, "numbers.json"))["numbers"] if r.returncode == 0 else {} for p in (os.path.join(d, "analysis"), os.path.join(ROOT, "study", "results", "analysis")))
        far = [k for k, v in old.items() if k not in new or abs(new[k]["value"] - v["value"]) > 1e-9 * max(1, abs(v["value"]))]
        check("all numbers again from the raw rows of the runs", r.returncode == 0 and old and not far, f"{len(old) - len(far)} of {len(old)} equal the stored ones" + r.stderr[-400:])
        r = run("recount.py", runs, os.path.join(ROOT, "study", "results", "numbers.json"), cwd=code)
        check("the stated numbers from a second program that shares no code with the first", r.returncode == 0, re.sub(r", (\d+) numbers of another kind.*", r", \1 more do not come from these rows", r.stdout.strip().split("\n")[-1]) + r.stderr[-400:])
        r = run("make_tables.py", os.path.join(d, "analysis"), os.path.join(d, "tables"), cwd=code)
        made = sorted(os.listdir(os.path.join(d, "tables"))) if r.returncode == 0 else []
        check("tables from these numbers", made and all(open(os.path.join(d, "tables", f), encoding="utf-8").read() == text("results_seyir", "tables", f) for f in made), f"{len(made)} files equal the stored ones" + r.stderr[-400:])
        r = run("export_seyir_tables.py", "--out", os.path.join(d, "printed"))
        check("printed tables", r.returncode == 0 and text(d, "printed", "tables.md") == text("results_seyir", "tables", "tables.md"), r.stderr[-400:])
    r = run("later_check.py", cwd=os.path.join(ROOT, "study"))
    check("the numbers of the later aircraft runs again from their stored rows", r.returncode == 0, "; ".join(r.stdout.strip().split("\n")) + r.stderr[-600:])
    with tempfile.TemporaryDirectory() as d:
        r = run("plot_seyir_figures.py", "--out", d)
        check("figures", r.returncode == 0, f"{sum(f.endswith('.pdf') for f in os.listdir(d))} drawn" + (r.stdout[-600:] + r.stderr[-600:] if r.returncode else ""))
    print(f"{sum(DONE)} of {len(DONE)} checks passed")
    return 0 if all(DONE) else 1


if __name__ == "__main__":
    sys.exit(main())
