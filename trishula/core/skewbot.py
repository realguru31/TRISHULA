"""v0.46.0 EXPERIMENTAL · SkewBot-method 0DTE vol-surface signals (docs.skewbot.com + their playbook videos).

What SkewBot reads (their docs): TILT = steepness of each wing (25-delta vol vs ATM), compared with its own average for the
same half-hour over recent sessions; FLEX = curvature of each wing; both computed from QUOTES and from TRADES (vols
implied by the prices actually traded, "txn"). Their playbook (research/volland/prereg.txt, pre-registered 2 Dec):
    tilt     both tilts under average → longs · both over → shorts (shown as background; no marker)
    F1       trade-implied put flex above average (call not) → LONG · call flex above (put not) → SHORT
    F2       ENTRY = a quote-flex spike (a peak above its 90th pct, known one snapshot later) while F1 is on → F1's side
    A1       ATM vol dumping after a spike → LONG (reversion bid)
    A2       ATM vol rising → follow SPX's last-15-min move (continuation)
Everything is evaluated every 5 min from 10:00 with only the data known at that minute (never repaints).
Ours, not SkewBot's numbers: our chain snapshots (5-min) and our tape; trade IV = Black-Scholes from each single-leg print.
Track record replayed on the saved days sits next to the alerts (core/data/skewbot_track.json) — read it first.
"""
from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd
from scipy.stats import norm

YR = 365.25 * 86400
STEP, START, END, COOL, WIN = 5, 600, 930, 20, 15
BK = (("atm", .40, .60), ("d25", .18, .32), ("d10", .05, .15))
DATA = os.path.join(os.path.dirname(__file__), "data")


def _bs(S, K, T, v, cp):
    sq = v * np.sqrt(T)
    d1 = (np.log(S / K) + .5 * v * v * T) / sq
    d2 = d1 - sq
    c = S * norm.cdf(d1) - K * norm.cdf(d2)
    return np.where(cp > 0, c, c - S + K), np.where(cp > 0, norm.cdf(d1), norm.cdf(d1) - 1)


def implied(px, S, K, T, cp):
    """Vectorised bisection (45 steps, 0.01–4.00). → iv, delta."""
    lo, hi = np.full(len(px), .01), np.full(len(px), 4.0)
    for _ in range(45):
        mid = (lo + hi) / 2
        p, _ = _bs(S, K, T, mid, cp)
        up = p > px
        hi = np.where(up, mid, hi)
        lo = np.where(up, lo, mid)
    v = (lo + hi) / 2
    _, d = _bs(S, K, T, v, cp)
    return v, d


