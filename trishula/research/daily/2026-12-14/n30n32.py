"""N30 (afternoon money -> 15:00..15:50), N31 (morning price/money divergence -> 11:00..13:00), N32 (ES first-hour delta$ ->
10:30..15:50). Rules exactly as prereg.txt (7 Dec 17:00 ET, written before this script)."""
import sys; sys.path.insert(0, sys.argv[1]); from common import *
from core.orderflow import implied_delta
ET = 'America/New_York'


def frame(d):
    r = pd.DataFrame(d['rows'], columns=['m', 'g', 'sb', 'sr', 'ab', 'ar'])
    r = r[r.g == 0].groupby('m')[['sb', 'sr']].sum()
    s = pd.DataFrame(d['spx'], columns=['m', 'o', 'h', 'l', 'c']).drop_duplicates('m', keep='last').set_index('m')
    s.index = pd.to_datetime(s.index, unit='ms', utc=True).tz_convert(ET).tz_localize(None)
    r.index = pd.to_datetime(r.index, unit='ms', utc=True).tz_convert(ET).tz_localize(None)
    day = d['day']
    rth = pd.date_range(pd.Timestamp(day + ' 09:30'), min(s.index.max(), pd.Timestamp(day + ' 15:59')), freq='1min')
    return s.reindex(rth).ffill(), r.reindex(rth).fillna(0.0)


def at(c, day, hm):
    x = c[c.index <= pd.Timestamp(day + ' ' + hm)].dropna()
    return x.iloc[-1], x.index[-1].strftime('%H:%M')


def rep(name, R, col, thr):
    R = pd.DataFrame(R)
    if not len(R): print(name, 'no days'); return R
    hit = (R[col] > 0).mean(); mn = R[col].mean()
    print(R.round(1).to_string(index=False))
    print(f"{name}: n {len(R)} hit {hit:.0%} mean {mn:+.2f} -> {'PASS' if hit >= .65 and mn > thr else 'FAIL'}")
    return R


ds = days(); lean = {d['day']: d for d in ds}
R30, R31, A31, skip = [], [], [], []
for d in ds:
    day = d['day']; s, r = frame(d); c = s.c; net = r.sb - r.sr
    T = lambda hm: pd.Timestamp(day + ' ' + hm)
    # N30
    e15, t15 = at(c, day, '15:00'); e1550, t1550 = at(c, day, '15:50')
    if t1550 == '15:50' and t15 == '15:00':
        n = net[(net.index >= T('13:00')) & (net.index < T('15:00'))].sum(); mv = e1550 - e15
        R30.append(dict(day=day, net=n, move=mv, pts=np.sign(n) * mv))
    else: skip.append((day, t1550))
    # N31
    o = s.o.dropna().iloc[0]; e11, t11 = at(c, day, '11:00'); e13, t13 = at(c, day, '13:00')
    if t11 == '11:00' and t13 == '13:00':
        P = e11 - o; M = net[net.index < T('11:00')].sum(); mv = e13 - e11
        row = dict(day=day, P=P, M=M, move=mv)
        if np.sign(P) != np.sign(M) and abs(P) >= 10: R31.append({**row, 'pts': np.sign(M) * mv})
        elif np.sign(P) == np.sign(M): A31.append({**row, 'pts': np.sign(P) * mv})
print('N30 skipped (file ends early):', skip)
X = rep('N30 afternoon money -> 15:00-15:50', R30, 'pts', 3)
print(f"  control always-long {X.move.mean():+.2f} · fade {-X.pts.mean():+.2f} · hit of fade {(X.pts < 0).mean():.0%}")
print()
X = rep('N31 divergence, money side 11-13', R31, 'pts', 3)
if len(X) < 5: print('  TOO FEW divergence days (<5)')
A = pd.DataFrame(A31); print(f"  control agree days follow price: n {len(A)} hit {(A.pts > 0).mean():.0%} mean {A.pts.mean():+.2f}")
print()
# N32
R32 = []
for day, z in ZIPS.items():
    Z = f"{S}/data/{z}/"
    if not os.path.exists(Z + 'x_es_prints.parquet') or day not in lean: continue
    x = pd.read_parquet(Z + 'x_es_prints.parquet')
    x = x[x.valid.astype(bool) & ~x.eth.astype(bool) & ~x.spread_leg.astype(bool) & (x.aggr != 0)].copy()
    x['t'] = pd.to_datetime(x.ts_ms, unit='ms', utc=True).dt.tz_convert(ET).dt.tz_localize(None)
    x = x[(x.t >= pd.Timestamp(day + ' 09:30')) & (x.t < pd.Timestamp(day + ' 10:30'))]
    s, r = frame(lean[day]); c = s.c
    if len(x) < 5000: print('N32 skip', day, len(x)); continue
    end = pd.Timestamp(day + ' 16:00').tz_localize(ET).value // 10**6
    Tt = np.maximum(end - x.ts_ms.values, 60000) / (365.25 * 86400e3)
    dl = implied_delta(x.px.values.astype(float), x.und.values.astype(float), x.strike.values.astype(float), Tt, x.cp.values.astype(float))
    nd = (np.sign(x.aggr) * np.sign(x.cp) * np.nan_to_num(dl) * x['size'] * 50 * x.und).sum()
    e1030, t1 = at(c, day, '10:30'); e1550, t2 = at(c, day, '15:50'); mv = e1550 - e1030
    n0 = (r.sb - r.sr)[r.index < pd.Timestamp(day + ' 10:30')].sum()
    R32.append(dict(day=day, n=len(x), nd_musd=nd / 1e6, move=mv, pts=np.sign(nd) * mv, pts0=np.sign(n0) * mv, end=t2))
X = rep('N32 ES first-hour delta$ -> 10:30-15:50', R32, 'pts', 5)
print(f"  control SPX 0DTE money same hour: hit {(X.pts0 > 0).mean():.0%} mean {X.pts0.mean():+.2f} · sign agreement {(np.sign(X.pts) == np.sign(X.pts0)).mean():.0%}")
