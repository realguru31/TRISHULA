"""POST-HOC (not pre-registered): the mirror of N81 (fade the afternoon break) and N82's big-first-hour split, with t-stats and by year.
Printed for the log only; any use needs its own pre-registration and forward days. usage: python3 -I n81_posthoc.py spx60m_yahoo.csv"""
import sys, numpy as np, pandas as pd
src = open('n80n82.py').read().split("IS = D[D.day <= '2026-12-29']")[0]
ns = {}; exec(src.replace('print(f"full', 'None and print(f"full'), ns); D = ns['D']; IS = D[D.day <= '2026-12-29']
side = np.where(IS.p1430 > IS.mh, 1, np.where(IS.p1430 < IS.ml, -1, 0)); m = side != 0
def st(name, p, days):
    print(f"{name}: n {len(p)} hit {(p>0).mean()*100:.0f}% mean {p.mean():+.2f} t {p.mean()/p.std(ddof=1)*len(p)**.5:.2f} | "
          + ' '.join(f"{y} n {(days.str[:4]==y).sum()} {p[(days.str[:4]==y).values].mean():+.2f}" for y in ('2025', '2026')))
st('N81 mirror (fade 14:30 break -> close)', -(side[m] * (IS.c - IS.p1430).values[m]), IS.day[m])
sg = np.sign(IS.p1030 - IS.pc).values; lh = (IS.c - IS.p1530).values; fh = np.abs(IS.p1030 - IS.pc).values
med = pd.Series(fh).expanding().median().shift(1).values; big = (fh > med) & (sg != 0)
st('N82 big first hour, FADE 15:30 -> close', -(sg[big] * lh[big]), IS.day[big])
