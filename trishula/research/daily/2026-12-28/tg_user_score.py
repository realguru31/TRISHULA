"""Score tg_user.pkl: within-day rho (field at spot vs next-60-min range) per config, pooled (day-demeaned ranks) + within-day shuffle p."""
import sys, numpy as np, pandas as pd
from scipy.stats import spearmanr
R = pd.read_pickle(sys.argv[1]); rng = np.random.default_rng(0)
def pooled(g):
    g = g.copy(); g['ra'] = g.groupby('day')['at'].rank(); g['rr'] = g.groupby('day').rng.rank()
    g['ra'] -= g.groupby('day').ra.transform('mean'); g['rr'] -= g.groupby('day').rr.transform('mean'); return np.corrcoef(g.ra, g.rr)[0, 1]
for cfg, g in R.groupby('cfg'):
    obs = pooled(g); null = []
    for _ in range(1000):
        h = g.copy(); h['at'] = h.groupby('day')['at'].transform(lambda x: rng.permutation(x.values)); null.append(pooled(h))
    pd_ = g.groupby('day').apply(lambda x: spearmanr(x['at'], x.rng).correlation if x['at'].std() > 0 else np.nan)
    print(f"{cfg:60s} n {len(g)} days {g.day.nunique()} pooled rho {obs:+.2f} p(<=) {np.mean(np.array(null) <= obs):.3f} days neg {(pd_ < 0).sum()}/{pd_.notna().sum()} | 28 Dec {pd_.get('2026-12-28', np.nan):+.2f}")
