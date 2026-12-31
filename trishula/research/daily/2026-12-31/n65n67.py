"""N65 / N66 / N67 exactly as prereg.txt (22 Dec, written before this script). usage: python3 n65n67.py <this dir>"""
import sys; sys.path.insert(0, sys.argv[1]); from common import *
from core import flowview as FV
src = open(sys.argv[1] + '/money.py').read()
exec(src.split('def frame(d):')[0].split('rng = np.random')[0])
exec('def frame(d):' + src.split('def frame(d):')[1].split('\nds = days()')[0])
pd.set_option('display.width', 200)
# ---------------- N65
def load_state(day):
    j = json.load(open(f"{S}/state/flowdays/{day}.json"))
    p = pd.DataFrame(j["p"], columns=["sec", "strike", "cp", "prem", "dir"])
    return p, np.array([np.nan if v is None else v for v in j["spx"]], float), j.get("thin")
seed = sorted(pd.read_parquet(FV.SEED, columns=["day"])["day"].unique())
state = sorted(os.path.basename(f)[:-5] for f in glob.glob(S + "/state/flowdays/*.json"))
SH, CNT, rows = {}, {}, []
for day in sorted(set(seed) | set(state)):
    if day in state: p, px, thin = load_state(day)
    else: (p, px), thin = FV.load_day(day), False
    px = pd.Series(px).ffill().values
    w = p[(p.sec >= 1800) & (p.sec < 9000)]          # 10:00-11:59
    n = len(w); share = (w['dir'] > 0).mean() if n else np.nan
    pc = list(CNT.values()); thinam = len(pc) >= 3 and n < 0.3 * np.median(pc)
    pri = list(SH.values())
    if len(pri) >= 5 and not thinam and np.isfinite(share):
        sig = share - np.median(pri); mv = px[380] - px[150]      # 12:00 -> 15:50
        if abs(sig) >= 0.05:
            rows.append(dict(day=day, n=n, share=round(share, 3), sig=round(sig, 3), side=int(np.sign(sig)), mv=round(mv, 1), pts=round(np.sign(sig) * mv - .5, 1)))
        else: rows.append(dict(day=day, n=n, share=round(share, 3), sig=round(sig, 3), side=0, mv=round(mv, 1), pts=np.nan))
    if not thinam and np.isfinite(share): SH[day] = share; CNT[day] = n
    elif thinam: rows.append(dict(day=day, n=n, share=round(share, 3), sig=np.nan, side=0, mv=np.nan, pts=np.nan, note='thin morning'))
A = pd.DataFrame(rows); print('N65'); print(A.to_string(index=False))
t = A[A.side != 0]; ctrl = A[A.side != 0].mv - .5
print(f"N65: n {len(t)} hit {(t.pts > 0).mean():.0%} mean {t.pts.mean():+.2f} vs always-long {ctrl.mean():+.2f}")
# ---------------- N66
ET = 'America/New_York'; rows = []; D_, R_ = [], []
for day, z in ZIPS.items():
    Z = f"{S}/data/{z}/"
    c = pd.read_parquet(Z + 'chain_snapshots.parquet', columns=['ts_ms', 'exp', 'strike', 'cp', 'bid', 'ask', 'iv', 'spot'])
    c = c[(c.exp.astype(str) == day) & (c.bid > 0) & (c.ask > 0) & c.iv.notna()]
    s = pd.read_parquet(Z + 'spx1m.parquet'); s['t'] = pd.to_datetime(s.ts_ms, unit='ms', utc=True).dt.tz_convert(ET)
    s = s[s.t.dt.strftime('%Y-%m-%d') == day].set_index(s.t.dt.strftime('%H:%M')[s.t.dt.strftime('%Y-%m-%d') == day])
    def iv_at(hm):
        tgt = pd.Timestamp(f"{day} {hm}", tz=ET).value // 10**6
        ts = c.ts_ms.unique(); 
        if not len(ts): return np.nan
        k = ts[np.argmin(np.abs(ts - tgt))]
        if abs(k - tgt) > 180000: return np.nan
        g = c[c.ts_ms == k]; sp = g.spot.median()
        kk = g.strike.iloc[np.argmin(np.abs(g.strike.values - sp))]
        return g[g.strike == kk].iv.mean()
    a, b = iv_at('12:00'), iv_at('13:00')
    aft = s[(s.index >= '13:00') & (s.index <= '15:59')]
    full = len(aft) and aft.index[-1] >= '15:59'
    if not (np.isfinite(a) and np.isfinite(b) and full): rows.append(dict(day=day, d=np.nan, note='no chain/full PM')); continue
    d = b - a; rg = aft.high.max() - aft.low.min()
    if len(D_) >= 5:
        call = 1 if d > np.median(D_) else -1; med = np.median(R_)
        rows.append(dict(day=day, d=round(d, 4), call=call, rg=round(rg, 1), med=round(med, 1), right=(rg - med) * call > 0))
    else: rows.append(dict(day=day, d=round(d, 4), rg=round(rg, 1), note='warm-up'))
    D_.append(d); R_.append(rg)
B = pd.DataFrame(rows); print('\nN66'); print(B.to_string(index=False))
t = B[B.get('call').notna()] if 'call' in B else B.iloc[0:0]
print(f"N66: n {len(t)} hit {t.right.astype(bool).mean():.0%}  (above calls {(t.call>0).sum()}, below {(t.call<0).sum()})")
# ---------------- N67
rows = []
for d in days():
    day = d['day']; s, r = frame(d); tt = s.index.strftime('%H:%M')
    if '15:00' not in set(tt) or '11:30' not in set(tt): continue
    c = s.c; w = c[(tt >= '11:30') & (tt <= '12:59')]; ret = w.diff().dropna()
    a = ret.autocorr(1); m0 = c[tt == '13:00'].iloc[0] - c[tt == '11:30'].iloc[0]
    side = np.sign(m0) * (1 if a > 0 else -1); mv = c[tt == '15:00'].iloc[0] - c[tt == '13:00'].iloc[0]
    rows.append(dict(day=day, ac=round(a, 3), reg='trend' if a > 0 else 'revert', m0=round(m0, 1), side=int(side), mv=round(mv, 1), pts=round(side * mv - .5, 1), ctrl=round(mv - .5, 1)))
C = pd.DataFrame(rows); print('\nN67'); print(C.to_string(index=False))
print(f"N67: n {len(C)} hit {(C.pts > 0).mean():.0%} mean {C.pts.mean():+.2f} vs always-long {C.ctrl.mean():+.2f} · trend n {(C.reg=='trend').sum()} mean {C[C.reg=='trend'].pts.mean():+.2f} · revert n {(C.reg=='revert').sum()} mean {C[C.reg=='revert'].pts.mean():+.2f}")
