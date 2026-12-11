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


GUIDE_WIDTH = 30.0       # strikes counted as "around spot" for the charm-shape read (the guide shows ~±30 pts of bars)


def guide_paradigm(book: pd.DataFrame, S: float, T: float) -> tuple:
    """v0.49.0 (user 9 Dec: "as they are in theory"): the paradigm read the way the guide reads it — from the SHAPE of
    the 0DTE dealer charm bars around spot (p.24–27, sign convention p.12 / p.31: + bearish, − bullish):
        GEX       "strong negative charm on both sides of the price" (p.26)         below −, above −
        Anti-GEX  the mirror — bearish, bottom at the balance point (p.27)          below +, above +
        BofA      customers long calls + puts: dealers short both → bars push price back to the middle
                  (short put below spot = −, short call above = +)                    below −, above +
        Sidial    customers short calls + puts: the mirror, price pushed away from the balance point   below +, above −
    → (name, charm sum below spot, charm sum above spot)."""
    ex = VL.exposure(book, S, T)
    if not len(ex):
        return "mixed", 0.0, 0.0
    b = ex[(ex["strike"] < S) & (ex["strike"] >= S - GUIDE_WIDTH)]["charm"].sum()
    a = ex[(ex["strike"] > S) & (ex["strike"] <= S + GUIDE_WIDTH)]["charm"].sum()
    if b == 0 or a == 0:
        return "mixed", float(b), float(a)
    name = {(-1, -1): "GEX", (1, 1): "Anti-GEX", (-1, 1): "BofA", (1, -1): "Sidial"}[(int(np.sign(b)), int(np.sign(a)))]
    return name, float(b), float(a)


def _strike(x: float) -> float:
    return float(np.round(x / 5.0) * 5.0)


