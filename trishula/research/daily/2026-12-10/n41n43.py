"""N41-N43 exactly as prereg.txt (10 Dec, written before this script)."""
import sys, os, json, glob
sys.path.insert(0, os.path.dirname(__file__))
from common import *
from money_frame import frame
T = lambda day, hm: pd.Timestamp(day + ' ' + hm)
def at(c, day, hm):
    x = c[c.index <= T(day, hm)].dropna(); return x.iloc[-1], x.index[-1].strftime('%H:%M')
D = days(); print('lean days', len(D), D[0]['day'], '..', D[-1]['day'])
F = {d['day']: frame(d) for d in D}
keys = sorted(F)
# N41
rows = []; R1s = {}; RRs = {}
for day in keys:
    s, r = F[day]
    fh = s[s.index < T(day, '10:30')]; R1 = fh.h.max() - fh.l.min()
    full = s.index.max() >= T(day, '15:59')
    rest = s[s.index >= T(day, '10:30')]; RR = rest.h.max() - rest.l.min() if full else None
    prior = [k for k in keys if k < day]
    p1 = [R1s[k] for k in prior]; pR = [RRs[k] for k in prior if RRs.get(k) is not None]
    if len(p1) >= 5 and len(pR) >= 5 and full:
        m1, mR = np.median(p1), np.median(pR)
        rows.append(dict(day=day, R1=R1, med1=m1, quiet=R1 < .75 * m1, RR=RR, medR=mR, wide=RR >= mR))
    R1s[day] = R1; RRs[day] = RR
X = pd.DataFrame(rows); print('\nN41 quiet first hour -> wide rest of day'); print(X.round(1).to_string(index=False))
q = X[X.quiet]; nq = X[~X.quiet]
print(f"  quiet {len(q)} days, wide {q.wide.mean():.0%} · non-quiet {len(nq)} days, wide {nq.wide.mean():.0%}")
ok = len(q) >= 5 and q.wide.mean() >= .65 and (q.wide.mean() - nq.wide.mean()) >= .15
print('  N41 verdict:', 'PASS' if ok else ('TOO FEW' if len(q) < 5 else 'FAIL'))
# N42
rows = []
import pandas.tseries.offsets as off
from pandas.tseries.holiday import USFederalHolidayCalendar
for a, b in zip(keys[:-1], keys[1:]):
    nxt = (pd.Timestamp(a) + off.BDay(1)).strftime('%Y-%m-%d')
    hol = {'2026-11-26', '2026-11-27'}   # Thanksgiving closed / half day (27 Nov has no lean file)
    # consecutive trading session check: b must be the next business day, allowing a skip only over closed 26 Nov
    bd = pd.Timestamp(a) + off.BDay(1)
    while bd.strftime('%Y-%m-%d') == '2026-11-26': bd += off.BDay(1)
    if bd.strftime('%Y-%m-%d') != b: continue
    s, r = F[a]
    if s.index.max() < T(a, '15:59'): continue
    M = r.sb[r.index >= T(a, '15:30')].sum() - r.sr[r.index >= T(a, '15:30')].sum()
    ob = F[b][0].o.dropna()
    if ob.index[0] != T(b, '09:30'):            # next file starts late -> no real open (data validity, stated in the log)
        print('  skip', a, '->', b, 'next file starts', ob.index[0].strftime('%H:%M')); continue
    cl = s.c.dropna().iloc[-1]; op = ob.iloc[0]; g = op - cl
    rows.append(dict(day=a, nxt=b, M=M, gap=g, pts=np.sign(M) * g))
X = pd.DataFrame(rows); print('\nN42 closing 30-min money -> next open'); print(X.round(1).to_string(index=False))
print(f"  pairs {len(X)} · hit {(X.pts > 0).mean():.0%} · mean {X.pts.mean():+.2f} · control always-long {X.gap.mean():+.2f} · fade mean {-X.pts.mean():+.2f}")
ok = len(X) >= 12 and (X.pts > 0).mean() >= .6 and X.pts.mean() > 3
print('  N42 verdict:', 'PASS' if ok else ('TOO FEW' if len(X) < 12 else 'FAIL'))
# N43
rows = []; ctl = []
for day in keys:
    s, r = F[day]
    if s.index.max() < T(day, '15:50'): continue
    mo = s[s.index < T(day, '12:00')]; hi, lo = mo.h.max(), mo.l.min()
    c = s.c; e14, t14 = at(c, day, '14:00'); e1550, _ = at(c, day, '15:50'); mv = e1550 - e14
    ctl.append(mv)
    side = 1 if e14 > hi else (-1 if e14 < lo else 0)
    if side: rows.append(dict(day=day, side=side, e14=e14, hi=hi, lo=lo, move=mv, pts=side * mv))
X = pd.DataFrame(rows); print('\nN43 14:00 outside the morning range -> follow to 15:50'); print(X.round(1).to_string(index=False))
print(f"  trades {len(X)} · hit {(X.pts > 0).mean():.0%} · mean {X.pts.mean():+.2f} · control always-long 14:00->15:50 {np.mean(ctl):+.2f} over {len(ctl)} days")
ok = len(X) >= 8 and (X.pts > 0).mean() >= .6 and X.pts.mean() > 3
print('  N43 verdict:', 'PASS' if ok else ('TOO FEW' if len(X) < 8 else 'FAIL'))
