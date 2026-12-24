"""experiment.py: the runs of our experiments. One command per notebook, results as CSV and JSON in the folder out/.

  python3 experiment.py facts   ships|aircraft   growth curves from the training days, how often the boxes hold the truth on the test
                                                 days, how many answers are wrong or missing, the cut-out for the first figure
  python3 experiment.py pages   ships|aircraft   pages read per query and per update, all kinds of entry and all rivals (questions 1 to 3)
  python3 experiment.py time    ships            microseconds per query and per update, up to 32 days laid over one another (run alone)
  python3 experiment.py check                    statements of our experiments in exact arithmetic, engine against brute force, our plain tree
                                                 against the TPR-tree of libspatialindex
Option --mock runs the same steps on invented tracks (a rehearsal without network, no result). --jobs N sets the processes.
"""
import argparse, csv, json, multiprocessing as mp, os, platform, shutil, subprocess, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "engine")]
import boxes as B
import streams as S

OUT, WORK = os.path.join(HERE, "out"), os.path.join(HERE, "work")
MIN = 60.0
CFG = {
    "ships": dict(train=[(2024, 2, 20), (2024, 7, 20)], test=[(2024, m, 10) for m in range(1, 9)], classes=S.SHIP_CLASSES, window=(9.0 * 3600, 18.25 * 3600), test_window=(11.0 * 3600, 18.25 * 3600), start=15.0 * 3600, end=18.0 * 3600,
                  gaps=[1 * MIN, 5 * MIN, 15 * MIN, 30 * MIN, 60 * MIN], sides=[1e3, 2e3, 5e3, 1e4, 2e4, 5e4], Q=5e3, cells=[1e3, 2e3, 5e3, 1e4], edges=(0.33, 4.0), max_gap=600.0),
    "aircraft": dict(train=[(2024, 2, 20), (2024, 7, 20)], test=[(2024, 1, 10), (2024, 4, 10), (2024, 7, 10), (2024, 10, 10)], classes=S.AIR_CLASSES, window=(14.0 * 3600, 18.25 * 3600), test_window=(14.0 * 3600, 18.25 * 3600), start=16.0 * 3600, end=18.0 * 3600,
                     gaps=[1 * MIN, 5 * MIN, 15 * MIN], sides=[2e4, 5e4, 1e5, 2e5, 5e5], Q=1e5, cells=[2e4, 5e4, 1e5], edges=(60.0, 250.0), max_gap=300.0),
}
# Official boxes of the ten seasonal speed zones for ships, 50 CFR 224.105, as read for the box paper (lon, lat, lon, lat)
SPEED_ZONES = dict(southeast=(-81.6, 29.75, -80.86, 31.45), midatlantic_coast=(-81.5, 31.45, -77.525, 34.25), new_york=(-74.3728, 40.1617, -73.4932, 40.8284), delaware_bay=(-75.4541, 38.5409, -74.5971, 39.2076),
                   chesapeake=(-76.3835, 36.6769, -75.5445, 37.3436), morehead_city=(-77.0757, 34.3589, -76.2623, 35.0256), block_island=(-71.8558, 40.5990, -70.6125, 41.3373), cape_cod_bay=(-70.75, 41.70, -70.0, 42.2),
                   race_point=(-70.5, 41.6667, -69.75, 42.5), great_south_channel=(-69.75, 41.0, -67.14, 42.5))
G = 0.2                                                          # weight of certain answers in the insertion cost, fixed after the pilot


def log(*a): print(time.strftime("%H:%M:%S", time.gmtime()), *a, flush=True)


def write_csv(name, rows):
    if not rows: return
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(os.path.join(OUT, name), "w", newline="") as f: w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)


def write_json(name, d): json.dump(d, open(os.path.join(OUT, name), "w"), indent=1, default=lambda v: v.item() if hasattr(v, "item") else str(v))


# ------------------------------------------------------------------------------------------------ tracks on disk, shared by all processes
def folder(src, day): return os.path.join(WORK, "%s_%04d%02d%02d" % ((src,) + tuple(day)))


def save(src, day, tr):
    d = folder(src, day); os.makedirs(d, exist_ok=True)
    for k, v in tr.items():
        if k != "info": np.save(os.path.join(d, k + ".npy"), v)


def load(src, day): d = folder(src, day); return {f[:-4]: np.load(os.path.join(d, f), mmap_mode="r") for f in os.listdir(d) if f.endswith(".npy")}


