// boxes.cpp: main-memory page index for boxes that move and grow between two reports.
//
// An object reports at time t: position (x, y), velocity (vx, vy) and four error terms. At a later time
// t + s its box is, on each axis,  [c(s) - r(s), c(s) + r(s)]  with  c(s) = x + vx s  and the radius
//   r(s) = eps + beta s + alpha m (2 s - m) / 2,   m = min(s, sat).
// eps: position error; beta: velocity error; alpha: bound on the acceleration; sat: time after which the change of the
// velocity has reached its own bound alpha sat (then the radius grows on a line). alpha = 0 gives the plain speed bound.
// The radius is convex in time: a tangent stays below it, and r'' is at most alpha.
//
// One tree, five kinds of index entry (what a page remembers about a group of boxes):
//   OUTER   lowest lower side and highest upper side (the time-parameterized rectangle of the TPR-tree)
//   SIDE    OUTER and the shortest side of a box in the group (the rule of the U-tree, carried over to motion)
//   RADIUS  box of the centres, smallest and largest radius
//   CORE    OUTER and the core: the highest lower side and the lowest upper side of the group
//   CORE1   CORE in the entries that point to leaf pages, OUTER in all entries above
//   INNER   OUTER, the core and the shortest side
//   INNER1  INNER in the entries that point to leaf pages, OUTER in all entries above
// Corner points (group < 0): the entries of CORE, but the tree takes each box for one moving point in four dimensions, its lower and its
//   upper side on both axes, and groups these points by the usual cost, split and reinsertion of the TPR-tree in four dimensions.
// Kind 2 of a query: certain answers with one more test, a page is also skipped if the zone is shorter than the core was when it was drawn.
// Outer bounds are quadratic, core bounds linear in time; they are drawn tight whenever the page is written.
// Rivals in the same file: linear scan, and time buckets with speed classes over a hashed grid.
//
// Compile: g++ -O3 -march=native -ffp-contract=off -fno-math-errno -fno-trapping-math -shared -fPIC boxes.cpp -o libboxes.so
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <queue>
#include <unordered_map>
#include <vector>
#include <ctime>

typedef uint32_t u32;
static const u32 NIL = 0xffffffffu;
static const int PAGE = 4096, HEAD = 64, BODY = PAGE - HEAD;
enum Fmt { OUTER = 0, SIDE = 1, RADIUS = 2, CORE = 3, CORE1 = 4, INNER = 5, INNER1 = 6 };
enum { LEAFCAP = BODY / 40 };                                  // 100 objects of 40 bytes
static const int MAXCAP = 128;

static double now_s() { timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts); return ts.tv_sec + 1e-9 * ts.tv_nsec; }

// ---------------------------------------------------------------- numbers that are stored in 4 bytes, rounded outward
static const double SLACK = 1e-3;                              // metres; far above the error of double arithmetic here
static inline float down(double x, double m) { float f = (float)(x - m); while ((double)f > x - m) f = std::nextafterf(f, -INFINITY); return f; }
static inline float up(double x, double m) { float f = (float)(x + m); while ((double)f < x + m) f = std::nextafterf(f, INFINITY); return f; }

// ---------------------------------------------------------------- a bound of a group, in double, at a reference time
struct Bound {
    double lo[2], hi[2], vlo[2], vhi[2], amax;                 // outer: lo' = vlo, lo'' = -amax ; hi' = vhi, hi'' = +amax
    double L2[2], H2[2], vL2[2], vH2[2];                       // core: highest lower side, lowest upper side (lines)
    double m0, m1;                                             // smallest radius: at least m0 + m1 s
    double c1[2], c2[2], w1[2], w2[2];                         // box of the centres and its speeds
    double e0, e1, ea;                                         // largest radius
    u32 cnt;
    void clear() {
        for (int j = 0; j < 2; j++) {
            lo[j] = vlo[j] = H2[j] = vH2[j] = c1[j] = w1[j] = INFINITY;
            hi[j] = vhi[j] = L2[j] = vL2[j] = c2[j] = w2[j] = -INFINITY;
        }
        amax = -INFINITY; m0 = m1 = INFINITY; e0 = e1 = ea = -INFINITY; cnt = 0;
    }
    void add(const Bound& b) {
        for (int j = 0; j < 2; j++) {
            lo[j] = std::min(lo[j], b.lo[j]); vlo[j] = std::min(vlo[j], b.vlo[j]);
            hi[j] = std::max(hi[j], b.hi[j]); vhi[j] = std::max(vhi[j], b.vhi[j]);
            L2[j] = std::max(L2[j], b.L2[j]); vL2[j] = std::max(vL2[j], b.vL2[j]);
            H2[j] = std::min(H2[j], b.H2[j]); vH2[j] = std::min(vH2[j], b.vH2[j]);
            c1[j] = std::min(c1[j], b.c1[j]); w1[j] = std::min(w1[j], b.w1[j]);
            c2[j] = std::max(c2[j], b.c2[j]); w2[j] = std::max(w2[j], b.w2[j]);
        }
        amax = std::max(amax, b.amax);
        m0 = std::min(m0, b.m0); m1 = std::min(m1, b.m1);
        e0 = std::max(e0, b.e0); e1 = std::max(e1, b.e1); ea = std::max(ea, b.ea);
        cnt += b.cnt;
    }
};

struct Obj { float t, x, y, vx, vy, eps, beta, alpha, sat; };

static inline double radius(double eps, double beta, double alpha, double sat, double s) { double m = s < sat ? s : sat; return eps + beta * s + 0.5 * alpha * m * (2 * s - m); }

static inline void obj_bound(const Obj& o, double now, Bound& b) {   // the box of one object, seen from time now
    double d = now - o.t, r = radius(o.eps, o.beta, o.alpha, o.sat, d), rv = o.beta + (double)o.alpha * std::min(d, (double)o.sat);
    double c[2] = {o.x + (double)o.vx * d, o.y + (double)o.vy * d}, v[2] = {o.vx, o.vy};
    for (int j = 0; j < 2; j++) {
        b.lo[j] = b.L2[j] = c[j] - r; b.hi[j] = b.H2[j] = c[j] + r;
        b.vlo[j] = b.vL2[j] = v[j] - rv; b.vhi[j] = b.vH2[j] = v[j] + rv;
        b.c1[j] = b.c2[j] = c[j]; b.w1[j] = b.w2[j] = v[j];
    }
    b.amax = b.ea = d < o.sat ? o.alpha : 0; b.m0 = b.e0 = r; b.m1 = b.e1 = rv; b.cnt = 1;
}

// ---------------------------------------------------------------- pages
struct alignas(64) Page {
    int32_t level; int32_t n; u32 parent; u32 pad[13];
    float w[BODY / 4];
};
static_assert(sizeof(Page) == PAGE, "page size");

struct Leaf {                                                    // view of a leaf page
    u32* id; float *t, *x, *y, *vx, *vy, *eps, *beta, *alpha, *sat;
    explicit Leaf(Page& p) {
        float* f = p.w; id = (u32*)f; f += LEAFCAP; t = f; f += LEAFCAP; x = f; f += LEAFCAP; y = f; f += LEAFCAP; vx = f; f += LEAFCAP;
        vy = f; f += LEAFCAP; eps = f; f += LEAFCAP; beta = f; f += LEAFCAP; alpha = f; f += LEAFCAP; sat = f;
    }
    Obj get(int i) const { return Obj{t[i], x[i], y[i], vx[i], vy[i], eps[i], beta[i], alpha[i], sat[i]}; }
    void set(int i, u32 k, const Obj& o) { id[i] = k; t[i] = o.t; x[i] = o.x; y[i] = o.y; vx[i] = o.vx; vy[i] = o.vy; eps[i] = o.eps; beta[i] = o.beta; alpha[i] = o.alpha; sat[i] = o.sat; }
    void copy(int i, int k) { set(i, id[k], get(k)); }
};

