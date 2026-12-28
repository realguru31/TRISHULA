"""2h FLOW VIEW forward scoring, LOCKED 19 Dec (RESEARCH_LOG §42). App engine core/flowview.py unchanged:
cum = FV.cum_line(p, 15000, 389); lo, hi = FV.band(cum, "30-min z", 1.4); flips = FV.flips(p, px, 389, 50000, cum, lo, hi).
Forward days = saved flow days >= 2026-12-21 (state/flowdays/<day>.json). In-sample seed days (1-17 Dec) printed for reference only.
Per flip: SPX 30 / 60 min after the flip minute and after the back-inside-band minute, in the flip direction; counted vs ignored.
(a) trend-day read: cum line one side of 0 from 10:30 (m 60) to the close -> open->close and 10:30->close SPX; 0-crossings after 10:30.
(b) absorption: 15-min tier-1 flow burst |z| >= 2 vs the session so far (expanding, >= 30 obs) while |SPX 15-min move| < 0.5 x the
    session-so-far median 15-min |move| -> fade the flow; SPX 60 min after; >= 20 min apart.
usage: python3 fv.py <scratchpad>"""
import sys, json, glob, os
S = sys.argv[1]; sys.path.insert(0, S + '/app/trishula')
import numpy as np, pandas as pd
from core import flowview as FV

def load_state(day):
    j = json.load(open(f"{S}/state/flowdays/{day}.json"))
    p = pd.DataFrame(j["p"], columns=["sec", "strike", "cp", "prem", "dir"])
    return p, np.array([np.nan if v is None else v for v in j["spx"]], float), j.get("thin")

seed = sorted(pd.read_parquet(FV.SEED, columns=["day"])["day"].unique())
state = sorted(os.path.basename(f)[:-5] for f in glob.glob(S + "/state/flowdays/*.json"))
rows, days = [], []
for day in sorted(set(seed) | set(state)):
    if day in state: p, px, thin = load_state(day)
    else: (p, px), thin = FV.load_day(day), False
    fwd = day >= "2026-12-21"
    pxs = pd.Series(px).ffill().values
    cum = FV.cum_line(p, 15000, 389); lo, hi = FV.band(cum, "30-min z", 1.4)
    F = FV.flips(p, px, 389, 50000, cum, lo, hi)
    def ah(m, k):
        j = m + k
        return pxs[j] - pxs[m] if m is not None and j < len(pxs) and np.isfinite(pxs[j]) else np.nan
    for f in F:
        r = dict(day=day, fwd=fwd, t=FV.hhmm(f['m']), side=f['side'], counts=f['counts'], spx=round(f['spx'], 2),
                 f30=f['side'] * ah(f['m'], 30), f60=f['side'] * ah(f['m'], 60),
                 back=FV.hhmm(f['back']) if f['back'] is not None else None,
                 b30=f['side'] * ah(f['back'], 30) if f['back'] is not None else np.nan,
                 b60=f['side'] * ah(f['back'], 60) if f['back'] is not None else np.nan)
        rows.append(r)
    # (a) trend-day read
    c = cum[60:]; side = 1 if (c > 0).all() else (-1 if (c < 0).all() else 0)
    s = np.sign(c); s = s[s != 0]; xc = int((np.diff(s) != 0).sum())
    o2c = pxs[389] - pxs[0]; t2c = pxs[389] - pxs[60]
    # (b) absorption
    bu, be = FV.minute_sums(p, 15000, 389); net = bu - be
    n15 = pd.Series(net).rolling(15).sum().values
    z = (pd.Series(n15) - pd.Series(n15).expanding(30).mean()) / pd.Series(n15).expanding(30).std()
    mv15 = pd.Series(pxs).diff(15).values
    med = pd.Series(np.abs(mv15)).expanding(30).median().values
    ab, last = [], -99
    end = 390 if np.isfinite(px).sum() >= 300 else 210   # 24 Dec half day: SPX closes 13:00 (m 210); no absorption entry after close-60
    for m in range(45, end - 60):
        if m - last < 20 or not np.isfinite(z[m]) or abs(z[m]) < 2: continue
        if not (np.isfinite(mv15[m]) and np.isfinite(med[m]) and abs(mv15[m]) < 0.5 * med[m]): continue
        sd = -np.sign(z[m]); ab.append(dict(t=FV.hhmm(m), z=round(float(z[m]), 2), side=int(sd), pts60=sd * ah(m, 60))); last = m
    days.append(dict(day=day, fwd=fwd, thin=thin, n_prints=len(p), cum_end=round(float(cum[-1]), 2), held=side, x_after1030=xc,
                     o2c=round(o2c, 1), t2c=round(t2c, 1), absorb=ab))
R = pd.DataFrame(rows); D = pd.DataFrame(days)
pd.set_option('display.width', 220)
print("FLIPS (all days; fwd = forward from 21 Dec)"); print(R.round(1).to_string(index=False))
for nm, q in (("IN-SAMPLE 1-17 Dec", R[~R.fwd]), ("FORWARD >= 21 Dec", R[R.fwd])):
    for cn, g in (("counted", q[q.counts]), ("ignored", q[~q.counts])):
        if not len(g): print(f"{nm} {cn}: none"); continue
        print(f"{nm} {cn}: n {len(g)} · @30 hit {(g.f30 > 0).mean():.0%} avg {g.f30.mean():+.1f} · @60 hit {(g.f60 > 0).mean():.0%} avg {g.f60.mean():+.1f}"
              f" · from back-inside @30 {g.b30.mean():+.1f} @60 {g.b60.mean():+.1f} (n {g.b60.notna().sum()}) · days + @60 {int((g.groupby('day').f60.sum() > 0).sum())}/{g.day.nunique()}")
print("\nDAY READ"); print(D.drop(columns=['absorb']).to_string(index=False))
print("\nABSORPTION")
for d in days:
    for a in d['absorb']: print(d['day'], 'fwd' if d['fwd'] else 'ins', a)
A = pd.DataFrame([dict(day=d['day'], fwd=d['fwd'], **a) for d in days for a in d['absorb']])
for nm, q in (("in-sample", A[~A.fwd]), ("forward", A[A.fwd])):
    if len(q): print(f"absorption {nm}: n {len(q)} hit {(q.pts60 > 0).mean():.0%} avg {q.pts60.mean():+.1f}")
