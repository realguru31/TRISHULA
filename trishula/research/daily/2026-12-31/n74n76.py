"""N74 / N75 / N76 exactly as prereg.txt (28 Dec, committed d32be45fc before this script). usage: python3 n74n76.py <this dir>"""
import sys; sys.path.insert(0, sys.argv[1]); from common import *
from scipy.stats import spearmanr
ET = 'America/New_York'
HALF = {'2026-12-24'}
NOCHAIN = {'2026-12-04', '2026-12-07', '2026-12-11', '2026-12-22'}

def et(df):
    df = df.copy(); df['t'] = pd.to_datetime(df.ts_ms, unit='ms', utc=True).dt.tz_convert(ET).dt.tz_localize(None); return df

es, spx = [], []
for day, z in ZIPS.items():
    Z = f"{S}/data/{z}/"
    es.append(et(pd.read_parquet(Z + 'es1m.parquet'))); spx.append(et(pd.read_parquet(Z + 'spx1m.parquet')))
ES = pd.concat(es).drop_duplicates('t', keep='last').set_index('t').sort_index()
SP = pd.concat(spx).drop_duplicates('t', keep='last').set_index('t').sort_index()
SP = SP[(SP.index.time >= pd.Timestamp('09:30').time()) & (SP.index.time < pd.Timestamp('16:00').time())]
sessions = sorted({d.strftime('%Y-%m-%d') for d in SP.index.normalize().unique() if (SP.index.normalize() == d).sum() >= 150})
def prev_session(day):
    p = [s for s in sessions if s < day]; return p[-1] if p else None
def sday(day):
    return SP[SP.index.normalize() == pd.Timestamp(day)]
def at(s, day, hm):
    t = pd.Timestamp(day + ' ' + hm); x = s[s.index <= t]
    return float(x.close.iloc[-1]) if len(x) and (t - x.index[-1]) <= pd.Timedelta('3min') else np.nan
def overnight(day):
    p = prev_session(day)
    if p is None: return None
    a, b = pd.Timestamp(p + ' 18:00'), pd.Timestamp(day + ' 09:29')
    w = ES[(ES.index >= a) & (ES.index <= b)]
    # expected minutes: CME Globex closes 17:00-18:00 daily; holiday gaps make "expected" = minutes the market was open.
    # rule as registered: >= 70 % of minutes in the window present (window length counts only 18:00-17:00 trading hours).
    full = pd.date_range(a, b, freq='1min'); full = full[~((full.hour == 17))]
    # weekend/holiday: ES closed Fri 17:00 -> Sun 18:00 and on full holidays; drop Sat and Sun before 18:00 and 25 Dec
    full = full[~((full.dayofweek == 5) | ((full.dayofweek == 6) & (full.hour < 18)) | ((full.dayofweek == 4) & (full.hour >= 17)))]
    full = full[~((full.month == 12) & (full.day == 25)) & ~((full.month == 11) & (full.day == 26) & (full.hour >= 13))]
    cov = len(w) / max(len(full), 1)
    return dict(prev=p, cov=cov, onr=float(w.high.max() - w.low.min()) if len(w) else np.nan,
                on=float(w.close.iloc[-1] - w.close.iloc[0]) if len(w) else np.nan, t0=w.index[0] if len(w) else None)

# ---------- N74
rows = []
for day in ZIPS:
    if day in HALF: continue
    s = sday(day); o = overnight(day)
    if len(s) < 380 or o is None: continue
    ps = sday(o['prev']); prevr = float(ps.high.max() - ps.low.min()) if len(ps) >= 380 else np.nan
    late = s[s.index.time >= pd.Timestamp('10:00').time()]
    rows.append(dict(day=day, cov=round(o['cov'], 2), onr=o['onr'], rthr=float(s.high.max() - s.low.min()),
                     r10=float(late.high.max() - late.low.min()), prevr=prevr))
