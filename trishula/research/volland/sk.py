import sys, json, glob, datetime as dt; sys.path.insert(0, "/home/claude/trishula/trishula")
import numpy as np, pandas as pd
from core import volland as VL
X = "/tmp/claude-0/-home-claude/dee3bb00-9e12-54e5-970a-89cb0441116b/scratchpad/days/x/"
DAYS = {"2026-11-12": "trishula_day_20261112_close", "2026-11-16": "trishula_day_20261116_close", "2026-11-18": "trishula_day_20261118_close",
        "2026-11-20": "trishula_day_20261120_close", "2026-11-23": "trishula_day_20261123_1400", "2026-11-24": "d1124_1400full",
        "2026-11-25": "d1125_1400", "2026-11-30": "d1130_1530", "2026-12-01": "d1201_close", "2026-12-02": "d1202_1200"}
ET = "America/New_York"
def fd(side, target):
    side = side.sort_values("ad")
    return np.interp(target, side.ad.values, side.iv.values) if len(side) >= 2 and side.ad.min() <= target <= side.ad.max() else np.nan
rows, spx, para = [], {}, []
for day, d in DAYS.items():
    c = pd.read_parquet(X + d + "/chain_snapshots.parquet", columns=["ts_ms", "exp", "strike", "cp", "iv", "delta", "spot"])
    c = c[(c.exp.astype(str) == day) & c.iv.between(0.01, 3) & c.delta.notna()]
    s = pd.read_parquet(X + d + "/spx1m.parquet"); t = pd.to_datetime(s.ts_ms, unit="ms", utc=True).dt.tz_convert(ET)
    s = s[t.dt.strftime("%Y-%m-%d") == day]; mm = (t[s.index].dt.hour * 60 + t[s.index].dt.minute).values
    px = pd.Series(s.close.values, index=mm).groupby(level=0).last().reindex(range(570, 961)).ffill()
    hi = pd.Series(s.high.values, index=mm).groupby(level=0).max().reindex(range(570, 961)); lo = pd.Series(s.low.values, index=mm).groupby(level=0).min().reindex(range(570, 961))
    spx[day] = (px, hi, lo)
    for ts, g in c.groupby("ts_ms"):
        m = pd.Timestamp(ts, unit="ms", tz="UTC").tz_convert(ET); mi = m.hour * 60 + m.minute
        if mi < 570 or mi > 960: continue
        S = g.spot.dropna().median()
        if not S == S: continue
        k0 = g.strike.iloc[(g.strike - S).abs().argsort()].iloc[0]; atm = g[g.strike == k0].iv.mean()
        cl = g[(g.cp > 0) & (g.strike > S)].assign(ad=lambda x: x.delta.abs()); pt = g[(g.cp < 0) & (g.strike < S)].assign(ad=lambda x: x.delta.abs())
        rows.append(dict(day=day, m=mi, atm=atm, c25=fd(cl, .25), c10=fd(cl, .10), p25=fd(pt, .25), p10=fd(pt, .10)))
    # S2 paradigm at 10:30
    try:
        P = pd.read_parquet(X + d + "/prints.parquet", columns=["ts_ms", "sym", "exp", "aggr", "size", "px", "spread_leg"])
        P = P[P.exp.astype(str) == day]; P["sym"] = P.sym.astype(str)
        now = pd.Timestamp(f"{day} 10:30").tz_localize(ET); ms = int(now.value // 10**6)
        cc = pd.read_parquet(X + d + "/chain_snapshots.parquet"); cc = cc[(cc.exp.astype(str) == day) & (cc.ts_ms <= ms)]
        if len(cc):
            ch = cc[cc.ts_ms == cc.ts_ms.max()]; S = float(ch.spot.dropna().median()); T = 5.5 / (365.25 * 24)
            pdm = VL.paradigm(VL.dealer_book(P[P.ts_ms <= ms], ch), S, T, 30)
            para.append(dict(day=day, paradigm=pdm["name"], calls=round(pdm["calls"]), puts=round(pdm["puts"]),
                             to_close=px.loc[959] - px.loc[630], rng_rest=hi.loc[631:].max() - lo.loc[631:].min()))
    except Exception as e:
        para.append(dict(day=day, paradigm="ERR " + str(e)[:40]))
    print(day, "done", flush=True)
F = pd.DataFrame(rows); F["ct"] = (F.c25 - F.atm) / F.atm; F["pt"] = -(F.p25 - F.atm) / F.atm; F["b"] = ((F.m - 570) // 30).clip(0, 12)
F.to_pickle("tilts.pkl"); pd.DataFrame(para).to_pickle("para.pkl")
days = list(DAYS); ev = []
for i, day in enumerate(days):
    if i < 3: continue
    prev = F[F.day.isin(days[:i])].groupby("b")[["ct", "pt"]].mean()
    g = F[(F.day == day)].copy(); g = g[(g.m >= 600) & (g.m <= 900) & (g.m % 5 == 0)]
    px, hi, lo = spx[day]
    for r in g.itertuples():
        a = prev.loc[r.b] if r.b in prev.index else None
        if a is None or not (r.ct == r.ct and r.pt == r.pt): continue
        cu, pu = r.ct > a.ct, r.pt > a.pt
        st = "BEAR" if cu and pu else "BULL" if (not cu and not pu) else "RANGE" if (cu and not pu) else "WHIPPY"
        f30 = px.get(r.m + 30, np.nan) - px.get(r.m, np.nan); f60 = px.get(r.m + 60, np.nan) - px.get(r.m, np.nan)
        rg = hi.loc[r.m + 1:r.m + 60].max() - lo.loc[r.m + 1:r.m + 60].min()
        ev.append(dict(day=day, m=r.m, state=st, f30=f30, f60=f60, rng60=rg))
E = pd.DataFrame(ev); E.to_pickle("ev.pkl")
dr = {"BULL": 1, "BEAR": -1}
print("\nS1 tilt states (checkpoints every 5 min 10:00–15:00, averages from earlier days only):")
for d_, g in E.groupby("day"):
    base30 = g.f30.mean(); base_r = g.rng60.mean()
    parts = []
    for s_, h in g.groupby("state"):
        if s_ in dr: parts.append(f"{s_} n{len(h)} edge30 {((h.f30 - base30) * dr[s_]).mean():+.1f} raw30 {(h.f30 * dr[s_]).mean():+.1f}")
        else: parts.append(f"{s_} n{len(h)} rng60 {h.rng60.mean() - base_r:+.1f}")
    print(d_, " | ".join(parts))
tot = []
for s_ in ("BULL", "BEAR"):
    h = E[E.state == s_]; base = E.groupby("day").f30.transform("mean")[h.index]
    tot.append(f"{s_} n{len(h)} days {h.day.nunique()} edge30 {((h.f30 - base) * dr[s_]).mean():+.2f} hit {((h.f30 * dr[s_]) > 0).mean():.0%}")
for s_ in ("RANGE", "WHIPPY"):
    h = E[E.state == s_]; base = E.groupby("day").rng60.transform("mean")[h.index]
    tot.append(f"{s_} n{len(h)} rng60 vs day mean {(h.rng60 - base).mean():+.2f}")
print("ALL:", " | ".join(tot))
print("\nS2 Volland paradigm at 10:30:"); print(pd.DataFrame(para).to_string(index=False))
