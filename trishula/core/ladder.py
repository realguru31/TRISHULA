"""v0.55.0 Live ladder (VS3D ▸ OrderFlow ▸ Ladder) — user 21 Dec, after the Nightglass "SPX gamma heatmap" replays.

0DTE net gamma rebuilt from the recorder's chain snapshots every 5 min (live and in replay):
  per contract  gex = sign × Γ(S, K, iv, τ) × (OI + 0.1 × today's volume) × 100 × S² × 1 %   ($ per 1 % move)
  sign = naive (calls +, puts −). Same definitions as Nightglass; on 15 Dec our King at the close was −$11.8 B vs their
  −$11.7 B, and the King sat at 6,950 then 6,900 as theirs did.
Levels per frame (within ±1.5 % of spot):
  King    = strike with the largest |net γ|          Ceiling = largest |net γ| above spot   Floor = largest below spot
  Flip    = where the net-γ price profile crosses 0, nearest spot (None when no crossing within ±120 pts)
  Hysteresis: a level only moves when the new strike beats the current one by ≥ 10 % on 2 frames in a row.
  Touch odds by 16:00 = 2·(1 − Φ(|ln(L/S)| / (σ_ATM √τ))) — a simple reference, not a tested model.
Colours never repaint: each 5-min column is scaled by the running 95th percentile of |profile| up to its own time.
Signs: naive (default — matched Nightglass on 15 Dec), single-leg tape, all-prints tape (core/signs convention, unseeded\nlegs naive × 0.2). Saved days: seed core/data/ladder_days.parquet + state ladderdays/<day>.json after each close.
"""
from __future__ import annotations

import math
import os
import time

import numpy as np
import pandas as pd

N = 390
STEP_MIN = 5
HALF = 120                                       # price grid ± points
VOLW = 0.10
SEED = os.path.join(os.path.dirname(__file__), "data", "ladder_days.parquet")
STATE_DIR = "ladderdays"
KEYS = ("king", "ceil", "floor")
_cache: dict = {}


def _ncdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def _gamma(S, K, iv, T):
    T = np.maximum(T, 1e-6)
    iv = np.maximum(np.nan_to_num(iv, nan=0.2), 0.03)
    d1 = (np.log(S / K) + 0.5 * iv * iv * T) / (iv * np.sqrt(T))
    return np.exp(-0.5 * d1 * d1) / np.sqrt(2 * np.pi) / (S * iv * np.sqrt(T))


def _open_ms(day: str) -> int:
    return int(pd.Timestamp(f"{day} 09:30").tz_localize("America/New_York").timestamp() * 1000)


SIGNS = ["naive", "single-leg", "all prints"]
UNSEEDED_W = 0.2                                  # legs with no prints yet: naive × 0.2 (as Terrain / Book)


def frame(s: pd.DataFrame, m: float, w: np.ndarray | None = None) -> dict | None:
    """One snapshot of one expiry → net γ by strike + price profile. `w` = per-row dealer sign/weight (None = naive)."""
    keep = ((s["oi"].fillna(0) + s["day_volume"].fillna(0)) > 0).values
    s = s[keep]
    if w is not None:
        w = np.asarray(w, dtype=float)[keep]
    if s.empty or not s["spot"].notna().any():
        return None
    S = float(s["spot"].dropna().median())
    T = max((N - m) / N / 252, 1e-6)
    qty = s["oi"].fillna(0).values + VOLW * s["day_volume"].fillna(0).values
    sg = np.where(s["cp"].values > 0, 1.0, -1.0) if w is None else w
    K = s["strike"].values.astype(float)
    iv = s["iv"].values.astype(float)
    g = sg * _gamma(S, K, iv, T) * qty * 100 * S * S * 0.01
    by = pd.Series(g, index=K).groupby(level=0).sum()
    grid = np.arange(round(S) - HALF, round(S) + HALF + 1, 1.0)
    prof = np.array([(sg * _gamma(P, K, iv, T) * qty * 100 * P * P * 0.01).sum() for P in grid])
    near = s.iloc[np.argsort(np.abs(K - S))[:4]]
    atm_iv = float(np.nanmean(near["iv"].values)) if len(near) else 0.2
    return dict(m=float(m), S=S, by=by, grid=grid, prof=prof, iv=atm_iv)


