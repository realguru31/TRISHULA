"""v0.45.0 EXPERIMENTAL · VS3D ▸ Volland-style 0DTE dealer exposure (core/volland.py has the method + its limits)."""
from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import volland as VL
from core import vs3d_data as D

BG = "#0e1117"
GRK = {"Charm": ("charm", "$ delta per hour passing (+ = dealers sell as time passes, bearish)"),
       "Vanna": ("vanna", "$ delta per +1 vol point (+ = magnet, − = repellent)"),
       "Gamma": ("gamma", "$ per 1 % move (+ = support/resistance, − = permissive)"),
       "DAG": ("dag", "delta-adjusted gamma (+ = dealer buying, − = dealer selling)")}


def _m(x):
    return f"${x / 1e6:+,.1f}M" if abs(x) < 1e9 else f"${x / 1e9:+,.2f}B"


def render(rec, ctl, ts_ms=None):
    st.caption("EXPERIMENTAL · after the Volland user guide (Jun 2024): each 0DTE print classified as dealer-bought or "
               "-sold (customer at the ask = dealer sold), accumulated per contract, greeks at each contract's live IV, "
               "dealer perspective. Not Volland's data or classifier, and only today's tape (Volland accumulates from "
               "each contract's first trade) — untested; read with the other tabs.")
    c1, c2, c3, c4, c5 = st.columns([1.2, 1, 1.1, 1.2, 1.4])
    gk = c1.segmented_control("greek", list(GRK), default="Charm", key="vl_greek") or "Charm"
    kind = c2.segmented_control("side", ["both", "calls", "puts"], default="both", key="vl_kind") or "both"
    tape = c3.segmented_control("tape", ["all prints", "single-leg"], default="all prints", key="vl_tape") or "all prints"
    opening = c4.toggle("+ opening book (pre-today sign × OI)", value=False, key="vl_open",
                        help="Adds each contract's pre-today dealer sign × open interest — the expiring position that "
                             "was there before the open. Off = today's tape only (Volland 0DTE is mostly today's trades).")
    half = c5.slider("strikes ± pts", 20, 150, 60, 5, key="vl_half")
    exp = ctl.get("exp") or (str(rec.exps[0]) if getattr(rec, "exps", None) else None)
    if not exp:
        st.info("waiting for the chain")
        return
    ch, S, now = D.frame(rec, [exp], ts_ms)
    if ch is None or not len(ch) or not (S == S):
        st.info("waiting for greeks / spot")
        return
    p = rec.prints_df(exp)
    if ts_ms is not None and len(p):
        p = p[p["ts_ms"] <= ts_ms]
    if not len(p):
        st.info("no prints yet for " + exp)
        return
    op = None
    if opening:
        t = rec.dsign_table(exp)
        op = dict(zip(t["sym"].astype(str), t["seed_dsign"])) if len(t) and "seed_dsign" in t else None
    end = pd.Timestamp(f"{exp} 16:00")
    T = max((end - pd.Timestamp(now)).total_seconds(), 300) / (365.25 * 86400)
    bk = VL.dealer_book(p, ch, single_leg=(tape == "single-leg"), opening=op)
    ex = VL.exposure(bk, S, T, kind)
    cur = VL.aggregate_curve(bk, S, T, half, kind=kind)
    col, unit = GRK[gk]
    lis = VL.lines_in_sand(cur, "charm" if col in ("charm", "dag") else col)
    pdm = VL.paradigm(bk, S, T, max(15.0, half / 2))

    o_str = None
    try:
        o_str = D.open_straddle(rec, [exp], pd.Timestamp(now).date())
    except Exception:                                    # noqa: BLE001
        pass
    tod = pd.Timestamp(now).time()
    flags = []
    if dt.time(13, 30) <= tod <= dt.time(15, 0):
        flags.append("🕑 dealer o'clock (13:30–15:00): hedging concentrates")
    try:
        o = D.true_open(rec, pd.Timestamp(now).date())
        if o and o_str and abs(S - o) > 1.5 * o_str:
            flags.append(f"⚠ out of bounds: {S - o:+.0f} pts from the open > 1.5 × opening straddle ${o_str:.2f} — "
                         "dealers hedge early")
    except Exception:                                    # noqa: BLE001
        pass
    near = sorted(lis, key=lambda x: abs(x - S))
    m = st.columns(6)
    m[0].metric("paradigm", pdm["name"], help=pdm["how"])
    m[1].metric("aggregate charm / h", _m(ex["charm"].sum()), help="+ bearish (dealers sell as time passes) · − bullish")
    m[2].metric("vanna / +1 vol", _m(ex["vanna"].sum()))
    m[3].metric("gamma / 1 %", _m(ex["gamma"].sum()))
    m[4].metric("net dealer premium", _m(bk["prem"].sum()), help="+ = dealers collected premium today on this expiry")
    m[5].metric("line in the sand", f"{near[0]:,.0f}" if near else "—", help="where aggregate charm flips sign")
    st.caption(f"{pdm['name']}: {pdm['how']} · customers near the money (delta-weighted): calls {pdm['calls']:+,.0f} · "
               f"puts {pdm['puts']:+,.0f}" + (" · " + " · ".join(flags) if flags else ""))

    w = ex[(ex["strike"] - S).abs() <= half]
    f = go.Figure(go.Bar(x=w["strike"], y=w[col], marker_color=np.where(w[col] >= 0, "#2ecc71", "#e74c3c"),
                         hovertemplate="%{x:.0f}<br>%{y:$,.0f}<extra></extra>"))
    f.add_vline(x=S, line=dict(color="white", dash="dash"), annotation_text=f"spot {S:,.1f}")
    for x in near[:3]:
        f.add_vline(x=x, line=dict(color="#f1c40f", dash="dot"), annotation_text=f"LIS {x:,.0f}")
    f.update_layout(template="plotly_dark", paper_bgcolor=BG, plot_bgcolor=BG, height=380,
                    margin=dict(l=40, r=20, t=30, b=30), title=f"0DTE {exp} · dealer {gk} by strike · {unit}")
    st.plotly_chart(f, width="stretch", key="vl_bars")

    g = go.Figure(go.Scatter(x=cur["price"], y=cur[col if col != "dag" else "gamma"], mode="lines", line=dict(color="#5dade2")))
    g.add_hline(y=0, line=dict(color="#888"))
    g.add_vline(x=S, line=dict(color="white", dash="dash"))
    g.update_layout(template="plotly_dark", paper_bgcolor=BG, plot_bgcolor=BG, height=260,
                    margin=dict(l=40, r=20, t=30, b=30),
                    title=f"aggregate dealer {gk if gk != 'DAG' else 'Gamma'} if spot were at … (positions + IV fixed)")
    st.plotly_chart(g, width="stretch", key="vl_curve")
