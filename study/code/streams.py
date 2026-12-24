"""streams.py: public tracks of ships and aircraft as streams of position reports with an error box that grows.

Tracks (what really happened, as densely as the archive has it) are dicts of arrays sorted by object and time:
  obj  dense number of the object     t   seconds since 00:00 UTC of the day
  x, y Mercator metres                k   scale of the map there, 1 / cos(latitude): one metre on the ground is k metres on the map
  vx, vy reported velocity, map metres per second       cls class of the growth curve       eps position error in m on the ground
Reports are the tracks thinned to one report per GAP seconds, as a server with that reporting interval would see them.
Growth of the radius after a report: r(s) = eps + acc * m * (2 s - m) / 2 with m = min(s, sat): the velocity can change by acc per second
until it has changed by acc * sat. acc and sat come from training days, one pair per class (calibrate).

Sources, no login:
  ships     NOAA Marine Cadastre, AIS reports of one day, CSV.zst, CC0 1.0
  aircraft  adsb.lol globe_history, one tar archive per day on GitHub, readsb trace JSON, ODbL 1.0
Names, MMSI numbers and transponder addresses are not kept.
"""
import gzip, hashlib, io, json, os, tarfile, time, urllib.request
import numpy as np
try: from orjson import loads                                    # the same numbers as json.loads, about three times as fast
except ImportError: from json import loads

EARTH, KNOT = 6378137.0, 1852.0 / 3600.0
AIS_URL = "https://noaaocm.blob.core.windows.net/ais/csv2/csv{y}/ais-{y}-{m:02d}-{d:02d}.csv.zst"
ADSB_API = "https://api.github.com/repos/adsblol/globe_history_{y}/releases/tags/v{y}.{m:02d}.{d:02d}-planes-readsb-prod-0"
KNOWN_SHA256 = {"ais-2024-04-10.csv.zst": "ee62a4391d6defcead77fd68a431ca6cc8959e342bdaa046d4e125630120a739"}
SHIP_CLASSES, AIR_CLASSES = ("still", "slow", "fast", "speed unknown"), ("level flight", "other flight", "speed unknown")


# ------------------------------------------------------------------------------------------------ download
def fetch(url, path, sha256=None, tries=5):
    """Download with retries; returns dict(file, bytes, sha256) and checks a known checksum. A file that is there already is read again."""
    if os.path.exists(path) and os.path.exists(path + ".json"): return json.load(open(path + ".json"))
    for k in range(tries):
        try:
            h, n = hashlib.sha256(), 0
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-notebook"}), timeout=120) as r, open(path, "wb") as f:
                while True:
                    b = r.read(1 << 22)
                    if not b: break
                    f.write(b); h.update(b); n += len(b)
                want = r.headers.get("Content-Length")
            if want and int(want) != n: raise IOError("short download %d of %s" % (n, want))
            if sha256 and h.hexdigest() != sha256: raise IOError("checksum differs")
            r = dict(file=os.path.basename(path), bytes=n, sha256=h.hexdigest()); json.dump(r, open(path + ".json", "w")); return r
        except Exception as e:
            print("  retry", k + 1, url.split("/")[-1], repr(e)[:120], flush=True); time.sleep(5 * (k + 1))
    raise IOError("download failed: " + url)


def ship_file(day, folder):
    y, m, d = day; name = "ais-%d-%02d-%02d.csv.zst" % day; path = os.path.join(folder, name)
    return path, fetch(AIS_URL.format(y=y, m=m, d=d), path, KNOWN_SHA256.get(name))


def aircraft_files(day, folder):
    """The parts of one daily archive: from the public list of the release or, if that service refuses, by the names the archive documents."""
    y, m, d = day; tag = "v%d.%02d.%02d-planes-readsb-prod-0" % day; base = "https://github.com/adsblol/globe_history_%d/releases/download/%s/%s.tar" % (y, tag, tag); info, paths = [], []
    try:
        with urllib.request.urlopen(urllib.request.Request(ADSB_API.format(y=y, m=m, d=d), headers={"User-Agent": "research-notebook"}), timeout=60) as r: rel = json.load(r)
        parts = sorted((q["name"], q["browser_download_url"]) for q in rel["assets"] if ".tar" in q["name"])
    except Exception as e: print("  list of the release not available:", repr(e)[:120], flush=True); parts = [(tag + ".tar" + x, base + x) for x in (".aa", ".ab", ".ac")]
    for name, url in parts:
        p = os.path.join(folder, name)
        try: info.append(fetch(url, p, tries=3)); paths.append(p)
        except IOError:
            if name.endswith(".ac") and len(paths) == 2: break           # most archives have two parts
            raise
    return paths, info


