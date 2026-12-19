"""v0.53.0 Flow view (VS3D ▸ OrderFlow ▸ Flow) — user APPROVE 19 Dec, after the Rhodie House "0DTE SPX Flow" post.

Single-leg 0DTE SPX prints, RTH, valid, at the bid or ask (mid prints dropped). Premium = price × size × 100.
Bullish = calls bought or puts sold · bearish = calls sold or puts bought.

Two tiers, thresholds set on screen: tier 1 (default ≥ $15K, green / red) and tier 2 (default ≥ $50K, dodger blue /
magenta). The cumulative line is tier-1 net premium since 09:30 ($M).

Flip (research 19 Dec, 9 sessions 1–17 Dec — in-sample, locked here and scored forward):
  at a low: SPX down ≥ 10 pts over the last 60 min and within 15 pts of that hour's low; a tier-2 BEARISH 5-min burst
  (z ≥ 1 against the session so far) in the last 15 min; now tier-2 BULLISH 5-min premium is bursting (z ≥ 1) AND above
  the bearish → LONG flip. Mirror at a high → SHORT flip. At most one flip per 30 min.
  A flip COUNTS only when the cumulative line is beyond the band against it (below the band for a long); it is then
  marked hollow, and solid at the minute the line comes back inside the band (the confirmation).
  9 sessions: the counted flips — 15 Dec 13:42 L, 16 Dec 11:10 L (low 6,888 at 11:10), 13:56 S, 15:03 S; the
  14 Dec trend-day longs were inside the band (ignored). Every flip uses only data up to its own minute.
"""
from __future__ import annotations

import os
import time

import numpy as np
import pandas as pd

FLOOR = 10_000                          # smallest tier the screen offers — prints below it are never kept
N = 390                                 # RTH minutes
SEED = os.path.join(os.path.dirname(__file__), "data", "flow_days.parquet")
SEED_SPX = os.path.join(os.path.dirname(__file__), "data", "flow_days_spx.parquet")
STATE_DIR = "flowdays"
FLIP = dict(k=1.0, win=15, drop=10.0, near=15.0, gap=30, z_min=30, sum_min=5)
BANDS = ["30-min z", "60-min z", "session z", "past days 10–90 %"]
_cache: dict = {}


def _open_ms(day: str) -> int:
    return int(pd.Timestamp(f"{day} 09:30").tz_localize("America/New_York").timestamp() * 1000)


# ── today's prints (incremental on the recorder's print store, like core/orderflow.minutes) ──────────────────────────
def today(rec, exp: str, day: str) -> pd.DataFrame:
    """sec (since 09:30), strike, cp, prem, dir — single-leg, ≥ FLOOR, RTH of `day`. Cached on the print count."""
    cols = ["sec", "strike", "cp", "prem", "dir"]
    df = rec._all_prints()
    with rec.lock:
        st_ = getattr(rec, "_flowv", None)
        gen = getattr(rec, "_pgen", 0)
        if st_ is None or st_["exp"] != exp or st_["day"] != day or st_["gen"] != gen or st_["n"] > len(df):
            st_ = {"exp": exp, "day": day, "gen": gen, "n": 0, "rows": None}
        n0 = st_["n"]
    if len(df) > n0:
        new = df.iloc[n0:]
        keep = (new["exp"].astype(str).values == exp) & (new["ev_type"].astype(str).values != "2")
        for c, want in (("eth", False), ("valid", True), ("spread_leg", False)):
            if c in new:
                keep &= new[c].values.astype(bool) == want
        new = new[keep]
        if len(new):
            ag = new["aggr"].values.astype(float)
            prem = new["px"].values.astype(float) * new["size"].values.astype(float) * 100
            t0 = _open_ms(day)
            sec = (new["ts_ms"].values.astype("int64") - t0) / 1000.0
            ok = np.isfinite(ag) & (ag != 0) & (prem >= FLOOR) & (sec >= 0) & (sec < N * 60)
            cp = np.sign(new["cp"].values.astype(float))
            a = pd.DataFrame({"sec": sec[ok].astype("float32"), "strike": new["strike"].values.astype("float32")[ok],
                              "cp": cp[ok].astype("int8"), "prem": prem[ok].astype("float32"),
                              "dir": (np.sign(ag) * cp)[ok].astype("int8")})
            st_["rows"] = a if st_["rows"] is None else pd.concat([st_["rows"], a], ignore_index=True)
        st_ = dict(st_, n=len(df))
        with rec.lock:
            rec._flowv = st_
    return st_["rows"] if st_["rows"] is not None else pd.DataFrame(columns=cols)


