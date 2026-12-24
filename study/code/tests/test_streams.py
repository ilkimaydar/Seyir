"""Tests of the stream code on invented tracks and on small files in the documented formats of the sources."""
import gzip, io, json, os, sys, tarfile
import numpy as np, pytest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import streams as S


def world(n=300, T=36000.0, seed=1, turn=0.05):
    """Invented ships: speed changes by bounded accelerations; one report per minute."""
    rng = np.random.default_rng(seed); K, t, lon, lat, sp, co, cl = [], [], [], [], [], [], []
    for i in range(n):
        tt = np.arange(rng.uniform(0, 60), T, 60.0); v = np.zeros((len(tt), 2)); p = np.zeros((len(tt), 2)); fast = i % 3
        v[0] = rng.normal(0, [0.0, 1.5, 6][fast], 2); p[0] = 0
        for j in range(1, len(tt)):
            a = rng.uniform(-turn, turn, 2) if fast and rng.random() < .1 else np.zeros(2); v[j] = np.clip(v[j - 1] + a * 60, -9, 9); p[j] = p[j - 1] + v[j - 1] * 60 + a * 1800
        la = 40 + rng.uniform(-1, 1) + p[:, 1] / 111320; lo = -70 + rng.uniform(-1, 1) + p[:, 0] / (111320 * np.cos(np.radians(40))); s = np.hypot(*v.T)
        K.append(np.full(len(tt), i)); t.append(tt); lon.append(lo); lat.append(la); sp.append(s); co.append(np.degrees(np.arctan2(v[:, 0], v[:, 1])) % 360); cl.append(np.where(s < .26, 0, np.where(s < 3.1, 1, 2)))
    f = np.concatenate; n = sum(map(len, t)); o = rng.permutation(n)
    return S.make_tracks(f(K)[o], f(t)[o], f(lon)[o], f(lat)[o], f(sp)[o], f(co)[o], f(cl)[o], np.full(n, 20.0), 40.0)


def test_tracks_are_sorted_and_jumps_split():
    k = np.array([5, 5, 5, 5, 9, 9]); t = np.array([0., 60, 120, 60, 0, 60]); lon = np.array([0, 0, 1.0, 0, 5, 5]); z = np.zeros(6)
    tr = S.make_tracks(k, t, lon, z, z, z, z.astype(int), z + 20, 40.0); assert tr["obj"].tolist() == [0, 0, 1, 2, 2]; assert tr["info"]["jumps"] == 1
    x, y, s = S.mercator(np.array([180.0]), np.array([60.0])); assert abs(x[0] - np.pi * S.EARTH) < 1e-6 and abs(s[0] - 2) < 1e-12


def test_a_step_at_the_speed_limit_is_no_jump():
    lon = np.array([0.0, 0.01]); z = np.zeros(2); s = S.EARTH * np.radians(0.01); top = s - 200.0; assert top * 1.0 + 200.0 == s                       # one second between the reports
    assert S.make_tracks(z.astype(int), np.array([0.0, 1.0]), lon, z, z, z, z.astype(int), z, top)["info"]["jumps"] == 0
    assert S.make_tracks(z.astype(int), np.array([0.0, 1.0]), lon, z, z, z, z.astype(int), z, top - 0.01)["info"]["jumps"] == 1


def test_reports_keep_time_and_place_and_round_outwards():
    tr = world(60, seed=6); g = {c: dict(acc=0.06 + c, sat=400.0 + c) for c in range(4)}; m = S.thin(tr, 900.0, np.random.default_rng(2)); r = S.reports(tr, g, m).astype(float); i = np.flatnonzero(m); assert len(r) == len(i) > 500
    d = tr["t"][i] - r[:, 0]; assert d.min() >= 0 and d.max() < 1 / 64                                                          # never later than the report itself
    assert np.hypot(r[:, 1] - tr["x"][i], r[:, 2] - tr["y"][i]).max() <= 1.5 and np.abs(r[:, 3] - tr["vx"][i]).max() < 1e-5 and np.abs(r[:, 4] - tr["vy"][i]).max() < 1e-5
    k, c = tr["k"][i], tr["cls"][i].astype(float); e = tr["eps"][i] * k + 1.5; assert (r[:, 5] >= e).all() and (r[:, 5] <= e + 1e-3).all(); assert (r[:, 6] == 0).all()
    a = (0.06 + c) * k; assert (r[:, 7] >= a).all() and (r[:, 7] <= a + 1e-5).all(); assert (r[:, 8] >= 400 + c).all() and (r[:, 8] <= 400 + c + 1e-3).all()


