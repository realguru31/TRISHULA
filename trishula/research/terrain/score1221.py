"""Summarise sweep1221 pickles: per shot x panel, best setting by projection rho, the user's on-screen setting (notes.md:
single-leg | 0DTE | OI + Volume | vw 0.05 (0.10 at 13:30) | Aggregate), the current default (naive | 0DTE+book.35 | Vol else OI | .25 |
Aggregate), family medians by sign source, and the sign-flip check (share of settings with rho < 0 = our colours inverse to his).
usage: python3 score1221.py <pkl> [<pkl> ...]"""
import sys, pandas as pd, numpy as np
pd.set_option('display.width', 250)
R = pd.concat([pd.read_pickle(f) for f in sys.argv[1:]], ignore_index=True)
R['cfg'] = R.sign + '|' + R.exps + '|' + R.weighting + '|' + R.vol_w.astype(str) + '|' + R.field
cols = ['rho_proj', 'sign_proj', 'zero_err', 'n_zero', 'max_cov', 'max_err', 'n_max', 'min_cov', 'min_err', 'n_min', 'at_spot', 'our_zero_now']
for (shot, pn), g in R.groupby(['shot', 'panel']):
    g = g.set_index('cfg')
    uvw = '0.1' if shot == '1330' else '0.05'
    user = f'single-leg|0DTE|OI + Volume|{uvw}|Aggregate'; dflt = 'naive|0DTE+book.35|Vol else OI (legacy)|0.25|Aggregate'
    print(f"\n=== {shot} {pn}: {len(g)} settings · rho_proj min {g.rho_proj.min():+.2f} median {g.rho_proj.median():+.2f} max {g.rho_proj.max():+.2f}"
          f" · share rho<0 {np.mean(g.rho_proj < 0):.0%}")
    print(g.sort_values('rho_proj', ascending=False)[cols].head(4).round(2).to_string())
    print('worst:'); print(g.sort_values('rho_proj')[cols].head(2).round(2).to_string())
    for nm, k in (('USER', user), ('DEFAULT', dflt)):
        if k in g.index: print(nm, k, {c: (round(v, 2) if isinstance(v, float) else v) for c, v in g.loc[k, cols].to_dict().items()})
    print('by sign source (median rho_proj / sign_proj / zero_err):')
    print(g.groupby('sign')[['rho_proj', 'sign_proj', 'zero_err']].median().round(2).to_string())
    print('Aggregate vs Per-strike:', g.groupby('field').rho_proj.median().round(2).to_dict())
