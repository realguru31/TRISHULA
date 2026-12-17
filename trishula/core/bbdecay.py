"""SPX BB v0.53.0 · straddle decay clock + "if you'd sold at …" (user APPROVE 17 Dec, after the Hedgewall video).

Decay clock: the 0DTE ATM straddle as a share of its 09:30 price, minute by minute, against the same curve of every past
0DTE session (median + middle half). History = core/data/bb_strad_days.json (seed, 18 sessions 18 Nov – 16 Dec, rebuilt
from the trishula-state history of state/bb_history.json) + state/bb_strad_days.json (each later session, written from the
tracker's own straddle record once the day is over). No thresholds of our own: "in line" = inside the middle half.

Time slots: every 15 min since 09:30 — the ATM strike and straddle then (from the tracker's minute record), the same
strike's straddle now (live mids of its call and put), P&L per straddle for a seller and SPX since.
"""
from __future__ import annotations

import datetime as dt
import json
import os

import numpy as np
import pandas as pd

SEED = os.path.join(os.path.dirname(__file__), "data", "bb_strad_days.json")
STATE_PATH = "state/bb_strad_days.json"
OPEN_M, N = 570, 390                       # 09:30 ET, minutes in a full session
_cache: dict = {"t": 0.0, "days": None}


def _rows(d: dict) -> pd.Series:
    s = pd.Series(d["p"], index=d["m"], dtype=float)
    s = s[~s.index.duplicated()].sort_index()
    if 0 not in s.index or not s.loc[0] > 0:
        return pd.Series(dtype=float)
    return (s / s.loc[0]).reindex(range(N + 1)).interpolate(limit_area="inside")


def days(force: bool = False) -> dict:
    """{date: day dict} seed + state; refreshed at most every 10 min."""
    import time
    if not force and _cache["days"] is not None and time.time() - _cache["t"] < 600:
        return _cache["days"]
    out = {}
    try:
        out.update(json.load(open(SEED)))
    except Exception:                                    # noqa: BLE001
        pass
    try:
        from . import state as ST
        st_ = ST.read_file(STATE_PATH)
        if isinstance(st_, dict):
            out.update(st_)
    except Exception:                                    # noqa: BLE001
        pass
    _cache.update(t=time.time(), days=out)
    return out


def day_from_frame(df: pd.DataFrame, day: str) -> dict | None:
    """Tracker strad_frame (t, k, strad) → one day dict, RTH minutes only; None unless ≥ 330 minutes incl. 09:30."""
    if df is None or not len(df):
        return None
    t = pd.to_datetime(df["t"])
    k = t.dt.strftime("%Y-%m-%d") == day
    x = df[k].copy()
    if not len(x):
        return None
    x["m"] = (t[k].dt.hour * 60 + t[k].dt.minute - OPEN_M).values
    x = x[(x["m"] >= 0) & (x["m"] <= N) & (x["strad"] > 0)].drop_duplicates("m", keep="last").sort_values("m")
    if len(x) < 330 or 0 not in set(x["m"]):
        return None
    return {"m": [int(v) for v in x["m"]], "k": [float(v) for v in x["k"]], "p": [round(float(v), 2) for v in x["strad"]]}


def archive_finished(trk) -> list[str]:
    """Save every finished 0DTE session the tracker still holds and the history doesn't (runs when the tab is open)."""
    have = days()
    today = dt.date.today().isoformat()
    try:
        from .timeutil import now_et
        n = now_et()
        today = n.date().isoformat()
        after_close = n.time() >= dt.time(16, 2)
    except Exception:                                    # noqa: BLE001
        after_close = False
    new = {}
    for exp in list(getattr(trk, "strad", {}) or {}):
        if exp in have or exp > today or (exp == today and not after_close):
            continue
        d = day_from_frame(trk.strad_frame(exp), exp)
        if d:
            new[exp] = d
    if new:
        try:
            from . import state as ST
            cur = ST.read_file(STATE_PATH)
            cur = cur if isinstance(cur, dict) else {}
            cur.update(new)
            ST.save_file(STATE_PATH, cur, "SPX BB straddle days")
            have.update(new)
        except Exception:                                # noqa: BLE001
            pass
    return sorted(new)


