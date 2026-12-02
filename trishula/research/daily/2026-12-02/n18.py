"""N18 (prereg 1 Dec): S1/middle with a same-direction S6 (any tier) within ±5 min vs S1/middle alone; edge20 as dtsum."""
import pandas as pd, numpy as np, sys
S = sys.argv[1]
C = pd.read_pickle(S+'/work/dt_card.pkl'); B = pd.read_pickle(S+'/work/base.pkl')
m = B[B.h == 20].set_index('day').long_mean; C['x20'] = C.fw20 - C.day.map(m) * C.d
s1 = C[C.type == 'S1/middle'].dropna(subset=['x20']).copy(); s6 = C[C.type.str.startswith('S6')]
def conf(r):
    g = s6[(s6.day == r.day) & (s6.d == r.d)]
    return bool(((g.t - r.t).abs() <= pd.Timedelta('5min')).any())
s1['conf'] = s1.apply(conf, axis=1)
cf = s1[s1.conf]; days = cf.day.unique(); al = s1[s1.day.isin(days)]
dd = cf.groupby('day').x20.mean()
print(f"S1/middle all days: n {len(s1)} edge20 {s1.x20.mean():+.2f}")
print(f"confluence: n {len(cf)} on {len(days)} days, edge20 {cf.x20.mean():+.2f}, days+ {(dd>0).sum()}/{len(dd)}")
print(f"S1/middle alone on the same days: n {len(al)} edge20 {al.x20.mean():+.2f}; S1 without S6: {s1[~s1.conf].x20.mean():+.2f}")
print(dd.round(2).to_dict())