static int entry_words(int f) { return f == OUTER ? 12 : f == SIDE ? 14 : f == RADIUS ? 16 : f == CORE ? 20 : 22; }

struct Inner {                                                   // view of an inner page: arrays of cap values per field
    int cap, f; float* w;
    Inner(Page& p, int fmt) : f(fmt), w(p.w) { cap = std::min(MAXCAP, (BODY / 4) / entry_words(fmt)); }
    u32& child(int i) const { return ((u32*)w)[i]; }
    u32& cnt(int i) const { return ((u32*)w)[cap + i]; }
    float* a(int k) const { return w + (size_t)cap * k; }        // field k: 2 = reference time, 3.. = numbers of the format
    void copy(int i, int k) const { int m = entry_words(f); for (int q = 0; q < m; q++) w[(size_t)cap * q + i] = w[(size_t)cap * q + k]; }
    void set(int i, u32 ch, const Bound& b, double now) const {
        child(i) = ch; cnt(i) = b.cnt; a(2)[i] = (float)now;     // times are multiples of 1/64 s, exact in 4 bytes
        const double M = SLACK, Z = 0.0; int k = 3;
        if (f == RADIUS) {
            for (int j = 0; j < 2; j++) a(k++)[i] = down(b.c1[j], M);
            for (int j = 0; j < 2; j++) a(k++)[i] = up(b.c2[j], M);
            for (int j = 0; j < 2; j++) a(k++)[i] = down(b.w1[j], Z);
            for (int j = 0; j < 2; j++) a(k++)[i] = up(b.w2[j], Z);
            a(k++)[i] = down(b.m0, M); a(k++)[i] = down(b.m1, Z);
            a(k++)[i] = up(b.e0, M); a(k++)[i] = up(b.e1, Z); a(k++)[i] = up(b.ea, Z);
            return;
        }
        for (int j = 0; j < 2; j++) a(k++)[i] = down(b.lo[j], M);
        for (int j = 0; j < 2; j++) a(k++)[i] = up(b.hi[j], M);
        for (int j = 0; j < 2; j++) a(k++)[i] = down(b.vlo[j], Z);
        for (int j = 0; j < 2; j++) a(k++)[i] = up(b.vhi[j], Z);
        a(k++)[i] = up(b.amax, Z);
        if (f == SIDE) { a(k++)[i] = down(b.m0, M); a(k++)[i] = down(b.m1, Z); }
        if (f == CORE || f == INNER) {
            for (int j = 0; j < 2; j++) a(k++)[i] = up(b.L2[j], M);
            for (int j = 0; j < 2; j++) a(k++)[i] = down(b.H2[j], M);
            for (int j = 0; j < 2; j++) a(k++)[i] = up(b.vL2[j], Z);
            for (int j = 0; j < 2; j++) a(k++)[i] = down(b.vH2[j], Z);
            if (f == INNER) { a(k++)[i] = down(b.m0, M); a(k++)[i] = down(b.m1, Z); }
        }
    }
    void get(int i, double now, Bound& b) const {                // the stored bound, seen from time now (now >= reference time)
        double s = now - a(2)[i], hs = 0.5 * s * s; b.cnt = cnt(i); int k = 3;
        if (f == RADIUS) {
            for (int j = 0; j < 2; j++) {
                b.w1[j] = a(k + 4 + j)[i]; b.w2[j] = a(k + 6 + j)[i];
                b.c1[j] = a(k + j)[i] + b.w1[j] * s; b.c2[j] = a(k + 2 + j)[i] + b.w2[j] * s;
            }
            b.m1 = a(k + 9)[i]; b.m0 = a(k + 8)[i] + b.m1 * s;
            b.ea = a(k + 12)[i]; b.e1 = a(k + 11)[i] + b.ea * s; b.e0 = a(k + 10)[i] + (double)a(k + 11)[i] * s + b.ea * hs;
            for (int j = 0; j < 2; j++) {
                b.lo[j] = b.c1[j] - b.e0; b.hi[j] = b.c2[j] + b.e0; b.vlo[j] = b.w1[j] - b.e1; b.vhi[j] = b.w2[j] + b.e1;
                b.L2[j] = b.c2[j] - b.m0; b.H2[j] = b.c1[j] + b.m0; b.vL2[j] = b.w2[j] - b.m1; b.vH2[j] = b.w1[j] + b.m1;
            }
            b.amax = b.ea; return;
        }
        double A = a(k + 8)[i]; b.amax = A;
        for (int j = 0; j < 2; j++) {
            double v1 = a(k + 4 + j)[i], v2 = a(k + 6 + j)[i];
            b.lo[j] = a(k + j)[i] + v1 * s - A * hs; b.vlo[j] = v1 - A * s;
            b.hi[j] = a(k + 2 + j)[i] + v2 * s + A * hs; b.vhi[j] = v2 + A * s;
        }
        // what the format does not know is set to the weakest value that is still true
        b.m0 = b.m1 = 0; b.e0 = b.e1 = b.ea = 0;
        for (int j = 0; j < 2; j++) { b.L2[j] = b.hi[j]; b.vL2[j] = b.vhi[j]; b.H2[j] = b.lo[j]; b.vH2[j] = b.vlo[j]; b.c1[j] = b.lo[j]; b.c2[j] = b.hi[j]; b.w1[j] = b.vlo[j]; b.w2[j] = b.vhi[j]; }
        k += 9;
        if (f == SIDE) { b.m1 = a(k + 1)[i]; b.m0 = a(k)[i] + b.m1 * s; }
        if (f == INNER) { b.m1 = a(k + 9)[i]; b.m0 = a(k + 8)[i] + b.m1 * s; }
        if (f == CORE || f == INNER) for (int j = 0; j < 2; j++) {
            b.vL2[j] = a(k + 4 + j)[i]; b.vH2[j] = a(k + 6 + j)[i];
            b.L2[j] = a(k + j)[i] + b.vL2[j] * s; b.H2[j] = a(k + 2 + j)[i] + b.vH2[j] * s;
        }
    }
};

struct Zone { double a[2], b[2]; };
struct Answer { std::vector<u32>* out; uint64_t pages, leaves; std::vector<u32>* trace = nullptr; };

// ---------------------------------------------------------------- the tree
struct Tree {
    int fmt, minleaf; double H, Q; int path, reins; double group; bool four;
    std::vector<Page*> pg; std::vector<u32> freep; u32 root;
    std::vector<u32> leaf_of;                                   // object -> leaf page
    std::vector<u32> sr, sw; u32 epoch; uint64_t reads, writes; // pages touched by updates
    uint64_t n_updates, n_splits; uint32_t reins_done;
    size_t live;

    int fmt_at(int level) const { return fmt == CORE1 ? (level == 1 ? CORE : OUTER) : fmt == INNER1 ? (level == 1 ? INNER : OUTER) : fmt; }
    int cap(int level) const { return level == 0 ? (int)LEAFCAP : std::min(MAXCAP, (BODY / 4) / entry_words(fmt_at(level))); }
    int minfill(int level) const { return std::max(2, (int)(0.4 * cap(level))); }
    Inner inner(Page& p) const { return Inner(p, fmt_at(p.level)); }

