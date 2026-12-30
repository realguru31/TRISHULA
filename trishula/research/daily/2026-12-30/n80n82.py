"""N80-N82 (pre-registered in prereg.txt, committed before this script was written). usage: python3 -I n80n82.py spx60m_yahoo.csv [spx1m_yahoo_20261230.csv]"""
import sys, numpy as np, pandas as pd
b = pd.read_csv(sys.argv[1], parse_dates=['date']).dropna(subset=['open', 'close'])
t = b.date.dt.tz_convert('America/New_York'); b['day'] = t.dt.strftime('%Y-%m-%d'); b['hm'] = t.dt.strftime('%H:%M')
HM = ['09:30', '10:30', '11:30', '12:30', '13:30', '14:30', '15:30']
S = []
for day, g in b.groupby('day'):
    g = g.set_index('hm')
    if not all(h in g.index for h in HM) or len(g) != 7: continue
    S.append(dict(day=day, o=g.at['09:30', 'open'], p1030=g.at['09:30', 'close'], p1430=g.at['13:30', 'close'], p1530=g.at['14:30', 'close'],
                  c=g.at['15:30', 'close'], H=g.high.max(), L=g.low.min(), mh=g.loc[HM[:3], 'high'].max(), ml=g.loc[HM[:3], 'low'].min()))
D = pd.DataFrame(S).reset_index(drop=True)
for k in ('H', 'L', 'c'): D['p' + k] = D[k].shift(1)
D = D.iloc[1:].reset_index(drop=True)
print(f"full sessions {len(D)+1} ({D.day.iloc[0]} .. {D.day.iloc[-1]}); half days dropped")
IS = D[D.day <= '2026-12-29']; T = D[D.day == '2026-12-30']
def rep(name, pts, ctl, nmin, extra=''):
    pts = np.asarray(pts); ctl = np.asarray(ctl)
    n = len(pts); hit = (pts > 0).mean() * 100 if n else 0; m = pts.mean() if n else 0
    print(f"{name}: n {n} hit {hit:.0f}% mean {m:+.2f} sum {pts.sum():+.1f} | control always-long same windows mean {ctl.mean() if n else 0:+.2f} {extra}")
    return n, hit, m, ctl.mean() if n else 0
# N80
cl = (IS.pc - IS.pL) / (IS.pH - IS.pL); side = np.where(cl >= .85, 1, np.where(cl <= .15, -1, 0)); m = side != 0
mv = (IS.p1030 - IS.o).values
n, h, mn, c = rep('N80 close-location carry open->10:30', side[m] * mv[m], mv[m], 40)
print(f"   long side n {(side==1).sum()} mean {mv[side==1].mean():+.2f} | short side n {(side==-1).sum()} mean {-mv[side==-1].mean():+.2f}")
print('   N80', 'PASS' if (n >= 40 and h >= 55 and mn > 1 and mn > c) else 'FAIL')
# N81
side = np.where(IS.p1430 > IS.mh, 1, np.where(IS.p1430 < IS.ml, -1, 0)); m = side != 0; mv = (IS.c - IS.p1430).values
n, h, mn, c = rep('N81 14:30 beyond 09:30-12:30 range -> follow to close', side[m] * mv[m], mv[m], 40)
print(f"   up-break n {(side==1).sum()} mean {mv[side==1].mean():+.2f} | down-break n {(side==-1).sum()} mean {-mv[side==-1].mean():+.2f}")
print('   N81', 'PASS' if (n >= 40 and h >= 55 and mn > 1 and mn > c) else 'FAIL')
# N82
sg = np.sign(IS.p1030 - IS.pc).values; lh = (IS.c - IS.p1530).values; k = sg != 0; pts = sg[k] * lh[k]
rng = np.random.default_rng(30); perm = np.array([(rng.choice([-1, 1], k.sum()) * lh[k]).mean() for _ in range(5000)])
p = (perm >= pts.mean()).mean()
n, h, mn, c = rep('N82 sign(prev close->10:30) -> follow 15:30->close', pts, lh[k], 200, f'| sign-flip perm p {p:.3f}')
fh = np.abs(IS.p1030 - IS.pc).values; med = pd.Series(fh).expanding().median().shift(1).values
big = (fh > med)[k]
print(f"   (not a verdict) big first hour n {big.sum()} hit {(pts[big]>0).mean()*100:.0f}% mean {pts[big].mean():+.2f} | small n {(~big).sum()} mean {pts[~big].mean():+.2f}")
print('   N82', 'PASS' if (n >= 200 and h >= 53 and mn > .5 and p < .10) else 'FAIL')
for y in ('2025', '2026'):
    s = IS.day.str[:4] == y
    print(f"   by year {y}: N82 n {(s.values&k).sum()} mean {(sg*lh)[s.values&k].mean():+.2f}")
if T.empty and len(sys.argv) > 2:   # Yahoo's hourly download had no 30 Dec bars -> build them from the 1-min file
    m = pd.read_csv(sys.argv[2], parse_dates=['date']); tt = m.date.dt.tz_convert('America/New_York'); m['hm'] = tt.dt.strftime('%H:%M'); m = m.set_index('hm')
    pr = D.iloc[-1]; mo = m.loc['09:30':'12:29']
    T = pd.DataFrame([dict(day='2026-12-30', o=m.at['09:30', 'open'], p1030=m.at['10:29', 'close'], p1430=m.at['14:29', 'close'], p1530=m.at['15:29', 'close'],
                           c=m.at['15:59', 'close'], ml=mo.low.min(), mh=mo.high.max(), pH=pr.H, pL=pr.L, pc=pr.c)]); print('30 Dec built from the 1-min file')
r = T.iloc[0]
print(f"30 Dec (not in verdict): prev H/L/C {r.pH:.2f}/{r.pL:.2f}/{r.pc:.2f} CL {(r.pc-r.pL)/(r.pH-r.pL):.2f} open {r.o:.2f} 10:30 {r.p1030:.2f} "
      f"morning range {r.ml:.2f}-{r.mh:.2f} 14:30 {r.p1430:.2f} 15:30 {r.p1530:.2f} close {r.c:.2f}")
