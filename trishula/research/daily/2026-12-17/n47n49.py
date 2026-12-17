"""N47 / N48 / N49 exactly as prereg.txt (14 Dec 16:54 ET, written before this script). 14 Dec = seen, kept out of verdicts."""
import sys, datetime as dt; sys.path.insert(0, sys.argv[1]); from common import *
from money_frame import frame
SEEN = '2026-12-14'; ET = 'America/New_York'
THIN_AM = {'2026-12-04', '2026-12-07', '2026-12-11'}


def ms_of(day, hm):
    return int(pd.Timestamp(day + ' ' + hm).tz_localize(ET).value // 10**6)


def spx_bars(Z, day):
    s = pd.read_parquet(Z + 'spx1m.parquet'); s['t'] = pd.to_datetime(s.ts_ms, unit='ms', utc=True).dt.tz_convert(ET).dt.tz_localize(None)
    s = s[s.t.dt.date == dt.date.fromisoformat(day)].drop_duplicates('ts_ms', keep='last').set_index('t').sort_index()
    return s


def at(c, day, hm):
    x = c[c.index <= pd.Timestamp(day + ' ' + hm)].dropna()
    return (float(x.iloc[-1]), x.index[-1].strftime('%H:%M')) if len(x) else (np.nan, '')


def wf_split(rows, key_x, key_y, nmin_prev, name, nmin, hitmin):
    rows = sorted(rows, key=lambda r: r['day']); out = []
    for i, r in enumerate(rows):
        prev = [q for q in rows[:i]]
        if len(prev) < nmin_prev: continue
        mx = np.median([q[key_x] for q in prev]); my = np.median([q[key_y] for q in prev])
        pred = r[key_x] > mx if key_x != 'c' else r[key_x] < mx   # N48: compressed lunch (c below median) -> wide
        out.append(dict(day=r['day'], x=r[key_x], med_x=mx, y=r[key_y], med_y=my, pred='wide' if pred else 'narrow',
                        right=int(pred == (r[key_y] > my))))
    X = pd.DataFrame(out)
    if X.empty: print(name, 'no predictions'); return
    seen = X[X.day == SEEN]; X = X[X.day != SEEN]
    print(X.round(3).to_string(index=False))
    v = 'TOO FEW' if len(X) < nmin else ('PASS' if X.right.mean() >= hitmin else 'FAIL')
    print(f"{name}: n {len(X)} hit {X.right.mean():.0%} (base rate wide {(X.y > X.med_y).mean():.0%}) -> {v}")
    print('  seen 14 Dec:', seen.round(3).to_dict('records'), '\n')


# ---- N47 opening IV drift -> rest-of-day range
R47 = []
for day, z in ZIPS.items():
    Z = f"{S}/data/{z}/"
    c = pd.read_parquet(Z + 'chain_snapshots.parquet', columns=['ts_ms', 'exp', 'strike', 'cp', 'iv', 'spot']); c = c[c.exp.astype(str) == day]
    a, b = ms_of(day, '09:31'), ms_of(day, '10:00')
    t0 = c.ts_ms[c.ts_ms >= a]; t1 = c.ts_ms[c.ts_ms <= b]
    if not len(t0) or not len(t1) or t0.min() > b or t1.max() < a: print('N47', day, 'no chain 09:31-10:00'); continue
    def atm(ts):
        x = c[c.ts_ms == ts]; sp = float(x.spot.dropna().iloc[-1]); k = x.loc[(x.strike - sp).abs().idxmin(), 'strike']
        v = x[(x.strike == k)].iv.dropna(); return float(v.mean()) if len(v) else np.nan
    iv0, iv1 = atm(t0.min()), atm(t1.max())
    s = spx_bars(Z, day)
    if not len(s) or s.index.max().strftime('%H:%M') < '15:55': print('N47', day, 'bars end', s.index.max() if len(s) else None); continue
    r = s[(s.index >= pd.Timestamp(day + ' 10:00')) & (s.index <= pd.Timestamp(day + ' 15:59'))]
    R47.append(dict(day=day, iv0=iv0, iv1=iv1, dIV=iv1 - iv0, rng=float(r.high.max() - r.low.min())))
print(pd.DataFrame(R47).round(4).to_string(index=False))
wf_split([q for q in R47 if q['dIV'] == q['dIV']], 'dIV', 'rng', 4, 'N47 opening IV drift', 10, .65)

# ---- N48 lunch compression -> afternoon range (lean files)
R48 = []
for d in days():
    day = d['day']; s, _ = frame(d)
    if not len(s.c.dropna()) or s.c.dropna().index[-1].strftime('%H:%M') < '15:55': continue
    def rg(a, b):
        x = s[(s.index >= pd.Timestamp(day + ' ' + a)) & (s.index <= pd.Timestamp(day + ' ' + b))]
        return float(x.h.max() - x.l.min()) if len(x) else np.nan
    m, l, aa = rg('09:30', '11:59'), rg('12:00', '13:29'), rg('13:30', '15:59')
    if m > 0 and l == l and aa == aa: R48.append(dict(day=day, m=m, l=l, a=aa, c=l / m))
print(pd.DataFrame(R48).round(2).to_string(index=False))
wf_split(R48, 'c', 'a', 5, 'N48 lunch compression', 12, .65)

# ---- N49 0DTE volume magnet 13:00 -> 15:50
R49, C49 = [], []
for day, z in ZIPS.items():
    Z = f"{S}/data/{z}/"
    P = pd.read_parquet(Z + 'prints.parquet', columns=['ts_ms', 'exp', 'strike', 'size']); P = P[P.exp.astype(str) == day]
    P = P[(P.ts_ms >= ms_of(day, '09:30')) & (P.ts_ms < ms_of(day, '13:00'))]
    tot = float(P['size'].sum())
    s = spx_bars(Z, day); e13, t13 = at(s.close, day, '13:00'); e1550, t1550 = at(s.close, day, '15:50')
    if t13 != '13:00' or t1550 != '15:50': print('N49', day, 'bars', t13, t1550); continue
    if tot < 100000: print('N49', day, f'only {tot:.0f} 0DTE contracts 09:30-12:59 -> skipped'); continue
    k = float(P.groupby('strike')['size'].sum().idxmax()); mv = e1550 - e13
    row = dict(day=day, vol=tot, K=k, spot=e13, dist=k - e13, move=mv, thin_am=day in THIN_AM)
    C49.append(dict(day=day, long=mv, thin_am=day in THIN_AM))
    if abs(k - e13) >= 5: R49.append({**row, 'pts': mv if k > e13 else -mv})
    else: print('N49', day, f'K* {k} within 5 of spot {e13:.1f} -> no trade')
X = pd.DataFrame(R49); C = pd.DataFrame(C49)
print(X.round(2).to_string(index=False))
if len(X):
    Xs = X[X.day == SEEN]; Xv = X[(X.day != SEEN) & (~X.thin_am)]; Cv = C[(C.day != SEEN) & (~C.thin_am)]
    hit = (Xv.pts > 0).mean() if len(Xv) else np.nan; mn = Xv.pts.mean() if len(Xv) else np.nan; cm = Cv.long.mean()
    v = 'TOO FEW' if len(Xv) < 8 else ('PASS' if hit >= .6 and mn > 2 and mn > cm else 'FAIL')
    print(f"N49 volume magnet: n {len(Xv)} hit {hit:.0%} mean {mn:+.2f} | control always-long {cm:+.2f} (n {len(Cv)}) -> {v}")
    print('  thin-AM days (reported, excluded):', X[X.thin_am & (X.day != SEEN)][['day', 'pts']].round(1).to_dict('records'))
    print('  seen 14 Dec:', Xs.round(2).to_dict('records'))
