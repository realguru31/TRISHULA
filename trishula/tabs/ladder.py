"""v0.55.0 Ladder — VS3D ▸ OrderFlow ▸ Ladder (user APPROVE 21 Dec). Engine + definitions: core/ladder.py.

Live 0DTE net-gamma map rebuilt every 5 min, with named levels that move through the day (King / Ceiling / Floor / Flip),
their paths as step lines, the 09:35-ish first levels faint, touch odds by 16:00, gamma by strike with change arrows,
and a plain-language read. Today follows the page's replay player; saved days have their own slider and play.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import ladder as LD

BG, PAN, GRID, FG, GR = "#0e1117", "#111723", "#222b3a", "#e6edf3", "#8b949e"
GOLD, PINK, MINT, CYAN, SPXC = "#ffd166", "#ff9aa2", "#9ae6b4", "#7fdbff", "#ffffff"
CSCALE = [[0.0, "#ff3b3b"], [0.25, "#5a1414"], [0.5, "#111723"], [0.75, "#0f4d2a"], [1.0, "#2ecc71"]]
STY = {"king": (GOLD, "solid", 3, "★ King"), "ceil": (PINK, "solid", 2, "Ceiling"),
       "floor": (MINT, "solid", 2, "Floor"), "flip": (CYAN, "dashdot", 2, "Flip")}


def _B(v):
    return f"{v / 1e9:+.2f}B" if abs(v) >= 1e9 else f"{v / 1e6:+.0f}M"


def _t(day, m):
    return pd.Timestamp(day) + pd.Timedelta(minutes=570 + float(m))


def render(rec, ts_ms=None):
    real = getattr(rec, "_rec", rec)
    st.caption("Ladder — 0DTE net gamma by price × time, rebuilt every 5 min from the chain (OI + 0.1 × today's volume). "
               "Green = dealers long γ (calmer), red = short γ (faster). ★ King = biggest |γ| strike within ±1.5 %; Ceiling / "
               "Floor = biggest above / below spot; Flip = where net γ crosses 0. Levels move only when a new strike beats "
               "the old by 10 % on two frames. % = touch odds by 16:00 from ATM vol (a reference, not tested).")
    c = st.columns([1.2, 1.0, 1.3, 4])
    sign = c[0].selectbox("sign", LD.SIGNS, index=0, key="ld_sign",
                          help="naive = calls +, puts − (matched Nightglass on 15 Dec) · single-leg / all prints = dealer "
                               "sign from the tape (−customer net ÷ total), legs with no prints naive × 0.2")
    refresh = c[1].segmented_control("refresh", ["30 s", "60 s", "off"], default="30 s", key="ld_ref") or "30 s"
    from core.timeutil import now_et
    tday = now_et().date().isoformat()
    days = [d for d in LD.saved_days() if d != tday][::-1]
    day = c[2].selectbox("day", ["today"] + days, index=0, key="ld_day")
    if day == "today":
        exps = real.status().get("expiries") or []
        if not exps:
            st.info("waiting for the chain")
            return
        every = None if (ts_ms is not None or refresh == "off") else int(refresh.split()[0])

        @st.fragment(run_every=every)
        def _live():
            fr, D = LD.today(real, str(exps[0]), tday, sign, ts_ms)
            if not fr:
                st.info("waiting for RTH snapshots (09:30 ET)")
                return
            c[3].caption(("⏸ replay (page player) · " if ts_ms is not None else "") + f"{LD.hhmm(fr[-1]['m'])} ET · {exps[0]}")
            _draw(tday, fr, D, sign)
        _live()
        return
    fr_all = LD.load_day(day, sign)
    if not fr_all:
        st.info(f"{day}: no saved ladder for '{sign}'")
        return
    ss = st.session_state
    if ss.get("_ld_day_was") != day:
        ss["_ld_day_was"] = day
        ss["ld_pos"] = 120
        ss["ld_play"] = False
    b = st.columns([0.5, 0.5, 0.5, 0.5, 0.7, 6])

    def _step(d):
        ss["ld_pos"] = int(min(LD.N - 1, max(0, ss.get("ld_pos", 0) + d)))

    def _slid():
        ss["ld_pos"] = int(ss.get("ld_m_w", ss.get("ld_pos", 0)))
    b[0].button("◀◀", key="ld_b15", on_click=_step, args=(-15,), help="−15 min")
    b[1].button("◀", key="ld_b5", on_click=_step, args=(-5,), help="−5 min")
    b[2].button("▶", key="ld_f5", on_click=_step, args=(5,), help="+5 min")
    b[3].button("▶▶", key="ld_f15", on_click=_step, args=(15,), help="+15 min")
    b[4].toggle("play", key="ld_play", help="5 minutes per second")
    ss["ld_m_w"] = int(ss.get("ld_pos", 0))
    b[5].select_slider("time", options=list(range(0, LD.N, 1)), key="ld_m_w", format_func=LD.hhmm,
                       label_visibility="collapsed", on_change=_slid)

    @st.fragment(run_every=1 if ss.get("ld_play") else None)
    def _replay():
        if ss.get("ld_play"):
            if ss.get("_ld_tick"):
                ss["ld_pos"] = int(min(LD.N - 1, ss.get("ld_pos", 0) + 5))
            ss["_ld_tick"] = True
        else:
            ss["_ld_tick"] = False
        m = int(ss.get("ld_pos", 0))
        fr = [f for f in fr_all if f["m"] <= m + 0.01]
        if not fr:
            st.info("before the first frame")
            return
        st.caption(f"{day} · {LD.hhmm(m)} ET" + (" · ▶ playing" if ss.get("ld_play") else ""))
        _draw(day, fr, LD.build(fr), sign)
    _replay()


def _draw(day, fr, D, sign):
    cur = D.iloc[-1]
    S, now = float(cur.S), float(cur.m)
    by = fr[-1]["by"]
    flip = cur.flip if (cur.flip is not None and pd.notna(cur.flip)) else None
    fl = (f"{abs(S - flip):.0f} {'above' if S > flip else 'below'} the flip ({flip:,.0f})" if flip is not None
          else "no flip within ±120 pts")
    nd = ", then ".join(f"{k:,.0f}" for k in LD.next_levels(by, S, cur.floor, -1)) or "—"
    nu = ", then ".join(f"{k:,.0f}" for k in LD.next_levels(by, S, cur.ceil, 1)) or "—"
    calm = cur.gamma_at > 0
    lines = [f"<b style='color:{'#2ecc71' if calm else '#ff5c5c'}'>{'Calmer' if calm else 'Fast'} market</b>: {fl}"]
    if cur.king is not None and pd.notna(cur.king):
        lines.append(f"<b style='color:{GOLD}'>★ King {cur.king:,.0f}</b> {_B(cur.king_v)} · touch by 16:00 "
                     f"<b>{cur.king_p:.0%}</b>")
    if cur.floor is not None and pd.notna(cur.floor):
        lines.append(f"If <b style='color:{MINT}'>Floor {cur.floor:,.0f}</b> breaks → next {nd}")
    if cur.ceil is not None and pd.notna(cur.ceil):
        lines.append(f"Above <b style='color:{PINK}'>Ceiling {cur.ceil:,.0f}</b> → next {nu}")
    st.markdown("<div style='font-size:1.02rem;line-height:1.55'>" + "<br>".join(lines) + "</div>", unsafe_allow_html=True)
    a, b = st.columns([4.2, 1])
    with a:
        st.plotly_chart(_main(day, fr, D), width="stretch", key="ld_main")
    with b:
        st.plotly_chart(_bars(fr, D), width="stretch", key="ld_bars")
    st.caption(f"sign: {sign} · {len(fr)} frames · first levels (faint dotted) = {LD.hhmm(D.m.iloc[0])} · "
               "colours never repaint (each column scaled at its own time)")


def _main(day, fr, D):
    cur = D.iloc[-1]
    S, now = float(cur.S), float(cur.m)
    lo = float(np.floor(min(D.S.min() - 15, S - 50)))
    hi = float(np.ceil(max(D.S.max() + 15, S + 50)))
    grid = np.arange(lo, hi + 1, 1.0)
    Z = []
    for f, sc in zip(fr, D.scale):
        v = np.interp(grid, f["grid"], f["prof"], left=np.nan, right=np.nan)
        Z.append(np.sign(v) * np.abs(v / (sc or 1)) ** 0.5)
    Z = np.clip(np.array(Z).T, -1, 1)
    xs = [_t(day, f["m"]) for f in fr]
    fig = go.Figure()
    fig.add_heatmap(x=xs, y=grid, z=Z, colorscale=CSCALE, zmin=-1, zmax=1, showscale=False, hoverinfo="skip")
    # projection: the latest column carried to 16:00, dimmed
    xp = [_t(day, now + 5), _t(day, LD.N)]
    fig.add_heatmap(x=xp, y=grid, z=np.c_[Z[:, -1], Z[:, -1]], colorscale=CSCALE, zmin=-1, zmax=1, showscale=False,
                    opacity=0.45, hoverinfo="skip")
    fig.add_vline(x=_t(day, now), line=dict(color=CYAN, width=1, dash="dash"))
    fig.add_scatter(x=xs, y=D.S, mode="lines", line=dict(color=SPXC, width=2.4),
                    hovertemplate="%{x|%H:%M} SPX %{y:,.2f}<extra></extra>")
    am = D.iloc[0]
    amg = {}
    for k in ("king", "ceil", "floor"):
        v = am[k]
        if v is not None and pd.notna(v) and lo < v < hi:
            amg.setdefault(float(v), []).append(STY[k][3].replace("★ ", ""))
    for v, labs in amg.items():
        fig.add_hline(y=v, line=dict(color=GR, width=1, dash="dot"))
        fig.add_annotation(x=_t(day, 2), y=v, text="first " + " · ".join(labs) + f" {v:,.0f}", showarrow=False,
                           font=dict(color=GR, size=10), xanchor="left", yanchor="bottom")
    for k, (col, dash, w, lab) in STY.items():
        y = D[k].astype(float)
        fig.add_scatter(x=xs, y=y, mode="lines", line=dict(color=col, width=w, dash=dash, shape="hv"),
                        hovertemplate=f"%{{x|%H:%M}} {lab} %{{y:,.0f}}<extra></extra>")
    grp = {}
    for k in STY:
        v = cur[k]
        if v is not None and pd.notna(v) and lo < v < hi:
            grp.setdefault(float(v), []).append(k)
    for v, ks in grp.items():
        col, dash, w, _ = STY[ks[0]]
        fig.add_scatter(x=[_t(day, now), _t(day, LD.N)], y=[v, v], mode="lines",
                        line=dict(color=col, width=w, dash=dash), opacity=0.8, hoverinfo="skip")
        o = next((cur[f"{k}_p"] for k in ks if k != "flip" and cur.get(f"{k}_p") is not None and pd.notna(cur.get(f"{k}_p"))), None)
        fig.add_annotation(x=_t(day, LD.N), y=v, xanchor="left", showarrow=False, font=dict(color=col, size=12),
                           text="<b>" + " · ".join(STY[k][3] for k in ks) + f" {v:,.0f}</b>" + (f"  {o:.0%}" if o is not None else ""))
    fig.update_layout(height=620, paper_bgcolor=BG, plot_bgcolor=PAN, margin=dict(l=55, r=170, t=20, b=30),
                      showlegend=False, font=dict(color=GR))
    fig.update_xaxes(range=[_t(day, 0), _t(day, LD.N)], tickformat="%H:%M", gridcolor=GRID)
    fig.update_yaxes(range=[lo, hi], gridcolor=GRID, tickformat=",.0f")
    return fig


def _bars(fr, D):
    cur = D.iloc[-1]
    S, now = float(cur.S), float(cur.m)
    by = fr[-1]["by"]
    lo = float(np.floor(min(D.S.min() - 15, S - 50)))
    hi = float(np.ceil(max(D.S.max() + 15, S + 50)))
    b = by[(by.index > lo) & (by.index < hi)]
    prev = [f for f in fr if f["m"] <= now - 15]
    prev = prev[-1]["by"] if prev else b
    mx = b.abs().max() if len(b) else 1
    txt = []
    for k, v in b.items():
        t = ""
        if abs(v) > 0.25 * mx:
            ch = v - prev.get(k, 0.0)
            arrow = ("« " if ch * np.sign(v) > 0 else "» ") if abs(ch) > 0.2 * abs(v) else ""
            t = arrow + _B(v)
        txt.append(t)
    fig = go.Figure(go.Bar(x=b.values / 1e9, y=b.index, orientation="h", text=txt, textposition="outside",
                           textfont=dict(color=FG, size=10), cliponaxis=False,
                           marker_color=np.where(b.values >= 0, "#2ecc71", "#ff5c5c"),
                           hovertemplate="%{y:,.0f}: %{x:+.2f}B<extra></extra>"))
    fig.add_hline(y=S, line=dict(color=SPXC, width=1, dash="dash"))
    fig.update_layout(height=620, paper_bgcolor=BG, plot_bgcolor=PAN, margin=dict(l=45, r=10, t=40, b=30),
                      showlegend=False, font=dict(color=GR), bargap=0.15,
                      title=dict(text="net γ by strike ($B / 1 %)<br><sup>« » = changed in 15 min</sup>", font=dict(size=12, color=FG), x=0.02))
    fig.update_yaxes(range=[lo, hi], gridcolor=GRID, tickformat=",.0f")
    lim = float(b.abs().max() / 1e9) if len(b) else 1.0
    fig.update_xaxes(gridcolor=GRID, zeroline=True, zerolinecolor=GR,
                     range=[-1.45 * lim if (b < 0).any() else -0.05 * lim, 1.45 * lim if (b > 0).any() else 0.05 * lim])
    return fig