def mock_tracks(src, day, window):
    """Invented tracks for the rehearsal: random walks of the velocity, one report a minute, crowded around a few places."""
    rng = np.random.default_rng(day[1] * 100 + day[2]); n = 1500; air = src == "aircraft"; places = rng.uniform((-75, 35), (-65, 45), (12, 2)); K = []
    for i in range(n):
        t = np.arange(window[0] + rng.uniform(0, 60), window[1], 60.0); c = rng.integers(0, 3); v0 = rng.normal(0, (0.0, 1.5, 6.0)[c] * (30 if air else 1), 2); a = rng.normal(0, 0.02 * (c > 0) * (5 if air else 1), (len(t), 2)) * (rng.random((len(t), 1)) < .1)
        v = v0 + np.cumsum(a * 60, 0); p = np.cumsum(v * 60, 0); q = places[rng.integers(12)] + rng.normal(0, .1, 2); s = np.hypot(*v.T)
        K.append(np.c_[np.full(len(t), i), t, q[0] + p[:, 0] / 85000, q[1] + p[:, 1] / 111320, s, np.degrees(np.arctan2(v[:, 0], v[:, 1])) % 360, np.full(len(t), min(c, 1)) if air else np.where(s < .26, 0, np.where(s < 3.1, 1, 2)), np.full(len(t), 196.0 if air else 20.0)])
    k = np.concatenate(K); return S.make_tracks(k[:, 0], k[:, 1], k[:, 2], np.clip(k[:, 3], -70, 70), k[:, 4], k[:, 5], k[:, 6].astype(int), k[:, 7], 450.0 if air else 40.0)


def prepare(a):
    """Tracks of one day on disk. If the archive has no file for the day, the next day takes its place; the record says which was read."""
    src, day, window, mock = a; t0 = time.time(); real, tr, info = tuple(day), None, []
    for k in range(4):
        real = tuple(int(q) for q in str(np.datetime64("%d-%02d-%02d" % tuple(day)) + k).split("-"))
        try:
            if mock: tr = mock_tracks(src, real, window)
            elif src == "ships": path, i = S.ship_file(real, WORK); info = [i]; tr = S.ship_tracks(path, real, window)
            else:
                paths, info = S.aircraft_files(real, WORK)
                with mp.Pool(max(1, JOBS)) as pool: tr = S.aircraft_tracks(paths, real, window, pool)
            break
        except IOError as e: log("no file for", src, real, repr(e)[:100])
    save(src, day, tr); r = dict(source=src, day="%04d-%02d-%02d" % tuple(day), read="%04d-%02d-%02d" % real, files=info, seconds=round(time.time() - t0, 1), **{"traces" if k == "files" else k: v for k, v in tr["info"].items()}); log("tracks", json.dumps(r)[:400]); return r


def tracks_for(src, days, mock, window=None):
    c = CFG[src]; jobs = [(src, d, window or c["window"], mock) for d in days]
    if src == "aircraft" or JOBS == 1: return [prepare(j) for j in jobs]
    with mp.Pool(min(3, JOBS)) as p: return p.map(prepare, jobs, 1)


# ------------------------------------------------------------------------------------------------ one stream through all structures
def methods(src, gap, tuned=None, extra=False):
    c = CFG[src]; Q = c["Q"] * 1.3; H = gap / 16                 # map metres: the scale is about 1.3 at the latitudes of the tracks
    m = {"rectangle": dict(kind="outer", path=0, H=H), "rectangle, best path": dict(kind="outer", path=1, H=H), "shortest side": dict(kind="side", path=0, H=H), "shortest side, weighted": dict(kind="side", path=0, H=H, group=G),
         "core": dict(kind="core", path=0, H=H), "core, weighted": dict(kind="core", path=0, H=H, group=G), "time buckets": dict(kind="buckets", dt=gap / 8, cell=c["cells"][1] * 1.3, edges=c["edges"]), "scan": dict(kind="scan")}
    if extra:
        m.update({"core and side, weighted": dict(kind="inner", path=0, H=H, group=G), "core above leaves only": dict(kind="core1", path=0, H=H, group=G), "centres and radii": dict(kind="radius", path=0, H=H, group=G)})
        for g in (0.05, 0.1, 0.35, 0.5, 0.8): m["core, weight %.2f" % g] = dict(kind="core", path=0, H=H, group=g)
        for f in (0.2, 5.0): m["core, zones x%g" % f] = dict(kind="core", path=0, H=H, group=G, Q=Q * f)
    if extra == "corner":                                        # PLAN_R1.md: a TPR-tree over the moving corner points, and our tree with a sharper test
        m.update({"corner points": dict(kind="corner", path=0, H=H), "corner points, best path": dict(kind="corner", path=1, H=H), "core, weighted, sharper test": dict(kind="core", path=0, H=H, group=G, sharp=True)})
    for k, v in m.items():
        if v["kind"] not in ("scan", "buckets"): v.setdefault("Q", Q)
        if tuned and k in tuned: v.update(tuned[k])
    if tuned:                                                    # variants of the core take the horizon of the core
        for k, v in m.items():
            if k not in tuned and v["kind"] in ("inner", "core1", "radius", "core") and "core, weighted" in tuned: v["H"] = tuned["core, weighted"]["H"]
    return m


