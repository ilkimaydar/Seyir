"""check_theory.py: try to break the statements of our experiments on small cases, in exact arithmetic (integers and fractions).

L1  Bounds drawn at time tau hold at every later time, for every convex growth of the radius.
T1  What an entry decides: with (L-, H+) and (L+, H-) stored, a zone [a, b] can hold a box of the group iff a <= L+ and H- <= b on every
    axis, and can meet one iff L- <= b and a <= H+ on every axis. "Can" means: some box that respects the four numbers does it.
C1  An entry that stores only the outer pair can rule out certain answers only where it rules out possible ones.
T2  Larger radii with the same centres: every page read for a possible query is still read, no new page is read for a certain query, and
    none once the core is longer than the zone.
P3  Number of zone positions that read a page: the product formula (counted on the integer grid).
Prints one line per statement with the number of cases; exit code 1 if a case fails.
"""
import itertools, random, sys, time
from fractions import Fraction as F

bad = 0
def report(name, cases, fails, t0):
    global bad; bad += fails; print("%-3s %-9s cases %9d  counterexamples %d  (%.1f s)" % (name, "PASS" if not fails else "FAIL", cases, fails, time.time() - t0), flush=True)

def numbers(g):                                          # the four numbers of a group of intervals (l, h) on one axis
    return min(x[0] for x in g), max(x[0] for x in g), min(x[1] for x in g), max(x[1] for x in g)          # L-, L+, H-, H+

# ---------------------------------------------------------------- T1 and C1 on one axis: every group of up to three intervals on 0..M
def t1_axis(M=6):
    t0 = time.time(); I = [(l, h) for l in range(M + 1) for h in range(l, M + 1)]; Z = [(a, b) for a in range(-1, M + 2) for b in range(a, M + 2)]
    seen, n, f, fc = set(), 0, 0, 0
    for k in (1, 2, 3):
        for g in itertools.combinations_with_replacement(I, k): seen.add(numbers(g))
    for lm, lp, hm, hp in seen:
        K = [(l, h) for l, h in I if lm <= l <= lp and hm <= h <= hp]                                      # boxes that respect the four numbers
        O = [(l, h) for l, h in I if lm <= l and h <= hp]                                                   # boxes that respect the outer pair only
        for a, b in Z:
            inside = any(a <= l and h <= b for l, h in K); meets = any(l <= b and a <= h for l, h in K); n += 1
            f += inside != (a <= lp and hm <= b); f += meets != (lm <= b and a <= hp)
            fc += any(a <= l and h <= b for l, h in O) != (lm <= b and a <= hp)                             # C1: same condition as "meets"
    report("T1", n, f, t0); report("C1", n, fc, t0); return seen

# ---------------------------------------------------------------- T1 on two axes, random groups, all zones and all candidate boxes of a small grid
def t1_plane(M=4, groups=400, seed=1):
    t0 = time.time(); R = random.Random(seed); I = [(l, h) for l in range(M + 1) for h in range(l, M + 1)]; n = f = 0
    for _ in range(groups):
        g = [(R.choice(I), R.choice(I)) for _ in range(R.randint(1, 4))]; N = [numbers([b[j] for b in g]) for j in (0, 1)]
        K = [[(l, h) for l, h in I if N[j][0] <= l <= N[j][1] and N[j][2] <= h <= N[j][3]] for j in (0, 1)]
        for z in itertools.product(I, I):
            inside = any(all(z[j][0] <= b[j][0] and b[j][1] <= z[j][1] for j in (0, 1)) for b in itertools.product(*K)); rule = all(z[j][0] <= N[j][1] and N[j][2] <= z[j][1] for j in (0, 1))
            meets = any(all(b[j][0] <= z[j][1] and z[j][0] <= b[j][1] for j in (0, 1)) for b in itertools.product(*K)); rule2 = all(N[j][0] <= z[j][1] and z[j][0] <= N[j][3] for j in (0, 1))
            n += 1; f += inside != rule; f += meets != rule2
            for b in g: f += all(z[j][0] <= b[j][0] and b[j][1] <= z[j][1] for j in (0, 1)) and not rule    # a certain answer is never missed
    report("T1b", n, f, t0)