    Tree(int f, double H_, double Q_, int path_, int reins_, double group_) : fmt(f), H(H_), Q(Q_), path(path_), reins(reins_), group(std::max(0.0, group_)), four(group_ < 0), epoch(1), reads(0), writes(0), n_updates(0), n_splits(0), reins_done(0), live(0) { root = alloc(0); }
    ~Tree() { for (Page* p : pg) free(p); }
    u32 alloc(int level) {
        u32 k;
        if (!freep.empty()) { k = freep.back(); freep.pop_back(); }
        else { k = pg.size(); Page* p = (Page*)aligned_alloc(PAGE, PAGE); pg.push_back(p); sr.push_back(0); sw.push_back(0); }
        memset(pg[k], 0, PAGE); pg[k]->level = level; pg[k]->n = 0; pg[k]->parent = NIL; return k;
    }
    void R(u32 k) { if (sr[k] != epoch) { sr[k] = epoch; reads++; } }
    void W(u32 k) { if (sw[k] != epoch) { sw[k] = epoch; writes++; } }

    // expected cost of a group over the horizon: integral of the area met by zones of side Q
    double cost(const double* lo, const double* hi, const double* vlo, const double* vhi, double A) const {
        static const double g[3] = {0.5 - 0.3872983346207417, 0.5, 0.5 + 0.3872983346207417}, c[3] = {5.0 / 18, 8.0 / 18, 5.0 / 18};
        double sum = 0;
        for (int k = 0; k < 3; k++) {
            double s = g[k] * H, p = 1;
            for (int j = 0; j < 2; j++) p *= (hi[j] - lo[j]) + (vhi[j] - vlo[j]) * s + A * s * s + Q;
            sum += c[k] * p;
        }
        return sum;
    }
    // the same for points in four dimensions: extent of the lower and of the upper sides on both axes, each longer by Q
    double cost4(const Bound& b) const {
        static const double g[3] = {0.5 - 0.3872983346207417, 0.5, 0.5 + 0.3872983346207417}, c[3] = {5.0 / 18, 8.0 / 18, 5.0 / 18};
        double sum = 0;
        for (int k = 0; k < 3; k++) {
            double s = g[k] * H, q = 0.5 * b.amax * s * s, p = 1;
            for (int j = 0; j < 2; j++) p *= ((b.L2[j] - b.lo[j]) + (b.vL2[j] - b.vlo[j]) * s + q + Q) * ((b.hi[j] - b.H2[j]) + (b.vhi[j] - b.vH2[j]) * s + q + Q);
            sum += c[k] * p;
        }
        return sum;
    }
    double cost(const Bound& b) const {
        if (four) return cost4(b);
        double c = cost(b.lo, b.hi, b.vlo, b.vhi, b.amax);
        if (group > 0) {                                         // share of the zones that ask for certain answers
            static const double g[3] = {0.5 - 0.3872983346207417, 0.5, 0.5 + 0.3872983346207417}, w[3] = {5.0 / 18, 8.0 / 18, 5.0 / 18};
            double sum = 0;
            for (int k = 0; k < 3; k++) {
                double s = g[k] * H, m2 = 2 * (b.m0 + b.m1 * s), p = 1;
                if (m2 > Q) continue;                             // every box is longer than the zone
                for (int j = 0; j < 2; j++) {
                    double hs = 0.5 * b.amax * s * s, l = std::min(b.L2[j] + b.vL2[j] * s, b.hi[j] + b.vhi[j] * s + hs - m2), h = std::max(b.H2[j] + b.vH2[j] * s, b.lo[j] + b.vlo[j] * s - hs + m2);
                    p *= std::max(0.0, l - h + Q);
                }
                sum += w[k] * p;
            }
            c = (1 - group) * c + group * sum;
        }
        return c;
    }
    void bound_of(u32 k, double now, Bound& b) const {
        Page& p = *pg[k]; b.clear(); Bound e;
        if (p.level == 0) { Leaf L(p); for (int i = 0; i < p.n; i++) { obj_bound(L.get(i), now, e); b.add(e); } }
        else { Inner I = inner(p); for (int i = 0; i < p.n; i++) { I.get(i, now, e); b.add(e); } }
    }
    int slot_of(u32 par, u32 k) const { Inner I = inner(*pg[par]); for (int i = 0; i < pg[par]->n; i++) if (I.child(i) == k) return i; fprintf(stderr, "lost page\n"); abort(); }
    void tighten_up(u32 k, double now) {                        // draw all bounds on the way to the root tight at time now
        while (pg[k]->parent != NIL) {
            u32 q = pg[k]->parent; Bound b; bound_of(k, now, b); R(q); Inner I = inner(*pg[q]); I.set(slot_of(q, k), k, b, now); W(q); k = q;
        }
    }
    struct Item { u32 key; Bound b; Obj o; };                   // key: object or page
    // costs of all entries of page k with and without the new member
    void increases(u32 k, const Bound& e, double now, double* inc, double* c0) const {
        Page& p = *pg[k]; Inner I = inner(p); int n = p.n;
        if (group > 0 || four) { for (int i = 0; i < n; i++) { Bound b; I.get(i, now, b); c0[i] = cost(b); b.add(e); inc[i] = cost(b) - c0[i]; } return; }
        alignas(32) double lo[2][MAXCAP], hi[2][MAXCAP], vl[2][MAXCAP], vh[2][MAXCAP], A[MAXCAP];
        if (I.f == RADIUS) { for (int i = 0; i < n; i++) { Bound b; I.get(i, now, b); for (int j = 0; j < 2; j++) { lo[j][i] = b.lo[j]; hi[j][i] = b.hi[j]; vl[j][i] = b.vlo[j]; vh[j][i] = b.vhi[j]; } A[i] = b.amax; } }
        else {
            const float *T = I.a(2), *a8 = I.a(11);
            for (int j = 0; j < 2; j++) {
                const float *f0 = I.a(3 + j), *f1 = I.a(5 + j), *g0 = I.a(7 + j), *g1 = I.a(9 + j);
                for (int i = 0; i < n; i++) {
                    double s = now - T[i], hs = 0.5 * s * s, a = a8[i];
                    lo[j][i] = f0[i] + (double)g0[i] * s - a * hs; hi[j][i] = f1[i] + (double)g1[i] * s + a * hs; vl[j][i] = g0[i] - a * s; vh[j][i] = g1[i] + a * s;
                }
            }
            for (int i = 0; i < n; i++) A[i] = a8[i];
        }
        static const double g[3] = {0.5 - 0.3872983346207417, 0.5, 0.5 + 0.3872983346207417}, c[3] = {5.0 / 18, 8.0 / 18, 5.0 / 18};
        for (int i = 0; i < n; i++) c0[i] = inc[i] = 0;
        for (int k3 = 0; k3 < 3; k3++) {
            double s = g[k3] * H, ss = s * s, w = c[k3];
            for (int i = 0; i < n; i++) {
                double w0 = (hi[0][i] - lo[0][i]) + (vh[0][i] - vl[0][i]) * s + A[i] * ss + Q, w1 = (hi[1][i] - lo[1][i]) + (vh[1][i] - vl[1][i]) * s + A[i] * ss + Q;
                c0[i] += w * w0 * w1;
                double A2 = std::max(A[i], e.amax);
                double u0 = (std::max(hi[0][i], e.hi[0]) - std::min(lo[0][i], e.lo[0])) + (std::max(vh[0][i], e.vhi[0]) - std::min(vl[0][i], e.vlo[0])) * s + A2 * ss + Q;
                double u1 = (std::max(hi[1][i], e.hi[1]) - std::min(lo[1][i], e.lo[1])) + (std::max(vh[1][i], e.vhi[1]) - std::min(vl[1][i], e.vlo[1])) * s + A2 * ss + Q;
                inc[i] += w * u0 * u1;
            }
        }
        for (int i = 0; i < n; i++) inc[i] -= c0[i];
    }
    u32 choose(int level, const Bound& e, double now) {         // page of the wanted level for the new member
        double inc[MAXCAP], c0[MAXCAP];
        if (!path) {
            u32 k = root; R(k);
            while (pg[k]->level > level) {
                increases(k, e, now, inc, c0); int b = 0;
                for (int i = 1; i < pg[k]->n; i++) if (inc[i] < inc[b] || (inc[i] == inc[b] && c0[i] < c0[b])) b = i;
                k = inner(*pg[k]).child(b); R(k);
            }
            return k;
        }
        typedef std::pair<double, u32> P; std::priority_queue<P, std::vector<P>, std::greater<P>> pq; pq.push(P(0, root));  // best path (TPR*-tree)
        while (true) {
            P t = pq.top(); pq.pop(); u32 k = t.second; R(k);
            if (pg[k]->level == level) return k;
            increases(k, e, now, inc, c0); Inner I = inner(*pg[k]);
            for (int i = 0; i < pg[k]->n; i++) pq.push(P(t.first + std::max(0.0, inc[i]), I.child(i)));
        }
    }
    void items_of(u32 k, double now, std::vector<Item>& v) const {
        Page& p = *pg[k]; v.resize(p.n);
        if (p.level == 0) { Leaf L(p); for (int i = 0; i < p.n; i++) { v[i].key = L.id[i]; v[i].o = L.get(i); obj_bound(v[i].o, now, v[i].b); } }
        else { Inner I = inner(p); for (int i = 0; i < p.n; i++) { v[i].key = I.child(i); I.get(i, now, v[i].b); } }
    }
    void put_items(u32 k, const std::vector<Item>& v, const int* ix, int m, double now) {
        Page& p = *pg[k]; p.n = m;
        if (p.level == 0) { Leaf L(p); for (int i = 0; i < m; i++) { L.set(i, v[ix[i]].key, v[ix[i]].o); leaf_of[v[ix[i]].key] = k; } }
        else { Inner I = inner(p); for (int i = 0; i < m; i++) { I.set(i, v[ix[i]].key, v[ix[i]].b, now); pg[v[ix[i]].key]->parent = k; } }
        W(k);
    }
    void add_item(u32 k, const Item& it, double now) {
        Page& p = *pg[k];
        if (p.level == 0) { Leaf L(p); L.set(p.n, it.key, it.o); leaf_of[it.key] = k; } else { inner(p).set(p.n, it.key, it.b, now); pg[it.key]->parent = k; }
        p.n++; W(k);
    }
    void overflow(u32 k, const Item& extra, double now, std::vector<std::pair<int, Item>>& again) {
        std::vector<Item> v; items_of(k, now, v); v.push_back(extra); int n = v.size(), level = pg[k]->level;
        if (reins && pg[k]->parent != NIL && !(reins_done >> level & 1)) {   // R*-tree: take out the 30 percent farthest from the middle once
            reins_done |= 1u << level; Bound all; all.clear(); for (auto& x : v) all.add(x.b); double s = 0.5 * H, mx[2];
            for (int j = 0; j < 2; j++) mx[j] = 0.5 * (all.lo[j] + all.hi[j] + (all.vlo[j] + all.vhi[j]) * s);
            std::vector<std::pair<double, int>> d(n); std::vector<int> ix(n);
            if (four) {                                          // distance of the points, or of the middles of their rectangles, in four dimensions
                double my[2]; for (int j = 0; j < 2; j++) { mx[j] = 0.5 * (all.lo[j] + all.L2[j] + (all.vlo[j] + all.vL2[j]) * s); my[j] = 0.5 * (all.H2[j] + all.hi[j] + (all.vH2[j] + all.vhi[j]) * s); }
                for (int i = 0; i < n; i++) { const Bound& b = v[i].b; double q = 0; for (int j = 0; j < 2; j++) { double c = 0.5 * (b.lo[j] + b.L2[j] + (b.vlo[j] + b.vL2[j]) * s) - mx[j], e = 0.5 * (b.H2[j] + b.hi[j] + (b.vH2[j] + b.vhi[j]) * s) - my[j]; q += c * c + e * e; } d[i] = {q, i}; }
            } else
            for (int i = 0; i < n; i++) { double q = 0; for (int j = 0; j < 2; j++) { double c = 0.5 * (v[i].b.lo[j] + v[i].b.hi[j] + (v[i].b.vlo[j] + v[i].b.vhi[j]) * s) - mx[j]; q += c * c; } d[i] = {q, i}; }
            std::sort(d.begin(), d.end()); int m = (int)(0.3 * n), keep = n - m;
            for (int i = 0; i < keep; i++) ix[i] = d[i].second;
            put_items(k, v, ix.data(), keep, now); tighten_up(k, now);
            for (int i = keep; i < n; i++) again.push_back({level, v[d[i].second]});                        // nearest first
            return;
        }
        n_splits++;
        double s = 0.5 * H; std::vector<double> key(n); std::vector<int> ix(n), best; double bc = INFINITY; int bm = 0, mf = minfill(level);
        std::vector<Bound> pre(n), suf(n);
        for (int kk = 0; kk < (four && level > 0 ? 16 : 8); kk++) {      // in four dimensions also by the largest lower and the smallest upper side; in a leaf page they are the same
            int j = kk & 1;
            for (int i = 0; i < n; i++) { const Bound& b = v[i].b; key[i] = kk < 2 ? b.lo[j] + b.vlo[j] * s : kk < 4 ? b.hi[j] + b.vhi[j] * s : kk < 6 ? b.vlo[j] : kk < 8 ? b.vhi[j] : kk < 10 ? b.L2[j] + b.vL2[j] * s : kk < 12 ? b.H2[j] + b.vH2[j] * s : kk < 14 ? b.vL2[j] : b.vH2[j]; ix[i] = i; }
            std::sort(ix.begin(), ix.end(), [&](int p, int q) { return key[p] < key[q] || (key[p] == key[q] && v[p].key < v[q].key); });
            pre[0] = v[ix[0]].b; for (int i = 1; i < n; i++) { pre[i] = pre[i - 1]; pre[i].add(v[ix[i]].b); }
            suf[n - 1] = v[ix[n - 1]].b; for (int i = n - 2; i >= 0; i--) { suf[i] = suf[i + 1]; suf[i].add(v[ix[i]].b); }
            for (int m = mf; m <= n - mf; m++) { double c = cost(pre[m - 1]) + cost(suf[m]); if (c < bc) { bc = c; best = ix; bm = m; } }
        }
        u32 sib = alloc(level); put_items(k, v, best.data(), bm, now); put_items(sib, v, best.data() + bm, n - bm, now);
        Bound b1, b2; bound_of(k, now, b1); bound_of(sib, now, b2);
        if (pg[k]->parent == NIL) {
            u32 r = alloc(level + 1); Inner I = inner(*pg[r]); I.set(0, k, b1, now); I.set(1, sib, b2, now); pg[r]->n = 2; pg[k]->parent = pg[sib]->parent = r; root = r; W(r); return;
        }
        u32 q = pg[k]->parent; R(q); inner(*pg[q]).set(slot_of(q, k), k, b1, now); W(q);
        Item it; it.key = sib; it.b = b2; insert_at(q, it, now, again);
    }
    void insert_at(u32 k, const Item& it, double now, std::vector<std::pair<int, Item>>& again) {
        if (pg[k]->n < cap(pg[k]->level)) { add_item(k, it, now); tighten_up(k, now); } else overflow(k, it, now, again);
    }
    void insert_item(int level, const Item& it, double now) {
        std::vector<std::pair<int, Item>> todo(1, {level, it}), again;
        while (!todo.empty()) {
            again.clear();
            for (auto& x : todo) {
                if (pg[root]->level < x.first) { spill(x.second.key, now); continue; }
                insert_at(choose(x.first, x.second.b, now), x.second, now, again);
            }
            todo = again;
        }
    }
    void spill(u32 k, double now) {                              // the tree became too low for this page: insert its objects one by one
        std::vector<Item> v; items_of(k, now, v); int level = pg[k]->level; freep.push_back(k);
        for (auto& x : v) { if (level == 0) insert_item(0, x, now); else spill(x.key, now); }
    }
    void remove(u32 id, double now) {
        if (id >= leaf_of.size() || leaf_of[id] == NIL) return;
        epoch_next(); u32 k = leaf_of[id]; leaf_of[id] = NIL; live--; R(k); Page& p = *pg[k]; Leaf L(p); int i = 0; while (L.id[i] != id) i++;
        if (i != p.n - 1) L.copy(i, p.n - 1);
        p.n--; W(k); condense(k, now);
    }
    void condense(u32 k, double now) {
        std::vector<std::pair<int, std::vector<Item>>> orphans;
        while (pg[k]->parent != NIL) {
            u32 q = pg[k]->parent; R(q); int i = slot_of(q, k); Inner I = inner(*pg[q]);
            if (pg[k]->n < minfill(pg[k]->level)) {
                std::vector<Item> v; items_of(k, now, v); orphans.push_back({pg[k]->level, v});
                if (i != pg[q]->n - 1) I.copy(i, pg[q]->n - 1);
                pg[q]->n--; freep.push_back(k);
            } else { Bound b; bound_of(k, now, b); I.set(i, k, b, now); }
            W(q); k = q;
        }
        while (pg[root]->level > 0 && pg[root]->n == 1) { u32 c = inner(*pg[root]).child(0); freep.push_back(root); root = c; pg[c]->parent = NIL; }
        if (pg[root]->level > 0 && pg[root]->n == 0) { freep.push_back(root); root = alloc(0); }
        for (auto& o : orphans) for (auto& x : o.second) insert_item(o.first, x, now);
    }
    void epoch_next() { epoch++; reins_done = 0; }
    void update(u32 id, const Obj& o, double now) {
        if (id >= leaf_of.size()) leaf_of.resize(id + 1024, NIL);
        n_updates++; if (leaf_of[id] != NIL) remove(id, now); else epoch_next();
        Item it; it.key = id; it.o = o; obj_bound(o, now, it.b); reins_done = 0; live++; insert_item(0, it, now);
    }

