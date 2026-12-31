"""2i SPX BB exception (user OK 21 Dec) — exactly two reads, forward from 21 Dec, nothing else.
(1) STRADDLE DECAY VS USUAL -> AFTERNOON RANGE: share of the 09:30 0DTE ATM straddle left (core/bbdecay rows: seed + state
    bb_strad_days), minus the median of all EARLIER days at the same minute, at 10:30 / 11:00 / 11:30 / 12:00 -> SPX range from the
    check time to 16:00 (day zip spx1m) and range / straddle left at the check time. Correlations across days.
    Days missing from bb_strad_days (21 Dec: the SPX BB tab archives a day only when open after 16:02) are rebuilt from the zip's
    chain snapshots: ATM strike = nearest 5 to spot at each snapshot, straddle = call mid + put mid, interpolated to the minute.
(2) 10-DELTA SKEW LEAN -> DAY DIRECTION: chain_snapshots 0DTE RTH bid > 0 & ask > 0; every 10 min (snapshot at or before),
    call delta nearest +0.10, put nearest -0.10, rr = iv(call) - iv(put); signal = rr - median rr of all EARLIER days at the
    same minute (> 0 = bullish). Score SPX 60 min later (hit, avg pts vs always-long), day read: share of checks bullish vs
    open->close, sign at 10:30 / 11:00 / 12:00 vs the rest of the day (check -> close).
usage: python3 bb2i.py <this dir>"""
import sys; sys.path.insert(0, sys.argv[1]); from common import *
from scipy.stats import pearsonr, spearmanr
ET = 'America/New_York'
CLOSE = {'2026-12-24': 210}            # 24 Dec half day: SPX closes 13:00 (m 210); bars after are a flat stale print
YCSV = {'2026-12-23': 'spx1m_yahoo_20261223.csv'}   # 23 Dec: no zip (recorder down); Yahoo ^GSPC 1-min saved in the 23 Dec run
ZSPX = {'2026-12-29': 'z_20261231_close', '2026-12-30': 'z_20261231_close'}   # 31 Dec run: the 31 Dec zip's spx1m also holds full 29 + 30 Dec sessions (recorder backfill)
def spx_day(day, z):
    z = ZSPX.get(day, z)
    if day in YCSV:
        y = pd.read_csv(f"{sys.argv[1]}/{YCSV[day]}"); y['mm'] = [int(t[:2]) * 60 + int(t[3:]) - 570 for t in y.t]
        return y.set_index('mm')[['open', 'high', 'low', 'close']]
    s = pd.read_parquet(f"{S}/data/{z}/spx1m.parquet"); s['m'] = (s.ts_ms // 60000) * 60000
    s = s.drop_duplicates('m', keep='last'); t = pd.to_datetime(s.m, unit='ms', utc=True).dt.tz_convert(ET)
    k = (t.dt.strftime('%Y-%m-%d') == day).values; s = s[k]; t = t[k]
    s = s.assign(mm=(t.dt.hour * 60 + t.dt.minute).values - 570)
    return s[(s.mm >= 0) & (s.mm < 390) & (s.mm <= CLOSE.get(day, 389))].set_index('mm')
def chain(z, day):
    C = pd.read_parquet(f"{S}/data/{z}/chain_snapshots.parquet", columns=['ts_ms', 'exp', 'strike', 'cp', 'bid', 'ask', 'iv', 'delta', 'spot'])
    C = C[C.exp.astype(str) == day].copy()
    t = pd.to_datetime(C.ts_ms, unit='ms', utc=True).dt.tz_convert(ET); C['mm'] = (t.dt.hour * 60 + t.dt.minute + t.dt.second / 60).values - 570
    return C
# ---------- (1)
import json
seed = json.load(open(S + '/app/trishula/core/data/bb_strad_days.json')); st = json.load(open(S + '/state/state/bb_strad_days.json'))
BD = {**seed, **st}
def rows(d):
    s = pd.Series(d['p'], index=d['m'], dtype=float); s = s[~s.index.duplicated()].sort_index()
    return (s / s.loc[0]).reindex(range(391)).interpolate(limit_area='inside'), s.reindex(range(391)).interpolate(limit_area='inside')
rebuilt = {}; tradefill = set()
for day, z in ZIPS.items():
    if day in BD or day < '2026-12-17': continue
    C = chain(z, day); C = C[(C.bid > 0) & (C.ask > 0) & (C.mm >= -1) & (C.mm <= 391)]
    pts = []
    for ts, g in C.groupby('ts_ms'):
        sp = g.spot.dropna()
        if not len(sp): continue
        k = round(float(sp.iloc[-1]) / 5) * 5; q = g[g.strike == k]
        if len(q) == 2: pts.append((max(0.0, g.mm.iloc[0]), float(((q.bid + q.ask) / 2).sum())))
    if len(pts) > 100 and min(p[0] for p in pts) > 5:
        # chain starts late (22 Dec: app up 11:53) -> 09:30..first snapshot from the 1-min backfill TRADE closes (ATM call + put,
        # last trade <= 5 min old), chain mids after; flagged as approximate
        b = pd.read_parquet(f"{S}/data/{z}/opt1m_backfill.parquet", columns=['m', 'strike', 'cp', 'close', 'sym'])
        b = b[b.sym.str.contains(day[2:4] + day[5:7] + day[8:10])]
        tb = pd.to_datetime(b.m); b = b.assign(mm=(tb.dt.hour * 60 + tb.dt.minute).values - 570)
        sp = spx_day(day, z).close; first = min(p[0] for p in pts)
        cl = {k: g.set_index('mm').close.sort_index() for k, g in b.groupby(['strike', 'cp'])}
        def last(k, cp, m):
            q = cl.get((float(k), cp));
            if q is None: return np.nan
            q = q[(q.index <= m) & (q.index >= m - 5)]
            return float(q.iloc[-1]) if len(q) else np.nan
        cpv = b.cp.iloc[0]; C_, P_ = ('C', 'P') if isinstance(cpv, str) else (1, -1)
        for m in range(0, int(first)):
            if m not in sp.index: continue
            k = round(float(sp.loc[m]) / 5) * 5; v = last(k, C_, m) + last(k, P_, m)
            if np.isfinite(v): pts.append((float(m), v))
        pts.sort(); print(f"{day}: chain from m {first:.1f}; morning straddle from backfill trade closes ({sum(1 for p in pts if p[0] < first)} minutes)")
        tradefill.add(day)
    if len(pts) > 100 and min(p[0] for p in pts) <= 5:
        P_ = pd.DataFrame(pts, columns=['m', 'p']).groupby('m').p.last()
        s = pd.Series(np.interp(range(391), P_.index, P_.values), index=range(391))
        rebuilt[day] = {'m': list(range(391)), 'p': [round(float(v), 2) for v in s], 'k': [0.0] * 391}
        print(f"rebuilt {day} from chain snapshots: {len(P_)} snapshots, 09:30 straddle {s.iloc[0]:.2f} (first RTH snapshot at m {P_.index.min():.1f})")
BD.update(rebuilt)
out = []
for day in sorted(BD):
    if day not in ZIPS and day not in YCSV and day not in ZSPX: continue
    fr, px = rows(BD[day]); earlier = [rows(BD[d])[0] for d in sorted(BD) if d < day]
    if len(earlier) < 3: continue
    med = pd.DataFrame(earlier).T.median(axis=1)
    sp = spx_day(day, ZIPS.get(day))
    if sp.index.max() < CLOSE.get(day, 389) - 4: continue
    for cm in (60, 90, 120, 150):
        aft = sp.loc[cm:]; rng = aft.high.max() - aft.low.min()
        out.append(dict(day=day, chk=cm, dev=fr.loc[cm] - med.loc[cm], left=px.loc[cm], rng=rng, rr=rng / px.loc[cm], fwd=day >= '2026-12-21', rebuilt=day in rebuilt, half=day in CLOSE))
O = pd.DataFrame(out)
print("\n(1) straddle share left minus usual -> range check->16:00 (zip days with >= 3 earlier days)")
print(O.round(3).to_string(index=False))
for cm in (60, 90, 120, 150):
    g = O[(O.chk == cm) & ~O.fwd]; ga = O[(O.chk == cm) & ~O.half]   # half days not comparable (expiry 13:00) -> out of r
    f = lambda q, c: (pearsonr(q.dev, q[c])[0] if len(q) > 3 else np.nan)
    print(f"chk {570+cm:d}m ({(570+cm)//60}:{(570+cm)%60:02d}): before 21 Dec n {len(g)} r(range) {f(g,'rng'):+.2f} r(range/left) {f(g,'rr'):+.2f}"
          f" | incl. forward n {len(ga)} r(range) {f(ga,'rng'):+.2f} r(range/left) {f(ga,'rr'):+.2f}")
# ---------- (2)
print("\n(2) 10-delta rr lean")
RR = {}
for day, z in ZIPS.items():
    C = chain(z, day); C = C[(C.bid > 0) & (C.ask > 0) & (C.mm >= 0) & (C.mm < 390) & (C.mm <= CLOSE.get(day, 389)) & C.iv.notna() & C.delta.notna()]
    if C.mm.nunique() < 30: continue
    r = {}
    for cm in range(0, 390, 10):
        g = C[C.ts_ms == C[C.mm <= cm + 1e-9].ts_ms.max()] if (C.mm <= cm + 1e-9).any() else None
        if g is None or not len(g) or cm - g.mm.iloc[0] > 10: continue
        cl = g[g.cp > 0]; pu = g[g.cp < 0]
        if not len(cl) or not len(pu): continue
        c1 = cl.loc[(cl.delta - 0.10).abs().idxmin()]; p1 = pu.loc[(pu.delta + 0.10).abs().idxmin()]
        r[cm] = float(c1.iv - p1.iv)
    if len(r) >= 15: RR[day] = pd.Series(r)
ev, dd = [], []
for day in sorted(RR):
    earlier = [RR[d] for d in RR if d < day]
    if len(earlier) < 3: continue
    med = pd.DataFrame(earlier).T.median(axis=1)
    sp = spx_day(day, ZIPS[day]); c = sp.close
    sig = (RR[day] - med).dropna()
    for cm, v in sig.items():
        if cm + 60 in c.index and cm in c.index:
            ev.append(dict(day=day, cm=cm, sig=v, side=np.sign(v), mv60=c.loc[cm + 60] - c.loc[cm], fwd=day >= '2026-12-21'))
    o2c = c.iloc[-1] - sp.open.iloc[0] if c.index.max() >= CLOSE.get(day, 389) - 4 else np.nan   # 09:30 bar open -> 15:59 close
    rec = dict(day=day, fwd=day >= '2026-12-21', n=len(sig), bull_share=(sig > 0).mean(), o2c=o2c)
    for cm in (60, 90, 150):
        if cm in sig.index and c.index.max() >= CLOSE.get(day, 389) - 4 and cm in c.index:
            rec[f's{cm}'] = int(np.sign(sig.loc[cm])); rec[f'rest{cm}'] = c.iloc[-1] - c.loc[cm]
    dd.append(rec)
E = pd.DataFrame(ev); Dd = pd.DataFrame(dd)
E['pts'] = E.side * E.mv60
for nm, q in (("in-sample (< 21 Dec)", E[~E.fwd]), ("forward (>= 21 Dec)", E[E.fwd]), ("all", E)):
    if len(q): print(f"{nm}: checks {len(q)} days {q.day.nunique()} hit {(q.pts > 0).mean():.0%} avg {q.pts.mean():+.2f} vs always-long {q.mv60.mean():+.2f}"
                     f" · within-day corr(sig, mv60) {q.groupby('day').apply(lambda g: g.sig.corr(g.mv60)).mean():+.2f}")
Dd['read_right'] = np.sign(Dd.bull_share - 0.5) == np.sign(Dd.o2c)
print(Dd.round(2).to_string(index=False))
for nm, q in (("in-sample", Dd[~Dd.fwd]), ("forward", Dd[Dd.fwd])):
    q = q[q.o2c.notna()]
    if len(q):
        s = f"{nm}: day read {int(q.read_right.sum())}/{len(q)}"
        for cm in (60, 90, 150):
            k = q[f's{cm}'].notna() if f's{cm}' in q else []
            if len(q[k]): s += f" · sign@{(570+cm)//60}:{(570+cm)%60:02d} vs rest {int((np.sign(q[k][f's{cm}']) == np.sign(q[k][f'rest{cm}'])).sum())}/{int(k.sum())}"
        print(s)
