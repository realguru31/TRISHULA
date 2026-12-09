"""v0.46.0 EXPERIMENTAL · VS3D ▸ SkewBot (exp.) — SkewBot-method 0DTE vol-surface signals (core/skewbot.py has the rules).

Memory (user 2 Dec): nothing here keeps a copy of the tape. New prints since the last update are turned into trade-implied
vols in chunks and folded into per-minute sums (a few hundred rows); new chain snapshots into one row each. Those sums are
saved to the container disk (/tmp/trishula_data/skewbot) so a restart reads them back instead of recomputing the day.
"""
from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from core import skewbot as SB
from core import vs3d_data as D

BG = "#0e1117"
DISK = "/tmp/trishula_data/skewbot"
CHUNK = 100_000
ICON = {1: "🟢 BUY", -1: "🔴 SELL"}
_mem: dict = {}                    # (day, exp) → {"tx", "last_ts", "q", "q_last"} — shared by every browser session


def _path(day, exp, kind):
    return os.path.join(DISK, f"{day}_{exp}_{kind}.parquet")


def _load(day, exp):
    c = {"tx": pd.DataFrame(columns=["m", "cp", "bk", "wiv", "w", "n"]), "last_ts": 0,
         "q": pd.DataFrame(), "q_last": 0}
    try:
        tx = pd.read_parquet(_path(day, exp, "tx"))
        meta = json.load(open(_path(day, exp, "meta").replace(".parquet", ".json")))
        c["tx"], c["last_ts"], c["q_last"] = tx, int(meta["last_ts"]), int(meta["q_last"])
        if os.path.exists(_path(day, exp, "q")):
            c["q"] = pd.read_parquet(_path(day, exp, "q"))
    except Exception:                                    # noqa: BLE001 — nothing saved yet: start from the tape
        pass
    return c


def _save(day, exp, c):
    try:
        os.makedirs(DISK, exist_ok=True)
        c["tx"].to_parquet(_path(day, exp, "tx"))
        if len(c["q"]):
            c["q"].to_parquet(_path(day, exp, "q"))
        json.dump({"last_ts": int(c["last_ts"]), "q_last": int(c["q_last"])},
                  open(_path(day, exp, "meta").replace(".parquet", ".json"), "w"))
        for f in os.listdir(DISK):                       # keep today only
            if not f.startswith(day):
                os.remove(os.path.join(DISK, f))
    except Exception:                                    # noqa: BLE001
        pass


def _update(rec, day, exp, ts_ms):
    key = (day, exp)
    c = _mem.get(key)
    if c is None:
        _mem.clear()
        c = _mem[key] = _load(day, exp)
    changed = False
    p = rec.prints_df(exp)
    if len(p):
        new = p.index[p["ts_ms"].values > c["last_ts"]]  # replay: states() only reads minutes up to the frame
        if len(new):
            parts = [c["tx"]] if len(c["tx"]) else []
            cols = [x for x in ("ts_ms", "strike", "cp", "px", "size", "spot", "spread_leg", "valid") if x in p]
            for i in range(0, len(new), CHUNK):          # bounded temp memory
                parts.append(SB.txn_minutes(p.loc[new[i:i + CHUNK], cols], day))
            tx = pd.concat([x for x in parts if len(x)], ignore_index=True) if any(len(x) for x in parts) else c["tx"]
            c["tx"] = tx.groupby(["m", "cp", "bk"], as_index=False).sum() if len(tx) else tx
            c["last_ts"] = int(p.loc[new, "ts_ms"].max())
            changed = True
    h = rec.chain_df()
    if len(h):
        k = (h["ts_ms"].values > c["q_last"]) & (h["exp"].astype(str).values == exp)
        if k.any():
            cols = [x for x in ("ts_ms", "exp", "strike", "cp", "iv", "delta", "spot") if x in h]
            nq = SB.quote_rows(h.loc[k, cols], exp, day)
            if len(nq):
                c["q"] = pd.concat([c["q"], nq], ignore_index=True).drop_duplicates("qm", keep="last").sort_values("qm") \
                    if len(c["q"]) else nq
            c["q_last"] = int(h.loc[k, "ts_ms"].max())
            changed = True
    if changed:
        _save(day, exp, c)
    return c