    // ------------------------------------------------------------ search. kind 0: certain answers, 1: possible answers, 2: certain answers, sharper test
    void query(int kind, const Zone& z, double t, Answer& A) const {
        std::vector<u32> st; st.reserve(256); st.push_back(root);
        alignas(32) double lo[2][MAXCAP], hi[2][MAXCAP], l2[2][MAXCAP], h2[2][MAXCAP], m[MAXCAP]; int8_t d[MAXCAP];
        while (!st.empty()) {
            u32 k = st.back(); st.pop_back(); Page& p = *pg[k]; int n = p.n; A.pages++; if (A.trace) A.trace->push_back(k);
            if (p.level == 0) { A.leaves++; leaf_test(p, kind, z, t, A); continue; }
            Inner I = inner(p); const float* T = I.a(2);
            if (I.f == RADIUS) {
                const float *b0 = I.a(11), *b1 = I.a(12), *e0 = I.a(13), *e1 = I.a(14), *e2 = I.a(15);
                alignas(32) double e[MAXCAP];
                for (int i = 0; i < n; i++) { double s = t - T[i], hs = 0.5 * s * s; m[i] = b0[i] + (double)b1[i] * s; e[i] = e0[i] + (double)e1[i] * s + e2[i] * hs; }
                for (int j = 0; j < 2; j++) {
                    const float *c1 = I.a(3 + j), *c2 = I.a(5 + j), *w1 = I.a(7 + j), *w2 = I.a(9 + j);
                    for (int i = 0; i < n; i++) { double s = t - T[i], x1 = c1[i] + (double)w1[i] * s, x2 = c2[i] + (double)w2[i] * s; lo[j][i] = x1 - e[i]; hi[j][i] = x2 + e[i]; l2[j][i] = x2 - m[i]; h2[j][i] = x1 + m[i]; }
                }
            } else {
                const float* a8 = I.a(11);
                for (int j = 0; j < 2; j++) {
                    const float *f0 = I.a(3 + j), *f1 = I.a(5 + j), *g0 = I.a(7 + j), *g1 = I.a(9 + j);
                    for (int i = 0; i < n; i++) { double s = t - T[i], q = 0.5 * s * s * a8[i]; lo[j][i] = f0[i] + (double)g0[i] * s - q; hi[j][i] = f1[i] + (double)g1[i] * s + q; }
                }
                if (kind != 1 && (I.f == CORE || I.f == INNER)) {
                    for (int j = 0; j < 2; j++) {
                        const float *f0 = I.a(12 + j), *f1 = I.a(14 + j), *g0 = I.a(16 + j), *g1 = I.a(18 + j);
                        for (int i = 0; i < n; i++) { double s = t - T[i]; l2[j][i] = f0[i] + (double)g0[i] * s; h2[j][i] = f1[i] + (double)g1[i] * s; }
                    }
                }
                if (kind != 1 && I.f == SIDE) {
                    const float *b0 = I.a(12), *b1 = I.a(13);
                    for (int i = 0; i < n; i++) { double s = t - T[i]; m[i] = b0[i] + (double)b1[i] * s; }
                    for (int j = 0; j < 2; j++) for (int i = 0; i < n; i++) { l2[j][i] = hi[j][i] - 2 * m[i]; h2[j][i] = lo[j][i] + 2 * m[i]; }
                }
                if (kind != 1 && I.f == INNER) {               // no side starts after min(L2, hi - 2m), none ends before max(H2, lo + 2m)
                    const float *b0 = I.a(20), *b1 = I.a(21);
                    for (int i = 0; i < n; i++) { double s = t - T[i]; m[i] = b0[i] + (double)b1[i] * s; }
                    for (int j = 0; j < 2; j++) for (int i = 0; i < n; i++) { l2[j][i] = std::min(l2[j][i], hi[j][i] - 2 * m[i]); h2[j][i] = std::max(h2[j][i], lo[j][i] + 2 * m[i]); }
                }
            }
            for (int i = 0; i < n; i++) d[i] = (lo[0][i] <= z.b[0]) & (hi[0][i] >= z.a[0]) & (lo[1][i] <= z.b[1]) & (hi[1][i] >= z.a[1]);   // 1: some box may meet the zone
            bool more = I.f != OUTER;
            if (kind == 1) { for (int i = 0; i < n; i++) if (d[i]) st.push_back(I.child(i)); continue; }
            if (more) for (int i = 0; i < n; i++) d[i] |= ((l2[0][i] >= z.a[0]) & (h2[0][i] <= z.b[0]) & (l2[1][i] >= z.a[1]) & (h2[1][i] <= z.b[1])) << 1;   // 2: some box may lie inside
            else for (int i = 0; i < n; i++) d[i] |= 2;
            if (I.f == SIDE || I.f == RADIUS || I.f == INNER) { double sx = z.b[0] - z.a[0], sy = z.b[1] - z.a[1]; for (int i = 0; i < n; i++) if (2 * m[i] > sx || 2 * m[i] > sy) d[i] &= ~2; }
            if (kind == 2 && (I.f == CORE || I.f == INNER)) for (int j = 0; j < 2; j++) {      // no box is ever shorter than the core was at the reference time
                const float *f0 = I.a(12 + j), *f1 = I.a(14 + j); double side = z.b[j] - z.a[j];
                for (int i = 0; i < n; i++) if ((double)f1[i] - (double)f0[i] > side) d[i] &= ~2;
            }
            for (int i = 0; i < n; i++) if (d[i] == 3) st.push_back(I.child(i));
        }
    }
    static void leaf_test(Page& p, int kind, const Zone& z, double t, Answer& A) {
        Leaf L(p); int n = p.n; int8_t pos[MAXCAP], cer[MAXCAP];
        for (int i = 0; i < n; i++) {
            double s = t - L.t[i], r = radius(L.eps[i], L.beta[i], L.alpha[i], L.sat[i], s), cx = L.x[i] + (double)L.vx[i] * s, cy = L.y[i] + (double)L.vy[i] * s;
            double l0 = cx - r, h0 = cx + r, l1 = cy - r, h1 = cy + r;
            pos[i] = (l0 <= z.b[0]) & (h0 >= z.a[0]) & (l1 <= z.b[1]) & (h1 >= z.a[1]);
            cer[i] = (l0 >= z.a[0]) & (h0 <= z.b[0]) & (l1 >= z.a[1]) & (h1 <= z.b[1]);
        }
        const int8_t* w = kind == 1 ? pos : cer;
        for (int i = 0; i < n; i++) if (w[i]) A.out->push_back(L.id[i]);
    }
    // ------------------------------------------------------------ checks
    int check(double t) const {                                   // 0 = every bound holds at time t (t not before the last update), else a code
        std::vector<u32> st(1, root); size_t seen = 0; double e = 1e-7;
        while (!st.empty()) {
            u32 k = st.back(); st.pop_back(); Page& p = *pg[k];
            if (p.n > cap(p.level)) return 1;
            if (k != root && p.n < minfill(p.level)) return 2;
            if (p.level == 0) { Leaf L(p); for (int i = 0; i < p.n; i++) if (leaf_of[L.id[i]] != k) return 3; seen += p.n; continue; }
            Inner I = inner(p);
            for (int i = 0; i < p.n; i++) {
                Bound b, c; I.get(i, t, b); u32 q = I.child(i); if (pg[q]->parent != k || pg[q]->level != p.level - 1) return 4;
                bound_of(q, t, c); if (b.cnt != c.cnt) return 5;
                for (int j = 0; j < 2; j++) {
                    if (b.lo[j] > c.lo[j] + e || b.hi[j] < c.hi[j] - e) return 6;
                    if ((I.f == CORE || I.f == INNER) && (b.L2[j] < c.L2[j] - e || b.H2[j] > c.H2[j] + e)) return 7;
                }
                if ((I.f == SIDE || I.f == RADIUS || I.f == INNER) && b.m0 > c.m0 + e) return 8;
                st.push_back(q);
            }
        }
        return seen == live ? 0 : 9;
    }
};

