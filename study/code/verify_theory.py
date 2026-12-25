"""verify_theory.py: every statement of our experiments, checked by numbers in exact arithmetic. Seconds, no packages needed.
    python3 verify_theory.py [--big]      --big: more than twenty million cases, some minutes
Prints one line per statement; exit code 1 if a counterexample is found."""
import os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
WHAT = [("check_theory.py", "T1", "Proposition 1, boxes at rest: which entries can hold a certain and which a possible answer"), ("check_theory.py", "T1b", "Proposition 1 in two dimensions"), ("check_theory.py", "C1", "Section 4.1: without a core, the pages read for certain answers are those read for possible ones"),
        ("check_theory.py", "L1", "Theorem 1, bounds of growing radii"), ("check_moving.py", "M1", "Theorem 1, entries over leaves, boxes that move and grow"), ("check_moving.py", "M2", "Theorem 1, entries over inner pages"),
        ("check_theory.py", "T2", "Theorem 2, larger radii, boxes at rest"), ("check_moving.py", "M3", "Theorem 2, boxes that move and grow"), ("check_moving.py", "M4", "Section 4.3: change of the length of a core"), ("check_theory.py", "P3", "Proposition 2, expected number of pages"),
        ("check_older.py", "O1", "Section 2: the core skips every page that a rectangle round inner parts of the regions skips"), ("check_older.py", "O2", "Section 3: growth with the square root of time, where the straight core does lose answers")]
out = {}
for f in ("check_theory.py", "check_moving.py", "check_older.py"):
    p = subprocess.run([sys.executable, "-B", os.path.join(HERE, "theory", f)] + (["--big"] if "--big" in sys.argv else []), capture_output=True, text=True)
    for m in re.finditer(r"^(\w+)\s+(PASS|FAIL)\s+cases\s+(\d+)\s+counterexamples\s+(\d+)", p.stdout, re.M): out[f, m.group(1)] = (m.group(2), int(m.group(3)), int(m.group(4)))
bad = 0
for f, k, name in WHAT:
    r = out.get((f, k), ("NOT RUN", 0, 0)); bad += r[0] != "PASS"; print("%-7s %12s cases, %d counterexamples   %s" % (r[0], format(r[1], ","), r[2], name))
print("ALL PASS" if not bad else "%d NOT PASSED" % bad); sys.exit(bool(bad))
