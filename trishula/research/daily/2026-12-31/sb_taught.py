"""v0.51.0 SkewBot AS TAUGHT (videos; the app's default since 15 Dec) replayed as tabs/skewbot does it:
stt = SB.states(tx, q, upto) · bs = SB.base_window(profiles before the day, 15) (with the ±2σ "_sd" keys) ·
lv = SB.levels offline (prior-day H/L/C from the zip's own spx1m 09:30–16:00 of the previous session; put/call wall =
argmax OI×γ below/above spot from the chain snapshots in the first 10 min after 09:30, only snapshots ≤ first + 2 min,
every recorded expiry — same code path as SB.levels, rec replaced by the zip) · al = SB.grade(SB.alerts_taught(stt, q,
spx_hl, bs, lv), spx); PROTECT / BELL graded NaN (as the tab). Scored: ENTRY (on the turn) 15/30/60, RECROSS 15/30/60,
BELL count, PROTECT → what the open trade did after it, fuel state → |30-min move|.
Nothing tuned. 14 Dec to 12:00 was the changelog's own example replay → 14 Dec is in-sample; 15 Dec = first live day.
usage: python3 sb_taught.py <this dir> <out json>"""
import sys; sys.path.insert(0, sys.argv[1]); from common import *
from core import skewbot as SB
ET = 'America/New_York'
seed = json.load(open(S + '/app/trishula/core/data/skewbot_days.json'))['days']
for f in sorted(glob.glob(S + '/state/skewbot/*.json')):
    j = json.load(open(f))
    if not j.get('thin') and j.get('profile'): seed[j['day']] = j['profile']


def levels_offline(s_all, C, day):
    out = {}
    t = pd.to_datetime(s_all.m, unit='ms', utc=True).dt.tz_convert(ET)
    d = t.dt.strftime('%Y-%m-%d').values; mm = (t.dt.hour * 60 + t.dt.minute).values
    prev = sorted({x for x in d if x < day})
    if prev:
        k = (d == prev[-1]) & (mm >= 570) & (mm <= 960)
        if k.any():
            g = s_all[k]
            out.update(PDH=float(g.high.max()), PDL=float(g.low.min()), PDC=float(g.close.iloc[-1]))
    t0 = SB.t0_ms(day)
    h = C[(C.ts_ms >= t0) & (C.ts_ms <= t0 + 10 * 60_000)]
    if len(h):
        h = h[h.ts_ms <= h.ts_ms.min() + 120_000]
        Sp = float(h.spot.median())
        g = h.assign(x=h.oi.fillna(0) * h.gamma.fillna(0)).groupby(['strike', 'cp'])['x'].sum().unstack(fill_value=0)
        cs, ps = g.get(1), g.get(-1)
        if cs is not None and (cs[cs.index > Sp] > 0).any(): out['call wall'] = float(cs[cs.index > Sp].idxmax())
        if ps is not None and (ps[ps.index < Sp] > 0).any(): out['put wall'] = float(ps[ps.index < Sp].idxmax())
    return out