def stream(src, days, gap, growth, seed=0):
    """Events of the thinned tracks of one or several days on one clock: times, ids, rows for the index."""
    T, I, R, n = [], [], [], 0
    for q, d in enumerate(days):
        tr = load(src, d); m = S.thin(tr, gap if gap > MIN else 0, np.random.default_rng([seed, q, int(gap)])); r = S.reports(tr, growth, m); T.append(r[:, 0].astype(float)); I.append(tr["obj"][m] + n); R.append(r); n += int(tr["obj"].max()) + 1
    T, I, R = np.concatenate(T), np.concatenate(I), np.concatenate(R); o = np.argsort(T, kind="stable"); return T[o], I[o], R[o], n


def plane_zones(rng, rep, now, side, n, k):
    """Squares of the given side on the ground, each laid at random over the expected place of a random object."""
    i = rng.integers(0, len(rep), n); s = now - rep[i, 0]; p = rep[i, 1:3].astype(float) + rep[i, 3:5] * s[:, None]; a = side * k[i]; c = p + rng.uniform(-0.5, 0.5, (n, 2)) * a[:, None]; return np.hstack([c - a[:, None] / 2, c + a[:, None] / 2])


def scale_at(y): return np.cosh(np.asarray(y, float) / S.EARTH)


def official_zones():
    z = np.array(list(SPEED_ZONES.values())); x0, y0, _ = S.mercator(z[:, 0], z[:, 1]); x1, y1, _ = S.mercator(z[:, 2], z[:, 3]); return np.c_[x0, y0, x1, y1]


def simulate(src, ev, gap, mets, start, end, every, nq, seed, sides, step=10.0, timing=False, check=True, official=False, look=(0.0,)):
    """Feed the reports to every structure and query it at every checkpoint. An object that was not heard for 2.5 gaps is taken out.
    Returns one row per checkpoint, zone side, kind of question and method, and one row per method."""
    T, I, R, n = ev; tmax = max(2.5 * gap, 600.0); now = T[0] - 1e-9 if start - tmax < T[0] else start - tmax; now = max(np.floor(now / step) * step, 0.0); p = int(np.searchsorted(T, now, side="right"))
    ix = {k: B.Index(**v) for k, v in mets.items()}; cur = np.zeros((n, 9), np.float32); last = np.full(n, -1e9); alive = np.zeros(n, bool); up = {k: [0.0, 0, 0, 0] for k in ix}; rows, nu, cp, tq = [], 0, 0, start; stat0 = None
    while now < end:
        now += step; q = int(np.searchsorted(T, now, side="right")); ids, rep = I[p:q], R[p:q]; p = q
        if len(ids): j = len(ids) - 1 - np.unique(ids[::-1], return_index=True)[1]; ids, rep = ids[j], rep[j]; cur[ids] = rep; last[ids] = rep[:, 0]; alive[ids] = True
        old = np.flatnonzero(alive & (last < now - tmax)); alive[old] = False
        if stat0 is None and now > start: stat0 = {k: x.stats() for k, x in ix.items()}
        for k, x in ix.items():
            s = (x.update(ids, rep, now) if len(ids) else 0.0) + (x.remove(old, now) if len(old) else 0.0)
            if now > start: up[k][0] += s
        if now > start: nu += len(ids)
        if now >= tq:
            tq += every; cp += 1; live = np.flatnonzero(alive)
            if not len(live): continue
            L = cur[live]; k0 = scale_at(L[:, 2]); rng = np.random.default_rng([seed, cp])
            for sd in list(sides) + ([-1.0] if official else []):
                for lk in look:
                    Z = official_zones() if sd < 0 else plane_zones(rng, L, now, sd, nq, k0); t = now + lk; ref = {}
                    for kd in B.KIND:
                        sec = {k: [] for k in ix}
                        for rnd in range(3 if timing else 1):
                            order = list(ix); order = order[rnd % len(order):] + order[:rnd % len(order)]
                            for k in order: r, s = ix[k].query(kd, Z, t); sec[k].append(s); last_r = r[:, 0]; ref.setdefault(kd, last_r); assert not check or np.array_equal(ref[kd], last_r), (k, kd, sd)
                        for k, x in ix.items():
                            pg = x.pages(kd, Z, t); rows.append(dict(cp=cp, side=sd, look=lk, query=kd, method=k, zones=len(Z), answers=int(ref[kd].sum()), pages=int(pg.sum()), live=len(live), us=round(1e6 * min(sec[k]) / len(Z), 3) if timing else ""))
    st = []
    for k, x in ix.items():
        a, b = x.stats(), stat0[k]; st.append(dict(method=k, updates=nu, us_per_update=round(1e6 * up[k][0] / max(nu, 1), 3), reads=round((a["reads"] - b["reads"]) / max(nu, 1), 4), writes=round((a["writes"] - b["writes"]) / max(nu, 1), 4), **{q: a[q] for q in ("objects", "pages", "leaves", "height", "leaf_cap", "cap1", "cap2")}))
    return rows, st


