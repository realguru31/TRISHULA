# N15 (pre-registered 30 Nov 16:51 ET): 0DTE max-OI pin 14:00 -> 15:30, control = mirror strike
import sys; sys.path.insert(0, sys.argv[1]); from common import *
ET = 'America/New_York'; rows = []
lean = {d['day']: d for d in days()}
for day, z in ZIPS.items():
    Z = f"{S}/data/{z}/"
    ch = pd.read_parquet(Z + 'chain_snapshots.parquet', columns=['ts_ms', 'exp', 'strike', 'oi', 'spot'])
    ch['t'] = pd.to_datetime(ch.ts_ms, unit='ms', utc=True).dt.tz_convert(ET).dt.tz_localize(None)
    ch = ch[(ch.exp.astype(str) == day) & (ch.t >= pd.Timestamp(day + ' 14:00'))]
    if ch.empty or ch.t.min() > pd.Timestamp(day + ' 14:10'): print(day, 'no 14:00 snapshot'); continue
    snap = ch[ch.ts_ms == ch.ts_ms.min()]; spot = float(snap.spot.median())
    o = snap.groupby('strike').oi.sum(); o = o[(o.index >= spot - 50) & (o.index <= spot + 50)]
    K = float(o.idxmax()); K2 = round((2 * spot - K) / 5) * 5
    sp = pd.DataFrame(lean[day]['spx'], columns=['m', 'o', 'h', 'l', 'c']).drop_duplicates('m', keep='last')
    sp.index = pd.to_datetime(sp.m, unit='ms', utc=True).dt.tz_convert(ET).dt.tz_localize(None)
    a, b = sp.c.get(pd.Timestamp(day + ' 14:00'), np.nan), sp.c.get(pd.Timestamp(day + ' 15:30'), np.nan)
    if not np.isfinite(b): print(day, 'no SPX at 15:30'); continue
    rows.append(dict(day=day, spot=a, K=K, oiK=o.max(), K2=K2, s1530=b, dK=abs(a - K) - abs(b - K), dK2=abs(a - K2) - abs(b - K2)))
R = pd.DataFrame(rows); print(R.round(1).to_string(index=False))
print(f"pin K {(R.dK>0).mean():.0%} ({(R.dK>0).sum()}/{len(R)}) mean shrink {R.dK.mean():+.1f} | mirror K' {(R.dK2>0).mean():.0%} mean {R.dK2.mean():+.1f}")
