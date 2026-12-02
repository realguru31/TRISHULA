import sys, datetime as dt, json
sys.path.insert(0, "/home/claude/trishula/trishula")
import numpy as np, pandas as pd
from PIL import Image
from scipy.ndimage import median_filter
from scipy.stats import spearmanr
from scipy.signal import argrelextrema
from core import terrain as T, signs as SG
S0 = "/tmp/claude-0/-home-claude/dee3bb00-9e12-54e5-970a-89cb0441116b/scratchpad/"
D = S0 + "days/x/d1202_1200/"; ET = "America/New_York"; day = dt.date(2026, 12, 2); DS = "2026-12-02"
prices = np.linspace(7352, 7508, 80)
taus = [dt.datetime(2026, 12, 2, 9, 30) + dt.timedelta(seconds=s) for s in np.linspace(0, 6.5 * 3600, 84)]
mins = np.array([t.hour * 60 + t.minute + t.second / 60 for t in taus])
TG = {"TOTAL": dict(img="dan/d1202_g.png", now=(10, 18), x945=70, pxm=1.742, x0=63, x1=717),
      "0DTE": dict(img="dan/d1202_0dte.png", now=(10, 29), x945=39, pxm=1.672, x0=14, x1=669)}
Y = lambda p: 43 + (7500 - p) * 2.45
def target(t):
    img = np.asarray(Image.open(S0 + t["img"]).convert("RGB")).astype(float)
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    cyan = (g > 150) & (b > 150) & (r < 120)
    v = np.where(g > r, g - np.maximum(r, b), -(r - np.maximum(g, b)))
    v = median_filter(np.where(cyan, np.nan, v), size=7)
    Xm = lambda m: t["x945"] + (m - 585) * t["pxm"]
    DF = np.full((len(prices), len(mins)), np.nan)
    for i, p in enumerate(prices):
        for j, m in enumerate(mins):
            y, x = int(Y(p)), int(Xm(m))
            if 22 <= y <= 408 and t["x0"] <= x <= t["x1"]:
                DF[i, j] = v[y, x]
    DF = np.clip(DF / (np.nanpercentile(np.abs(DF), 98) or 1), -1, 1)
    nowm = t["now"][0] * 60 + t["now"][1]
    dl = np.full(len(mins), np.nan)
    for j, m in enumerate(mins):
        x = int(Xm(m))
        if m < nowm or not (t["x0"] <= x <= t["x1"]): continue
        ys = np.nonzero(cyan[22:409, max(0, x - 1):x + 2].any(1))[0] + 22
        ps = 7500 - (ys - 43) / 2.45
        ps = ps[(ps > 7410) & (ps < 7470)]
        if len(ps): dl[j] = ps.mean()
    return DF, dl, nowm
c = pd.read_parquet(D + "chain_snapshots.parquet"); c["exp"] = c["exp"].astype(str)
book = pd.read_parquet(D + "book.parquet"); book["exp"] = book["exp"].astype(str)
P = pd.read_parquet(D + "prints.parquet"); C5 = pd.read_parquet(D + "candles5.parquet"); legs = json.load(open(D + "legs.json"))
for col in ("exp", "sym", "ev_type"):
    if col in P: P[col] = P[col].astype(str)
def minlines(Z, sgn=-1):
    thr = 0.08 * (np.percentile(np.abs(Z), 95) or 1); pts = {}
    for j in range(Z.shape[1]):
        cv = sgn * Z[:, j]; idx = argrelextrema(cv, np.greater, order=3)[0]
        pts[j] = [i for i in idx if cv[i] > thr and 2 <= i < Z.shape[0] - 2]
    return pts
def zero_above(Z, pg, j, spot):
    col = Z[:, j]; i0 = int(np.searchsorted(pg, spot))
    for i in range(i0, len(pg) - 1):
        if np.sign(col[i]) != np.sign(col[i + 1]): return float(pg[i])
    return None
