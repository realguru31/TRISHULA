"""SkewBot tilt playbook S1 exactly as research/skewbot/prereg.txt (2 Dec 13:40 ET), quote 25-delta tilt vs ATM,
averages from PREVIOUS days only (>= 3), same half-hour bucket. Uses flex.pkl from sk_flex.py (quote buckets per checkpoint)."""
import numpy as np, pandas as pd, sys
D = sys.argv[1]
F = pd.read_pickle(D + 'flex.pkl'); spx = pd.read_pickle(D + 'spxd.pkl')
F['call'] = (F.qc_25 - F.q_atm) / F.q_atm; F['put'] = -(F.qp_25 - F.q_atm) / F.q_atm
days = list(spx); ev, allc = [], []
for i, day in enumerate(days):
    g = F[(F.day == day) & (F.m <= 900)].copy(); px = spx[day]
    for m in g.m:
        rng = px.loc[m:m + 60]
        allc.append(dict(day=day, m=m, f30=px.get(m + 30, np.nan) - px[m], f60=px.get(m + 60, np.nan) - px[m],
                         rng=(rng.max() - rng.min()) if m + 60 <= px.index.max() else np.nan))
    prev = F[F.day.isin(days[:i])].dropna(subset=['call', 'put'])
    if prev.day.nunique() < 3: continue
    mu = prev.groupby('b')[['call', 'put']].mean()
    for r in g.dropna(subset=['call', 'put']).itertuples():
        if r.b not in mu.index: continue
        cu, pu = r.call > mu.at[r.b, 'call'], r.put > mu.at[r.b, 'put']
        st = 'BEAR' if cu and pu else 'BULL' if (not cu and not pu) else 'RANGE' if cu else 'WHIPPY'
        ev.append(dict(day=day, m=r.m, st=st))
A = pd.DataFrame(allc); E = pd.DataFrame(ev).merge(A, on=['day', 'm'])
sc = A[A.day.isin(E.day.unique())]
print('scored days', E.day.nunique(), sorted(E.day.unique()))
print('null (same days, all checkpoints): drift f30 %+.2f f60 %+.2f  range60 %.1f' % (sc.f30.mean(), sc.f60.mean(), sc.rng.mean()))
for st, d in (('BULL', 1), ('BEAR', -1)):
    x = E[E.st == st]
    if len(x):
        bd = x.groupby('day').apply(lambda q: (q.f30 * d).mean())
        print(f"{st}: n {len(x)} pts30 {(x.f30 * d).mean():+.2f} pts60 {(x.f60 * d).mean():+.2f} right30 {((x.f30 * d) > 0).mean():.0%} days+ {(bd > 0).sum()}/{len(bd)}")
rd = sc.groupby('day').rng.mean()
for st in ('RANGE', 'WHIPPY'):
    x = E[E.st == st].copy(); x['rr'] = x.rng - x.day.map(rd)
    if len(x):
        bd = x.groupby('day').rr.mean()
        print(f"{st}: n {len(x)} range60 {x.rng.mean():.1f} vs same-day all {x.day.map(rd).mean():.1f} (diff {x.rr.mean():+.1f}) days wider {(bd > 0).sum()}/{len(bd)}")
print('\ntoday 11 Dec states:', E[E.day == '2026-12-11'].st.value_counts().to_dict())
t = E[E.day == '2026-12-11']
for st, d in (('BULL', 1), ('BEAR', -1)):
    x = t[t.st == st]
    if len(x): print(f"  {st} n {len(x)} pts30 {(x.f30 * d).mean():+.2f}")
