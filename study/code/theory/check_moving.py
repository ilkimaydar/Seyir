"""check_moving.py: try to break the statements of our experiments on boxes that move and grow, in exact arithmetic (fractions).
Written after check_theory.py (which is part of the hashed plan and stays as it is); the two sides of a box may have different radii here.

M1  Theorem 1: the four bounds of an entry drawn at T hold at every later time, fulfil the conditions of Proposition 1, and the two tests
    never skip a page that holds an answer. Without a limit on the acceleration the core still holds.
M2  The same for an entry that is drawn from entries of an inner page, which were themselves drawn at earlier times.
M3  Theorem 2: same centres and velocities, larger radii and slopes at T: a possible query that reads the page still reads it, a certain query
    that skips it still skips it, and none reads it once the core is longer than the zone.
M4  Between two updates the length of the core changes by u (min h' - max l').
Prints one line per statement with the number of cases; exit code 1 if a case fails.
"""
import random, sys, time
from fractions import Fraction as F
from check_theory import growth

bad = 0
def report(name, cases, fails, t0):
    global bad; bad += fails; print("%-3s %-5s cases %8d  counterexamples %d  (%.1f s)" % (name, "PASS" if not fails else "FAIL", cases, fails, time.time() - t0), flush=True)

class Box:
    """One axis of one object: place p and speed v at the report time s0, radius below (rl) and above (rh) with slopes and limits of the acceleration."""
    def __init__(self, R):
        self.p, self.v, self.s0 = F(R.randint(-20, 20), 3), F(R.randint(-9, 9), 4), F(R.randint(0, 30), 5)
        (self.rl, self.dl, self.al), (self.rh, self.dh, self.ah) = growth(R), growth(R)
    def l(self, t): return self.p + self.v * (t - self.s0) - self.rl(t - self.s0)
    def h(self, t): return self.p + self.v * (t - self.s0) + self.rh(t - self.s0)
    def l1(self, t): return self.v - self.dl(t - self.s0)
    def h1(self, t): return self.v + self.dh(t - self.s0)

def draw(sides, A, T):
    """Entry from sides given as (lower side for L-, for L+, upper side for H-, for H+) with their slopes at T. Returns the four bounds as functions."""
    a, b, c, d = zip(*sides); m = lambda f, x, i: f(y[i] for y in x)
    L1 = (m(min, a, 0), m(min, a, 1)); L2 = (m(max, b, 0), m(max, b, 1)); H1 = (m(min, c, 0), m(min, c, 1)); H2 = (m(max, d, 0), m(max, d, 1))
    q = lambda t: F(0) if A is None else A * (t - T) ** 2 / 2
    f = [lambda t: L1[0] + L1[1] * (t - T) - q(t), lambda t: L2[0] + L2[1] * (t - T), lambda t: H1[0] + H1[1] * (t - T), lambda t: H2[0] + H2[1] * (t - T) + q(t)]
    g = [lambda t: L1[1] - (0 if A is None else A * (t - T)), lambda t: L2[1], lambda t: H1[1], lambda t: H2[1] + (0 if A is None else A * (t - T))]
    return f, g

def limit(g):
    a = [x for b in g for x in (b.al, b.ah)]; return None if any(x is None for x in a) else max(a)

def leaf(g, T): return draw([((b.l(T), b.l1(T)),) * 2 + ((b.h(T), b.h1(T)),) * 2 for b in g], limit(g), T)

def holds(g, f, A, t, R):
    """Number of violations of Theorem 1 at time t for the objects g and the bounds f."""
    Lm, Lp, Hm, Hp = (x(t) for x in f); n = 0
    n += any(b.l(t) > Lp or b.h(t) < Hm for b in g)
    if A is None: return n
    n += any(b.l(t) < Lm or b.h(t) > Hp for b in g) + (not (Lm <= Lp and Hm <= Hp and Lm <= Hm and Lp <= Hp))
    a = F(R.randint(-200, 200), 4); z = a + F(R.randint(0, 200), 4)
    n += any(a <= b.l(t) and b.h(t) <= z for b in g) and not (a <= Lp and Hm <= z)
    n += any(b.l(t) <= z and a <= b.h(t) for b in g) and not (Lm <= z and a <= Hp)
    return n

def m1(groups, seed=11):
    t0, R, n, f = time.time(), random.Random(seed), 0, 0
    for _ in range(groups):
        g = [Box(R) for _ in range(R.randint(1, 5))]; T = max(b.s0 for b in g) + F(R.randint(0, 20), 7); e, _s = leaf(g, T)
        for _ in range(8): n += 1; f += holds(g, e, limit(g), T + F(R.randint(0, 300), R.randint(1, 9)), R)
    report("M1", n, f, t0)

def m2(groups, seed=12):
    t0, R, n, f = time.time(), random.Random(seed), 0, 0
    for _ in range(groups):
        G = [[Box(R) for _ in range(R.randint(1, 3))] for _ in range(R.randint(1, 3))]; al = [b for g in G for b in g]; T1 = max(b.s0 for b in al); A = limit(al)
        parts = []
        for g in G:
            T = max(b.s0 for b in g) + (T1 - max(b.s0 for b in g)) * F(R.randint(0, 4), 4); parts.append(leaf(g, T))                       # children drawn at times up to T1
        T2 = T1 + F(R.randint(0, 20), 7); e, _s = draw([tuple((x(T2), y(T2)) for x, y in zip(ff, gg)) for ff, gg in parts], A, T2)
        for _ in range(8): n += 1; f += holds(al, e, A, T2 + F(R.randint(0, 300), R.randint(1, 9)), R)
    report("M2", n, f, t0)

def m3(groups, seed=13):
    t0, R, n, f, m, f4 = time.time(), random.Random(seed), 0, 0, 0, 0
    q = lambda k: F(R.randint(0, k), R.randint(1, 5))
    for _ in range(groups):
        k, A = R.randint(1, 5), q(4); c = [(F(R.randint(-20, 20), 3), F(R.randint(-9, 9), 4)) for _ in range(k)]; r = [(q(9), q(6), q(9), q(6)) for _ in range(k)]           # radius and slope below, above
        r2 = [tuple(x + q(5) for x in y) for y in r]; mk = lambda rr: draw([((p - a, v - a1),) * 2 + ((p + b, v + b1),) * 2 for (p, v), (a, a1, b, b1) in zip(c, rr)], A, F(0))[0]
        e, e2 = mk(r), mk(r2); d = min(v + b1 for (p, v), (a, a1, b, b1) in zip(c, r)) - max(v - a1 for (p, v), (a, a1, b, b1) in zip(c, r))
        for _ in range(12):
            t = q(40); w, y = [x(t) for x in e], [x(t) for x in e2]; m += 1; f4 += (w[2] - w[1]) != (e[2](F(0)) - e[1](F(0))) + t * d
            for _ in range(4):
                a = F(R.randint(-200, 200), 4); s = q(120); z = a + s; n += 1
                f += (w[0] <= z and a <= w[3]) and not (y[0] <= z and a <= y[3]); f += (y[1] >= a and y[2] <= z) and not (w[1] >= a and w[2] <= z); f += (w[1] >= a and w[2] <= z) and w[2] - w[1] > s
    report("M3", n, f, t0); report("M4", m, f4, t0)

if __name__ == "__main__":
    k = 10 if "--big" in sys.argv else 1
    m1(1500 * k); m2(800 * k); m3(1500 * k)
    print("ALL PASS" if not bad else "%d COUNTEREXAMPLES" % bad); sys.exit(bool(bad))
