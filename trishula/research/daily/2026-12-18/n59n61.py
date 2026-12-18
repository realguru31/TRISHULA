"""N59-N61 (pre-registered in prereg.txt before this file was written). Lean files only; 18 Dec has none (seen, separate)."""
import json, glob, os, sys, datetime as dt
import numpy as np
S = sys.argv[1] if len(sys.argv) > 1 else os.environ['LEAN']
COST = 0.5
HOL = {dt.date(2026, 11, 26)}
def prev_td(d):
    d = d - dt.timedelta(days=1)
    while d.weekday() >= 5 or d in HOL: d -= dt.timedelta(days=1)
    return d
def etd(ms):
    return dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(hours=5)
def et(ms): return etd(ms).strftime('%H:%M')
def on(ms, day): return etd(ms).date().isoformat() == day
days = {}
for f in sorted(glob.glob(S + '/*.json')):
    d = json.load(open(f))
    bars = {et(r[0]): r[1:] for r in d['spx'] if on(r[0], d['day']) and '09:30' <= et(r[0]) <= '15:59'}
    if len(bars) == 0: print('skip (no own-day bars, 6 Nov mislabel)', d['day']); continue
    if len(bars) < 380: print('partial', d['day'], len(bars))
    rows = [r for r in d['rows'] if on(r[0], d['day'])]
    days[dt.date.fromisoformat(d['day'])] = (bars, rows)
print('days', len(days))
def c(b, t): return b[t][3] if t in b else None
def stat(name, pnl, ctrl):
    p = np.array(pnl); cc = np.array(ctrl)
    if len(p) == 0: print(name, 'n 0'); return
    print(f"{name}: n {len(p)} · hit {np.mean(p > 0):.0%} · mean {p.mean():+.1f} · sum {p.sum():+.1f} · control n {len(cc)} mean {cc.mean():+.1f}")
# N59
pn, ct, det = [], [], []
for d, (b, _) in days.items():
    if '09:31' not in b or '10:30' not in b: continue
    ct.append(c(b, '10:30') - c(b, '09:31') - COST)
    p = prev_td(d)
    if p not in days or len(days[p][0]) < 380: continue
    pb = days[p][0]; hi = max(v[1] for v in pb.values()); lo = min(v[2] for v in pb.values())
    x = (pb[max(pb)][3] - lo) / (hi - lo)
    s = 1 if x >= .85 else (-1 if x <= .15 else 0)
    if s: pn.append(s * (c(b, '10:30') - c(b, '09:31')) - COST); det.append((str(d), round(x, 2), s, round(pn[-1], 1)))
stat('N59', pn, ct); print('  ', det)
# N60
pn, ct, det = [], [], []
for d, (b, rows) in days.items():
    if '11:00' not in b or '15:50' not in b: continue
    ct.append(c(b, '15:50') - c(b, '11:00') - COST)
    N = [0.0, 0.0]
    for r in rows:
        if '09:30' <= et(r[0]) <= '10:59': N[int(r[1])] += r[2] - r[3]
    if np.sign(N[0]) != np.sign(N[1]) and abs(N[1]) >= .25 * abs(N[0]) and N[1] != 0:
        s = int(np.sign(N[1])); pn.append(s * (c(b, '15:50') - c(b, '11:00')) - COST); det.append((str(d), round(N[0]), round(N[1]), s, round(pn[-1], 1)))
stat('N60', pn, ct); print('  ', det)
# N61
pn, ct, det = [], [], []
def mins(a, z):
    t = dt.datetime(2000, 1, 1, int(a[:2]), int(a[3:]))
    while t.strftime('%H:%M') <= z: yield t.strftime('%H:%M'); t += dt.timedelta(minutes=1)
for d, (b, _) in days.items():
    orb = [b[t] for t in mins('09:30', '09:44') if t in b]
    hi = max(v[1] for v in orb); lo = min(v[2] for v in orb)
    for t in mins('09:45', '11:59'):
        if t not in b: continue
        s = 1 if b[t][3] > hi else (-1 if b[t][3] < lo else 0)
        if s:
            tx = (dt.datetime(2000, 1, 1, int(t[:2]), int(t[3:])) + dt.timedelta(minutes=60)).strftime('%H:%M')
            if tx in b:
                mv = c(b, tx) - b[t][3]; pn.append(s * mv - COST); ct.append(mv - COST); det.append((str(d), t, s, round(pn[-1], 1)))
            break
stat('N61', pn, ct); print('  ', det)
