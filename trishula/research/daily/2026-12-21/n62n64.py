"""N62 / N63 / N64 exactly as prereg.txt (21 Dec, written before this script). usage: python3 n62n64.py <this dir>"""
import sys; sys.path.insert(0, sys.argv[1]); from common import *
import glob
from core import flowview as FV
src = open(sys.argv[1] + '/money.py').read()
exec(src.split('def frame(d):')[0].split('rng = np.random')[0])
exec('def frame(d):' + src.split('def frame(d):')[1].split('\nds = days()')[0])
ds = days(); Q, R12, N62, N63 = {}, {}, [], []
for d in ds:
    day = d['day']; s, r = frame(d)
    t = s.index.strftime('%H:%M')
    if t[-1] < '15:59': full = False
    else: full = True
    q = s[(t >= '09:30') & (t <= '09:59')]; Qd = q.h.max() - q.l.min()
    pri = [Q[k] for k in Q]; prr = [R12[k] for k in R12]
    if full:
        a = s[(t >= '12:00') & (t <= '15:59')]; r12 = a.h.max() - a.l.min()
        if len(pri) >= 5 and len(prr) >= 5:
            lo, hi = np.percentile(pri, 25), np.percentile(pri, 75); med = np.median(prr)
            call = -1 if Qd <= lo else (1 if Qd >= hi else 0)
            if call: N62.append(dict(day=day, Q=round(Qd, 1), call=call, r12=round(r12, 1), med=round(med, 1), right=(r12 - med) * call > 0))
        R12[day] = r12
    Q[day] = Qd
    # N63
    if '15:55' in set(t):
        net = (r.sb - r.sr)[(t >= '14:30') & (t <= '15:29')].sum()
        mv = s.c[t == '15:55'].iloc[0] - s.c[t == '15:30'].iloc[0]
        if net != 0: N63.append(dict(day=day, net=round(net, 1), side=int(np.sign(net)), mv=round(mv, 2), pts=round(np.sign(net) * mv - 0.5, 2), ctrl=round(mv - 0.5, 2)))
A = pd.DataFrame(N62); print("N62"); print(A.to_string(index=False))
print(f"N62: calls {len(A)} hit {A.right.mean():.0%} · quiet {A[A.call<0].right.mean():.0%} (n {(A.call<0).sum()}) · loud {A[A.call>0].right.mean():.0%} (n {(A.call>0).sum()})")
B = pd.DataFrame(N63); print("\nN63"); print(B.to_string(index=False))
print(f"N63: n {len(B)} hit {(B.pts > 0).mean():.0%} mean {B.pts.mean():+.2f} vs control {B.ctrl.mean():+.2f}")
# N64
rows = []
seed = sorted(pd.read_parquet(FV.SEED, columns=["day"])["day"].unique())
for day in seed + sorted(os.path.basename(f)[:-5] for f in glob.glob(S + '/state/flowdays/*.json')):
    if day in seed: p, px = FV.load_day(day)
    else:
        j = json.load(open(f"{S}/state/flowdays/{day}.json")); p = pd.DataFrame(j["p"], columns=["sec", "strike", "cp", "prem", "dir"])
        px = np.array([np.nan if v is None else v for v in j["spx"]], float)
    pxs = pd.Series(px).ffill().values
    bu, be = FV.minute_sums(p, 50000, 389); net = (bu - be)[:30].sum()
    mv = pxs[150] - pxs[30]
    rows.append(dict(day=day, net=round(net, 2), side=int(np.sign(net)) if abs(net) >= 1 else 0, mv=round(mv, 2)))
C = pd.DataFrame(rows); C['pts'] = np.where(C.side != 0, C.side * C.mv - 0.5, np.nan); print("\nN64"); print(C.to_string(index=False))
k = C.side != 0
print(f"N64: n {int(k.sum())} hit {(C.pts[k] > 0).mean():.0%} mean {C.pts[k].mean():+.2f} vs control always-long {(C.mv - 0.5).mean():+.2f} (n {len(C)})")
