"""N85-N87 (prereg.txt, committed 8a3225a2f before this file existed): the v0.55.0 Ladder engine (core/ladder.py) vs SPX.
usage: python3 ladder_test.py <this dir>"""
import sys; sys.path.insert(0, sys.argv[1]); from common import *
from core import ladder as LD
ET = 'America/New_York'
rng = np.random.default_rng(31)
seed = pd.read_parquet(S + '/app/trishula/core/data/ladder_days.parquet')


def saved(day, sign):
    p = seed[(seed.day == day) & (seed.sign == sign)]
    if len(p):
        return LD._unpack(json.loads(p.blob.iloc[0]))
    f = f'{S}/state/ladderdays/{day}.json'
    if os.path.exists(f):
        j = json.load(open(f))
        if j.get('signs', {}).get(sign):
            return LD._unpack(j['signs'][sign])
    return None


def rebuild(day, z):
    c = pd.read_parquet(f'{S}/{z}/chain_snapshots.parquet')
    c = c[c.exp.astype(str) == day]
    t0 = LD._open_ms(day); fr = []
    for ts in sorted(c.ts_ms.unique()):
        m = (int(ts) - t0) / 60000.0
        if m < 0 or m >= LD.N: continue
        if fr and m - fr[-1]['m'] < LD.STEP_MIN - 0.25: continue
        f = LD.frame(c[c.ts_ms == ts], m)
        if f is not None: fr.append(f)
    return fr


def spx(day, z):
    s = pd.read_parquet(f'{S}/{z}/spx1m.parquet')
    t = pd.to_datetime(s.ts_ms, unit='ms', utc=True).dt.tz_convert(ET)
    keep = (t.dt.date == pd.Timestamp(day).date()).values
    s = s[keep].copy(); t = t[keep]
    s['mm'] = (t.dt.hour * 60 + t.dt.minute - 570).values
    s = s[(s.mm >= 0) & (s.mm < 390)].drop_duplicates('mm', keep='last').set_index('mm').sort_index()
    return s.reindex(range(390))


alldays = sorted(set(seed.day.unique()) | {f[:-5] for f in os.listdir(S + '/state/ladderdays')} | set(ZIPS))
R85, R86, R87, src = [], [], [], {}
for day in alldays:
    z = ZIPS.get(day)
    if z is None: continue                    # need SPX from a zip
    px = spx(day, z)
    if px.close.notna().sum() < 120: continue
    for sign in ['naive', 'single-leg', 'all prints']:
        fr = saved(day, sign)
        how = 'saved'
        if fr is None:
            if sign != 'naive': continue
            fr = rebuild(day, z); how = 'rebuilt'
        if not fr or len(fr) < 10: continue
        L = LD.build(fr)
        if sign == 'naive': src[day] = (how, len(fr), round(L.m.min()))
        c = px.close
        def live(t):
            r = L[L.m <= t]
            return r.iloc[-1] if len(r) else None
        # N85
        for t in (90, 150, 210, 270, 330):
            r = live(t)
            if r is None or r.king is None or not np.isfinite(r.king) or not np.isfinite(c.get(t, np.nan)): continue
            if t - r.m > 15: continue                 # stale frame (gap in snapshots)
            d = r.king - c[t]
            if abs(d) < 5: continue
            e = min(t + 60, 389)
            if not np.isfinite(c[e]): continue
            mv = c[e] - c[t]
            R85.append(dict(day=day, sign=sign, t=t, side=np.sign(d), dist=d, pts=np.sign(d) * mv, long=mv))
        # N86
        done = set()
        for t in range(31, 359):
            if len(done) == 2: break
            r = live(t - 1)                            # level known before this minute
            if r is None or t - 1 - r.m > 15 or not np.isfinite(c.get(t, np.nan)): continue
            hi, lo = px.high[t], px.low[t]
            for side, lvl, hitc in ((-1, r.ceil, lambda: hi >= r.ceil), (1, r.floor, lambda: lo <= r.floor)):
                if side in done or lvl is None or not np.isfinite(lvl): continue
                if hitc():
                    done.add(side)
                    if np.isfinite(c.get(t + 30, np.nan)):
                        R86.append(dict(day=day, sign=sign, t=t, side=side, lvl=lvl, pts=side * (c[t + 30] - c[t])))
        # N87
        for t in range(30, 331, 30):
            r = live(t)
            if r is None or t - r.m > 15 or not np.isfinite(r.gamma_at): continue
            w = px.iloc[t + 1:t + 61]
            if w.close.notna().sum() < 50: continue
            R87.append(dict(day=day, sign=sign, t=t, g=np.sign(r.gamma_at), rng=w.high.max() - w.low.min()))

print('frame source (naive):', src)
A = pd.DataFrame(R85); B = pd.DataFrame(R86); C = pd.DataFrame(R87)
A.to_csv(sys.argv[1] + '/out/n85.csv', index=False); B.to_csv(sys.argv[1] + '/out/n86.csv', index=False); C.to_csv(sys.argv[1] + '/out/n87.csv', index=False)
for sign in ['naive', 'single-leg', 'all prints']:
    a = A[A.sign == sign]
    if len(a):
        dm = a.groupby('day').pts.sum()
        null = [ (dm * rng.choice([-1, 1], len(dm))).sum() for _ in range(5000)]
        p = np.mean(np.array(null) >= dm.sum())
        print(f"\nN85 {sign}: n {len(a)} days {a.day.nunique()} hit {(a.pts>0).mean():.0%} mean {a.pts.mean():+.2f} sum {a.pts.sum():+.1f} | always-long same windows {a.long.mean():+.2f} | sign-flip p {p:.3f} | days+ {(dm>0).sum()}/{len(dm)}")
        print('   by side:', a.groupby('side').pts.agg(['count', 'mean']).round(2).to_dict())
        print('   31 Dec:', a[a.day == '2026-12-31'][['t', 'dist', 'pts']].round(1).to_dict('records'))
    b = B[B.sign == sign]
    if len(b):
        print(f"N86 {sign}: n {len(b)} days {b.day.nunique()} hit {(b.pts>0).mean():.0%} mean {b.pts.mean():+.2f} sum {b.pts.sum():+.1f} | ceil short {b[b.side<0].pts.mean():+.2f} n {(b.side<0).sum()} · floor long {b[b.side>0].pts.mean():+.2f} n {(b.side>0).sum()}")
        print('   31 Dec:', b[b.day == '2026-12-31'][['t', 'side', 'lvl', 'pts']].round(1).to_dict('records'))
    cc = C[C.sign == sign].copy()
    if len(cc):
        cc['y'] = cc.rng / cc.groupby('day').rng.transform('median')
        obs = cc[cc.g < 0].y.mean() - cc[cc.g > 0].y.mean()
        null = []
        for _ in range(2000):
            g = cc.groupby('day').g.transform(lambda s: rng.permutation(s.values))
            null.append(cc[g < 0].y.mean() - cc[g > 0].y.mean())
        p = np.nanmean(np.array(null) >= obs)
        print(f"N87 {sign}: checks {len(cc)} days {cc.day.nunique()} | neg γ n {(cc.g<0).sum()} y {cc[cc.g<0].y.mean():.2f} · pos γ n {(cc.g>0).sum()} y {cc[cc.g>0].y.mean():.2f} · diff {obs:+.2f} · shuffle p {p:.3f}")
        print('   31 Dec:', cc[cc.day == '2026-12-31'][['t', 'g', 'rng']].round(1).to_dict('records'))