res = []
for tname, t in TG.items():
    DF, dline, nowm = target(t)
    print(tname, "Dan min line:", {f"{int(m)//60}:{int(m)%60:02d}": round(x) for m, x in zip(mins[::8], dline[::8]) if x == x})
    now = dt.datetime(2026, 12, 2, *t["now"]); now_ms = int(pd.Timestamp(now).tz_localize(ET).value // 10**6)
    snap = c[c.ts_ms <= now_ms].ts_ms.max(); ch0 = c[c.ts_ms == snap].copy()
    ch0["type"] = np.where(ch0.cp > 0, "call", "put"); ch0["volume"] = ch0["day_volume"]
    spot = float(ch0["spot"].dropna().iloc[-1]); exps_all = sorted(ch0.exp.unique())
    signs = {"naive": None, "reversed naive": "rev"}
    for e in exps_all[:2]:
        for sl, nm in ((False, "signed all-prints"), (True, "signed single-leg"), (False, "opening book")):
            tb = SG.dsign_table(P, C5, legs, e, now_ms, single_leg=sl)
            if len(tb):
                col = "seed_dsign" if nm == "opening book" else "dsign"
                signs.setdefault(nm, {}).update(dict(zip(tb["sym"].astype(str), tb[col])))
    exsets = ["0DTE"] if tname == "0DTE" else ["0DTE+book.35", "0DTE+book1", "0+1DTE+book.35", "0DTE"]
    proj = mins >= nowm; j13 = int(np.argmin(np.abs(mins - 780)))
    dz13 = zero_above(np.nan_to_num(DF), prices, j13, spot)
    for sname, sv in signs.items():
        ch = ch0.copy()
        if isinstance(sv, dict): ch["dsign"] = ch["sym"].astype(str).map(sv)
        if sv == "rev": ch["dsign"] = -1.0
        for exset in exsets:
            ex = exps_all[:1] if exset.startswith("0DTE") else exps_all[:2]; chx = ch[ch.exp.isin(ex)]
            if "book" in exset:
                w = 0.35 if ".35" in exset else 1.0
                bk = book[~book.exp.isin(ex)].assign(dsign=lambda d: np.where(d.cp > 0, 1.0, -1.0) * w, day_volume=0.0)
                chx = pd.concat([chx, bk[[k for k in bk.columns if k in ch.columns or k == "dsign"]]], ignore_index=True)
                ex = ex + sorted(bk.exp.unique())
            for wt in T.WEIGHTS:
                for vw in ((0.05, 0.25, 1.0) if "Vol" in wt or "+" in wt else (1.0,)):
                    for fm in T.FIELD_MODES:
                        try:
                            pg, Z, _ = T.terrain_grid(chx, spot, ex, now, day, greek="Gamma", field_mode=fm, vol_adj=0.0,
                                                      p_min=prices[0], p_max=prices[-1], n_price=len(prices), weighting=wt,
                                                      signed=(sname != "naive"), units="minis", vol_w=vw, taus_override=taus)
                        except Exception:
                            continue
                        m = np.isfinite(DF) & (np.abs(DF) > 0.15)
                        sg = float((np.sign(Z[m]) == np.sign(DF[m])).mean())
                        V, _ = T.terrain_scale(Z, "Percentile", None, 95); mm = np.isfinite(DF)
                        rho = spearmanr(V[mm], DF[mm]).correlation
                        pts = minlines(Z); dd = []; cov = tot = 0
                        for j in np.nonzero(np.isfinite(dline))[0]:
                            tot += 1; near = [pg[i] for i in pts[j] if abs(pg[i] - dline[j]) <= 30]
                            if near: cov += 1; dd.append(min(abs(x - dline[j]) for x in near))
                        res.append(dict(target=tname, sign=sname, exps=exset, weighting=wt[:14], vol_w=vw, field=fm.split()[0],
                                        sign_agree=sg, rho=rho, line_cov=cov / max(tot, 1), line_err=np.median(dd) if dd else np.nan,
                                        zero13=zero_above(Z, pg, j13, spot), dan_zero13=dz13,
                                        at_spot=float(np.interp(spot, pg, Z[:, int(np.argmin(np.abs(mins - nowm)))]))))
R = pd.DataFrame(res); R.to_pickle(S0 + "dan/sweep1202.pkl"); print(len(R))
