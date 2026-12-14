import pandas as pd, numpy as np, os
ET = "America/New_York"; X = "days/x/"
DAYS = {"2026-11-24": "d1124_1400full", "2026-11-25": "d1125_1400", "2026-11-30": "d1130_1530", "2026-12-01": "d1201_close",
        "2026-12-02": "d1202_close", "2026-12-03": "d1203_close", "2026-12-04": "d1204_1530", "2026-12-08": "d1208_close",
        "2026-12-09": "trishula_day_20261209_close", "2026-12-11": "trishula_day_20261211_close", "2026-12-14": "d1214_1200",
        "2026-11-18": "trishula_day_20261118_close", "2026-11-20": "trishula_day_20261120_close", "2026-11-23": "trishula_day_20261123_1400",
        "2026-11-16": "trishula_day_20261116_close", "2026-11-12": "trishula_day_20261112_close"}
rng = np.random.default_rng(0); rows, ctrl, cover = [], [], []
for day, d in sorted(DAYS.items()):
    Z = X + d + "/"
    if not os.path.exists(Z + "prints.parquet") or not os.path.exists(Z + "es1m.parquet"):
        continue
    prev = pd.Timestamp(day) - pd.tseries.offsets.BDay(1)
    s0, s1 = prev + pd.Timedelta(hours=20, minutes=15), pd.Timestamp(day) + pd.Timedelta(hours=9, minutes=25)
    P = pd.read_parquet(Z + "prints.parquet", columns=["ts_ms", "exp", "px", "size", "aggr", "valid"])
    P["t"] = pd.to_datetime(P.ts_ms, unit="ms", utc=True).dt.tz_convert(ET).dt.tz_localize(None)
    nxt = (pd.Timestamp(day) + pd.tseries.offsets.BDay(1)).strftime("%Y-%m-%d")
    P = P[(P.t >= s0) & (P.t < s1) & P.exp.astype(str).isin([day, nxt]) & P.valid.fillna(True).astype(bool)]
    es = pd.read_parquet(Z + "es1m.parquet"); es["t"] = pd.to_datetime(es.ts_ms, unit="ms", utc=True).dt.tz_convert(ET).dt.tz_localize(None)
    es = es.set_index("t").sort_index()
    eo = es.loc[s0:s1 + pd.Timedelta(hours=2)]
    cover.append((day, len(P), len(eo.loc[s0:s1])))
    if len(P) < 2000 or len(eo.loc[s0:s1]) < 600:
        continue
    prem = (np.sign(pd.to_numeric(P.aggr, errors="coerce").fillna(0)) * P["size"] * P.px.astype(float) * 100)
    b = pd.DataFrame({"prem": prem.values}, index=P.t).prem.resample("15min").sum()
    hi = eo.high.resample("15min").max(); lo = eo.low.resample("15min").min(); cl = eo.close.resample("15min").last()
    g = pd.DataFrame({"prem": b, "hi": hi, "lo": lo, "cl": cl}).loc[s0.floor("15min"):s1].dropna(subset=["cl"])
    g["prem"] = g.prem.fillna(0); g["cum"] = g.prem.cumsum()
    done = set()
    for k in range(4, len(g)):                          # first hour sets the range
        r = g.iloc[k]; past = g.iloc[:k]
        t_ = g.index[k] + pd.Timedelta(minutes=15)
        for side, newpx, newflow in ((-1, r.hi > past.hi.max(), r.cum < past.cum.min()),
                                     (1, r.lo < past.lo.min(), r.cum > past.cum.max())):
            if side in done or not (newpx and newflow):
                continue
            done.add(side)
            px0 = float(es.close.asof(t_))
            out = {f"p{h}": (float(es.close.asof(t_ + pd.Timedelta(minutes=h))) - px0) * side for h in (30, 60, 120)}
            rows.append(dict(day=day, t=t_, side="short at new high" if side < 0 else "long at new low", **{k_: round(v, 2) for k_, v in out.items()}))
    for _ in range(40):                                  # same-session random times, random side
        t_ = s0 + pd.Timedelta(minutes=int(rng.integers(60, int((s1 - s0).total_seconds() // 60))))
        sd = rng.choice([-1, 1]); px0 = float(es.close.asof(t_))
        ctrl.append({f"p{h}": (float(es.close.asof(t_ + pd.Timedelta(minutes=h))) - px0) * sd for h in (30, 60, 120)})
print(pd.DataFrame(cover, columns=["day", "overnight prints", "ES minutes"]).to_string(index=False))
R = pd.DataFrame(rows); C = pd.DataFrame(ctrl)
print(R.to_string(index=False))
if len(R):
    print("\nR-AG1:", len(R), "signals on", R.day.nunique(), "sessions · mean pts", R[["p30", "p60", "p120"]].mean().round(2).to_dict(),
          "· right", (R[["p30", "p60", "p120"]] > 0).mean().round(2).to_dict())
    print("random control mean |move|", C.abs().mean().round(2).to_dict())
R.to_csv("ag1214/rag1_events.csv", index=False)
