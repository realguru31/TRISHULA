"""v0.45.0 EXPERIMENTAL · VS3D ▸ Volland-style 0DTE dealer exposure (core/volland.py has the method + its limits)."""
from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import json
import os

from core import volland as VL
from core import volland_alerts as VA
from core import vs3d_data as D

BG = "#0e1117"
GRK = {"Charm": ("charm", "$ delta per hour passing (+ = dealers sell as time passes, bearish)"),
       "Vanna": ("vanna", "$ delta per +1 vol point (+ = magnet, − = repellent)"),
       "Gamma": ("gamma", "$ per 1 % move (+ = support/resistance, − = permissive)"),
       "DAG": ("dag", "delta-adjusted gamma (+ = dealer buying, − = dealer selling)")}


def _m(x):
    return f"${x / 1e6:+,.1f}M" if abs(x) < 1e9 else f"${x / 1e9:+,.2f}B"


TRACK = os.path.join(os.path.dirname(VA.__file__), "data", "volland_alerts_track.json")
TRACK_GUIDE = os.path.join(os.path.dirname(VA.__file__), "data", "volland_guide_track.json")   # v0.49.0
RULES = ["guide (as written)", "ours (tuned)"]
ICON = {1: "🟢 BUY", -1: "🔴 SELL", 0: "⚪"}
_cache: dict = {}


def _spx(rec, day):
    from core import lean as LN
    c = LN.spx_minutes(rec)
    if not len(c):
        return pd.DataFrame(columns=["c", "h", "l"])
    t = pd.to_datetime(c["m"], unit="ms", utc=True).dt.tz_convert("America/New_York")
    c = c[t.dt.strftime("%Y-%m-%d") == day]
    t = t[c.index]
    c = c.assign(mm=(t.dt.hour * 60 + t.dt.minute).values)
    return c.groupby("mm").agg(c=("c", "last"), h=("h", "max"), l=("l", "min"))


def _track(path: str = TRACK) -> pd.DataFrame:
    try:
        r = pd.DataFrame(json.load(open(path))["rows"])
    except Exception:                                    # noqa: BLE001
        return pd.DataFrame()
    g = r.groupby("kind").agg(alerts=("n", "sum"), days=("day", "nunique"), graded=("n30", "sum"), pts=("pts30", "sum"),
                              wins=("win30", "sum"), target=("target", "sum"), stop=("stop", "sum"))
    g["avg pts @30 min"] = (g["pts"] / g["graded"].where(g["graded"] > 0)).round(1)
    g["right @30 min"] = (g["wins"] / g["graded"].where(g["graded"] > 0)).map(lambda x: f"{x:.0%}" if x == x else "—")
    g["target / stop first"] = g["target"].astype(str) + " / " + g["stop"].astype(str)
    return g[["alerts", "days", "avg pts @30 min", "right @30 min", "target / stop first"]]


DISK = "/tmp/trishula_data/volland"


def _disk_path(key):
    day, exp, sl = key
    return os.path.join(DISK, f"{day}_{exp}_{'sl' if sl else 'all'}.parquet")


def _disk_load(key):
    try:
        d = pd.read_parquet(_disk_path(key))
        if "gparadigm" not in d:                         # saved by v0.48 or earlier → recompute with the guide columns
            return None
        return (int(d["m"].max()), d) if len(d) else None
    except Exception:                                    # noqa: BLE001
        return None


def _disk_save(key, have):
    try:
        os.makedirs(DISK, exist_ok=True)
        if len(have[1]):
            have[1].to_parquet(_disk_path(key))
        for f in os.listdir(DISK):                       # keep today only
            if not f.startswith(key[0]):
                os.remove(os.path.join(DISK, f))
    except Exception:                                    # noqa: BLE001
        pass