// ---------------------------------------------------------------- rival: linear scan over columns
struct Scan {
    std::vector<Page*> pg; std::vector<u32> where; u32 n = 0;                       // object -> position; dense leaf pages
    ~Scan() { for (Page* p : pg) free(p); }
    void put(u32 q, u32 id, const Obj& o) {
        if (q / LEAFCAP >= pg.size()) { Page* p = (Page*)aligned_alloc(PAGE, PAGE); memset(p, 0, PAGE); pg.push_back(p); }
        Leaf L(*pg[q / LEAFCAP]); L.set(q % LEAFCAP, id, o); where[id] = q;
    }
    void update(u32 id, const Obj& o) {
        if (id >= where.size()) where.resize(id + 1024, NIL);
        if (where[id] != NIL) { put(where[id], id, o); return; }
        put(n, id, o); pg[n / LEAFCAP]->n = n % LEAFCAP + 1; n++;
    }
    void remove(u32 id) {
        if (id >= where.size() || where[id] == NIL) return;
        u32 q = where[id]; where[id] = NIL; n--; pg[n / LEAFCAP]->n = n % LEAFCAP;
        if (q != n) { Leaf L(*pg[n / LEAFCAP]); put(q, L.id[n % LEAFCAP], L.get(n % LEAFCAP)); }
    }
    void query(int kind, const Zone& z, double t, Answer& A) const { u32 m = (n + LEAFCAP - 1) / LEAFCAP; for (u32 i = 0; i < m; i++) { A.pages++; A.leaves++; Tree::leaf_test(*pg[i], kind, z, t, A); } }
};

