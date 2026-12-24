#!/usr/bin/env python3
"""Checks the software: self test with all methods, sources equal to those of the experiments, their unit tests, figures from the result files. One to two minutes."""
import importlib
import os
import pkgutil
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
    r = run("sync_metadata.py", "--check")
    check("name, author, version and addresses are the same in all files", r.returncode == 0, r.stdout.strip())
    import seyir as package
    names = [m.name for m in pkgutil.walk_packages(package.__path__, "seyir.") if not m.name.endswith("selftest")]
    check("every module of the package can be loaded", all(importlib.import_module(n) for n in names), f"{len(names)} modules")
    check("the C++ source equals that of the experiments", text("seyir", "engine", "boxes.cpp") == text("study", "code", "engine", "boxes.cpp"))
    r = run("-m", "pytest", "-q", "-p", "no:cacheprovider", "tests", cwd=os.path.join(ROOT, "study", "code"))
    check("unit tests of the experiments", r.returncode == 0, r.stdout.strip().split("\n")[-1] + (r.stdout[-800:] if r.returncode else ""))
    with tempfile.TemporaryDirectory() as d:
        r = run("plot_seyir_figures.py", "--out", d)
        check("figures", r.returncode == 0, f"{sum(f.endswith('.pdf') for f in os.listdir(d))} drawn" + (r.stdout[-600:] + r.stderr[-600:] if r.returncode else ""))
    print(f"{sum(DONE)} of {len(DONE)} checks passed")
    return 0 if all(DONE) else 1


if __name__ == "__main__":
    sys.exit(main())