rows, al_all, fuel_all, lv_all = [], [], [], {}
for day, z in ZIPS.items():
    Z = f"{S}/data/{z}/"
    s_all = pd.read_parquet(Z + 'spx1m.parquet'); s_all['m'] = (s_all.ts_ms // 60000) * 60000
    s_all = s_all.drop_duplicates('m', keep='last')
    t = pd.to_datetime(s_all.m, unit='ms', utc=True).dt.tz_convert(ET)
    s = s_all[(t.dt.strftime('%Y-%m-%d') == day).values]; tt = t[s.index]
    spxd = s.assign(mm=(tt.dt.hour * 60 + tt.dt.minute).values).groupby('mm').agg(c=('close', 'last'), h=('high', 'max'), l=('low', 'min'))
    spx = spxd.c
    P = pd.read_parquet(Z + 'prints.parquet', columns=['ts_ms', 'exp', 'strike', 'cp', 'px', 'size', 'spot', 'spread_leg', 'valid'])
    P = P[P.exp.astype(str) == day].drop(columns='exp')
    parts = [SB.txn_minutes(P.iloc[i:i + 100_000], day) for i in range(0, len(P), 100_000)]
    tx = pd.concat([x for x in parts if len(x)], ignore_index=True) if any(len(x) for x in parts) else pd.DataFrame(columns=["m", "cp", "bk", "wiv", "w", "n"])
    tx = tx.groupby(["m", "cp", "bk"], as_index=False).sum() if len(tx) else tx
    C = pd.read_parquet(Z + 'chain_snapshots.parquet', columns=['ts_ms', 'exp', 'strike', 'cp', 'iv', 'delta', 'gamma', 'oi', 'spot'])
    C['exp'] = C.exp.astype(str)
    q = SB.quote_rows(C[C.exp == day], day, day)
    if not len(q): print(day, 'no quote rows'); continue
    stt = SB.states(tx, q, int(spx.index.max()))
    if 'ct' not in stt: print(day, 'no ct'); continue
    prof = {k: v for k, v in sorted(seed.items()) if k < day}
    bs, n = SB.base_window(prof, 15)
    if n < 3: print(day, 'only', n, 'sessions'); continue
    lv = levels_offline(s_all, C, day); lv_all[day] = lv
    al = SB.grade(SB.alerts_taught(stt, q, spxd, bs, lv), spx)
    if len(al):
        for hh in (15, 30, 60):
            al.loc[(al['dir'] == 0) | (al['rule'] == 'PROTECT'), f'pts{hh}'] = np.nan
        al = al.assign(day=day, avg_days=n); al_all.append(al)
        for rule, g in al.groupby('rule'):
            g30 = g[g.pts30.notna()]
            rows.append(dict(day=day, rule=rule, n=int(len(g)), n30=int(len(g30)), pts30=float(g30.pts30.sum()),
                             win30=int((g30.pts30 > 0).sum()), avg_days=n))
    for r in stt.dropna(subset=['q_atm']).to_dict('records'):
        m = int(r['m'])
        if m in spx.index:
            fuel_all.append(dict(day=day, m=m, fuel=SB.fuel_state(r, bs), a30=abs(spx.get(m + 30, np.nan) - spx[m])))
    print(day, 'avg_days', n, 'levels', {k: round(v, 1) for k, v in lv.items()}, 'marks', al.rule.value_counts().to_dict() if len(al) else {})
A = pd.concat(al_all, ignore_index=True) if al_all else pd.DataFrame()
A.to_pickle(S + '/work/sb_taught.pkl')
json.dump({'rows': rows}, open(sys.argv[2], 'w'), indent=0)
print('\nALL MARKS'); print(A[['day', 'm', 'rule', 'dir', 'px', 'pts15', 'pts30', 'pts60', 'why']].round(1).to_string(index=False, max_colwidth=70))
print('\nSUMMARY (walk-forward; 14 Dec in-sample example in the changelog)')
for rule in ('ENTRY', 'RECROSS'):
    for d in (1, -1):
        g = A[(A.rule == rule) & (A.dir == d)]
        if len(g):
            print(f" {rule} {'long' if d > 0 else 'short'}: n {len(g)} days {g.day.nunique()} pts15 {g.pts15.mean():+.2f} pts30 {g.pts30.mean():+.2f}"
                  f" pts60 {g.pts60.mean():+.2f} right30 {(g.pts30.dropna() > 0).mean():.0%} sum30 {g.pts30.sum():+.1f}")
e = A[A.rule == 'ENTRY']
if len(e):
    print(f" ENTRY all: n {len(e)} pts30 {e.pts30.mean():+.2f} sum {e.pts30.sum():+.1f} right {(e.pts30.dropna()>0).mean():.0%} | per day:",
          e.groupby('day').pts30.sum().round(1).to_dict())
print(' BELL per day:', A[A.rule == 'BELL'].groupby('day').size().to_dict())
F = pd.DataFrame(fuel_all)
if len(F):
    print(' fuel → |30-min move|:', F.groupby('fuel').a30.agg(['count', 'mean']).round(1).to_dict('index'))
    F['dm'] = F.a30 - F.groupby('day').a30.transform('mean')
    print(' fuel → |30-min move| minus same-day mean:', F.groupby('fuel').dm.mean().round(2).to_dict())