class TapeSigns:
    """Running dealer signs per (strike, cp) from the print tape, causal: add(prints up to t) then weights(snapshot).
    dealer sign = −(bought − sold) / total, clipped to ±1 (core/signs.dsign_table); single-leg drops spread legs."""

    def __init__(self, single_leg: bool):
        self.single = single_leg
        self.net: dict = {}
        self.tot: dict = {}

    def add(self, p: pd.DataFrame):
        if p is None or p.empty:
            return
        q = p
        if "valid" in q:
            q = q[q["valid"].astype(bool)]
        if self.single and "spread_leg" in q:
            q = q[~q["spread_leg"].astype(bool)]
        a = q["aggr"].values.astype(float)
        ok = np.isfinite(a) & (a != 0)
        if not ok.any():
            return
        q = q[ok]
        sz = q["size"].values.astype(float)
        g = pd.DataFrame({"k": q["strike"].values.astype(float), "c": np.sign(q["cp"].values.astype(float)),
                          "n": sz * np.sign(a[ok]), "t": sz}).groupby(["k", "c"]).sum()
        for (k, c), r in g.iterrows():
            self.net[(k, c)] = self.net.get((k, c), 0.0) + r["n"]
            self.tot[(k, c)] = self.tot.get((k, c), 0.0) + r["t"]

    def weights(self, s: pd.DataFrame) -> np.ndarray:
        nv = np.where(s["cp"].values > 0, 1.0, -1.0)
        out = nv * UNSEEDED_W
        for i, (k, c) in enumerate(zip(s["strike"].values.astype(float), np.sign(s["cp"].values.astype(float)))):
            t = self.tot.get((k, c), 0.0)
            if t > 0:
                out[i] = float(np.clip(-self.net[(k, c)] / t, -1, 1))
        return out


def _raw_levels(f: dict) -> dict:
    S, by = f["S"], f["by"]
    w = by[(by.index > S * 0.985) & (by.index < S * 1.015)]
    if w.empty:
        return dict(king=None, ceil=None, floor=None)
    up, dn = w[w.index > S], w[w.index < S]
    return dict(king=float(w.abs().idxmax()), ceil=float(up.abs().idxmax()) if len(up) else None,
                floor=float(dn.abs().idxmax()) if len(dn) else None)


def _flip(f: dict):
    g, p, S = f["grid"], f["prof"], f["S"]
    sg = np.sign(p)
    idx = np.where(np.diff(sg) != 0)[0]
    if not len(idx):
        return None
    i = idx[np.argmin(np.abs(g[idx] - S))]
    # linear interpolation of the zero
    x0, x1, y0, y1 = g[i], g[i + 1], p[i], p[i + 1]
    return float(x0 - y0 * (x1 - x0) / (y1 - y0)) if y1 != y0 else float(x0)


def _touch(L, S, iv, m):
    if L is None or not np.isfinite(S):
        return None
    T = max((N - m) / N / 252, 1e-6)
    return float(min(1.0, 2 * (1 - _ncdf(abs(math.log(L / S)) / (max(iv, 0.03) * math.sqrt(T))))))


def build(frames: list[dict]) -> pd.DataFrame:
    """Levels with hysteresis + running colour scale, one row per frame (causal)."""
    rows, cur, pend, scal = [], {k: None for k in KEYS}, {k: (None, 0) for k in KEYS}, []
    for f in frames:
        raw = _raw_levels(f)
        by = f["by"]
        for k in KEYS:
            new, old = raw[k], cur[k]
            if old is None or new is None:
                cur[k] = new
                pend[k] = (None, 0)
                continue
            if new == old:
                pend[k] = (None, 0)
                continue
            ok = abs(by.get(new, 0.0)) >= 1.10 * abs(by.get(old, 0.0))
            # the old level must still be on its side of spot for ceil / floor
            gone = (k == "ceil" and old <= f["S"]) or (k == "floor" and old >= f["S"])
            c, n = pend[k]
            n = n + 1 if (c == new and ok) else (1 if ok else 0)
            pend[k] = (new, n)
            if gone or n >= 2:
                cur[k] = new
                pend[k] = (None, 0)
        scal.append(np.nanpercentile(np.abs(f["prof"]), 95))
        sc = float(np.nanmax(scal)) or 1.0
        fl = _flip(f)
        S, m, iv = f["S"], f["m"], f["iv"]
        row = dict(m=m, S=S, iv=iv, scale=sc, flip=fl, gamma_at=float(np.interp(S, f["grid"], f["prof"])))
        for k in KEYS:
            row[k] = cur[k]
            row[f"{k}_v"] = float(by.get(cur[k], np.nan)) if cur[k] is not None else np.nan
            row[f"{k}_p"] = _touch(cur[k], S, iv, m)
        rows.append(row)
    return pd.DataFrame(rows)


def next_levels(by: pd.Series, S: float, ref, side: int, n: int = 2) -> list[float]:
    """The n biggest |net γ| strikes beyond `ref` (side −1 = below, +1 = above), nearest first."""
    if ref is None:
        return []
    w = by[(by.index > S * 0.97) & (by.index < S * 1.03)]
    w = w[w.index < ref] if side < 0 else w[w.index > ref]
    top = list(w.abs().sort_values(ascending=False).index[:n])
    return sorted(top, reverse=side < 0)


