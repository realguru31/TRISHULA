"""v0.49.0 Volland GUIDE rules replayed exactly as tabs/volland.alerts_panel (rules = "guide (as written)"):
VA.states(0DTE prints, 0DTE chain, single_leg=False) -> VA.alerts_guide(open, opening straddle) -> VA.grade_guide.
Data prep identical to va_replay.py (8 Dec). Writes per-day/per-kind rows in core/data/volland_guide_track.json format
(n, n30, pts30, win30, target, stop, hit10) + the 10:30 paradigm trade to its own STOP / TARGET / 15:59 exit, and the
guide paradigm at 10:30 -> rest-of-day direction / range.  usage: python3 va_guide.py <this dir> <out json>"""
import sys; sys.path.insert(0, sys.argv[1]); from common import *
from core import volland_alerts as VA
ET = 'America/New_York'
rows, al_all, par, trades = [], [], [], []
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
    t0 = VA._t0_ms(day); o_str = None
    ts = C.ts_ms[(C.ts_ms >= t0) & (C.ts_ms < t0 + 405 * 60000)]
    if len(ts) and o_px:
        cc = C[C.ts_ms == ts.min()]; k = cc.loc[(cc.strike - round(o_px / 5) * 5).abs().idxmin(), 'strike']
        mids = ((cc[cc.strike == k].bid + cc[cc.strike == k].ask) / 2).dropna()
        o_str = float(mids.sum()) if len(mids) == 2 else None
    upto = int(spx.index.max())
    st = VA.states(P, C[['ts_ms', 'exp', 'sym', 'strike', 'cp', 'iv', 'oi', 'spot']], day, day, spx, min(upto, 955))
    if not len(st):
        print(day, 'no steps'); continue
    st.to_pickle(f"{S}/work/vast_{day}.pkl")
    al = VA.grade_guide(VA.alerts_guide(st, spx, o_px, o_str), spx)
    print(day, 'steps', len(st), 'first', int(st.m.iloc[0]), 'gparadigm', st.gparadigm.value_counts().to_dict(), 'open', o_px, 'strad', o_str)
    if al is not None and len(al):
        al = al.assign(day=day); al_all.append(al)
        cols = ['m', 'kind', 'dir', 'px', 'target', 'stop', 'pts15', 'pts30', 'pts60', 'result'] + (['hit10in5'] if 'hit10in5' in al else [])
        print(al[cols].round(1).to_string(index=False))
        for kind, g in al.groupby('kind'):
            g30 = g[g.pts30.notna() & (g.dir != 0)]
            rows.append(dict(day=day, kind=kind, n=int(len(g)), n30=int(len(g30)), pts30=float(g30.pts30.sum()),
                             win30=int((g30.pts30 > 0).sum()), target=int((g.result == 'target').sum()),
                             stop=int((g.result == 'stop').sum()), hit10=int((g.get('hit10in5', pd.Series(dtype=str)) == 'yes').sum())))
        # the 10:30 paradigm trade to its own exit (STOP / TARGET event, else last bar <= 15:59)
        p = al[(al.kind == 'PARADIGM') & (al.dir != 0)]
        if len(p):
            p = p.iloc[0]; ex = al[al.kind.isin(['STOP', 'TARGET']) & (al.m > p.m)]
            last = spx.c.loc[:959]
            if len(ex):
                e = ex.iloc[0]; xpx = float(e.px); how = e.kind; xm = int(e.m)
            else:
                xpx = float(last.iloc[-1]); how = 'close'; xm = int(last.index[-1])
            trades.append(dict(day=day, m=int(p.m), dir=int(p.dir), px=float(p.px), target=p.target, stop=p.stop, exit=how, xm=xm,
                               pts=(xpx - float(p.px)) * int(p.dir)))
    r0 = st[st.gparadigm.isin(['GEX', 'Anti-GEX', 'BofA', 'Sidial'])]
    if len(r0):
        r0 = r0.iloc[0]; last = spx.c.loc[:959]; rest = spx.loc[r0.m:959]
        par.append(dict(day=day, m=int(r0.m), gparadigm=r0.gparadigm, move=float(last.iloc[-1] - r0.S),
                        rng=float(rest.h.max() - rest.l.min()), held=float((st.gparadigm == r0.gparadigm).mean())))
A = pd.concat(al_all, ignore_index=True) if al_all else pd.DataFrame()
A.to_pickle(S + '/work/va_guide_alerts.pkl')
json.dump({'rows': rows}, open(sys.argv[2], 'w'), indent=0)
R = pd.DataFrame(rows)
g = R.groupby('kind').agg(alerts=('n', 'sum'), days=('day', 'nunique'), graded=('n30', 'sum'), pts=('pts30', 'sum'), wins=('win30', 'sum'),
                          target=('target', 'sum'), stop=('stop', 'sum'), hit10=('hit10', 'sum'))
print('\nTRACK (replayed days)\n', g.round(1).to_string())
print('\nPARADIGM trade to its own exit\n', pd.DataFrame(trades).round(1).to_string(index=False))
Pd = pd.DataFrame(par); print('\nguide paradigm at 10:30 -> rest of day\n', Pd.round(2).to_string(index=False))