def alerts_panel(rec, exp, ts_ms, single_leg):
    """Volland-method alerts for today, each decided at its own 5-min step (core/volland_alerts.py).
    v0.49.0 (user 9 Dec): default = the guide's rules exactly as written; "ours (tuned)" keeps the earlier version."""
    rules = st.segmented_control("rules", RULES, default=RULES[0], key="vl_rules",
                                 help="guide = only what the Volland user guide says (paradigm from the charm shape, set "
                                      "at 10:30 for the day; BREAK = 10–15 pts in ~5 min; no targets/stops the guide "
                                      "doesn't give). ours = the earlier tuned version (2-step hold, BREAK stability "
                                      "rule, invented FADE/BREAK target/stop).") or RULES[0]
    guide = rules == RULES[0]
    now = D.naive_et(ts_ms) if ts_ms else pd.Timestamp.now(tz="America/New_York").tz_localize(None)
    day = str(pd.Timestamp(now).date())
    upto = pd.Timestamp(now).hour * 60 + pd.Timestamp(now).minute
    if upto < VA.START:
        st.info("Volland alerts start at 10:30 ET (the paradigm usually forms by then).")
        return
    spx = _spx(rec, day)
    if not len(spx):
        st.info("waiting for SPX minute bars")
        return
    key = (day, exp, single_leg)
    have = _cache.get(key)
    last_step = VA.START + ((min(upto, 955) - VA.START) // VA.STEP) * VA.STEP
    # v0.46.0 (memory/CPU): each step uses only data known at that step, so computed steps never change — compute only
    # the new steps (was all steps from 10:30 again every 5 min: 49 s, +166 MB on a full day) and keep them on disk so a
    # restart reads them back. A replay frame (ts_ms) computes its own steps and is not saved.
    if have is None and ts_ms is None:
        have = _disk_load(key)
    if have is None or have[0] < last_step:
        done = have[1] if have is not None else pd.DataFrame()
        if ts_ms is not None and len(done):
            done = done[done["m"] <= last_step]
        p = rec.prints_df(exp)
        p = p[["ts_ms", "sym", "aggr", "size", "px", "spread_leg"]] if len(p) else p
        if ts_ms is not None and len(p):
            p = p[p["ts_ms"] <= ts_ms]
        h = rec.chain_df()
        h = h[h["exp"].astype(str) == exp][["ts_ms", "exp", "sym", "strike", "cp", "iv", "oi", "spot"]]
        frm = int(done["m"].max()) + VA.STEP if len(done) else VA.START
        new = VA.states(p, h, exp, day, spx, last_step, single_leg=single_leg, from_m=frm)
        del p, h
        stt = pd.concat([done, new], ignore_index=True) if len(done) else new
        _cache.clear()
        _cache[key] = have = (last_step, stt)
        if ts_ms is None:
            _disk_save(key, have)
    stt = have[1]
    if ts_ms is not None and len(stt):
        stt = stt[stt["m"] <= last_step]
    o = o_str = None
    try:
        o = D.true_open(rec, pd.Timestamp(now).date())
        o_str = D.open_straddle(rec, [exp], pd.Timestamp(now).date())
    except Exception:                                    # noqa: BLE001
        pass
    al = VA.grade_guide(VA.alerts_guide(stt, spx, o, o_str), spx) if guide else VA.grade(VA.alerts(stt, spx, o, o_str), spx)
    if not len(al):
        st.caption("no Volland-method alert yet today")
    else:
        r = al.iloc[-1]
        txt = (f"**{ICON[int(r.dir)]} · {r.kind}** at {int(r.m) // 60}:{int(r.m) % 60:02d} · SPX {r.px:,.1f}"
               + (f" · target {r.target:,.0f}" if r.target == r.target else "")
               + (f" · stop {r.stop:,.0f}" if r.stop == r.stop else "") + f"  \n{r.why}")
        (st.success if r.dir > 0 else st.error if r.dir < 0 else st.info)(txt)
        show = al.assign(time=al["m"].map(lambda v: f"{int(v) // 60}:{int(v) % 60:02d}"),
                         signal=al["dir"].map(lambda d: ICON[int(d)]))
        cols = ["time", "signal", "kind", "px", "target", "stop", "pts15", "pts30", "pts60", "result"] + \
            (["hit10in5"] if guide else []) + ["why"]
        st.dataframe(show[cols].rename(columns={"hit10in5": "10 pts in 5 min"})
                     .iloc[::-1].round(1).astype(object).where(lambda x: x.notna(), ""),
                     hide_index=True, width="stretch", height=240)
        f = go.Figure(go.Scatter(x=spx.index, y=spx["c"], mode="lines", line=dict(color="#bbb", width=1), name="SPX",
                                 hovertemplate="%{y:,.1f}<extra></extra>"))
        for d, col, sym in ((1, "#2ecc71", "triangle-up"), (-1, "#e74c3c", "triangle-down"), (0, "#9e9e9e", "circle")):
            a = al[al["dir"] == d]
            f.add_trace(go.Scatter(x=a["m"], y=a["px"], mode="markers", marker=dict(color=col, size=11, symbol=sym),
                                   text=a["kind"], name={1: "buy", -1: "sell", 0: "info"}[d], hovertemplate="%{text}<extra></extra>"))
        ticks = list(range(570, 961, 30))
        f.update_layout(template="plotly_dark", paper_bgcolor=BG, plot_bgcolor=BG, height=260, showlegend=False,
                        margin=dict(l=40, r=20, t=10, b=30),
                        xaxis=dict(tickvals=ticks, ticktext=[f"{t // 60}:{t % 60:02d}" for t in ticks]))
        st.plotly_chart(f, width="stretch", key="vl_alerts_px")
    tr = _track(TRACK_GUIDE if guide else TRACK)
    if len(tr):
        st.caption("Track record of each alert type, replayed on the saved days with the rules fixed before scoring "
                   "(SPX points 30 min after the alert in its direction; target/stop = which was touched first within 60 min). "
                   "Updated by the daily research run. Read the record before acting on an alert type.")
        st.dataframe(tr, width="stretch")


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
    st.markdown("##### Alerts · Volland method")
    alerts_panel(rec, exp, ts_ms, tape == "single-leg")
    st.markdown("##### Dealer exposure now")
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
        f.add_vline(x=x, line=dict(color="#f1c40f", dash="dot"), annotation_text=f"LIS {x:,.0f}",
                    annotation_position="bottom right")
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
