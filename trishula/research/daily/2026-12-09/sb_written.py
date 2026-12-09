"""v0.49.0 SkewBot rules AS WRITTEN, replayed as tabs/skewbot (rules "as written", average over 15 sessions):
tx = SB.txn_minutes(0DTE prints) grouped; q = SB.quote_rows(0DTE chain); stt = SB.states(tx, q, upto);
profiles = seed core/data/skewbot_days.json + state/skewbot/<day>.json (non-thin), only days BEFORE the scored day
(SB.days logic, offline); bs = SB.base_window(prof, 15). Scored: tilt states (SB.tilt_state_written) -> SPX 30/60 min
(direction for bullish/bearish; |move| and next-hour range vs same-day average for range-bound/whippy); ENTRY
(SB.alerts_written, SB.grade) -> 15/30/60; ATM state (SB.atm_state_written) +1 dumping / -1 rising -> next 30 min.
Track rows in core/data/skewbot_written_track.json format.  usage: python3 sb_written.py <this dir> <out json>"""
import sys; sys.path.insert(0, sys.argv[1]); from common import *
from core import skewbot as SB
ET = 'America/New_York'
seed = json.load(open(S + '/app/trishula/core/data/skewbot_days.json'))['days']
for f in sorted(glob.glob(S + '/state/skewbot/*.json')):
    j = json.load(open(f))
    if not j.get('thin') and j.get('profile'): seed[j['day']] = j['profile']
