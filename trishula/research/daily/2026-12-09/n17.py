"""N17 (prereg 1 Dec): SPX BB disconnect, tradable — buy 0DTE ATM straddle at ask on z<-2, sell at bid +60 min; mirror on z>+2."""
import sys; sys.path.insert(0, sys.argv[1]); from common import *
ET = 'America/New_York'
H = json.load(open(sys.argv[2]))
def episodes(day):
    s = pd.DataFrame([r[:9] for r in H['series'][day]]); s.columns = ['t','spot','src','ck','cb','ca','pk','pb','pa']
    s['t'] = pd.to_datetime(s.t); s = s[(s.t >= pd.Timestamp(day+' 09:30')) & (s.t <= pd.Timestamp(day+' 16:00'))]
    s['w'] = s.ck - s.pk; w = s.set_index('t').w.resample('1min').last().ffill()
    sd = pd.DataFrame(H['strad'][day], columns=['t','k','strad']); sd['t'] = pd.to_datetime(sd.t)
    sd = sd[(sd.t >= pd.Timestamp(day+' 09:30')) & (sd.t <= pd.Timestamp(day+' 16:00')) & (sd.strad > 0)].set_index('t').strad
    m = pd.DataFrame({'w': w, 's': sd}).dropna(); m = m[m.w > 0]
    m['r'] = m.w/m.s; ro = m.r.rolling(30, min_periods=10); m['z'] = (m.r-ro.mean())/ro.std()
    last = {1: None, -1: None}; ev = []
    for t, z in m.z.items():
        if z == z and abs(z) > 2:
            sg = int(np.sign(z))
            if last[sg] is None or (t-last[sg]) >= pd.Timedelta('30min'): ev.append((t, sg)); last[sg] = t
    return ev
def chain(day, z):
    c = pd.read_parquet(f"{S}/data/{z}/chain_snapshots.parquet", columns=['ts_ms','exp','strike','cp','bid','ask','spot'])
    c = c[c.exp.astype(str) == day].copy(); c['t'] = pd.to_datetime(c.ts_ms, unit='ms', utc=True).dt.tz_convert(ET).dt.tz_localize(None)
    return c
def snap(c, t):
    ts = c.t[c.t >= t]
    if not len(ts) or ts.min() - t > pd.Timedelta('3min'): return None
    return c[c.t == ts.min()]
def trade(c, t, side):
    a = snap(c, t)
    if a is None or a.spot.dropna().empty: return np.nan
    k = round(float(a.spot.dropna().iloc[-1]) / 5) * 5
    te = t + pd.Timedelta('60min')
    if te.time() > pd.Timestamp('15:55').time(): return np.nan
    b = snap(c, te)
    if b is None: return np.nan
    def q(df, col):
        x = df[(df.strike == k)]; 
        if len(x) < 2 or x[col].isna().any() or (x[col] <= 0).any(): return np.nan
        return float(x.groupby('cp')[col].last().sum())
    if side > 0: return q(b, 'bid') - q(a, 'ask')          # buy straddle
    return q(a, 'bid') - q(b, 'ask')                       # sell straddle
rows = []; ctl = {}
for day, z in ZIPS.items():
    if day not in H['series'] or day not in H['strad']: continue
    c = chain(day, z)
    if c.empty: continue
    base_t = [pd.Timestamp(day+' 10:00') + pd.Timedelta(minutes=5*i) for i in range(60)]
    for side in (1, -1):
        v = [trade(c, t, side) for t in base_t]; ctl[(day, side)] = np.nanmean(v) if np.isfinite(v).any() else np.nan
    for t, sg in episodes(day):
        side = 1 if sg < 0 else -1
        p = trade(c, t, side)
        rows.append(dict(day=day, t=t.time(), z=sg, side=side, pnl=p, ctl=ctl[(day, side)]))
R = pd.DataFrame(rows).dropna(subset=['pnl']); R['edge'] = R.pnl - R.ctl
pd.set_option('display.width', 200); print(R.round(2).to_string(index=False))
for side, nm in ((1, 'BUY straddle on z<-2 (cheap width)'), (-1, 'SELL straddle on z>+2 (mirror)')):
    g = R[R.side == side]
    if not len(g): print(nm, 'none'); continue
    d = g.groupby('day').edge.mean()
    print(f"{nm}: n {len(g)} pnl {g.pnl.mean():+.2f} ctl {g.ctl.mean():+.2f} edge pooled {g.edge.mean():+.2f} days+ {(d>0).sum()}/{len(d)}")
print('control by day:', {k: round(v, 2) for k, v in ctl.items()})