# ------------------------------------------------------------------------------------------------ tracks
def mercator(lon, lat):
    p = np.radians(lat); return EARTH * np.radians(lon), EARTH * np.log(np.tan(np.pi / 4 + p / 2)), 1.0 / np.cos(p)


def make_tracks(key, t, lon, lat, speed, course, cls, eps, max_speed, max_jumps=5):
    """Sort, clean and project. speed in m/s (nan: unknown), course in degrees. A step that would need more than max_speed starts a new
    object; keys with more than max_jumps such steps are left out (two transmitters under one number)."""
    o = np.lexsort((t, key)); key, t, lon, lat, speed, course, cls, eps = (a[o] for a in (key, t, lon, lat, speed, course, cls, eps))
    keep = np.r_[True, (key[1:] != key[:-1]) | (t[1:] > t[:-1])]; key, t, lon, lat, speed, course, cls, eps = (a[keep] for a in (key, t, lon, lat, speed, course, cls, eps))
    x, y, k = mercator(lon, lat); same = key[1:] == key[:-1]
    step = np.hypot(np.diff(x), np.diff(y)) / k[1:]; jump = same & (step > max_speed * np.diff(t) + 200.0)
    first = np.r_[True, ~same | jump]; u, inv = np.unique(key, return_inverse=True); nj = np.bincount(inv[1:][jump], minlength=len(u)); bad = nj[inv] > max_jumps
    obj = np.cumsum(first) - 1; sel = ~bad; _, obj = np.unique(obj[sel], return_inverse=True); s = np.nan_to_num(speed[sel]) * k[sel]; c = np.radians(np.nan_to_num(course[sel]))
    tr = dict(obj=obj.astype(np.int64), t=t[sel].astype(float), x=x[sel], y=y[sel], k=k[sel], vx=s * np.sin(c), vy=s * np.cos(c), cls=cls[sel].astype(np.int8), eps=eps[sel].astype(float))
    tr["info"] = dict(objects=int(obj.max()) + 1 if len(obj) else 0, reports=int(sel.sum()), keys=int(len(u)), keys_left_out=int((nj > max_jumps).sum()), jumps=int(jump.sum()))
    return tr


def ship_tracks(path, day, window):
    """window: first and last second of the day that are needed. Position error 20 m: twice the 10 m (95 percent) that NOAA states."""
    from read_ais import read_ais
    a = read_ais(path); t0 = np.datetime64("%d-%02d-%02dT00:00:00" % day).astype("datetime64[s]").astype(int); t = (a["t"] - t0).astype(float)
    w = (t >= window[0]) & (t <= window[1]) & (np.abs(a["lat"]) <= 75); sog = a["sog"][w].astype(float); cog = a["cog"][w].astype(float); sog[sog > 60] = np.nan
    unknown = np.isnan(sog) | (np.isnan(cog) & (sog >= 0.5)); cls = np.where(unknown, 3, np.where(sog < 0.5, 0, np.where(sog < 6, 1, 2))); sog[unknown] = 0
    return make_tracks(a["mmsi"][w], t[w], a["lon"][w], a["lat"][w], sog * KNOT, cog, cls, np.full(w.sum(), 20.0), max_speed=40.0)


def read_trace(raw, t_day, window, min_step=15.0):
    """One aircraft and day: rows (t, lat, lon, speed m/s, course, class, radius of containment m) at least min_step apart, or None."""
    d = loads(gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw); base, rc, last, out = d["timestamp"] - t_day, 0.0, -1e9, []
    for r in d.get("trace", ()):
        t = base + r[0]
        if len(r) > 8 and r[8] and r[8].get("rc"): rc = float(r[8]["rc"])
        if t < window[0] or t - last < min_step or r[1] is None or r[2] is None or r[3] == "ground": continue
        if t > window[1]: break
        gs, tk, vr, alt = r[4], r[5], r[7], r[3]; unknown = gs is None or tk is None
        c = 2 if unknown else 0 if alt is not None and alt >= 24000 and vr is not None and abs(vr) < 500 else 1
        out.append((t, r[1], r[2], 0.0 if unknown else gs * KNOT, 0.0 if unknown else tk, c, rc if 0 < rc <= 20000 else 1852.0)); last = t
    return np.array(out, float) if out else None


