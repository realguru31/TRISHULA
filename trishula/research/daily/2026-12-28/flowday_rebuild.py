"""Rebuild state/flowdays/<day>.json offline from a day zip, exactly as core/flowview.today + spx_today + save_day would
(the app's save_day refused 24 Dec: a half day has < 300 SPX minutes). usage: python3 -I flowday_rebuild.py <scratchpad> <zipdir> <day>"""
import sys, json
S, Z, day = sys.argv[1:4]; sys.path.insert(0, S + '/app/trishula')
import numpy as np, pandas as pd
from core import flowview as FV
df = pd.read_parquet(f"{Z}/prints.parquet")
keep = (df["exp"].astype(str).values == day) & (df["ev_type"].astype(str).values != "2")
for c, want in (("eth", False), ("valid", True), ("spread_leg", False)):
    if c in df: keep &= df[c].values.astype(bool) == want
new = df[keep]
ag = new["aggr"].values.astype(float); prem = new["px"].values.astype(float) * new["size"].values.astype(float) * 100
t0 = FV._open_ms(day); sec = (new["ts_ms"].values.astype("int64") - t0) / 1000.0
ok = np.isfinite(ag) & (ag != 0) & (prem >= FV.FLOOR) & (sec >= 0) & (sec < FV.N * 60)
cp = np.sign(new["cp"].values.astype(float))
rows = [[round(float(a), 1), float(b), int(c), int(round(float(d))), int(e)] for a, b, c, d, e in
        zip(sec[ok], new["strike"].values[ok], cp[ok], prem[ok], (np.sign(ag) * cp)[ok])]
s = pd.read_parquet(f"{Z}/spx1m.parquet")
m = ((s["ts_ms"].values.astype("int64") - t0) // 60000).astype(int); k = (m >= 0) & (m < FV.N)
px = np.full(FV.N, np.nan); px[m[k]] = s["close"].values[k]
json.dump({"day": day, "v": 1, "thin": False, "rebuilt_offline": True, "p": rows,
           "spx": [None if not np.isfinite(v) else round(float(v), 2) for v in px]}, open(f"{S}/state/flowdays/{day}.json", "w"))
print(day, "prints >= floor:", len(rows), "spx minutes:", int(np.isfinite(px).sum()), "FLOOR", FV.FLOOR, "N", FV.N)
