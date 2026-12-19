"""v0.29.0 — SPX BB tab: 0.05-bid liquidity edges (0DTE / 1DTE toggle), your sold strikes vs the edges, Telegram."""
from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import bb as BB
from core import expiry as EX
from core import bbdecay as BD
from core.timeutil import now_et

BLUE, MAG = "#2f8bff", "#e040fb"
GRN_BG, RED_BG = "#123d24", "#4a1420"


def _fig(title, h=360):
    f = go.Figure()
    f.update_layout(template="plotly_dark", paper_bgcolor="#0e1117", plot_bgcolor="#0e1117", height=h,
                    margin=dict(l=8, r=8, t=36, b=8), title=dict(text=title, x=0.01, font=dict(size=13)),
                    showlegend=False, hovermode="x unified",
                    uirevision=f"bb-{title[:24]}")       # v0.40.0: your zoom / pan survives the refreshes
    f.update_yaxes(side="right", gridcolor="rgba(255,255,255,0.06)")
    f.update_xaxes(gridcolor="rgba(255,255,255,0.04)")
    return f



def _zline(x: pd.Series) -> pd.Series:
    """change since the first value ÷ (std of 1-min changes so far × √minutes so far)."""
    ch = x - float(x.iloc[0])
    sd1 = x.diff().expanding(min_periods=10).std()
    return ch / (sd1 * np.sqrt(np.arange(len(x)))).replace(0, np.nan)


def _vix_fig(rec, t0, x_end, h=230):
    """v0.51.2 (user 2 Dec): VIX1D / VIX9D / VIX, VVIX and skew (VIX − VOLI: what the wings cost over ATM vol) as the
    change since the window start in "standard moves": z = change ÷ (std of its 1-min changes so far × √minutes so far)
    — |z| > 2 = a real move, not noise. Header: value, % since the open and % vs yesterday's close (tastytrade Summary),
    each coloured by its own sign; same colour on a line = consistent, mixed = turning."""
    f = _fig("VIX family", h=h)
    up, dn = "#2ecc71", "#ff4d4d"                                   # v0.51.2: + green, − red (the number's own sign)
    prev = getattr(rec, "vix_prev", {}) or {}
    ser = {}
    for name in ("VIX1D", "VIX9D", "VIX", "VVIX", "VOLI"):
        df = rec.vix_df(name) if hasattr(rec, "vix_df") else None
        if df is not None and len(df):
            d = df[(df["t"] >= t0) & (df["t"] <= x_end)]
            if len(d) >= 2:
                ser[name] = pd.Series(d["close"].astype(float).values, index=pd.to_datetime(d["t"].values))
    if "VIX" in ser and "VOLI" in ser:                              # skew premium, on a common minute grid
        j = pd.concat([ser["VIX"], ser["VOLI"]], axis=1, keys=["a", "b"]).sort_index().ffill().dropna()
        if len(j) >= 2:
            ser["skew"] = j["a"] - j["b"]
            if prev.get("VIX") and prev.get("VOLI"):
                prev = dict(prev, skew=prev["VIX"] - prev["VOLI"])
    sty = {"VIX1D": ("#26c6da", None, 2), "VIX9D": ("#ffee58", None, 2), "VIX": ("#ffa726", None, 2),
           "VVIX": ("#cfd8dc", "dot", 1.6), "skew": ("#ce93d8", "dash", 1.6)}
    lab = {"skew": "skew (VIX−VOLI)"}
    sub = []
    for name, (col, dash, wd) in sty.items():
        x = ser.get(name)
        if x is None or len(x) < 2:
            continue
        z = _zline(x)
        ch = float(x.iloc[-1] - x.iloc[0])
        f.add_scatter(x=x.index, y=z, mode="lines", line=dict(color=col, width=wd, dash=dash), name=lab.get(name, name),
                      customdata=np.c_[x.values, (x - x.iloc[0]).values],
                      hovertemplate=lab.get(name, name) + " %{customdata[0]:.2f} (%{customdata[1]:+.2f} since open)"
                      " · z %{y:+.1f}<extra></extra>")
        last = float(x.iloc[-1])
        if name == "skew":                                           # a spread: points, not %
            t_ = (f"<span style='color:{col}'><b>skew {last:.2f} pts</b></span>   "
                  f"<span style='color:{up if ch > 0 else dn}'><b>{ch:+.2f}</b></span> since open")
            pc = prev.get("skew")
            if pc is not None:
                t_ += f"   <span style='color:{up if last > pc else dn}'><b>{last - pc:+.2f}</b></span> vs yday"
        else:
            o = ch / float(x.iloc[0])
            t_ = (f"<span style='color:{col}'><b>{name} {last:.2f}</b></span>   "
                  f"<span style='color:{up if o > 0 else dn}'><b>{o:+.1%}</b></span> since open")
            pc = prev.get(name)
            if pc and pc > 0:
                y_ = last / pc - 1
                t_ += f"   <span style='color:{up if y_ > 0 else dn}'><b>{y_:+.1%}</b></span> vs yday"
        sub.append(t_)
    if not sub:
        return None
    f.update_layout(title=dict(text="<b>VIX family</b> · z since open (±2 = real move)<br>" + "<br>".join(sub),
                               font=dict(size=13), y=0.97, yanchor="top"),
                    showlegend=True, legend=dict(orientation="h", y=-0.1, x=0, font=dict(size=11)),
                    margin=dict(l=8, r=8, t=30 + 19 * (len(sub) + 1), b=48), font=dict(size=12))
    f.add_hline(y=0, line=dict(color="#555", width=1))
    for y in (-2, 2):
        f.add_hline(y=y, line=dict(color="#666", width=1, dash="dot"))
    return f


def _disconnect_fig(t, wv, sd, win=30):
    """v0.48.3: width ÷ straddle (how many straddles out the 0.05 bids sit) and its z-score vs its own rolling 30 min.
    z ≫ 0 = wings rich vs ATM (edges lagging a falling straddle) · z ≪ 0 = ATM rich vs wings. Lag = the shift (0–15 min)
    where 1-min changes of width and straddle line up best today."""
    if sd is None or len(sd) < win // 2 or not len(wv.dropna()):
        return None, ""
    w = pd.DataFrame({"t": t, "w": wv}).dropna()
    s = sd[["t", "strad"]].dropna()
    s = s[s["strad"] > 0]
    m = pd.merge_asof(s.sort_values("t"), w.sort_values("t"), on="t", direction="backward").dropna()
    m = m[m["w"] > 0]
    if len(m) < win // 2:
        return None, ""
    m["r"] = m["w"] / m["strad"]
    roll = m["r"].rolling(win, min_periods=10)
    m["z"] = (m["r"] - roll.mean()) / roll.std().replace(0, np.nan)
    lag_txt = ""
    dw, ds = np.log(m["w"]).diff(), np.log(m["strad"]).diff()
    best = None
    for L in range(0, 16):                               # width at t+L vs straddle at t
        c = dw.shift(-L).corr(ds)
        if c == c and (best is None or c > best[1]):
            best = (L, c)
    if best and best[1] > 0.05:
        lag_txt = f" · width lags straddle ≈ {best[0]} min today (corr {best[1]:.2f})"
    f = _fig(f"Disconnect — width ÷ straddle z-score (rolling {win} min){lag_txt}", h=230)
    z = m["z"]
    f.add_bar(x=m["t"], y=z, marker_color=np.where(z > 2, "#e040fb", np.where(z < -2, "#2f8bff", "#5c6370")),
              customdata=np.stack([m["r"], m["w"], m["strad"]], axis=1), name="z",
              hovertemplate="z %{y:+.2f} · %{customdata[0]:.1f} straddles out · width %{customdata[1]:.0f} pts · "
                            "straddle $%{customdata[2]:.2f}<extra></extra>")
    for y_, c_ in ((2, "#e040fb"), (-2, "#2f8bff")):
        f.add_hline(y=y_, line=dict(color=c_, dash="dot", width=1))
    f.add_annotation(x=0.01, y=1.0, xref="paper", yref="paper", showarrow=False, xanchor="left", yanchor="top",
                     text="magenta z > 2: wings rich vs ATM (edges lagging) · blue z < −2: ATM rich vs wings",
                     font=dict(size=10, color="#8b949e"))
    f.update_layout(margin=dict(l=52, r=8, t=36, b=8), bargap=0)
    return f, lag_txt


