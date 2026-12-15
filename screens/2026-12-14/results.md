# 14 Dec — results of the AG overnight post (Claude, 14 Dec 12:00–13:00 ET, data = 14 Dec 12:00 copy)
Data: overnight 0DTE (14 Dec) + 1DTE tape 20:15 → 09:30 ET; recorder restarted 04:45 ET so 20:15–04:45 came from the
replay (last 1,000 prints per contract: only 4 contracts capped; inside his window only 7100P lost ~28 min). Overnight SPX
= ES − 67.4 basis. Scripts and tables in work/.
1. CLOCK: his chart = Central time. His white line vs our ES: corr 0.986 at +1 h (next best 0.89 at +1.25 h). His "2am"
   circle = 03:00 ET, the overnight high (ES 7190 / SPX ≈ 7123); price then fell ~45 pts by 05:00 ET.
2. LOWER PANEL (his flow bars, ±300M, ~10-min bars): NOT reproduced from our tape. 132 variants (net premium /
   directional premium / delta-notional at trade / customer position delta re-marked to price; 0DTE vs 0+1DTE; all /
   single-leg / spread-only; per bucket, cumulative, rolling 30–360 min). Best |corr|: −0.66 (−(customer net premium,
   rolling 60 min), single-leg 0DTE; scale off by ~90×) and +0.44 (customer position delta, 0DTE, re-marked to price,
   right magnitude). Both track him to ~02:00 ET, then split: our tape shows CALLS BOUGHT 02:30–04:00 ET (+466 contracts
   net at 02:30, +837 at 04:00) where his bars are deepest red. Aggressor side and quote side agree 100 % on our prints,
   so it is not our classifier. Likely his universe is wider (more expiries / SPY / ES options) — one picture can't say.
   → no change to AG-REV V1 justified.
3. R-AG1 (pre-registered 11:31 ET, before data): new overnight high with cumulative net premium at a new low → fade
   (mirror for lows), first per side. 16 sessions: 11 signals · SPX −6.2 pts @30 min (27 % right), −2.1 @60, −2.7 @120 →
   FAIL. On 14 Dec itself it did NOT fire: at the 03:00 ET high our cumulative flow was rising (calls bought).
4. UPPER GRID (Tetris): clock confirmed; his colours = magnitude order (purple low → blue → red → orange → tan high).
   His late tan block (after ~05:30 ET, at/below price) and no tan earlier → ONE scale over the whole window ("to now"),
   not per column (our G) — 0DTE gamma grows into expiry, so the late block is expected. ATM IV did NOT jump at the 03:00
   high (26.7 → 26.2 %), so his purple column under the spike is not an IV effect. Our candidate fields (work/ours.png):
   puts +/calls − (OI) puts warmth BELOW price like his but peaks before the fade, not after; |γ|×(OI+traded) global scale
   gets his late block but nothing warm early; calls +/puts − is the mirror. None draws his vertical streaks. Same wall as
   L30 (Oct). → no Tetris change justified on this picture.
Next: keep scoring any new AG post against these same fields UNCHANGED (out of sample); if his universe includes SPY/ES
options, the SPY options recorder (off since v0.44.1 for memory) would be needed to test it.

## 15 Dec rebuild (user: "rebuild on your side todays comparison")
His grid digitized cell by cell (10 min × 5 pts, ±60 pts of price): board = 20:20 → 09:05 ET, 5.16 px per SPX pt (his white
line vs SPX corr 0.93). 32 fields: IV flat-ATM vs SMILE (quadratic in log-moneyness, fitted every 10 min from the last 30 min
of trade-implied vols), 0DTE vs 0+1DTE, OI vs OI+traded, unsigned / puts+ / calls+ / dealer-signed; one scale for the night.
- Best overall Spearman 0.36 (smile · 0+1DTE · OI+traded · unsigned); the smile adds +0.007 over flat IV → per-strike IV
  is NOT the missing piece.
- Over time (column means) the fields agree well: 0.50 unsigned, 0.75 puts+ signed. By price within a column: ≤ 0.26.
  → we time the field like him (expiry approaching, flow building) but do not place it by price like him.
- 3-D height correction (tall warm blocks drawn higher): shifting each band's screen top down 6–10 pts/band lifts
  puts+ signed to 0.38 overall / 0.24–0.25 per column (from −0.15). Helps, still far from a match.
Verdict: the vertical layout is the gap. Remaining explanations, untestable on one picture: his data universe (flow at the
fade disagrees with ours), his weights/sign rules, 3-D projection beyond a single height shift.
