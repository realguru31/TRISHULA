"""21 Dec: Dan (VS3D) Gamma 0DTE + Charm Total Position vs our Terrain, every coded setting, three shots (08:54 / 09:36 / 13:30 ET).
Method as sweep1211.py: digitize his panel to a signed intensity on price x time (+ = green / blue, - = red / gold), rebuild our
field at the same moment from the 21 Dec close zip, score shape rho (all / projection), sign agreement where his colour is clear
(|v| > .15), zero-boundary distance and his solid lines (red/magenta = local MAX, cyan/blue = local MIN) vs ours, in points.
Palette: 08:54 + 09:36 green(+)/red(-); 13:30 blue(+)/gold(-) (user 13:37 ET: "yellow is red").
Calibration (original PNG pixels, from the panels' horizontal gridlines and time-label centres):
  0854: gamma y = 226 + (7380-p)*3.357, charm y = 831 + (7380-p)*3.357; x = 159.5 + 29.7*h (24h axis, h = ET hours from 00:00)
  0936: gamma y = 239 + (7380-p)*3.311, charm y = 841 + (7380-p)*3.322; x = 68 + 90.2*(h-10)
  1330: gamma y = 285 + (7380-p)*2.883, charm y = 789 + (7380-p)*3.24;  x = 105 + 100.2*(h-10)
usage: python3 sweep1221.py <scratchpad> <shot 0854|0936|1330> <png> <zipdir> <out.pkl>"""
import sys, datetime as dt, json
S0, SHOT, PNG, D, OUT = sys.argv[1:6]
sys.path.insert(0, S0 + "/app/trishula")
import numpy as np, pandas as pd
from PIL import Image
from scipy.ndimage import median_filter
from scipy.stats import spearmanr
from scipy.signal import argrelextrema
from core import terrain as T, signs as SG
ET = "America/New_York"
CAL = {"0854": dict(g=(226, 3.357), c=(831, 3.357), x=lambda h: 159.5 + 29.7 * h, gbox=(158, 578), cbox=(763, 1183), xb=(56, 638), pal="gr"),
       "0936": dict(g=(239, 3.311), c=(841, 3.322), x=lambda h: 68 + 90.2 * (h - 10), gbox=(141, 553), cbox=(743, 1157), xb=(24, 607), pal="gr"),
       "1330": dict(g=(285, 2.883), c=(789, 3.24), x=lambda h: 105 + 100.2 * (h - 10), gbox=(124, 542), cbox=(728, 1147), xb=(57, 704), pal="gb")}[SHOT]
LEVELS = {"0854": [7375.98, 7299.77, 7337.88], "0936": [7386.78, 7316.78, 7351.78], "1330": [7345.92, 7321.92, 7333.92]}[SHOT]
hh, mi = int(SHOT[:2]), int(SHOT[2:])
day = dt.date(2026, 12, 21); now = dt.datetime(2026, 12, 21, hh, mi); nowm = hh * 60 + mi
prices = np.linspace(7276, 7408, 67)
taus = [dt.datetime(2026, 12, 21, 9, 30) + dt.timedelta(seconds=s) for s in np.linspace(0, 6.5 * 3600, 84)]
mins = np.array([t.hour * 60 + t.minute + t.second / 60 for t in taus]); proj = mins >= max(nowm, 570)
img = np.asarray(Image.open(PNG).convert("RGB")).astype(float)
r, g, b = img[..., 0], img[..., 1], img[..., 2]
if CAL["pal"] == "gr":
    cyan = (g > 150) & (b > 150) & (r < 140)
    redl = (r > 150) & (b > 100) & (g < 90)                      # magenta solid line
    v = np.where(g > r, g - np.maximum(r, b), -(r - np.maximum(g, b)))
    excl = cyan | redl
else:
    gold = (r > 150) & (g > 100) & (b < 80)
    blue = (b > 150) & (r < 90)
    cyan = (b > 120) & (r < 90) & (g < 120) & (b - g > 60) & (g < 0.62 * b)   # darker blue solid lines (his lines), vs the lighter fill
    redl = (r > 170) & (g < 110) & (b < 110) & (r - g > 90)       # red solid line
    v = np.where(b > r, (b - r) * 0.8, -(r - b) * 0.8)
    excl = redl
