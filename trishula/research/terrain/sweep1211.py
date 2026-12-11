"""11 Dec 14:44 ET: Dan (VS3D) Gamma 0DTE + Charm Total Position vs our Terrain, every coded setting.
Method as sweep.py / sweep1125.py: digitize his panel to a signed intensity on price x time (green +, red -), rebuild our
field at the same moment from the 11 Dec close zip, score shape rho (all / projection), sign agreement where his colour is
clear (|v| > .15), zero-boundary distance and his solid lines (magenta = local MAX, cyan = local MIN) vs ours, in points.
Calibration (original 2573x1237 PNG): price y = 1.2865*(165 + (7140-p)*2.3333) gamma, 1.2865*(635 + ...) charm;
time x = 1.2865*(60 + (h-10)*84.67) + 6 (h = ET hours; +6 px from fitting the 11:33 high).
usage: python3 sweep1211.py <scratchpad> <png> <zipdir> <out.pkl>"""
import sys, datetime as dt, json
S0, PNG, D, OUT = sys.argv[1:5]
sys.path.insert(0, S0 + "/app/trishula")
import numpy as np, pandas as pd
from PIL import Image
from scipy.ndimage import median_filter
from scipy.stats import spearmanr
from scipy.signal import argrelextrema
from core import terrain as T, signs as SG
ET = "America/New_York"; K = 1.2865
day = dt.date(2026, 12, 11); now = dt.datetime(2026, 12, 11, 14, 44); nowm = 14 * 60 + 44
prices = np.linspace(7021, 7159, 70)
taus = [dt.datetime(2026, 12, 11, 9, 30) + dt.timedelta(seconds=s) for s in np.linspace(0, 6.5 * 3600, 84)]
mins = np.array([t.hour * 60 + t.minute + t.second / 60 for t in taus]); proj = mins >= nowm
img = np.asarray(Image.open(PNG).convert("RGB")).astype(float)
r, g, b = img[..., 0], img[..., 1], img[..., 2]
cyan = (g > 150) & (b > 150) & (r < 140)
mag = (r > 140) & (b > 60) & (g < 90) & (r - g > 90) & (b - g > 30)
v = np.where(g > r, g - np.maximum(r, b), -(r - np.maximum(g, b)))
v = median_filter(np.where(cyan | mag, 0, v), size=9)
X = lambda m: K * (60 + (m / 60 - 10) * 84.67) + 6
PANELS = {"Gamma 0DTE": dict(y0=165, ybox=(152, 575)), "Charm Total": dict(y0=635, ybox=(755, 1178))}
def Y(p, y0): return K * (y0 + (7140 - p) * 2.3333)
def dan(pn):
    y0 = PANELS[pn]["y0"]; lo, hi = PANELS[pn]["ybox"]
    DF = np.full((len(prices), len(mins)), np.nan)
    for i, p in enumerate(prices):
        for j, m in enumerate(mins):
            yy, xx = int(Y(p, y0)), int(X(m))
            if lo + 3 <= yy <= hi - 3 and 40 <= xx <= 948: DF[i, j] = v[yy, xx]
    DF = np.clip(DF / (np.nanpercentile(np.abs(DF), 98) or 1), -1, 1)
    lines = {"MAX": np.full(len(mins), np.nan), "MIN": np.full(len(mins), np.nan)}
    for nm, mk in (("MAX", mag), ("MIN", cyan)):
        for j, m in enumerate(mins):
            if m < nowm: continue
            xx = int(X(m))
            if not (40 <= xx <= 948): continue
            ys = np.nonzero(mk[lo:hi, max(0, xx - 1):xx + 2].any(1))[0] + lo
            ps = 7140 - (ys / K - y0) / 2.3333
            ps = ps[(ps > 7022) & (ps < 7158)]
            if len(ps):   # nearest cluster to spot (his near-spot line; the far 7150+ cyan is reported separately)
                near = ps[np.argmin(np.abs(ps - 7090))]; lines[nm][j] = np.median(ps[np.abs(ps - near) < 6])
    return DF, lines
def crossings(col, pg, clear=0.0):
    s = np.sign(col); out = []
    for i in range(len(col) - 1):
        if s[i] != s[i + 1] and s[i] != 0 and s[i + 1] != 0:
            if clear and (np.nanmax(np.abs(col[max(0, i - 3):i + 1])) < clear or np.nanmax(np.abs(col[i + 1:i + 5])) < clear): continue
            out.append((pg[i] + pg[i + 1]) / 2)
    return out
def extrema(Z, sign):
    thr = 0.08 * (np.percentile(np.abs(Z), 95) or 1); pts = {}
    for j in range(Z.shape[1]):
        cv = sign * Z[:, j]; idx = argrelextrema(cv, np.greater, order=3)[0]
        pts[j] = [i for i in idx if cv[i] > thr and 1 <= i < Z.shape[0] - 1]
    return pts
DANS = {pn: dan(pn) for pn in PANELS}
for pn, (DF, L) in DANS.items():
    print(pn, "his lines:", {k: {f"{int(m)//60}:{int(m)%60:02d}": round(x, 1) for m, x in zip(mins, a) if x == x and int(m) % 15 < 5} for k, a in L.items()})
    j = int(np.argmin(np.abs(mins - nowm))); print("  his zero crossings @14:44:", [round(x) for x in crossings(DF[:, j], prices, .15)],
          " @15:30:", [round(x) for x in crossings(DF[:, int(np.argmin(np.abs(mins - 930)))], prices, .15)])