def cell(a):
    """One day at one report gap. part: main (all methods), level (boxes that hold 99 instead of 99.9 percent), look (questions about the
    next minutes)."""
    c = CFG[a["src"]]; t0 = time.time(); ev = stream(a["src"], [a["day"]], a["gap"], a["growth"], 21)
    m = methods(a["src"], a["gap"], a["tuned"], a.get("extra", a["part"] == "main")); m = {k: v for k, v in m.items() if k in a["only"]} if a.get("only") else m
    rows, st = simulate(a["src"], ev, a["gap"], m, c["start"], a.get("end", c["end"]), 900.0, a["nq"], 21, c["sides"], official=a["src"] == "ships" and a["part"] == "main", look=(0.0, 300.0, 900.0) if a["part"] == "look" else (0.0,))
    tag = dict(source=a["src"], part=a["part"], day="%04d-%02d-%02d" % tuple(a["day"]), gap_min=a["gap"] / MIN); log("pages", tag, "live", rows[-1]["live"], "seconds", round(time.time() - t0, 1)); return [dict(tag, **r) for r in rows], [dict(tag, **s) for s in st]


# ------------------------------------------------------------------------------------------------ tuning on a training day
def tune_cell(a):
    src, gap, growth, name, opt, nq = a; c = CFG[src]; ev = stream(src, [c["train"][1]], gap, growth, 77); m = methods(src, gap, None, "corner"); base = dict(m[name], **opt)
    rows, _ = simulate(src, ev, gap, {name: base}, c["start"], min(c["start"] + 3600.0, c["end"]), 900.0, nq, 77, c["sides"], check=False); return src, gap, name, opt, float(np.mean([r["pages"] / r["zones"] for r in rows]))


def tune(src, growth, gaps, nq, pool, names=None):
    c = CFG[src]; J = []
    for g in gaps:
        for name in ("rectangle", "rectangle, best path", "shortest side", "shortest side, weighted", "core", "core, weighted"): J += [(src, g, growth, name, dict(H=h), nq) for h in (0.0, g / 32, g / 16, g / 8, g / 4) if not names or name in names]
        J += [(src, g, growth, "time buckets", dict(dt=d, cell=x * 1.3), nq) for d in (g / 16, g / 8, g / 4, g / 2) for x in c["cells"] if not names or "time buckets" in names]
    res = (pool.imap_unordered(tune_cell, J, 1) if pool else map(tune_cell, J)); best, allr = {}, []
    for src, g, name, opt, v in res:
        allr.append(dict(source=src, gap_min=g / MIN, method=name, pages_per_query=round(v, 4), **opt))
        if (g, name) not in best or v < best[g, name][0] or (v == best[g, name][0] and str(opt) < str(best[g, name][1])): best[g, name] = (v, opt)
    return {g: {n: o for (gg, n), (_, o) in best.items() if gg == g} for g in gaps}, allr


