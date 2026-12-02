import sys, json; sys.path.insert(0, "/home/claude/trishula/trishula")
import pandas as pd, numpy as np
from core import volland_alerts as VA, skewbot as SB
X = "/tmp/claude-0/-home-claude/dee3bb00-9e12-54e5-970a-89cb0441116b/scratchpad/days/x/d1202_close/"; day = "2026-12-02"; ET = "America/New_York"
s = pd.read_parquet(X + "spx1m.parquet"); tt = pd.to_datetime(s.ts_ms, unit="ms", utc=True).dt.tz_convert(ET)
s = s[tt.dt.strftime("%Y-%m-%d") == day]; mm = (tt[s.index].dt.hour * 60 + tt[s.index].dt.minute).values
spx = pd.DataFrame({"c": s.close.values, "h": s.high.values, "l": s.low.values}, index=mm).groupby(level=0).agg({"c": "last", "h": "max", "l": "min"})
print("SPX open %.1f close %.1f hi %.1f lo %.1f" % (spx.c.iloc[0], spx.c.loc[:959].iloc[-1], spx.h.max(), spx.l.min()))
P = pd.read_parquet(X + "prints.parquet"); P = P[P.exp.astype(str) == day].reset_index(drop=True)
C = pd.read_parquet(X + "chain_snapshots.parquet")
# Volland
pv = P[["ts_ms", "sym", "aggr", "size", "px", "spread_leg"]].copy(); pv["sym"] = pv.sym.astype(str)
cv = C[C.exp.astype(str) == day][["ts_ms", "exp", "sym", "strike", "cp", "iv", "oi", "spot"]]
st_ = VA.states(pv, cv, day, day, spx, 955)
c0 = cv[cv.ts_ms <= SB.t0_ms(day) + 5 * 60_000]
o_px = float(spx.c.iloc[0]); 
snap = cv[cv.ts_ms == cv.ts_ms[cv.ts_ms >= SB.t0_ms(day)].min()]; k = snap.iloc[(snap.strike - o_px).abs().argsort()].strike.iloc[0]
o_strad = None
pp = P[(P.strike == k) & (P.ts_ms <= SB.t0_ms(day) + 5 * 60_000)]
if len(pp): o_strad = float(pp[pp.cp > 0].px.median() + pp[pp.cp < 0].px.median())
al = VA.grade(VA.alerts(st_, spx, o_px, o_strad), spx)
print("\nVOLLAND paradigms:", st_.paradigm.value_counts().to_dict(), "open straddle", o_strad)
print(al[["m", "kind", "dir", "px", "target", "stop", "pts15", "pts30", "pts60", "result"]].round(1).to_string())
# SkewBot
tx = SB.txn_minutes(P, day); q = SB.quote_rows(C, day, day); stt = SB.states(tx, q, 930)
sp = spx["c"]; sa = SB.grade(SB.alerts(stt, sp, SB.base()), sp)
print("\nSKEWBOT"); print(sa[["m", "rule", "dir", "px", "pts15", "pts30", "pts60"]].round(1).to_string() if len(sa) else "none")
ts = [SB.tilt_state(r, SB.base()) for r in stt.to_dict("records")]
stt["ts"] = ts; stt["f30"] = [sp.get(m + 30, np.nan) - sp.get(m, np.nan) for m in stt.m]
for v in (1, -1):
    x = stt[stt.ts == v]; print("tilt", "longs" if v > 0 else "shorts", len(x), "checkpoints, pts@30", round((x.f30 * v).mean(), 1), "right", round(((x.f30 * v) > 0).mean(), 2))
al.to_pickle("/tmp/claude-0/-home-claude/dee3bb00-9e12-54e5-970a-89cb0441116b/scratchpad/va_1202.pkl"); sa.to_pickle("/tmp/claude-0/-home-claude/dee3bb00-9e12-54e5-970a-89cb0441116b/scratchpad/sb_1202.pkl")
