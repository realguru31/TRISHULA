import sys, time
import numpy as np, pandas as pd
from scipy.stats import norm
X = "/tmp/claude-0/-home-claude-trishula/d15aef0f-9547-5560-b56a-2a4758d12985/scratchpad/data/"
OUT = "/tmp/claude-0/-home-claude-trishula/d15aef0f-9547-5560-b56a-2a4758d12985/scratchpad/work/sk/"
DAYS = {"2026-11-20": "z_20261120_close", "2026-11-23": "z_20261123_1400", "2026-11-24": "z_20261124_close",
        "2026-11-25": "z_20261125_1400", "2026-11-30": "z_20261130_1530", "2026-12-01": "z_20261201_close", "2026-12-02": "z_20261202_close",
        "2026-12-03": "z_20261203_close", "2026-12-08": "z_20261208_close", "2026-12-09": "z_20261209_close", "2026-12-11": "z_20261211_close", "2026-12-14": "z_20261214_close", "2026-12-15": "z_20261215_close", "2026-12-16": "z_20261216_close", "2026-12-17": "z_20261217_close", "2026-12-21": "z_20261221_close", "2026-12-22": "z_20261222_close", "2026-12-24": "z_20261224_close", "2026-12-28": "z_20261228_close", "2026-12-31": "z_20261231_close"}   # 11 Dec chain from 12:34 only. 4 + 7 Dec: no intraday chain (thin close copies); 18 Nov zip gone
ET = "America/New_York"; YR = 365.25 * 86400


def bs(S, K, T, v, cp):
    sq = v * np.sqrt(T); d1 = (np.log(S / K) + .5 * v * v * T) / sq; d2 = d1 - sq
    c = S * norm.cdf(d1) - K * norm.cdf(d2)
    return np.where(cp > 0, c, c - S + K), np.where(cp > 0, norm.cdf(d1), norm.cdf(d1) - 1)


def implied(px, S, K, T, cp):
    lo, hi = np.full(len(px), .01), np.full(len(px), 4.0)
    for _ in range(45):
        mid = (lo + hi) / 2; p, _ = bs(S, K, T, mid, cp)
        up = p > px; hi = np.where(up, mid, hi); lo = np.where(up, lo, mid)
    v = (lo + hi) / 2; _, d = bs(S, K, T, v, cp)
    return v, d


def buckets(iv, ad, w):
    out = {}
    for nm, a, b in (("atm", .40, .60), ("d25", .18, .32), ("d10", .05, .15)):
        k = (ad >= a) & (ad <= b)
        out[nm] = np.average(iv[k], weights=w[k]) if k.sum() >= 3 else np.nan
    return out


rows = []
spxd = {}
for day, d in DAYS.items():
    t = time.time()
    s = pd.read_parquet(X + d + "/spx1m.parquet"); tt = pd.to_datetime(s.ts_ms, unit="ms", utc=True).dt.tz_convert(ET)
    s = s[tt.dt.strftime("%Y-%m-%d") == day]; mm = (tt[s.index].dt.hour * 60 + tt[s.index].dt.minute).values
    spxd[day] = pd.Series(s.close.values, index=mm).groupby(level=0).last().reindex(range(570, 961)).ffill()
    t0 = int(pd.Timestamp(f"{day} 09:30").tz_localize(ET).value // 10**6)
    P = pd.read_parquet(X + d + "/prints.parquet", columns=["ts_ms", "exp", "strike", "cp", "px", "size", "spread_leg", "valid", "spot"])
    P = P[(P.exp.astype(str) == day) & (P.px >= .10) & (~P.spread_leg.fillna(False).astype(bool)) & P.spot.notna()]
    if "valid" in P: P = P[P.valid.fillna(True).astype(bool)]
    P = P[(P.ts_ms >= t0 + 15 * 60_000) & (P.ts_ms <= t0 + 361 * 60_000)]
    T = np.maximum((t0 + 390 * 60_000 - P.ts_ms.values) / 1000, 300) / YR
    iv, de = implied(P.px.values.astype(float), P.spot.values.astype(float), P.strike.values.astype(float), T, P.cp.values)
    P = P.assign(iv=iv, ad=np.abs(de), m=570 + (P.ts_ms.values - t0) // 60_000)
    P = P[(P.ad >= .03) & (P.ad <= .60) & (P.iv > .03) & (P.iv < 3)]
    otm = ((P.cp > 0) & (P.strike >= P.spot)) | ((P.cp < 0) & (P.strike <= P.spot)) | (P.ad >= .40)
    P = P[otm]
    C = pd.read_parquet(X + d + "/chain_snapshots.parquet", columns=["ts_ms", "exp", "strike", "cp", "iv", "delta", "spot"])
    C = C[(C.exp.astype(str) == day) & C.iv.between(.01, 3) & C.delta.notna()]
    C = C.assign(m=570 + (C.ts_ms.values - t0) // 60_000, ad=C.delta.abs())
    qsnap = {}
    for m, g in C.groupby("m"):
        S = g.spot.median(); g = g[((g.cp > 0) & (g.strike >= S)) | ((g.cp < 0) & (g.strike <= S)) | (g.ad >= .4)]
        rr = {}
        for side, sg in (("c", 1), ("p", -1)):
            x = g[g.cp == sg]; b = buckets(x.iv.values, x.ad.values, np.ones(len(x)))
            rr[side] = b
        qsnap[m] = rr
    qm = np.array(sorted(qsnap))
    for m in range(600, 931, 5):
        r = dict(day=day, m=m)
        w = P[(P.m > m - 15) & (P.m <= m)]
        for side, sg in (("c", 1), ("p", -1)):
            x = w[w.cp == sg]; b = buckets(x.iv.values, x.ad.values, x["size"].values.astype(float))
            r[f"t{side}_atm"], r[f"t{side}_25"], r[f"t{side}_10"] = b["atm"], b["d25"], b["d10"]
        i = np.searchsorted(qm, m, side="right") - 1
        if i >= 0 and m - qm[i] <= 10:
            q = qsnap[qm[i]]; r["qm"] = qm[i]
            for side in "cp":
                r[f"q{side}_atm"], r[f"q{side}_25"], r[f"q{side}_10"] = q[side]["atm"], q[side]["d25"], q[side]["d10"]
        rows.append(r)
    print(day, len(P), f"{time.time()-t:.0f}s", flush=True)
F = pd.DataFrame(rows)
for k in "tq":
    atm = F[[f"{k}c_atm", f"{k}p_atm"]].mean(axis=1)
    F[f"{k}_atm"] = atm
    for side in "cp":
        F[f"{k}{side}_flex"] = ((F[f"{k}{side}_10"] + atm) / 2 - F[f"{k}{side}_25"]) / atm
F["b"] = ((F.m - 570) // 30)
F.to_pickle(OUT + "flex.pkl"); pd.to_pickle(spxd, OUT + "spxd.pkl")
print(F.describe().T[["count", "mean", "50%"]].round(3).to_string())
