"""N38 / N39 / N40 exactly as prereg.txt (9 Dec 16:52 ET, written before this script) + forward N37(b), N33, plus F3 echo."""
import sys, re; sys.path.insert(0, sys.argv[1]); from common import *
from money_frame import frame
src = open(sys.argv[1] + '/money.py').read()
PC = eval(re.search(r"PC = (\{.*?\})", src, re.S).group(1))
def at(c, day, hm):
    x = c[c.index <= pd.Timestamp(day + ' ' + hm)].dropna(); return x.iloc[-1], x.index[-1].strftime('%H:%M')
def verdict(name, X, nmin, hitmin, thr):
    if not len(X): print(name, 'no trades'); return
    hit = (X.pts > 0).mean(); mn = X.pts.mean()
    v = 'TOO FEW' if len(X) < nmin else ('PASS' if hit >= hitmin and mn > thr else 'FAIL')
    print(X.round(2).to_string(index=False)); print(f"{name}: n {len(X)} hit {hit:.0%} mean {mn:+.2f} -> {v}\n")
R38, C38, R39, R40, R37, R33, sk = [], [], [], [], [], [], []
for d in days():
    day = d['day']; s, r = frame(d); c = s.c; net = r.sb - r.sr; T = lambda hm: pd.Timestamp(day + ' ' + hm)
    last = c.dropna().index[-1].strftime('%H:%M'); o = s.o.dropna().iloc[0]
    e10, t10 = at(c, day, '10:00'); e11, t11 = at(c, day, '11:00'); e12, t12 = at(c, day, '12:00'); e13, t13 = at(c, day, '13:00')
    e14, t14 = at(c, day, '14:00')
    if t10 == '10:00' and t12 == '12:00' and t14 == '14:00':
        dd = np.sign(e12 - e10); R40.append(dict(day=day, am=e12 - e10, move=e14 - e12, pts=dd * (e14 - e12), long=e14 - e12))
    if t11 == '11:00' and t13 == '13:00':
        P = e11 - o; M = net[net.index < T('11:00')].sum()
        if np.sign(P) == np.sign(M): R33.append(dict(day=day, P=P, M=M, move=e13 - e11, pts=np.sign(P) * (e13 - e11)))
    if last < '15:59': sk.append((day, 'ends ' + last)); continue
    e1530, _ = at(c, day, '15:30'); ec = c.dropna().iloc[-1]; mv = ec - e1530
    pre = s[s.index < T('15:30')]; lo, hi = pre.l.min(), pre.h.max(); x = (e1530 - lo) / (hi - lo)
    C38.append(dict(day=day, long=mv))
    if x <= .15: R38.append(dict(day=day, x=x, move=mv, pts=mv))
    elif x >= .85: R38.append(dict(day=day, x=x, move=mv, pts=-mv))
    M = net[(net.index >= T('14:30')) & (net.index < T('15:30'))].sum()
    R39.append(dict(day=day, M=M, move=mv, pts=np.sign(M) * mv, fade=-np.sign(M) * mv, long=mv))
    pc = PC.get(day)
    if pc is not None and t10 == '10:00':
        R37.append(dict(day=day, r10=e10 - pc, move=mv, pts=-np.sign(e10 - pc) * mv))
print('skipped', sk)
C = pd.DataFrame(C38); print('control always long 15:30->close: n', len(C), 'mean %+.2f hit %.0f%%' % (C.long.mean(), (C.long > 0).mean() * 100))
verdict('N38 late-day extreme reversal', pd.DataFrame(R38), 8, .65, 3)
X = pd.DataFrame(R39); verdict('N39 last-hour money -> close (follow)', X[['day', 'M', 'move', 'pts']], 15, .60, 2)
print(f"  (not registered) fade: mean {X.fade.mean():+.2f} hit {(X.fade > 0).mean():.0%}")
X = pd.DataFrame(R40); verdict('N40 lunchtime continuation 12->14', X[['day', 'am', 'move', 'pts']], 15, .60, 2)
print(f"  control always long 12->14: mean {X.long.mean():+.2f} hit {(X.long > 0).mean():.0%}")
X = pd.DataFrame(R37); F = X[X.day >= '2026-12-09']
print('N37 in-sample (before 9 Dec, not counted): n', len(X) - len(F), 'hit %.0f%%' % ((X[X.day < '2026-12-09'].pts > 0).mean() * 100))
print('N37(b) FORWARD:'); print(F.round(2).to_string(index=False)); print(f"  forward n {len(F)} hit {(F.pts > 0).mean():.0%} mean {F.pts.mean():+.2f}")
X = pd.DataFrame(R33); F = X[X.day >= '2026-12-08']; print('N33 FORWARD:'); print(F.round(1).to_string(index=False))