v = median_filter(np.where(excl, 0, v), size=7)
X = lambda m: CAL["x"](m / 60)
def Y(p, key): y0, k = CAL[key]; return y0 + (7380 - p) * k
PANELS = {"Gamma 0DTE": "g", "Charm Total": "c"}
def dan(pn):
    key = PANELS[pn]; lo, hi = CAL[key + "box"]; xl, xr = CAL["xb"]
    DF = np.full((len(prices), len(mins)), np.nan)
    for i, p in enumerate(prices):
        for j, m in enumerate(mins):
            yy, xx = int(Y(p, key)), int(X(m))
            if lo + 3 <= yy <= hi - 3 and xl + 3 <= xx <= xr - 3: DF[i, j] = v[yy, xx]
    DF = np.clip(DF / (np.nanpercentile(np.abs(DF), 98) or 1), -1, 1)
    lines = {"MAX": [[] for _ in mins], "MIN": [[] for _ in mins]}
    for nm, mk in (("MAX", redl), ("MIN", cyan)):
        for j, m in enumerate(mins):
            if m < nowm: continue
            xx = int(X(m))
            if not (xl + 3 <= xx <= xr - 3): continue
            ys = np.nonzero(mk[lo:hi, max(0, xx - 1):xx + 2].any(1))[0] + lo
            ps = 7380 - (ys - CAL[key][0]) / CAL[key][1]
            ps = ps[[min(abs(x - q) for q in LEVELS) > 2.0 for x in ps]] if len(ps) else ps   # drop his dashed level lines / spot line
            cl = []
            for x in np.sort(ps):
                if cl and x - cl[-1][-1] < 4: cl[-1].append(x)
                else: cl.append([x])
            lines[nm][j] = [float(np.median(q)) for q in cl if len(q) <= 12]
    return DF, lines
def crossings(col, pg, clear=0.0):
    s = np.sign(col); out = []
    for i in range(len(col) - 1):
        if np.isfinite(s[i]) and np.isfinite(s[i + 1]) and s[i] != s[i + 1] and s[i] != 0 and s[i + 1] != 0:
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
    print(pn, "valid", int(np.isfinite(DF).sum()), "pos share", round(float(np.nanmean(DF > .15)), 2), "neg share", round(float(np.nanmean(DF < -.15)), 2))
    print("  his lines:", {k: {f"{int(m)//60}:{int(m)%60:02d}": [round(x, 1) for x in xs] for m, xs in zip(mins, a) if xs and int(m) % 30 < 5} for k, a in L.items()})
    for tt in (600, 720, 810, 930):
        j = int(np.argmin(np.abs(mins - tt))); print(f"  his zero crossings @{tt//60}:{tt%60:02d}:", [round(x) for x in crossings(DF[:, j], prices, .15)])
np.save(OUT.replace(".pkl", "_dan.npy"), np.stack([DANS[p][0] for p in PANELS]))
import os
if os.environ.get("DANONLY"): sys.exit()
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
            for vw in ((0.05, 0.10, 0.25, 1.0) if ("Vol" in wt or "+" in wt) else (1.0,)):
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
                        mm = np.isfinite(DF) & proj[None, :]; mc = mm & (np.abs(np.nan_to_num(DF)) > .15)
                        rho = spearmanr(Vs[mm], DF[mm]).correlation if mm.sum() > 20 else np.nan
                        sg = float((np.sign(Z[mc]) == np.sign(DF[mc])).mean()) if mc.sum() else np.nan
                        zd = []
                        for j in np.nonzero(proj)[0]:
                            dz = crossings(DF[:, j], prices, .15); oz = crossings(Z[:, j], pg)
                            for x in dz: zd.append(min([abs(x - y) for y in oz], default=70.0))
                        ln = {}
                        for nm, sgn in (("MAX", 1), ("MIN", -1)):
                            pts = extrema(Z, sgn); dd = []; cov = 0; tot = 0
                            for j in range(len(mins)):
                                for lv in L[nm][j]:
                                    tot += 1; near = [pg[i] for i in pts[j] if abs(pg[i] - lv) <= 40]
                                    if near: cov += 1; dd.append(min(abs(x - lv) for x in near))
                            ln[nm] = (cov / tot if tot else np.nan, np.median(dd) if dd else np.nan, tot)
                        j0 = int(np.argmin(np.abs(mins - max(nowm, 571))))
                        res.append(dict(shot=SHOT, panel=pn, sign=sname, exps=exset, weighting=wt, vol_w=vw, field=fm.split()[0], rho_proj=rho,
                                        sign_proj=sg, zero_err=np.median(zd) if zd else np.nan, n_zero=len(zd),
                                        max_cov=ln["MAX"][0], max_err=ln["MAX"][1], n_max=ln["MAX"][2], min_cov=ln["MIN"][0], min_err=ln["MIN"][1],
                                        n_min=ln["MIN"][2], at_spot=float(np.interp(spot, pg, Z[:, j0])), our_zero_now=[round(x) for x in crossings(Z[:, j0], pg)]))
    print(sname, len(res), flush=True)
R = pd.DataFrame(res); R.to_pickle(OUT); print("rows", len(R))
