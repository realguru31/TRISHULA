# N14 (pre-registered 30 Nov 16:51 ET): SPX vs SPY 0DTE flow divergence -> follow SPY flow, SPX 15 min
import sys; sys.path.insert(0, sys.argv[1]); from common import *
ET = 'America/New_York'; rows = []
for day, z in ZIPS.items():
    Z = f"{S}/data/{z}/"
    p = pd.read_parquet(Z + 'prints.parquet', columns=['ts_ms', 'exp', 'cp', 'size', 'aggr', 'spread_leg', 'eth', 'valid'])
    p = p[(p.exp.astype(str) == day) & p.valid.astype(bool) & ~p.spread_leg.fillna(False).astype(bool) & ~p.eth.fillna(False).astype(bool)]
    if not os.path.exists(Z + 'x_spy_prints.parquet'): continue
    y = pd.read_parquet(Z + 'x_spy_prints.parquet')
    ymd = pd.Timestamp(day).strftime('%y%m%d')
    y = y[y.sym.astype(str).str.startswith('.SPY' + ymd) & y.valid.astype(bool) & ~y.spread_leg.fillna(False).astype(bool)
          & ~y.eth.fillna(False).astype(bool) & ~y.replay.fillna(False).astype(bool)]
    def net(df):
        t = pd.to_datetime(df.ts_ms, unit='ms', utc=True).dt.tz_convert(ET).dt.tz_localize(None)
        v = np.nan_to_num(df.aggr.astype(float)) * df.cp.astype(float) * df['size'].astype(float)
        return pd.Series(v.values, index=t).resample('5min', label='right', closed='left').sum()
    a, b = net(p), net(y)
    s = pd.read_parquet(Z + 'spx1m.parquet'); s.index = pd.to_datetime(s.ts_ms, unit='ms', utc=True).dt.tz_convert(ET).dt.tz_localize(None)
    c = s.close.resample('1min').last()
    c = c[(c.index >= pd.Timestamp(day + ' 09:30')) & (c.index <= pd.Timestamp(day + ' 16:00'))]
    # spx1m stamps bar open; close of the bar that ends at T is the bar stamped T-1min
    cl = lambda T: c.get(T - pd.Timedelta('1min'), np.nan)
    drift = (c.shift(-15) - c).mean()
    for T in pd.date_range(day + ' 09:45', day + ' 15:25', freq='5min'):
        A_, B_ = a.get(T, 0), b.get(T, 0)
        if A_ == 0 or B_ == 0 or np.sign(A_) == np.sign(B_): continue
        x = np.sign(B_); mv = cl(T + pd.Timedelta('15min')) - cl(T)
        if np.isfinite(mv): rows.append(dict(day=day, T=T, dir=x, pts=mv * x, edge=mv * x - drift * x))
R = pd.DataFrame(rows); bd = R.groupby('day').edge.mean()
print(f"N14 events {len(R)} · follow-SPY pts {R.pts.mean():+.2f} · edge {R.edge.mean():+.2f} · right {(R.pts>0).mean():.0%} · days+ {(bd>0).sum()}/{len(bd)}")
print(bd.round(2).to_string())
