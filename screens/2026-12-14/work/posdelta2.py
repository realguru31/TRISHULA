import sys; sys.path.insert(0, "/home/claude/trishula/trishula")
import pandas as pd, numpy as np
from core import skewbot as SB
from scipy.stats import norm
ET = "America/New_York"; Z = "days/x/d1214_1200/"
P = pd.read_parquet(Z + "prints.parquet", columns=["ts_ms", "sym", "exp", "strike", "cp", "px", "size", "aggr", "spread_leg", "spot", "valid"])
P["t"] = pd.to_datetime(P.ts_ms, unit="ms", utc=True).dt.tz_convert(ET).dt.tz_localize(None)
P = P[(P.t >= "2026-12-13 20:15") & (P.t < "2026-12-14 09:30") & P.valid.fillna(True).astype(bool)].copy()
es = pd.read_parquet(Z + "es1m.parquet"); es["t"] = pd.to_datetime(es.ts_ms, unit="ms", utc=True).dt.tz_convert(ET).dt.tz_localize(None)
esS = es.set_index("t").close
live = P[P.spot.notna()]
basis = float((pd.Series(esS.reindex(live.t.dt.floor("min")).values, index=live.index) - live.spot).median())
print("ES − SPX basis", round(basis, 2))
spot = (esS - basis).loc["2026-12-13 20:00":"2026-12-14 09:30"]
P["S"] = (esS - basis).reindex(P.t.dt.floor("min")).values
P["e"] = P.exp.astype(str); P["a"] = np.sign(pd.to_numeric(P.aggr, errors="coerce").fillna(0))
end = pd.to_datetime(P.e) + pd.Timedelta(hours=16)
T = np.maximum((end - P.t).dt.total_seconds().values, 300) / (365.25 * 86400)
P["iv"], _ = SB.implied(P.px.astype(float).values, P.S.astype(float).values, P.strike.astype(float).values, T, P.cp.values)
ag = pd.read_csv("ag1214/ag_bottom.csv"); ag["t"] = pd.Timestamp("2026-12-13 21:00") + pd.to_timedelta(ag.h, unit="h")
agb = ag.set_index("t").bar_M.resample("10min").median().loc["2026-12-13 21:00":"2026-12-14 08:40"]
def pos_delta(q, start, look=None):
    q = q[q.t >= start]
    grid = pd.date_range(pd.Timestamp(start).floor("10min"), "2026-12-14 09:20", freq="10min")
    out = []
    for g in grid:
        w = q[q.t < g + pd.Timedelta(minutes=10)]
        if look: w = w[w.t >= g + pd.Timedelta(minutes=10) - pd.Timedelta(minutes=look)]
        if not len(w): out.append(0.0); continue
        pos = w.groupby("sym").agg(n=("a", lambda s: 0), K=("strike", "last"), cp=("cp", "last"), iv=("iv", "last"), e=("e", "last"))
        pos["n"] = (w.a * w["size"]).groupby(w.sym).sum()
        S = float(spot.asof(g + pd.Timedelta(minutes=10)))
        Tg = np.maximum((pd.to_datetime(pos.e) + pd.Timedelta(hours=16) - (g + pd.Timedelta(minutes=10))).dt.total_seconds().values, 300) / (365.25 * 86400)
        iv = pos.iv.clip(0.03, 3).values
        d1 = (np.log(S / pos.K.values) + .5 * iv * iv * Tg) / (iv * np.sqrt(Tg))
        dl = np.where(pos.cp.values > 0, norm.cdf(d1), norm.cdf(d1) - 1)
        out.append(float((pos.n.values * dl).sum() * S * 100))   # CUSTOMER delta $ of today's positions
    return pd.Series(out, index=grid) / 1e6
rows = []
for univ in ("0DTE", "0+1DTE"):
    for legs in ("all", "single", "spread only"):
        q = P if univ == "0+1DTE" else P[P.e == "2026-12-14"]
        sl = q.spread_leg.fillna(False).astype(bool)
        q = q[~sl] if legs == "single" else q[sl] if legs == "spread only" else q
        for look in (None, 60, 120, 180, 240, 360):
            y = pos_delta(q, "2026-12-13 20:15", look).reindex(agb.index)
            m = y.notna() & agb.notna()
            r = np.corrcoef(y[m], agb[m])[0, 1]; sc = np.polyfit(y[m], agb[m], 1)[0]
            rows.append((univ, legs, look or "all", round(r, 3), round(sc, 2), round(y.min()), round(y.max())))
R = pd.DataFrame(rows, columns=["expiries", "legs", "lookback", "corr", "his/ours", "our min", "our max"])
R["abs"] = R["corr"].abs()
print(R.sort_values("abs", ascending=False).head(12).drop(columns="abs").to_string(index=False))
R.to_csv("ag1214/posdelta_grid.csv", index=False)
