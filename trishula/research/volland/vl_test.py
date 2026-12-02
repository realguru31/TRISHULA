import sys, json, datetime as dt; sys.path.insert(0, "/home/claude/trishula/trishula")
import numpy as np, pandas as pd
from core import volland as VL, signs as SG
D = "days/x/d1202_1200/"; day = "2026-12-02"; ET = "America/New_York"
P = pd.read_parquet(D + "prints.parquet"); P["exp"] = P["exp"].astype(str); P["sym"] = P["sym"].astype(str)
c = pd.read_parquet(D + "chain_snapshots.parquet"); c["exp"] = c["exp"].astype(str)
C5 = pd.read_parquet(D + "candles5.parquet"); legs = json.load(open(D + "legs.json"))
for hh, mm in ((10, 30), (11, 30), (11, 58)):
    now = pd.Timestamp(dt.datetime(2026, 12, 2, hh, mm)).tz_localize(ET); ms = int(now.value // 10**6)
    snap = c[c.ts_ms <= ms].ts_ms.max(); ch = c[(c.ts_ms == snap) & (c.exp == day)]
    S = float(ch.spot.dropna().iloc[-1]); T = (pd.Timestamp(f"{day} 16:00").tz_localize(ET) - now).total_seconds() / (365.25 * 86400)
    p = P[(P.exp == day) & (P.ts_ms <= ms)]
    tb = SG.dsign_table(P[P.ts_ms <= ms], C5, legs, day, ms)
    op = dict(zip(tb.sym.astype(str), tb.seed_dsign))
    for nm, kw in (("tape", {}), ("tape+opening", {"opening": op})):
        bk = VL.dealer_book(p, ch, **kw)
        ex = VL.exposure(bk, S, T)
        cur = VL.aggregate_curve(bk, S, T, 60)
        pdm = VL.paradigm(bk, S, T, 30)
        near = ex[(ex.strike - S).abs() <= 40].set_index("strike")["charm"] / 1e6
        print(f"{hh}:{mm:02d} {nm:13s} S {S:.1f} agg charm/h ${ex.charm.sum()/1e6:+.1f}M vanna ${ex.vanna.sum()/1e6:+.1f}M gamma ${ex.gamma.sum()/1e6:+.1f}M · {pdm['name']} (calls {pdm['calls']:+.0f} puts {pdm['puts']:+.0f}) · LIS {[round(x) for x in VL.lines_in_sand(cur)]} · prem ${bk.prem.sum()/1e6:+.2f}M")
    print("   charm by strike $M/h:", near.round(2).to_dict())
s = pd.read_parquet(D + "spx1m.parquet"); s["t"] = pd.to_datetime(s.ts_ms, unit="ms", utc=True).dt.tz_convert(ET)
s = s[s.t.dt.date == dt.date(2026, 12, 2)]; print("SPX 9:30→12:00:", s.iloc[0].open, "→", s.iloc[-1].close, "range", s.low.min(), s.high.max())