def alerts_guide(st: pd.DataFrame, spx: pd.DataFrame, open_px: float | None, open_strad: float | None) -> pd.DataFrame:
    """v0.49.0 — the guide's rules only, nothing tuned (Volland user guide Jun 2024, page refs in each 'why'):
      PARADIGM   the first step from 10:30 with one of the four paradigms sets the day ("typically once formed at around
                 10:30 a.m. Eastern, that is the paradigm for the rest of the day", p.28) — later reads are not traded:
                   GEX → BUY "until target, stop when the bearish line in the sand is breached" (p.28)
                   Anti-GEX → SELL until target, stop at the bullish line in the sand (p.28)
                   BofA → RANGE: futures neutral, "fade large moves"; options: iron condors / flies (p.28)
                   Sidial → ASIDE: "be nimble"; options: long straddle / long gamma (p.28)
      STOP / TARGET  GEX / Anti-GEX day: the 10:30 trade ends when the line in the sand is breached (stop, p.28) or the
                 target — where dealers are risk-neutral (p.25) — is reached, whichever comes first
      FADE       BofA day: price tests a line in the sand and closes back inside → fade toward the other side (p.24, p.28);
                 no target or stop is given in the guide, so none is set
      BREAK      BofA day: price closes through a line in the sand → follow: "a 10-15 point move in a roughly 5 minute
                 timeframe" (p.24); the broken strike is not used again ("the new extreme becomes the next line", p.24)
      OUT OF BOUNDS  move from the open > 1.5 × the opening straddle (p.21): dealers may hedge before dealer o'clock
      DEALER O'CLOCK 13:30 ("1:30-3:00 p.m. Eastern, dealers begin to aggressively hedge their book", p.10): aggregate
                 charm at spot + → dealers sell, − → dealers buy (p.12 / p.31)."""
    cols = ["m", "kind", "dir", "px", "target", "stop", "why"]
    if st is None or not len(st) or "gparadigm" not in st:
        return pd.DataFrame(columns=cols)
    out, day_par, last_info, broken, oob_done, clock_done, prev = [], None, None, set(), set(), False, None
    trade = None
    for r in st.itertuples():
        par = r.gparadigm
        if day_par is None and par in ("GEX", "Anti-GEX", "BofA", "Sidial"):
            day_par = last_info = par
            if par in ("GEX", "Anti-GEX"):
                d0 = 1 if par == "GEX" else -1
                trade = dict(dir=d0, target=r.up if d0 > 0 else r.dn, stop=r.dn if d0 > 0 else r.up, done=False)
            if par == "GEX":
                out.append((r.m, "PARADIGM", 1, r.S, r.up, r.dn, "GEX — negative charm on both sides of price (p.26): "
                            "buy until the target, stop when the bearish line in the sand is breached (p.28)"))
            elif par == "Anti-GEX":
                out.append((r.m, "PARADIGM", -1, r.S, r.dn, r.up, "Anti-GEX — positive charm on both sides (p.27): sell "
                            "until the target, stop when the bullish line in the sand is breached (p.28)"))
            elif par == "BofA":
                out.append((r.m, "PARADIGM", 0, r.S, np.nan, np.nan, "BofA — customers long calls + puts (p.24): futures "
                            "neutral, fade large moves; options: sell iron condors / flies (p.28)"))
            else:
                out.append((r.m, "PARADIGM", 0, r.S, np.nan, np.nan, "Sidial — customers short calls + puts (p.25): "
                            "volatile, be nimble; options: long straddle / long gamma (p.28)"))
        if prev is not None and day_par is not None:
            lo = spx.loc[prev.m + 1:r.m, "l"].min()
            hi = spx.loc[prev.m + 1:r.m, "h"].max()
            if day_par == "BofA":
                if prev.dn == prev.dn and lo == lo and lo <= prev.dn and r.S > prev.dn:
                    out.append((r.m, "FADE", 1, r.S, np.nan, np.nan, f"BofA: tested the lower line in the sand "
                                f"{prev.dn:,.0f} and closed back inside — fade the move (p.24, p.28)"))
                if prev.up == prev.up and hi == hi and hi >= prev.up and r.S < prev.up:
                    out.append((r.m, "FADE", -1, r.S, np.nan, np.nan, f"BofA: tested the upper line in the sand "
                                f"{prev.up:,.0f} and closed back inside — fade the move (p.24, p.28)"))
            if day_par == "BofA":                        # the guide's break (p.24) is a BofA-day event
                for d, lvl in ((1, prev.up), (-1, prev.dn)):
                    if lvl == lvl and (r.S - lvl) * d > 0 and (prev.S - lvl) * d <= 0 and _strike(lvl) not in broken:
                        broken.add(_strike(lvl))
                        out.append((r.m, "BREAK", d, r.S, lvl + 12.5 * d, np.nan, f"BofA: closed through the line in "
                                    f"the sand {lvl:,.0f} — dealers switch to gamma hedging: 10–15 pts in ~5 min (p.24)"))
            elif day_par in ("GEX", "Anti-GEX") and trade is not None and not trade["done"]:
                d0, tgt, stp = trade["dir"], trade["target"], trade["stop"]   # the 10:30 trade's own exits (p.28)
                if stp == stp and (lo <= stp if d0 > 0 else hi >= stp):
                    trade["done"] = True
                    out.append((r.m, "STOP", 0, r.S, np.nan, np.nan, f"{day_par}: the line in the sand {stp:,.0f} was "
                                f"breached — exit the {'long' if d0 > 0 else 'short'} (p.28)"))
                elif tgt == tgt and (hi >= tgt if d0 > 0 else lo <= tgt):
                    trade["done"] = True
                    out.append((r.m, "TARGET", 0, r.S, np.nan, np.nan, f"{day_par}: target {tgt:,.0f} reached — dealers "
                                f"are risk-neutral there (p.25)"))
        if open_px and open_strad:
            dd = r.S - open_px
            d = int(np.sign(dd))
            if abs(dd) > 1.5 * open_strad and d not in oob_done:
                oob_done.add(d)
                out.append((r.m, "OUT OF BOUNDS", d, r.S, np.nan, np.nan, f"{dd:+.0f} pts from the open > 1.5 × opening "
                            f"straddle ${open_strad:.2f} — dealers may hedge before dealer o'clock (p.21)"))
        if not clock_done and r.m >= 13 * 60 + 30:
            clock_done = True
            d = -1 if r.charm > 0 else 1
            out.append((r.m, "DEALER O'CLOCK", d, r.S, np.nan, np.nan, f"13:30 — dealers hedge aggressively 1:30–3:00 "
                        f"(p.10); aggregate charm {'+' if r.charm > 0 else '−'} at spot → dealers "
                        f"{'sell' if d < 0 else 'buy'} (p.12)"))
        prev = r
    return pd.DataFrame(out, columns=cols)


def grade_guide(al: pd.DataFrame, spx: pd.DataFrame) -> pd.DataFrame:
    """grade() plus, for BREAK, whether the guide's 10 pts came within 5 min ("hit10in5")."""
    g = grade(al, spx)
    if g is None or not len(g):
        return g
    hits = []
    for r in g.itertuples():
        if r.kind != "BREAK":
            hits.append("")
            continue
        w = spx.loc[r.m + 1:r.m + 5]
        best = ((w["h"].max() - r.px) if r.dir > 0 else (r.px - w["l"].min())) if len(w) else np.nan
        hits.append("" if best != best else ("yes" if best >= 10 else "no"))
    g["hit10in5"] = hits
    return g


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
        gp, cb, ca = guide_paradigm(bk, S, T)
        rows.append(dict(m=m, S=S, paradigm=pdm["name"], calls=pdm["calls"], puts=pdm["puts"], charm=c0, up=up, dn=dn,
                         gparadigm=gp, ch_below=cb, ch_above=ca))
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
