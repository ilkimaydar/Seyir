#!/usr/bin/env python3
"""Checks every statement of our experiments by numbers in exact arithmetic (study/code/verify_theory.py), seconds. With --big more than twenty million cases, some minutes."""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))

if __name__ == "__main__":
    r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "study", "code", "verify_theory.py"), *sys.argv[1:]], capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    n = sum(x.startswith("PASS") for x in r.stdout.splitlines())
    print(f"{n} statements hold" if r.returncode == 0 else "a statement failed")
    sys.exit(r.returncode)
