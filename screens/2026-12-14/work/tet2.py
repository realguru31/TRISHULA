import pandas as pd, numpy as np
from scipy.stats import norm
ET = "America/New_York"; Z = "days/x/d1214_1200/"; day = "2026-12-14"
spx = pd.read_pickle("ag1214/spx_on.pkl"); atm = pd.read_pickle("ag1214/atm_on.pkl")
P = pd.read_parquet(Z + "prints.parquet", columns=["ts_ms", "exp", "strike", "cp", "size", "aggr", "valid"])
P["t"] = pd.to_datetime(P.ts_ms, unit="ms", utc=True).dt.tz_convert(ET).dt.tz_localize(None)
P = P[(P.t >= "2026-12-13 20:15") & (P.t < "2026-12-14 09:30") & (P.exp.astype(str) == day) & P.valid.fillna(True).astype(bool)]
P["cust"] = np.sign(pd.to_numeric(P.aggr, errors="coerce").fillna(0)) * P["size"]
C = pd.read_parquet(Z + "chain_snapshots.parquet", columns=["ts_ms", "exp", "strike", "cp", "oi"])
C = C[C.exp.astype(str) == day]; c0 = C[C.ts_ms == C.ts_ms.min()]
oi = c0.groupby(["strike", "cp"]).oi.sum()
grid = np.arange(7000, 7201, 5.0); cols = pd.date_range("2026-12-13 21:00", "2026-12-14 09:00", freq="10min")
atm_f = atm.reindex(cols, method="nearest").ffill().bfill().clip(.05, 1.5)
def field(weights):                                   # weights: Series indexed by (strike, cp) → signed contracts, per column fn
    out = []
    for g in cols:
        w = weights(g)
        K = np.array([k for k, _ in w.index], float); W = w.values.astype(float)
        Tg = max((pd.Timestamp(day + " 16:00") - g).total_seconds(), 300) / (365.25 * 86400); iv = float(atm_f[g]); sq = iv * np.sqrt(Tg)
        d1 = (np.log(grid[:, None] / K[None, :]) + .5 * iv * iv * Tg) / sq
        out.append(((norm.pdf(d1) / (grid[:, None] * sq)) * W).sum(1) * grid ** 2)
    return pd.DataFrame(np.array(out).T, index=grid, columns=cols)
def flow_upto(g):
    f = P[P.t < g].groupby(["strike", "cp"]).cust.sum()
    return f
sgn = pd.Series([1 if cp > 0 else -1 for _, cp in oi.index], index=oi.index)
V = {"naive (calls +, puts −)": field(lambda g: oi * sgn),
     "reversed (calls −, puts +)": field(lambda g: -oi * sgn),
     "dealer flow only (− customer net, since 20:15)": field(lambda g: -flow_upto(g).reindex(oi.index).fillna(0)),
     "reversed OI + dealer flow": field(lambda g: -oi * sgn - flow_upto(g).reindex(oi.index).fillna(0))}
sp = spx.reindex(cols, method="nearest")
print("his read: ABOVE price (+10…+60) negative (blue) · BELOW price (−60…−10) positive (warm) · strongest warm late, below")
for name, F in V.items():
    ab = np.array([F.loc[(F.index > s + 10) & (F.index <= s + 60), c].mean() for c, s in zip(cols, sp)])
    be = np.array([F.loc[(F.index < s - 10) & (F.index >= s - 60), c].mean() for c, s in zip(cols, sp)])
    late = cols >= "2026-12-14 05:30"
    pk_rel = (F.idxmax() - sp.values)
    print(f"{name:48s} above<0 {np.mean(ab < 0):.0%} · below>0 {np.mean(be > 0):.0%} · warmest late below price {np.mean(pk_rel[late] < 0):.0%} · late/early max {F.max()[late].mean() / max(F.max()[~late].mean(), 1e-9):.2f}")
    F.to_pickle(f"ag1214/F_{name.split()[0]}.pkl")