CHART_H = 470          # v0.46.0: compact — whole page fits at 80 % browser zoom
DECAY_H = 400          # v0.51.2: five index lines in the header
REFRESH = {"5 s": 5, "10 s": 10, "30 s": 30, "60 s": 60, "⏸ pause": None}   # v0.40.0: screen only


def _every():
    return REFRESH.get(st.session_state.get("bb_refresh", "10 s"), 10)


def _mae_txt(trk, exp, side, k) -> str:
    """v0.44.0: worst of highest trade / highest live ask for your sold strike today."""
    m = trk.mae_for(exp, "call" if side == "C" else "put", float(k)) if hasattr(trk, "mae_for") else {}
    c = []
    if m.get("trade"):
        c.append((float(m["trade"]), m.get("trade_t", ""), "T"))
    if m.get("ask"):
        c.append((float(m["ask"]), m.get("ask_t", ""), "A"))
    if not c:
        return "—"
    v, t, tag = max(c)
    return f"{v:.2f} @{t} {tag}"


def _cell(txt, bg="transparent", fg="#e6edf3", bold=False, size="1.0em"):
    return (f"<td style='padding:3px 10px;background:{bg};color:{fg};text-align:right;font-size:{size};"
            f"{'font-weight:700;' if bold else ''}'>{txt}</td>")


MODEL_NOTE = ("0DTE figures are for selling around the open, 1DTE figures for selling around the close. "
              "Later in the session the true risk is lower than shown.")


def _patch_history(h: pd.DataFrame, trk: BB.Tracker) -> pd.DataFrame:
    """v0.52.3 (user 16 Dec): the last finished session's SPX close and VIX close come from Yahoo; only when Yahoo has
    no value (16 Dec 2026: the 15 Dec bars were published without a close → 'spot is required') they are filled from
    tastytrade's Summary prev-day closes. Which source was used goes to h.attrs["src"] and is shown on screen."""
    src = {"close": "Yahoo", "vix": "Yahoo"}
    try:
        today = now_et().date()
        past = h.index[h.index.date < today]
        if not len(past):
            return h
        d = past[-1]
        h = h.copy()
        pc = float(getattr(trk.rec, "spx_prev_close", float("nan")))
        if not h.at[d, "Close"] == h.at[d, "Close"]:
            if pc == pc and pc > 0:
                h.at[d, "Close"], src["close"] = pc, "tastytrade"
            else:
                src["close"] = "missing"
        vp = float((getattr(trk.rec, "vix_prev", {}) or {}).get("VIX", float("nan")))
        if "vix" in h and not h.at[d, "vix"] == h.at[d, "vix"]:
            if vp == vp and vp > 0:
                h.at[d, "vix"], src["vix"] = vp, "tastytrade"
            else:
                src["vix"] = "missing"
        src["day"] = f"{d:%a %d %b}"
    except Exception:                                # noqa: BLE001
        pass
    h.attrs["src"] = src
    return h


def _run_model(trk: BB.Tracker):
    """Runs ONLY from the Run model button (v0.30.0). Everything shown is frozen into session_state here."""
    from core import edge_model as EM
    mode = st.session_state.get("bb_mode", trk.cfg["mode"])
    exp, expired = trk.exp_for(mode)
    spot, src = trk.rec.spot_now()
    if exp is None or not spot == spot:
        st.session_state["bb_model"] = {"error": "no expiry or spot yet"}
        return
    now = now_et().replace(tzinfo=None)
    run_y, ycl, kind = None, None, "spot at the press"
    if mode == "0DTE":
        # v0.47.0: two 0DTE anchors, both from the user's model unchanged —
        #   today open      = 0DTE fit (open → that day's low / high) measured from today's 09:30 open
        #                     (premarket: current spot, moved to the real open once it exists)
        #   yesterday close = the close → next day's low / high fit (1DTE mode) on history to yesterday, from that close
        h = _patch_history(EM.load_history(), trk)
        ysrc = dict(h.attrs.get("src") or {})
        hy = h[h.index.date < now.date()]
        ycl = float(hy["Close"].iloc[-1])
        op = _today_open(trk)
        anchor, kind = (op, "today open") if op else (spot, "premarket spot")
        runs = {}                                       # v0.48.1: one press fits both VIX versions
        for vm in ("close", "open"):
            r_ = EM.run_model(toggle="0DTE", spot=anchor, history=h, now_et=now, spot_source=kind, vix_mode=vm)
            runs[vm] = r_ if r_.info.get("vix_mode", "close") == vm else None   # None = today's VIX open not out yet
        # v0.48.2: higher of two = whichever of the two runs uses the higher VIX TODAY (shown whole, no own fit)
        if runs["open"] is not None:
            runs["max"] = runs["open"] if runs["open"].info["vix"] > runs["close"].info["vix"] else runs["close"]
        else:
            runs["max"] = None
        run_y = EM.run_model(toggle="1DTE", spot=ycl, history=hy, now_et=now, spot_source="yesterday close")
    else:
        h = _patch_history(EM.load_history(), trk)
        ysrc = dict(h.attrs.get("src") or {})
        runs = {"close": EM.run_model(toggle=mode, spot=spot, history=h, now_et=now, spot_source=src)}
    run = runs["close"]
    st.session_state["bb_model"] = dict(run=run, runs=runs, run_y=run_y, ycl=ycl, kind=kind, mode=mode, exp=exp, ysrc=ysrc,
                                        spot=spot, anchor=float(run.spot), src=src,
                                        win={"put": run.display_window("put"), "call": run.display_window("call")})


VIXSEL = {"prior close": "close", "VIX open": "open", "higher of two": "max"}


def _view(m0: dict) -> dict:
    """v0.48.1: the run the VIX toggle points at (no refit). Falls back to prior close when it isn't available."""
    runs = m0.get("runs") or {}
    want = VIXSEL.get(st.session_state.get("bb_vixmode") or "prior close", "close")
    r = runs.get(want)
    if want == "max" and r is not None and r is runs.get("close"):
        return dict(m0, run=r, win=m0["win"], vix_na=False, pick="prior close")
    if want == "close" or r is None or m0.get("mode") != "0DTE":
        return dict(m0, vix_na=(want != "close" and r is None and m0.get("mode") == "0DTE"))
    pick = ("VIX open" if r is runs.get("open") else "prior close") if want == "max" else None
    return dict(m0, run=r, win={"put": r.display_window("put"), "call": r.display_window("call")}, vix_na=False,
                pick=pick)


