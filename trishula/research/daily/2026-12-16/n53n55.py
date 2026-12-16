"""N53 / N54 / N55 exactly as prereg.txt (16 Dec 17:04 ET, written before this script). 16 Dec = 'seen', out of verdicts."""
import sys; sys.path.insert(0, sys.argv[1]); from common import *
from money_frame import frame
SEEN = '2026-12-16'; ET = 'America/New_York'; THIN_AM = {'2026-12-04', '2026-12-07', '2026-12-11'}


def verdict(name, X, ok):
    X = pd.DataFrame(X)
    if not len(X): print(name, 'no trades\n'); return
    seen = X[X.day == SEEN]; X = X[X.day != SEEN]
    print(X.round(2).to_string(index=False))
    print(f"{name}: {ok(X) if len(X) else 'no trades'}")
    if len(seen): print(f"  seen {SEEN}:", seen.round(2).to_dict('records'))
    print()


# ---- N53
R53, C53 = [], []
for d in days():
    day = d['day']; s, r = frame(d); c = s.c.dropna(); T = lambda hm: pd.Timestamp(day + ' ' + hm)
    if not len(c) or c.index[-1] < T('15:55') or T('12:00') not in c.index: continue
    O = s.o.dropna().iloc[0]; am = s[(s.index >= T('09:30')) & (s.index <= T('11:29'))]
    L, H = am.l.min(), am.h.max(); c12 = c[T('12:00')]; mv = c[T('15:55')] - c12
    C53.append(dict(day=day, long=mv))
    side = 0
    if O - L >= 20 and c12 > O: side = 1
    elif H - O >= 20 and c12 < O: side = -1
    if side: R53.append(dict(day=day, O=O, flush=O - L, rip=H - O, c12=c12, side=side, move=mv, pts=side * mv))


def ok53(X):
    hit = (X.pts > 0).mean(); mn = X.pts.mean(); mirror = -mn
    v = 'TOO FEW' if len(X) < 8 else ('PASS' if hit >= .6 and mn > 3 and mn - mirror > 3 else 'FAIL')
    return f"n {len(X)} hit {hit:.0%} mean {mn:+.2f} (mirror {mirror:+.2f}) -> {v}"


verdict('N53 morning flush reclaimed -> afternoon', R53, ok53)
C = pd.DataFrame(C53); C = C[C.day != SEEN]; print(f"  control always long 12:00->15:55: n {len(C)} mean {C.long.mean():+.2f}\n")

# ---- N54 + N55 (zip days)
R54, R55, R55oi, hist = [], [], [], []
for day, z in ZIPS.items():
    Z = f"{S}/data/{z}/"; T = lambda hm: pd.Timestamp(day + ' ' + hm)
    s = pd.read_parquet(Z + 'spx1m.parquet'); s['t'] = pd.to_datetime(s.ts_ms, unit='ms', utc=True).dt.tz_convert(ET).dt.tz_localize(None)
    s = s[s.t.dt.date == pd.Timestamp(day).date()].drop_duplicates('t', keep='last').set_index('t').sort_index(); c = s.close
    if not len(c): print(day, 'no SPX'); continue
    # N55
    ch = pd.read_parquet(Z + 'chain_snapshots.parquet', columns=['ts_ms', 'exp', 'strike', 'cp', 'day_volume', 'oi'])
    ch = ch[ch.exp.astype(str) == day]
    ch['t'] = pd.to_datetime(ch.ts_ms, unit='ms', utc=True).dt.tz_convert(ET).dt.tz_localize(None)
    if len(ch) and T('12:00') in c.index and T('15:59') in c.index:
        ts = ch.t.drop_duplicates(); k = (ts - T('12:00')).abs().idxmin(); t0 = ts[k]
        if abs(t0 - T('12:00')) <= pd.Timedelta('10min'):
            snap = ch[ch.t == t0]; S12 = c[T('12:00')]; cl = c[T('15:59')]
            for col, out in (('day_volume', R55), ('oi', R55oi)):
                V = snap.groupby('strike')[col].sum(min_count=1).dropna()
                if not len(V) or V.max() <= 0: continue
                K = V.idxmax(); Kp = 2 * S12 - K
                if abs(K - S12) < 5: out.append(dict(day=day, K=K, S12=S12, skip=True)); continue
                out.append(dict(day=day, snap=t0.strftime('%H:%M'), K=K, S12=round(S12, 1), close=round(cl, 1), d=abs(cl - Kp) - abs(cl - K), skip=False))
        else: print(day, 'N55: no snapshot within 10 min of 12:00')
    # N54
    if day in THIN_AM: continue
    P = pd.read_parquet(Z + 'prints.parquet', columns=['ts_ms', 'exp', 'cp', 'aggr_side', 'spread_leg', 'px', 'size'])
    P = P[(P.exp.astype(str) == day) & (P.spread_leg) & (P.aggr_side.astype(str).isin(['BUY', 'SELL']))]
    P['t'] = pd.to_datetime(P.ts_ms, unit='ms', utc=True).dt.tz_convert(ET).dt.tz_localize(None)
    P['v'] = np.where(P.aggr_side.astype(str) == 'BUY', 1, -1) * np.sign(P.cp) * P.px * P['size'] * 100
    P = P[(P.t >= T('09:45')) & (P.t < T('15:30'))]
    P['blk'] = P.t.dt.floor('15min'); net = P.groupby('blk').v.sum()
    fw = c.shift(-30) - c; base = fw[(fw.index >= T('09:45')) & (fw.index <= T('15:29'))].mean()
    prev = [b for h in hist for b in h]
    if len(hist) >= 3:
        thr = np.percentile(np.abs(prev), 80)
        for b, v in net.items():
            if abs(v) < thr: continue
            e = b + pd.Timedelta('15min') - pd.Timedelta('1min'); x = e + pd.Timedelta('30min')
            if e not in c.index or x not in c.index: continue
            dr = np.sign(v); pts = dr * (c[x] - c[e])
            R54.append(dict(day=day, blk=b.strftime('%H:%M'), net_k=v / 1e3, dir=dr, pts=pts, edge=pts - dr * base))
    hist.append(list(net.values))


def ok54(X):
    g = X.groupby('day').edge.mean()
    v = 'TOO FEW' if len(X) < 30 else ('PASS' if X.edge.mean() > 1.5 and (g > 0).mean() >= .6 else 'FAIL')
    return f"n {len(X)} on {len(g)} days · pts {X.pts.mean():+.2f} hit {(X.pts > 0).mean():.0%} · edge pooled {X.edge.mean():+.2f} · days edge>0 {(g > 0).sum()}/{len(g)} -> {v}"


def ok55(X):
    X = X[~X.skip]
    v = 'TOO FEW' if len(X) < 10 else ('PASS' if (X.d > 0).mean() >= .65 and X.d.mean() > 5 else 'FAIL')
    return f"n {len(X)} · nearer K* {(X.d > 0).mean():.0%} · mean d {X.d.mean():+.2f} · median {X.d.median():+.2f} -> {v}"


X = pd.DataFrame(R54)
if len(X):
    print('N54 per day:', X[X.day != SEEN].groupby('day').edge.agg(['size', 'mean']).round(2).to_dict('index'))
verdict('N54 multi-leg 0DTE money -> follow 30 min', R54, ok54)
verdict('N55 max-volume 0DTE strike at 12:00 -> close magnet', R55, ok55)
verdict('N55 (OI version, not part of the verdict)', R55oi, ok55)
