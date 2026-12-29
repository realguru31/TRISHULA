"""2i(1) refresh, 29 Dec run (no zip today): 28 Dec is now in state/bb_strad_days.json (app archive, written 29 Dec 13:36 ET) ->
replace the 28 Dec chain rebuild with the app's own row; every other row (dev / left / range) as printed in 2026-12-28/out/bb2i.txt.
Usual = median of all EARLIER archive days (seed + state) at the same minute (24 Dec half day is not in the archive -> not in the median).
usage: python3 -I bb2i_archive28.py <seed json> <state json> <28 Dec bb2i.txt>"""
import sys, json, re, numpy as np, pandas as pd
from scipy.stats import pearsonr
BD = {**json.load(open(sys.argv[1])), **json.load(open(sys.argv[2]))}
def rows(d):
    s = pd.Series(d['p'], index=d['m'], dtype=float); s = s[~s.index.duplicated()].sort_index()
    return (s / s.loc[0]).reindex(range(391)).interpolate(limit_area='inside'), s.reindex(range(391)).interpolate(limit_area='inside')
print('archive days:', sorted(BD)[0], '...', sorted(BD)[-4:], 'n', len(BD))
L = [l.split() for l in open(sys.argv[3]) if re.match(r'^20\d\d-\d\d-\d\d\s+\d+\s', l)]
O = pd.DataFrame([dict(day=a[0], chk=int(a[1]), dev=float(a[2]), left=float(a[3]), rng=float(a[4]), rr=float(a[5]), fwd=a[6] == 'True', rebuilt=a[7] == 'True', half=a[8] == 'True') for a in L])
day = '2026-12-28'; fr, px = rows(BD[day]); med = pd.DataFrame([rows(BD[d])[0] for d in sorted(BD) if d < day]).T.median(axis=1)
print(f"28 Dec app archive: 09:30 straddle {px.loc[0]:.2f} (rebuild 32.95)")
for cm in (60, 90, 120, 150):
    i = O.index[(O.day == day) & (O.chk == cm)][0]
    print(f"  chk {cm}: dev {fr.loc[cm]-med.loc[cm]:+.3f} (rebuild {O.at[i,'dev']:+.3f}) left {px.loc[cm]:.2f} (rebuild {O.at[i,'left']:.2f}) range {O.at[i,'rng']:.1f} rr {O.at[i,'rng']/px.loc[cm]:.2f}")
    O.loc[i, ['dev', 'left', 'rr', 'rebuilt']] = [fr.loc[cm] - med.loc[cm], px.loc[cm], O.at[i, 'rng'] / px.loc[cm], False]
for cm in (60, 90, 120, 150):
    g = O[(O.chk == cm) & ~O.half]; f = O[(O.chk == cm) & O.fwd & ~O.half]
    print(f"chk {(570+cm)//60}:{(570+cm)%60:02d} n {len(g)} r(range) {pearsonr(g.dev,g.rng)[0]:+.2f} r(range/left) {pearsonr(g.dev,g.rr)[0]:+.2f}"
          f" | forward n {len(f)}: sign agree (dev<0 & range<median of earlier days' range, or dev>0 & above) "
          + ' '.join(f"{r.day[5:]}:{'Y' if (r.dev<0)==(r.rng<O[(O.chk==cm)&(O.day<r.day)&~O.half].rng.median()) else 'N'}" for r in f.itertuples()))