def usual(before: str) -> tuple[pd.DataFrame, int]:
    """Median / 25th / 75th percentile of the share left at each minute, over sessions before `before`."""
    cols = {k: _rows(v) for k, v in days().items() if k < before}
    cols = {k: v for k, v in cols.items() if len(v)}
    if not cols:
        return pd.DataFrame(), 0
    H = pd.DataFrame(cols)
    return pd.DataFrame({"med": H.median(axis=1), "q1": H.quantile(0.25, axis=1), "q3": H.quantile(0.75, axis=1)}), len(cols)


def today_curve(trk, exp: str) -> tuple[pd.DataFrame, float]:
    """Today's straddle by minute since 09:30: columns m, k, p, frac; and the 09:30 price (nan if not recorded)."""
    df = trk.strad_frame(exp)
    if df is None or not len(df):
        return pd.DataFrame(columns=["m", "k", "p", "frac"]), float("nan")
    t = pd.to_datetime(df["t"])
    k = t.dt.strftime("%Y-%m-%d") == exp
    x = pd.DataFrame({"m": (t[k].dt.hour * 60 + t[k].dt.minute - OPEN_M).values, "k": df.loc[k, "k"].values,
                      "p": df.loc[k, "strad"].values})
    x = x[(x["m"] >= 0) & (x["m"] <= N) & (x["p"] > 0)].drop_duplicates("m", keep="last").sort_values("m")
    if not len(x) or 0 not in set(x["m"]):
        return x.assign(frac=np.nan), float("nan")
    p0 = float(x.loc[x["m"] == 0, "p"].iloc[0])
    return x.assign(frac=x["p"] / p0), p0


def verdict(frac: float, u: pd.DataFrame, m: int) -> str:
    """'faster' (below the middle half) · 'in line' · 'slower' (above) · '' when unknown."""
    if not len(u) or m not in u.index or not frac == frac:
        return ""
    lo, hi = u.at[m, "q1"], u.at[m, "q3"]
    if not (lo == lo and hi == hi):
        return ""
    return "faster" if frac < lo else "slower" if frac > hi else "in line"


def slots(trk, exp: str, cur: pd.DataFrame, spot: float) -> pd.DataFrame:
    """One row per 15 min since 09:30: sold at, strike, cost then, cost now (live mids), P&L for a seller, SPX since."""
    rows = []
    if not len(cur):
        return pd.DataFrame()
    now_m = int(cur["m"].max())
    spx = {}
    try:
        c = trk.rec.candles_df()
        if len(c):
            tt = pd.to_datetime(c["ts_ms"], unit="ms", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
            kk = tt.dt.strftime("%Y-%m-%d") == exp
            spx = dict(zip((tt[kk].dt.hour * 60 + tt[kk].dt.minute - OPEN_M).values, c.loc[kk, "close"].values))
    except Exception:                                    # noqa: BLE001
        pass
    for m in range(0, now_m, 15):
        r = cur[cur["m"] <= m].tail(1)
        if not len(r):
            continue
        K, p = float(r["k"].iloc[0]), float(r["p"].iloc[0])
        cb, ca = trk.quote(exp, K, 1)
        pb, pa = trk.quote(exp, K, -1)
        now_ = ((cb + ca) / 2 + (pb + pa) / 2) if all(v == v for v in (cb, ca, pb, pa)) else float("nan")
        s0 = spx.get(m, float("nan"))
        rows.append(dict(m=m, at=f"{(OPEN_M + m) // 60}:{(OPEN_M + m) % 60:02d}", k=K, then=p, now=now_,
                         pl=p - now_, pct=(p - now_) / p if p else float("nan"),
                         spx=(spot - s0) if (spot == spot and s0 == s0) else float("nan")))
    return pd.DataFrame(rows)
