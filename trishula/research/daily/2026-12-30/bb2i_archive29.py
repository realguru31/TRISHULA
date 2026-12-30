"""2i(1) refresh, 30 Dec run (no zip today). 29 Dec is now in state/bb_strad_days.json (app archive, written 30 Dec 11:35 ET).
Rows as in 2026-12-29/bb2i_archive28.py (28 Dec from the app archive), plus 29 Dec: dev / left from the archive, SPX range check -> 16:00
from the 29 Dec Yahoo 1-min CSV (research/daily/2026-12-29/spx1m_yahoo_20261229.csv). Usual = median of all EARLIER archive days.
usage: python3 -I bb2i_archive29.py <seed json> <state json> <28 Dec bb2i.txt> <29 Dec yahoo csv>"""
import sys, json, re, numpy as np, pandas as pd
from scipy.stats import pearsonr
BD = {**json.load(open(sys.argv[1])), **json.load(open(sys.argv[2]))}
def rows(d):
    s = pd.Series(d['p'], index=d['m'], dtype=float); s = s[~s.index.duplicated()].sort_index()
    return (s / s.loc[0]).reindex(range(391)).interpolate(limit_area='inside'), s.reindex(range(391)).interpolate(limit_area='inside')
print('archive days:', sorted(BD)[0], '...', sorted(BD)[-4:], 'n', len(BD))
L = [l.split() for l in open(sys.argv[3]) if re.match(r'^20\d\d-\d\d-\d\d\s+\d+\s', l)]
O = pd.DataFrame([dict(day=a[0], chk=int(a[1]), dev=float(a[2]), left=float(a[3]), rng=float(a[4]), rr=float(a[5]), fwd=a[6] == 'True', rebuilt=a[7] == 'True', half=a[8] == 'True') for a in L])
def usual(day): return pd.DataFrame([rows(BD[d])[0] for d in sorted(BD) if d < day]).T.median(axis=1)
day = '2026-12-28'; fr, px = rows(BD[day]); med = usual(day)
for cm in (60, 90, 120, 150):
    i = O.index[(O.day == day) & (O.chk == cm)][0]
    O.loc[i, ['dev', 'left', 'rr', 'rebuilt']] = [fr.loc[cm] - med.loc[cm], px.loc[cm], O.at[i, 'rng'] / px.loc[cm], False]
y = pd.read_csv(sys.argv[4], parse_dates=['date']); y['m'] = ((y.date.dt.tz_convert('America/New_York').dt.hour*60 + y.date.dt.tz_convert('America/New_York').dt.minute) - 570)
y = y[(y.m >= 0) & (y.m <= 389)].set_index('m')
day = '2026-12-29'; fr, px = rows(BD[day]); med = usual(day)
print(f"29 Dec app archive: 09:30 straddle {px.loc[0]:.2f}, archived minutes {len(BD[day]['m'])}")
for cm in (60, 90, 120, 150):
    s = y.loc[cm:389]; rng = s.high.max() - s.low.min()
    O.loc[len(O)] = dict(day=day, chk=cm, dev=fr.loc[cm]-med.loc[cm], left=px.loc[cm], rng=rng, rr=rng/px.loc[cm], fwd=True, rebuilt=False, half=False)
    print(f"  chk {cm}: share left {fr.loc[cm]:.3f} usual {med.loc[cm]:.3f} dev {fr.loc[cm]-med.loc[cm]:+.3f} left {px.loc[cm]:.2f} range {rng:.1f} rr {rng/px.loc[cm]:.2f}")
for cm in (60, 90, 120, 150):
    g = O[(O.chk == cm) & ~O.half]; f = O[(O.chk == cm) & O.fwd & ~O.half]
    print(f"chk {(570+cm)//60}:{(570+cm)%60:02d} n {len(g)} r(range) {pearsonr(g.dev,g.rng)[0]:+.2f} r(range/left) {pearsonr(g.dev,g.rr)[0]:+.2f}"
          f" | forward n {len(f)}: sign agree "
          + ' '.join(f"{r.day[5:]}:{'Y' if (r.dev<0)==(r.rng<O[(O.chk==cm)&(O.day<r.day)&~O.half].rng.median()) else 'N'}" for r in f.itertuples()))
O.to_csv('out/bb2i_rows.csv', index=False)
