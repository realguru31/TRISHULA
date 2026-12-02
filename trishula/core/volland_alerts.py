"""v0.45.0 EXPERIMENTAL · screen alerts following the Volland 0DTE method (user guide Jun 2024, p.21–28 + vol.land help).

Evaluated every STEP minutes from 10:30 ET with ONLY the data known at that minute (prints so far + the chain snapshot of
that minute), so an alert, once shown, never changes. At each step:
    book      = today's 0DTE tape per contract, dealer side (core/volland.dealer_book)
    paradigm  = BofA / Sidial / GEX / Anti-GEX from customer calls & puts near the money (delta-weighted)
    curve     = aggregate dealer charm if spot were at each price (positions + IV fixed)
    up / dn   = nearest prices above / below spot where aggregate charm changes sign
Volland's reading of those crossings (guide p.26–27): in GEX (bullish) the crossing above spot is the TARGET (charm turns
neutral there) and the one below is the LINE IN THE SAND (dealers stop supporting, start selling); Anti-GEX mirror.
In BofA the dealers defend the range between the two lines (fade the edges); Sidial = stand aside.

Alerts (guide wording in quotes):
  BUY/SELL bias   paradigm GEX / Anti-GEX holds 2 steps → "buy (sell) until the target is reached, stop when the line in
                  the sand is breached"; target and stop printed.
  FADE            BofA holds and price trades into the lower (upper) line → BUY (SELL) back toward the middle
                  ("fade large moves").
  BREAK           price closes through the line in the sand (a level ≥ 5 pts away, stable within 3 pts for 2 steps — rule
                  tightened after the first replay, so its record is in-sample) → follow the break ("10–15 point move in roughly
                  5 minutes", dealers gamma-hedge); 20-min cooldown per side.
  OUT OF BOUNDS   price > 1.5 × opening straddle from the open → dealers hedge early, follow (once per side).
  DEALER O'CLOCK  13:30: aggregate charm at spot − → BUY drift, + → SELL drift (dealer hedging concentrates 13:30–15:00).
Every alert is graded on the SPX path after it: points 15/30/60 min later in its direction, and whether target or stop
was touched first within 60 min. Nothing here is fitted; untested until the daily research run has ~15 days.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import volland as VL

STEP, START, COOL, HALF, WIDTH = 5, 10 * 60 + 30, 20, 60.0, 30.0
YR = 365.25 * 86400


def _t0_ms(day: str) -> int:
    from .timeutil import ET
    return int(pd.Timestamp(f"{day} 09:30").tz_localize(ET).value // 10**6)


def states(prints: pd.DataFrame, chain_hist: pd.DataFrame, exp: str, day: str, spx: pd.DataFrame, upto_m: int,
           single_leg: bool = False, from_m: int = START) -> pd.DataFrame:
    """One row per STEP minute (10:30 → upto_m, minutes since midnight ET) from data known at that minute.
    spx: DataFrame indexed by minute-of-day with columns c, h, l."""
    t0 = _t0_ms(day)
    ch = chain_hist[chain_hist["exp"].astype(str) == exp]
    if not len(ch) or not len(spx):
        return pd.DataFrame()
    snaps = np.sort(ch["ts_ms"].unique())
    pts = prints.sort_values("ts_ms")
    pts_ms = pts["ts_ms"].values
    rows = []
    for m in range(max(START, from_m), min(upto_m, 15 * 60 + 55) + 1, STEP):   # v0.46.0: only the steps not computed yet
        ms = t0 + (m - 570) * 60_000
        i = np.searchsorted(snaps, ms, side="right") - 1
        if i < 0 or ms - snaps[i] > 10 * 60_000 or m not in spx.index:
            continue
        snap = ch[ch["ts_ms"] == snaps[i]]
        S = float(spx.at[m, "c"])
        T = max((16 * 60 - m) * 60, 300) / YR
        bk = VL.dealer_book(pts.iloc[:np.searchsorted(pts_ms, ms, side="right")], snap, single_leg=single_leg)
        cur = VL.aggregate_curve(bk, S, T, HALF, n=61)
        xs = VL.lines_in_sand(cur, "charm")
        up = min([x for x in xs if x > S], default=np.nan)
        dn = max([x for x in xs if x < S], default=np.nan)
        pdm = VL.paradigm(bk, S, T, WIDTH)
        c0 = float(np.interp(S, cur["price"], cur["charm"]))
        rows.append(dict(m=m, S=S, paradigm=pdm["name"], calls=pdm["calls"], puts=pdm["puts"], charm=c0, up=up, dn=dn))
    return pd.DataFrame(rows)


def alerts(st: pd.DataFrame, spx: pd.DataFrame, open_px: float | None, open_strad: float | None) -> pd.DataFrame:
    """States → alerts (each decided at its own step) with their grading on the later SPX path."""
    cols = ["m", "kind", "dir", "px", "target", "stop", "why"]
    if st is None or not len(st):
        return pd.DataFrame(columns=cols)
    out, last_par, last_brk, oob_done, clock_done = [], None, {1: -999, -1: -999}, set(), False
    prev = None
    for k, r in enumerate(st.itertuples()):
        par = r.paradigm
        held = k > 0 and st.iloc[k - 1]["paradigm"] == par
        if held and par != last_par and par in ("GEX", "Anti-GEX", "BofA", "Sidial"):
            last_par = par
            if par == "GEX":
                out.append((r.m, "BIAS", 1, r.S, r.up, r.dn, "GEX paradigm (customers long puts, short calls): buy to the "
                            "target, stop below the line in the sand"))
            elif par == "Anti-GEX":
                out.append((r.m, "BIAS", -1, r.S, r.dn, r.up, "Anti-GEX paradigm (customers short puts, long calls): sell to "
                            "the target, stop above the line in the sand"))
            elif par == "BofA":
                out.append((r.m, "RANGE", 0, r.S, r.up, r.dn, "BofA paradigm (customers long calls + puts): dealers defend "
                            "the range — fade moves into the lines"))
            else:
                out.append((r.m, "ASIDE", 0, r.S, np.nan, np.nan, "Sidial paradigm (customers short calls + puts): dealers "
                            "scalp gamma, whipsaw — stand aside"))
        if prev is not None:
            lo = spx.loc[prev.m + 1:r.m, "l"].min() if (prev.m + 1) <= r.m else np.nan
            hi = spx.loc[prev.m + 1:r.m, "h"].max() if (prev.m + 1) <= r.m else np.nan
            if last_par == "BofA" and par == "BofA":
                if prev.dn == prev.dn and lo == lo and lo <= prev.dn and r.S > prev.dn:
                    out.append((r.m, "FADE", 1, r.S, (prev.up + prev.dn) / 2 if prev.up == prev.up else np.nan, prev.dn - 10,
                                f"BofA: tagged the lower line {prev.dn:,.0f} and held — buy back toward the middle"))
                if prev.up == prev.up and hi == hi and hi >= prev.up and r.S < prev.up:
                    out.append((r.m, "FADE", -1, r.S, (prev.up + prev.dn) / 2 if prev.dn == prev.dn else np.nan, prev.up + 10,
                                f"BofA: tagged the upper line {prev.up:,.0f} and held — sell back toward the middle"))
            pp = st.iloc[k - 2] if k >= 2 else None
            for d, lvl, lvl0 in ((1, prev.up, pp.up if pp is not None else np.nan),
                                 (-1, prev.dn, pp.dn if pp is not None else np.nan)):
                # v0.45.0b (after the first replay, so in-sample): a line counts only if it was a defended level —
                # ≥ 5 pts from price and stable within 3 pts for 2 steps (the raw line followed price and fired on chop)
                stable = lvl == lvl and lvl0 == lvl0 and abs(lvl - lvl0) <= 3 and abs(prev.S - lvl) >= 5
                if stable and (r.S - lvl) * d > 0 and r.m - last_brk[d] >= COOL:
                    last_brk[d] = r.m
                    out.append((r.m, "BREAK", d, r.S, r.S + 12 * d, lvl - 5 * d,
                                f"closed through the line in the sand {lvl:,.0f} — dealers switch to hedging with the move "
                                "(Volland: 10–15 pts in ~5 min)"))
        if open_px and open_strad:
            dd = r.S - open_px
            d = int(np.sign(dd))
            if abs(dd) > 1.5 * open_strad and d not in oob_done:
                oob_done.add(d)
                out.append((r.m, "OUT OF BOUNDS", d, r.S, np.nan, np.nan,
                            f"{dd:+.0f} pts from the open > 1.5 × opening straddle ${open_strad:.2f}: dealers hedge early, "
                            "trend"))
        if not clock_done and r.m >= 13 * 60 + 30:
            clock_done = True
            d = -1 if r.charm > 0 else 1
            agree = {"GEX": 1, "Anti-GEX": -1}.get(par)
            out.append((r.m, "DEALER O'CLOCK", d, r.S, np.nan, np.nan,
                        f"aggregate charm {'+' if r.charm > 0 else '−'} at spot → dealers {'sell' if d < 0 else 'buy'} as time "
                        "passes" + ("" if agree is None else (" · agrees with " if agree == d else " · AGAINST ") + par)))
        prev = r
    return pd.DataFrame(out, columns=cols)


def grade(al: pd.DataFrame, spx: pd.DataFrame) -> pd.DataFrame:
    """Points 15/30/60 min after each alert in its direction (NaN until known) + target/stop touched first (60 min)."""
    if al is None or not len(al):
        return al
    g = al.copy()
    last = int(spx.index.max()) if len(spx) else 0
    for h in (15, 30, 60):
        g[f"pts{h}"] = [((spx.at[m + h, "c"] - px) * d) if d and (m + h) in spx.index else np.nan
                        for m, px, d in zip(g["m"], g["px"], g["dir"])]
    res = []
    for r in g.itertuples():
        if not r.dir or not (r.target == r.target and r.stop == r.stop):
            res.append("")
            continue
        w = spx.loc[r.m + 1:min(r.m + 60, last)]
        hit = ""
        for x in w.itertuples():
            t_hit = (x.h >= r.target) if r.dir > 0 else (x.l <= r.target)
            s_hit = (x.l <= r.stop) if r.dir > 0 else (x.h >= r.stop)
            if s_hit:
                hit = "stop"
                break
            if t_hit:
                hit = "target"
                break
        res.append(hit or ("open" if r.m + 60 > last else "neither"))
    g["result"] = res
    return g