def spx_today(rec, day: str) -> np.ndarray:
    """SPX 1-min closes 09:30–15:59 of `day` (NaN where missing, forward-filled inside)."""
    from .lean import spx_minutes
    b = spx_minutes(rec)
    out = np.full(N, np.nan)
    if len(b):
        m = ((b["m"].values.astype("int64") - _open_ms(day)) // 60000).astype(int)
        k = (m >= 0) & (m < N)
        out[m[k]] = b["c"].values.astype(float)[k]
    return out


# ── saved days: seed (repo) + state branch (one file per session, written after the close) ───────────────────────────
def saved_days() -> list[str]:
    if "list" in _cache and time.time() - _cache["list"][0] < 600:
        return _cache["list"][1]
    out = set()
    try:
        out |= set(pd.read_parquet(SEED, columns=["day"])["day"].unique())
    except Exception:                                    # noqa: BLE001
        pass
    try:
        from . import state as ST
        out |= {f[:-5] for f in ST.list_dir(STATE_DIR) if f.endswith(".json")}
    except Exception:                                    # noqa: BLE001
        pass
    days = sorted(out)
    _cache["list"] = (time.time(), days)
    return days


def load_day(day: str) -> tuple[pd.DataFrame, np.ndarray] | None:
    key = ("day", day)
    if key in _cache:
        return _cache[key]
    res = None
    try:
        p = pd.read_parquet(SEED, filters=[("day", "==", day)])
        if len(p):
            s = pd.read_parquet(SEED_SPX, filters=[("day", "==", day)]).sort_values("m")
            px = np.full(N, np.nan)
            px[s["m"].values.astype(int)] = s["c"].values
            res = (p.drop(columns=["day"]).reset_index(drop=True), px)
    except Exception:                                    # noqa: BLE001
        pass
    if res is None:
        try:
            from . import state as ST
            j = ST.read_file(f"{STATE_DIR}/{day}.json")
            if isinstance(j, dict) and j.get("p"):
                p = pd.DataFrame(j["p"], columns=["sec", "strike", "cp", "prem", "dir"])
                res = (p, np.array([np.nan if v is None else v for v in j["spx"]], dtype=float))
        except Exception:                                # noqa: BLE001
            pass
    if res is not None:
        _cache[key] = res
    return res


def save_day(rec, day: str) -> bool:
    """After the close (core/ship.py): today's ≥ FLOOR prints + SPX minutes → state/flowdays/<day>.json."""
    from . import state as ST
    try:
        exp = str(rec.exps[0]) if getattr(rec, "exps", None) else day
        p = today(rec, exp, day)
        px = spx_today(rec, day)
        if len(p) < 500 or np.isfinite(px).sum() < 300:
            return False
        t935 = pd.Timestamp(f"{day} 09:35").tz_localize("America/New_York").timestamp()
        rows = [[round(float(a), 1), float(b), int(c), int(round(float(d))), int(e)]
                for a, b, c, d, e in p[["sec", "strike", "cp", "prem", "dir"]].itertuples(index=False)]
        ST.save_file(f"{STATE_DIR}/{day}.json",
                     {"day": day, "v": 1, "thin": float(getattr(rec, "started_at", 0) or 0) > t935, "p": rows,
                      "spx": [None if not np.isfinite(v) else round(float(v), 2) for v in px]},
                     f"flow day {day}", wait=True)
        _cache.pop("list", None)
        return True
    except Exception:                                    # noqa: BLE001
        return False


# ── the numbers ──────────────────────────────────────────────────────────────────────────────────────────────────────
def minute_sums(p: pd.DataFrame, thr: float, now: int) -> tuple[np.ndarray, np.ndarray]:
    """bullish, bearish premium ($M) per minute 0..now for prints ≥ thr."""
    q = p[p["prem"] >= thr]
    m = np.minimum((q["sec"].values // 60).astype(int), N - 1)
    k = m <= now
    bu = np.bincount(m[k & (q["dir"].values > 0)], weights=q["prem"].values[k & (q["dir"].values > 0)], minlength=N)
    be = np.bincount(m[k & (q["dir"].values < 0)], weights=q["prem"].values[k & (q["dir"].values < 0)], minlength=N)
    return bu[: now + 1] / 1e6, be[: now + 1] / 1e6


def cum_line(p: pd.DataFrame, thr: float, now: int) -> np.ndarray:
    bu, be = minute_sums(p, thr, now)
    return np.cumsum(bu - be)


def band(cum: np.ndarray, kind: str, width: float, others: list[np.ndarray] | None = None) -> tuple[np.ndarray, np.ndarray]:
    c = pd.Series(cum)
    if kind.startswith("past days"):
        n = len(cum)
        O = np.array([o[:n] for o in (others or []) if len(o) >= n])
        if len(O) < 3:
            return np.full(n, np.nan), np.full(n, np.nan)
        return np.nanpercentile(O, 10, axis=0), np.nanpercentile(O, 90, axis=0)
    if kind == "session z":
        mu, sd = c.expanding(30).mean(), c.expanding(30).std()
    else:
        w = 60 if kind.startswith("60") else 30
        mu, sd = c.rolling(w).mean(), c.rolling(w).std()
    return (mu - width * sd).values, (mu + width * sd).values


def _z(x: np.ndarray, mn: int) -> np.ndarray:
    s = pd.Series(x)
    return ((s - s.expanding(mn).mean()) / s.expanding(mn).std()).values


def flips(p: pd.DataFrame, px: np.ndarray, now: int, thr2: float, cum: np.ndarray, lo: np.ndarray, hi: np.ndarray) -> list[dict]:
    """Causal: a flip at minute m uses prints and SPX up to m only. Returns
    [{m, side (+1 long / -1 short), counts (beyond band), back (minute back inside the band or None), spx}]."""
    F = FLIP
    bu, be = minute_sums(p, thr2, now)
    bu5 = pd.Series(bu).rolling(F["sum_min"]).sum().values
    be5 = pd.Series(be).rolling(F["sum_min"]).sum().values
    zbu, zbe = _z(bu5, F["z_min"]), _z(be5, F["z_min"])
    pxs = pd.Series(px[: now + 1]).ffill().values
    out, last = [], -999
    for m in range(45, min(now, N - 11) + 1):
        if m - last < F["gap"] or not np.isfinite(pxs[m]):
            continue
        for side in (1, -1):
            zA, zB = (zbe, zbu) if side == 1 else (zbu, zbe)
            if not (zB[m] >= F["k"] and ((bu5[m] > be5[m]) if side == 1 else (be5[m] > bu5[m]))):
                continue
            if not any(zA[j] >= F["k"] for j in range(max(30, m - F["win"]), m)):
                continue
            h = pxs[max(0, m - 60): m + 1]
            mv = pxs[m] - pxs[max(0, m - 60)]
            if -side * mv < F["drop"]:
                continue
            ext = np.nanmin(h) if side == 1 else np.nanmax(h)
            if abs(pxs[m] - ext) > F["near"]:
                continue
            counts = bool(cum[m] < lo[m]) if side == 1 else bool(cum[m] > hi[m])
            back = None
            if counts:
                for j in range(m + 1, now + 1):
                    if (side == 1 and cum[j] >= lo[j]) or (side == -1 and cum[j] <= hi[j]):
                        back = j
                        break
            out.append(dict(m=m, side=side, counts=counts, back=back, spx=float(pxs[m]),
                            spx_back=float(pxs[back]) if back is not None else None))
            last = m
            break
    return out


def hhmm(m: int) -> str:
    return f"{(570 + int(m)) // 60}:{(570 + int(m)) % 60:02d}"


def now_minute(day: str) -> int:
    from .timeutil import now_et
    n = now_et()
    if n.date().isoformat() != day:
        return N - 1
    return int(min(N - 1, max(0, (n.hour * 60 + n.minute) - 570)))


def is_today(day: str) -> bool:
    from .timeutil import now_et
    return now_et().date().isoformat() == day

