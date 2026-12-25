"""check_older.py: two remarks of the manuscript on older work, checked in exact arithmetic (fractions).

O1  Section 2, the TPU-tree (Ding et al. 2008): an entry of it holds a second moving rectangle, drawn round inner parts of the regions of its group, and is skipped if
    the zone misses that rectangle. Whenever this happens, the core of the same group, drawn at the same time, skips the page for certain answers, too. Two levels of
    pages; the inner parts move with the centres, the boxes also grow.
O2  Section 3, growth with the square root of time (Olston and Widom 2000): the radius is concave there and Theorem 1 does not hold. The program counts zones that hold a
    box of the group while the straight core skips the page; there must be some. A core with the term half A u^2 (A: largest fall of a slope after the drawing time)
    loses none. Ages are chosen such that all roots are fractions.
Prints one line per remark with the number of cases; exit code 1 if a case fails."""
import random, sys, time
from fractions import Fraction as F

bad = 0
def report(name, cases, fails, t0, more=""):
    global bad; bad += fails; print("%-3s %-5s cases %8d  counterexamples %d  (%.1f s)%s" % (name, "PASS" if not fails else "FAIL", cases, fails, time.time() - t0, more), flush=True)

def o1(groups, seed=21):
    t0, R, n, f, inner, core = time.time(), random.Random(seed), 0, 0, 0, 0; q = lambda a, b, k=7: F(R.randint(a * k, b * k), k)
    for _ in range(groups):
        kids = []
        for _k in range(R.randint(1, 3)):                                           # leaves, each drawn at time 0: lower and upper sides, inner part, with their speeds
            g = []
            for _i in range(R.randint(1, 4)):
                p, v, r, dr = q(-9, 9), q(-3, 3), q(0, 6), q(0, 2); x, y = sorted((q(0, 1, 20), q(0, 1, 20))); g.append((p - r, v - dr, p + r, v + dr, p - r + 2 * r * x, v, p - r + 2 * r * y, v))
            kids.append(g)
        T = q(0, 4); at = lambda g, i, h: (h(o[i] for o in g) + T * h(o[i + 1] for o in g), h(o[i + 1] for o in g))      # bounds of a leaf at time T, value and speed
        up = [(at(g, 0, max), at(g, 2, min), at(g, 4, min), at(g, 6, max)) for g in kids]                               # core: largest lower, smallest upper side; rectangle round the inner parts
        e = [(h(k[j][0] for k in up), h(k[j][1] for k in up)) for j, h in ((0, max), (1, min), (2, min), (3, max))]      # the entry over the leaves, drawn at T
        for _z in range(8):
            u = q(0, 6); a = q(-30, 30); b = a + q(0, 20); Lp, Hm, lo, hi = (x + u * s for x, s in e); miss = b < lo or hi < a; skip = not (a <= Lp and Hm <= b)
            n += 1; inner += miss; core += skip; f += miss and not skip
            f += skip and any(a <= o[0] + (T + u) * o[1] and o[2] + (T + u) * o[3] <= b for g in kids for o in g)        # the core never loses a certain answer
    report("O1", n, f, t0, "  skipped by the second rectangle %d, by the core %d" % (inner, core))

def o2(groups, seed=22):
    t0, R, n, f, lost = time.time(), random.Random(seed), 0, 0, 0; q = lambda a, b, k=6: F(R.randint(a, b), k)
    for _ in range(groups):
        u = q(1, 60); ob = []
        while len(ob) < R.randint(1, 5):
            d = q(1, 24); x, y = (u / d - d) / 2, (u / d + d) / 2                    # y - x = d and y^2 - x^2 = u: ages x^2 at the drawing time and y^2 at the query
            if x > 0: ob.append((q(-30, 30), q(-6, 6), q(1, 18), x, y))
        lo, hi = max(p - c * x for p, v, c, x, y in ob), min(p + c * x for p, v, c, x, y in ob); dl, dh = max(v - c / (2 * x) for p, v, c, x, y in ob), min(v + c / (2 * x) for p, v, c, x, y in ob)
        A = max(c / (4 * x ** 3) for p, v, c, x, y in ob); Lp, Hm, k = lo + u * dl, hi + u * dh, A * u * u / 2
        for p, v, c, x, y in ob:
            a, b = p + v * u - c * y, p + v * u + c * y; a -= q(0, 3) * c; b += q(0, 3) * c; n += 1                      # a zone that holds this box
            lost += not (a <= Lp and Hm <= b); f += not (a <= Lp + k and Hm - k <= b)
    report("O2", n, f + (not lost), t0, "  zones whose box the straight core loses %d, with the term half A u^2 none" % lost)

if __name__ == "__main__":
    k = 10 if "--big" in sys.argv else 1
    o1(4000 * k); o2(6000 * k)
    print("ALL PASS" if not bad else "%d COUNTEREXAMPLES" % bad); sys.exit(bool(bad))