# ---------------------------------------------------------------- L1: random convex growth, exact fractions
def growth(R):
    """r(s), right derivative r'(s), curvature bound. Either acceleration up to a speed cap, or a convex polygon (no curvature bound: then
    only the core is tested), or a line."""
    q = lambda a, b: F(R.randint(a, b), R.randint(1, 7))
    k = R.randint(0, 2); e, b = q(0, 9), q(0, 5)
    if k == 0: return (lambda s: e + b * s), (lambda s: b), F(0)
    if k == 1:
        al, sat = q(1, 6), q(1, 9)
        return (lambda s: e + b * s + al * min(s, sat) * (2 * s - min(s, sat)) / 2), (lambda s: b + al * min(s, sat)), al
    kn = sorted({q(1, 30) for _ in range(3)}); sl = sorted(q(0, 8) for _ in range(len(kn) + 1))
    def r(s):
        v, last = e, F(0)
        for x, m in zip(kn + [None], sl):
            if x is None or s <= x: return v + m * (s - last)
            v += m * (x - last); last = x
    return r, (lambda s: sl[sum(1 for x in kn if x <= s)]), None

def l1(groups=1500, seed=2):
    t0 = time.time(); R = random.Random(seed); n = f = 0
    for _ in range(groups):
        g = []
        for _ in range(R.randint(1, 5)): g.append((F(R.randint(-20, 20), 3), F(R.randint(-9, 9), 4), F(R.randint(0, 30), 5), *growth(R)))   # position, speed, report time, radius
        tau = max(x[2] for x in g) + F(R.randint(0, 20), 7); A = None if any(x[5] is None for x in g) else max(x[5] for x in g)
        c = lambda x, t: x[0] + x[1] * (t - x[2]); lo = lambda x, t: c(x, t) - x[3](t - x[2]); hi = lambda x, t: c(x, t) + x[3](t - x[2])
        dl = [x[1] - x[4](tau - x[2]) for x in g]; dh = [x[1] + x[4](tau - x[2]) for x in g]; l0 = [lo(x, tau) for x in g]; h0 = [hi(x, tau) for x in g]
        for _ in range(12):
            u = F(R.randint(0, 400), R.randint(1, 9)); t = tau + u
            for x in g:
                n += 1; f += not (lo(x, t) <= max(l0) + max(dl) * u and hi(x, t) >= min(h0) + min(dh) * u)
                if A is not None: f += not (lo(x, t) >= min(l0) + min(dl) * u - A * u * u / 2 and hi(x, t) <= max(h0) + max(dh) * u + A * u * u / 2)
    report("L1", n, f, t0)

# ---------------------------------------------------------------- T2 and P3 on one axis with integer centres and radii
def t2(groups=6000, seed=3):
    t0 = time.time(); R = random.Random(seed); n = f = m = fp = 0
    for _ in range(groups):
        k = R.randint(1, 5); c = [R.randint(-8, 8) for _ in range(k)]; r = [R.randint(0, 6) for _ in range(k)]; r2 = [x + R.randint(0, 5) for x in r]
        A, B = numbers([(x - y, x + y) for x, y in zip(c, r)]), numbers([(x - y, x + y) for x, y in zip(c, r2)])
        f += (B[3] - B[0]) < (A[3] - A[0]); f += (B[2] - B[1]) < (A[2] - A[1])
        for s in range(0, 14):
            pos = cer = 0
            for a in range(-40, 41):
                b = a + s; p1, p2 = A[0] <= b and a <= A[3], B[0] <= b and a <= B[3]; q1, q2 = a <= A[1] and A[2] <= b, a <= B[1] and B[2] <= b
                n += 1; f += p1 and not p2; f += q2 and not q1; f += q2 and s < B[2] - B[1]; pos += p1; cer += q1
            m += 1; fp += pos != (A[3] - A[0]) + s + 1; fp += cer != max(0, s + A[1] - A[2] + 1)            # P3 on the grid: lengths plus one
    report("T2", n, f, t0); report("P3", m, fp, t0)

if __name__ == "__main__":
    big = "--big" in sys.argv
    t1_axis(8 if big else 6); t1_plane(4, 3000 if big else 60); l1(20000 if big else 1500); t2(20000 if big else 1500)
    print("ALL PASS" if not bad else "%d COUNTEREXAMPLES" % bad); sys.exit(bool(bad))