def _spx(rec, day):
    from tabs.volland import _spx as VS
    s = VS(rec, day)
    return s["c"] if len(s) else pd.Series(dtype=float)


RULES = ["as written", "ours (tuned)"]                  # v0.49.0
TRACK_WRITTEN = os.path.join(SB.DATA, "skewbot_written_track.json")


def _track(path: str | None = None) -> pd.DataFrame:
    try:
        r = pd.DataFrame(json.load(open(path or os.path.join(SB.DATA, "skewbot_track.json")))["rows"])
    except Exception:                                    # noqa: BLE001
        return pd.DataFrame()
    g = r.groupby("rule").agg(alerts=("n", "sum"), days=("day", "nunique"), graded=("n30", "sum"), pts=("pts30", "sum"),
                              wins=("win30", "sum"))
    g["avg pts @30 min"] = (g["pts"] / g["graded"].where(g["graded"] > 0)).round(1)
    g["right @30 min"] = (g["wins"] / g["graded"].where(g["graded"] > 0)).map(lambda x: f"{x:.0%}" if x == x else "—")
    return g[["alerts", "days", "avg pts @30 min", "right @30 min"]]


def render(rec, ctl, ts_ms=None):
    st.caption("EXPERIMENTAL · after SkewBot's docs and playbook: TILT (wing steepness) and FLEX (wing curvature) from quotes "
               "and from the vols implied by actual trades, against their own average for the same half-hour on the saved "
               "days; ATM vol dumping / rising. Our chain and tape, not SkewBot's numbers. Alerts are decided at their own "
               "5-minute step with only the data known then (never repaint). Read the track record before acting.")
    exps = [str(e) for e in (getattr(rec, "exps", None) or [])]
    now = D.naive_et(ts_ms) if ts_ms else pd.Timestamp.now(tz="America/New_York").tz_localize(None)
    day = str(pd.Timestamp(now).date())
    exp = day if day in exps else None
    if exp is None:
        st.info("SkewBot signals are for today's 0DTE expiry — none in the chain right now")
        return
    upto = pd.Timestamp(now).hour * 60 + pd.Timestamp(now).minute
    if upto < SB.START:
        st.info("SkewBot signals start at 10:00 ET (the first 30 min set the trade-implied wings)")
        return
    rules = st.segmented_control("rules", RULES, default=RULES[0], key="sb_rules",
                                 help="as written = only the SkewBot playbook / glossary rules: tilt states vs the same "
                                      "half-hour average over 15 / 30 / 45 sessions, entries on quote-flex peaks while "
                                      "transaction flex is elevated, ATM vol dumping / rising as a state. ours = the earlier "
                                      "version with our own thresholds (90th pct spike, ±10–15 % ATM moves).") or RULES[0]
    written = rules == RULES[0]
    c = _update(rec, day, exp, ts_ms)
    spx = _spx(rec, day)
    stt = SB.states(c["tx"], c["q"], upto)
    if not len(stt) or not len(spx):
        st.info("waiting for prints / chain snapshots / SPX minutes")
        return
    if written:
        prof = SB.days(day)
        win = st.segmented_control("average over", [f"{w} sessions" for w in SB.WINDOWS], default="15 sessions",
                                   key="sb_win") or "15 sessions"
        w = int(win.split()[0])
        bs, n = SB.base_window(prof, w)
        ready = n >= w
        if not ready:
            st.warning(f"PROVISIONAL — SkewBot compares against the same half-hour over the last {w} sessions; only {n} "
                       f"recorded so far, so the averages use those {n}. Marks are hollow until {w} exist.")
        al = SB.grade(SB.alerts_written(stt, spx, bs), spx)
    else:
        bs, ready = SB.base(), True
        al = SB.grade(SB.alerts(stt, spx, bs), spx)
    recs = stt.to_dict("records")
    tstate = [SB.tilt_state_written(r, bs) for r in recs] if written else None
    if written and tstate and tstate[-1]:
        ts_ = tstate[-1]
        (st.success if ts_ == "bullish" else st.error if ts_ == "bearish" else st.info)(
            f"**tilt: {ts_}** — {SB.TILT_HOW[ts_]}" + ("" if ready else "  (provisional average)"))
    if len(al):
        r = al.iloc[-1]
        (st.success if r.dir > 0 else st.error)(f"**{ICON[int(r.dir)]} · {r.rule}** at {int(r.m) // 60}:{int(r.m) % 60:02d}"
                                                f" · SPX {r.px:,.1f}" + ("" if ready else " · PROVISIONAL") + f"  \n{r.why}")
    else:
        st.caption("no SkewBot entry yet today")
    # ── chart: SPX + entries · tilt vs average · flex trades vs quotes · ATM IV ─────────────────────────────
    t1 = ("SPX · ▲ long / ▼ short ENTRY = quote-flex peak while transaction flex is elevated" if written else
          "SPX · ▲ buy ▼ sell (flex = trade-flex state · ENTRY = quote-flex spike · vol = ATM vol)")
    t2 = ("tilt vs its same-half-hour average (dotted) · green bullish · red bearish · blue range-bound · amber whippy"
          if written else "tilt vs its average (dotted) · green = both under → longs · red = both over → shorts")
    t3 = ("flex · transactions (solid) vs quotes (dotted) · put magenta, call blue · shaded = transaction flex elevated"
          if written else "flex · trades (solid) vs quotes (dotted) · put magenta, call blue · grey = put spike line")
    t4 = ("ATM IV · green = dumping (reversion bid) · orange = rising (momentum)" if written else "ATM IV (quotes)")
    f = make_subplots(rows=4, cols=1, shared_xaxes=True, vertical_spacing=0.04, row_heights=[.34, .22, .22, .22],
                      subplot_titles=(t1, t2, t3, t4))
    s0 = spx[spx.index >= 570]
    f.add_scatter(x=s0.index, y=s0.values, line=dict(color="#e6edf3", width=1.3), row=1, col=1,
                  hovertemplate="SPX %{y:,.1f}<extra></extra>")
    lab = {"F1": "flex", "F2 ENTRY": "ENTRY", "A1 vol dump": "vol↓", "A2 vol rising": "vol↑", "ENTRY": "ENTRY"}
    for d, col, sym in ((1, "#2ecc71", "triangle-up"), (-1, "#ff5c5c", "triangle-down")):
        a = al[al["dir"] == d] if len(al) else al
        if len(a):
            f.add_scatter(x=a["m"], y=a["px"] - 4 * d, mode="markers+text",
                          marker=dict(symbol=sym + ("" if ready else "-open"), size=12, color=col),
                          text=a["rule"].map(lab), textposition="bottom center" if d > 0 else "top center",
                          textfont=dict(size=9, color=col), customdata=a["why"], row=1, col=1,
                          hovertemplate="%{customdata}<extra></extra>")
    b_ = stt["b"].astype(int).astype(str)
    for col, c_ in (("ct", "#2f8bff"), ("pt", "#e040fb")):
        if col in stt:
            f.add_scatter(x=stt["m"], y=stt[col], line=dict(color=c_, width=1.6), row=2, col=1,
                          hovertemplate=col + " %{y:.3f}<extra></extra>")
            f.add_scatter(x=stt["m"], y=b_.map(bs.get(col, {})), line=dict(color=c_, width=1, dash="dot"), row=2, col=1,
                          hoverinfo="skip")
    shade = {"bullish": "46,204,113", "bearish": "255,92,92", "range-bound": "47,139,255", "whippy": "255,183,77"}
    alpha = ".18" if ready else ".08"
    for k, r in enumerate(recs):
        if written:
            s_ = tstate[k]
            if s_:
                f.add_vrect(x0=r["m"] - 2.5, x1=r["m"] + 2.5, line_width=0, row=2, col=1,
                            fillcolor=f"rgba({shade[s_]},{alpha})")
            fs = SB.flex_state_written(r, bs)
            if fs:
                f.add_vrect(x0=r["m"] - 2.5, x1=r["m"] + 2.5, line_width=0, row=3, col=1,
                            fillcolor=f"rgba({'46,204,113' if fs > 0 else '255,92,92'},{alpha})")
        else:
            s_ = SB.tilt_state(r, bs)
            if s_:
                f.add_vrect(x0=r["m"] - 2.5, x1=r["m"] + 2.5, line_width=0, row=2, col=1,
                            fillcolor="rgba(46,204,113,.16)" if s_ > 0 else "rgba(255,92,92,.16)")
    for col, c_, dash in (("tp_flex", "#e040fb", None), ("tc_flex", "#2f8bff", None),
                          ("qp_flex", "#e040fb", "dot"), ("qc_flex", "#2f8bff", "dot")):
        if col in stt:
            x = stt[["m", col]].dropna()
            f.add_scatter(x=x["m"], y=x[col], line=dict(color=c_, width=1.6 if not dash else 1.2, dash=dash), row=3, col=1,
                          hovertemplate=col + " %{y:.3f}<extra></extra>")
    if not written:
        f.add_scatter(x=stt["m"], y=b_.map(bs.get("qp_flex_p90", {})), line=dict(color="#888", width=1, dash="dash"),
                      row=3, col=1, hoverinfo="skip")
    if "q_atm" in stt:
        x = stt[["m", "q_atm"]].dropna()
        f.add_scatter(x=x["m"], y=100 * x["q_atm"], line=dict(color="#f5c542", width=1.8), row=4, col=1,
                      hovertemplate="ATM IV %{y:.1f}%<extra></extra>")
        if written:
            for m_, v in SB.atm_state_written(stt.dropna(subset=["q_atm"])).items():
                if v:
                    f.add_vrect(x0=m_ - 2.5, x1=m_ + 2.5, line_width=0, row=4, col=1,
                                fillcolor="rgba(46,204,113,.14)" if v > 0 else "rgba(255,152,0,.14)")
    ticks = list(range(570, 961, 30))
    f.update_layout(template="plotly_dark", paper_bgcolor=BG, plot_bgcolor=BG, height=720, showlegend=False,
                    margin=dict(l=40, r=20, t=30, b=20), uirevision="skewbot")
    f.update_annotations(font_size=12, x=0.0, xanchor="left")
    f.update_xaxes(tickvals=ticks, ticktext=[f"{t // 60}:{t % 60:02d}" for t in ticks], range=[565, 965],
                   gridcolor="rgba(255,255,255,0.04)")
    f.update_yaxes(gridcolor="rgba(255,255,255,0.06)")
    f.update_yaxes(ticksuffix="%", row=4, col=1)
    st.plotly_chart(f, width="stretch", key="sb_chart")
    if len(al):
        show = al.assign(time=al["m"].map(lambda v: f"{int(v) // 60}:{int(v) % 60:02d}"),
                         signal=al["dir"].map(lambda d: ICON[int(d)]))
        st.dataframe(show[["time", "signal", "rule", "px", "pts15", "pts30", "pts60", "why"]].iloc[::-1].round(1)
                     .astype(object).where(lambda x: x.notna(), ""), hide_index=True, width="stretch", height=220)
    tr = _track(TRACK_WRITTEN if written else None)
    if len(tr):
        st.caption("Track record, replayed on the saved days with the rules fixed before scoring (SPX points 30 min after "
                   "the alert in its direction; tilt rows = every 5-min checkpoint in that state). Refreshed by the daily "
                   "research run.")
        st.dataframe(tr, width="stretch")
