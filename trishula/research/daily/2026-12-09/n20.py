"""N20 (prereg 2 Dec 16:55 ET): straddle decaying faster than sqrt-time -> short ATM iron fly to the close."""
import sys; sys.path.insert(0, sys.argv[1]); from common import *
ET = 'America/New_York'
rows = []
for day, z in ZIPS.items():
    Z = f"{S}/data/{z}/"
    s = pd.read_parquet(Z + 'spx1m.parquet'); t = pd.to_datetime(s.ts_ms, unit='ms', utc=True).dt.tz_convert(ET)
    s = s[(t.dt.strftime('%Y-%m-%d') == day).values]; t = t[s.index]
    s = s.assign(mm=(t.dt.hour * 60 + t.dt.minute).values).groupby('mm').agg(o=('open', 'first'), c=('close', 'last'))
    if not len(s) or s.index.max() < 959 or s.index.min() > 570:
        print(day, 'skip: SPX does not cover 09:30-15:59'); continue
    O_px = s.o.loc[570:].iloc[0]; settle = s.c.loc[:960].iloc[-1]
    C = pd.read_parquet(Z + 'chain_snapshots.parquet', columns=['ts_ms', 'exp', 'strike', 'cp', 'bid', 'ask'])
    C = C[(C.exp.astype(str) == day)].copy()
    t0 = int(pd.Timestamp(day + ' 09:30').tz_localize(ET).value // 10**6)
    C['m'] = 570 + (C.ts_ms - t0) // 60000
    C = C[(C.m >= 570) & (C.m <= 900) & (C.bid >= 0) & (C.ask > 0)]
    snaps = np.sort(C.m.unique())
    if not len(snaps) or snaps.max() < 870:
        print(day, 'skip: chain snapshots end before 14:30'); continue
    def snap(m):
        i = np.searchsorted(snaps, m, side='left')
        if i >= len(snaps) or snaps[i] - m > 5: return None
        return C[C.m == snaps[i]].set_index(['strike', 'cp'])
    q0 = snap(570); K0 = round(O_px / 5) * 5
    try: O = (q0.loc[(K0, 1)].bid + q0.loc[(K0, 1)].ask + q0.loc[(K0, -1)].bid + q0.loc[(K0, -1)].ask) / 2
    except Exception: print(day, 'skip: no opening straddle'); continue
    if isinstance(O, pd.Series): O = O.iloc[0]
    W = max(10, round(O / 5) * 5)
    for m in range(630, 871, 5):
        q = snap(m)
        if q is None or m not in s.index: continue
        Sx = s.c[m]; K = round(Sx / 5) * 5
        try:
            cb, ca, pb, pa = q.loc[(K, 1)].bid, q.loc[(K, 1)].ask, q.loc[(K, -1)].bid, q.loc[(K, -1)].ask
            wc, wp = q.loc[(K + W, 1)].ask, q.loc[(K - W, -1)].ask
        except KeyError:
            continue
        vals = [float(x.iloc[0]) if isinstance(x, pd.Series) else float(x) for x in (cb, ca, pb, pa, wc, wp)]
        cb, ca, pb, pa, wc, wp = vals
        qr = ((cb + ca + pb + pa) / 2) / O; r = np.sqrt((960 - m) / 390)
        credit = cb + pb - wc - wp
        payoff = max(settle - K, 0) + max(K - settle, 0) - max(settle - K - W, 0) - max(K - W - settle, 0)
        rows.append(dict(day=day, m=m, q=qr, r=r, pnl=credit - payoff, W=W, O=O))
    print(day, 'O', round(O, 2), 'W', W, 'settle', settle, 'checkpoints', sum(1 for x in rows if x['day'] == day))
R = pd.DataFrame(rows); R['fast'] = R.q < R.r - 0.10; R['slow'] = R.q > R.r + 0.10
ctl = R.groupby('day').pnl.mean()
for nm in ('fast', 'slow'):
    first = R[R[nm]].groupby('day').head(1).copy(); first['edge'] = first.pnl - first.day.map(ctl)
    print(f"\n{nm} (q {'<' if nm == 'fast' else '>'} r {'-' if nm == 'fast' else '+'} 0.10): signal days {len(first)}")
    print(first[['day', 'm', 'q', 'r', 'pnl', 'edge']].round(2).to_string(index=False))
    if len(first): print(f"  pooled pnl {first.pnl.mean():+.2f} edge {first.edge.mean():+.2f} days edge>0 {(first.edge > 0).sum()}/{len(first)}")
print('\ncontrol (short fly at every checkpoint) per day:', ctl.round(2).to_dict(), ' mean', round(ctl.mean(), 2))
print('share of checkpoints fast/slow:', round(R.fast.mean(), 2), round(R.slow.mean(), 2))
