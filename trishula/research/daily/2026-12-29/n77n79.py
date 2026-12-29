"""N77 / N78 / N79 exactly as prereg.txt (committed 1ca118204 before this script). usage: python3 -I n77n79.py <dir>"""
import sys, numpy as np, pandas as pd
d = sys.argv[1]; ET = 'America/New_York'
def load(f):
    x = pd.read_csv(f'{d}/{f}'); x['t'] = pd.to_datetime(x.date, utc=True).dt.tz_convert(ET); return x.dropna(subset=['close'])
S = load('spx5m_yahoo.csv'); S['day'] = S.t.dt.strftime('%Y-%m-%d'); S['hm'] = S.t.dt.strftime('%H:%M')
S = S[(S.hm >= '09:30') & (S.hm <= '15:55')]
E = load('es5m_yahoo.csv').set_index('t').sort_index()
days = []
for day, g in S.groupby('day'):
    g = g.set_index('hm')
    if g.index.max() < '15:55' or g.index.min() > '09:30' or len(g) < 70: print('skip (half / short)', day, len(g)); continue
    days.append((day, g))
print('full sessions', len(days), days[0][0], '->', days[-1][0])
TODAY = '2026-12-29'
def touch_trades(g, H, L):
    out = []; o = g.open.iloc[0]; win = g[(g.index >= '09:45') & (g.index <= '15:00')]; idx = list(g.index)
    for side, lvl, cond in ((-1, H, lambda r: r.high >= H), (1, L, lambda r: r.low <= L)):
        if not (L < o < H): continue
        for hm, r in win.iterrows():
            if cond(r):
                i = idx.index(hm)
                if i + 6 < len(idx): out.append(dict(hm=hm, side=side, entry=r.close, exit=g.close.iloc[i + 6]))
                break
    return out
R77, R78, R79 = [], [], []
for k in range(1, len(days)):
    day, g = days[k]; p = days[k - 1][1]; PDH, PDL = p.high.max(), p.low.min()
    for t in touch_trades(g, PDH, PDL): R77.append(dict(day=day, **t))
    # N78
    t0 = pd.Timestamp(days[k - 1][0] + ' 18:00', tz=ET); t1 = pd.Timestamp(day + ' 09:25', tz=ET)
    on = E[(E.index >= t0) & (E.index <= t1)]
    if len(on) >= 150 and on.index.max() == t1:
        b = on.close.iloc[-1] - g.open.iloc[0]
        for t in touch_trades(g, on.high.max() - b, on.low.min() - b): R78.append(dict(day=day, basis=b, onr=on.high.max() - on.low.min(), **t))
    else: print('N78 skip', day, 'ES bars', len(on))
    o, c = g.open.iloc[0], g.close.loc['15:55']; rng = g.high.max() - g.low.min()
    R79.append(dict(day=day, outside=(o > PDH) or (o < PDL), Y=abs(c - o) / rng))
def report(name, R):
    X = pd.DataFrame(R); X['pts'] = X.side * (X.exit - X.entry); X['long'] = X.exit - X.entry
    I = X[X.day < TODAY]; T = X[X.day == TODAY]
    print(f"\n{name}: in-sample n {len(I)} on {I.day.nunique()} days · hit {(I.pts > 0).mean():.0%} · mean {I.pts.mean():+.2f} · sum {I.pts.sum():+.1f}"
          f" · break side {-I.pts.mean():+.2f} · always-long same windows {I.long.mean():+.2f}")
    for s, lab in ((-1, 'short at high'), (1, 'long at low')):
        q = I[I.side == s]; print(f"   {lab}: n {len(q)} hit {(q.pts > 0).mean():.0%} mean {q.pts.mean():+.2f}")
    h = (I.pts > 0).mean(); ok = len(I) >= 20 and h >= .55 and I.pts.mean() > 1 and I.pts.mean() > I.long.mean()
    print('   VERDICT', 'PASS' if ok else 'FAIL', '| 29 Dec (not in verdict):', T[['hm', 'side', 'entry', 'exit', 'pts']].round(2).to_dict('records'))
    return X
X77 = report('N77 PDH/PDL first touch fade', R77); X78 = report('N78 ES overnight H/L first touch fade', R78)
print('   N78 basis range', round(X78.basis.min(), 1), round(X78.basis.max(), 1))
Y = pd.DataFrame(R79); calls = []
for i in range(10, len(Y)):
    r = Y.iloc[i]; med = Y.Y.iloc[:i].median()
    if r.day == TODAY: print('N79 29 Dec (not in verdict): outside', r.outside, 'Y %.2f vs median %.2f' % (r.Y, med)); continue
    calls.append(dict(day=r.day, outside=r.outside, hit=(r.Y > med) == r.outside, Y=r.Y))
C = pd.DataFrame(calls); I = Y[Y.day < TODAY]
diff = I[I.outside].Y.mean() - I[~I.outside].Y.mean(); rng = np.random.default_rng(29)
perm = np.mean([(lambda s: I.Y[s].mean() - I.Y[~s].mean())(rng.permutation(I.outside.values)) >= diff for _ in range(2000)])
print(f"\nN79: called days {len(C)} · hit {C.hit.mean():.0%} (outside {C[C.outside].hit.mean():.0%} n {C.outside.sum()}, inside {C[~C.outside].hit.mean():.0%} n {(~C.outside).sum()})"
      f" · mean Y outside {I[I.outside].Y.mean():.2f} (n {I.outside.sum()}) vs inside {I[~I.outside].Y.mean():.2f} · perm p {perm:.3f}")
print('   VERDICT', 'PASS' if len(C) >= 20 and C.hit.mean() >= .6 and perm < .10 else 'FAIL')
