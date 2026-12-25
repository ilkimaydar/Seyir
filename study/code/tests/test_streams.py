"""Tests of the stream code on invented tracks and on small files in the documented formats of the sources."""
import gzip, hashlib, io, json, os, sys, tarfile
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


def test_a_trace_row_by_row():
    """Every rule of the reader on one row of its own: height 24,000 and climb 500 feet per minute divide the classes, a containment radius holds until the
    next one, rows without a place, on the ground, too early or closer than 15 seconds to the last one are left out, the window ends the reading."""
    ok = [50.0, 8.0, 24000, 300.0, 10.0, 0, 499]; R = [[0.0, *ok], [9.0, *ok], [10.0, *ok], [24.9, *ok], [25.0, 50.1, 8.1, 23999, 300.0, 10.0, 0, 0], [40.0, 50.2, 8.2, 30000, 300.0, 10.0, 0, 500, {"rc": 75}], [55.0, 50.3, 8.3, 30000, None, 10.0, 0, 0, None], [70.0, 50.4, 8.4, 30000, 200.0, None, 0, 0, {}],
        [85.0, None, 8.5, 30000, 300.0, 10.0, 0, 0], [100.0, 50.6, 8.6, "ground", 300.0, 10.0, 0, 0], [115.0, 50.7, 8.7, None, 300.0, 10.0, 0, 0, {"rc": 20000}], [130.0, 50.8, 8.8, 30000, 300.0, 10.0, 0, None, {"rc": 20001}], [145.0, 50.9, 8.9, 30000, 300.0, 10.0, 0, -499, {"rc": 25}], [160.0, 51.0, 9.0, 30000, 300.0, 10.0, 0, 0], [160.1, *ok]]
    raw = json.dumps(dict(timestamp=1000.0, trace=R)).encode(); a = S.read_trace(raw, 900.0, (110.0, 260.0)); v = 300 * S.KNOT                  # second 0 of the trace is second 100 of the day
    want = [(110, 50.0, 8.0, v, 10, 0, 1852), (125, 50.1, 8.1, v, 10, 1, 1852), (140, 50.2, 8.2, v, 10, 1, 75), (155, 50.3, 8.3, 0, 0, 2, 75), (170, 50.4, 8.4, 0, 0, 2, 75), (215, 50.7, 8.7, v, 10, 1, 20000), (230, 50.8, 8.8, v, 10, 1, 1852), (245, 50.9, 8.9, v, 10, 0, 25), (260, 51.0, 9.0, v, 10, 0, 25)]
    assert np.allclose(a, np.array(want, float), rtol=1e-12); assert np.array_equal(a, S.read_trace(gzip.compress(raw), 900.0, (110.0, 260.0))); assert S.read_trace(raw, 900.0, (500.0, 600.0)) is None


def test_age_bins_and_shares_of_the_fit():
    """The bins of the plan in minutes, and the share of positions inside the box counted by hand for two classes."""
    assert (S.BINS / 60).tolist() == [0, 1, 2, 5, 10, 20, 40, 80, 150]
    g = {0: dict(acc=2.0, sat=10.0), 1: dict(acc=0.0, sat=1.0)}; at = lambda s: 0.5 * 2.0 * min(s, 10.0) * (2 * s - min(s, 10.0)); assert at(5.0) == 25 and at(20.0) == 300 and S.unit_growth(2.0, 10.0, np.array([5.0, 20.0])).tolist() == [25, 300]
    p = np.array([[0, 0, 5.0, 25.0], [0, 0, 5.0, 25.1], [0, 0, 20.0, 300.0], [0, 0, 20.0, 301.0], [0, 0, 20.0, 1.0], [0, 7, 20.0, 299.0], [1, 0, 5.0, 0.0], [1, 2, 5.0, 0.1], [1, 2, 5.0, -3.0], [1, 2, 9.0, 0.0]])
    c = S.coverage(p, g); none = [0, None]; assert c == {0: [[5, 0.6]] + [none] * 6 + [[1, 1.0]], 1: [[1, 1.0], none, [3, round(2 / 3, 5)]] + [none] * 5}


def test_the_fit_finds_the_curve_of_the_data():
    """Errors that lie on one curve: the fitted curve holds the wanted share of every bin and is hardly larger than the true one."""
    rng = np.random.default_rng(4); acc, sat = 0.05, 300.0; P = []
    for b in range(8): s = rng.uniform(S.BINS[b], S.BINS[b + 1], 3000); P.append(np.c_[np.zeros(3000), np.full(3000, b), s, S.unit_growth(acc, sat, s) * rng.uniform(0, 1, 3000) ** 0.01])
    p = np.concatenate(P); f = S.fit_growth(p); assert f["bins"] == 8 and f["pairs"] == 24000 and f["dv"] == pytest.approx(f["acc"] * f["sat"]); new, old = (S.unit_growth(a, s, p[:, 2]) for a, s in ((f["acc"], f["sat"]), (acc, sat)))
    assert all((p[p[:, 1] == b, 3] <= new[p[:, 1] == b]).mean() >= 0.999 for b in range(8)); assert new.mean() < 1.12 * old.mean() and f["dv"] == pytest.approx(acc * sat, rel=0.2); assert S.fit_growth(p[:1500]) is None


def test_no_other_curve_is_smaller():
    """Errors that grow like the root of the age lie on no curve of the model. The fit tries changes of the velocity that lie 17 percent apart, so a curve
    between two of them may be smaller, but none that holds the wanted share in every bin has a mean radius more than 15 percent below the fitted one."""
    rng = np.random.default_rng(8); P = []
    for b in range(8): s = rng.uniform(max(S.BINS[b], 20.0), S.BINS[b + 1], 2000); P.append(np.c_[np.zeros(2000), np.full(2000, b), s, 40 * np.sqrt(s) * rng.uniform(0.2, 1, 2000)])
    p = np.concatenate(P); f = S.fit_growth(p); size = lambda acc, sat: np.mean([S.unit_growth(acc, sat, q[:, 2]).mean() for q in P]); best = size(f["acc"], f["sat"])
    for dv in np.geomspace(0.1, 60, 40):
        for acc in np.geomspace(1e-3, 30, 60):
            if size(acc, dv / acc) < 0.85 * best: assert not all((q[:, 3] <= S.unit_growth(acc, dv / acc, q[:, 2])).mean() >= 0.999 for q in P)


def test_a_download_is_compared_with_its_checksum(tmp_path, monkeypatch):
    monkeypatch.setattr(S.time, "sleep", lambda s: None); a, b, c = (str(tmp_path / n) for n in "abc"); raw = os.urandom(5000); open(a, "wb").write(raw); want = hashlib.sha256(raw).hexdigest()
    r = S.fetch("file://" + a, b, want); assert r == dict(file="b", bytes=5000, sha256=want) and open(b, "rb").read() == raw
    os.remove(a); assert S.fetch("file://" + a, b, want) == r                                   # the file that is there already is not fetched again
    open(a, "wb").write(raw[:-1])
    with pytest.raises(IOError): S.fetch("file://" + a, c, want, tries=2)
    assert not os.path.exists(c + ".json"); assert S.fetch("file://" + a, c)["bytes"] == 4999