def _trace_job(a):
    try: return read_trace(*a)
    except Exception as e: return "%s: %s" % (type(e).__name__, str(e)[:80])


class Joined(io.RawIOBase):
    """Several files read as one."""
    def __init__(self, paths): self.p, self.f = list(paths), None
    def readable(self): return True
    def readinto(self, b):
        while True:
            if self.f is None:
                if not self.p: return 0
                self.f = open(self.p.pop(0), "rb")
            n = self.f.readinto(b)
            if n: return n
            self.f.close(); self.f = None


def aircraft_tracks(paths, day, window, pool=None):
    t_day = float(np.datetime64("%d-%02d-%02dT00:00:00" % day).astype("datetime64[s]").astype(int)); errors, parts, n = {}, [], 0
    def members():
        with tarfile.open(fileobj=io.BufferedReader(Joined(paths), 1 << 22), mode="r|") as tar:
            for m in tar:
                if m.isfile() and "trace_full" in m.name and m.name.endswith(".json"): yield tar.extractfile(m).read(), t_day, window
    for a in (pool.imap(_trace_job, members(), 64) if pool else map(_trace_job, members())):       # in the order of the archive: the number of an aircraft decides about its random phase
        n += 1
        if isinstance(a, str): errors[a] = errors.get(a, 0) + 1
        elif a is not None: parts.append(a)
    key = np.repeat(np.arange(len(parts)), [len(p) for p in parts]); a = np.concatenate(parts); ok = (np.abs(a[:, 1]) <= 70) & (np.abs(a[:, 2]) <= 180); a, key = a[ok], key[ok]
    tr = make_tracks(key, a[:, 0], a[:, 2], a[:, 1], a[:, 3], a[:, 4], a[:, 5], a[:, 6] + 10.0, max_speed=450.0); tr["info"].update(files=n, errors=errors); return tr


# ------------------------------------------------------------------------------------------------ growth of the error box, from training days
BINS = np.array([0, 1, 2, 5, 10, 20, 40, 80, 150]) * 60.0


def unit_growth(acc, sat, s):
    m = np.minimum(s, sat); return 0.5 * acc * m * (2 * s - m)


def sample_pairs(tr, n, rng, bins=BINS):
    """For every age bin up to n pairs (report i, later position j of the same object): class, age, prediction error minus eps in m."""
    big = 1e7; key = tr["obj"] * big + tr["t"]; out = []
    for b in range(len(bins) - 1):
        i = rng.integers(0, len(key), n); s = rng.uniform(bins[b], bins[b + 1], n); j = np.searchsorted(key, key[i] + np.maximum(s, 1.0)); ok = j < len(key); i, j = i[ok], j[ok]
        s = tr["t"][j] - tr["t"][i]; ok = (tr["obj"][j] == tr["obj"][i]) & (s > bins[b]) & (s <= bins[b + 1]); i, j, s = i[ok], j[ok], s[ok]
        e = np.maximum(np.abs(tr["x"][j] - tr["x"][i] - tr["vx"][i] * s), np.abs(tr["y"][j] - tr["y"][i] - tr["vy"][i] * s)) / tr["k"][i] - tr["eps"][i]
        out.append(np.c_[tr["cls"][i], np.full(len(s), b), s, e])
    return np.concatenate(out)


def fit_growth(p, level=0.999, least=2000):
    """Smallest curve (mean radius over the age bins) that holds the share level in every age bin with at least `least` pairs."""
    bins = [q for q in (p[p[:, 1] == b] for b in np.unique(p[:, 1])) if len(q) >= least]; best = None
    if not bins: return None
    ok = lambda acc, sat: all(np.mean(q[:, 3] <= unit_growth(acc, sat, q[:, 2])) >= level for q in bins)
    for v in np.geomspace(0.05, 600.0, 60):                      # largest change of the velocity
        lo, hi = 1e-5, 1e3
        if not ok(hi, v / hi): continue
        for _ in range(30): mid = np.sqrt(lo * hi); lo, hi = (lo, mid) if ok(mid, v / mid) else (mid, hi)
        size = np.mean([unit_growth(hi, v / hi, q[:, 2]).mean() for q in bins])
        if best is None or size < best[0]: best = (size, float(hi), float(v / hi))
    return dict(acc=best[1], sat=best[2], dv=best[1] * best[2], bins=len(bins), pairs=int(sum(len(q) for q in bins)))