# ── today, incremental on the recorder's chain snapshots ────────────────────────────────────────────────────────────
def today(rec, exp: str, day: str, sign: str = "naive", upto_ms: int | None = None) -> tuple[list[dict], pd.DataFrame]:
    """5-min frames of today's 0DTE, built incrementally as snapshots arrive (each frame uses data up to its own time)."""
    real = getattr(rec, "_rec", rec)
    allst = getattr(real, "_ladder", None)
    if not isinstance(allst, dict) or allst.get("day") != (exp, day):
        allst = {"day": (exp, day)}
    st = allst.get(sign)
    if st is None:
        st = {"frames": [], "last_ts": 0, "tape": TapeSigns(sign == "single-leg") if sign != "naive" else None,
              "pn": 0, "pend": None}
    h = real.chain_df()
    if len(h):
        h = h[(h["exp"].astype(str) == exp) & (h["ts_ms"] > st["last_ts"])]
        t0 = _open_ms(day)
        P = None
        if st["tape"] is not None and len(h):
            P = real._all_prints()
            new = P.iloc[st["pn"]:]
            new = new[new["exp"].astype(str) == exp]
            st["pend"] = new if st["pend"] is None else pd.concat([st["pend"], new], ignore_index=True)
            st["pn"] = len(P)
        for ts in sorted(h["ts_ms"].unique()):
            m = (int(ts) - t0) / 60000.0
            if m < 0 or m >= N:
                continue
            if st["frames"] and m - st["frames"][-1]["m"] < STEP_MIN - 0.25:
                continue
            snap = h[h["ts_ms"] == ts]
            w = None
            if st["tape"] is not None:
                pe = st["pend"]
                if pe is not None and len(pe):
                    now_ = pe["ts_ms"].values <= ts
                    st["tape"].add(pe[now_])
                    st["pend"] = pe[~now_]
                w = st["tape"].weights(snap)
            f = frame(snap, m, w)
            if f is not None:
                f["ts"] = int(ts)
                st["frames"].append(f)
        if len(h):
            st["last_ts"] = int(h["ts_ms"].max())
    allst[sign] = st
    real._ladder = allst
    fr = [f for f in st["frames"] if upto_ms is None or f["ts"] <= upto_ms]
    return fr, build(fr)


# ── saved days ─────────────────────────────────────────────────────────────────────────────────────────────────────
def _pack(frames: list[dict]) -> dict:
    return {"v": 1, "f": [{"m": round(f["m"], 2), "S": round(f["S"], 2), "iv": round(f["iv"], 4),
                           "g0": float(f["grid"][0]), "p": [round(float(x) / 1e6, 1) for x in f["prof"]],
                           "k": [float(x) for x in f["by"].index], "b": [round(float(x) / 1e6, 1) for x in f["by"].values]}
                          for f in frames]}


def _unpack(j: dict) -> list[dict]:
    out = []
    for f in j.get("f", []):
        p = np.array(f["p"], dtype=float) * 1e6
        out.append(dict(m=f["m"], S=f["S"], iv=f["iv"], grid=f["g0"] + np.arange(len(p), dtype=float), prof=p,
                        by=pd.Series(np.array(f["b"], dtype=float) * 1e6, index=np.array(f["k"], dtype=float))))
    return out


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
    _cache["list"] = (time.time(), sorted(out))
    return _cache["list"][1]


def load_day(day: str, sign: str = "naive") -> list[dict] | None:
    key = ("day", day, sign)
    if key in _cache:
        return _cache[key]
    fr = None
    try:
        p = pd.read_parquet(SEED, filters=[("day", "==", day), ("sign", "==", sign)])
        if len(p):
            import json
            fr = _unpack(json.loads(p["blob"].iloc[0]))
    except Exception:                                    # noqa: BLE001
        pass
    if fr is None:
        try:
            from . import state as ST
            j = ST.read_file(f"{STATE_DIR}/{day}.json")
            if isinstance(j, dict) and isinstance(j.get("signs"), dict) and j["signs"].get(sign):
                fr = _unpack(j["signs"][sign])
        except Exception:                                # noqa: BLE001
            pass
    if fr:
        _cache[key] = fr
    return fr


def save_day(rec, day: str) -> bool:
    """After the close (core/ship.py): today's 5-min frames → state/ladderdays/<day>.json."""
    from . import state as ST
    try:
        exp = str(rec.exps[0]) if getattr(rec, "exps", None) else day
        out = {}
        for sg in SIGNS:
            fr, _ = today(rec, exp, day, sg)
            if len(fr) >= 40:
                out[sg] = _pack(fr)
        if "naive" not in out:
            return False
        ST.save_file(f"{STATE_DIR}/{day}.json", {"day": day, "v": 1, "signs": out}, f"ladder day {day}", wait=True)
        _cache.pop("list", None)
        return True
    except Exception:                                    # noqa: BLE001
        return False


def hhmm(m: float) -> str:
    m = int(m)
    return f"{(570 + m) // 60}:{(570 + m) % 60:02d}"
