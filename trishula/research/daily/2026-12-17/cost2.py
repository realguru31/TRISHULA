"""Random-entry cost baseline, re-estimated so it no longer swings with the random draw (methodology fix, 4 Dec).
Same instrument as hyp.py (1DTE, first strike ITM, ask in, bid out 30 min later, quotes from the print stream), but at every
sampled minute BOTH the call and the put are bought -> the first-order SPX move cancels; cost = mean of (call+put)/2.
Minutes sampled with a per-day seed (hash of the day) so adding / dropping a day does not re-draw the others.
Also: 20 different seeds -> spread of the old single-leg (random call OR put) mean, to show how noisy the old number was."""
import sys; sys.path.insert(0, sys.argv[1]); from common import *
ET = 'America/New_York'
lean = {d['day']: d for d in days()}
rows, old = [], []
for day, z in ZIPS.items():
    Z = f"{S}/data/{z}/"
    sp = pd.DataFrame(lean[day]['spx'], columns=['m', 'o', 'h', 'l', 'c']).drop_duplicates('m', keep='last')
    t = pd.to_datetime(sp.m, unit='ms', utc=True).dt.tz_convert(ET); px = pd.Series(sp.c.values, index=(t.dt.hour * 60 + t.dt.minute).values)
    p = pd.read_parquet(Z + 'prints.parquet', columns=['ts_ms', 'sym', 'exp', 'strike', 'cp', 'bid', 'ask', 'valid'])
    p = p[(p.exp.astype(str) > day) & p.valid.astype(bool)]
    e1 = sorted(p.exp.astype(str).unique())[0]; p = p[p.exp.astype(str) == e1].copy()
    te = pd.to_datetime(p.ts_ms, unit='ms', utc=True).dt.tz_convert(ET); p['m'] = (te.dt.hour * 60 + te.dt.minute).values
    p = p[(p.m >= 570) & (p.m < 960) & (p.bid > 0) & (p.ask > p.bid)]
    last = p.sort_values('ts_ms').groupby(['sym', 'm']).agg(bid=('bid', 'last'), ask=('ask', 'last'))
    mins = [x for x in range(585, 930) if np.isfinite(px.get(x, np.nan)) and np.isfinite(px.get(x + 30, np.nan))]
    tag = pd.Timestamp(e1).strftime('%y%m%d')

    def leg(mi, cp):
        s0 = px[mi]; K = (np.floor(s0 / 5) * 5) if cp > 0 else (np.ceil(s0 / 5) * 5)
        try: a = last.loc[f".SPXW{tag}{'C' if cp > 0 else 'P'}{int(K)}"]
        except KeyError: return None
        a0 = a[(a.index <= mi) & (a.index >= mi - 5)]; a1 = a[(a.index <= mi + 30) & (a.index >= mi + 25)]
        if not (len(a0) and len(a1)): return None
        return a1.bid.iloc[-1] - a0.ask.iloc[-1], a0.ask.iloc[-1] - a0.bid.iloc[-1]
    rng = np.random.default_rng(int(day.replace('-', '')))
    for mi in rng.choice(mins, min(150, len(mins)), replace=False):
        c, q = leg(mi, 1), leg(mi, -1)
        if c and q: rows.append(dict(day=day, pair=(c[0] + q[0]) / 2, spread=(c[1] + q[1]) / 2))
    for seed in range(20):
        r2 = np.random.default_rng(1000 + seed)
        for mi in r2.choice(mins, min(150, len(mins)), replace=False):
            x = leg(mi, 1 if r2.random() < .5 else -1)
            if x: old.append(dict(day=day, seed=seed, pnl=x[0]))
    print(day, 'done', flush=True)
R = pd.DataFrame(rows); O = pd.DataFrame(old)
print('\nCALL+PUT pair cost per contract (move cancels), per-day seed:')
print(R.groupby('day').agg(n=('pair', 'size'), cost=('pair', 'mean'), median=('pair', 'median'), spread=('spread', 'mean')).round(2).to_string())
print(f"ALL (full days, excl. 4+7 Dec thin): n {len(R[~R.day.isin(['2026-12-04','2026-12-07'])])} mean {R[~R.day.isin(['2026-12-04','2026-12-07'])].pair.mean():+.2f} median {R[~R.day.isin(['2026-12-04','2026-12-07'])].pair.median():+.2f}")
print(f"ALL incl 4 Dec: n {len(R)} mean {R.pair.mean():+.2f} median {R.pair.median():+.2f} · spread {R.spread.mean():.2f}")
m = O.groupby('seed').pnl.mean()
print(f"\nOLD single-leg estimator over 20 seeds: mean of means {m.mean():+.2f} · min {m.min():+.2f} · max {m.max():+.2f} · sd {m.std():.2f}")