def _today_open(trk: BB.Tracker):
    """SPX 09:30 open from the 1-minute candles (None before the open / if missing)."""
    try:
        c = trk.rec.candles_df()
        if not len(c):
            return None
        t = pd.to_datetime(c["ts_ms"], unit="ms", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
        d0 = dt.datetime.combine(now_et().date(), dt.time(9, 30))
        x = c[(t >= d0) & (t < d0 + dt.timedelta(minutes=1))]
        return float(x["open"].iloc[0]) if len(x) and x["open"].iloc[0] == x["open"].iloc[0] else None
    except Exception:                                # noqa: BLE001
        return None


def _reanchor_open(trk: BB.Tracker, m0: dict) -> dict:
    """Premarket run → once the 09:30 open exists, move the solid line to it (same %, no refit)."""
    import copy
    if m0.get("kind") != "premarket spot":
        return m0
    op = _today_open(trk)
    if not op:
        return m0
    def move(x):
        if x is None:
            return None
        y = copy.copy(x)
        y.spot = op
        y.info = dict(y.info, spot=op, spot_source="today open")
        return y
    runs = {k: move(v) for k, v in (m0.get("runs") or {}).items()}
    r = move(m0["run"])
    m1 = dict(m0, run=r, runs=runs or None, anchor=op, kind="today open",
              win={"put": r.display_window("put"), "call": r.display_window("call")})
    st.session_state["bb_model"] = m1
    return m1


def _price_live(trk: BB.Tracker, m: dict) -> dict:
    """v0.37.0: live bids priced against the FROZEN model run (curves, SAFEST, spot stay as at the press)."""
    from core import edge_model as EM
    run, exp, spot = m["run"], m["exp"], float(m["spot"])
    lim = EM.MAX_RANGE_PCT / 100.0
    rows = []
    meta = dict(getattr(trk.rec, "bb_meta", {}) or {})
    for _ in range(3):
        try:
            quotes = dict(trk.rec.quotes)
            break
        except RuntimeError:                            # the quote thread added a key mid-copy
            continue
    else:
        quotes = {}
    for sym, (ex, k, cp) in meta.items():
        if ex != exp:
            continue
        q = quotes.get(sym)
        if not q or not (q[0] == q[0]) or q[0] <= 0:
            continue
        side = "call" if cp > 0 else "put"
        if (side == "call" and spot < k <= spot * (1 + lim)) or (side == "put" and spot * (1 - lim) <= k < spot):
            rows.append(dict(run.price(side, k, q[0]), ask=q[1]))
    tbl = pd.DataFrame(rows).sort_values(["side", "strike"]) if rows else pd.DataFrame()
    live_spot, _ = trk.rec.spot_now()
    e = trk.edges(exp, live_spot if live_spot == live_spot else spot, float(trk.cfg["min_bid"])) or {}
    key = []
    for lab, side, k in (("Call edge", "call", (e.get("ce") or (None,))[0]),
                         ("Put edge", "put", (e.get("pe") or (None,))[0]),
                         ("Sold C", "call", float(trk.cfg.get("sold_call") or 0) or None),
                         ("Sold P", "put", float(trk.cfg.get("sold_put") or 0) or None)):
        if not k:
            continue
        b, a = trk.quote(exp, k, 1 if side == "call" else -1)
        key.append(dict(run.price(side, k, b if b == b else 0.0), row=lab, ask=a))
    safe = []
    for side in ("put", "call"):
        for sf in run.safest(side):
            b, a = trk.quote(exp, float(sf["strike"]), 1 if side == "call" else -1)
            safe.append(dict(run.price(side, sf["strike"], b if b == b else 0.0), row=sf["name"], ask=a,
                             move_pct=sf["move_pct"], date=sf["date"], has_bid=(b == b)))
    return dict(m, table=tbl, key=key, safe=safe, priced_at=now_et(),
                live_spot=float(live_spot) if live_spot == live_spot else float("nan"))


def _fmt(v, kind):
    if v is None or not v == v:
        return "—"
    if kind == "pct":                                   # v = chance reached (0–1) for ONE session
        p = v * 100
        yr = v * 252
        ps = f"{p:.2f}%" if p >= 0.1 else f"{p:.3f}%" if p >= 0.001 else f"{p:.1e}%"
        ys = f"{yr:.1f}×/yr" if yr >= 1 else f"{yr:.2f}×/yr" if yr >= 0.01 else f"once in {1 / yr:,.0f} yrs" if yr > 0 else "never"
        return f"{ps} · {ys}"
    if kind == "c":
        return f"{v:,.2f}¢"
    if kind == "r":
        return f"{v:,.2f}"
    return f"{v}"


def _key_table(rows):
    if not rows:
        return
    h = ("<table style='border-collapse:collapse;font-family:monospace;font-size:1.02em'><tr>"
         + "".join(f"<td style='color:#8b949e;padding:2px 12px;text-align:right'>{c}</td>"
                   for c in ("", "strike", "history move", "bid", "chance reached (per session · per year)", "exp. loss", "ratio after fees",
                             "cautious ratio"))
         + "</tr>")
    for r in rows:
        col = BLUE if r["side"] == "call" else MAG
        ok = r.get("ratio") == r.get("ratio") and r.get("ratio", 0) >= 1
        mv = f"{r['move_pct']:+.2f}% · {r['date']}" if "move_pct" in r else ""
        name = f"{r['row']} {'P' if r['side'] == 'put' else 'C'}" if "move_pct" in r else r["row"]
        nob = not r.get("has_bid", True) or not r.get("bid")
        bid = "no bid" if nob else f"{r['bid']:.2f}"
        if nob:                                      # nothing to sell there → no ratio
            r = dict(r, ratio=float("nan"), cautious_ratio=float("nan"))
            ok = False
        h += (f"<tr><td style='color:{col};font-weight:700;padding:2px 12px'>{name}</td>"
              + _cell(f"{r['strike']:.0f}", bold=True) + _cell(mv, fg="#8b949e") + _cell(bid)
              + _cell(_fmt(r.get("touch"), "pct")) + _cell(_fmt(r.get("el_c"), "c"))
              + _cell(_fmt(r.get("ratio"), "r"), GRN_BG if ok else RED_BG, bold=True)
              + _cell(_fmt(r.get("cautious_ratio"), "r")) + "</tr>")
    st.markdown(h + "</table>", unsafe_allow_html=True)


def _best(d, spot):
    """Strike with the highest ratio after fees among live bids in the far-OTM zone the chart shows (expected loss
    ≤ 50¢, the same cap as the chart); a tie goes to the strike further from spot."""
    x = d[d["ratio"].notna() & (d["bid"] > 0) & (d["el_c"] <= 50.0)]
    if x.empty:
        return None
    x = x.assign(_far=(x["strike"] - spot).abs()).sort_values(["ratio", "_far"], ascending=False)
    return x.iloc[0].to_dict()


def _side_box(side, m, best):
    col = BLUE if side == "call" else MAG
    rows = [dict(r, lab=r["row"]) for r in m.get("safe", []) if r["side"] == side]
    fur = [dict(r, lab=f"Furthest {side}") for r in m["key"] if r["side"] == side and r["row"].endswith("edge")]
    # v0.47.2: always the same rows (SAFEST, 2nd SAFEST, Furthest, Best) so the put / call charts line up
    rows += fur or [dict(lab=f"Furthest {side}", empty="none · no live bid")]
    star = "<span style='color:#f5c542'>★</span> Best ratio"
    rows.append(dict(best, lab=star) if best is not None else dict(lab=star, empty="none · all bids inside the 50¢ zone"))
    h = ("<table style='border-collapse:collapse;font-family:monospace;font-size:0.98em;margin-bottom:4px'><tr>"
         + f"<td style='color:{col};font-weight:700;padding:2px 10px'>{side.upper()}S</td>"
         + "".join(f"<td style='color:#8b949e;padding:2px 10px;text-align:right'>{c}</td>"
                   for c in ("strike", "history move", "bid", "chance / yr", "ratio")) + "</tr>")
    for r in rows:
        if r.get("empty"):
            h += (f"<tr><td style='color:{col};font-weight:700;padding:2px 10px'>{r['lab']}</td>" + _cell("—")
                  + _cell(r["empty"], fg="#8b949e") + _cell("—") + _cell("—") + _cell("—", RED_BG) + "</tr>")
            continue
        nob = not r.get("has_bid", True) or not r.get("bid")
        ratio = float("nan") if nob else r.get("ratio")
        ok = ratio == ratio and ratio >= 1
        mv = f"{r['move_pct']:+.2f}% · {r['date']}" if "move_pct" in r else ""
        yr = _fmt(r.get("touch"), "pct").split(" · ")[-1] if r.get("touch") == r.get("touch") else "—"
        h += (f"<tr><td style='color:{col};font-weight:700;padding:2px 10px'>{r['lab']}</td>"
              + _cell(f"{r['strike']:.0f}", bold=True) + _cell(mv, fg="#8b949e")
              + _cell("no bid" if nob else f"{r['bid']:.2f}") + _cell(yr)
              + _cell(_fmt(ratio, "r"), GRN_BG if ok else RED_BG, bold=True) + "</tr>")
    st.markdown(h + "</table>", unsafe_allow_html=True)


def _model_block(trk: BB.Tracker):
    st.markdown("**Edge model** — expected loss of far-OTM strikes (runs only when you press the button)")
    b1, b3, b2 = st.columns([1, 2.2, 4.8])
    if st.session_state.get("bb_mode", trk.cfg["mode"]) == "0DTE":     # v0.48.0: which VIX the 0DTE fit uses
        b3.segmented_control("VIX", ["prior close", "VIX open", "higher of two"], default="prior close",
                             key="bb_vixmode", label_visibility="collapsed",
                             help="Run model fits all three at once; this only switches the display. prior close = as before · "
                                  "VIX open = today's Yahoo VIX open (03:15 ET overnight value, fixed for the day; history "
                                  "fitted the same way; SAFEST from days with VIX open ≤ today's) · higher of two = the "
                                  "cautious one: shows whichever of the two uses the higher VIX today. "
                                  "Backtest 2017→: VIX open fixes the misses when VIX jumps overnight, but moves puts closer "
                                  "when VIX falls overnight.")
    if b1.button("▶ Run model", key="bb_run"):
        with st.spinner("running edge model (downloading SPX / VIX history from Yahoo, fitting)…"):
            try:
                _run_model(trk)
            except Exception as ex:                     # noqa: BLE001
                st.session_state["bb_model"] = {"error": f"{type(ex).__name__}: {str(ex)[:200]}"}
    m = st.session_state.get("bb_model")
    if not m:
        b2.caption("not run yet")
        return
    if m.get("error"):
        b2.error(f"model run failed — {m['error']}")
        return
    v_ = _view(m)
    i = v_["run"].info
    cur = st.session_state.get("bb_mode", trk.cfg["mode"])
    b2.caption(f"last run {i['run_at_et']} ET · **{i['toggle']}** · {dt.date.fromisoformat(m['exp']):%a %d %b} · "
               f"spot {float(m['spot']):,.2f} ({m.get('src') or '?'}) · VIX {i['vix']:.2f} ({i['vix_date']})"
               + (f" · prior close {i['vix_close']:.2f}" if i.get("vix_mode", "close") != "close" else "")
               + (f" · higher of two → **{v_['pick']}**" if v_.get("pick") else ""))
    if cur != m["mode"]:
        st.warning(f"These results were run for **{m['mode']}** — the toggle is now on {cur}. "
                   "Press Run model to refresh.")
    st.fragment(run_every=_every())(_model_live)(trk)
    st.caption(MODEL_NOTE)
    st.divider()


def _model_live(trk: BB.Tracker):
    m0 = st.session_state.get("bb_model")
    if not m0 or m0.get("error"):
        return
    m0 = _view(_reanchor_open(trk, m0))
    if m0.get("vix_na"):
        st.warning("VIX open not out yet (it prints from 03:15 ET) — showing prior close. Press Run model after 03:15.")
    m = _price_live(trk, m0)
    i = m["run"].info
    anc = (f"solid = {m.get('kind')} {i['spot']:,.2f}" + (f" · dotted = yesterday close {m['ycl']:,.2f}"
                                                          if m.get("run_y") is not None else ""))
    ys = m.get("ysrc") or {}
    if ys.get("day"):
        anc += (f" · {ys['day']} close: **{ys.get('close', '?')}** · VIX close: **{ys.get('vix', '?')}**")
    st.caption(f"{anc} · run {i['run_at_et'][11:16]} ET · bids live "
               f"{m['priced_at']:%H:%M:%S} ET", help="Press Run model again if SPX has moved a lot. SAFEST = strike just "
               f"beyond the biggest one-session move since 1990 on days with {i.get('vix_cut_kind', 'VIX')} ≤ {i.get('vix_bucket', '?')}, measured "
               f"from {i.get('safest_measured_from', float('nan')):,.2f} — has not happened in that history, not cannot "
               "happen.")
    t = m["table"]
    if len(t):
        cl, cr = st.columns(2)
        for colw, side, colr in ((cl, "put", MAG), (cr, "call", BLUE)):
            d = t[t["side"] == side]
            if d.empty:
                continue
            best = _best(d, float(m["spot"]))
            with colw:
                _side_box(side, m, best)
            # y capped at 50¢ — the same view as the edge script. Blank bids are simply not drawn.
            keep = [r["strike"] for r in m.get("safe", []) if r["side"] == side]
            keep += [r["strike"] for r in m["key"] if r["side"] == side and r["row"].endswith("edge")]
            keep.append(float(d["strike"].min() if side == "put" else d["strike"].max()))   # furthest live bid
            sold_k = trk.sold_for(side, m["exp"])                   # v0.41.0: your sold strike, always in view
            if sold_k and ((side == "put" and sold_k < float(m["spot"])) or (side == "call" and sold_k > float(m["spot"]))):
                keep.append(sold_k)
            # v0.42.0: spot → the furthest of (last live bid, edge, SAFEST, 2nd SAFEST, sold) + 0.5 % of that strike
            sp_ = float(m["spot"])
            sl_ = float(m.get("live_spot", float("nan")))   # v0.53.2: SPX line follows the live spot; curves stay frozen
            sl_ = sl_ if sl_ == sl_ else sp_
            pad = 0.0015 * sp_                              # v0.53.3: room on the spot side so both lines show
            if side == "put":
                lo, hi = min(keep) * 0.995, max(sp_, sl_) + pad
            else:
                lo, hi = min(sp_, sl_) - pad, max(keep) * 1.005
            d = d[(d["strike"] >= lo) & (d["strike"] <= hi)]
            i_ = m["run"].info
            fit = (i_.get(f"{side}_fit") or {}).get("formula", "")
            f = _fig(f"FAR OTM {m['mode']} {side.upper()}S — market bid vs expected loss · SPX {float(m['spot']):,.2f} · "
                     f"VIX {i_['vix']:.2f}<br><span style='font-size:11px;color:#8b949e'>typical move ~ {fit}</span>",
                     h=330)
            f.update_layout(margin=dict(l=8, r=8, t=58, b=8), showlegend=True,
                            legend=dict(orientation="h", y=-0.14, x=0, font=dict(size=11)))
            gx = np.linspace(lo, hi, 160)
            gq = [m["run"].price(side, k, 0.0) for k in gx]
            solid_nm = "expected loss" if m.get("run_y") is None else "today open"
            f.add_scatter(x=gx, y=[q["el_c"] for q in gq], mode="lines", line=dict(color="#f5c542", width=2.2),
                          name=solid_nm, hoverinfo="skip")
            if m.get("run_y") is not None:
                gy = [m["run_y"].price(side, k, 0.0) for k in gx]
                f.add_scatter(x=gx, y=[q["el_c"] for q in gy], mode="lines",
                              line=dict(color="#f5c542", width=2, dash="dot"), name="yesterday close", hoverinfo="skip")
            f.add_scatter(x=gx, y=[q["cautious_c"] for q in gq], mode="lines",
                          line=dict(color="#ff8a65", width=1.3, dash="dot"), name="cautious (95 %)", hoverinfo="skip")
            if len(d):
                f.add_scatter(x=d["strike"], y=d["bid"] * 100, mode="markers", name="live bid",
                              marker=dict(size=8, color=colr, line=dict(color="#0e1117", width=1)),
                              customdata=np.stack([d["touch"] * 100, d["touch"] * 252, d["el_c"], d["ratio"]], -1),
                              hovertemplate="%{x:.0f} · bid %{y:.0f}¢<br>reached %{customdata[0]:.3f}% · "
                                            "~%{customdata[1]:.2f}×/yr<br>exp loss %{customdata[2]:.2f}¢ · "
                                            "ratio %{customdata[3]:.2f}<extra></extra>")
            if sold_k:
                f.add_vline(x=sold_k, line=dict(color="#ffffff", width=3.5))
                f.add_annotation(x=sold_k, y=0.5, yref="paper", showarrow=False, textangle=-90,
                                 text=f"<b>SOLD {sold_k:.0f}{'P' if side == 'put' else 'C'}</b>",
                                 xshift=-14 if side == "put" else 14, font=dict(color="#ffffff", size=15),
                                 bgcolor="rgba(14,17,23,0.85)")
            for n_, sf in enumerate([r for r in m.get("safe", []) if r["side"] == side]):
                k = sf["strike"]
                lc = "#2ecc71" if n_ == 0 else "#c77dff"
                f.add_vline(x=k, line=dict(color=lc, width=1.6, dash="dash"))
                outward = (n_ == 0) == (side == "call")      # SAFEST label on its outer side, 2nd on the inner side
                f.add_annotation(x=k, y=47, xanchor="left" if outward else "right", xshift=6 if outward else -6,
                                 yanchor="top", align="left" if outward else "right", text=f"<b>{sf['row']}</b><br>{k:.0f}<br>"
                                 f"({sf['move_pct']:+.1f}% {sf['date']})<br>"
                                 + ("no bid" if not sf.get("has_bid", True) or not sf.get("bid")
                                    else f"bid {sf['bid']:.2f}"),
                                 showarrow=False, font=dict(color=lc, size=13), bgcolor="rgba(14,17,23,0.75)")
                if sf.get("has_bid", True) and sf.get("bid"):
                    f.add_scatter(x=[k], y=[sf["bid"] * 100], mode="markers", showlegend=False, hoverinfo="skip",
                                  marker=dict(symbol="triangle-down", size=15, color=lc, line=dict(color="#fff", width=1)))
            if best is not None:
                f.add_scatter(x=[best["strike"]], y=[best["bid"] * 100], mode="markers", name="best ratio",
                              marker=dict(symbol="star", size=16, color="#f5c542", line=dict(color="#0e1117", width=1)),
                              hovertemplate=f"BEST ratio {best['strike']:.0f} · {best['ratio']:.2f}×<extra></extra>")
            if abs(sl_ - sp_) >= 0.01:                      # where SPX was when the curves were drawn (no label)
                f.add_vline(x=sp_, line=dict(color="#8b949e", width=1, dash="dot"))
            f.add_vline(x=sl_, line=dict(color="#e6edf3", width=2))
            f.add_annotation(x=sl_, y=1, yref="paper", yanchor="top", showarrow=False, text=f"SPX {sl_:,.2f}",
                             xanchor="right" if side == "put" else "left", xshift=-4 if side == "put" else 4,
                             font=dict(color="#e6edf3", size=13), bgcolor="rgba(14,17,23,0.8)")
            f.update_xaxes(range=[lo, hi], title_text="strike")
            f.update_yaxes(range=[0, 50], title_text="¢ per share")
            colw.plotly_chart(f, width="stretch", key=f"bb_m_{side}")
        with st.expander(f"every strike with a bid, spot to {int(t['pct_from_spot'].abs().max() + 0.5)}% "
                         f"({len(t)} strikes, {m['mode']})"):
            show = t.assign(chance=t["touch"].map(lambda v: _fmt(v, "pct")))[
                ["side", "strike", "pct_from_spot", "bid", "ask", "chance", "el_c", "cautious_c", "net_c", "ratio",
                 "cautious_ratio"]]
            st.dataframe(show.round(3), hide_index=True, width="stretch")


def render(trk: BB.Tracker):
    view = st.segmented_control("view", ["📈 Live", "⏳ Straddle"], default="📈 Live", key="bb_page",
                                label_visibility="collapsed") or "📈 Live"
    if view == "⏳ Straddle":
        st.fragment(run_every=_every())(_straddle_page)(trk)
        return
    _model_block(trk)
    exps = trk.expiries()
    if not exps:
        st.info("SPX BB: waiting for the recorder's expiries…")
        return
    labels = {lab: f"{lab} · {dt.date.fromisoformat(d):%a %d %b}" + (" (EXPIRED)" if x else "") for lab, d, x in exps}
    # v0.35.1: one tidy bar — VIEW | ALERTS | TELEGRAM, each in its own bordered box, labels inline
    _ti = lambda v: BB.THRESHOLDS.index(int(v)) if int(v) in BB.THRESHOLDS else 1
    mode = "0DTE" if "0DTE" in labels else list(labels)[0]     # v0.38.0: a new page always opens on 0DTE
    vbox, abox, tbox = st.columns([4.2, 5.6, 2.2], vertical_alignment="top")
    with vbox.container(border=True):
        st.caption("VIEW · expiry · min bid · screen refresh (alerts always check every 5 s)")
        v1, v2, v3 = st.columns([3, 1.2, 1.4], vertical_alignment="center")
        pick = v1.radio("Expiry", list(labels), index=list(labels).index(mode), horizontal=True,
                        format_func=lambda k: labels[k], key="bb_mode", label_visibility="collapsed")
        mb = v2.number_input("Min bid", 0.05, 1.00, float(trk.cfg["min_bid"]), 0.05, format="%.2f", key="bb_mb",
                             label_visibility="collapsed", help="min bid that counts as liquidity")
        v3.selectbox("Screen refresh", list(REFRESH), index=1, key="bb_refresh", label_visibility="collapsed",
                     format_func=lambda k: "⏸ PAUSED" if REFRESH[k] is None else f"🔄 refresh {k}",
                     help="how often the screen redraws · ⏸ pause freezes it · the tracker + Telegram alerts are not "
                          "affected")
    with abox.container(border=True):
        st.caption("ALERTS · on / off + jump (pts) · 0DTE 09:30–16:00 · 1DTE 15:00–21:00 ET · no repeats")
        x1, x2, x3, x4 = st.columns([1.1, 1, 1.1, 1], vertical_alignment="center")
        al0 = x1.toggle("0DTE", bool(trk.cfg["alert0"]), key="bb_al0", disabled=not trk.tg_ok)
        th0 = x2.selectbox("0DTE jump", BB.THRESHOLDS, index=_ti(trk.cfg["thr0"]), key="bb_th0",
                           label_visibility="collapsed")
        al1 = x3.toggle("1DTE", bool(trk.cfg["alert1"]), key="bb_al1", disabled=not trk.tg_ok)
        th1 = x4.selectbox("1DTE jump", BB.THRESHOLDS, index=_ti(trk.cfg["thr1"]), key="bb_th1",
                           label_visibility="collapsed")
    with tbox.container(border=True):
        st.caption("TELEGRAM " + ("· not configured" if not trk.tg_ok else f"· {trk.status.get('tg') or 'ready'}"))
        if st.button("📨 send test", key="bb_test", disabled=not trk.tg_ok, width="stretch"):
            trk.send(f"✅ TRISHULA SPX BB test · {now_et():%a %H:%M:%S} ET")
    trk.set(mode=pick, min_bid=round(float(mb), 2), alert0=bool(al0), thr0=int(th0), alert1=bool(al1), thr1=int(th1))
    st.fragment(run_every=_every())(_live)(trk)              # v0.40.0: screen refresh from the VIEW box


def _live(trk: BB.Tracker):
    mode = trk.cfg["mode"]
    exp, expired = trk.exp_for(mode)
    if exp is None:
        st.info("no expiry for this toggle yet")
        return
    df = trk.frame(exp)
    rec = trk.rec
    spot, src = rec.spot_now()
    if expired and len(df):
        spot, src = float(df["spot"].iloc[-1]), "frozen"
    if expired:
        cur = df.iloc[-1] if len(df) else None
    else:
        e = trk.edges(exp, spot, float(trk.cfg["min_bid"])) if spot == spot else None
        cur = None
        if e and (e["ce"] or e["pe"]):
            ce, pe = e["ce"] or (np.nan,) * 3, e["pe"] or (np.nan,) * 3
            cur = pd.Series(dict(spot=spot, ce=ce[0], ce_bid=ce[1], ce_ask=ce[2], pe=pe[0], pe_bid=pe[1], pe_ask=pe[2]))
    dlab = f"{mode} · {dt.date.fromisoformat(exp):%a %d %b %Y}" + (" · EXPIRED 16:00 — last edges frozen" if expired else "")
    st.markdown(f"**SPX BB — {dlab}** · checked every {BB.CHECK_S}s"
                + (f" · last {trk.status['last']}" if trk.status.get("last") else "")
                + (f" · ⚠ {trk.status['error']}" if trk.status.get("error") else ""))
    if cur is None:
        try:                                         # v0.52.1: the clock shows even before the first edges (pre-market)
            st.markdown(f"<div style='font-size:1.05em;font-weight:600;color:#e6edf3'>{EX.clock_text(now_et())}</div>",
                        unsafe_allow_html=True)
            _cal_line()
        except Exception:                            # noqa: BLE001
            pass
        st.info("waiting for quotes on this expiry… (the full strike set subscribes when the recorder starts)")
        return
    sp = float(cur["spot"])
    ce, pe = float(cur["ce"]), float(cur["pe"])
    cd, pdist = ce - sp, sp - pe
    left, mid, right = st.columns([5, 3.2, 5])

    # ── middle panel: C / P / R / W + spot + your sold strikes ─────────────────────────
    with mid:
        r_ = pdist / cd if cd > 0 else np.nan
        tbl = ("<table style='border-collapse:collapse;font-family:monospace;font-size:1.05em'>"
               "<tr><td></td><td style='color:#8b949e;padding:0 10px;text-align:right'>dist</td>"
               "<td style='color:#8b949e;padding:0 10px;text-align:right'>edge</td>"
               "<td style='color:#8b949e;padding:0 10px;text-align:right'>% spot</td>"
               "<td style='color:#8b949e;padding:0 10px;text-align:right'>bid / ask</td></tr>"
               f"<tr><td style='color:{BLUE};font-weight:700'>C</td>{_cell(f'{cd:.0f}')}{_cell(f'{ce:.0f}', bold=True)}"
               f"{_cell(f'{cd / sp:.2%}', '#0d2a5a')}{_cell(f'{cur.ce_bid:.2f} / {cur.ce_ask:.2f}', fg='#8b949e')}</tr>"
               f"<tr><td style='color:{MAG};font-weight:700'>P</td>{_cell(f'{pdist:.0f}')}{_cell(f'{pe:.0f}', bold=True)}"
               f"{_cell(f'{pdist / sp:.2%}', '#3d0f45')}{_cell(f'{cur.pe_bid:.2f} / {cur.pe_ask:.2f}', fg='#8b949e')}</tr>"
               f"<tr><td style='font-weight:700'>R</td>{_cell(f'{r_:.2f}', bold=True)}{_cell(f'{ce - pe:.0f}', bold=True)}"
               f"<td style='color:#8b949e;padding:0 10px'>W</td><td></td></tr></table>")
        st.markdown(tbl, unsafe_allow_html=True)
        st.markdown(f"<div style='margin:6px 0;padding:3px;border:2px solid #f5c542;border-radius:6px;"
                    f"text-align:center;font-size:1.35em;font-weight:700;color:#f5c542'>{sp:,.2f}"
                    f"<span style='font-size:0.45em;color:#8b949e'> {'' if src == 'spx' else src}</span></div>",
                    unsafe_allow_html=True)
        try:                                         # v0.52.0 (user 16 Dec): market clock above the sold strikes
            st.markdown("<div style='margin:2px 0 4px;font-size:1.05em;font-weight:600;color:#e6edf3'>"
                        f"{EX.clock_text(now_et())}</div>", unsafe_allow_html=True)
            _cal_line()
            st.markdown(_decay_line(trk), unsafe_allow_html=True)
        except Exception:                            # noqa: BLE001
            pass
        s1, s2, s3 = st.columns([1, 1, 0.8])
        # v0.41.0: the boxes follow the saved value when the tracker clears an expired strike
        for wk, ck in (("bb_sc", "sold_call"), ("bb_sp", "sold_put")):
            cv = float(trk.cfg.get(ck) or 0.0)
            # v0.53.1: Streamlit drops a widget's value while the Straddle page hides it → re-seed from the tracker
            if wk not in st.session_state or st.session_state.get(f"_{wk}_cfg") != cv:
                st.session_state[wk] = cv
                st.session_state[f"_{wk}_cfg"] = cv
        hc = "0 = none · tied to the expiry you are viewing when you enter it — clears when that expiry ends"
        sc = s1.number_input("sold C", 0.0, 20000.0, step=5.0, format="%.0f", key="bb_sc", help=hc)
        sput = s2.number_input("sold P", 0.0, 20000.0, step=5.0, format="%.0f", key="bb_sp", help=hc)
        aa = s3.number_input("ask alert", 0.05, 50.0, float(trk.cfg.get("ask_alert") or 0.50), 0.05, format="%.2f",
                             key="bb_aa", help="Telegram when a sold strike's ASK reaches this (09:30–16:00 ET)")
        upd = dict(ask_alert=round(float(aa), 2))
        for side, v, wk in (("call", float(sc), "bb_sc"), ("put", float(sput), "bb_sp")):
            if v != float(trk.cfg.get(f"sold_{side}") or 0.0):
                upd[f"sold_{side}"] = v
                upd[f"sold_{side}_exp"] = exp if v > 0 else ""
                st.session_state[f"_{wk}_cfg"] = v
        trk.set(**upd)
        rows = ""
        for side, k, edge, cp, col in (("C", sc, ce, 1, BLUE), ("P", sput, pe, -1, MAG)):
            if not k:
                rows += (f"<tr><td style='color:{col};font-weight:700'>{side}</td>"
                         + _cell("—", fg="#8b949e") * 4 + "</tr>")
                continue
            buf = (k - edge) if cp > 0 else (edge - k)
            ok = buf > 0
            _, ask = (np.nan, np.nan) if expired else trk.quote(exp, k, cp)
            dpc = (k - sp) / sp if cp > 0 else (sp - k) / sp
            bg = GRN_BG if ok else RED_BG
            rows += (f"<tr><td style='color:{col};font-weight:700'>{side} {k:.0f}</td>"
                     + _cell(f"{buf:+.0f}", bg, "#7ee2a8" if ok else "#ff8a9a", True)
                     + _cell("—" if not ask == ask else f"{ask:.2f}", bg)
                     + _cell(f"{dpc:.2%}", "#0d2a5a" if cp > 0 else "#3d0f45") + _cell(_mae_txt(trk, exp, side, k)) + "</tr>")
        st.markdown("<table style='border-collapse:collapse;font-family:monospace;margin-top:4px'>"
                    "<tr><td></td><td style='color:#8b949e;padding:0 10px;text-align:right'>buffer</td>"
                    "<td style='color:#8b949e;padding:0 10px;text-align:right'>ask</td>"
                    "<td style='color:#8b949e;padding:0 10px;text-align:right'>dist from spot</td>"
                    "<td style='color:#8b949e;padding:0 10px;text-align:right'>MAE</td></tr>"
                    + rows + "</table>", unsafe_allow_html=True)
        st.caption("R = put ÷ call dist · W = call − put edge · buffer · MAE",
                   help="buffer = how far your strike sits beyond the last 0.05 bid · green = outside the liquidity, "
                        "red = the edge has reached / passed it · MAE = worst price against you today: highest trade "
                        "(T, from 09:30) or highest ask (A, live in RTH)")

    if df.empty:
        left.info(f"chart fills as the tracker samples (every {BB.CHECK_S} s)")
        return
    # v0.33.0: build the two charts only when their data changed — otherwise re-send the identical figures
    sig = (exp, len(df), tuple(df.iloc[-1].astype(str)), len(trk.alerts), sc, sput, len(trk.strad.get(exp) or []) + len(getattr(trk, 'strad_bf', {}).get(exp) or []),
           now_et().strftime("%H:%M"), round(float(spot), 1) if spot == spot else None)
    cache = st.session_state.get("_bb_figs")
    if cache and cache[0] == sig:
        with left:
            st.plotly_chart(cache[1], width="stretch", key="bb_w")
        if len(cache) > 3 and cache[3] is not None:
            with mid:
                st.plotly_chart(cache[3], width="stretch", key="bb_z")
        with right:
            st.plotly_chart(cache[2], width="stretch", key="bb_e")
        return
    # v0.34.0: rows are edge-CHANGE points only → put them on a 1-minute grid from the first point to now,
    # edges held (step) until the next change; SPX from the recorder's 1-minute candles, else the stored spot
    d0 = df.dropna(subset=["ce", "pe"]).sort_values("t")
    if d0.empty:
        left.info("waiting for the first edges…")
        return
    end_t = pd.Timestamp(now_et().replace(tzinfo=None)) if not expired else d0["t"].iloc[-1]
    grid = pd.date_range(d0["t"].iloc[0].floor("1min"), max(end_t, d0["t"].iloc[-1]).ceil("1min"), freq="1min")
    d = pd.merge_asof(pd.DataFrame({"t": grid}), d0[["t", "ce", "pe", "spot"]], on="t", direction="backward")
    d = pd.concat([d0[["t", "ce", "pe", "spot"]], d]).sort_values("t").drop_duplicates("t", keep="first")
    d[["ce", "pe", "spot"]] = d[["ce", "pe", "spot"]].ffill()
    try:
        c = rec.candles_df()
        if len(c):
            ct = pd.to_datetime(c["ts_ms"], unit="ms", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
            px = pd.Series(c["close"].values, index=ct.dt.floor("1min")).groupby(level=0).last()
            m_ = d["t"].dt.floor("1min").map(px)
            d["spot"] = m_.where(m_.notna(), d["spot"])
    except Exception:                                # noqa: BLE001 — keep the stored spot
        pass
    # v0.39.0: show today's session only — 09:30 → now (overnight / premarket: since the 21:00 roll); an expired
    # expiry shows its own 09:30–16:00. Edges at the window start are carried in (step lines stay continuous).
    nw = now_et().replace(tzinfo=None)
    if expired:
        ed = dt.date.fromisoformat(exp)
        w0 = pd.Timestamp(dt.datetime.combine(ed, dt.time(9, 30)))
    elif dt.time(9, 30) <= nw.time() < BB.BB_ROLL:
        w0 = pd.Timestamp(dt.datetime.combine(nw.date(), dt.time(9, 30)))
    else:
        roll_day = nw.date() if nw.time() >= BB.BB_ROLL else nw.date() - dt.timedelta(days=1)
        w0 = pd.Timestamp(dt.datetime.combine(roll_day, BB.BB_ROLL))
    dw = d[d["t"] >= w0]
    if len(dw) >= 2:
        d = dw
    al = [a for a in trk.alerts if a[1] == exp and pd.Timestamp(a[0]) >= d["t"].iloc[0]]
    t = d["t"]
    # ── left: 0.05-bid width ────────────────────────────────────────────────────────
    with left:
        f = _fig("0.05-bid width (pts, right) vs ATM straddle ($, left) — same start · grey = √ time decay", h=CHART_H)
        wv = d["ce"] - d["pe"]
        f.add_scatter(x=t, y=wv, mode="lines", line=dict(color="#ffffff", width=2.6, shape="hv"), name="width",
                      hovertemplate="width %{y:.0f} pts<extra></extra>")
        # v0.43.0: ATM straddle overlay on its own $ axis, scaled so both lines start at the same height
        try:
            sd = trk.strad_frame(exp)
            sd = sd[(sd["t"] >= t.iloc[0]) & (sd["t"] <= t.iloc[-1])] if len(sd) else sd
        except Exception:                            # noqa: BLE001
            sd = pd.DataFrame()
        if len(sd) >= 1 and len(wv.dropna()):
            w_at = pd.merge_asof(sd[["t"]], pd.DataFrame({"t": t, "w": wv}).dropna(), on="t", direction="backward")
            w0 = float(w_at["w"].dropna().iloc[0]) if w_at["w"].notna().any() else float(wv.dropna().iloc[0])
            s0 = float(sd["strad"].iloc[0])
            if w0 > 0 and s0 > 0:
                sc_ = s0 / w0                                  # $ per pt of width
                allw = np.concatenate([wv.dropna().values, sd["strad"].values / sc_])
                lo_, hi_ = float(allw.min()), float(allw.max())
                pad = max(5.0, (hi_ - lo_) * 0.06)
                lo_, hi_ = lo_ - pad, hi_ + pad
                f.add_scatter(x=sd["t"], y=sd["strad"], mode="lines", yaxis="y2", name="ATM straddle",
                              line=dict(color="#f5c542", width=2), customdata=sd["k"],
                              hovertemplate="straddle $%{y:.2f} (%{customdata:.0f})<extra></extra>")
                try:                                         # v0.51.0: pure time decay (√ time left) of the straddle
                    t_end = pd.Timestamp(EX.end(exp))
                    g_ = pd.date_range(sd["t"].iloc[0], min(t.iloc[-1], t_end), freq="1min")
                    tot = (t_end - sd["t"].iloc[0]).total_seconds()
                    if len(g_) >= 2 and tot > 0:
                        tv = s0 * np.sqrt(np.clip((t_end - g_).total_seconds() / tot, 0, None))
                        f.add_scatter(x=g_, y=tv, mode="lines", yaxis="y2", name="time decay",
                                      line=dict(color="#9e9e9e", width=1.5, dash="dash"),
                                      hovertemplate="time decay $%{y:.2f} (√ time left)<extra></extra>")
                except Exception:                            # noqa: BLE001
                    pass
                f.update_layout(margin=dict(l=52, r=8, t=36, b=8), yaxis=dict(range=[lo_, hi_], showgrid=False),
                                yaxis2=dict(overlaying="y", side="left", range=[lo_ * sc_, hi_ * sc_], showgrid=True,
                                            gridcolor="rgba(255,255,255,0.06)", tickmode="linear", tick0=0, dtick=5,
                                            tickprefix="$", tickfont=dict(color="#f5c542")))   # v0.52.0: exact $5 grid
        st.plotly_chart(f, width="stretch", key="bb_w")
        fw = f
    # v0.50.0 (user 2 Dec): decay pane moves to the middle column under the tables, + the width line (magenta)
    with mid:
        try:
            fz = _vix_fig(rec, t.iloc[0], t.iloc[-1], h=DECAY_H)
        except Exception:                            # noqa: BLE001
            fz = None
        if fz is not None:
            st.plotly_chart(fz, width="stretch", key="bb_z")
        else:
            st.caption("VIX1D / VIX pane: waiting for readings")
    # ── right: furthest 0.05-bid strikes, bands spot → edge ────────────────────────
    with right:
        f = _fig("Furthest 0.05-bid strikes — call (blue) vs put (magenta)", h=CHART_H)
        f.add_scatter(x=t, y=d["spot"], mode="lines", line=dict(width=0), hoverinfo="skip")
        f.add_scatter(x=t, y=d["ce"], mode="lines", line=dict(color=BLUE, width=2, shape="hv"),
                      fill="tonexty", fillcolor="rgba(47,139,255,0.18)", name="call edge")
        f.add_scatter(x=t, y=d["spot"], mode="lines", line=dict(width=0), hoverinfo="skip")
        f.add_scatter(x=t, y=d["pe"], mode="lines", line=dict(color=MAG, width=2, shape="hv"),
                      fill="tonexty", fillcolor="rgba(224,64,251,0.18)", name="put edge")
        f.add_scatter(x=t, y=d["spot"], mode="lines", line=dict(color="#e6edf3", width=1.3), name="SPX")
        if al:
            f.add_scatter(x=pd.to_datetime([a[0] for a in al]), y=[a[3] for a in al], mode="markers",
                          marker=dict(size=9, color=["#2f8bff" if a[2] == "call" else "#e040fb" for a in al],
                                      line=dict(color="#fff", width=1)), name="alert")
        if sc:
            f.add_hline(y=sc, line=dict(color="#ffffff", dash="dot", width=1.2), annotation_text=f"sold {sc:.0f}C")
        if sput:
            f.add_hline(y=sput, line=dict(color="#ffffff", dash="dot", width=1.2), annotation_text=f"sold {sput:.0f}P")
        st.plotly_chart(f, width="stretch", key="bb_e")
    st.session_state["_bb_figs"] = (sig, fw, f, fz)


# ───────────────────────── v0.53.0 · straddle decay clock + "if you'd sold at …" ─────────────────────────
VCOL = {"faster": "#2ecc71", "in line": "#c9d1d9", "slower": "#ff5c5c", "": "#8b949e"}


def _today0(trk):
    """Today's 0DTE expiry label (None when there is no session today)."""
    d = now_et().date().isoformat()
    return d if d in {x for _, x, _ in trk.expiries()} else None


def _decay_line(trk) -> str:
    """One line under the clock: today's 0DTE straddle vs the usual at this minute."""
    exp = _today0(trk)
    if not exp:
        return ""
    cur, p0 = BD.today_curve(trk, exp)
    if not len(cur) or not p0 == p0:
        return ""
    u, n = BD.usual(exp)
    r = cur.iloc[-1]
    m = int(r["m"])
    if not len(u) or m not in u.index or not u.at[m, "med"] == u.at[m, "med"]:
        return ""
    v = BD.verdict(float(r["frac"]), u, m)
    return ("<div style='margin:0 0 6px;font-size:1.0em;color:#c9d1d9'>"
            f"straddle ${r['p']:,.2f} ({r['frac']:.0%}) · usual ${p0 * u.at[m, 'med']:,.2f} ({u.at[m, 'med']:.0%}) · "
            f"<b style='color:{VCOL[v]}'>{v.upper() or '—'}</b> <span style='color:#8b949e'>· {n} sessions</span></div>")



def _cal_line():
    """v0.54.0: FOMC / day-after / monthly-opex marker under the clock (user APPROVE 19 Dec)."""
    t = EX.calendar_text(now_et())
    if t:
        st.markdown(f"<div style='font-size:.95em;font-weight:600;color:#f5c542'>{t}</div>", unsafe_allow_html=True)

def _straddle_page(trk):
    BD.archive_finished(trk)
    st.markdown(f"<div style='font-size:1.05em;font-weight:600;color:#e6edf3'>{EX.clock_text(now_et())}</div>",
                unsafe_allow_html=True)
    exp = _today0(trk)
    u_all = BD.days()
    if not exp:
        last = max(u_all) if u_all else None
        st.info("No 0DTE session today." + (f" Showing the last saved session ({last})." if last else ""))
        if not last:
            return
    show = exp or last
    cur, p0 = BD.today_curve(trk, show) if exp else (pd.DataFrame(), float("nan"))
    if not exp or not len(cur):
        d = u_all.get(show)
        if d:
            cur = pd.DataFrame({"m": d["m"], "k": d["k"], "p": d["p"]})
            p0 = float(cur.loc[cur["m"] == 0, "p"].iloc[0]) if (cur["m"] == 0).any() else float("nan")
            cur["frac"] = cur["p"] / p0
    u, n = BD.usual(show)
    if not len(u):
        st.info("No straddle history yet.")
        return
    x = np.arange(BD.N + 1)
    lab = [f"{(BD.OPEN_M + t) // 60}:{(BD.OPEN_M + t) % 60:02d}" for t in x]
    f = go.Figure()
    f.add_scatter(x=lab, y=100 * u["q3"], line=dict(width=0), hoverinfo="skip", showlegend=False)
    f.add_scatter(x=lab, y=100 * u["q1"], line=dict(width=0), fill="tonexty", fillcolor="rgba(154,164,178,.18)",
                  name=f"usual band (middle half of {n} past 0DTE sessions)", hoverinfo="skip")
    f.add_scatter(x=lab, y=100 * u["med"], line=dict(color="#c9d1d9", width=1.6, dash="dash"), name="usual (median)",
                  hovertemplate="%{x} · usual %{y:.0f}%<extra></extra>")
    f.add_scatter(x=lab, y=100 * np.sqrt(1 - x / BD.N), line=dict(color="#8b949e", width=1, dash="dot"),
                  name="√ time (theory)", hoverinfo="skip")
    if len(cur) and p0 == p0:
        f.add_scatter(x=[lab[int(m)] for m in cur["m"]], y=100 * cur["frac"], line=dict(color="#ffffff", width=2.6),
                      name="today" if exp else show, customdata=cur["p"],
                      hovertemplate="%{x} · %{y:.0f}% · $%{customdata:.2f}<extra></extra>")
        q = cur[cur["m"] % 15 == 0]
        f.add_scatter(x=[lab[int(m)] for m in q["m"]], y=100 * q["frac"], mode="markers", showlegend=False,
                      marker=dict(color="#ffffff", size=6), hoverinfo="skip")
    f.update_layout(template="plotly_dark", height=430, margin=dict(l=52, r=12, t=40, b=30),
                    title=dict(text="STRADDLE DECAY CLOCK · 0DTE · % of the 09:30 straddle left", font=dict(size=17)),
                    yaxis=dict(range=[0, 112], ticksuffix="%", gridcolor="rgba(255,255,255,0.08)"),
                    xaxis=dict(tickvals=[lab[t] for t in (0, 30, 90, 150, 210, 270, 330, 390)], showgrid=False),
                    legend=dict(orientation="h", y=-0.12, font=dict(size=13)), font=dict(size=14),
                    paper_bgcolor="#0e1117", plot_bgcolor="#0e1117")
    left, right = st.columns([2.3, 1], vertical_alignment="top")
    left.plotly_chart(f, width="stretch", key="bd_fig")
    with right:
        if len(cur) and p0 == p0:
            r = cur.iloc[-1]
            m = int(r["m"])
            v = BD.verdict(float(r["frac"]), u, m)
            st.markdown(
                f"<div style='color:#8b949e;font-size:1.0em'>{lab[m]} ET · {dt.date.fromisoformat(show):%a %d %b}</div>"
                f"<div style='font-size:1.6em;font-weight:700;color:#e6edf3;margin:6px 0'>${r['p']:,.2f} "
                f"<span style='font-size:.7em;color:#c9d1d9'>({r['frac']:.0%} of ${p0:,.2f})</span></div>"
                f"<div style='font-size:1.15em;color:#c9d1d9'>usual ${p0 * u.at[m, 'med']:,.2f} ({u.at[m, 'med']:.0%})</div>"
                f"<div style='font-size:1.15em;color:#c9d1d9'>band ${p0 * u.at[m, 'q1']:,.2f} – ${p0 * u.at[m, 'q3']:,.2f}</div>"
                f"<div style='font-size:1.0em;color:#8b949e'>√ time ${p0 * np.sqrt(max(1 - m / BD.N, 0)):,.2f}</div>"
                f"<div style='font-size:2.0em;font-weight:800;color:{VCOL[v]};margin-top:10px'>{(v or '—').upper()}</div>"
                "<div style='color:#8b949e;font-size:.9em'>green = melting faster than usual (good for sellers) · "
                "red = slower (something keeps it pricey) · grey = inside the middle half</div>"
                f"<div style='color:#8b949e;font-size:.9em;margin-top:8px'>based on {n} past 0DTE sessions · history "
                "of what usually happened, not a forecast</div>", unsafe_allow_html=True)
        else:
            st.caption("today's straddle starts at 09:30")
    if not exp or not len(cur):
        return
    spot, _ = trk.rec.spot_now()
    t = BD.slots(trk, exp, cur, spot)
    st.markdown("<div style='font-size:1.15em;font-weight:700;color:#e6edf3;margin-top:6px'>IF YOU'D SOLD THE ATM "
                "STRADDLE AT … <span style='font-weight:400;color:#8b949e'>(same strike, priced now from live mids · per "
                "straddle, ×100 per contract)</span></div>", unsafe_allow_html=True)
    if not len(t):
        st.caption("the first slot appears at 09:45")
        return
    pick = st.selectbox("show one", ["all"] + list(t["at"][::-1]), key="bd_pick", label_visibility="collapsed")
    if pick != "all":
        r = t[t["at"] == pick].iloc[0]
        c = "#2ecc71" if r["pl"] > 0 else "#ff5c5c"
        st.markdown(f"<div style='font-size:1.4em;color:#e6edf3'>sold the <b>{r['k']:,.0f}</b> straddle at {pick} for "
                    f"<b>${r['then']:.2f}</b> → now <b>${r['now']:.2f}</b> · <b style='color:{c}'>{r['pl']:+.2f} "
                    f"({r['pct']:+.0%})</b>" + (f" · SPX {r['spx']:+.0f} pts since" if r['spx'] == r['spx'] else "") + "</div>",
                    unsafe_allow_html=True)
    show_t = t[::-1].reset_index(drop=True)
    fmt = pd.DataFrame({"sold at": show_t["at"], "strike": show_t["k"].map("{:,.0f}".format),
                        "cost then": show_t["then"].map("${:.2f}".format),
                        "cost now": show_t["now"].map(lambda v: f"${v:.2f}" if v == v else "—"),
                        "P&L": show_t["pl"], "P&L %": show_t["pct"],
                        "SPX since": show_t["spx"].map(lambda v: f"{v:+.0f} pts" if v == v else "—")})
    sty = (fmt.style.format({"P&L": lambda v: f"{v:+.2f}" if v == v else "—",
                             "P&L %": lambda v: f"{v:+.0%}" if v == v else "—"})
           .map(lambda v: f"color:{'#2ecc71' if v > 0 else '#ff5c5c'};font-weight:700" if v == v else "",
                subset=["P&L", "P&L %"]))
    st.dataframe(sty, hide_index=True, width="stretch", height=min(38 + 35 * len(fmt), 600))