// ---------------------------------------------------------------- rival: time buckets and speed classes over a hashed grid
// The idea of the Bx-tree (one partition per interval of report times, positions carried to the end of the interval, windows widened by
// speed) joined with velocity partitioning. A window for certain answers is narrowed by the smallest radius of its partition.
struct Buckets {
    struct Part { long tb; int cls; double tl; double v1[2], v2[2], e1, e2, b1, b2, a1, a2, s1, s2; size_t n; std::unordered_map<uint64_t, std::vector<u32>> cell; };
    double DT, G; std::vector<double> edges; std::unordered_map<uint64_t, Part*> parts;
    std::vector<Obj> ob; std::vector<uint64_t> pk, ck; std::vector<char> in;
    Buckets(double dt, double g, const double* e, int ne) : DT(dt), G(g), edges(e, e + ne) {}
    ~Buckets() { for (auto& p : parts) delete p.second; }
    static uint64_t key(long a, long b) { return ((uint64_t)(uint32_t)(int32_t)a << 32) | (uint32_t)(int32_t)b; }
    void remove(u32 id) {
        if (id >= in.size() || !in[id]) return;
        in[id] = 0; Part* p = parts[pk[id]]; auto it = p->cell.find(ck[id]); auto& v = it->second;
        for (size_t i = 0; i < v.size(); i++) if (v[i] == id) { v[i] = v.back(); v.pop_back(); break; }
        if (v.empty()) p->cell.erase(it);
        if (--p->n == 0) { parts.erase(pk[id]); delete p; }
    }
    void update(u32 id, const Obj& o) {
        if (id >= in.size()) { size_t m = id + 1024; in.resize(m, 0); ob.resize(m); pk.resize(m); ck.resize(m); }
        remove(id); long tb = (long)std::floor(o.t / DT); double sp = std::max(std::fabs(o.vx), std::fabs(o.vy)); int c = 0; while (c < (int)edges.size() && sp > edges[c]) c++;
        uint64_t k = key(tb, c); Part*& p = parts[k];
        if (!p) { p = new Part(); p->tb = tb; p->cls = c; p->tl = (tb + 1) * DT; p->n = 0; for (int j = 0; j < 2; j++) { p->v1[j] = INFINITY; p->v2[j] = -INFINITY; } p->e1 = p->b1 = p->a1 = p->s1 = INFINITY; p->e2 = p->b2 = p->a2 = p->s2 = -INFINITY; }
        double v[2] = {o.vx, o.vy}; for (int j = 0; j < 2; j++) { p->v1[j] = std::min(p->v1[j], v[j]); p->v2[j] = std::max(p->v2[j], v[j]); }
        p->e1 = std::min(p->e1, (double)o.eps); p->e2 = std::max(p->e2, (double)o.eps); p->b1 = std::min(p->b1, (double)o.beta); p->b2 = std::max(p->b2, (double)o.beta); p->a1 = std::min(p->a1, (double)o.alpha); p->a2 = std::max(p->a2, (double)o.alpha); p->s1 = std::min(p->s1, (double)o.sat); p->s2 = std::max(p->s2, (double)o.sat);
        double d = p->tl - o.t; uint64_t q = key((long)std::floor((o.x + v[0] * d) / G), (long)std::floor((o.y + v[1] * d) / G));
        p->cell[q].push_back(id); p->n++; ob[id] = o; pk[id] = k; ck[id] = q; in[id] = 1;
    }
    // Pages of the same index on disk: one B+-tree over (interval, class, Z-order of the cell), leaf pages 70 percent full. Only pages that
    // hold an object of a visited cell are counted, and one page for a visited partition without such an object: a lower bound.
    std::vector<u32> page_of; std::unordered_map<uint64_t, u32> first; mutable std::vector<u32> seen; mutable u32 stamp = 0; mutable std::vector<u32>* mark = nullptr;
    static uint64_t spread(uint32_t v) { uint64_t x = v; x = (x | x << 16) & 0x0000ffff0000ffffull; x = (x | x << 8) & 0x00ff00ff00ff00ffull; x = (x | x << 4) & 0x0f0f0f0f0f0f0f0full; x = (x | x << 2) & 0x3333333333333333ull; return (x | x << 1) & 0x5555555555555555ull; }
    void freeze() {
        std::vector<std::pair<std::pair<uint64_t, uint64_t>, u32>> v; page_of.assign(in.size(), 0); first.clear();
        for (u32 i = 0; i < in.size(); i++) if (in[i]) { uint32_t a = (uint32_t)(ck[i] >> 32) ^ 0x80000000u, b = (uint32_t)ck[i] ^ 0x80000000u; v.push_back({{pk[i], spread(a) << 1 | spread(b)}, i}); }
        std::sort(v.begin(), v.end()); const size_t fill = LEAFCAP * 7 / 10;
        for (size_t r = 0; r < v.size(); r++) { page_of[v[r].second] = r / fill; if (!first.count(v[r].first.first)) first[v[r].first.first] = r / fill; }
        seen.assign(v.size() / fill + 1, 0); stamp = 0;
    }
    void query(int kind, const Zone& z, double t, Answer& A) const {
        for (auto& kv : parts) {
            const Part& p = *kv.second; double dt = t - p.tl, D1 = std::max(0.0, dt), D2 = dt + DT, a[2], b[2]; bool none = false;     // ages of the reports: between D1 and D2
            double r1 = radius(p.e1, p.b1, p.a1, p.s1, D1), r2 = radius(p.e2, p.b2, p.a2, p.s2, D2);
            for (int j = 0; j < 2; j++) {
                double u = kind != 1 ? z.a[j] + r1 : z.a[j] - r2, w = kind != 1 ? z.b[j] - r1 : z.b[j] + r2;
                if (u > w) none = true;
                double s1 = std::min(p.v1[j] * dt, p.v2[j] * dt), s2 = std::max(p.v1[j] * dt, p.v2[j] * dt); a[j] = u - s2 - SLACK; b[j] = w - s1 + SLACK;
            }
            if (none) continue;
            size_t before = mark ? mark->size() : 0;
            long i0 = (long)std::floor(a[0] / G), i1 = (long)std::floor(b[0] / G), j0 = (long)std::floor(a[1] / G), j1 = (long)std::floor(b[1] / G);
            if ((double)(i1 - i0 + 1) * (double)(j1 - j0 + 1) > (double)p.cell.size()) {
                for (auto& c : p.cell) { long ci = (int32_t)(c.first >> 32), cj = (int32_t)(c.first & 0xffffffffu); if (ci >= i0 && ci <= i1 && cj >= j0 && cj <= j1) visit(c.second, kind, z, t, A); }
            } else for (long i = i0; i <= i1; i++) for (long j = j0; j <= j1; j++) { auto it = p.cell.find(key(i, j)); if (it != p.cell.end()) visit(it->second, kind, z, t, A); }
            if (mark && mark->size() == before) mark->push_back(first.at(kv.first));
        }
    }
    size_t pages(int kind, const Zone& z, double t) const {      // needs freeze() after the last update
        std::vector<u32> ids, m; Answer A = {&ids, 0, 0}; mark = &m; query(kind, z, t, A); mark = nullptr; stamp++;
        size_t leaf = 0, inner = 1; std::vector<u32> up;          // root, inner pages with 238 children, leaf pages
        for (u32 q : m) if (seen[q] != stamp) { seen[q] = stamp; leaf++; up.push_back(q / 238); }
        if (seen.size() > 238) { std::sort(up.begin(), up.end()); inner += std::unique(up.begin(), up.end()) - up.begin(); }
        return leaf + inner;
    }
    void visit(const std::vector<u32>& v, int kind, const Zone& z, double t, Answer& A) const {
        A.leaves += v.size();                                    // for this rival: objects looked at
        if (mark) { for (u32 id : v) mark->push_back(page_of[id]); return; }
        for (u32 id : v) {
            const Obj& o = ob[id]; double s = t - o.t, r = radius(o.eps, o.beta, o.alpha, o.sat, s), cx = o.x + (double)o.vx * s, cy = o.y + (double)o.vy * s;
            double l0 = cx - r, h0 = cx + r, l1 = cy - r, h1 = cy + r;
            bool pos = l0 <= z.b[0] && h0 >= z.a[0] && l1 <= z.b[1] && h1 >= z.a[1], cer = l0 >= z.a[0] && h0 <= z.b[0] && l1 >= z.a[1] && h1 <= z.b[1];
            if (kind == 1 ? pos : cer) A.out->push_back(id);
        }
    }
};

