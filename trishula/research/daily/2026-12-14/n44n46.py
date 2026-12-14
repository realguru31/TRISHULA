"""N44 / N45 / N46 exactly as prereg.txt (11 Dec 17:03 ET, written before this script). 11 Dec = seen, kept out of verdicts."""
import sys, datetime as dt; sys.path.insert(0, sys.argv[1]); from common import *
from money_frame import frame
from core import terrain as T
SEEN = '2026-12-11'
def at(c, day, hm):
    x = c[c.index <= pd.Timestamp(day + ' ' + hm)].dropna(); return (x.iloc[-1], x.index[-1].strftime('%H:%M')) if len(x) else (np.nan, '')
def verdict(name, X, ctrl, nmin=8, hitmin=.60, thr=2.0):
    seen = X[X.day == SEEN]; X = X[X.day != SEEN]
    print(X.round(2).to_string(index=False))
    if len(X):
        hit = (X.pts > 0).mean(); mn = X.pts.mean(); c = ctrl[ctrl.day != SEEN].long.mean()
        v = 'TOO FEW' if len(X) < nmin else ('PASS' if hit >= hitmin and mn > thr and mn > c else 'FAIL')
        print(f"{name}: n {len(X)} hit {hit:.0%} mean {mn:+.2f} | control always-long {c:+.2f} (n {len(ctrl[ctrl.day != SEEN])}) -> {v}")
    print('  seen 11 Dec:', seen.round(2).to_dict('records'), '\n')
R44, C44, rng = [], [], {}
for d in days():
    day = d['day']; s, _ = frame(d); c = s.c; last = c.dropna().index[-1].strftime('%H:%M')
    if last >= '15:55': rng[day] = s.h.max() - s.l.min()
    e14, t14 = at(c, day, '14:00'); e1550, t1550 = at(c, day, '15:50')
    if t14 != '14:00' or t1550 != '15:50': continue
    pre = s[s.index < pd.Timestamp(day + ' 14:00')]; tw = pre.c.mean(); R = pre.h.max() - pre.l.min(); z = (e14 - tw) / R
    mv = e1550 - e14; C44.append(dict(day=day, long=mv))
    if z >= .25: R44.append(dict(day=day, z=z, move=mv, pts=-mv))
    elif z <= -.25: R44.append(dict(day=day, z=z, move=mv, pts=mv))
verdict('N44 afternoon TWAP stretch fade', pd.DataFrame(R44), pd.DataFrame(C44))
ds = sorted(rng); R45 = []
for i, day in enumerate(ds):
    prev = ds[:i]
    if len(prev) < 5: continue
    M = np.median([rng[x] for x in prev]); p = rng[prev[-1]]
    R45.append(dict(day=day, prev=prev[-1], prev_rng=p, M=M, rng=rng[day], pred='wide' if p > M else 'narrow',
                    right=int((p > M) == (rng[day] > M))))
X = pd.DataFrame(R45); seen = X[X.day == SEEN]; X = X[X.day != SEEN]; print(X.round(1).to_string(index=False))
print(f"N45 range clustering: n {len(X)} hit {X.right.mean():.0%} (base rate wide {(X.rng > X.M).mean():.0%}) -> "
      f"{'TOO FEW' if len(X) < 12 else ('PASS' if X.right.mean() >= .65 else 'FAIL')}")
print('  (consecutive-session gaps: 10 Dec not recorded, so 9 Dec -> 11 Dec counts as d-1)  seen:', seen.round(1).to_dict('records'), '\n')
ET = 'America/New_York'; R46, C46 = [], []
for day, z in ZIPS.items():
    Z = f"{S}/data/{z}/"; dd = dt.date.fromisoformat(day); now = dt.datetime(dd.year, dd.month, dd.day, 14)
    ms = int(pd.Timestamp(now).tz_localize(ET).value // 10**6)
    c = pd.read_parquet(Z + 'chain_snapshots.parquet'); c['exp'] = c.exp.astype(str)
    cs = c[(c.ts_ms <= ms) & (c.ts_ms >= ms - 600000)]
    if cs.empty: print(day, 'no chain at 14:00'); continue
    ch = cs[cs.ts_ms == cs.ts_ms.max()].copy(); ch['type'] = np.where(ch.cp > 0, 'call', 'put'); ch['volume'] = ch['day_volume']
    spot = float(ch.spot.dropna().iloc[-1]); exps = sorted(e for e in ch.exp.unique() if e >= day)[:1]
    import os
    if os.path.exists(Z + 'book.parquet'):
        bk = pd.read_parquet(Z + 'book.parquet'); bk['exp'] = bk.exp.astype(str)
        b2 = bk[~bk.exp.isin(exps)].assign(dsign=lambda q: np.where(q.cp > 0, 1.0, -1.0) * .35, day_volume=0.0)
        b2 = b2.assign(type=np.where(b2.cp > 0, 'call', 'put'), volume=0.0)
        ch = pd.concat([ch, b2[[k for k in b2.columns if k in ch.columns]]], ignore_index=True); exps = exps + sorted(b2.exp.unique())
    pg, Zc, taus = T.terrain_grid(ch, spot, exps, now, dd, greek='Charm', field_mode=T.FIELD_MODES[0], weighting='Vol else OI (legacy)',
                                  signed=False, units='minis', vol_w=.25)
    jnow = int(np.argmin([abs((t - now).total_seconds()) for t in taus]))
    col = Zc[:, jnow]; zx = np.where(np.diff(np.sign(col)) != 0)[0]
    s = pd.read_parquet(Z + 'spx1m.parquet'); s['t'] = pd.to_datetime(s.ts_ms, unit='ms', utc=True).dt.tz_convert(ET).dt.tz_localize(None)
    s = s[s.t.dt.date == dd].drop_duplicates('ts_ms', keep='last').set_index('t').sort_index()
    e14, t14 = at(s.close, day, '14:00'); e1550, t1550 = at(s.close, day, '15:50')
    if t1550 != '15:50' or t14 != '14:00': print(day, 'bars end', s.index.max()); continue
    mv = e1550 - e14; C46.append(dict(day=day, long=mv))
    if not len(zx): print(day, 'no charm flip'); continue
    flip = float(pg[zx][np.argmin(np.abs(pg[zx] - spot))])
    if abs(flip - spot) >= 3: R46.append(dict(day=day, spot=spot, flip=flip, move=mv, pts=np.sign(flip - spot) * mv))
    else: print(day, 'flip within 3 pts', round(flip - spot, 1))
verdict('N46 charm-flip magnet 14:00->15:50', pd.DataFrame(R46), pd.DataFrame(C46))