ONLY = os.environ.get('ONLY')
rows, tilt_all, ent_all, atm_all, prof_check = [], [], [], [], {}
for day, z in ZIPS.items():
    if ONLY and day not in ONLY.split(','): continue
    Z = f"{S}/data/{z}/"
    s = pd.read_parquet(Z + 'spx1m.parquet'); s['m'] = (s.ts_ms // 60000) * 60000
    s = s.drop_duplicates('m', keep='last'); t = pd.to_datetime(s.m, unit='ms', utc=True).dt.tz_convert(ET)
    s = s[(t.dt.strftime('%Y-%m-%d') == day).values]; t = t[s.index]
    spxd = s.assign(mm=(t.dt.hour * 60 + t.dt.minute).values).groupby('mm').agg(c=('close', 'last'), h=('high', 'max'), l=('low', 'min'))
    spx = spxd.c
    P = pd.read_parquet(Z + 'prints.parquet', columns=['ts_ms', 'exp', 'strike', 'cp', 'px', 'size', 'spot', 'spread_leg', 'valid'])
    P = P[P.exp.astype(str) == day].drop(columns='exp')
    parts = [SB.txn_minutes(P.iloc[i:i + 100_000], day) for i in range(0, len(P), 100_000)]
    tx = pd.concat([x for x in parts if len(x)], ignore_index=True) if any(len(x) for x in parts) else pd.DataFrame(columns=["m", "cp", "bk", "wiv", "w", "n"])
    tx = tx.groupby(["m", "cp", "bk"], as_index=False).sum() if len(tx) else tx
    C = pd.read_parquet(Z + 'chain_snapshots.parquet', columns=['ts_ms', 'exp', 'strike', 'cp', 'iv', 'delta', 'spot'])
    C = C[C.exp.astype(str) == day]
    q = SB.quote_rows(C, day, day)
    if not len(q):
        print(day, 'no quote rows'); continue
    stt = SB.states(tx, q, int(spx.index.max()))
    if 'ct' not in stt: print(day, 'no step has a quote snapshot <= 10 min old (q_atm/ct missing)'); continue
    prof_check[day] = SB.day_profile(stt)
    prof = {k: v for k, v in sorted(seed.items()) if k < day}
    bs, n = SB.base_window(prof, 15)
    if n < 3:
        print(day, 'only', n, 'sessions before'); continue
    stt.to_pickle(f"{S}/work/sbst_{day}.pkl")
    rd = []
    for r in stt.to_dict('records'):
        m = r['m']
        if m not in spx.index: continue
        f30 = spx.get(m + 30, np.nan) - spx[m]; f60 = spx.get(m + 60, np.nan) - spx[m]
        w = spxd.loc[m + 1:m + 60]; rng = (w.h.max() - w.l.min()) if m + 60 <= spx.index.max() else np.nan
        rd.append(dict(day=day, m=m, st=SB.tilt_state_written(r, bs), f30=f30, f60=f60, rng=rng, avg_days=n))
    T = pd.DataFrame(rd); tilt_all.append(T)
    for stn in ('bullish', 'bearish', 'range-bound', 'whippy'):
        x = T[T.st == stn]
        if not len(x): continue
        x30 = x[x.f30.notna()]
        d = 1 if stn == 'bullish' else -1 if stn == 'bearish' else 0
        pts = (x30.f30 * d) if d else x30.f30.abs()
        rows.append(dict(day=day, rule='tilt ' + stn, n=int(len(x)), n30=int(len(x30)), pts30=float(pts.sum()),
                         win30=int((pts > 0).sum()) if d else 0, avg_days=n))
    al = SB.grade(SB.alerts_written(stt, spx, bs), spx)
    if al is not None and len(al):
        al = al.assign(day=day, avg_days=n); ent_all.append(al)
        for d, g in al.groupby('dir'):
            g30 = g[g.pts30.notna()]
            rows.append(dict(day=day, rule='ENTRY ' + ('long' if d > 0 else 'short'), n=int(len(g)), n30=int(len(g30)),
                             pts30=float(g30.pts30.sum()), win30=int((g30.pts30 > 0).sum()), avg_days=n))
    a = SB.atm_state_written(stt.dropna(subset=['q_atm'])) if 'q_atm' in stt else pd.Series(dtype=float)
    for m, v in a.items():
        if m in spx.index and v:
            atm_all.append(dict(day=day, m=m, st=int(v), f30=spx.get(m + 30, np.nan) - spx[m]))
    print(day, 'steps', len(stt), 'avg_days', n, 'tilt', T.st.value_counts().to_dict(), 'entries', 0 if al is None else len(al))
TT = pd.concat(tilt_all, ignore_index=True); TT.to_pickle(S + '/work/sb_tilt.pkl')
EA = pd.concat(ent_all, ignore_index=True) if ent_all else pd.DataFrame(); EA.to_pickle(S + '/work/sb_ent.pkl')
AA = pd.DataFrame(atm_all); AA.to_pickle(S + '/work/sb_atm.pkl')
json.dump({'rows': rows}, open(sys.argv[2], 'w'), indent=0)
json.dump(prof_check, open(S + '/work/sb_prof_check.json', 'w'))
R = pd.DataFrame(rows); print('\nROWS\n', R.round(1).to_string(index=False))
drift = TT.groupby('day').f30.mean(); rmean = TT.groupby('day').rng.mean()
print('\nTILT summary (all replayed days; walk-forward)')
for stn, d in (('bullish', 1), ('bearish', -1)):
    x = TT[(TT.st == stn) & TT.f30.notna()]
    if len(x):
        bd = x.groupby('day').apply(lambda q: (q.f30 * d).mean())
        print(f" {stn}: n {len(x)} pts30 {(x.f30*d).mean():+.2f} pts60 {(x.f60*d).mean():+.2f} right30 {((x.f30*d)>0).mean():.0%}"
              f" | same-day drift {x.day.map(drift).mul(d).mean():+.2f} | days+ {(bd>0).sum()}/{len(bd)}")
for stn in ('range-bound', 'whippy'):
    x = TT[(TT.st == stn) & TT.rng.notna()]
    if len(x):
        print(f" {stn}: n {len(x)} |move30| {x.f30.abs().mean():.1f} vs all {TT.f30.abs().mean():.1f} · range60 {x.rng.mean():.1f}"
              f" vs same-day avg {x.day.map(rmean).mean():.1f} (diff {(x.rng - x.day.map(rmean)).mean():+.1f})")
if len(EA):
    for d, g in EA.groupby('dir'):
        print(f" ENTRY {'long' if d>0 else 'short'}: n {len(g)} pts15 {g.pts15.mean():+.2f} pts30 {g.pts30.mean():+.2f} pts60 {g.pts60.mean():+.2f}"
              f" right30 {(g.pts30.dropna()>0).mean():.0%} days {g.day.nunique()}")
if len(AA):
    for v, g in AA.groupby('st'):
        print(f" ATM {'dumping (+1 -> reversion bid / long)' if v>0 else 'rising (-1 -> momentum)'}: n {len(g)} f30 {g.f30.mean():+.2f}"
              f" (long right {(g.f30.dropna()>0).mean():.0%})")
print('\nTODAY', TT[TT.day == TT.day.max()].st.value_counts().to_dict())
