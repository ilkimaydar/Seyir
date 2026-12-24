"""read_ais.py: reader of the daily AIS files of NOAA Marine Cadastre (CSV, CSV.zst, zip, Parquet). Copied without change from the data
loaders of another paper of the authors (sha256 9afb70ed627d98af), where it was tested and run on the real file.
Needs numpy and pyarrow."""
import re
import zipfile

import numpy as np


def _norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def _pick(names, wanted):
    """Map {field: (normalised candidates)} to the real column names of a file."""
    have = {}
    for x in names:
        have.setdefault(_norm(x), x)
    out = {}
    for k, cands in wanted.items():
        for c in cands:
            if c in have:
                out[k] = have[c]
                break
    return out


def _np(col, dtype=np.float64):
    """Arrow column -> numpy; nulls become NaN for floats."""
    import pyarrow as pa
    import pyarrow.compute as pc
    if pa.types.is_dictionary(col.type):
        col = pc.cast(col, col.type.value_type)
    want = {np.float64: pa.float64(), np.float32: pa.float32()}.get(dtype)
    if want is not None and col.type != want:
        col = pc.cast(col, want, safe=False)
    a = col.to_numpy(zero_copy_only=False) if isinstance(col, pa.Array) else col.to_numpy()
    return a.astype(dtype, copy=False)


# ------------------------------------------------------------------------------------------------ AIS
_AIS = dict(mmsi=("mmsi",), t=("basedatetime", "timestamp"), lat=("lat", "latitude"), lon=("lon", "longitude"),
            sog=("sog",), cog=("cog",), length=("length",), draft=("draft", "draught"),
            vtype=("vesseltype", "shiptype"))


def _wkb_points(a):
    """Arrow binary array of little-endian WKB points (21 bytes each) -> (n, 2) float64."""
    import pyarrow as pa
    if isinstance(a, pa.ExtensionArray):
        a = a.storage
    if len(a) == 0:
        return np.zeros((0, 2))
    if a.null_count:
        raise ValueError("null geometry")
    wide = pa.types.is_large_binary(a.type)
    off = np.frombuffer(a.buffers()[1], np.int64 if wide else np.int32)[a.offset:a.offset + len(a) + 1]
    raw = np.frombuffer(a.buffers()[2], np.uint8)[off[0]:off[-1]].reshape(-1, 21)
    return raw[:, 5:].copy().view("<f8")


def _ais_stream(path):
    import pyarrow as pa
    if path.endswith(".zst"):
        return pa.input_stream(path, compression="zstd")
    if path.endswith(".gz"):
        return pa.input_stream(path, compression="gzip")
    if path.endswith(".zip"):
        z = zipfile.ZipFile(path)
        return z.open([x for x in z.namelist() if x.lower().endswith(".csv")][0])
    return open(path, "rb")


