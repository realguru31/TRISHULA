"""Terrain default config (naive | 0DTE+book.35 | Vol else OI (legacy) | 0.25 | Aggregate): within-day Spearman of the Gamma
field at spot vs the next-60-min range (demeaned per day), within-day shuffle p (2000 perms), per day."""
import sys, numpy as np, pandas as pd
from scipy.stats import spearmanr
R = pd.read_pickle(sys.argv[1]); cfg = 'naive|0DTE+book.35|Vol else OI (legacy)|0.25|Aggregate'
g = R[R.cfg == cfg].copy(); g['rr'] = g.rng - g.groupby('day').rng.transform('mean')
obs = spearmanr(g['at'], g.rr).correlation
rng = np.random.default_rng(3); null = []
for _ in range(2000):
    y = g.groupby('day').rr.transform(lambda s: rng.permutation(s.values)); null.append(spearmanr(g['at'], y).correlation)
print(f"default: rho {obs:+.2f} n {len(g)} days {g.day.nunique()} · within-day shuffle p(rho<=obs) = {np.mean(np.array(null) <= obs):.3f}")
pd_ = g.groupby('day').apply(lambda q: pd.Series(dict(n=len(q), rho=spearmanr(q['at'], q.rng).correlation if q['at'].std() > 0 else np.nan, red=(q['at'] < 0).mean())))
print(pd_.round(2).to_string())
