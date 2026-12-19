"""v0.28.0 — expiry identity and expiry TIME for every SPX-family contract.

tastytrade lists every root expiring on a date in one list (SPXW PM, SPX AM monthly, SPXO AM weekly since 9 Nov 2026).
Until v0.27 TRISHULA mixed them and assumed every contract expires at 16:00. Now:
  label   PM (SPXW)  → "YYYY-MM-DD"        (unchanged — the 0DTE/1DTE pipeline, Book, Lean, TASTIER: PM only)
          AM (SPX monthly, SPXO) → "YYYY-MM-DDAM"   (long-dated book / Terrain only)
  end     PM → the chain's stops_trading_at (16:00 ET, 13:00 ET on half days: 27 Nov, 24 Dec 2026)
          AM → 09:30 ET on the date (settles to the SPX opening print; stops trading the prior day at 16:00)
`register(chain)` is called by the recorder each session; `end()` falls back to the rules above for unregistered labels.
"""
from __future__ import annotations

import datetime as dt

_END: dict[str, dt.datetime] = {}            # label → naive ET datetime of expiry
HALF_DAYS = {dt.date(2026, 11, 27), dt.date(2026, 12, 24),     # fallback only; the chain's stops_trading_at wins
             dt.date(2027, 11, 26)}                             # NYSE 2027 calendar: only the day after Thanksgiving
# v0.52.0 (SPX BB clock): full closures, fallback only — normally a day with no listed PM expiry is a closed day
HOLIDAYS = {dt.date(2026, 12, 25),
            dt.date(2027, 1, 1), dt.date(2027, 1, 18), dt.date(2027, 2, 15), dt.date(2027, 3, 26), dt.date(2027, 5, 31),
            dt.date(2027, 6, 18), dt.date(2027, 7, 5), dt.date(2027, 9, 6), dt.date(2027, 11, 25), dt.date(2027, 12, 24)}
OPEN = dt.time(9, 30)
AM_END = dt.time(9, 30)


def is_pm(o) -> bool:
    return str(getattr(o, "settlement_type", "PM") or "PM").upper().startswith("PM")


def label(d, pm: bool) -> str:
    return str(d) if pm else f"{d}AM"


def date_of(es) -> dt.date:
    return dt.date.fromisoformat(str(es)[:10])


def _to_et(ts) -> dt.datetime | None:
    try:
        from zoneinfo import ZoneInfo
        if ts is None:
            return None
        if ts.tzinfo is None:
            return ts
        return ts.astimezone(ZoneInfo("America/New_York")).replace(tzinfo=None)
    except Exception:                                   # noqa: BLE001
        return None


def register(chain) -> None:
    """chain: {date: [Option]} from tastytrade get_option_chain."""
    for d, opts in (chain or {}).items():
        pm = [o for o in opts if is_pm(o)]
        if pm:
            stops = [_to_et(getattr(o, "stops_trading_at", None)) for o in pm[:5]]
            stops = [s_ for s_ in stops if s_ is not None and s_.date() == d]
            _END[label(d, True)] = min(stops) if stops else _fallback(label(d, True))
        if len(pm) < len(opts):
            _END[label(d, False)] = dt.datetime.combine(d, AM_END)


def _fallback(es: str) -> dt.datetime:
    d = date_of(es)
    if str(es).endswith("AM"):
        return dt.datetime.combine(d, AM_END)
    return dt.datetime.combine(d, dt.time(13, 0) if d in HALF_DAYS else dt.time(16, 0))


def end(es) -> dt.datetime:
    """Naive ET datetime when contracts of this label stop counting (expiry / settlement)."""
    es = str(es)
    return _END.get(es) or _fallback(es)


def end_ms(es) -> int:
    from zoneinfo import ZoneInfo
    return int(end(es).replace(tzinfo=ZoneInfo("America/New_York")).timestamp() * 1000)


def root_of(sym: str) -> str:
    s = str(sym).lstrip(".")
    for r in ("SPXW", "SPXO", "SPX"):
        if s.startswith(r):
            return r
    return ""


def _trading_days() -> list[dt.date]:
    """Dates with a listed PM expiry (SPXW lists every trading day) — the exchange's own calendar when the chain is in."""
    return sorted({date_of(k) for k in _END if not str(k).endswith("AM")})


def _is_trading(d: dt.date, listed: list[dt.date]) -> bool:
    if listed and listed[0] <= d <= listed[-1]:
        return d in listed
    return d.weekday() < 5 and d not in HOLIDAYS