def test_thin_keeps_the_gap_and_spreads_the_phase():
    tr = world(200); m = S.thin(tr, 900.0, np.random.default_rng(3)); o, t = tr["obj"][m], tr["t"][m]; d = np.diff(t)[np.diff(o) == 0]
    assert d.min() >= 900 - 1e-6 and d.max() < 961; f = t[np.r_[True, np.diff(o) > 0]]; assert f.max() < 1020 and np.std(f) > 200; assert S.thin(tr, 0, None).all()


def test_growth_curve_holds_the_wanted_share():
    a, b = world(300, seed=1), world(300, seed=2); g, p = S.calibrate([a], S.SHIP_CLASSES, n=60000, seed=1, level=0.99); q = S.sample_pairs(b, 60000, np.random.default_rng(5)); c = S.coverage(q, g)
    assert g[3].get("borrowed"); assert all(v is None or v >= 0.975 for k in (0, 1, 2) for n, v in c[k] if n > 3000); assert g[0]["acc"] <= g[2]["acc"]


def test_stored_boxes_hold_the_truth():
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "engine")); import boxes as B
    tr = world(200, seed=4); g = {c: dict(acc=0.06, sat=400.0) for c in range(4)}; m = S.thin(tr, 1800.0, np.random.default_rng(1)); r = S.reports(tr, g, m); o = tr["obj"][m]; now = 20000.0
    i = np.array([np.flatnonzero((o == k) & (r[:, 0] <= now))[-1] for k in np.unique(o[r[:, 0] <= now])]); P = S.positions_at(tr, now, o[i]); l, h = B.boxes_at(r[i], now); ok = ~np.isnan(P[:, 0]); assert ok.mean() > .9
    assert ((P[ok] >= l[ok]) & (P[ok] <= h[ok])).all(1).mean() > 0.995


def test_position_between_two_reports():
    z = np.zeros(3); tr = S.make_tracks(np.array([1, 1, 1]), np.array([0., 100, 2000]), np.array([0, .01, .02]), z, z, z, z.astype(int), z, 40.0)
    p = S.positions_at(tr, 50.0, np.array([0])); assert abs(p[0, 0] - tr["x"][1] / 2) < 1e-6; assert np.isnan(S.positions_at(tr, 1000.0, np.array([0]))).all(); assert np.isnan(S.positions_at(tr, 3000.0, np.array([0]))).all()


def archive(tmp, t0=1712707200.0):
    """Two parts of a tar archive with trace files, in the format of readsb/README-json.md."""
    b = io.BytesIO(); rows = [[0.0, 50.0, 8.0, "ground", 5.0, 90.0, 0, None, None, "adsb_icao", None, None, None, None]] + [[60.0 + 5 * i, 50.0 + 1e-3 * i, 8.0 + 1e-3 * i, 35000, 450.0, 45.0, 0, 0, {"nac_p": 9, "rc": 186} if i % 9 == 0 else None, "adsb_icao", 35500, 0, None, None] for i in range(200)]
    old = [[10.0 * i, 40.0, -3.0 + 1e-3 * i, 9000, None if i > 5 else 200.0, 90.0, 0, -900, None] for i in range(50)]
    with tarfile.open(fileobj=b, mode="w") as tar:
        for name, d in (("traces/01/trace_full_aaaa01.json", rows), ("traces/02/trace_full_bbbb02.json", old), ("traces/03/trace_full_cccc03.json", None), ("heatmap/1.bin.ttf", None)):
            raw = gzip.compress(json.dumps(dict(icao=name[-11:-5], timestamp=t0, trace=d)).encode()) if d else b"broken"; i = tarfile.TarInfo(name); i.size = len(raw); tar.addfile(i, io.BytesIO(raw))
    v = b.getvalue(); p = [os.path.join(tmp, "x.tar.aa"), os.path.join(tmp, "x.tar.ab")]; open(p[0], "wb").write(v[:len(v) // 2]); open(p[1], "wb").write(v[len(v) // 2:]); return p


def test_aircraft_archive_in_two_parts(tmp_path):
    tr = S.aircraft_tracks(archive(str(tmp_path)), (2024, 4, 10), (0, 86400)); assert tr["info"]["objects"] == 2 and tr["info"]["files"] == 3 and sum(tr["info"]["errors"].values()) == 1
    a = tr["obj"] == 0; assert np.diff(tr["t"][a]).min() >= 15 and tr["t"][a][0] == 60; assert set(tr["cls"][a]) == {0} and set(np.unique(tr["cls"][~a])) == {1, 2}
    assert np.allclose(tr["eps"][a], 196) and np.allclose(tr["eps"][~a], 1862); assert np.allclose(np.hypot(tr["vx"][a], tr["vy"][a]) / tr["k"][a], 450 * S.KNOT)
