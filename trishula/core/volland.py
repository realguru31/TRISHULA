"""v0.45.0 EXPERIMENTAL · Volland-style dealer exposure for 0DTE (from the Volland user guide, Jun 2024).

What Volland does (guide p.6, p.13): every OPRA option trade is classified as dealer-bought or dealer-written, its greeks
are computed, and the dealer book is accumulated per strike and expiry → exposure bars by strike (gamma, delta-adjusted
gamma, vanna, charm). For 0DTE the driving greek is CHARM (p.8, p.22): dealers hedge toward being charm/vanna-neutral,
and the shape of the 0DTE charm bars around spot falls into one of four "paradigms" (p.10, p.23–27):
    BofA      customers long calls AND long puts   → dealers short premium, want price to stay put   → fade moves
    Sidial    customers short calls AND short puts → dealers long premium, gamma-scalp               → volatile
    GEX       customers long puts, short calls     → bullish drift to a target                       → buy to target
    Anti-GEX  customers short puts, long calls     → bearish drift to a target                       → sell to target
"Line in the sand" = the price where aggregate charm flips sign (dealers switch from fading to helping the move);
"target" = where aggregate charm/vanna would be neutral. Paradigms usually form by ~10:30 ET; dealer hedging concentrates
13:30–15:00 ("dealer o'clock"); a move > 1.5 × the opening straddle is "out of bounds" (hedging starts early).

What we can do with our data: classify each print by its aggressor side (customer bought at the ask = dealer sold),
accumulate today's 0DTE tape per contract (optionally + the opening book: overnight sign × OI), and price the greeks
with the live IV of each contract. Not Volland's data or model: their classifier also uses surrounding orders and
Black-Scholes fair value, and they accumulate from each contract's first trade (we see today's tape only).

Sign conventions (Volland p.12, dealer perspective, charm = delta change per HOUR PASSING):
    charm  + above or below spot → bearish (dealers sell as time passes) · − → bullish
    gamma  + → support/resistance · − → permissive          DAG = gamma with the sign flipped above spot
    vanna  + → magnet · − → repellent (assumes IV falls when spot rises)
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import norm

HOUR = 1.0 / (365.25 * 24)
PARADIGMS = {(1, 1): "BofA", (-1, -1): "Sidial", (-1, 1): "GEX", (1, -1): "Anti-GEX"}
HOW = {"BofA": "customers long calls + puts · dealers short premium, defend the range · fade large moves",
       "Sidial": "customers short calls + puts · dealers long premium, scalp gamma · volatile, whipsaw",
       "GEX": "customers long puts, short calls · bullish drift to the target · stop below the line in the sand",
       "Anti-GEX": "customers short puts, long calls · bearish drift to the target · stop above the line in the sand",
       "mixed": "no clear paradigm"}


def _bs(S, K, T, iv, cp):
    S, K, T, iv = (np.asarray(x, float) for x in (S, K, T, iv))
    sq = iv * np.sqrt(T)
    d1 = (np.log(S / K) + 0.5 * iv * iv * T) / sq
    d2 = d1 - sq
    pdf = norm.pdf(d1)
    delta = np.where(cp > 0, norm.cdf(d1), norm.cdf(d1) - 1.0)
    gamma = pdf / (S * sq)
    vanna = -pdf * d2 / iv                               # d delta / d sigma (per 1.00 vol)
    charm = pdf * d2 / (2 * T)                           # d delta / d t, time PASSING (r = q = 0; same for calls and puts)
    return delta, gamma, vanna, charm                    # checked by finite difference: OTM call delta decays → charm < 0


def dealer_book(prints: pd.DataFrame, chain: pd.DataFrame, single_leg: bool = False, opening: dict | None = None) -> pd.DataFrame:
    """Per contract: dealer net contracts from today's tape (− customer net bought), optionally + opening book
    (seed_dsign = the contract's pre-today customer flow, dealer sign, × OI). → columns sym, strike, cp, iv, oi, dealer, cust, prem (dealer net premium $)."""
    p = prints
    if single_leg and "spread_leg" in p:
        p = p[~p["spread_leg"].fillna(False).astype(bool)]
    a = np.sign(pd.to_numeric(p["aggr"], errors="coerce").fillna(0).values)
    sz = p["size"].astype(float).values
    g = pd.DataFrame({"sym": p["sym"].astype(str).values, "cust": a * sz, "prem": a * sz * p["px"].astype(float).values * 100})   # customer bought → dealer collected
    g = g.groupby("sym")[["cust", "prem"]].sum()
    c = chain.drop_duplicates("sym", keep="last").set_index(chain.drop_duplicates("sym", keep="last")["sym"].astype(str))
    b = c[["strike", "cp", "iv", "oi"]].join(g, how="left").fillna({"cust": 0.0, "prem": 0.0})
    b["dealer"] = -b["cust"]
    if opening:                                          # opening book: pre-today sign (dealer convention) × OI
        ds = pd.Series(opening, dtype=float).reindex(b.index)
        b["dealer"] = b["dealer"] + (ds * b["oi"]).fillna(0.0)
    return b.reset_index().rename(columns={"index": "sym"})


def exposure(book: pd.DataFrame, S: float, T: float, kind: str = "both") -> pd.DataFrame:
    """Dealer exposure by strike at spot S, T years to expiry, in notional $:
    charm $ delta per hour passing · vanna $ delta per +1 vol point · gamma $ per 1 % move · DAG · delta $."""
    b = book.dropna(subset=["iv"])
    b = b[(b["iv"] > 0.01) & (b["dealer"] != 0)]
    if kind == "calls":
        b = b[b["cp"] > 0]
    elif kind == "puts":
        b = b[b["cp"] < 0]
    if not len(b):
        return pd.DataFrame(columns=["strike", "charm", "vanna", "gamma", "dag", "delta"])
    d, gm, va, ch = _bs(S, b["strike"].values, max(T, 60 * HOUR / 60), b["iv"].values, b["cp"].values)
    q = b["dealer"].values * 100.0
    out = pd.DataFrame({"strike": b["strike"].values,
                        "charm": q * ch * HOUR * S,
                        "vanna": q * va * 0.01 * S,
                        "gamma": q * gm * S * S * 0.01,
                        "delta": q * d * S})
    out["dag"] = np.where(out["strike"] > S, -out["gamma"], out["gamma"])
    return out.groupby("strike", as_index=False).sum()


def aggregate_curve(book: pd.DataFrame, S0: float, T: float, half: float, n: int = 81, kind: str = "both") -> pd.DataFrame:
    """Total dealer charm / vanna / gamma if spot were at each price in S0 ± half (positions and IVs held fixed)."""
    P = np.linspace(S0 - half, S0 + half, n)
    rows = [(p, *exposure(book, p, T, kind)[["charm", "vanna", "gamma"]].sum().values) for p in P]
    return pd.DataFrame(rows, columns=["price", "charm", "vanna", "gamma"])


def lines_in_sand(curve: pd.DataFrame, col: str = "charm") -> list:
    """Prices where the aggregate greek changes sign (nearest first is the active line)."""
    v, p = curve[col].values, curve["price"].values
    out = []
    for i in range(len(v) - 1):
        if v[i] == 0 or np.sign(v[i]) != np.sign(v[i + 1]):
            out.append(float(p[i] - v[i] * (p[i + 1] - p[i]) / (v[i + 1] - v[i])) if v[i + 1] != v[i] else float(p[i]))
    return out


def paradigm(book: pd.DataFrame, S: float, T: float, width: float) -> dict:
    """Customer side near the money (|strike − spot| ≤ width), delta-weighted: calls and puts → one of the four."""
    b = book.dropna(subset=["iv"])
    b = b[(b["strike"] - S).abs() <= width]
    if not len(b):
        return dict(name="mixed", calls=0.0, puts=0.0, how=HOW["mixed"])
    d, *_ = _bs(S, b["strike"].values, max(T, HOUR), b["iv"].values, b["cp"].values)
    w = np.abs(d) * b["cust"].values
    cs, ps = float(w[b["cp"].values > 0].sum()), float(w[b["cp"].values < 0].sum())
    tot = abs(cs) + abs(ps)
    if tot <= 0:
        return dict(name="mixed", calls=cs, puts=ps, how=HOW["mixed"])
    sc = int(np.sign(cs)) if abs(cs) >= 0.15 * tot else 0
    sp = int(np.sign(ps)) if abs(ps) >= 0.15 * tot else 0
    name = PARADIGMS.get((sc, sp), "mixed")
    return dict(name=name, calls=cs, puts=ps, how=HOW[name])
