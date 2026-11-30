# N13 (pre-registered 30 Nov 16:51 ET): clusters of unusual "new positions" flags (3 same-direction in 10 min), 20-min follow
import sys; sys.path.insert(0, sys.argv[1]); from common import *
from uv44 import base_files, spx_frame
from core import unusual as UN
BF = base_files('SPX'); lean = {d['day']: d for d in days()}
single, clus = [], []
for day, z in ZIPS.items():
    Z = f"{S}/data/{z}/"; hist = [BF[k] for k in sorted(BF) if k < day][-UN.NDAYS:]
    f = spx_frame(day, Z); p = dict(UN.DEF); cut = UN.cuts(hist, 'single-leg', p)
    o, bu = UN.detect(f, 'SPX', pd.Timestamp(day), 'single-leg', UN.FLAGS, p, exp=day, cut=cut)
    sp = pd.DataFrame(lean[day]['spx'], columns=['m', 'o', 'h', 'l', 'c']).drop_duplicates('m', keep='last')
    t0 = UN._t0(day); px = pd.Series(sp.c.values, index=((sp.m.values - t0) // 60000).astype(int)).reindex(range(0, 391))
    m = ((o.ts_ms.values - t0) // 60000).astype(int); d = np.where(o.bull.values > 0, 1.0, -1.0)
    fw = px.reindex(m + 20).values - px.reindex(m).values
    base = {s_: np.nanmean(fw[d == s_]) for s_ in (1.0, -1.0)}
    sel = o['new'].values.astype(bool); dd = np.where(o.new_bull.values > 0, 1.0, -1.0)[sel]; ms = m[sel]
    for mm, x in zip(ms, dd):
        e = (px.get(mm + 20, np.nan) - px.get(mm, np.nan)) * x - base[x] * x
        if np.isfinite(e): single.append(dict(day=day, edge=e))
    order = np.argsort(ms, kind='stable'); ms, dd = ms[order], dd[order]
    last = {1.0: -999, -1.0: -999}
    for i in range(len(ms)):
        x = dd[i]; w = (ms[:i + 1] >= ms[i] - 9) & (dd[:i + 1] == x)
        if w.sum() >= 3 and ms[i] - last[x] >= 20:
            last[x] = ms[i]; e = (px.get(ms[i] + 20, np.nan) - px.get(ms[i], np.nan)) * x - base[x] * x
            if np.isfinite(e): clus.append(dict(day=day, m=int(ms[i]), dir=x, edge=e))
A = pd.DataFrame(single); C = pd.DataFrame(clus)
for nm, X in (('single', A), ('cluster', C)):
    bd = X.groupby('day').edge.mean()
    print(f"{nm}: n {len(X)} pooled {X.edge.mean():+.2f} days+ {(bd > 0).sum()}/{len(bd)}  per day {bd.round(1).to_dict()}")
same = A[A.day.isin(C.day.unique())]
print('single on cluster days pooled', round(same.edge.mean(), 2))
print(C[C.day == '2026-11-30'].round(1).to_string(index=False))