np.save(OUT.replace(".pkl", "_dan.npy"), np.stack([DANS[p][0] for p in PANELS]))
c = pd.read_parquet(D + "chain_snapshots.parquet"); c["exp"] = c["exp"].astype(str)
book = pd.read_parquet(D + "book.parquet"); book["exp"] = book["exp"].astype(str)
P = pd.read_parquet(D + "prints.parquet"); C5 = pd.read_parquet(D + "candles5.parquet"); legs = json.load(open(D + "legs.json"))
for col in ("exp", "sym", "ev_type"):
    if col in P: P[col] = P[col].astype(str)
now_ms = int(pd.Timestamp(now).tz_localize(ET).value // 10**6)
snap = c[c.ts_ms <= now_ms].ts_ms.max(); ch0 = c[c.ts_ms == snap].copy()
ch0["type"] = np.where(ch0.cp > 0, "call", "put"); ch0["volume"] = ch0["day_volume"]
spot = float(ch0["spot"].dropna().iloc[-1]); exps_all = sorted(e for e in ch0.exp.unique() if e >= str(day))
print("snapshot", pd.Timestamp(snap, unit="ms", tz="UTC").tz_convert(ET), "spot", spot, "exps", exps_all[:3], len(exps_all))
signs = {"naive": None, "signed all": "dsign"}
for e in exps_all[:2]:
    for sl, nm in ((True, "single-leg"), (False, "opening")):
        tb = SG.dsign_table(P, C5, legs, e, now_ms, single_leg=sl)
        if len(tb):
            colx = "seed_dsign" if nm == "opening" else "dsign"
            signs.setdefault(nm, {}).update(dict(zip(tb["sym"].astype(str), tb[colx])))
res = []
for sname, sv in signs.items():
    ch = ch0.copy()
    if isinstance(sv, dict): ch["dsign"] = ch["sym"].astype(str).map(sv)
    for exset in ("0DTE", "0+1DTE", "0DTE+book.35", "0DTE+book1", "0+1DTE+book.35"):
        ex = exps_all[:1] if exset.startswith("0DTE") else exps_all[:2]; chx = ch
        if "book" in exset:
            w = 0.35 if ".35" in exset else 1.0
            b2 = book[~book.exp.isin(ex)].assign(dsign=lambda q: np.where(q.cp > 0, 1.0, -1.0) * w, day_volume=0.0)
            b2 = b2.assign(type=np.where(b2.cp > 0, "call", "put"), volume=0.0)
            chx = pd.concat([ch, b2[[k for k in b2.columns if k in ch.columns]]], ignore_index=True); ex = ex + sorted(b2.exp.unique())
        for wt in T.WEIGHTS:
            for vw in ((0.05, 0.25, 1.0) if ("Vol" in wt or "+" in wt) else (1.0,)):
                for fm in T.FIELD_MODES:
                    for greek, pn in (("Gamma", "Gamma 0DTE"), ("Charm", "Charm Total")):
                        DF, L = DANS[pn]
                        try:
                            pg, Z, _ = T.terrain_grid(chx, spot, ex, now, day, greek=greek, field_mode=fm, p_min=prices[0], p_max=prices[-1],
                                                      n_price=len(prices), weighting=wt, signed=(sname != "naive"), units="minis", vol_w=vw,
                                                      taus_override=taus)
                        except Exception as er:
                            continue
                        Vs, _ = T.terrain_scale(Z, "Percentile", None, 95)
                        mm = np.isfinite(DF); mc = mm & (np.abs(np.nan_to_num(DF)) > .15)
                        rho = spearmanr(Vs[mm], DF[mm]).correlation
                        rhop = spearmanr(Vs[mm & proj[None, :]], DF[mm & proj[None, :]]).correlation
                        sg = float((np.sign(Z[mc]) == np.sign(DF[mc])).mean())
                        sgp = float((np.sign(Z[mc & proj[None, :]]) == np.sign(DF[mc & proj[None, :]])).mean())
                        zd = []
                        for j in np.nonzero(proj)[0]:
                            dz = crossings(DF[:, j], prices, .15); oz = crossings(Z[:, j], pg)
                            for x in dz: zd.append(min([abs(x - y) for y in oz], default=70.0))
                        ln = {}
                        for nm, sgn in (("MAX", 1), ("MIN", -1)):
                            pts = extrema(Z, sgn); dd = []; cov = 0; tot = 0
                            for j in np.nonzero(np.isfinite(L[nm]))[0]:
                                tot += 1; near = [pg[i] for i in pts[j] if abs(pg[i] - L[nm][j]) <= 40]
                                if near: cov += 1; dd.append(min(abs(x - L[nm][j]) for x in near))
                            ln[nm] = (cov / tot if tot else np.nan, np.median(dd) if dd else np.nan, tot)
                        j0 = int(np.argmin(np.abs(mins - nowm)))
                        res.append(dict(panel=pn, sign=sname, exps=exset, weighting=wt, vol_w=vw, field=fm.split()[0], rho=rho, rho_proj=rhop,
                                        sign_agree=sg, sign_proj=sgp, zero_err=np.median(zd) if zd else np.nan, n_zero=len(zd),
                                        max_cov=ln["MAX"][0], max_err=ln["MAX"][1], min_cov=ln["MIN"][0], min_err=ln["MIN"][1],
                                        at_spot=float(np.interp(spot, pg, Z[:, j0])), our_zero_now=[round(x) for x in crossings(Z[:, j0], pg)]))
    print(sname, len(res), flush=True)
R = pd.DataFrame(res); R.to_pickle(OUT); print("rows", len(R))