// ---------------------------------------------------------------- C interface
struct Index { int type; Tree* t; Scan* s; Buckets* b; };
extern "C" {
void* idx_new(int fmt, double H, double Q, int path, int reins, double group) { Index* x = new Index{0, nullptr, nullptr, nullptr}; x->t = new Tree(fmt, H, Q, path, reins, group); return x; }
void* scan_new() { return new Index{1, nullptr, new Scan(), nullptr}; }
void* buckets_new(double dt, double g, const double* edges, int ne) { return new Index{2, nullptr, nullptr, new Buckets(dt, g, edges, ne)}; }
void idx_free(void* h) { Index* x = (Index*)h; delete x->t; delete x->s; delete x->b; delete x; }
// n reports (ids and 9 floats each: t x y vx vy eps beta alpha sat) that arrive at time now; returns seconds
double idx_update(void* h, long n, const u32* id, const float* r, double now) {
    Index* x = (Index*)h; double t0 = now_s();
    for (long i = 0; i < n; i++) { Obj o; memcpy(&o, r + 9 * i, 36); if (x->type == 0) x->t->update(id[i], o, now); else if (x->type == 1) x->s->update(id[i], o); else x->b->update(id[i], o); }
    return now_s() - t0;
}
double idx_remove(void* h, long n, const u32* id, double now) {
    Index* x = (Index*)h; double t0 = now_s();
    for (long i = 0; i < n; i++) { if (x->type == 0) x->t->remove(id[i], now); else if (x->type == 1) x->s->remove(id[i]); else x->b->remove(id[i]); }
    return now_s() - t0;
}
// nq zones (4 doubles: x1 y1 x2 y2) at time t[q]; res: answers, pages, leaf pages per zone; returns seconds
double idx_query(void* h, int kind, long nq, const double* z, const double* t, uint64_t* res) {
    Index* x = (Index*)h; std::vector<u32> out; out.reserve(1 << 16); double t0 = now_s();
    for (long q = 0; q < nq; q++) {
        Zone w = {{z[4 * q], z[4 * q + 1]}, {z[4 * q + 2], z[4 * q + 3]}}; out.clear(); Answer A = {&out, 0, 0};
        if (x->type == 0) x->t->query(kind, w, t[q], A); else if (x->type == 1) x->s->query(kind, w, t[q], A); else x->b->query(kind, w, t[q], A);
        uint64_t* r = res + 3 * q; r[0] = out.size(); r[1] = A.pages; r[2] = A.leaves;
    }
    return now_s() - t0;
}
// ids of one list query, sorted; returns their number (at most cap are written)
long idx_ids(void* h, int kind, const double* z, double t, u32* out, long cap) {
    Index* x = (Index*)h; std::vector<u32> v; Zone w = {{z[0], z[1]}, {z[2], z[3]}}; Answer A = {&v, 0, 0};
    if (x->type == 0) x->t->query(kind, w, t, A); else if (x->type == 1) x->s->query(kind, w, t, A); else x->b->query(kind, w, t, A);
    std::sort(v.begin(), v.end()); for (long i = 0; i < (long)v.size() && i < cap; i++) out[i] = v[i]; return v.size();
}
void buckets_freeze(void* h) { ((Index*)h)->b->freeze(); }
void buckets_pages(void* h, int kind, long nq, const double* z, const double* t, uint64_t* res) { for (long q = 0; q < nq; q++) { Zone w = {{z[4 * q], z[4 * q + 1]}, {z[4 * q + 2], z[4 * q + 3]}}; res[q] = ((Index*)h)->b->pages(kind, w, t[q]); } }
// page that holds each object (tree only)
void idx_leaf_of(void* h, long n, const u32* id, u32* out) { Tree& T = *((Index*)h)->t; for (long i = 0; i < n; i++) out[i] = id[i] < T.leaf_of.size() ? T.leaf_of[id[i]] : NIL; }
int idx_check(void* h, double t) { Index* x = (Index*)h; return x->type == 0 ? x->t->check(t) : 0; }
// objects, pages, leaf pages, height, page reads and writes of all updates, splits, leaf capacity, capacity above the leaves, capacity higher up
void idx_stats(void* h, uint64_t* s) {
    Index* x = (Index*)h; for (int i = 0; i < 10; i++) s[i] = 0;
    if (x->type == 1) { s[0] = x->s->n; s[1] = s[2] = (x->s->n + LEAFCAP - 1) / LEAFCAP; return; }
    if (x->type == 2) { for (auto& p : x->b->parts) { s[0] += p.second->n; s[1] += p.second->cell.size(); } s[2] = x->b->parts.size(); return; }
    Tree& T = *x->t; std::vector<u32> st(1, T.root);
    while (!st.empty()) { u32 k = st.back(); st.pop_back(); s[1]++; Page& p = *T.pg[k]; if (p.level == 0) { s[2]++; continue; } Inner I = T.inner(p); for (int i = 0; i < p.n; i++) st.push_back(I.child(i)); }
    s[0] = T.live; s[3] = T.pg[T.root]->level + 1; s[4] = T.reads; s[5] = T.writes; s[6] = T.n_splits; s[7] = LEAFCAP; s[8] = T.cap(1); s[9] = T.cap(2);
}
// stored bounds of all leaf pages at time t: x1 y1 x2 y2 of the outer box, highest lower sides, lowest upper sides, members (11 doubles); returns number
long idx_leaf_bounds(void* h, double t, double* out, long cap) {
    Tree& T = *((Index*)h)->t; std::vector<u32> st(1, T.root); long m = 0;
    while (!st.empty()) {
        u32 k = st.back(); st.pop_back(); Page& p = *T.pg[k]; if (p.level == 0) continue;
        Inner I = T.inner(p);
        for (int i = 0; i < p.n; i++) {
            if (p.level > 1) { st.push_back(I.child(i)); continue; }
            if (m < cap) { Bound b; I.get(i, t, b); double* o = out + 11 * m; o[0] = b.lo[0]; o[1] = b.lo[1]; o[2] = b.hi[0]; o[3] = b.hi[1]; o[4] = b.L2[0]; o[5] = b.L2[1]; o[6] = b.H2[0]; o[7] = b.H2[1]; o[8] = b.cnt; o[9] = b.m0; o[10] = I.a(2)[i]; }
            m++;
        }
    }
    return m;
}
}