# ------------------------------------------------------------------------------------------------ are the answers right?
def truth_cell(a):
    """Certain and possible answers against the true positions, beside the two usual shortcuts: last reported place and dead reckoning."""
    src, day, gap, growth, nq, seed = a; c = CFG[src]; tr = load(src, day); T, I, R, n = stream(src, [day], gap, growth, seed); rows = []; tmax = max(2.5 * gap, 600.0)
    for cp, now in enumerate(np.arange(c["start"], c["end"], 900.0)):
        q = int(np.searchsorted(T, now, side="right")); ids, rep = I[:q], R[:q]; j = len(ids) - 1 - np.unique(ids[::-1], return_index=True)[1]; j = j[T[j] >= now - tmax]; o, L = ids[j], np.asarray(R[j]); P = S.positions_at(tr, now, o, c["max_gap"]); ok = ~np.isnan(P[:, 0])
        o, L, P = o[ok], L[ok], P[ok]; l, h = B.boxes_at(L, now); s = now - L[:, 0]; rp = L[:, 1:3].astype(float); dr = rp + L[:, 3:5] * s[:, None]; held = np.all((P >= l) & (P <= h), 1); k0 = scale_at(L[:, 2]); rng = np.random.default_rng([seed, cp, int(gap)])
        rows.append(dict(cp=cp, side=0, live=len(o), held=int(held.sum()), half_width_median=float(np.median((h - l)[:, 0] / 2 / k0)), half_width_90=float(np.percentile((h - l)[:, 0] / 2 / k0, 90)), age_median=float(np.median(s)), error_mean=float(np.mean(np.hypot(*(dr - P).T) / k0)), error_last=float(np.mean(np.hypot(*(rp - P).T) / k0))))
        for sd in c["sides"]:
            v = np.zeros(11, np.int64)
            for z in plane_zones(rng, L, now, sd, nq, k0):
                a_, b_ = z[:2], z[2:]; inn = lambda x: np.all((x >= a_) & (x <= b_), 1); true, cer, pos, last, dead = inn(P), np.all((l >= a_) & (h <= b_), 1), np.all((l <= b_) & (h >= a_), 1), inn(rp), inn(dr)
                v += [true.sum(), cer.sum(), (cer & ~true).sum(), pos.sum(), (true & ~pos).sum(), last.sum(), (last & ~true).sum(), (true & ~last).sum(), dead.sum(), (dead & ~true).sum(), (true & ~dead).sum()]
            rows.append(dict(cp=cp, side=sd, live=len(o), zones=nq, **dict(zip(("truly_inside", "certain", "certain_wrong", "possible", "possible_missed", "last", "last_wrong", "last_missed", "dead", "dead_wrong", "dead_missed"), v.tolist()))))
    tag = dict(source=src, day="%04d-%02d-%02d" % tuple(day), gap_min=gap / MIN); return [dict(tag, **r) for r in rows]


