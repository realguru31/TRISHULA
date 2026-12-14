import sys, json; sys.path.insert(0, "/home/claude/trishula/trishula")
import pandas as pd, numpy as np
from core import skewbot as SB
from scipy.stats import norm
ET = "America/New_York"; Z = "days/x/d1214_1200/"; day = "2026-12-14"; BASIS = 67.4
P = pd.read_parquet(Z + "prints.parquet", columns=["ts_ms", "sym", "exp", "strike", "cp", "px", "size", "aggr", "valid"])
P["t"] = pd.to_datetime(P.ts_ms, unit="ms", utc=True).dt.tz_convert(ET).dt.tz_localize(None)
P = P[(P.t >= "2026-12-13 20:15") & (P.t < "2026-12-14 09:30") & (P.exp.astype(str) == day) & P.valid.fillna(True).astype(bool)].copy()
es = pd.read_parquet(Z + "es1m.parquet"); es["t"] = pd.to_datetime(es.ts_ms, unit="ms", utc=True).dt.tz_convert(ET).dt.tz_localize(None)
spx = (es.set_index("t").close - BASIS).sort_index()
P["S"] = spx.reindex(P.t.dt.floor("min"), method="nearest").values
T = np.maximum((pd.Timestamp(day + " 16:00") - P.t).dt.total_seconds().values, 300) / (365.25 * 86400)
P["iv"], P["d"] = SB.implied(P.px.astype(float).values, P.S.values, P.strike.astype(float).values, T, P.cp.values)
atm = P[(P.d.abs() > .35) & (P.d.abs() < .65) & (P.px >= .5)].set_index("t").iv.resample("10min").median()
print("overnight ATM IV (trade-implied, 0DTE), by 30 min, ET:")
print(pd.DataFrame({"atm_iv%": (100 * atm.resample("30min").median()).round(1), "spx": spx.resample("30min").last().round(1)}).loc["2026-12-13 20:00":"2026-12-14 09:00"].T.to_string())
# OI: first chain snapshot of the day (OI is fixed overnight)
C = pd.read_parquet(Z + "chain_snapshots.parquet", columns=["ts_ms", "exp", "strike", "cp", "oi", "iv"])
C = C[C.exp.astype(str) == day]; c0 = C[C.ts_ms == C.ts_ms.min()]
oi = c0.groupby("strike").oi.sum()
print("OI snapshot", pd.to_datetime(C.ts_ms.min(), unit="ms", utc=True).tz_convert(ET), "| total OI", int(oi.sum()), "| top strikes", oi.sort_values().tail(5).to_dict())
# field: price grid γ, OI (+ traded since 20:15), live ATM IV per column, GLOBAL scale (window up to now)
grid = np.arange(7000, 7201, 5.0); cols = pd.date_range("2026-12-13 21:00", "2026-12-14 09:00", freq="10min")
atm_f = atm.reindex(cols, method="nearest").ffill().bfill().clip(.05, 1.5)
traded = P.set_index("t")["size"]
F_oi, F_ot = [], []
for g in cols:
    Tg = max((pd.Timestamp(day + " 16:00") - g).total_seconds(), 300) / (365.25 * 86400); iv = float(atm_f[g])
    vol = P[P.t < g].groupby("strike")["size"].sum()
    K = oi.index.values.astype(float); W1 = oi.values.astype(float); W2 = W1 + vol.reindex(oi.index).fillna(0).values
    sq = iv * np.sqrt(Tg); d1 = (np.log(grid[:, None] / K[None, :]) + .5 * iv * iv * Tg) / sq
    gam = norm.pdf(d1) / (grid[:, None] * sq)
    F_oi.append((gam * W1).sum(1) * grid ** 2); F_ot.append((gam * W2).sum(1) * grid ** 2)
F = pd.DataFrame(np.array(F_ot).T, index=grid, columns=cols)
F.to_pickle("ag1214/field_ot.pkl"); pd.DataFrame(np.array(F_oi).T, index=grid, columns=cols).to_pickle("ag1214/field_oi.pkl")
spx.to_pickle("ag1214/spx_on.pkl"); atm.to_pickle("ag1214/atm_on.pkl")
pk = F.idxmax(); sp = spx.reindex(cols, method="nearest")
print("\ncolumn peak price vs SPX (30-min steps, ET):")
print(pd.DataFrame({"peak": pk, "spx": sp.round(0), "peak-spx": (pk - sp).round(0), "col max / night max": (F.max() / F.values.max()).round(2)}).iloc[::3].to_string())
