"""N68–N70 as pre-registered in prereg.txt (23 Dec). usage: python3 -I n68n70.py <this dir>"""
import sys; sys.path.insert(0, sys.argv[1]); from common import *
from scipy.stats import spearmanr
ET = 'America/New_York'
def spx_day(day, z):
    s = pd.read_parquet(f"{S}/data/{z}/spx1m.parquet"); s['m'] = (s.ts_ms // 60000) * 60000
    s = s.drop_duplicates('m', keep='last'); t = pd.to_datetime(s.m, unit='ms', utc=True).dt.tz_convert(ET)
    k = (t.dt.strftime('%Y-%m-%d') == day).values; s = s[k]; t = t[k]
    s = s.assign(mm=(t.dt.hour * 60 + t.dt.minute).values - 570)
    return s[(s.mm >= 0) & (s.mm < 390)].set_index('mm')
# ---------------- N68
print("N68 — 0DTE/1DTE ATM IV at 10:30 -> 10:30..16:00 range")
EXCL = {'2026-12-04', '2026-12-07', '2026-12-11', '2026-12-22'}
R = []
for day, z in ZIPS.items():
    if day in EXCL: continue
    sp = spx_day(day, z)
    if sp.index.max() < 389 or 60 not in sp.index: continue
    C = pd.read_parquet(f"{S}/data/{z}/chain_snapshots.parquet", columns=['ts_ms', 'exp', 'strike', 'cp', 'bid', 'ask', 'iv', 'spot'])
    t = pd.to_datetime(C.ts_ms, unit='ms', utc=True).dt.tz_convert(ET); C['mm'] = (t.dt.hour * 60 + t.dt.minute + t.dt.second / 60).values - 570
    C = C[(t.dt.strftime('%Y-%m-%d') == day).values]
    W = C[(C.mm <= 60) & (C.mm > 50)]
    if not len(W): print(day, 'no snapshot 10:20-10:30'); continue
    g = W[W.ts_ms == W.ts_ms.max()]; g = g[(g.bid > 0) & (g.ask > 0) & g.iv.notna() & (g.iv > 0)]
    exps = sorted(g.exp.astype(str).unique());
    if day not in exps or len(exps) < 2: print(day, 'expiries', exps); continue
    e1 = [e for e in exps if e > day][0]
    spot = float(g.spot.dropna().iloc[-1])
    def ok(e):
        q = g[g.exp.astype(str) == e]; n = q.groupby('strike').cp.nunique(); return set(n[n == 2].index)
    ks = sorted(ok(day) & ok(e1), key=lambda k: abs(k - spot))
    if not ks: print(day, 'no common strike'); continue
    k = ks[0]
    iv = lambda e: g[(g.exp.astype(str) == e) & (g.strike == k)].iv.mean()
    a = sp.loc[60:]; R.append(dict(day=day, k=k, iv0=iv(day), iv1=iv(e1), e1=e1, r=iv(day) / iv(e1), rng=a.high.max() - a.low.min()))
D = pd.DataFrame(R).sort_values('day').reset_index(drop=True)
calls = []
for i, row in D.iterrows():
    E = D.iloc[:i]
    if len(E) < 4: continue
    mr, mR = E.r.median(), E.rng.median(); call = 'WIDE' if row.r > mr else ('NARROW' if row.r < mr else None)
    if call is None: continue
    right = (row.rng > mR) if call == 'WIDE' else (row.rng < mR)
    calls.append(dict(day=row.day, r=row.r, med_r=mr, rng=row.rng, med_R=mR, call=call, right=right, wide_day=row.rng > mR))
Cl = pd.DataFrame(calls)
print(D.round(3).to_string(index=False)); print(Cl.round(3).to_string(index=False))
rho = spearmanr(Cl.r - Cl.med_r, Cl.rng - Cl.med_R)
print(f"N68: calls {len(Cl)} · hit {Cl.right.mean():.0%} ({int(Cl.right.sum())}/{len(Cl)}) · always-WIDE control {Cl.wide_day.mean():.0%} · "
      f"rho {rho[0]:+.2f} p {rho[1]:.2f} -> {'PASS' if len(Cl) >= 12 and Cl.right.mean() >= .65 else ('TOO FEW' if len(Cl) < 12 else 'FAIL')}")
# ---------------- flow days
sys.path.insert(0, S + '/app/trishula')
SEED = S + '/app/trishula/core/data/flow_days.parquet'; SEEDS = S + '/app/trishula/core/data/flow_days_spx.parquet'
P = pd.read_parquet(SEED); PS = pd.read_parquet(SEEDS)
FD = {}
for day, g in P.groupby('day'):
    s = PS[PS.day == day].sort_values('m'); px = np.full(390, np.nan); px[s.m.values.astype(int)] = s.c.values
    FD[day] = (g.drop(columns=['day']).reset_index(drop=True), px, False)
for f in sorted(glob.glob(S + '/state/flowdays/*.json')):
    j = json.load(open(f)); d = j['day']
    if d in FD: continue
    FD[d] = (pd.DataFrame(j['p'], columns=['sec', 'strike', 'cp', 'prem', 'dir']), np.array([np.nan if v is None else v for v in j['spx']], float), bool(j.get('thin')))
print("\nflow days:", {d: (len(v[0]), 'thin' if v[2] else '') for d, v in FD.items()})
# ---------------- N69
T69 = []
for day, (p, px, thin) in sorted(FD.items()):
    if thin: continue
    m = np.minimum((p.sec.values // 60).astype(int), 389); G = np.bincount(m, weights=p.prem.values, minlength=390)
    last = -999
    for mm in range(30, 330):
        if mm - last < 30 or not np.isfinite(px[mm]) or not np.isfinite(px[mm + 30]): continue
        if G[mm] < np.percentile(G[:mm], 99) or G[mm] <= 0: continue
        hi, lo = np.nanmax(px[:mm + 1]), np.nanmin(px[:mm + 1])
        side = -1 if px[mm] >= hi - 2 else (1 if px[mm] <= lo + 2 else 0)
        if not side: continue
        T69.append(dict(day=day, m=mm, t=f"{(570 + mm) // 60}:{(570 + mm) % 60:02d}", G=round(G[mm] / 1e6, 2), side=side,
                        pts=side * (px[mm + 30] - px[mm]), long=px[mm + 30] - px[mm])); last = mm
T = pd.DataFrame(T69); print("\nN69 trades"); print(T.round(1).to_string(index=False))
if len(T):
    print(f"N69: trades {len(T)} on {T.day.nunique()} days · hit {(T.pts > 0).mean():.0%} · mean {T.pts.mean():+.2f} · sum {T.pts.sum():+.1f} · "
          f"always-long {T.long.mean():+.2f} · shorts {int((T.side < 0).sum())} {T[T.side < 0].pts.mean():+.2f} · longs {int((T.side > 0).sum())} "
          f"{T[T.side > 0].pts.mean():+.2f} -> {'PASS' if len(T) >= 15 and (T.pts > 0).mean() >= .6 and T.pts.mean() > 2 else ('TOO FEW' if len(T) < 15 else 'FAIL')}")
# ---------------- N70
T70 = []
for day, (p, px, thin) in sorted(FD.items()):
    if thin: continue
    q = p[(p.sec >= 15 * 60) & (p.sec < 120 * 60)]
    if not len(q): continue
    b = q.loc[q.prem.idxmax()]; mm = int(b.sec // 60)
    if not (np.isfinite(px[mm]) and np.isfinite(px[mm + 60])): continue
    T70.append(dict(day=day, t=f"{(570 + mm) // 60}:{(570 + mm) % 60:02d}", strike=b.strike, cp=int(b.cp), prem=round(b.prem / 1e6, 2), side=int(b.dir),
                    pts=b.dir * (px[mm + 60] - px[mm]), long=px[mm + 60] - px[mm],
                    pts120=b.dir * (px[min(mm + 120, 389)] - px[mm])))
T = pd.DataFrame(T70); print("\nN70 trades"); print(T.round(1).to_string(index=False))
print(f"N70: days {len(T)} · hit {(T.pts > 0).mean():.0%} · mean {T.pts.mean():+.2f} · always-long {T.long.mean():+.2f} · (120 min, not registered: "
      f"{T.pts120.mean():+.2f}, hit {(T.pts120 > 0).mean():.0%}) -> {'PASS' if len(T) >= 12 and (T.pts > 0).mean() >= .6 and T.pts.mean() > 3 else ('TOO FEW' if len(T) < 12 else 'FAIL')}")
