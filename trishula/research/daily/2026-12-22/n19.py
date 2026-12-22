"""N19 (prereg 1 Dec): net 0DTE single-leg flow 14:30-14:59 -> SPX 15:00 -> 15:50."""
import sys; sys.path.insert(0, sys.argv[1]); from common import *
ET = 'America/New_York'
exec(open(sys.argv[1] + '/money.py').read().split('ds = days()')[0].split('rng = np.random')[1].split('\n', 1)[1])   # frame()
rows = []
for d in days():
    s, r = frame(d); day = d['day']
    t15, t1550 = pd.Timestamp(day+' 15:00'), pd.Timestamp(day+' 15:50')
    if t1550 not in s.index or s.index.max() < t1550: rows.append(dict(day=day, skip='no 15:50')); continue
    net = (r.sb - r.sr)[(r.index >= pd.Timestamp(day+' 14:30')) & (r.index < t15)].sum()
    mv = s.c.loc[t1550] - s.c.loc[t15]; dr = np.sign(net)
    rows.append(dict(day=day, net=round(net, 1), move=round(mv, 2), res=mv * dr, hit=float(mv * dr > 0)))
R = pd.DataFrame(rows); print(R.to_string(index=False)); g = R.dropna(subset=['res'])
print(f"N19 follow: n {len(g)} hit {g.hit.mean():.0%} mean {g.res.mean():+.2f} pts  (fade mirror {-g.res.mean():+.2f})")
