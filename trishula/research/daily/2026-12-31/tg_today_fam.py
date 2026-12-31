"""22 Dec full 400-config Terrain grid: within-day rho per config + family medians (tga.py stats; no max-null — 4 checkpoints)."""
import sys, numpy as np, pandas as pd
from scipy.stats import spearmanr
R = pd.read_pickle(sys.argv[1])
A = []
for cfg, g in R.groupby('cfg'):
    rho = spearmanr(g['at'], g.rng).correlation if g['at'].std() > 0 else np.nan
    s, e, w, v, f = cfg.split('|'); A.append(dict(cfg=cfg, src=s, exp=e, wt=w, vw=v, form=f, rho=rho))
A = pd.DataFrame(A); print('checkpoints', R.t.unique().tolist(), 'configs', len(A))
print('rho min %.2f median %.2f max %.2f' % (A.rho.min(), A.rho.median(), A.rho.max()))
for c in ('src', 'exp', 'wt', 'vw', 'form'): print(A.groupby(c).rho.median().round(2).to_dict())
for k in ('naive|0DTE+book.35|Vol else OI (legacy)|0.25|Aggregate', 'single-leg|0DTE|OI + Volume|0.05|Aggregate'):
    print(k, A[A.cfg == k].rho.round(2).tolist())
