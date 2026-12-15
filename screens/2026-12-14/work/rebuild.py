import sys, json, itertools; sys.path.insert(0, "/home/claude/trishula/trishula")
import pandas as pd, numpy as np
from scipy.stats import norm, spearmanr
from core import skewbot as SB
ET = "America/New_York"; Z = "days/x/d1214_1200/"; D0, D1 = "2026-12-14", "2026-12-15"; BASIS = 67.4
spx = pd.read_pickle("ag1214/spx_on.pkl")
# ── his grid: 10-min × 5-pt cells, median palette band
mp = json.load(open("ag1214/top_map.json")); s, e, k = pd.Timestamp(mp["start"]), pd.Timestamp(mp["end"]), mp["kpx"]
px = pd.read_csv("ag1214/top_pixels.csv"); x0, x1 = 159, 1238
px["t"] = s + (px.x - x0) / (x1 - x0) * (e - s)
px["spx"] = spx.reindex(pd.DatetimeIndex(px.t).floor("min"), method="nearest").values
px["price"] = px.spx + (px.yline - px.y) / k
px["tc"] = pd.DatetimeIndex(px.t).floor("10min"); px["pc"] = (px.price / 5).round() * 5
his = px[(px.price - px.spx).abs() <= 60].groupby(["tc", "pc"]).band.median()
print("his cells", len(his), "| band shares near price", his.round().value_counts(normalize=True).sort_index().round(2).to_dict())
# ── prints → trade-implied IV for the smile, and flow
P = pd.read_parquet(Z + "prints.parquet", columns=["ts_ms", "exp", "strike", "cp", "px", "size", "aggr", "valid"])
P["t"] = pd.to_datetime(P.ts_ms, unit="ms", utc=True).dt.tz_convert(ET).dt.tz_localize(None)
P["e"] = P.exp.astype(str)
P = P[(P.t >= "2026-12-13 20:15") & (P.t < "2026-12-14 09:30") & P.e.isin([D0, D1]) & P.valid.fillna(True).astype(bool) & (P.px >= 0.10)].copy()
P["S"] = spx.reindex(P.t.dt.floor("min"), method="nearest").values
P["T"] = np.maximum((pd.to_datetime(P.e) + pd.Timedelta(hours=16) - P.t).dt.total_seconds().values, 300) / (365.25 * 86400)
P["iv"], P["d"] = SB.implied(P.px.astype(float).values, P.S.values, P.strike.astype(float).values, P["T"].values, P.cp.values)
P = P[(P.iv > .04) & (P.iv < 2.5)]
P["lk"] = np.log(P.strike / P.S); P["cust"] = np.sign(pd.to_numeric(P.aggr, errors="coerce").fillna(0)) * P["size"]
C = pd.read_parquet(Z + "chain_snapshots.parquet", columns=["ts_ms", "exp", "strike", "cp", "oi"])
c0 = C[C.ts_ms == C.ts_ms.min()]
OI = {ex: c0[c0.exp.astype(str) == ex].groupby(["strike", "cp"]).oi.sum() for ex in (D0, D1)}
print("OI totals", {k_: int(v.sum()) for k_, v in OI.items()})
grid = np.arange(7020, 7201, 5.0); cols = pd.date_range("2026-12-13 21:00", "2026-12-14 09:00", freq="10min")
def smile(ex, g, prev):
    w = P[(P.e == ex) & (P.t < g) & (P.t >= g - pd.Timedelta(minutes=30))]
    if len(w) < 15 or w.lk.nunique() < 4: return prev
    c = np.polyfit(w.lk, w.iv, 2, w=np.sqrt(w["size"]))
    return c
fields = {}
VAR = list(itertools.product(["flat", "smile"], ["0DTE", "0+1DTE"], ["OI", "OI+vol"], ["unsigned", "puts+", "calls+", "dealer"]))
acc = {v: [] for v in VAR}
prev = {D0: None, D1: None}
for g in cols:
    S = float(spx.asof(g))
    for ex in (D0, D1): prev[ex] = smile(ex, g, prev[ex])
    atm = P[(P.t < g) & (P.t >= g - pd.Timedelta(minutes=30)) & (P.d.abs().between(.35, .65)) & (P.e == D0)].iv.median()
    vol = P[P.t < g].groupby(["e", "strike", "cp"])["size"].sum(); cnet = P[P.t < g].groupby(["e", "strike", "cp"]).cust.sum()
    for v in VAR:
        ivm, exs, wt, sg = v
        tot = np.zeros(len(grid))
        for ex in ([D0] if exs == "0DTE" else [D0, D1]):
            oi = OI[ex]
            if not len(oi): continue
            Kc = np.array([kk for kk, _ in oi.index], float); cp = np.array([c_ for _, c_ in oi.index])
            W = oi.values.astype(float).copy()
            if wt == "OI+vol": W = W + vol.reindex([(ex, kk, c_) for kk, c_ in oi.index]).fillna(0).values
            if sg == "puts+": W = np.where(cp < 0, W, -W)
            elif sg == "calls+": W = np.where(cp > 0, W, -W)
            elif sg == "dealer": W = np.where(cp < 0, W, -W) - cnet.reindex([(ex, kk, c_) for kk, c_ in oi.index]).fillna(0).values
            Tg = max((pd.Timestamp(ex + " 16:00") - g).total_seconds(), 300) / (365.25 * 86400)
            if ivm == "smile" and prev[ex] is not None:
                ivK = np.clip(np.polyval(prev[ex], np.log(Kc / S)), .05, 2.5)
            else:
                ivK = np.full(len(Kc), float(atm) if atm == atm else .25)
            sq = ivK[None, :] * np.sqrt(Tg)
            d1 = (np.log(grid[:, None] / Kc[None, :]) + .5 * ivK[None, :] ** 2 * Tg) / sq
            tot += ((norm.pdf(d1) / (grid[:, None] * sq)) * W[None, :]).sum(1) * grid ** 2
        acc[v].append(np.abs(tot) if sg == "unsigned" else tot)
rows = []
for v in VAR:
    F = pd.DataFrame(np.array(acc[v]).T, index=grid, columns=cols).stack()
    F.index.names = ["pc", "tc"]; F = F.swaplevel().sort_index()
    j = pd.concat([his.rename("his"), F.rename("ours")], axis=1, join="inner").dropna()
    r = spearmanr(j.his, j.ours).statistic
    # also within each time column (shape by price), averaged
    rc = j.groupby(level=0).apply(lambda d: spearmanr(d.his, d.ours).statistic if d.his.nunique() > 1 and len(d) > 4 else np.nan).mean()
    # and across time (column means)
    cm = j.groupby(level=0).mean(); rt = spearmanr(cm.his, cm.ours).statistic
    rows.append((*v, round(r, 3), round(rc, 3), round(rt, 3), len(j)))
    fields[v] = F
R = pd.DataFrame(rows, columns=["IV", "expiries", "weights", "sign", "overall rho", "by price (per column)", "over time", "cells"])
print(R.sort_values("overall rho", ascending=False).to_string(index=False))
R.to_csv("ag1214/rebuild_scores.csv", index=False); pd.to_pickle(fields, "ag1214/rebuild_fields.pkl"); his.to_pickle("ag1214/his_grid.pkl")
