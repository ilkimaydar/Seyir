"""boxes.py: thin Python side of boxes.cpp (ctypes). build() compiles the library once per source text."""
import ctypes as C, hashlib, os, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FLAGS = "-O3 -march=native -ffp-contract=off -fno-math-errno -fno-trapping-math -shared -fPIC".split()
FMT = dict(outer=0, side=1, radius=2, core=3, core1=4, inner=5, inner1=6, corner=3)
KIND = dict(certain=0, possible=1)
_lib = None


def build(where=None):
    global _lib
    if _lib is None:
        src = os.path.join(HERE, "engine", "boxes.cpp"); h = hashlib.sha256(open(src, "rb").read()).hexdigest()
        cpu = next((x for x in open("/proc/cpuinfo", encoding="utf-8", errors="ignore") if x.startswith("flags")), "") if os.path.isfile("/proc/cpuinfo") else ""
        where = where or os.environ.get("BOXES_BUILD") or os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache"), "seyir")
        os.makedirs(where, exist_ok=True); out = os.path.join(where, "libboxes_%s.so" % hashlib.sha256((h + cpu).encode()).hexdigest()[:16])
        if not os.path.exists(out):
            subprocess.run(["g++", *FLAGS, src, "-o", out + ".tmp"], check=True); os.replace(out + ".tmp", out)
        L = C.CDLL(out); d, i, l, v = C.c_double, C.c_int, C.c_long, C.c_void_p
        for n, r, a in (("idx_new", v, [i, d, d, i, i, d]), ("scan_new", v, []), ("buckets_new", v, [d, d, v, i]), ("idx_free", None, [v]),
                        ("idx_update", d, [v, l, v, v, d]), ("idx_remove", d, [v, l, v, d]), ("idx_query", d, [v, i, l, v, v, v]),
                        ("buckets_freeze", None, [v]), ("buckets_pages", None, [v, i, l, v, v, v]), ("idx_ids", l, [v, i, v, d, v, l]), ("idx_leaf_of", None, [v, l, v, v]), ("idx_check", i, [v, d]), ("idx_stats", None, [v, v]), ("idx_leaf_bounds", l, [v, d, v, l])):
            f = getattr(L, n); f.restype, f.argtypes = r, a
        L.source_sha256 = h; _lib = L
    return _lib


class Index:
    """Index(kind): 'outer', 'side', 'radius', 'core', 'core1', 'inner', 'inner1' (trees), 'scan', 'buckets'.
    'corner': the entries of 'core' in a TPR-tree over the moving corner points, which are grouped in four dimensions.
    H horizon in s and Q side of the zones in m that the grouping of the tree is made for.
    sharp: certain answers with one more test, a page is also skipped if the zone is shorter than the core was when it was drawn."""
    def __init__(self, kind, H=60.0, Q=1000.0, path=1, reinsert=1, group=0.0, dt=60.0, cell=2000.0, edges=(0.26, 3.0), sharp=False):
        L = build(); self.kind = kind; self.code = dict(KIND, certain=2) if sharp else KIND
        if kind == "scan": self.h = L.scan_new()
        elif kind == "buckets": e = np.asarray(edges, float); self.h = L.buckets_new(dt, cell, e.ctypes.data, len(e))
        else: self.h = L.idx_new(FMT[kind], H, Q, path, reinsert, -1.0 if kind == "corner" else group)

    def update(self, ids, rep, now):
        ids = np.ascontiguousarray(ids, np.uint32); rep = np.ascontiguousarray(rep, np.float32); assert rep.shape == (len(ids), 9)
        return _lib.idx_update(self.h, len(ids), ids.ctypes.data, rep.ctypes.data, float(now))

    def remove(self, ids, now):
        ids = np.ascontiguousarray(ids, np.uint32); return _lib.idx_remove(self.h, len(ids), ids.ctypes.data, float(now))

    def query(self, kind, zones, t):
        """zones (n, 4): x1 y1 x2 y2. Returns (n, 3) answers, pages, leaf pages, and the seconds."""
        z = np.ascontiguousarray(zones, float); t = np.ascontiguousarray(np.broadcast_to(np.asarray(t, float), len(z))); r = np.zeros((len(z), 3), np.uint64)
        s = _lib.idx_query(self.h, self.code[kind], len(z), z.ctypes.data, t.ctypes.data, r.ctypes.data); return r.astype(np.int64), s

    def pages(self, kind, zones, t):
        """Pages read per zone; for the time buckets a lower bound for the same index in a B+-tree."""
        if self.kind != "buckets": return self.query(kind, zones, t)[0][:, 1]
        z = np.ascontiguousarray(zones, float); t = np.ascontiguousarray(np.broadcast_to(np.asarray(t, float), len(z))); r = np.zeros(len(z), np.uint64)
        _lib.buckets_freeze(self.h); _lib.buckets_pages(self.h, KIND[kind], len(z), z.ctypes.data, t.ctypes.data, r.ctypes.data); return r.astype(np.int64)

    def ids(self, kind, zone, t, cap=1 << 20):
        z = np.ascontiguousarray(zone, float); o = np.empty(cap, np.uint32); n = _lib.idx_ids(self.h, self.code[kind], z.ctypes.data, float(t), o.ctypes.data, cap); return o[:n].copy()

    def leaf_of(self, ids):
        ids = np.ascontiguousarray(ids, np.uint32); o = np.empty(len(ids), np.uint32); _lib.idx_leaf_of(self.h, len(ids), ids.ctypes.data, o.ctypes.data); return o

    def check(self, t): return _lib.idx_check(self.h, float(t))

    def stats(self):
        s = np.zeros(10, np.uint64); _lib.idx_stats(self.h, s.ctypes.data)
        return dict(zip(("objects", "pages", "leaves", "height", "reads", "writes", "splits", "leaf_cap", "cap1", "cap2"), s.tolist()))

    def leaf_bounds(self, t):
        n = _lib.idx_leaf_bounds(self.h, float(t), None, 0); a = np.empty((n, 11)); _lib.idx_leaf_bounds(self.h, float(t), a.ctypes.data, n); return a

    def __del__(self):
        if getattr(self, "h", None) and _lib: _lib.idx_free(self.h); self.h = None


def boxes_at(rep, t):
    """Independent reference in numpy: lower and upper corners (n, 2) of all boxes at time t, in double."""
    r = np.asarray(rep, np.float32).astype(float); s = t - r[:, 0]; m = np.minimum(s, r[:, 8]); rad = r[:, 5] + r[:, 6] * s + 0.5 * r[:, 7] * m * (2 * s - m)
    c = r[:, 1:3] + r[:, 3:5] * s[:, None]; return c - rad[:, None], c + rad[:, None]


def truth(rep, zone, t):
    """Masks (certain, possible) by brute force."""
    l, h = boxes_at(rep, t); a, b = np.asarray(zone[:2]), np.asarray(zone[2:])
    return np.all((l >= a) & (h <= b), 1), np.all((l <= b) & (h >= a), 1)