def calibrate(tracks, classes, n=400000, seed=1, level=0.999):
    rng = np.random.default_rng(seed); p = np.concatenate([sample_pairs(t, n // len(tracks), rng) for t in tracks]); g = {c: fit_growth(p[p[:, 0] == c], level) for c in range(len(classes))}
    worst = max((v for v in g.values() if v), key=lambda v: v["dv"]); return {c: v or dict(worst, borrowed=True) for c, v in g.items()}, p


def coverage(p, growth):
    """Share of later positions inside the box, per class and age bin."""
    out = {}
    for c, g in growth.items():
        q = p[p[:, 0] == c]; ok = q[:, 3] <= unit_growth(g["acc"], g["sat"], q[:, 2]); out[int(c)] = [[int((q[:, 1] == b).sum()), round(float(ok[q[:, 1] == b].mean()), 5) if (q[:, 1] == b).any() else None] for b in range(len(BINS) - 1)]
    return out


# ------------------------------------------------------------------------------------------------ reports
def thin(tr, gap, rng):
    """Mask of the reports that reach a server which hears from every object once per gap seconds. Every object starts at a random phase,
    so that the ages of the last reports are spread; an object that is gone before its phase is over is never heard."""
    o, t = tr["obj"], tr["t"]; keep = np.zeros(len(o), bool)
    if gap <= 0: keep[:] = True; return keep
    key = o * 1e7 + t; start = np.flatnonzero(np.r_[True, o[1:] != o[:-1]]); end = np.r_[start[1:], len(o)]
    p = np.searchsorted(key, key[start] + rng.uniform(0, gap, len(start))); nxt = np.searchsorted(key, key + gap)
    while True:
        live = p < end
        if not live.any(): return keep
        p, end = p[live], end[live]; keep[p] = True; p = nxt[p]


def reports(tr, growth, mask=None):
    """Rows for the index (t, x, y, vx, vy, eps, beta, alpha, sat), in map metres, as 4-byte numbers. The rounding of the position (below
    1.5 m) is added to eps, so that the stored box holds the exact one."""
    i = np.flatnonzero(mask) if mask is not None else np.arange(len(tr["t"])); k, c = tr["k"][i], tr["cls"][i]; acc = np.array([growth[q]["acc"] for q in sorted(growth)]); sat = np.array([growth[q]["sat"] for q in sorted(growth)])
    r = np.empty((len(i), 9), np.float32); r[:, 0] = np.floor(tr["t"][i] * 64) / 64; r[:, 1], r[:, 2], r[:, 3], r[:, 4] = tr["x"][i], tr["y"][i], tr["vx"][i], tr["vy"][i]
    r[:, 5] = np.nextafter((tr["eps"][i] * k + 1.5).astype(np.float32), np.float32(np.inf)); r[:, 6] = 0; r[:, 7] = np.nextafter((acc[c] * k).astype(np.float32), np.float32(np.inf)); r[:, 8] = np.nextafter(sat[c].astype(np.float32), np.float32(np.inf)); return r


def positions_at(tr, t, objs, max_gap=600.0):
    """True position of the objects at time t by straight interpolation between the two neighbouring reports; nan where they are more than
    max_gap apart."""
    key = tr["obj"] * 1e7 + tr["t"]; j = np.searchsorted(key, objs * 1e7 + t); out = np.full((len(objs), 2), np.nan); ok = (j > 0) & (j < len(key)); i, j2 = np.maximum(j - 1, 0), np.minimum(j, len(key) - 1)
    ok &= (tr["obj"][i] == objs) & (tr["obj"][j2] == objs) & (tr["t"][j2] - tr["t"][i] <= max_gap); w = (t - tr["t"][i]) / np.maximum(tr["t"][j2] - tr["t"][i], 1e-9)
    for q, a in enumerate(("x", "y")): out[ok, q] = (tr[a][i] * (1 - w) + tr[a][j2] * w)[ok]
    return out
