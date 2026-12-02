import sys, json, time; sys.path.insert(0, "/home/claude/trishula/trishula")
import numpy as np, pandas as pd
from core import volland_alerts as VA
X = "/tmp/claude-0/-home-claude/dee3bb00-9e12-54e5-970a-89cb0441116b/scratchpad/days/x/"
DAYS = {"2026-11-12": "trishula_day_20261112_close", "2026-11-16": "trishula_day_20261116_close", "2026-11-18": "trishula_day_20261118_close",
        "2026-11-20": "trishula_day_20261120_close", "2026-11-23": "trishula_day_20261123_1400", "2026-11-24": "d1124_1400full",
        "2026-11-25": "d1125_1400", "2026-11-30": "d1130_1530", "2026-12-01": "d1201_close", "2026-12-02": "d1202_1200"}
ET = "America/New_York"; allg = []
for day, d in DAYS.items():
    t = time.time()
    P = pd.read_parquet(X + d + "/prints.parquet", columns=["ts_ms", "sym", "exp", "aggr", "size", "px", "spread_leg"])
    P = P[P.exp.astype(str) == day].copy(); P["sym"] = P.sym.astype(str)
    C = pd.read_parquet(X + d + "/chain_snapshots.parquet", columns=["ts_ms", "exp", "sym", "strike", "cp", "iv", "oi", "spot"])
    s = pd.read_parquet(X + d + "/spx1m.parquet"); tt = pd.to_datetime(s.ts_ms, unit="ms", utc=True).dt.tz_convert(ET)
    s = s[tt.dt.strftime("%Y-%m-%d") == day]; mm = (tt[s.index].dt.hour * 60 + tt[s.index].dt.minute).values
    spx = pd.DataFrame({"c": s.close.values, "h": s.high.values, "l": s.low.values}, index=mm).groupby(level=0).agg({"c": "last", "h": "max", "l": "min"})
    o = float(s.open.iloc[0]) if len(s) else None
    # opening straddle: ATM call+put mid at first snapshot >= 09:30
    c0 = C[(C.exp.astype(str) == day)]; c0 = c0[c0.ts_ms >= VA._t0_ms(day)]
    ostr = None
    if len(c0) and o:
        f = c0[c0.ts_ms == c0.ts_ms.min()]; k = round(o / 5) * 5
        try:
            full = pd.read_parquet(X + d + "/chain_snapshots.parquet", columns=["ts_ms", "exp", "strike", "cp", "bid", "ask"])
            f2 = full[(full.ts_ms == f.ts_ms.iloc[0]) & (full.exp.astype(str) == day) & (full.strike == k)]
            ostr = float(((f2.bid + f2.ask) / 2).sum()) if len(f2) == 2 else None
        except Exception: pass
    st = VA.states(P, C, day, day, spx, int(spx.index.max()))
    al = VA.grade(VA.alerts(st, spx, o, ostr), spx)
    if len(al): allg.append(al.assign(day=day))
    print(day, "steps", len(st), "alerts", len(al), f"open strad {ostr}", f"{time.time()-t:.0f}s", flush=True)
    if len(al): print(al[["m", "kind", "dir", "px", "target", "stop", "pts15", "pts30", "pts60", "result"]].assign(m=lambda x: x.m.map(lambda v: f"{v//60}:{v%60:02d}")).round(1).to_string(index=False))
A = pd.concat(allg, ignore_index=True); A.to_pickle("va_alerts.pkl")
print("\nSUMMARY (directional alerts):")
D = A[A.dir != 0]
print(D.groupby("kind").agg(n=("m", "size"), days=("day", "nunique"), pts15=("pts15", "mean"), pts30=("pts30", "mean"), pts60=("pts60", "mean"),
      hit30=("pts30", lambda x: (x > 0).mean()), target=("result", lambda x: (x == "target").sum()), stop=("result", lambda x: (x == "stop").sum())).round(2).to_string())
