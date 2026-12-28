"""N50 / N51 / N52 exactly as prereg.txt (15 Dec 16:53 ET, written before this script). 15 Dec = 'seen', out of verdicts."""
import sys, re; sys.path.insert(0, sys.argv[1]); from common import *
from money_frame import frame
SEEN = '2026-12-15'; ET = 'America/New_York'; THIN_AM = {'2026-12-04', '2026-12-07', '2026-12-11'}
src = open(sys.argv[1] + '/money.py').read()
PC = eval(re.search(r"PC = (\{.*?\})", src, re.S).group(1))


def verdict(name, X, ok):
    X = pd.DataFrame(X)
    if not len(X): print(name, 'no trades\n'); return
    seen = X[X.day == SEEN]; X = X[X.day != SEEN]
    print(X.round(2).to_string(index=False))
    v = ok(X) if len(X) else 'no trades'
    print(f"{name}: {v}")
    if len(seen): print(f"  seen {SEEN}:", seen.round(2).to_dict('records'))
    print()


R50, C50, R51, C51 = [], [], [], []
for d in days():
    day = d['day']; s, r = frame(d); c = s.c.dropna(); T = lambda hm: pd.Timestamp(day + ' ' + hm)
    if len(c) and c.index[-1] >= T('15:55') and T('15:00') in c.index:
        pre = s[s.index < T('15:00')]; lo, hi = pre.l.min(), pre.h.max(); x = (c[T('15:00')] - lo) / (hi - lo)
        mv = c[T('15:55')] - c[T('15:00')]; C50.append(dict(day=day, long=mv))
        if x <= .15: R50.append(dict(day=day, x=x, move=mv, pts=-mv))
        elif x >= .85: R50.append(dict(day=day, x=x, move=mv, pts=mv))
    if day in PC and T('09:31') in c.index and T('10:30') in c.index:
        gap = s.o.dropna().iloc[0] - PC[day]; mv = c[T('10:30')] - c[T('09:31')]
        C51.append(dict(day=day, gap=gap, absmove=abs(mv)))
        if abs(gap) >= 10: R51.append(dict(day=day, gap=gap, move=mv, pts=-np.sign(gap) * mv))


def ok50(X):
    hit = (X.pts > 0).mean(); mn = X.pts.mean(); mirror = -mn
    v = 'TOO FEW' if len(X) < 8 else ('PASS' if hit >= .6 and mn > 3 and mn - mirror > 3 else 'FAIL')
    return f"n {len(X)} hit {hit:.0%} mean {mn:+.2f} (mirror/reversal rule {mirror:+.2f}) -> {v}"


def ok51(X):
    hit = (X.pts > 0).mean(); mn = X.pts.mean()
    v = 'TOO FEW' if len(X) < 10 else ('PASS' if hit >= .6 and mn > 3 else 'FAIL')
    return f"n {len(X)} hit {hit:.0%} mean {mn:+.2f} (with-gap mirror {-mn:+.2f}) -> {v}"


verdict('N50 late-day continuation 15:00->15:55', R50, ok50)
C = pd.DataFrame(C50); C = C[C.day != SEEN]; print(f"  control always long 15:00->15:55: n {len(C)} mean {C.long.mean():+.2f}\n")
verdict('N51 gap fade 09:31->10:30 (|gap|>=10)', R51, ok51)
C = pd.DataFrame(C51); C = C[C.day != SEEN]; print(f"  control all days |09:31->10:30 move| mean {C.absmove.mean():.2f} (n {len(C)})\n")

R52, R52c = [], []
for day, z in ZIPS.items():
    if day in THIN_AM: continue
    Z = f"{S}/data/{z}/"
    s = pd.read_parquet(Z + 'spx1m.parquet'); s['t'] = pd.to_datetime(s.ts_ms, unit='ms', utc=True).dt.tz_convert(ET).dt.tz_localize(None)
    s = s[s.t.dt.date == pd.Timestamp(day).date()].drop_duplicates('t', keep='last').set_index('t').sort_index()
    c = s.close
    if not len(c) or c.index[0] > pd.Timestamp(day + ' 09:31') or c.index[-1] < pd.Timestamp(day + ' 14:31'): print(day, 'SPX bars short'); continue
    P = pd.read_parquet(Z + 'prints.parquet', columns=['ts_ms', 'exp', 'cp', 'aggr', 'spread_leg', 'px', 'size'])
    P = P[(P.exp.astype(str) == day) & (~P.spread_leg) & (P.aggr > 0)]
    P['t'] = pd.to_datetime(P.ts_ms // 60000 * 60000, unit='ms', utc=True).dt.tz_convert(ET).dt.tz_localize(None)
    P = P[(P.t >= pd.Timestamp(day + ' 09:35')) & (P.t <= pd.Timestamp(day + ' 13:59'))]
    if P.t.min() > pd.Timestamp(day + ' 09:45') or P.t.max() < pd.Timestamp(day + ' 13:50'): print(day, 'prints do not cover the window'); continue
    P['prem'] = P.px * P['size'] * 100
    fw = (c.shift(-30) - c); base = fw[(fw.index >= pd.Timestamp(day + ' 09:36')) & (fw.index <= pd.Timestamp(day + ' 14:00'))].mean()
    for cp, d_, out in ((-1, 1, R52), (1, -1, R52c)):
        g = P[P.cp == cp].groupby('t').prem.sum()
        if not len(g): continue
        m = g.idxmax(); e = m + pd.Timedelta('1min'); x = m + pd.Timedelta('31min')
        if e not in c.index or x not in c.index: continue
        pts = d_ * (c[x] - c[e]); out.append(dict(day=day, m=m.strftime('%H:%M'), prem_k=g.max() / 1e3, pts=pts, base=d_ * base, edge=pts - d_ * base))


def ok52(X):
    v = 'TOO FEW' if len(X) < 8 else ('PASS' if X.edge.mean() > 3 and (X.edge > 0).mean() >= .6 else 'FAIL')
    return f"n {len(X)} pts {X.pts.mean():+.2f} hit {(X.pts > 0).mean():.0%} edge {X.edge.mean():+.2f} days edge>0 {(X.edge > 0).mean():.0%} -> {v}"


verdict('N52 largest 0DTE put-buy minute -> long 30 min', R52, ok52)
verdict('N52 mirror (largest call-buy minute -> short; not part of the verdict)', R52c, ok52)
