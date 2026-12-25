#!/usr/bin/env python3
"""Checks every statement of our experiments by numbers in exact arithmetic (study/code/verify_theory.py), seconds. With --big more than twenty million cases, some minutes."""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
WORDS = {                                                                 # each statement in words, in place of its number in our text
    "Proposition 1, boxes at rest: which": "boxes at rest: which",
    "Proposition 1 in two dimensions": "the same in two dimensions",
    "Section 4.1: without": "without",
    "Theorem 1, bounds of growing radii": "bounds drawn once hold later, while the radii grow",
    "Theorem 1, entries over leaves, boxes that move and grow": "boxes that move and grow: an entry over leaves never hides an answer",
    "Theorem 1, entries over inner pages": "boxes that move and grow: nor does an entry over inner pages",
    "Theorem 2, larger radii, boxes at rest": "larger radii, boxes at rest: possible answers never read fewer pages, certain ones never more",
    "Theorem 2, boxes that move and grow": "the same for boxes that move and grow",
    "Section 4.3: change": "change",
    "Proposition 2, expected number of pages": "expected number of pages that a zone reads"}

if __name__ == "__main__":
    r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "study", "code", "verify_theory.py"), *sys.argv[1:]], capture_output=True, text=True)
    said = r.stdout
    for old, new in WORDS.items():
        said = said.replace(old, new)
    print(said + r.stderr, end="")
    n = sum(x.startswith("PASS") for x in r.stdout.splitlines())
    print(f"{n} statements hold" if r.returncode == 0 else "a statement failed")
    sys.exit(r.returncode)
