"""N56 / N57 / N58 exactly as prereg.txt (17 Dec 17:14 ET, written before this script). 17 Dec = 'seen', out of verdicts."""
import sys; sys.path.insert(0, sys.argv[1]); from common import *
from money_frame import frame
from core import unusual as UN
import n16 as N16
SEEN = '2026-12-17'; ET = 'America/New_York'


def verdict(name, T, ctrl, need_n, need_mean, need_beat, extra=''):
    V = T[T.day != SEEN]
    n = len(V); hit = (V.pts > 0).mean() if n else np.nan; mean = V.pts.mean() if n else np.nan
    cm = ctrl if np.isfinite(ctrl) else np.nan
    ok = n >= need_n and hit >= 0.60 and mean > need_mean and (mean - cm) > need_beat
    tag = 'PASS' if ok else ('TOO FEW' if n < need_n else 'FAIL')
    print(f"{name}: n {n} hit {hit:.0%} mean {mean:+.2f} · control {cm:+.2f} {extra}-> {tag}")
    s = T[T.day == SEEN]
    if len(s): print('  seen 17 Dec:', s.round(1).to_string(index=False))
    print(T.round(1).to_string(index=False)); print()


ds = [d for d in days()]
F = {}
for d in ds:
    s, r = frame(d)
    if s.index.max() < pd.Timestamp(d['day'] + ' 15:55'): continue
    F[d['day']] = (s, r)

# N56
rows, ctrl = [], []
for day, (s, r) in F.items():
    O = s.o.iloc[0]; f30 = s.loc[:pd.Timestamp(day + ' 09:59')]
    L30, H30, C10 = f30.l.min(), f30.h.max(), f30.c.iloc[-1]
    ex = s.loc[pd.Timestamp(day + ' 15:55'), 'c']
    if abs(C10 - O) >= 10: ctrl.append(dict(day=day, pts=np.sign(C10 - O) * (ex - C10)))
    side = 1 if (L30 >= O - 3 and C10 >= O + 10) else (-1 if (H30 <= O + 3 and C10 <= O - 10) else 0)
    if side: rows.append(dict(day=day, side=side, O=O, C10=C10, pts=side * (ex - C10)))
T = pd.DataFrame(rows, columns=['day', 'side', 'O', 'C10', 'pts']); Cc = pd.DataFrame(ctrl)
cm = Cc[Cc.day != SEEN].pts.mean()
print(f"N56 control (first-30-min direction, |C10-O|>=10): n {len(Cc[Cc.day != SEEN])} mean {cm:+.2f} hit {(Cc[Cc.day != SEEN].pts > 0).mean():.0%}")
verdict('N56 opening drive', T, cm, 6, 5, 3)

# N57
BF = N16.base_files('SPX'); rows = []; ctrl = []
for day, z in ZIPS.items():
    if day not in F: continue
    Z = f"{S}/data/{z}/"
    hist = [BF[k] for k in sorted(BF) if k < day][-UN.NDAYS:]
    p = dict(UN.DEF, drop_mid=True, drop_cross=True)
    cut = UN.cuts(hist, 'single-leg', p)
    f = N16.spx_frame(day, Z)
    o, bu = UN.detect(f, 'SPX', pd.Timestamp(day), 'single-leg', UN.FLAGS, p, exp=day, cut=cut)
    s, r = F[day]
    e, x = s.loc[pd.Timestamp(day + ' 11:00'), 'c'], s.loc[pd.Timestamp(day + ' 15:50'), 'c']
    ctrl.append(dict(day=day, mv=x - e))
    if not len(o) or 'new' not in o: rows.append(dict(day=day, net=0, side=0, pts=np.nan)); continue
    t = pd.to_datetime(o.ts_ms, unit='ms', utc=True).dt.tz_convert(ET).dt.tz_localize(None)
    sel = o.new.values.astype(bool) & (t >= pd.Timestamp(day + ' 09:30')).values & (t < pd.Timestamp(day + ' 11:00')).values
    nb = (o.new_bull.values[sel] > 0).sum(); net = int(nb - (sel.sum() - nb))
    side = int(np.sign(net)) if abs(net) >= 3 else 0
    rows.append(dict(day=day, net=net, side=side, pts=side * (x - e) if side else np.nan))
A = pd.DataFrame(rows); T = A[A.side != 0][['day', 'net', 'side', 'pts']]; Cc = pd.DataFrame(ctrl).set_index('day').mv
cm = (T[T.day != SEEN].side * Cc.reindex(T[T.day != SEEN].day).values).mean()
print('N57 all days net:', A[['day', 'net']].to_string(index=False))
verdict('N57 new-flag tally by 11:00', T, cm, 8, 5, 3)

# N58
rows, po = [], []
for day, (s, r) in F.items():
    a = s.loc[:pd.Timestamp(day + ' 14:00')]; C14 = a.c.iloc[-1]; lo, hi = a.l.min(), a.h.max()
    x = (C14 - lo) / (hi - lo) if hi > lo else 0.5
    M = (r.sb - r.sr).loc[:pd.Timestamp(day + ' 14:00')].sum()
    ex = s.loc[pd.Timestamp(day + ' 15:55'), 'c']
    ps = 1 if x >= 0.85 else (-1 if x <= 0.15 else 0)
    if ps: po.append(dict(day=day, side=ps, pts=ps * (ex - C14)))
    side = 1 if (x >= 0.85 and M > 0) else (-1 if (x <= 0.15 and M < 0) else 0)
    if side: rows.append(dict(day=day, side=side, x=x, M=M, pts=side * (ex - C14)))
T = pd.DataFrame(rows, columns=['day', 'side', 'x', 'M', 'pts']); P = pd.DataFrame(po)
cm = P[P.day != SEEN].pts.mean()
print(f"N58 price-only control: n {len(P[P.day != SEEN])} mean {cm:+.2f} hit {(P[P.day != SEEN].pts > 0).mean():.0%}")
verdict('N58 late trend + money', T, cm, 8, 3, 2)