def session_clock(now: dt.datetime) -> dict:
    """v0.52.0 SPX BB market clock. now = naive or aware ET. Returns state 'pre' / 'open' / 'closed', the session's open
    and close (close = the 0DTE's stops_trading_at → 13:00 on half days), the next open, and the share of the session
    left (lin) and its square root (sq, the share of a straddle pure time decay leaves). DST is handled by ET itself."""
    now = _to_et(now) or now
    d = now.date()
    listed = _trading_days()
    if _is_trading(d, listed):
        o, c = dt.datetime.combine(d, OPEN), end(str(d))
        if now < o:
            return dict(state="pre", open=o, close=c, next_open=o)
        if now < c:
            left = (c - now).total_seconds() / max((c - o).total_seconds(), 1)
            return dict(state="open", open=o, close=c, next_open=None, lin=left, sq=left ** 0.5)
    n = d + dt.timedelta(days=1)
    for _ in range(14):
        if _is_trading(n, listed):
            break
        n += dt.timedelta(days=1)
    return dict(state="closed", open=None, close=None, next_open=dt.datetime.combine(n, OPEN))


def clock_text(now: dt.datetime) -> str:
    """One line for the SPX BB sold-strikes box."""
    k = session_clock(now)
    def hm(sec):
        sec = max(int(sec), 0)
        return f"{sec // 3600}h {sec % 3600 // 60:02d}m" if sec >= 3600 else f"{sec // 60}m"
    now_ = _to_et(now) or now
    if k["state"] == "open":
        half = " · half day" if k["close"].time() < dt.time(16, 0) else ""
        return (f"⏱ {hm((k['close'] - now_).total_seconds())} to close ({k['close']:%H:%M} ET{half}) · "
                f"{k['lin']:.0%} of session left · √ {k['sq']:.0%}")
    if k["state"] == "pre":
        return f"⏱ opens in {hm((k['open'] - now_).total_seconds())} (09:30 ET) · closes {k['close']:%H:%M} ET"
    return f"⏱ closed · next open {k['next_open']:%a %d %b} 09:30 ET"


# ── v0.54.0 calendar markers (user APPROVE 19 Dec, from the VolSignals Pro commentary) ────────────────────────────────
# FOMC policy-decision days (statement 14:00 ET). 2027 = the Fed's REVISED schedule of 12 Nov 2026: the 26–27 Oct 2027
# meeting is a strategy meeting with no policy decision, and November 16–17 replaces December.
FOMC_DAYS = {dt.date(2026, 12, 9),
             dt.date(2027, 1, 27), dt.date(2027, 3, 17), dt.date(2027, 4, 28), dt.date(2027, 6, 9),
             dt.date(2027, 7, 28), dt.date(2027, 9, 15), dt.date(2027, 11, 17)}


def _next_trading(d: dt.date, listed) -> dt.date:
    n = d + dt.timedelta(days=1)
    for _ in range(14):
        if _is_trading(n, listed):
            return n
        n += dt.timedelta(days=1)
    return n


def monthly_opex(year: int, month: int, listed=None) -> dt.date:
    """Third Friday; the trading day before it when that Friday is a holiday."""
    d = dt.date(year, month, 15)
    d += dt.timedelta(days=(4 - d.weekday()) % 7)
    listed = _trading_days() if listed is None else listed
    while not _is_trading(d, listed):
        d -= dt.timedelta(days=1)
    return d


def events(d: dt.date) -> list[str]:
    """What the session `d` carries: FOMC day · the day after FOMC · monthly / quarterly opex."""
    listed = _trading_days()
    out = []
    if d in FOMC_DAYS:
        out.append("FOMC 14:00 ET · press conference 14:30")
    prev = [f for f in FOMC_DAYS if f < d and _next_trading(f, listed) == d]
    if prev:
        out.append("day after FOMC · bigger move than FOMC day 20 of 32 times 2023–26 (6/8 in 2026)")
    if d == monthly_opex(d.year, d.month, listed):
        q = " · quarterly (quad witching)" if d.month in (3, 6, 9, 12) else ""
        out.append("monthly opex · AM settlement from the opening prints (SOQ), not the open"
                   + q + " · XYLD picks next month's call 11:00, sells ~11:30–13:30 (VolSignals)")
    return out


def calendar_text(now: dt.datetime) -> str:
    """One line: today's events, else the next one within 7 calendar days."""
    now_ = _to_et(now) or now
    d = now_.date()
    ev = events(d) if _is_trading(d, _trading_days()) else []
    if ev:
        return "📅 TODAY · " + " | ".join(ev)
    for i in range(1, 8):
        n = d + dt.timedelta(days=i)
        if _is_trading(n, _trading_days()):
            e = events(n)
            if e:
                return f"📅 {n:%a %d %b} · " + e[0].split(" · ")[0]
    return ""
