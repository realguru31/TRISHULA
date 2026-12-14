import pandas as pd, numpy as np, itertools
ET = "America/New_York"; Z = "days/x/d1214_1200/"
P = pd.read_parquet(Z + "prints.parquet", columns=["ts_ms", "exp", "strike", "cp", "px", "size", "aggr", "spread_leg", "delta", "spot", "src", "valid"])
P["t"] = pd.to_datetime(P.ts_ms, unit="ms", utc=True).dt.tz_convert(ET).dt.tz_localize(None)
P = P[(P.t >= "2026-12-13 20:15") & (P.t < "2026-12-14 09:30")]
P = P[P.valid.fillna(True).astype(bool)]
print("delta coverage", P.delta.notna().mean().round(3), "| spot coverage", P.spot.notna().mean().round(3))
es = pd.read_parquet(Z + "es1m.parquet"); es["t"] = pd.to_datetime(es.ts_ms, unit="ms", utc=True).dt.tz_convert(ET).dt.tz_localize(None)
esS = es.set_index("t").close
S = P.spot.where(P.spot.notna(), pd.Series(esS.reindex(P.t.dt.floor("min")).values, index=P.index))
a = np.sign(pd.to_numeric(P.aggr, errors="coerce").fillna(0))
import sys; sys.path.insert(0, "/home/claude/trishula/trishula")
from core import skewbot as SB
exp_end = pd.to_datetime(P.e if "e" in P else P.exp.astype(str)) + pd.Timedelta(hours=16)
T = np.maximum((exp_end - P.t).dt.total_seconds().values, 300) / (365.25 * 86400)
iv, dimp = SB.implied(P.px.astype(float).values, S.astype(float).values, P.strike.astype(float).values, T, P.cp.values)
d = pd.Series(dimp, index=P.index)
print("trade-implied delta: median |d|", round(float(np.nanmedian(np.abs(dimp))), 3))
P["prem"] = a * P["size"] * P.px.astype(float) * 100
P["dn"] = a * P["size"] * d * S.astype(float) * 100
P["bull"] = a * np.sign(P.cp.astype(float)) * P["size"] * P.px.astype(float) * 100   # bought calls / sold puts = +
P["e"] = P.exp.astype(str)
# AG bars: his clock + 1 h = ET; 10-min buckets
ag = pd.read_csv("ag1214/ag_bottom.csv")
ag["t"] = pd.Timestamp("2026-12-13 21:00") + pd.to_timedelta(ag.h, unit="h")
ag = ag[(ag.t >= "2026-12-13 21:00") & (ag.t < "2026-12-14 09:00")]
agb = ag.set_index("t").bar_M.resample("10min").median()
agb = agb[agb.index < "2026-12-14 08:50"]
res = []
for meas, univ, legs, agg in itertools.product(["prem", "bull", "dn"], ["0DTE", "0+1DTE"], ["all", "single"],
                                              ["bucket", "cum2015", "cum2100", "roll30", "roll60", "roll120", "roll240"]):
    q = P if univ == "0+1DTE" else P[P.e == "2026-12-14"]
    if legs == "single": q = q[~q.spread_leg.fillna(False).astype(bool)]
    b = q.set_index("t")[meas].resample("10min").sum()
    b = b.reindex(pd.date_range("2026-12-13 20:10", "2026-12-14 09:20", freq="10min"), fill_value=0.0)
    if agg == "bucket": y = b
    elif agg == "cum2015": y = b.cumsum()
    elif agg == "cum2100": y = b[b.index >= "2026-12-13 21:00"].cumsum()
    else: y = b.rolling(int(agg[4:]) // 10, min_periods=1).sum()
    y = (y / 1e6).reindex(agb.index)
    m = y.notna() & agb.notna()
    r = np.corrcoef(y[m], agb[m])[0, 1]
    scale = np.polyfit(y[m], agb[m], 1)[0]
    res.append((meas, univ, legs, agg, round(r, 3), round(scale, 2), round(float(y[m].min()), 0), round(float(y[m].max()), 0)))
R = pd.DataFrame(res, columns=["measure", "expiries", "legs", "aggregation", "corr", "his/ours", "our min $M", "our max $M"])
print(R.sort_values("corr", ascending=False).head(14).to_string(index=False))
print("his bars: min", round(agb.min()), "max", round(agb.max()))
R.to_csv("ag1214/fit_results.csv", index=False)

# ── side by side, 30-min
q = P[P.e == "2026-12-14"]
b = pd.DataFrame({k: q.set_index("t")[k].resample("30min").sum() / 1e6 for k in ("dn", "bull", "prem")})
b["n"] = q.set_index("t")["size"].resample("30min").sum()
b["calls_dn"] = q[q.cp > 0].set_index("t")["dn"].resample("30min").sum() / 1e6
b["puts_dn"] = q[q.cp < 0].set_index("t")["dn"].resample("30min").sum() / 1e6
b["cum_dn"] = b.dn.cumsum()
b["his"] = agb.resample("30min").mean()
b["es"] = esS.resample("30min").last()
print(b.loc["2026-12-13 20:00":"2026-12-14 09:00"].round(1).to_string())