// ---------------------------------------------------------------- added for plan U1 (counting only; nothing above is changed in its effect)
#include <list>
extern "C" {
// queries one after another through LRU buffers of the sizes Bs[0..nb-1] (pages), each empty at the start; the root is always in memory
// miss[b] = pages that were not in the buffer, summed over the queries; miss[nb] = all pages read below the root
void idx_buffered(void* h, int kind, long nq, const double* z, const double* t, int nb, const long* Bs, uint64_t* miss) {
    Tree& T = *((Index*)h)->t; std::vector<u32> out, tr; out.reserve(1 << 16);
    std::vector<std::list<u32>> L(nb); std::vector<std::unordered_map<u32, std::list<u32>::iterator>> M(nb);
    for (int b = 0; b <= nb; b++) miss[b] = 0;
    for (long q = 0; q < nq; q++) {
        Zone w = {{z[4 * q], z[4 * q + 1]}, {z[4 * q + 2], z[4 * q + 3]}}; out.clear(); tr.clear(); Answer A = {&out, 0, 0}; A.trace = &tr;
        T.query(kind, w, t[q], A);
        for (u32 k : tr) {
            if (k == T.root) continue;
            miss[nb]++;
            for (int b = 0; b < nb; b++) {
                auto it = M[b].find(k);
                if (it != M[b].end()) { L[b].splice(L[b].begin(), L[b], it->second); continue; }
                miss[b]++;
                if (Bs[b] <= 0) continue;
                L[b].push_front(k); M[b][k] = L[b].begin();
                if ((long)L[b].size() > Bs[b]) { M[b].erase(L[b].back()); L[b].pop_back(); }
            }
        }
    }
}
// bounds of the entries of all inner pages at time t: lower sides of the outer box (2), upper sides (2), highest lower sides (2),
// lowest upper sides (2), level of the page that holds the entry; returns the number of entries
long idx_entries(void* h, double t, double* o, long cap) {
    Tree& T = *((Index*)h)->t; std::vector<u32> st(1, T.root); long m = 0;
    while (!st.empty()) {
        u32 k = st.back(); st.pop_back(); Page& p = *T.pg[k]; if (p.level == 0) continue;
        Inner I = T.inner(p);
        for (int i = 0; i < p.n; i++) {
            if (p.level > 1) st.push_back(I.child(i));
            if (m < cap) { Bound b; I.get(i, t, b); double* r = o + 9 * m; r[0] = b.lo[0]; r[1] = b.lo[1]; r[2] = b.hi[0]; r[3] = b.hi[1]; r[4] = b.L2[0]; r[5] = b.L2[1]; r[6] = b.H2[0]; r[7] = b.H2[1]; r[8] = p.level; }
            m++;
        }
    }
    return m;
}
}
