"""N24 (opening 5-min money -> 15:50) and N25 (money divergence at new session extremes, fade 30 min). prereg.txt 3 Dec 17:03 ET."""
import sys; sys.path.insert(0, sys.argv[1]); from common import *
from money_frame import frame
R24, R25, ALL = [], [], []
for d in days():
    day = d['day']; s, r = frame(d); c = s.c; net = r.sb - r.sr
    # ---- N24
    if len(c) >= 6:
        sg = np.sign(net.iloc[:5].sum()); e = c.iloc[4]
        x = c[c.index <= pd.Timestamp(day + ' 15:50')]; flag = x.index[-1].strftime('%H:%M') != '15:50'
        a1035 = c.get(pd.Timestamp(day + ' 10:35'), np.nan)
        R24.append(dict(day=day, sign=sg, move=x.iloc[-1] - e, pts=sg * (x.iloc[-1] - e), after1035=sg * (x.iloc[-1] - a1035), end=x.index[-1].strftime('%H:%M'), flag=flag))
    # ---- N25
    cm = net.cumsum(); f30 = c.shift(-30) - c
    win = (c.index >= pd.Timestamp(day + ' 10:30')) & (c.index <= pd.Timestamp(day + ' 15:20'))
    dl = f30[win].mean() if win.any() else np.nan
    last = {1: None, -1: None}
    for i in range(1, len(c)):
        t = c.index[i]
        if not win[i] or np.isnan(f30.iloc[i]): continue
        prev = c.iloc[:i]
        for side in (1, -1):
            ext = prev.max() if side == 1 else prev.min()
            if not ((side == 1 and c.iloc[i] > ext + 1.0) or (side == -1 and c.iloc[i] < ext - 1.0)): continue
            tp = prev.idxmax() if side == 1 else prev.idxmin()
            div = (cm.iloc[i] < cm[tp]) if side == 1 else (cm.iloc[i] > cm[tp])
            if last[side] is not None and t - last[side] < pd.Timedelta('30min'): continue
            last[side] = t
            dr = -side if div else side          # fade on divergence; comparison = follow without divergence
            R25.append(dict(day=day, t=t.strftime('%H:%M'), side=side, div=div, dir=dr, pts=dr * f30.iloc[i], edge=dr * f30.iloc[i] - dr * dl))
A = pd.DataFrame(R24); print('N24 per day'); print(A.round(1).to_string(index=False))
print(f"N24 follow to 15:50: n {len(A)} hit {(A.pts > 0).mean():.0%} mean {A.pts.mean():+.2f} · always-long mean {A.move.mean() * 0 + (A.move).mean():+.2f}"
      f" (signed by +1) · 10:35->15:50 part mean {A.after1035.mean():+.2f} hit {(A.after1035 > 0).mean():.0%}")
L = pd.DataFrame(R25)
for dv, nm in ((True, 'N25 FADE on divergence'), (False, 'comparison: FOLLOW new extreme without divergence')):
    x = L[L['div'] == dv]; pd_ = x.groupby('day').edge.mean()
    print(f"{nm}: n {len(x)} on {x.day.nunique()} days · pts30 {x.pts.mean():+.2f} · hit {(x.pts > 0).mean():.0%} · edge pooled {x.edge.mean():+.2f} · days edge>0 {(pd_ > 0).sum()}/{len(pd_)}")
print('N25 today:'); print(L[L.day == L.day.max()].round(1).to_string(index=False))
print('per day N25 fade edge:', L[L['div']].groupby('day').edge.mean().round(1).to_dict())
