"""POST-HOC robustness for N87 (not pre-registered): remove time-of-day effect; per-day sign of the effect; leave-one-day-out."""
import sys, numpy as np, pandas as pd
C = pd.read_csv(sys.argv[1] + '/out/n87.csv'); C = C[C.sign == 'naive'].copy()
C['y'] = C.rng / C.groupby('day').rng.transform('median')
C['y2'] = C.y / C.groupby('t').y.transform('median')          # also divide by the time-of-day median
rng = np.random.default_rng(5)
for col in ['y', 'y2']:
    obs = C[C.g < 0][col].mean() - C[C.g > 0][col].mean()
    null = [C[C.groupby('day').g.transform(lambda s: rng.permutation(s.values)) < 0][col].mean() - C[C.groupby('day').g.transform(lambda s: rng.permutation(s.values)) > 0][col].mean() for _ in range(1000)]
    print(col, f'diff {obs:+.3f} p {np.mean(np.array(null) >= obs):.3f}')
print('neg share by time:', C.groupby('t').g.apply(lambda s: (s < 0).mean()).round(2).to_dict())
d = C.groupby('day').apply(lambda g: g[g.g < 0].y.mean() - g[g.g > 0].y.mean() if (g.g < 0).any() and (g.g > 0).any() else np.nan).dropna()
print('mixed days', len(d), 'positive', (d > 0).sum(), d.round(2).to_dict())
loo = [C[C.day != x][C[C.day != x].g < 0].y.mean() - C[C.day != x][C[C.day != x].g > 0].y.mean() for x in C.day.unique()]
print('leave-one-day-out diff min/max', round(min(loo), 3), round(max(loo), 3))
