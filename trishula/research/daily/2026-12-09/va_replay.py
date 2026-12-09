"""Volland alerts replayed exactly as the app's VS3D ▸ Volland tab (tabs/volland.alerts_panel, v0.46.0):
VA.states(0DTE prints [ts_ms,sym,aggr,size,px,spread_leg], 0DTE chain snapshots, single_leg=False) → VA.alerts(open, opening
straddle) → VA.grade, on every saved day. Writes the per-day/per-kind track rows in core/data/volland_alerts_track.json format,
plus paradigm at 10:30 → rest-of-day direction / range (S2 in research/skewbot/prereg.txt).
usage: python3 va_replay.py <this dir> <out json>"""
import sys; sys.path.insert(0, sys.argv[1]); from common import *
from core import volland_alerts as VA
ET = 'America/New_York'
rows, al_all, par = [], [], []
ONLY = os.environ.get('ONLY')
for day, z in ZIPS.items():
    if ONLY and day not in ONLY.split(','): continue
    Z = f"{S}/data/{z}/"
    s = pd.read_parquet(Z + 'spx1m.parquet'); s['m'] = (s.ts_ms // 60000) * 60000
    s = s.drop_duplicates('m', keep='last'); t = pd.to_datetime(s.m, unit='ms', utc=True).dt.tz_convert(ET)
    s = s[(t.dt.strftime('%Y-%m-%d') == day).values]; t = t[s.index]
    spx = s.assign(mm=(t.dt.hour * 60 + t.dt.minute).values).groupby('mm').agg(c=('close', 'last'), h=('high', 'max'), l=('low', 'min'))
    o_rows = s[(t.dt.hour * 60 + t.dt.minute).values >= 570]
    o_px = float(o_rows.open.iloc[0]) if len(o_rows) else None
    P = pd.read_parquet(Z + 'prints.parquet', columns=['ts_ms', 'sym', 'exp', 'aggr', 'size', 'px', 'spread_leg'])
    P = P[P.exp.astype(str) == day][['ts_ms', 'sym', 'aggr', 'size', 'px', 'spread_leg']].copy(); P['sym'] = P.sym.astype(str)
    C = pd.read_parquet(Z + 'chain_snapshots.parquet', columns=['ts_ms', 'exp', 'sym', 'strike', 'cp', 'iv', 'oi', 'spot', 'bid', 'ask'])
    C = C[C.exp.astype(str) == day].copy(); C['exp'] = C.exp.astype(str)
    t0 = VA._t0_ms(day)
    o_str = None
    ts = C.ts_ms[(C.ts_ms >= t0) & (C.ts_ms < t0 + 405 * 60000)]
    if len(ts) and o_px:
        cc = C[C.ts_ms == ts.min()]; k = cc.loc[(cc.strike - round(o_px / 5) * 5).abs().idxmin(), 'strike']
        mids = ((cc[cc.strike == k].bid + cc[cc.strike == k].ask) / 2).dropna()
        o_str = float(mids.sum()) if len(mids) == 2 else None
    upto = int(spx.index.max())
    st = VA.states(P, C[['ts_ms', 'exp', 'sym', 'strike', 'cp', 'iv', 'oi', 'spot']], day, day, spx, min(upto, 955))
    al = VA.grade(VA.alerts(st, spx, o_px, o_str), spx)
    print(day, 'steps', len(st), 'paradigms', st.paradigm.value_counts().to_dict() if len(st) else {}, 'open', o_px, 'strad', o_str)
    if al is not None and len(al):
        al = al.assign(day=day); al_all.append(al)
        print(al[['m', 'kind', 'dir', 'px', 'target', 'stop', 'pts15', 'pts30', 'pts60', 'result']].round(1).to_string(index=False))
        for kind, g in al[al.dir != 0].groupby('kind'):
            g30 = g[g.pts30.notna()]
            rows.append(dict(day=day, kind=kind, n=int(len(g)), n30=int(len(g30)), pts30=float(g30.pts30.sum()),
                             win30=int((g30.pts30 > 0).sum()), target=int((g.result == 'target').sum()), stop=int((g.result == 'stop').sum())))
    # S2: paradigm at 10:30 (first step) → rest of day
    if len(st):
        r0 = st.iloc[0]; last = spx.c.loc[:959]
        rest = spx.loc[r0.m:959]
        par.append(dict(day=day, m=int(r0.m), paradigm=r0.paradigm, move=float(last.iloc[-1] - r0.S),
                        rng=float(rest.h.max() - rest.l.min()), held=float((st.paradigm == r0.paradigm).mean())))
A = pd.concat(al_all, ignore_index=True) if al_all else pd.DataFrame()
A.to_pickle(S + '/work/va_alerts.pkl')
json.dump({'rows': rows}, open(sys.argv[2], 'w'), indent=0)
R = pd.DataFrame(rows)
g = R.groupby('kind').agg(alerts=('n', 'sum'), days=('day', 'nunique'), graded=('n30', 'sum'), pts=('pts30', 'sum'), wins=('win30', 'sum'),
                          target=('target', 'sum'), stop=('stop', 'sum'))
g['avg30'] = (g.pts / g.graded).round(1); g['right'] = (g.wins / g.graded).round(2)
print('\nTRACK (all days)\n', g.to_string())
Pd = pd.DataFrame(par); print('\nS2 paradigm at 10:30 → rest of day\n', Pd.round(1).to_string(index=False))
Pd['dirsign'] = Pd.paradigm.map({'GEX': 1, 'Anti-GEX': -1})
x = Pd.dropna(subset=['dirsign'])
print('GEX/Anti-GEX direction right', int(((x.move * x.dirsign) > 0).sum()), '/', len(x), 'avg pts', round((x.move * x.dirsign).mean(), 1) if len(x) else None)
print('range by paradigm', Pd.groupby('paradigm').rng.agg(['mean', 'count']).round(1).to_dict())