R = pd.DataFrame(rows); print('N74 rows (coverage shown; < 0.70 skipped)'); print(R.round(2).to_string(index=False))
K = R[R['cov'] >= 0.70].dropna(subset=['onr', 'rthr'])
rho = spearmanr(K.onr, K.rthr)[0]; rng = np.random.default_rng(0)
null = np.array([spearmanr(rng.permutation(K.onr.values), K.rthr)[0] for _ in range(2000)]); p = (null >= rho).mean()
KP = K.dropna(subset=['prevr']); rho_prev = spearmanr(KP.prevr, KP.rthr)[0]; rho_on_same = spearmanr(KP.onr, KP.rthr)[0]
print(f"N74: n {len(K)} rho(ONR, RTHR) {rho:+.2f} perm p {p:.3f} | same days n {len(KP)}: rho(ONR) {rho_on_same:+.2f} vs rho(prev range) {rho_prev:+.2f}")
print(f"  printed: rho(ONR, 10:00-16:00 range) {spearmanr(K.onr, K.r10)[0]:+.2f}")
ok = len(K) >= 12 and rho >= .40 and p < .05 and rho_on_same > rho_prev
print('  N74', 'PASS' if ok else 'FAIL')

# ---------- N75
def atm_iv(c, ms):
    x = c[(c.ts_ms <= ms) & (c.ts_ms >= ms - 600000)]
    if x.empty: return np.nan
    x = x[x.ts_ms == x.ts_ms.max()]
    sp = x.spot.dropna()
    if sp.empty: return np.nan
    k = x.strike.iloc[(x.strike - sp.iloc[-1]).abs().argsort().iloc[0]]
    v = x[(x.strike == k) & (x.iv > 0)].iv
    return float(v.mean()) if len(v) else np.nan
iv = []
for day, z in ZIPS.items():
    if day in NOCHAIN: continue
    c = pd.read_parquet(f"{S}/data/{z}/chain_snapshots.parquet", columns=['ts_ms', 'exp', 'strike', 'cp', 'iv', 'spot'])
    c = c[c.exp.astype(str) == day]
    ms = lambda hm: int(pd.Timestamp(day + ' ' + hm).tz_localize(ET).value // 10**6)
    a, b = atm_iv(c, ms('09:45')), atm_iv(c, ms('11:00'))
    s = sday(day); iv.append(dict(day=day, iv945=a, iv11=b, dIV=b - a, s11=at(s, day, '11:00'), s15=at(s, day, '15:00')))
V = pd.DataFrame(iv); out = []
for i, r in V.iterrows():
    prev = V[(V.day < r.day)].dIV.dropna()
    rel = r.dIV - prev.median() if len(prev) >= 5 else np.nan
    side = -1 if rel >= .005 else (1 if rel <= -.005 else 0)
    mv = r.s15 - r.s11
    out.append(dict(day=r.day, dIV=r.dIV, rel=rel, side=side, move=mv, pts=side * mv if side else np.nan, half=r.day in HALF))
O = pd.DataFrame(out); print('\nN75'); print(O.round(4).to_string(index=False))
T = O[(O.side != 0) & ~O.half & O.pts.notna()]
print(f"N75: n {len(T)} hit {(T.pts > 0).mean():.0%} mean {T.pts.mean():+.2f} | always-long same windows {T.move.mean():+.2f}")
print('  N75', 'PASS' if len(T) >= 8 and (T.pts > 0).mean() >= .60 and T.pts.mean() > T.move.mean() else 'FAIL')

# ---------- N76
r76, dis = [], []
for day in ZIPS:
    s = sday(day); o = overnight(day)
    if o is None or o['cov'] < .70 or len(s) < 150: continue
    op = float(s.open.iloc[0]); o30 = at(s, day, '10:00') - op; mv = at(s, day, '12:00') - at(s, day, '10:00')
    d = dict(day=day, on=o['on'], o30=o30, move=mv)
    if abs(o['on']) >= 5 and abs(o30) >= 5:
        (r76 if np.sign(o['on']) == np.sign(o30) else dis).append(dict(d, pts=np.sign(o30) * mv))
A = pd.DataFrame(r76); print('\nN76 agree days'); print(A.round(1).to_string(index=False))
print(f"N76: n {len(A)} hit {(A.pts > 0).mean():.0%} mean {A.pts.mean():+.2f} | always-long same windows {A.move.mean():+.2f}")
print('  N76', 'PASS' if len(A) >= 8 and (A.pts > 0).mean() >= .60 and A.pts.mean() > A.move.mean() else 'FAIL')
D = pd.DataFrame(dis)
if len(D): print(f"  printed: disagree days following O30: n {len(D)} hit {(D.pts > 0).mean():.0%} mean {D.pts.mean():+.2f}")
