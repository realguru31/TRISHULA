"""N71 / N72 / N73 exactly as prereg.txt (24 Dec, committed before this script). usage: python3 n71n73.py <this dir>"""
import sys; sys.path.insert(0, sys.argv[1]); from common import *
ET = 'America/New_York'
CLOSE = {'2026-12-24': 210}
THINP = {'2026-12-04', '2026-12-07', '2026-12-22'}

def spx(day, z):
    s = pd.read_parquet(f"{S}/data/{z}/spx1m.parquet"); s['m'] = (s.ts_ms // 60000) * 60000
    s = s.drop_duplicates('m', keep='last'); t = pd.to_datetime(s.m, unit='ms', utc=True).dt.tz_convert(ET)
    k = (t.dt.strftime('%Y-%m-%d') == day).values; s = s[k]; t = t[k]
    s = s.assign(mm=(t.dt.hour * 60 + t.dt.minute).values - 570)
    return s[(s.mm >= 0) & (s.mm <= CLOSE.get(day, 389))].set_index('mm')

def at(c, m):
    q = c[c.index <= m]
    return float(q.iloc[-1]) if len(q) and m - q.index[-1] <= 2 else np.nan

r71, r72, r73 = [], [], []
for day, z in ZIPS.items():
    sp = spx(day, z); c = sp.close
    # N73
    h = sp.loc[0:59]
    if len(h) > 50 and c.index.max() >= 150:
        R = h.high.max() - h.low.min(); x = (at(c, 60) - h.low.min()) / R if R > 0 else np.nan
        mv = at(c, 150) - at(c, 60); side = 1 if x >= 0.8 else (-1 if x <= 0.2 else 0)
        r73.append(dict(day=day, x=round(x, 2), side=side, mv=mv, pts=side * mv if side else np.nan))
    # N71
    try:
        C = pd.read_parquet(f"{S}/data/{z}/chain_snapshots.parquet", columns=['ts_ms', 'exp', 'strike', 'cp', 'iv', 'spot'])
        C = C[(C.exp.astype(str) == day) & C.iv.notna()]
        t = pd.to_datetime(C.ts_ms, unit='ms', utc=True).dt.tz_convert(ET); C['mm'] = (t.dt.hour * 60 + t.dt.minute + t.dt.second / 60).values - 570
        def atm_iv(m):
            q = C[(C.mm <= m) & (C.mm >= m - 5)]
            if not len(q): return np.nan
            g = q[q.ts_ms == q.ts_ms.max()]; sp_ = g.spot.dropna()
            if not len(sp_): return np.nan
            k = g.strike.iloc[(g.strike - sp_.iloc[-1]).abs().argmin()]; v = g[g.strike == k].iv
            return float(v.mean()) if len(v) == 2 else np.nan
        i1, i2 = atm_iv(15), atm_iv(60)
        if np.isfinite(i1) and np.isfinite(i2) and c.index.max() >= 150:
            dI, dS = i2 - i1, at(c, 60) - at(c, 15); mv = at(c, 150) - at(c, 60)
            fire = abs(dS) >= 5 and np.sign(dI) == np.sign(dS)
            r71.append(dict(day=day, dIV=round(dI, 4), dSPX=round(dS, 1), fire=fire, mv=mv, pts=-np.sign(dS) * mv if fire else np.nan,
                            normal_follow=np.sign(dS) * mv if (abs(dS) >= 5 and not fire) else np.nan))
    except Exception as e:
        print(day, 'N71 skip', e)
    # N72
    P = pd.read_parquet(f"{S}/data/{z}/prints.parquet", columns=['ts_ms', 'exp', 'strike', 'cp', 'px', 'size', 'aggr', 'ev_type', 'eth', 'valid', 'spread_leg'])
    k = (P.exp.astype(str) == day) & (P.ev_type.astype(str) != '2') & (~P.eth.astype(bool)) & P.valid.astype(bool) & (~P.spread_leg.astype(bool))
    P = P[k]; prem = P.px * P['size'] * 100
    t0 = pd.Timestamp(f"{day} 09:30").tz_localize(ET).value // 10**6
    m = (P.ts_ms - t0) / 60000.0
    q = (prem >= 10000) & (P.aggr.astype(float) != 0) & (m >= 0) & (m < 90)
    if q.sum() >= 50 and c.index.max() >= 210:
        vwas = float((P.strike[q] * prem[q]).sum() / prem[q].sum()); gap = at(c, 90) - vwas; mv = at(c, 210) - at(c, 90)
        side = -np.sign(gap) if abs(gap) >= 5 else 0
        r72.append(dict(day=day, n=int(q.sum()), vwas=round(vwas, 1), gap=round(gap, 1), side=side, mv=mv, pts=side * mv if side else np.nan, thin=day in THINP))

def rep(nm, R, extra=''):
    R = pd.DataFrame(R); print(f"\n{nm}"); print(R.round(2).to_string(index=False))
    t = R[R.pts.notna()]
    if 'thin' in t: t = t[~t.thin]
    al = t.mv.mean()
    print(f"  {nm.split()[0]} trades n {len(t)} hit {(t.pts > 0).mean():.0%} mean {t.pts.mean():+.2f} sum {t.pts.sum():+.1f} · always-long same windows {al:+.2f}" if len(t) else '  no trades')
    return R
rep('N71 spot/vol co-move fade 10:30->12:00', r71)
R71 = pd.DataFrame(r71); nf = R71.normal_follow.dropna(); print(f"  (not a rule) normal co-move days follow: n {len(nf)} hit {(nf > 0).mean():.0%} mean {nf.mean():+.2f}")
rep('N72 flow magnet 11:00->13:00', r72)
R72 = pd.DataFrame(r72); th = R72[R72.thin & R72.pts.notna()]; print(f"  thin days (not counted): {th[['day','pts']].to_dict('records')}")
rep('N73 first-hour close location 10:30->12:00', r73)
