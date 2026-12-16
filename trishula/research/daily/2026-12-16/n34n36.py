"""N34 (gap fill by 11:00 -> follow fill 11:00..15:50), N35 (first-hour gross money -> rest-of-day range, walk-forward),
N36 (prev close->10:00 sign -> 15:30..15:59). Rules exactly as prereg.txt (8 Dec 16:50 ET, written before this script).
Also N33 forward (11:00 P/M agree -> follow price 11-13), first scored day 8 Dec, and the N33 in-sample table for reference."""
import sys, re; sys.path.insert(0, sys.argv[1]); from common import *
from money_frame import frame
src = open(sys.argv[1] + '/money.py').read()
PC = eval(re.search(r"PC = (\{.*?\})", src, re.S).group(1))
def at(c, day, hm):
    x = c[c.index <= pd.Timestamp(day + ' ' + hm)].dropna(); return x.iloc[-1], x.index[-1].strftime('%H:%M')
def verdict(name, X, thr, nmin=1):
    if not len(X): print(name, 'no days'); return
    hit = (X.pts > 0).mean(); mn = X.pts.mean()
    v = 'TOO FEW' if len(X) < nmin else ('PASS' if hit >= .65 and mn > thr else 'FAIL')
    print(X.round(1).to_string(index=False)); print(f"{name}: n {len(X)} hit {hit:.0%} mean {mn:+.2f} -> {v}\n")
R34, C34, R35, R36, R33, sk = [], [], [], [], [], []
for d in days():
    day = d['day']; s, r = frame(d); c = s.c; net = r.sb - r.sr; T = lambda hm: pd.Timestamp(day + ' ' + hm)
    o = s.o.dropna().iloc[0]; pc = PC.get(day); last = c.dropna().index[-1].strftime('%H:%M')
    e11, t11 = at(c, day, '11:00'); e1550, t1550 = at(c, day, '15:50'); e13, t13 = at(c, day, '13:00')
    # N33 (forward from 8 Dec; in-sample rows printed for reference)
    if t11 == '11:00' and t13 == '13:00':
        P = e11 - o; M = net[net.index < T('11:00')].sum()
        if np.sign(P) == np.sign(M): R33.append(dict(day=day, P=P, M=M, move=e13 - e11, pts=np.sign(P) * (e13 - e11)))
    if pc is None: sk.append((day, 'no prev close')); continue
    gap = o - pc
    # N34
    if abs(gap) >= 10 and t1550 == '15:50' and t11 == '11:00':
        m = s[(s.index < T('11:00'))]
        filled = (m.h.max() >= pc) if gap < 0 else (m.l.min() <= pc)
        mv = e1550 - e11
        if filled: R34.append(dict(day=day, gap=gap, move=mv, pts=-np.sign(gap) * mv))
        else: C34.append(dict(day=day, gap=gap, move=mv, pts=np.sign(gap) * mv))
    elif t1550 != '15:50': sk.append((day, 'ends ' + last))
    # N35 inputs
    if t1550 == '15:50':
        fh = (net.index < T('10:30')); A = net[fh].abs().sum(); fr = s[fh].h.max() - s[fh].l.min()
        rest = s[(s.index >= T('10:30')) & (s.index <= T('15:50'))]; R = rest.h.max() - rest.l.min()
        R35.append(dict(day=day, A=A, FR=fr, R=R))
    # N36
    if last >= '15:59':
        e10, _ = at(c, day, '10:00'); e1530, _ = at(c, day, '15:30'); e15, _ = at(c, day, '15:00'); eL = c.dropna().iloc[-1]
        sg = np.sign(e10 - pc)
        R36.append(dict(day=day, r10=e10 - pc, move=eL - e1530, pts=sg * (eL - e1530), pts1500=sg * (eL - e15), mv1500=eL - e15))
print('skipped:', sk, '\n')
X = pd.DataFrame(R34); verdict('N34 gap filled by 11:00 -> follow fill 11:00-15:50', X, 5, 6)
Cn = pd.DataFrame(C34); print(Cn.round(1).to_string(index=False)); print(f"  control unfilled gap -> follow gap: n {len(Cn)} hit {(Cn.pts>0).mean():.0%} mean {Cn.pts.mean():+.2f}\n")
Z = pd.DataFrame(R35); rows = []
for i in range(5, len(Z)):
    P = Z.iloc[:i]; x = Z.iloc[i]
    wide = x.A > P.A.median(); wideFR = x.FR > P.FR.median(); big = x.R > P.R.median()
    rows.append(dict(day=x.day, A=x.A, R=x.R, call='WIDE' if wide else 'NARROW', right=int(wide == big), ctrl_right=int(wideFR == big)))
Y = pd.DataFrame(rows); print(Y.round(0).to_string(index=False))
h, hc = Y.right.mean(), Y.ctrl_right.mean()
print(f"N35 first-hour gross money -> rest-of-day range: n {len(Y)} hit {h:.0%} · control (first-hour SPX range) {hc:.0%} -> "
      f"{'PASS' if h >= .65 and h - hc >= .10 else 'FAIL'}   (corr A~R {Z.A.corr(Z.R):+.2f}, FR~R {Z.FR.corr(Z.R):+.2f}, n {len(Z)})\n")
X = pd.DataFrame(R36); verdict('N36 prev close->10:00 sign -> 15:30-15:59', X[['day','r10','move','pts']], 2)
print(f"  control always-long 15:30-15:59 {X.move.mean():+.2f} · 15:00-15:59 window: hit {(X.pts1500>0).mean():.0%} mean {X.pts1500.mean():+.2f} (always-long {X.mv1500.mean():+.2f})\n")
X = pd.DataFrame(R33); print(X.round(1).to_string(index=False))
F = X[X.day >= '2026-12-08']; I = X[X.day < '2026-12-08']
print(f"N33 in-sample (before 8 Dec): n {len(I)} hit {(I.pts>0).mean():.0%} mean {I.pts.mean():+.2f} | FORWARD n {len(F)} hit {(F.pts>0).mean() if len(F) else float('nan'):.0%} mean {F.pts.mean() if len(F) else float('nan'):+.2f}")