def t0_ms(day: str) -> int:
    return int(pd.Timestamp(f"{day} 09:30").tz_localize("America/New_York").value // 10**6)


def txn_minutes(prints: pd.DataFrame, day: str) -> pd.DataFrame:
    """Single-leg 0DTE prints → per minute × side × delta bucket: Σ size·IV, Σ size, n (trade-implied IV)."""
    cols = ["m", "cp", "bk", "wiv", "w", "n"]
    if prints is None or not len(prints):
        return pd.DataFrame(columns=cols)
    t0 = t0_ms(day)
    P = prints
    keep = (P["px"].astype(float) >= .10) & P["spot"].notna() & (P["ts_ms"] >= t0 + 15 * 60_000) & (P["ts_ms"] <= t0 + 361 * 60_000)
    if "spread_leg" in P:
        keep &= ~P["spread_leg"].fillna(False).astype(bool)
    if "valid" in P:
        keep &= P["valid"].fillna(True).astype(bool)
    P = P.loc[keep, ["ts_ms", "strike", "cp", "px", "size", "spot"]]
    if not len(P):
        return pd.DataFrame(columns=cols)
    T = np.maximum((t0 + 390 * 60_000 - P["ts_ms"].values) / 1000, 300) / YR
    S, K, cp = P["spot"].values.astype(float), P["strike"].values.astype(float), P["cp"].values
    iv, de = implied(P["px"].values.astype(float), S, K, T, cp)
    ad = np.abs(de)
    ok = (ad >= .03) & (ad <= .60) & (iv > .03) & (iv < 3) & (((cp > 0) & (K >= S)) | ((cp < 0) & (K <= S)) | (ad >= .40))
    m = 570 + (P["ts_ms"].values - t0) // 60_000
    bk = np.full(len(P), -1)
    for i, (_, a, b) in enumerate(BK):
        bk[(ad >= a) & (ad <= b)] = i
    ok &= bk >= 0
    w = P["size"].values.astype(float)
    g = pd.DataFrame({"m": m[ok], "cp": cp[ok], "bk": bk[ok], "wiv": (w * iv)[ok], "w": w[ok], "n": 1})
    return g.groupby(["m", "cp", "bk"], as_index=False).sum()


def _fd(side: pd.DataFrame, target: float) -> float:
    side = side.sort_values("ad")
    if len(side) >= 2 and side["ad"].min() <= target <= side["ad"].max():
        return float(np.interp(target, side["ad"].values, side["iv"].values))
    return np.nan


def quote_rows(chain: pd.DataFrame, exp: str, day: str) -> pd.DataFrame:
    """Per chain snapshot (minute): quoted ATM IV, wing buckets (flex) and 25-delta tilts."""
    c = chain[(chain["exp"].astype(str) == exp)]
    c = c[c["iv"].between(.01, 3) & c["delta"].notna()]
    if not len(c):
        return pd.DataFrame()
    t0 = t0_ms(day)
    c = c.assign(m=570 + (c["ts_ms"].values - t0) // 60_000, ad=c["delta"].abs())
    rows = []
    for m, g in c.groupby("m"):
        if m < 570 or m > 960:
            continue
        S = g["spot"].median()
        if not S == S:
            continue
        r = {"qm": int(m)}
        k0 = g["strike"].iloc[(g["strike"] - S).abs().argsort()].iloc[0]
        atm_t = g.loc[g["strike"] == k0, "iv"].mean()
        cl = g[(g["cp"] > 0) & (g["strike"] > S)]
        pt = g[(g["cp"] < 0) & (g["strike"] < S)]
        r["ct"] = (_fd(cl, .25) - atm_t) / atm_t
        r["pt"] = -(_fd(pt, .25) - atm_t) / atm_t
        o = g[((g["cp"] > 0) & (g["strike"] >= S)) | ((g["cp"] < 0) & (g["strike"] <= S)) | (g["ad"] >= .4)]
        for side, sg in (("c", 1), ("p", -1)):
            x = o[o["cp"] == sg]
            for nm, a, b in BK:
                k = (x["ad"] >= a) & (x["ad"] <= b)
                r[f"q{side}_{nm}"] = float(x.loc[k, "iv"].mean()) if k.sum() >= 3 else np.nan
        rows.append(r)
    q = pd.DataFrame(rows)
    if not len(q):
        return q
    q["q_atm"] = q[["qc_atm", "qp_atm"]].mean(axis=1)
    for side in "cp":
        q[f"q{side}_flex"] = ((q[f"q{side}_d10"] + q["q_atm"]) / 2 - q[f"q{side}_d25"]) / q["q_atm"]
    return q


def states(tx: pd.DataFrame, q: pd.DataFrame, upto: int) -> pd.DataFrame:
    """Every STEP minute from START: trailing-15-min trade flex + the latest quote snapshot (≤ 10 min old)."""
    rows = []
    qm = q["qm"].values if len(q) else np.array([])
    for m in range(START, min(upto, END) + 1, STEP):
        r = {"m": m, "b": (m - 570) // 30}
        w = tx[(tx["m"] > m - WIN) & (tx["m"] <= m)] if len(tx) else tx
        atm = []
        for side, sg in (("c", 1), ("p", -1)):
            for i, (nm, _, _) in enumerate(BK):
                x = w[(w["cp"] == sg) & (w["bk"] == i)] if len(w) else w
                r[f"t{side}_{nm}"] = float(x["wiv"].sum() / x["w"].sum()) if len(x) and x["n"].sum() >= 3 and x["w"].sum() > 0 else np.nan
            atm.append(r[f"t{side}_atm"])
        ta = np.nanmean(atm) if any(a == a for a in atm) else np.nan
        for side in "cp":
            r[f"t{side}_flex"] = ((r[f"t{side}_d10"] + ta) / 2 - r[f"t{side}_d25"]) / ta if ta == ta else np.nan
        i = np.searchsorted(qm, m, side="right") - 1
        if i >= 0 and m - qm[i] <= 10:
            r.update(q.iloc[i][["qm", "q_atm", "qc_flex", "qp_flex", "ct", "pt"]].to_dict())
        rows.append(r)
    return pd.DataFrame(rows)


def base() -> dict:
    try:
        return json.load(open(os.path.join(DATA, "skewbot_base.json")))
    except Exception:                                    # noqa: BLE001
        return {}


def _bv(bs: dict, key: str, b: int) -> float:
    v = (bs.get(key) or {}).get(str(int(b)))
    return float(v) if v is not None else np.nan


def alerts(stt: pd.DataFrame, spx: pd.Series, bs: dict) -> pd.DataFrame:
    """Same rules as the replay (research/volland/flex_score.py). spx: close by minute-of-day."""
    cols = ["m", "rule", "dir", "px", "why"]
    if stt is None or not len(stt):
        return pd.DataFrame(columns=cols)
    out, last, f1_prev = [], {k: -999 for k in ("F1", "F2", "A1", "A2")}, 0
    qq_all = stt.dropna(subset=["qm"]).drop_duplicates("qm") if "qm" in stt else pd.DataFrame()
    for r in stt.itertuples():
        m = r.m
        if m not in spx.index:
            continue
        px, f1 = float(spx[m]), 0
        mt, mp = _bv(bs, "tc_flex", r.b), _bv(bs, "tp_flex", r.b)
        if mt == mt and r.tc_flex == r.tc_flex and r.tp_flex == r.tp_flex:
            pu, cu = r.tp_flex > mp, r.tc_flex > mt
            f1 = 1 if pu and not cu else -1 if cu and not pu else 0
        if f1 and f1 != f1_prev and m - last["F1"] >= COOL:
            last["F1"] = m
            out.append((m, "F1", f1, px, "trade-implied " + ("PUT flex above its average → longs" if f1 > 0
                                                              else "CALL flex above its average → shorts")))
        f1_prev = f1
        qq = qq_all[qq_all["m"] <= m] if len(qq_all) else qq_all
        if f1 and len(qq) >= 3 and m - last["F2"] >= COOL:
            a, pk, c = qq.iloc[-3], qq.iloc[-2], qq.iloc[-1]
            for col, side in (("qc_flex", "call"), ("qp_flex", "put")):
                p9 = _bv(bs, col + "_p90", r.b)
                if p9 == p9 and pk[col] > p9 and pk[col] > a[col] and pk[col] > c[col] and pk["qm"] > m - 15:
                    last["F2"] = m
                    out.append((m, "F2 ENTRY", f1, px, f"quoted {side} flex spiked (peak {pk[col]:.3f} > 90th pct "
                                                         f"{p9:.3f}) while trade flex says {'long' if f1 > 0 else 'short'}"))
                    break
        w = qq[qq["qm"] > m - 30]["q_atm"].dropna() if len(qq) else pd.Series(dtype=float)
        if len(w) >= 3:
            mx, mn, cur = w.max(), w.min(), w.iloc[-1]
            if cur <= .85 * mx and mx >= 1.10 * mn and w.idxmax() > w.idxmin() and m - last["A1"] >= COOL:
                last["A1"] = m
                out.append((m, "A1 vol dump", 1, px, f"ATM IV {cur:.1%} is {cur / mx - 1:.0%} off its 30-min spike → reversion bid"))
            if cur >= 1.10 * mn and cur > w.iloc[-2] and m - last["A2"] >= COOL:
                d = int(np.sign(px - float(spx.get(m - 15, px))))
                if d:
                    last["A2"] = m
                    out.append((m, "A2 vol rising", d, px, f"ATM IV {cur:.1%} up {cur / mn - 1:.0%} from its 30-min low → "
                                                            "follow the move (continuation)"))
    return pd.DataFrame(out, columns=cols)


def grade(al: pd.DataFrame, spx: pd.Series) -> pd.DataFrame:
    if al is None or not len(al):
        return al
    g = al.copy()
    for h in (15, 30, 60):
        g[f"pts{h}"] = [((float(spx[m + h]) - px) * d) if (m + h) in spx.index else np.nan
                        for m, px, d in zip(g["m"], g["px"], g["dir"])]
    return g


def tilt_state(r, bs: dict) -> int:
    """+1 both tilts under their average (longs) · −1 both over (shorts) · 0 otherwise."""
    ca, pa = _bv(bs, "ct", r["b"]), _bv(bs, "pt", r["b"])
    ct, pt = r.get("ct", np.nan), r.get("pt", np.nan)       # v0.47.1: no quote snapshot yet (e.g. just after a reboot)
    if ct is None or pt is None or not (ca == ca and pa == pa and ct == ct and pt == pt):
        return 0
    cu, pu = ct > ca, pt > pa
    return 1 if (not cu and not pu) else -1 if (cu and pu) else 0


# ───────────────────────── v0.49.0 · SkewBot rules AS WRITTEN (user 9 Dec: "as they are in theory") ─────────────────────────
# Sources: docs.skewbot.com playbook + glossary. Only what they say, no thresholds of ours:
#   averages   each measure vs its OWN average for the same half-hour over the last 15 / 30 / 45 sessions
#   tilt       bullish = call AND put tilt below their averages → look for longs · bearish = both above → shorts ·
#              range-bound = call above + put below → constrained market · whippy = call below + put above → local ranges
#   flex       transaction-based put flex elevated → long entries · call flex elevated → short entries; entries are marked on
#              QUOTE flex spikes (peak markers: a local high, known one snapshot later)
#   ATM vol    dumping → reversion bid · rising → momentum (shown as a state; the docs give no entry rule or number)
# Until 15 sessions exist the averages are PROVISIONAL (fewer days) and every mark is labelled so.
WINDOWS = (15, 30, 45)
KEYS = ("ct", "pt", "tc_flex", "tp_flex", "qc_flex", "qp_flex", "q_atm")
TILT = {(-1, -1): "bullish", (1, 1): "bearish", (1, -1): "range-bound", (-1, 1): "whippy"}
TILT_HOW = {"bullish": "call + put tilt below their averages → look for longs",
            "bearish": "call + put tilt above their averages → look for shorts",
            "range-bound": "call tilt above / put tilt below average → constrained market",
            "whippy": "call tilt below / put tilt above average → local price ranges"}


def day_profile(stt: pd.DataFrame) -> dict:
    """One session → {key: {half-hour bucket: mean}} (what later sessions average against)."""
    out = {}
    if stt is None or not len(stt):
        return out
    for k in KEYS:
        if k in stt:
            m = stt.groupby("b")[k].mean().dropna()
            out[k] = {str(int(b)): round(float(v), 6) for b, v in m.items()}
    return out


def _days_seed() -> dict:
    try:
        return json.load(open(os.path.join(DATA, "skewbot_days.json"))).get("days", {})
    except Exception:                                    # noqa: BLE001
        return {}


def days(today: str) -> dict:
    """Session profiles before `today`: shipped seed + state/skewbot/<day>.json (written after each close; thin days out)."""
    d = {k: v for k, v in _days_seed().items() if k < today}
    try:
        from . import state as ST
        for x in sorted(ST.list_dir("skewbot")):
            if x.endswith(".json") and x[:10] < today:
                j = ST.read_file(f"skewbot/{x}")
                if j and not j.get("thin") and j.get("profile"):
                    d[x[:10]] = j["profile"]
    except Exception:                                    # noqa: BLE001
        pass
    return dict(sorted(d.items()))


def base_window(prof: dict, window: int) -> tuple:
    """Same-half-hour averages over the last `window` sessions → ({key: {b: avg}}, sessions used)."""
    use = list(prof.values())[-window:]
    bs = {}
    for k in KEYS:
        acc: dict = {}
        for p in use:
            for b, v in (p.get(k) or {}).items():
                acc.setdefault(b, []).append(v)
        bs[k] = {b: float(np.mean(v)) for b, v in acc.items()}
        bs[k + "_sd"] = {b: float(np.std(v, ddof=1)) for b, v in acc.items() if len(v) >= 3}    # v0.51.0: ±2σ bands
    return bs, len(use)


def tilt_state_written(r: dict, bs: dict) -> str:
    ca, pa = _bv(bs, "ct", r["b"]), _bv(bs, "pt", r["b"])
    ct, pt = r.get("ct", np.nan), r.get("pt", np.nan)
    if ct is None or pt is None or not (ca == ca and pa == pa and ct == ct and pt == pt) or ct == ca or pt == pa:
        return ""
    return TILT[(1 if ct > ca else -1, 1 if pt > pa else -1)]


def flex_state_written(r: dict, bs: dict) -> int:
    """+1 transaction put flex elevated (call not) → longs · −1 transaction call flex elevated (put not) → shorts."""
    mt, mp = _bv(bs, "tc_flex", r["b"]), _bv(bs, "tp_flex", r["b"])
    tc, tp = r.get("tc_flex", np.nan), r.get("tp_flex", np.nan)
    if not (mt == mt and mp == mp and tc == tc and tp == tp):
        return 0
    pu, cu = tp > mp, tc > mt
    return 1 if pu and not cu else -1 if cu and not pu else 0


def alerts_written(stt: pd.DataFrame, spx: pd.Series, bs: dict) -> pd.DataFrame:
    """ENTRY marks only: a quote PUT-flex peak while transaction put flex is elevated → LONG; a quote CALL-flex peak while
    transaction call flex is elevated → SHORT. A peak = the previous snapshot higher than the ones before and after it
    (so it is known one snapshot later — never repaints)."""
    cols = ["m", "rule", "dir", "px", "why"]
    if stt is None or not len(stt) or "qm" not in stt:
        return pd.DataFrame(columns=cols)
    q = stt.dropna(subset=["qm"]).drop_duplicates("qm")
    out, seen = [], set()
    for r in stt.to_dict("records"):
        m = r["m"]
        if m not in spx.index:
            continue
        f = flex_state_written(r, bs)
        if not f:
            continue
        qq = q[q["m"] <= m]
        if len(qq) < 3:
            continue
        a, pk, c = qq.iloc[-3], qq.iloc[-2], qq.iloc[-1]
        col, side = ("qp_flex", "put") if f > 0 else ("qc_flex", "call")
        if pk["qm"] in seen or not (pk[col] == pk[col] and a[col] == a[col] and c[col] == c[col]):
            continue
        if pk[col] > a[col] and pk[col] > c[col]:
            seen.add(pk["qm"])
            t = int(pk["qm"])
            out.append((m, "ENTRY", f, float(spx[m]), f"quote {side}-flex peak at {t // 60}:{t % 60:02d} while transaction "
                        f"{side} flex is above its average → {'long' if f > 0 else 'short'} entry (SkewBot playbook)"))
    return pd.DataFrame(out, columns=cols)


def atm_state_written(stt: pd.DataFrame) -> pd.Series:
    """Per step: +1 ATM vol dumping (falling since the last snapshot) → reversion bid · −1 rising → momentum · 0 flat/none."""
    if stt is None or not len(stt) or "q_atm" not in stt:
        return pd.Series(dtype=float)
    a = stt.set_index("m")["q_atm"]
    d = a.diff()
    return pd.Series(np.where(d < 0, 1, np.where(d > 0, -1, 0)), index=a.index)


# ───────────────────────── v0.51.0 · SkewBot AS TAUGHT (videos, user APPROVE 15 Dec) ─────────────────────────
# Sources: GexFuture Trading SkewBot series Ep 1–6, podcast with SkewBot's creator (Jass), 30 Nov / 8 / 9 Dec recaps
# (notes: project doc claude/SKEWBOT_VIDEOS.md). SPX only (user: forget NDX / QQQ levels).
#   bell      = a quote-flex PEAK (either wing) beyond its average + 2σ — an alarm only, it gives NO side
#   side      = tilt state (bullish → long, bearish → short); otherwise transaction flex that was elevated and is now FADING
#               (put → long, call → short); range-bound (both wings expensive) → no futures trade. SPX call tilt above 0
#               and above its average (abnormal upside pricing, the creator's #1 read; our tilt's zero is not SkewBot's, so it
#               must also be above its own average) → short side; put tilt beyond −2σ (vanna rally) → no shorts
#   location  = SPX within LOC_PTS of a level in the LOC_MIN minutes before the bell: put wall, call wall (0DTE+ OI × γ from
#               the chain), prior-day high / low / close. No level → no trade ("location beats size")
#   turn      = enter on the first 1-min close in the trade's direction after the bell (user 15 Dec), within TURN_MIN
#   protect   = a later bell while the trade is open → PROTECT mark (break-even / trail / exit)
#   recross   = call tilt back inside its ±2σ band from outside (8 Dec: from below → long; from above → short)
#   fuel      = ATM vol vs its average: above → hold runners, below → scalp, within 1σ → ignore (display only, not direction)
# Choices of ours where the videos give no number (stated on screen): LOC_PTS, LOC_MIN, TURN_MIN, the 1σ "near" band.
LOC_PTS, LOC_MIN, TURN_MIN, HOLD = 3.0, 10, 10, 60


def _sd(bs: dict, key: str, b: int) -> float:
    return _bv(bs, key + "_sd", b)


def band_pos(v: float, avg: float, sd: float) -> int:
    """+2 above avg+2σ · +1 above avg · −1 below avg · −2 below avg−2σ · 0 unknown."""
    if not (v == v and avg == avg):
        return 0
    if sd == sd and sd > 0:
        if v > avg + 2 * sd:
            return 2
        if v < avg - 2 * sd:
            return -2
    return 1 if v > avg else -1 if v < avg else 0


def levels(rec, day: str, now_m: int) -> dict:
    """SPX levels for `day`: prior-day high / low / close (recorded SPX minutes) + put / call wall (OI × γ from the first
    chain snapshots after 09:30, every recorded expiry — set at the open and fixed for the day, as levels are marked
    premarket in the videos). {name: price}."""
    out = {}
    try:
        from . import lean as LN
        c = LN.spx_minutes(rec)
        if len(c):
            t = pd.to_datetime(c["m"], unit="ms", utc=True).dt.tz_convert("America/New_York")
            d = t.dt.strftime("%Y-%m-%d").values
            mm = (t.dt.hour * 60 + t.dt.minute).values
            prev = sorted({x for x in d if x < day})
            if prev:
                k = (d == prev[-1]) & (mm >= 570) & (mm <= 960)
                if k.any():
                    out.update(PDH=float(c.loc[k, "h"].max()), PDL=float(c.loc[k, "l"].min()),
                               PDC=float(c.loc[k, "c"].iloc[-1]))
    except Exception:                                    # noqa: BLE001
        pass
    try:
        h = rec.chain_df()
        if len(h) and {"oi", "gamma", "strike", "cp", "spot", "ts_ms"} <= set(h.columns):
            t0 = t0_ms(day)
            h = h[(h["ts_ms"] >= t0) & (h["ts_ms"] <= t0 + 10 * 60_000) & (now_m >= 570)]   # set at the open, fixed for the day
            if len(h):
                h = h[h["ts_ms"] <= h["ts_ms"].min() + 120_000]
                S = float(h["spot"].median())
                g = h.assign(x=h["oi"].fillna(0) * h["gamma"].fillna(0)).groupby(["strike", "cp"])["x"].sum().unstack(fill_value=0)
                cs, ps = g.get(1), g.get(-1)
                if cs is not None and (cs[cs.index > S] > 0).any():
                    out["call wall"] = float(cs[cs.index > S].idxmax())
                if ps is not None and (ps[ps.index < S] > 0).any():
                    out["put wall"] = float(ps[ps.index < S].idxmax())
    except Exception:                                    # noqa: BLE001
        pass
    return out


def _near(spx_hl: pd.DataFrame, m: int, lv: dict):
    """The level SPX traded within LOC_PTS of during the LOC_MIN minutes up to m (closest), or None."""
    if not lv:
        return None
    w = spx_hl[(spx_hl.index > m - LOC_MIN) & (spx_hl.index <= m)]
    if not len(w):
        return None
    hi, lo = float(w["h"].max()), float(w["l"].min())
    best = None
    for nm, px in lv.items():
        d = 0.0 if lo <= px <= hi else min(abs(px - hi), abs(px - lo))
        if d <= LOC_PTS and (best is None or d < best[2]):
            best = (nm, px, d)
    return best


def side_taught(r: dict, prev: dict | None, bs: dict) -> tuple:
    """(dir, why) for a bell at state row r (prev = the step before): tilt first, then fading transaction flex."""
    b = r["b"]
    ct, pt = r.get("ct", np.nan), r.get("pt", np.nan)
    ca, pa = _bv(bs, "ct", b), _bv(bs, "pt", b)
    psd = _sd(bs, "pt", b)
    no_short = pt == pt and pa == pa and psd == psd and pt < pa - 2 * psd      # put tilt beyond −2σ: vanna rally
    if ct == ct and ca == ca and ct > 0 and ct > ca and not no_short:   # our tilt's zero ≠ SkewBot's: also above its average
        return -1, "SPX call tilt above 0 and above its average (abnormal upside pricing)"
    ts = tilt_state_written(r, bs)
    if ts == "bullish":
        return 1, "tilt bullish (calls cheap, puts expensive)"
    if ts == "bearish" and not no_short:
        return -1, "tilt bearish (calls expensive, puts cheap)"
    if ts == "range-bound":
        return 0, ""
    if prev is not None:
        for col, d, nm in (("tp_flex", 1, "put"), ("tc_flex", -1, "call")):
            avg, v, v0 = _bv(bs, col, b), r.get(col, np.nan), prev.get(col, np.nan)
            if avg == avg and v == v and v0 == v0 and v0 > avg and v < v0 and not (d < 0 and no_short):
                return d, f"transaction {nm} flex was elevated and is fading (demand done)"
    return 0, ""


def alerts_taught(stt: pd.DataFrame, qrows: pd.DataFrame, spx_hl: pd.DataFrame, bs: dict, lv: dict) -> pd.DataFrame:
    """BELL / ENTRY / PROTECT / RECROSS marks, each decided with data up to its own minute (never repaints).
    qrows: every chain snapshot's quote row (quote_rows, one per minute) — bells are read at that resolution.
    spx_hl: today's SPX 1-min bars indexed by minute-of-day with columns c, h, l."""
    cols = ["m", "rule", "dir", "px", "why"]
    if stt is None or not len(stt) or qrows is None or not len(qrows) or not len(spx_hl):
        return pd.DataFrame(columns=cols)
    cl = spx_hl["c"]
    q = qrows[(qrows["qm"] >= START - 5)].drop_duplicates("qm").sort_values("qm").reset_index(drop=True)
    recs = stt.to_dict("records")
    by_m = {int(r["m"]): i for i, r in enumerate(recs)}
    out, seen, pos = [], set(), None                  # pos = (dir, entry minute)
    last_m = int(cl.index.max())
    for i in range(2, len(q)):                         # peak at i-1 is known at snapshot i
        a, pk, c = q.iloc[i - 2], q.iloc[i - 1], q.iloc[i]
        mk = int(c["qm"])
        hit = []
        for col, nm in (("qc_flex", "call"), ("qp_flex", "put")):
            bk = (int(pk["qm"]) - 570) // 30
            avg, sd = _bv(bs, col, bk), _sd(bs, col, bk)
            v = pk[col]
            if v == v and a[col] == a[col] and c[col] == c[col] and v > a[col] and v > c[col] and avg == avg and sd == sd \
                    and v > avg + 2 * sd:
                hit.append(nm)
        if not hit or int(pk["qm"]) in seen or mk > last_m or mk < START:
            continue
        seen.add(int(pk["qm"]))
        px = float(cl[cl.index <= mk].iloc[-1]) if (cl.index <= mk).any() else np.nan
        if pos is not None and mk - pos[1] <= HOLD:
            out.append((mk, "PROTECT", pos[0], px, f"bell ({'/'.join(hit)} quote flex) while the {'long' if pos[0] > 0 else 'short'} "
                        "is open → protect: break-even / trail / exit"))
            continue
        out.append((mk, "BELL", 0, px, f"{'/'.join(hit)} quote flex peaked beyond its average + 2σ → dealer repriced, alarm only"))
        j = max([m for m in by_m if m <= mk], default=None)
        if j is None:
            continue
        r = recs[by_m[j]]
        prev = recs[by_m[j] - 1] if by_m[j] > 0 else None
        d, why = side_taught(r, prev, bs)
        if not d:
            continue
        loc = _near(spx_hl, mk, lv)
        if loc is None:
            continue
        for t in range(mk + 1, mk + TURN_MIN + 1):     # the turn: first 1-min close in the trade's direction
            if t in cl.index and (t - 1) in cl.index and (cl[t] - cl[t - 1]) * d > 0:
                out.append((t, "ENTRY", d, float(cl[t]), f"{why} · bell at {mk // 60}:{mk % 60:02d} · at {loc[0]} {loc[1]:,.0f} · "
                            f"entered on the turn ({'up' if d > 0 else 'down'} close)"))
                pos = (d, t)
                break
    # recross: call tilt back inside its ±2σ band (8 Dec)
    prevp = None
    for r in recs:
        ct, ca, sd = r.get("ct", np.nan), _bv(bs, "ct", r["b"]), _sd(bs, "ct", r["b"])
        p_ = band_pos(ct, ca, sd) if ct is not None else 0
        m = int(r["m"])
        if prevp in (2, -2) and p_ in (1, -1) and m in cl.index:
            d = 1 if prevp == -2 else -1
            out.append((m, "RECROSS", d, float(cl[m]), f"call tilt back inside its 2σ band from {'below (calls were very cheap)' if d > 0 else 'above (calls were very expensive)'}"))
        if p_:
            prevp = p_
    return pd.DataFrame(out, columns=cols).sort_values("m").reset_index(drop=True)


def fuel_state(r: dict, bs: dict) -> str:
    """ATM vol vs its average: 'fuel' (above, hold runners) · 'scalp' (below) · 'near' (within 1σ, ignore) · ''."""
    v, avg, sd = r.get("q_atm", np.nan), _bv(bs, "q_atm", r["b"]), _sd(bs, "q_atm", r["b"])
    if not (v == v and avg == avg):
        return ""
    if sd == sd and abs(v - avg) <= sd:
        return "near"
    return "fuel" if v > avg else "scalp"




def save_day(rec, day: str, stt: pd.DataFrame | None = None) -> bool:
    """After the close: today's half-hour profile → state/skewbot/<day>.json (thin if the recorder started after 09:35)."""
    from . import state as ST
    try:
        if stt is None:
            exp = str(rec.exps[0]) if getattr(rec, "exps", None) else day
            p = rec.prints_df(exp)
            cols = [x for x in ("ts_ms", "strike", "cp", "px", "size", "spot", "spread_leg", "valid") if x in p]
            parts = [txn_minutes(p.iloc[i:i + 100_000][cols], day) for i in range(0, len(p), 100_000)]
            tx = pd.concat([x for x in parts if len(x)], ignore_index=True) if any(len(x) for x in parts) else pd.DataFrame()
            tx = tx.groupby(["m", "cp", "bk"], as_index=False).sum() if len(tx) else tx
            h = rec.chain_df()
            h = h[h["exp"].astype(str) == exp][[c for c in ("ts_ms", "exp", "strike", "cp", "iv", "delta", "spot") if c in h]]
            stt = states(tx, quote_rows(h, exp, day), END)
        prof = day_profile(stt)
        if not prof:
            return False
        t935 = pd.Timestamp(f"{day} 09:35").tz_localize("America/New_York").timestamp()
        thin = float(getattr(rec, "started_at", 0) or 0) > t935
        ST.save_file(f"skewbot/{day}.json", {"day": day, "v": 1, "thin": thin, "profile": prof},
                     f"skewbot profile {day}", wait=True)
        return True
    except Exception:                                    # noqa: BLE001
        return False