def read_ais(path, bbox=None, time_formats=None):
    """Read one AIS file; returns a dict of numpy arrays sorted by (mmsi, t) without duplicate time stamps.
    t in s since 1970 (int64), lon and lat in degrees, sog in knots, cog in degrees, length and draft in m,
    vtype = AIS ship-type code; NaN = missing (sog above 102.2, cog of 360 or more, length or draft 0)."""
    import pyarrow as pa
    import pyarrow.csv as pc
    if path.endswith(".parquet"):
        import pyarrow.parquet as pq
        f = pq.ParquetFile(path)
        col = _pick(f.schema_arrow.names, _AIS)
        if "lat" not in col:                                       # GeoParquet with WKB points only
            geo = _pick(f.schema_arrow.names, dict(g=("geometry", "geom")))["g"]
            tab = f.read(columns=[c for c in col.values()] + [geo])
            xy = np.concatenate([_wkb_points(c) for c in tab[geo].chunks])
            lonlat = (xy[:, 0], xy[:, 1])
        else:
            tab, lonlat = f.read(columns=list(col.values())), None
        schema = list(f.schema_arrow.names)
    else:
        with _ais_stream(path) as s:
            head = s.read(4096).split(b"\n")[0].decode("utf-8-sig").strip()
        schema = [x.strip().strip('"') for x in head.split(",")]
        col, lonlat = _pick(schema, _AIS), None
        types = {c: pa.float64() if k in ("lat", "lon") else pa.float32() for k, c in col.items()}
        types[col["mmsi"]] = pa.int64()
        types[col["t"]] = pa.timestamp("s")
        opt = dict(include_columns=list(col.values()), column_types=types, strings_can_be_null=True)
        if time_formats:
            opt["timestamp_parsers"] = time_formats
        try:
            with _ais_stream(path) as s:
                tab = pc.read_csv(s, read_options=pc.ReadOptions(block_size=1 << 24), convert_options=pc.ConvertOptions(**opt))
        except pa.ArrowInvalid:                                      # odd values: read text, turn what is no number into null
            import pandas as pd
            opt["column_types"] = {c: pa.string() for c in types}
            with _ais_stream(path) as s:
                tab = pc.read_csv(s, read_options=pc.ReadOptions(block_size=1 << 24), convert_options=pc.ConvertOptions(**opt))
            put = {}
            for k, c in col.items():
                x = tab[c].to_pandas()
                if k == "t":
                    y = pd.to_datetime(x.str.slice(0, 19).str.replace(" ", "T"), errors="coerce", format="%Y-%m-%dT%H:%M:%S")
                    put[c] = pa.array(y.fillna(pd.Timestamp(0)).to_numpy().astype("datetime64[s]"))
                else:
                    y = pd.to_numeric(x, errors="coerce")
                    put[c] = pa.array(y.fillna(0).astype("int64")) if k == "mmsi" else pa.array(y.to_numpy(np.float64), from_pandas=True)
            tab = pa.table(put)
    n_raw = tab.num_rows
    g = {}
    tcol = tab[col["t"]]
    if pa.types.is_string(tcol.type) or pa.types.is_large_string(tcol.type):
        import pyarrow.compute as pcc
        tcol = pcc.strptime(pcc.replace_substring(tcol, " ", "T"), format="%Y-%m-%dT%H:%M:%S", unit="s")
    g["t"] = tcol.cast(pa.timestamp("s"), safe=False).cast(pa.int64()).to_numpy()
    g["mmsi"] = tab[col["mmsi"]].cast(pa.int64()).to_numpy()
    for k in ("lat", "lon", "sog", "cog", "length", "draft", "vtype"):
        if k in col:
            g[k] = _np(tab[col[k]], np.float64 if k in ("lat", "lon") else np.float32)
    if lonlat is not None:
        g["lon"], g["lat"] = lonlat
    del tab
    for k in ("sog", "cog", "length", "draft", "vtype"):
        g.setdefault(k, np.full(n_raw, np.nan, np.float32))
    nan = np.float32(np.nan)
    ok = (np.abs(g["lat"]) <= 90) & (np.abs(g["lon"]) <= 180) & (g["mmsi"] > 0) & (g["t"] > 0)
    if bbox:
        ok &= (g["lon"] >= bbox[0]) & (g["lat"] >= bbox[1]) & (g["lon"] <= bbox[2]) & (g["lat"] <= bbox[3])
    if not ok.all():
        g = {k: v[ok] for k, v in g.items()}
    t0 = int(g["t"].min()) // 86400 * 86400
    span = int(g["t"].max()) - t0 + 1
    key = g["mmsi"] * span + (g["t"] - t0)
    o = np.argsort(key, kind="stable")
    key = key[o]
    o = o[np.concatenate([[True], key[1:] != key[:-1]])]
    del key
    for k in list(g):
        g[k] = g[k][o]
    del o
    g["sog"][(g["sog"] < 0) | (g["sog"] > np.float32(102.25))] = nan
    g["cog"][(g["cog"] < 0) | (g["cog"] >= 360)] = nan
    for k in ("length", "draft", "vtype"):
        g[k][g[k] <= 0] = nan
    g["info"] = dict(schema=schema, rows=int(n_raw), kept=int(len(g["t"])), vessels=int(len(np.unique(g["mmsi"]))),
                     t0=t0, t_min=int(g["t"].min()), t_max=int(g["t"].max()))
    return g
