"""v0.53.0 Flow view — VS3D ▸ OrderFlow ▸ Flow (user APPROVE 19 Dec). Engine and research notes: core/flowview.py.

Tier 1 (default ≥ $15K) green / red · tier 2 (default ≥ $50K) dodger blue / magenta · both thresholds on screen.
Refresh Live (5 s) / 15 / 30 / 60 s. Today follows the page's replay player; a saved day has its own time slider + play.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import flowview as FV

BG, PAN, GRID, FG, GR = "#0e1117", "#111723", "#222b3a", "#e6edf3", "#8b949e"
GN, RD, BL, MG, GOLD, SPXC = "#2ecc71", "#ff5c5c", "#1e90ff", "#ff00ff", "#ffd166", "#58b4ff"
TIER1 = [10_000, 15_000, 25_000, 50_000]
TIER2 = [25_000, 50_000, 100_000, 250_000]


def _k(v):
    return f"${v / 1e6:.1f}M" if v >= 1e6 else f"${v / 1e3:,.0f}K"


def _t(day, m):
    return pd.Timestamp(day) + pd.Timedelta(minutes=570 + float(m))


def _controls():
    c = st.columns([1.1, 1.1, 1.0, 1.0, 1.2, 0.8])
    refresh = c[0].segmented_control("refresh", ["Live", "15 s", "30 s", "60 s"], default="Live", key="fl_ref",
                                     help="Live = every 5 s (time & sales feel)") or "Live"
    win = c[1].segmented_control("window", [30, 60, 90, "day"], default=60, key="fl_win",
                                 format_func=lambda v: v if v == "day" else f"{v} min") or 60
    t1 = c[2].selectbox("tier 1 ● ●", TIER1, index=1, key="fl_t1", format_func=_k,
                        help="green = bullish (calls bought / puts sold), red = bearish — also the cumulative line")
    t2 = c[3].selectbox("tier 2 ● ●", TIER2, index=1, key="fl_t2", format_func=_k,
                        help="dodger blue = bullish, magenta = bearish — also what the flip reads")
    bk = c[4].selectbox("band", FV.BANDS, index=0, key="fl_band",
                        help="band round the cumulative line. Default 30-min z ± 1.4 (the research setting)")
    bw = c[5].selectbox("± width", [1.0, 1.4, 2.0], index=1, key="fl_bw", disabled=bk.startswith("past"))
    return dict(refresh=refresh, win=win, t1=float(max(t1, FV.FLOOR)), t2=float(max(t2, t1)), band=bk, width=float(bw))


def render(rec, ts_ms=None):
    real = getattr(rec, "_rec", rec)
    st.caption("Flow — single-leg 0DTE SPX prints over a size threshold, as they print (bid/ask only, mid prints dropped). "
               "Bullish = calls bought or puts sold · bearish = calls sold or puts bought. Flip = a tier-2 bearish burst "
               "making the lows, then tier-2 bullish takes over near the hour's low (mirror at highs); it counts only "
               "when the cumulative line is beyond the band against it — hollow ▲▼ at the flip, solid when the line is "
               "back inside the band. Research 1–17 Dec (in-sample, locked, scored forward).")
    cfg = _controls()
    from core.timeutil import now_et
    tday = now_et().date().isoformat()
    days = [d for d in FV.saved_days() if d != tday][::-1]
    c1, c2 = st.columns([1.3, 5])
    day = c1.selectbox("day", ["today"] + days, index=0, key="fl_day", label_visibility="collapsed")
    if day == "today":
        exps = real.status().get("expiries") or []
        if not exps:
            st.info("waiting for the chain")
            return
        live_now = FV.now_minute(tday)
        now = live_now if ts_ms is None else int(min(FV.N - 1, max(0, (ts_ms - FV._open_ms(tday)) // 60000)))
        c2.caption(("⏸ replay (page player) · " if ts_ms is not None else "") + f"{FV.hhmm(now)} ET · {exps[0]}")
        every = None if ts_ms is not None else {"Live": 5, "15 s": 15, "30 s": 30, "60 s": 60}[cfg["refresh"]]

        @st.fragment(run_every=every)
        def _live():
            p = FV.today(real, str(exps[0]), tday)
            if ts_ms is not None and len(p):
                p = p[p["sec"] <= (ts_ms - FV._open_ms(tday)) / 1000]
            px = FV.spx_today(real, tday)
            n_ = now if ts_ms is not None else FV.now_minute(tday)
            if not len(p) or not np.isfinite(px[: n_ + 1]).any():
                st.info("waiting for RTH prints (09:30 ET)")
                return
            _draw(tday, p, px, n_, cfg, live=ts_ms is None)
        _live()
        return
    got = FV.load_day(day)
    if got is None:
        st.info(f"{day}: no saved flow")
        return
    p, px = got
    ss = st.session_state
    if ss.get("_fl_day_was") != day:
        ss["_fl_day_was"] = day
        ss["fl_pos"] = 100                                # 11:10 — opens on the morning, not the close
        ss["fl_play"] = False
    b = c2.columns([0.5, 0.5, 0.5, 0.5, 0.7, 6])

    def _step(d):
        ss["fl_pos"] = int(min(FV.N - 1, max(0, ss.get("fl_pos", 0) + d)))

    def _slid():
        ss["fl_pos"] = int(ss.get("fl_m_w", ss.get("fl_pos", 0)))
    b[0].button("◀◀", key="fl_b5", on_click=_step, args=(-5,), help="−5 min")
    b[1].button("◀", key="fl_b1", on_click=_step, args=(-1,), help="−1 min")
    b[2].button("▶", key="fl_f1", on_click=_step, args=(1,), help="+1 min")
    b[3].button("▶▶", key="fl_f5", on_click=_step, args=(5,), help="+5 min")
    b[4].toggle("play", key="fl_play", help="one minute per second (the slider catches up when you pause)")
    ss["fl_m_w"] = int(ss.get("fl_pos", 0))
    b[5].select_slider("time", options=list(range(FV.N)), key="fl_m_w", format_func=FV.hhmm,
                       label_visibility="collapsed", on_change=_slid)

    @st.fragment(run_every=1 if ss.get("fl_play") else None)
    def _replay():
        if ss.get("fl_play"):
            if ss.get("_fl_tick"):
                ss["fl_pos"] = int(min(FV.N - 1, ss.get("fl_pos", 0) + 1))
            ss["_fl_tick"] = True
        else:
            ss["_fl_tick"] = False
        m = int(ss.get("fl_pos", 0))
        st.caption(f"{day} · {FV.hhmm(m)} ET" + (" · ▶ playing" if ss.get("fl_play") else ""))
        _draw(day, p[p["sec"] < (m + 1) * 60], px, m, cfg, live=False)
    _replay()


def _others(day, thr, now):
    out = []
    for d in FV.saved_days():
        if d >= day:
            continue
        g = FV.load_day(d)
        if g is not None:
            out.append(FV.cum_line(g[0], thr, FV.N - 1))
    return out[-20:]


def _draw(day, p, px, now, cfg, live):
    cum = FV.cum_line(p, cfg["t1"], now)
    others = _others(day, cfg["t1"], now) if cfg["band"].startswith("past") else None
    lo, hi = FV.band(cum, cfg["band"], cfg["width"], others)
    fl = FV.flips(p, px, now, cfg["t2"], cum, lo, hi)
    pxs = pd.Series(px[: now + 1]).ffill().values
    spot = float(pxs[now]) if np.isfinite(pxs[now]) else float(np.nanmax(pxs))
    # status line
    last = [f for f in fl if f["counts"]]
    msg = "no counted flip yet today"
    if last:
        f = last[-1]
        arrow = "▲ LONG" if f["side"] > 0 else "▼ SHORT"
        msg = f"{arrow} flip {FV.hhmm(f['m'])} at {f['spx']:,.2f}" + (
            f" · back inside the band {FV.hhmm(f['back'])} ({f['side'] * (f['spx_back'] - f['spx']):+.1f} pts by then)"
            if f["back"] is not None else " · waiting for the line to come back inside the band")
        msg += f" · now {f['side'] * (spot - f['spx']):+.1f} pts"
    net = cum[now] if len(cum) else 0.0
    st.markdown(f"<div style='font-size:1.02rem'><b>SPX {spot:,.2f}</b> · cumulative ≥ {_k(cfg['t1'])} "
                f"<b style='color:{GN if net >= 0 else RD}'>{net:+.1f}M</b> · <span style='color:{GOLD}'>{msg}</span></div>",
                unsafe_allow_html=True)
    a, b = st.columns([2.2, 1])
    with a:
        st.plotly_chart(_main(day, p, pxs, now, spot, cfg, fl), width="stretch", key="fl_main")
    with b:
        st.plotly_chart(_bursts(day, p, now, cfg), width="stretch", key="fl_burst")
        st.markdown(_tape(p, cfg), unsafe_allow_html=True)
    st.plotly_chart(_cum(day, cum, lo, hi, pxs, now, cfg, fl), width="stretch", key="fl_cum")


def _layout(fig, h, title):
    fig.update_layout(height=h, paper_bgcolor=BG, plot_bgcolor=PAN, margin=dict(l=50, r=55, t=34, b=30),
                      title=dict(text=title, font=dict(size=13, color=FG), x=0.01), showlegend=False,
                      font=dict(color=GR), hovermode="closest")
    fig.update_xaxes(gridcolor=GRID, zeroline=False, tickformat="%H:%M")
    fig.update_yaxes(gridcolor=GRID, zeroline=False)
    return fig


def _main(day, p, pxs, now, spot, cfg, fl):
    w0 = 0 if cfg["win"] == "day" else max(0, now - int(cfg["win"]))
    q = p[(p["sec"] >= w0 * 60) & (p["prem"] >= cfg["t1"]) & (p["strike"] >= spot * 0.99) & (p["strike"] <= spot * 1.01)]
    fig = go.Figure()
    for lo_, hi_, cb, cs, op in ((cfg["t1"], cfg["t2"], GN, RD, 0.45), (cfg["t2"], 9e12, BL, MG, 0.9)):
        z = q[(q["prem"] >= lo_) & (q["prem"] < hi_)]
        for d, col, lab in ((1, cb, "bullish"), (-1, cs, "bearish")):
            r = z[z["dir"] == d]
            if not len(r):
                continue
            fig.add_scatter(x=_t(day, 0) + pd.to_timedelta(r["sec"].values, unit="s"), y=r["strike"], mode="markers",
                            marker=dict(color=col, opacity=op, line=dict(width=0),
                                        size=np.sqrt(np.clip(14 * r["prem"].values / cfg["t1"], 14, 700)) * 1.05),
                            customdata=np.c_[r["prem"].values / 1e3, np.where(r["cp"].values > 0, "C", "P")],
                            hovertemplate="%{x|%H:%M:%S} · %{y:.0f}%{customdata[1]} · $%{customdata[0]:,.0f}K · " + lab +
                                          "<extra></extra>")
    xs = [_t(day, m) for m in range(w0, now + 1)]
    fig.add_scatter(x=xs, y=pxs[w0: now + 1], mode="lines", line=dict(color="#ffffff", width=2), hoverinfo="skip")
    for f in fl:
        if w0 <= f["m"] <= now and f["counts"]:
            sym = "triangle-up-open" if f["side"] > 0 else "triangle-down-open"
            fig.add_scatter(x=[_t(day, f["m"])], y=[f["spx"] - f["side"] * spot * 0.0012], mode="markers+text",
                            marker=dict(symbol=sym, size=16, color=GOLD, line=dict(width=2, color=GOLD)),
                            text=[f"flip {FV.hhmm(f['m'])}"], textposition="bottom center" if f["side"] > 0 else "top center",
                            textfont=dict(color=GOLD, size=11), hoverinfo="skip")
            if f["back"] is not None and f["back"] <= now:
                fig.add_scatter(x=[_t(day, f["back"])], y=[pxs[f["back"]] - f["side"] * spot * 0.0012], mode="markers+text",
                                marker=dict(symbol="triangle-up" if f["side"] > 0 else "triangle-down", size=16, color=GOLD),
                                text=[f"back in band {FV.hhmm(f['back'])}"],
                                textposition="bottom center" if f["side"] > 0 else "top center",
                                textfont=dict(color=GOLD, size=11), hoverinfo="skip")
    fig.add_annotation(x=_t(day, now), y=spot, text=f"SPX {spot:,.2f}", showarrow=False, xanchor="left", xshift=6,
                       font=dict(color=BG, size=12), bgcolor=SPXC)
    fig.update_xaxes(range=[_t(day, w0), _t(day, now + 4)])
    fig.update_yaxes(range=[spot * 0.99, spot * 1.01])
    return _layout(fig, 560, f"prints ≥ {_k(cfg['t1'])} · ±1 % of spot · "
                             f"<span style='color:{GN}'>●</span><span style='color:{RD}'>●</span> {_k(cfg['t1'])}+ · "
                             f"<span style='color:{BL}'>●</span><span style='color:{MG}'>●</span> {_k(cfg['t2'])}+ · "
                             "dot area ∝ premium")


def _bursts(day, p, now, cfg):
    w0 = 0 if cfg["win"] == "day" else max(0, now - int(cfg["win"]))
    bu, be = FV.minute_sums(p, cfg["t2"], now)
    bu5 = pd.Series(bu).rolling(5, min_periods=1).sum().values[w0:]
    be5 = pd.Series(be).rolling(5, min_periods=1).sum().values[w0:]
    xs = [_t(day, m) for m in range(w0, now + 1)]
    fig = go.Figure()
    fig.add_scatter(x=xs, y=be5, mode="lines", line=dict(color=MG, width=2), name="bearish",
                    hovertemplate="%{x|%H:%M} bearish $%{y:.2f}M<extra></extra>")
    fig.add_scatter(x=xs, y=bu5, mode="lines", line=dict(color=BL, width=2), name="bullish", fill="tonexty",
                    fillcolor="rgba(30,144,255,0.15)", hovertemplate="%{x|%H:%M} bullish $%{y:.2f}M<extra></extra>")
    return _layout(fig, 260, f"≥ {_k(cfg['t2'])} · bullish vs bearish, 5 min ($M)")


def _tape(p, cfg):
    q = p[p["prem"] >= cfg["t1"]].sort_values("sec").tail(12).iloc[::-1]
    rows = []
    for r in q.itertuples(index=False):
        big = r.prem >= cfg["t2"]
        col = (BL if r.dir > 0 else MG) if big else (GN if r.dir > 0 else RD)
        s = int(r.sec)
        t = f"{(570 * 60 + s) // 3600}:{((570 * 60 + s) // 60) % 60:02d}:{s % 60:02d}"
        rows.append(f"<tr><td style='color:{GR}'>{t}</td><td>{r.strike:,.0f}{'C' if r.cp > 0 else 'P'}</td>"
                    f"<td style='color:{col};text-align:right;font-weight:{700 if big else 400}'>{_k(r.prem)}</td>"
                    f"<td style='color:{col};text-align:right;font-weight:700'>{'BULLISH' if r.dir > 0 else 'BEARISH'}</td></tr>")
    return (f"<div style='font-size:.9rem;font-weight:700;margin:4px 0'>Time &amp; sales ≥ {_k(cfg['t1'])}</div>"
            "<table style='width:100%;font-family:monospace;font-size:.86rem;border-collapse:collapse'>" + "".join(rows) +
            "</table>")


def _cum(day, cum, lo, hi, pxs, now, cfg, fl):
    xs = [_t(day, m) for m in range(0, now + 1)]
    fig = go.Figure()
    fig.add_scatter(x=xs, y=hi, mode="lines", line=dict(color=GOLD, width=0.8), opacity=0.6, hoverinfo="skip")
    fig.add_scatter(x=xs, y=lo, mode="lines", line=dict(color=GOLD, width=0.8), opacity=0.6, fill="tonexty",
                    fillcolor="rgba(255,209,102,0.10)", hoverinfo="skip")
    fig.add_scatter(x=xs, y=pxs[: now + 1], mode="lines", line=dict(color=SPXC, width=1), opacity=0.5, yaxis="y2",
                    hovertemplate="%{x|%H:%M} SPX %{y:,.2f}<extra></extra>")
    fig.add_scatter(x=xs, y=cum, mode="lines", line=dict(color=FG, width=1.8),
                    hovertemplate="%{x|%H:%M} cumulative %{y:+.2f}M<extra></extra>")
    below, above = cum < lo, cum > hi
    fig.add_scatter(x=np.array(xs)[below], y=cum[below], mode="markers", marker=dict(color=MG, size=4), hoverinfo="skip")
    fig.add_scatter(x=np.array(xs)[above], y=cum[above], mode="markers", marker=dict(color=BL, size=4), hoverinfo="skip")
    top = float(np.nanmax(np.r_[cum, hi[np.isfinite(hi)]])) if len(cum) else 1.0
    for f in fl:
        col = GOLD if f["counts"] else GR
        fig.add_vline(x=_t(day, f["m"]), line=dict(color=col, width=1.2, dash="dot" if f["counts"] else "dash"))
        fig.add_annotation(x=_t(day, f["m"]), y=top, yanchor="bottom", showarrow=False, font=dict(color=col, size=11),
                           text=("△ " if f["side"] > 0 else "▽ ") + FV.hhmm(f["m"]) + ("" if f["counts"] else " (inside band — ignored)"))
        if f["counts"] and f["back"] is not None:
            fig.add_vline(x=_t(day, f["back"]), line=dict(color=GOLD, width=1.6))
            fig.add_annotation(x=_t(day, f["back"]), y=top, yanchor="top", showarrow=False, font=dict(color=GOLD, size=11),
                               text=("▲ " if f["side"] > 0 else "▼ ") + FV.hhmm(f["back"]))
    fig.update_layout(yaxis2=dict(overlaying="y", side="right", showgrid=False, tickformat=",.0f", tickfont=dict(color=SPXC)))
    fig.update_xaxes(range=[_t(day, 0), _t(day, FV.N)])
    bl = cfg["band"] + ("" if cfg["band"].startswith("past") else f" ± {cfg['width']}")
    return _layout(fig, 330, f"cumulative net ≥ {_k(cfg['t1'])} since 09:30 ($M, white) · band {bl} (gold) · "
                             f"beyond: <span style='color:{BL}'>above</span> / <span style='color:{MG}'>below</span> · "
                             "SPX faint (right) · dotted = flip, solid = back inside the band")
