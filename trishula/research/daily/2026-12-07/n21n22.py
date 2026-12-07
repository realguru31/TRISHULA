"""N21 (opening 30-min money -> 10:00-12:00) and N22 (gap fill by noon), prereg.txt 2 Dec 16:55 ET."""
import sys; sys.path.insert(0, sys.argv[1]); from common import *
src = open(sys.argv[1] + '/money.py').read()
exec(src.split('ds = days()')[0].split('rng = np.random')[1].split('\n', 1)[1])          # frame()
ET = 'America/New_York'
PC = eval(src.split('PC = ')[1].split('}')[0] + '}')
A, B = [], []
for d in days():
    day = d['day']; s, r = frame(d); c = s.c; net = r.sb - r.sr
    t = lambda hm: pd.Timestamp(f'{day} {hm}')
    n30 = net.loc[t('09:30'):t('09:59')].sum()
    if t('10:00') in c.index and t('12:00') in c.index:
        mv = c[t('12:00')] - c[t('10:00')]; dr = np.sign(n30)
        A.append(dict(day=day, net=round(n30, 1), move=round(mv, 1), pts=mv * dr))
        if day in PC:
            gap = s.o.iloc[0] - PC[day]
            if abs(gap) >= 10:
                w = s.loc[t('09:30'):t('12:00')]
                touched = (w.l.min() <= PC[day]) if gap > 0 else (w.h.max() >= PC[day])
                B.append(dict(day=day, gap=round(gap, 1), pts=-np.sign(gap) * mv, touched=bool(touched)))
A = pd.DataFrame(A); B = pd.DataFrame(B)
print('N21 per day\n', A.round(1).to_string(index=False))
print(f"N21 follow: n {len(A)} hit {(A.pts > 0).mean():.0%} mean {A.pts.mean():+.2f}  | fade mean {-A.pts.mean():+.2f}")
print('\nN22 per day\n', B.round(1).to_string(index=False))
if len(B): print(f"N22 fade gap 10:00->12:00: n {len(B)} hit {(B.pts > 0).mean():.0%} mean {B.pts.mean():+.2f}  touched prev close by 12:00 {B.touched.mean():.0%}")
