"""N26 (1DTE first-hour money -> 10:30..15:50), N27 (gap confirmed at 10:30 -> 15:50), N28 (extreme money minutes, follow 15).
Rules exactly as prereg.txt (4 Dec 16:53 ET, written before this script)."""
import sys; sys.path.insert(0, sys.argv[1]); from common import *
ET = 'America/New_York'
PC = {'2026-11-05':7688.62,'2026-11-09':7376.86,'2026-11-10':7549.94,'2026-11-11':7520.93,'2026-11-12':7619.38,
      '2026-11-16':7561.67,'2026-11-17':7416.59,'2026-11-18':7340.53,'2026-11-20':7175.83,'2026-11-23':6910.39,
      '2026-11-24':7237.17,'2026-11-25':7201.09,'2026-11-30':7297.49,'2026-12-01':7344.73,'2026-12-02':7405.35,'2026-12-03':7401.26,'2026-12-04':7405.98,'2026-12-07':7297.07,'2026-12-08':7222.54,'2026-12-09':7257.08,'2026-12-11':7046.57,'2026-12-14':7066.17,'2026-12-15':6984.58,'2026-12-16':6893.46,'2026-12-17':6974.08,'2026-12-21':7301.33,'2026-12-22':7349.16,'2026-12-24':7378.14,'2026-12-28':7430.93,'2026-12-31':7331.44}


def frame(d, g):
    r = pd.DataFrame(d['rows'], columns=['m', 'g', 'sb', 'sr', 'ab', 'ar'])
    r = r[r.g == g].groupby('m')[['sb', 'sr']].sum()
    s = pd.DataFrame(d['spx'], columns=['m', 'o', 'h', 'l', 'c']).drop_duplicates('m', keep='last').set_index('m')
    s.index = pd.to_datetime(s.index, unit='ms', utc=True).tz_convert(ET).tz_localize(None)
    r.index = pd.to_datetime(r.index, unit='ms', utc=True).tz_convert(ET).tz_localize(None)
    day = d['day']
    rth = pd.date_range(pd.Timestamp(day + ' 09:30'), min(s.index.max(), pd.Timestamp(day + ' 15:59')), freq='1min')
    return s.reindex(rth).ffill(), r.reindex(rth).fillna(0.0), r


def at(c, day, hm):
    x = c[c.index <= pd.Timestamp(day + ' ' + hm)]
    return x.iloc[-1], x.index[-1].strftime('%H:%M')


ds = days()
R26, R27, R28 = [], [], {99: [], 95: []}
hist = []   # |net| of previous days (09:30-15:44)
for d in ds:
    day = d['day']
    s0, r0, raw0 = frame(d, 0); s1, r1, raw1 = frame(d, 1); c = s0.c
    e1030, t1 = at(c, day, '10:30'); e1550, t2 = at(c, day, '15:50')
    hour = (r0.index < pd.Timestamp(day + ' 10:30'))
    # ---- N26
    raw1h = raw1[(raw1.index >= pd.Timestamp(day + ' 09:30')) & (raw1.index < pd.Timestamp(day + ' 10:30'))]
    if len(raw1h) and t1 == '10:30':
        n1 = (raw1h.sb - raw1h.sr).sum(); n0 = (r0.sb - r0.sr)[hour].sum(); mv = e1550 - e1030
        R26.append(dict(day=day, net1=n1, net0=n0, move=mv, pts=np.sign(n1) * mv, pts0=np.sign(n0) * mv, end=t2))
    # ---- N27
    pc = PC.get(day); o = s0.o.iloc[0]
    if pc and t1 == '10:30':
        gap = o - pc
        if abs(gap) >= 0.004 * pc:
            gd = np.sign(gap); conf = (e1030 - o) * gd > 0
            dr = gd if conf else -gd; mv = e1550 - e1030
            R27.append(dict(day=day, gap=gap, c1030_vs_open=e1030 - o, confirmed=conf, dir=dr, move=mv, pts=dr * mv, end=t2))
    # ---- N28
    net = (r0.sb - r0.sr); win = (net.index <= pd.Timestamp(day + ' 15:44'))
    f15 = c.shift(-15) - c; dl = f15[win].mean()
    if len(hist) >= 3:
        H = np.concatenate(hist)
        for q in (99, 95):
            T = np.percentile(H, q); last = None
            for t in net.index[win]:
                v = net[t]
                if abs(v) <= T or np.isnan(f15[t]): continue
                if last is not None and t - last < pd.Timedelta('15min'): continue
                last = t; dr = np.sign(v)
                R28[q].append(dict(day=day, t=t.strftime('%H:%M'), net=v, T=T, dir=dr, pts=dr * f15[t], edge=dr * f15[t] - dr * dl))
    hist.append(np.abs(net[win].values))

pd.set_option('display.width', 250)
A = pd.DataFrame(R26); print('N26 1DTE first-hour money -> 10:30..15:50'); print(A.round(1).to_string(index=False))
print(f"N26: n {len(A)} hit {(A.pts > 0).mean():.0%} mean {A.pts.mean():+.2f} | control always-long {A.move.mean():+.2f} | 0DTE same rule hit {(A.pts0 > 0).mean():.0%} mean {A.pts0.mean():+.2f} | sign(1DTE)==sign(0DTE) {(np.sign(A.net1) == np.sign(A.net0)).mean():.0%}")
print('  PASS' if ((A.pts > 0).mean() >= .65 and A.pts.mean() > 5) else '  FAIL')
B = pd.DataFrame(R27); print('\nN27 gap confirmed at 10:30 -> 15:50'); print(B.round(1).to_string(index=False))
print(f"N27: n {len(B)} hit {(B.pts > 0).mean():.0%} mean {B.pts.mean():+.2f} | confirmed n {B.confirmed.sum()} mean {B[B.confirmed].pts.mean():+.2f} | unconfirmed n {(~B.confirmed).sum()} mean {B[~B.confirmed].pts.mean():+.2f}")
print('  PASS' if ((B.pts > 0).mean() >= .65 and B.pts.mean() > 5) else '  FAIL')
for q in (99, 95):
    C = pd.DataFrame(R28[q]); pdy = C.groupby('day').edge.mean()
    print(f"\nN28 q{q}: n {len(C)} on {C.day.nunique()} days · pts15 {C.pts.mean():+.2f} hit {(C.pts > 0).mean():.0%} · edge pooled {C.edge.mean():+.2f} · days edge>0 {(pdy > 0).sum()}/{len(pdy)} · fade edge {-C.edge.mean():+.2f}")
    print('  per day', pdy.round(1).to_dict())
    if q == 99:
        print('  ', 'PASS' if (C.edge.mean() > 1.5 and (pdy > 0).mean() >= .6) else 'FAIL')
        print('  today:'); print(C[C.day == C.day.max()].round(1).to_string(index=False))