def cutout(src, day, growth, box, gaps, times):
    """Boxes of the objects in a small area, with the page of the index that holds each: material for the first figure. No names."""
    x0, y0, _ = S.mercator(np.array([box[0]]), np.array([box[1]])); x1, y1, _ = S.mercator(np.array([box[2]]), np.array([box[3]])); tr = load(src, day); out = []
    for gap in gaps:
        T, I, R, n = stream(src, [day], gap, growth, 5); tmax = max(2.5 * gap, 600.0); m = methods(src, gap)["core, weighted"]
        for now in times:
            q = int(np.searchsorted(T, now, side="right")); ids = I[:q]; j = len(ids) - 1 - np.unique(ids[::-1], return_index=True)[1]; j = j[T[j] >= now - tmax]; o, L = ids[j], np.asarray(R[j]); ix = B.Index(**m); order = np.argsort(L[:, 0], kind="stable")
            for w in np.array_split(order, max(1, len(order) // 200)): ix.update(o[w], L[w], now)
            l, h = B.boxes_at(L, now); near = np.flatnonzero((l[:, 0] <= x1) & (h[:, 0] >= x0) & (l[:, 1] <= y1) & (h[:, 1] >= y0) & (L[:, 1] >= x0) & (L[:, 1] <= x1) & (L[:, 2] >= y0) & (L[:, 2] <= y1)); P = S.positions_at(tr, now, o[near]); leaf = ix.leaf_of(o[near])
            for q, i in enumerate(near): out.append(dict(gap_min=gap / MIN, now=now, page=int(leaf[q]), age=round(float(now - L[i, 0]), 1), x=round(float(L[i, 1]), 1), y=round(float(L[i, 2]), 1), vx=round(float(L[i, 3]), 3), vy=round(float(L[i, 4]), 3), lo_x=round(l[i, 0], 1), lo_y=round(l[i, 1], 1), hi_x=round(h[i, 0], 1), hi_y=round(h[i, 1], 1), true_x=P[q, 0], true_y=P[q, 1]))
    return out


# ------------------------------------------------------------------------------------------------ commands
def growth_of(src, mock):
    c = CFG[src]; info = tracks_for(src, c["train"], mock); g, p = S.calibrate([load(src, d) for d in c["train"]], c["classes"], n=60000 if mock else 400000); log("growth", json.dumps(g)); return g, p, info


def cmd_facts(src, a):
    c = CFG[src]; g, p, info = growth_of(src, a.mock); info += tracks_for(src, c["test"], a.mock, c["test_window"]); cov = []
    for d in c["test"]:
        q = S.sample_pairs(load(src, d), 100000, np.random.default_rng(9)); w = S.coverage(q, g); cov += [dict(source=src, day="%04d-%02d-%02d" % tuple(d), cls=c["classes"][k], bin_min="%g-%g" % (S.BINS[b] / 60, S.BINS[b + 1] / 60), pairs=n, share=v) for k, r in w.items() for b, (n, v) in enumerate(r)]
    cov += [dict(source=src, day="training", cls=c["classes"][k], bin_min="%g-%g" % (S.BINS[b] / 60, S.BINS[b + 1] / 60), pairs=n, share=v) for k, r in S.coverage(p, g).items() for b, (n, v) in enumerate(r)]
    write_csv("coverage_%s.csv" % src, cov); J = [(src, d, gap, g, a.nq, 11) for d in c["test"] for gap in c["gaps"]]
    with mp.Pool(JOBS) as pool: rows = [r for q in pool.imap(truth_cell, J, 1) for r in q]
    write_csv("truth_%s.csv" % src, rows)
    gaps = [np.diff(np.asarray(tr["t"]))[np.diff(np.asarray(tr["obj"])) == 0] for tr in (load(src, d) for d in c["test"])]; share = [np.bincount(np.asarray(load(src, d)["cls"]), minlength=len(c["classes"])).tolist() for d in c["test"]]
    if src == "ships": write_csv("cutout_ships.csv", cutout(src, c["test"][3], g, (-74.35, 40.15, -73.45, 40.85), [15 * MIN, 30 * MIN], [c["start"] + 1800.0 * k for k in range(4)]))
    return dict(growth=g, classes=c["classes"], days=info, native_gap_percentiles_s=[np.percentile(q, [5, 25, 50, 75, 95, 99]).tolist() for q in gaps], reports_per_class=share, bins_min=(S.BINS / 60).tolist())


def cmd_pages(src, a):
    c = CFG[src]; g, _, info = growth_of(src, a.mock); info += tracks_for(src, c["test"], a.mock, c["test_window"])
    with mp.Pool(JOBS) as pool:
        tuned, allr = tune(src, g, c["gaps"], a.nq, pool); write_csv("tuning_%s.csv" % src, allr); log("tuned", json.dumps({str(k): v for k, v in tuned.items()}))
        g99 = S.calibrate([load(src, d) for d in c["train"]], c["classes"], n=60000 if a.mock else 400000, level=0.99)[0]; one = lambda part, gap, grow: [dict(src=src, day=d, gap=gap, growth=grow, tuned=tuned[gap], part=part, nq=a.nq) for d in c["test"]]
        J = [j for gap in sorted(c["gaps"]) for j in one("main", gap, g)] + [j for gap in (c["gaps"][-1], 15 * MIN) for j in one("level", gap, g99)] + one("look", 15 * MIN, g); rows, st = [], []
        for r, s in pool.imap_unordered(cell, J, 1): rows += r; st += s
    write_csv("pages_%s.csv" % src, rows); write_csv("structures_%s.csv" % src, st); return dict(growth=g, growth_99=g99, tuned={str(k / MIN): v for k, v in tuned.items()}, days=info, weight=G)


def cmd_time(src, a):
    c = CFG[src]; g, _, info = growth_of(src, a.mock); tuned, allr = {}, []
    days = c["test"][:2] if a.mock else [tuple(int(q) for q in str(np.datetime64("2024-01-05") + 11 * i).split("-")) for i in range(32)]; w = (c["start"] - 2.6 * 3600, c["start"] + 3600.0); info += tracks_for(src, days, a.mock, w); gaps = [5 * MIN, 15 * MIN, 60 * MIN]
    with mp.Pool(JOBS) as pool: tuned, allr = tune(src, g, gaps, a.nq, pool)
    write_csv("tuning_time_%s.csv" % src, allr); rows, st = [], []; keep = ("rectangle", "shortest side, weighted", "core", "core, weighted", "time buckets", "scan")
    for gap, copies in [(15 * MIN, 1), (5 * MIN, 1), (60 * MIN, 1), (15 * MIN, 4), (15 * MIN, 16), (15 * MIN, 32), (60 * MIN, 16)]:
        if copies > len(days): continue
        t0 = time.time(); m = {k: v for k, v in methods(src, gap, tuned[gap]).items() if k in keep}; ev = stream(src, days[:copies], gap, g, 31)
        r, s = simulate(src, ev, gap, m, c["start"], c["start"] + (1800.0 if copies > 4 else 3600.0), 600.0, 200, 31, c["sides"], timing=True); tag = dict(source=src, copies=copies, gap_min=gap / MIN); rows += [dict(tag, **q) for q in r]; st += [dict(tag, **q) for q in s]; log("time", tag, "live", r[-1]["live"], "seconds", round(time.time() - t0, 1)); write_csv("time_%s.csv" % src, rows); write_csv("structures_time_%s.csv" % src, st)
    return dict(growth=g, tuned={str(k / MIN): v for k, v in tuned.items()}, days=info)


def cmd_check(src, a):
    r = {}
    for name, c in (("theory", [sys.executable, "-B", os.path.join(HERE, "theory", "check_theory.py")] + ([] if a.mock else ["--big"])), ("tests", [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", os.path.join(HERE, "tests")])):
        t0 = time.time(); p = subprocess.run(c, capture_output=True, text=True); open(os.path.join(OUT, name + ".log"), "w").write(p.stdout + p.stderr); log(name, "exit code", p.returncode, p.stdout[-300:]); r[name] = dict(code=p.returncode, seconds=round(time.time() - t0, 1), tail=p.stdout[-600:])
    import public_tree
    g, _, info = growth_of("ships", a.mock); info += tracks_for("ships", CFG["ships"]["test"][3:4], a.mock, CFG["ships"]["test_window"]); r["public_tree"] = public_tree.compare(g, load, stream, CFG["ships"], nq=20 if a.mock else 100); write_json("public_tree.json", r["public_tree"]); r["days"] = info; return r


if __name__ == "__main__":
    P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); P.add_argument("command", choices=("facts", "pages", "time", "check")); P.add_argument("source", nargs="?", default="ships", choices=tuple(CFG)); P.add_argument("--mock", action="store_true"); P.add_argument("--jobs", type=int, default=0); P.add_argument("--nq", type=int, default=100)
    a = P.parse_args(); JOBS = a.jobs or min(8, os.cpu_count() or 1); os.makedirs(OUT, exist_ok=True); os.makedirs(WORK, exist_ok=True); os.environ.setdefault("BOXES_BUILD", WORK); t0 = time.time(); B.build()
    if a.mock:
        for c in CFG.values(): c["start"], c["end"], c["window"], c["test_window"] = 15 * 3600.0, 15 * 3600.0 + 1801, (12.5 * 3600, 15.75 * 3600), (12.5 * 3600, 15.75 * 3600); c["test"] = c["test"][:4 if c is CFG["ships"] else 2]; c["gaps"] = c["gaps"][1:3]
    res = {"facts": cmd_facts, "pages": cmd_pages, "time": cmd_time, "check": cmd_check}[a.command](a.source, a); cpu = [x.split(":")[1].strip() for x in open("/proc/cpuinfo") if x.startswith("model name")]
    res.update(command=" ".join(sys.argv[1:]), seconds=round(time.time() - t0, 1), engine_sha256=B.build().source_sha256, cpu=cpu[0] if cpu else platform.processor(), python=sys.version.split()[0], numpy=np.__version__, mock=a.mock); write_json("result.json", res); log("done", res["seconds"], "s")
else: JOBS = 1
