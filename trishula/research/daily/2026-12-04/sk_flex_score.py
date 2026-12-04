import numpy as np, pandas as pd
D = "/tmp/claude-0/-home-claude-trishula/6510c071-c1cb-5f11-938b-c7831b3793ce/scratchpad/work/sk/"
F = pd.read_pickle(D + "flex.pkl"); spx = pd.read_pickle(D + "spxd.pkl")
days = list(spx); ev = []
for i, day in enumerate(days):
    g = F[F.day == day].set_index("m").sort_index()
    if i < 3:
        continue
    prev = F[F.day.isin(days[:i])]
    mu = prev.groupby("b")[["tc_flex", "tp_flex"]].mean()
    p90 = prev.groupby("b")[["qc_flex", "qp_flex"]].quantile(.9)
    px = spx[day]
    last = {k: -999 for k in ("F1", "F2", "A1", "A2")}
    q = g[g.qm.notna()].drop_duplicates("qm").set_index("qm")[["qc_flex", "qp_flex", "q_atm"]]
    f1_prev = 0
    for m, r in g.iterrows():
        if m > 930 or not (px.get(m) == px.get(m)):
            continue
        b = r.b; out = []
        f1 = 0
        if b in mu.index and r.tc_flex == r.tc_flex and r.tp_flex == r.tp_flex:
            pu, cu = r.tp_flex > mu.at[b, "tp_flex"], r.tc_flex > mu.at[b, "tc_flex"]
            f1 = 1 if pu and not cu else -1 if cu and not pu else 0
        if f1 and f1 != f1_prev and m - last["F1"] >= 20:
            out.append(("F1", f1)); last["F1"] = m
        f1_prev = f1
        qq = q[q.index <= m]
        if f1 and len(qq) >= 3 and b in p90.index and m - last["F2"] >= 20:
            a, pk, c = qq.iloc[-3], qq.iloc[-2], qq.iloc[-1]
            for col in ("qc_flex", "qp_flex"):
                if pk[col] > p90.at[b, col] and pk[col] > a[col] and pk[col] > c[col] and qq.index[-2] > m - 15:
                    out.append(("F2", f1)); last["F2"] = m; break
        w = qq[qq.index > m - 30]["q_atm"].dropna()
        if len(w) >= 3:
            mx, mn, cur = w.max(), w.min(), w.iloc[-1]
            if cur <= .85 * mx and mx >= 1.10 * mn and w.idxmax() > w.idxmin() and m - last["A1"] >= 20:
                out.append(("A1", 1)); last["A1"] = m
            if cur >= 1.10 * mn and cur > w.iloc[-2] and m - last["A2"] >= 20:
                d = int(np.sign(px[m] - px.get(m - 15, px[m])))
                if d:
                    out.append(("A2", d)); last["A2"] = m
        for k, d in out:
            ev.append(dict(day=day, m=m, rule=k, d=d, **{f"p{h}": (px.get(m + h, np.nan) - px[m]) * d for h in (15, 30, 60)}))
E = pd.DataFrame(ev); E.to_pickle(D + "flex_ev.pkl")
# nulls: all checkpoints 10:00-15:30 on scored days, drift direction
nul = []
for day in days[3:]:
    px = spx[day]
    for m in range(600, 931, 5):
        nul.append(dict(day=day, f30=px.get(m + 30, np.nan) - px[m]))
N = pd.DataFrame(nul)
print("null |move| @30:", N.f30.abs().mean().round(2), " mean drift @30:", N.f30.mean().round(2))
s = E.groupby("rule").agg(n=("d", "size"), days=("day", "nunique"), long=("d", lambda x: (x > 0).sum()),
                         p15=("p15", "mean"), p30=("p30", "mean"), p60=("p60", "mean"),
                         right30=("p30", lambda x: (x > 0).mean()))
print(s.round(2).to_string())
print(E.groupby(["rule", "day"]).p30.agg(["size", "mean"]).round(1).unstack(0).to_string())
