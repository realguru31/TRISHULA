# TRISHULA — RESEARCH LOG (exploration, findings, open questions)

One place for everything we explored: what is CRACKED (with the evidence), what is OPEN, and the NEXT step + the data it
needs. Build items live in TRISHULA_QUEUE.md; this file is the lab notebook. Updated 22 Oct 2026 (v0.18.0).
Scripts: research/lNN/ in the repo (no tokens). Colab pull scripts stay OUTSIDE the repo (they carry tokens).

Status legend: ✅ cracked / proven · 🟡 partly · ❌ rejected · ❓ open

---------------------------------------------------------------------------------------------------------------
## 1. AG RIDGES (his "volume per strike through time")
✅ Height = raw CONTRACTS per minute, ALL volume (not single-leg): his 7750P pane read 4,081 = our total volume at ~10:38
   on 20 Oct (single-leg would be ~3,100). Unsmoothed — his spikes are single minutes. One linear scale (research/l22).
✅ His ridges include 1DTE: 22 Oct 7750C (21 Oct morning post), 22 Oct 7720P (21 Oct afternoon post, scale 0–1.2k c/min).
✅ His window = the recent hours (11:36 → 13:16 in the 21 Oct post), not the whole overnight session.
✅ AG chart time labels are CENTRAL time (calibrated twice on his price line).
✅ ROOT CAUSE found 22 Oct: dxfeed sends 1-min candles as {=m}; the recorder only accepted "=1m" → every 1-min option
   candle was dropped since v0.16.1 (backfill always 0). Fixed in v0.18.1.
✅ Our noisy "now" edge after a restart = the 1,000-print replay cap (the past came from too few prints). v0.16.4 patched
   with 5-min candles; v0.18 rebuilds the past from 1-min candles (sweep every 5 min, 0DTE+1DTE).
🟡 v0.18 2-D ridgeline (baseline at strike, SPX on the same axis, occluding fills) LOOKS like his view; not yet compared
   minute-by-minute with one of his posts.
✅ 21 Oct full tape (Colab 22 Oct 02:15) vs his 7720P post: the spike is the 22 Oct 7720P at 14:27 ET = 13:27 CT,
   1,503 contracts, 1,500 at the ASK (bought) @ $6.80 — exactly his volume bar after his "1pm" (CT) label; his $6.45 low =
   our $6.46; his ridge jump at "11:36" = our all-strike burst + price jump at 12:37 ET (CT confirmed again). Our
   ridgeline on the same window shows the same pinned spike at the same minute (scratchpad rv/cmp_ridge.png).
   His header "vol 3,383" ≈ the contract's volume inside his window (11:00 ET → post), not the day's (4,136 by 14:35).
(was) ❓ Does our ridge show the SAME spikes at the SAME minutes as his? → NEXT: 21 Oct full-day Colab dump
   (trishula_21oct_dump.py) → our ridgeline 21 Oct 0+1DTE vs his 21 Oct 7720P post, spike by spike.

## 2. AG TETRIS
✅ Best family (two days, brute force): PRICE GRID — for each price level P, Σ legs w·greek(P, K, T, iv), not a per-strike sum.
   20 Oct (l21, 4,800 candidates): price-grid OI·|vanna| 0.81 overall / 0.38 over time; γ family top-3.
   21 Oct (l25, 25,256 candidates): LIVE IV · price grid · γ · (OI + traded since 20:15) · each TIME COLUMN scaled to its
   peak: 0DTE→Fri 0.68 / 0.51 (vs baseline 0.56 / 0.15, our old model A −0.04 / 0.20). → shipped as Tetris G (v0.18).
🟡 VISUALLY it is NOT his chart: G gives smooth horizontal layers (warm core above price, blue, purple); his has vertical
   columns that flicker bucket to bucket. The score (0.68) says the colour ORDER by price matches, not the look. (The first
   v0.18 picture was worse still: wrong colour shares + too-narrow grid — fixed 22 Oct 02:40.)
🟡 Caveat: each fit is one screenshot = one day. vanna won 20 Oct, γ won 21 Oct → could be curve fitting.
❓ His vertical COLUMNS — L30 (22 Oct, full 21 Oct data, hypotheses pre-registered in scratchpad l30/PREREG.md):
   G × activity, rolling-window traded (15/30/60 min), bucket flow only, global vs per-column scaling, OI only — NONE
   draws columns. Two variants passed the pre-registered numeric rule (rolling 15 m time-peak: overall 0.65, column 0.75;
   OI-only time-peak 0.61 / 0.71) but the PICTURES are smooth layers → the column metric was badly chosen; counted as FAIL.
   AG column colour vs activity −0.16, vs price −0.45. Leading explanation now: RENDERING — his chart is 3-D pillars seen
   at an angle; a tall pillar hides the ones behind it on screen, which reads as vertical streaks when re-gridded.
   MOCK (22 Oct 03:00, l30/pillars.py): G drawn as 3-D pillars, re-gridded at the floor like his chart → occlusion SHIFTS
   colours (front pillars cover the cells behind them) but makes NO columns: G's heights barely change through time, so
   the covering is the same in every column. → Rendering alone can't explain his columns; his pillar HEIGHTS (or colours)
   must change through time.
   Also tried 22 Oct 03:05 (exploratory, NOT pre-registered): per-strike / strike×time scaling (−0.46 … −0.08), γ × traded
   in the last 30/60/120 min without OI (best 0.62 / 0.23), change of the field over 30/60/120 min (best 0.61 / 0.33). The
   flow versions move through time but are still bands centred on price; none beats G (0.68 / 0.44). User 22 Oct: "ours
   looks like a band only" — agreed; his warm blobs (04:20–06:20 above, 05:20–06:50 below) and the purple bowl under price
   after 08:00 are NOT reproduced by any field we have tried. Open idea: height = a time-varying quantity (e.g. traded volume) while colour = gamma level.
❓ His asymmetry (warm core above spot after the open on 16 Oct).
NEXT: score Tetris G (unchanged) on his NEXT Tetris post before any change — an out-of-sample check, not a refit.
   Data: his screenshot + that day's Colab dump (OI + 1-min candles with imp_vol, 0DTE→Fri).

## 3. THE 21 OCT CAPTION ("they wanted some puts before the dip") — tape read
✅ From the tape (1-min candles): 09:40–10:00 calls 7800–7815 SOLD ~2:1 with SPX flat ~7734; puts 7715–7735 net BOUGHT;
   dip 10:00–10:11 to 7711; puts SOLD at the low. Long at the low: 22 Oct (1DTE) 7750C ~340 bought at the ask 10:05/10:08.
❌ As a rule ("loading setup" S2) it FAILED out of sample (negative on the fresh days) → dropped.
✅ The 1DTE block became S1 (aggressive block against the move).
User note (22 Oct): his captions are always "someone positioned BEFORE the news" → S7 below.

## 4. SIGNALS FROM THE TAPE (turns / fades) — locked test L29
Method: causal features only; outcome = SPX points 10/20/30 min later in the signal's direction; edge = minus 200 random
same-day same-direction entries; split halves; FRESH days = never used to design anything; 18 tests → one t≈2 expected by
chance → we want t ≈ 3. Rules locked 21 Oct 14:05 ET (research/l28/l29.py), run unchanged.
Results (20 sessions, 9 fresh: 24 Sep–5 Oct + 21 Oct; table shipped in core/data/signal_history.csv):
   S1 aggressive block vs move ×10: fresh +1.42 pts/20 min, t 2.03, n 160, 6/9 days → WATCH (closest to an edge)
   S4 DT v2 follow 2 strikes: fresh +1.81, t 1.25, n 33 → unproven (in-sample +3.4 was mostly design days)
   S1 ×5 +1.01 (t 1.5) · S5 initiation, S6 exhaustion, S3 near-spot flip → near 0 → unproven
   S2 loading setup → negative → ❌ rejected
Earlier (l24, 11 design days): most fade rules failed the holdout (regime-dependent: range week favoured fading, trend week
   following). Survivors there: initiation follow, the DT adaptive band, follow only when dealer GEX > 0 (textbook GEX switch
   failed), filled/hollow squares carry NO open-interest information.
S7 "quiet big block" (NEW, locked 22 Oct, no history): one 0/1DTE contract-minute ≥ 1,000 contracts and ≥ 10× its own
   median, ≥ 90 % one side, last 30 min range ≤ 15 pts → bought put / sold call = bearish. Example that motivated it:
   22 Oct 7720P, ~1.5k+ in one minute late on 21 Oct with SPX flat at the highs; SPX then fell hard. ONE case.
NEXT: rerun l29.py UNCHANGED (+ S7) when ~25–30 fresh days exist. Data: weekly Colab history pull (last 5 sessions) —
   tastytrade keeps ~4 weeks of expired option candles — or the 📦 day zip each evening.
✅ 22 Oct 7720P block (21 Oct 14:27 ET): 1,500 BOUGHT at the ask @ $6.80 with SPX 7,769 at the day's high and a 7-pt
   30-min range → S7 fires bearish. SPX: −7 at 20 min (14:47), −27 at 30 min (14:57), low 7,733 at 15:02 (−36).
   A second 1,506 bought at 15:12 @ $18.86 (after the drop). ONE case — S7 stays "new" until scored on later days.

## 5. DT (dealer tape squares)
✅ The "band % of dot" setting was inert (the 200-contract floor always set the band) → adaptive band α × own 30-min volume.
✅ v2 defaults (α 0.25, floor 200, ±0.30 %, watch 15, follow ≥2 strikes/3 min, GEX>0 gate) reproduce the research exactly.
❌ Plain DT follow: only 17 % of settings positive in both halves. Hollow/filled ≠ next-morning OI change.

## 6. HISTORY DEPTH (data we can get)
✅ Expired SPXW 1-min candles: 8 sessions back to 24 Sep pulled on 21 Oct (~4 weeks).
🟡 The run stopped because SPX's own 1-min candles ran out (24 Sep had 289/407 minutes) — NOT proven that option candles
   stop there. → trishula_history2_dump.py (uses SPX 5-min/daily for the strike range; a day is empty only when the OPTIONS
   are) answers it.
✅ Daily-candle OI of a contract = OI at the next session start (r = 1.000 vs Summary). Summary OI of an expired contract
   = OI on the morning of expiry. TimeAndSale replay: last 1,000 prints per contract. 5-min candles: uncapped.

## 7. TASTIER / misc parked
❓ L19k: rebuild TASTIER history/surfaces without snapshots (OI + spot + imp_vol from 1-min candles) — prototype
   scratchpad l19k/proto.py worked on 20 Oct; recorder 1-min candles would need imp_vol stored.
❓ Chain-wide "lean" gauge: averaging the whole chain washed the 21 Oct signal out; z-scores missed the constant call
   selling. Not pursued.


## 8. 25 Oct — L34 (Tetris warm block = reversal) and L35 (walk-forward thresholds)
❌ L34 (research/l34, pre-registered): the warm Tetris A/E blocks at highs/lows (user circles 23 Oct) come from scaling each
   strike to the DAY's peak — a strike peaks when price comes closest to it, i.e. at the turn, known only afterwards.
   Causal version (peak so far): almost no warm blocks; 12 days with OI → 1 event (lost). Not tradeable live.
🟡 L35 (research/l35, pre-registered walk-forward, 22 days, 4 folds × 3 test days): only S6 exhaustion + breadth "middle"
   passed (+2.74 / t 2.05 / 3 of 4 blocks; setting 8-pt move, ≥ 7 unusual strikes); S1 +0.7 in 4/4 blocks but t 1.2–1.4;
   S7 negative; S3/S4/S5 ≈ 0. One pass in 18 is what luck gives → keep collecting days, rerun unchanged at ~40 days.

🟡 L35 rerun per mode (25 Oct, all 22 days with 1DTE): 0DTE → S6 "middle" passes (+2.74 / t 2.05 / 3 of 4); 0+1DTE → S6
   "more" passes (+2.70 / t 2.66 / 4 of 4, setting 8-pt move ≥ 3 unusual strikes). S6 positive in all 6 position × mode
   runs → the most consistent candidate. Still 36 tests in total → keep collecting; rerun unchanged at ~40 days.

## 9. 25 Oct — correction + L43
✅ CORRECTION: scaling to the window UP TO NOW (AG's way) uses no future data; it only re-ranks past colours. The L34
   "hindsight" verdict applied to the end-of-day picture, not to what a trader sees live.
❌ L43 (research/l43, pre-registered, 12 days): AG-scale Tetris rebuilt every 10 min. A: fading "price into heat" −0.78
   (t −0.8); "turn confirmed" −3.8 (n 10). E: "price into heat" +5.3 pts at 20 min (t 2.1, 70 % right) on only 10 trades.
   Fails the A-and-E rule. E V1 = something to re-check on more days, not to trade.
🟡 L44 status: the l25 brute force (25,256 combos on 21 Oct, 4,800 on 20 Oct) already included per-strike scaling over the
   window up to AG's posting time; best remained the price grid. Without NEW AG screenshots there is nothing new to fit
   — and fitting more on 3 pictures is curve fitting. Resume when he posts again.

## 10. 5 Nov — L47 LEAN CANDLES (paint SPX candles by options-flow lean)
Data: 22 sessions 24 Sep–23 Oct (1-min, ALL prints via candle bid/ask split — history has no single-leg flag) + 4 Nov (5-min).
Flow = bull/bear in delta $ (flat 14 % IV only to weight contracts). Grid: 256 settings = bars 1/5 · 0DTE vs 0+1DTE ·
noise L 0.03–0.15 · size gate off / today-so-far 60th pct · baseline none / rolling 30 · confirm (close breaks prior 2
bars' high/low) on/off · cooldown 0/3. Scored at each colour SWITCH: SPX 10/20/30 min later in the colour's direction.
Controls: 2-bar break with no flow ≈ 0 (1-min t 0.0, 5-min t −1.0); random ≈ 0.
🟡 Best: 1-min · 0DTE · L 0.15 · gate 60 · no baseline · no confirm · cooldown 3 → +0.81 pts/20 min, t 2.9 (overlapping);
   non-overlapping +0.93, t 1.8, 13/22 days up; halves +1.47 / +0.06 → edge sits in the first half. Next best (roll
   baseline) +1.08 non-overlap, t 2.3, 15/22. Best of 256 tries → not significant after the multiple-test penalty.
❌ Confirm rule (2-bar break): lowers every variant (1-min mean t 0.9 → 0.55; 5-min 0.27 → −0.08) and makes the colour
   100 % the candle's own direction — it becomes a price filter.
✅ Cooldown 3 helps a little everywhere (1-min t 0.90 → 1.07) and cuts switches ~30 %.
❌ Low noise (L 0.03) = worst (t −1.4). 5-min bars: nothing near t 2.
🟡 Colour = the candle's own direction 84 % of the time → mostly coincident. Divergence bars: 5-min L 0.06 → price went
   the CANDLE's way next 10 min (t −2.7/−3.0, flow wrong, as L23); 1-min L 0.15 gate 60 → +1.31 at 20 min, t 1.5, 18/22 days.
Even the best setting paints ~50 switches a day on 1-min. Verdict: a context paint, not an entry trigger. Rerun at ~40 days
with SINGLE-LEG prints (needs the daily zips). Scripts: scratchpad l47/ (lean_test.py, percheck.py, div.py, img.py).

## 11. 5 Nov — L48 lean candles, EVERY combination traded (scratchpad l48/)
7,680 rules (lean per bar ×4 variants / rolling 5–60 m / since open · band / sticky · X 1–25 % · 2-bar confirm · cooldown
0/3/5/10 · skip first 10 min · grey = flat / hold) × 0DTE / 0+1DTE × 1 / 5-min, executed at every colour change, 0.5 pt per
round trip. 4 Nov in three flow versions (all prints · viewer hybrid · single-leg ESTIMATE: candle ask/bid × each contract's
single-leg share from its replayed prints — 42 % at the ask, 29 % at the bid) + 22 history days (all prints).
❌ NULL TEST: the same grid with each day's flow TIME-SHIFTED (no information about price timing) gives as many winning rules
   (1-min 26 % vs real 27 %; 5-min 43 % vs 34 %), MORE robust rules (96 vs 54; 279 vs 92) and the same best total (+345 vs
   +315; +354 vs +354). → on all-prints data the lean adds nothing to timing; the "best" rules are what chance produces.
❌ Rules best on 4 Nov lose −700…−860 on history; the best history rules (+290…+330, t 2.4–2.8) lose −50…−113 on 4 Nov
   single-leg estimate. 64 / 30,720 positive on both — mostly one 4 Nov trade.
Only consistent lessons: fewer trades lose less (cooldown 10, X ≥ 15 %, 5-min bars, grey = hold).
Real single-leg test needs full-day single-leg prints = the app recorder (v0.23.1 past-session download), not the replay
(4 Nov replay reached 13 % of volume).

## 12. 5 Nov 04:49 ET — PRE-REGISTRATION: lean candles on single-leg days (v0.24.0, core/lean.py LOCKED)
Written before any full single-leg day exists. Data: state/lean/YYYY-MM-DD.json (recorder prints, 100 % of the day).
Rules (traded at every colour change, grey holds, flat at 15:59, 0.5 SPX pt per round trip, single-leg flow):
   A  1-min · 0DTE · rolling 15 m · sticky 8 % · 2-bar break · cooldown 10      (user's 4 Nov screen)
   B  1-min · 0+1DTE · rolling 20 m · sticky 1 % · cooldown 5                    (best robust on 22 all-prints days)
   C  5-min · 0+1DTE · rolling 10 m · band 8 % · 2-bar break · cooldown 5
   D  1-min · 0DTE · per-bar lean 15 % · cooldown 10
PASS (each rule on its own): ≥ 15 days · total > 0 · both halves > 0 · total above the 95th percentile of 200 runs on
time-shifted flow · single-leg total better than the same rule on all prints. 4 rules → one lucky pass is possible;
a pass is "worth trading small", not proven. Anything else found later in the saved days = new hypothesis, tested on
days AFTER it was written down.

## 13. 9 Nov — first single-leg days (lean history zip): review, no changes (scratchpad l50/)
Usable: 5 Nov (09:30–15:42, SPX −314) and 9 Nov (to 15:26, +154) — both strong trend days. "6 Nov" file = 5 Nov replay
mislabelled (save-key bug after a post-close restart; 6 Nov itself not recorded — app not running). Fix parked (user).
Single-leg = 56–65 % of all-prints flow. Single-leg lean follows the PAST 15 m move (rank corr +0.6 vs +0.45 all prints);
forward corr ≈ 0 on 5 Nov, negative on 9 Nov (overlapping, ~12 independent obs).
Rule A single-leg +204 / +53 (2 + 4 trades); its PRICE-ONLY twin (same machine, 15-min SPX move ≥ k pts) +135…+195 /
−38…+81 → most of A's gain = trend capture. A's neighbourhood (windows 5–60 m, X 1–8 %) all +200…+400 on these 2 days but
mixed / negative on the 22 all-prints days. Multiway (7,680 rules): sticky > band, grey hold > flat, small X (≤ 5 %) >
large, 1-min > 5-min, skipping the first 10 min hurts, confirm / cooldown ~neutral; single-leg beats all prints in only 47 %
of rules. 1-min single-leg rules profitable 63 % vs 37 % time-shifted null — but on 2 trend days.
Opening lean (09:30–09:45, single-leg) had the day's direction both days (9 Nov: SL +3.2 % while all prints −0.4 %).
On 19 all-prints history days: sign right 68 %, +151 pts — same as "short every day" (+135): no information there.
NEW HYPOTHESIS (written 9 Nov, test only on days after this): H1 sign of single-leg 0DTE lean 09:30–09:45 → SPX
09:45→close direction; beat "short every day" and the all-prints version.

## 14. 11 Nov — VS3D guide + cheat sheet re-read in full; Terrain vs VS3D gradient (one screenshot, 11 Nov ~10:50 ET)
VS3D: exchange-signed participant volume (CBOE C1) built into positions from each contract's first trade; MM-vs-MM nets,
customer-vs-customer dropped; gradient ALWAYS whole book incl. Flex, spot ±2.5 %; foundation = t−1 9pm expiring OI; intraday
0DTE flow = "ghost". Ours: tape-inferred dsign (all prints, incl. spread legs) × (OI + today's volume), 0DTE only, power 0.4.
Screenshot: his γ at spot slightly NEGATIVE (−9 exp @7657 = +18 minis/$1 buy on rally), long-γ pocket 7560–7590, charm pin
(red over green) ≈ 7580–7590, split ≈ 7640. Ours: γ +59 minis/$1 all green, charm sell below ~7600 / buy 7620–7660 (flip 7599).
Disagree at spot. Candidate changes a–d queued; to be scored on more of his screenshots before any build.

## 15. 12 Nov — Terrain vs VS3D, day 2 (data zip 10:43 + his 10:30 Positions by Strike and gradients) (scratchpad l51/)
Our 0DTE dealer sign vs his 0DTE MM positions (15 strikes 7560–7630): all prints OI×dsign corr +0.55, 12/15 same sign;
single-leg +0.27…+0.32 (worse today; yesterday single-leg looked better). Our gamma field at 10:30 = green everywhere for
every 0DTE/1–3-expiry variant; his = red 7420–7640, green above 7650 = dealer short risk reversal from the WHOLE book.
Giving 1DTE/2DTE the naive risk-reversal sign turns ours red below ~7560–7580 / green above → his shape, flip too low.
→ v0.26.0 long-dated book layer (OI × risk-reversal prior × weight). To score on his later screenshots.

## 16. 16 Nov — lean locked test, 6 single-leg days (5, 9, 10, 11, 12, 16 Nov; 6 Nov file invalid) — scoring only, no changes
Pre-registered rules unchanged (≥ 15 days needed before any verdict). Single-leg total / per day / days up:
   A +247 / +41 / 4 of 6 (2nd half −23 per day) · B −40 · D +91.  All prints: A +181 · B +328 · D +242.
   Since 10 Nov (days after the L50 review): A single-leg −36 vs all prints +150 — single-leg is NOT beating all prints;
   A's total is still 5 Nov (+204). 16 Nov (SPX −97): single-leg A/B/D −41 / −36 / −33, all prints +74 / +24 / +52.
H1 (opening single-leg 0DTE lean 09:30–09:45 → 09:45→close), forward days only: 10 Nov ✓ +7 · 11 Nov ✗ −35 · 12 Nov ✗ −5
   · 16 Nov ✗ −94 → 1 of 4, −127 pts (short-every-day +97, all-prints sign −121). Leaning towards fail; keep counting.
Data note: 16 Nov chain snapshots / spot rows start 12:20 ET (recorder memory lost ~12:20; status: rss peak 2.3 GB,
   54 memory thins). Prints (TAS replay), SPX 1m and lean minutes cover the full day. Terrain at 10:00 / 12:00 for 16 Nov
   can only be approximated (prints + OI); 14:00 and 15:30 are complete.


## §17 · 0DTE edge model — prior-close VIX vs Yahoo VIX open (23 Nov 2026)
Yahoo daily via the Yahoo MCP (SPX + VIX since 1989). Yahoo's daily VIX "open" = the 03:15 ET overnight value (20 Nov:
28.63 at 03:00, 29.69 at 09:30); no 09:30 VIX history is available anywhere we can reach (Yahoo 30-min ≈ 60 days,
tastytrade intraday is shallow). Scale fit as edge_model (_fit_scale, 12-y half-life, refit every 63 days, earlier
days only), moves open→low / open→high, strikes at the in-sample 95/99/99.5 % standardized move. 2,486 test days 2017→.
Put misses at the 5 / 1 / 0.5 % strike — prior close 3.94 / 0.88 / 0.48 · VIX open 4.71 / 1.05 / 0.64 · higher 4.55 / 1.05 / 0.60.
VIX open ≥10 % above prior close (79 d): prior close 8.86 % misses at the 5 % put strike vs VIX open 3.80 / higher 6.33.
VIX open ≥10 % below prior close (15 d, like 23 Nov): put misses at 1 % — prior close 0 · VIX open 6.67 (1 day) · higher 0.
Calls: no material difference. Built as a toggle (SPX BB v0.48.0); default stays prior close.
Addendum (23 Nov 07:57): "pick whichever VIX is higher today, use that version's forecast" — put misses at 5 / 1 / 0.5 %:
4.26 / 0.93 / 0.44 (all days 2017→); VIX up ≥10 % overnight 3.80 at 5 %; VIX down ≥10 % overnight 0 at 1 %. Best of the
four; replaced the fitted-max version in SPX BB v0.48.2.

## §18 · 24 Nov — "zero" write-up checks on ALL saved days (12, 16, 18, 20*, 23** Nov; *20 Nov afternoon only after a
restart, **23 Nov to 14:00). RTH, 0DTE SPX prints from the GitHub day zips. Mid prints = 34–43 % of prints.
A) 5-min net options delta vs SPX: same-bar corr all prints +0.35 · single-leg +0.43 · single-leg without mid prints
   +0.44 · calls only +0.35 · puts only +0.44. Next bar ≈ 0 in every version (−0.05…+0.02).
   → single-leg helps; dropping mid prints adds nothing; SPX puts are NOT a worse read than calls here.
B) Biggest single-leg orders (one contract + side + second merged, top 1 % by delta $ per day), SPX 30 min later in
   their direction: at/through quote 50 % right, inside the spread 51 %. Splits (AM bought calls 68 %, 3/4 days; PM
   bearish flow right 5/5 days) follow the days' drift — 4 of 5 days sold off — so they can't be read as skill.
   AM bought calls going right against a falling tape is the one thing to keep counting (matches the write-up).
C) Straddle bought on a disconnect at real bid/ask: not testable yet — SPX BB keeps the straddle MID only, 2 days.

## §19 · 24 Nov — fade / follow at the day's extremes (core/extremes.py, settings fixed before scoring except the cut)
Cut first tried at a fixed |lean| 0.10 → no events (15-min single-leg lean std ≈ 0.04), changed to 0.5 × the lean's own
std so far today BEFORE looking at results. 10 saved lean days 5–23 Nov: fade 18 events · 39 % right · −4.1 pts at
30 min; follow 36 · 56 % · +2.4. Walk-forward verdict (last 15 of each kind from earlier days): FOLLOW on 9, 18, 20,
23 Nov → 14 trades −49 pts; SIT OUT on the rest. No edge yet; shipped as an off-by-default OrderFlow toggle to collect.
Write-up's own reported results: 1.1 trades/day 55 % won +5.2 % avg (median +12.5 %); 1.6/day 31 % won +9 % avg,
median −22 % (lottery-shaped). "drop mid" shipped as a toggle; on 5 days it did not tighten the read (§18).

## §20 · 24 Nov — daily research run #1 (scheduled; scoring only, nothing in the app changed)
Data: lean files 5–24 Nov on trishula-state (11 valid days: 6 Nov mislabelled; 5 Nov to 15:42, 17 Nov to 13:48, 23 Nov to
15:17). Day zips: 12, 16, 18, 20 (prints from ~12:00 only), 23 (14:00 copy — no close copy that day), 24 Nov close.
Scripts: research/daily/2026-11-24/. Cost 0.5 pt per round trip everywhere. Random baseline = same-day drift × direction.
**24 Nov data problems:** the recorder restarted ~14:13 ET (close status: uptime 119 min, seed replay 14:13, rss 1,800 MB,
peak 2,144 MB, 117 memory thins, 40 errors, book layer skipped "memory 1,778 MB"). Prints 09:30–14:00 are replay-thin
(14–42 k/h vs 218–331 k/h after); the lean file holds the full day. state/calls/ does NOT exist on trishula-state → the
option-priced call log could not be scored. dt2_scorecard / signals_card are only written when the tab is open (only in
the 23 Nov 14:00 zip) → DT v2 and Signals were recomputed offline from prints + 1-min/5-min candles (no dsign dot; GEX
from the day's first chain OI) — close to, not identical with, the app.

a) LEAN (single-leg, 0DTE unless noted; 11 days; null = 200 time-shifted-flow runs)
   rule  total   /day  days up  trades  all-prints  null p50/p95   pctile  24 Nov (all prints)
   A    +198.4  +18.0   5/11      20      −10.0     −177 / +214     94 %   −14.3 (−31.4)
   B    −141.0  −12.8   6/11     117      −13.9     −196 / +142     59 %   +88.3 (+61.1)
   D     −60.1   −5.5   6/11      75       −5.7     −192 / +141     74 %   +10.7 (−74.2)
   E    −333.0  −30.3   5/11      90     −237.5       +9 / +431      3 %   −94.9 (−52.7)
   A halves +57.6 / −15.0 per day → still fails the 2nd-half test; A's total is still 5 Nov (+204). No rule has 15 days.
   E = D + 2-bar break confirm (src "per bar" ignores the window, so window 20 is inert). E is set by the user on 24 Nov:
   only 24 Nov is out of sample (−94.9). E sits at the 3rd percentile of shifted-flow nulls (worse than random flow).
   E neighbourhood (11-day totals; X rows × cooldown 5/7/10/12/15):
     X 0.100: +180 +81 +145 +28 +304 · 0.125: −215 −176 −14 +70 +141 · 0.150: −252 −394 −333 −275 −190
     X 0.175: −423 −515 −180 −155 −197 · 0.200: −660 −610 −590 −498 −542
   → no plateau at E; the surface slopes steadily to lower X (more trades). Not refitted. Rolling-window variants (win
   10–30, X 0.10–0.20, band + confirm) almost never fire (0–15 trades in 11 days), all ≤ 0.
b) DT tab (6 zip days; edge20 = fw20 − random same-direction; t on edge20, signals overlap so t is optimistic)
   DT v2 follow 20 sig, fw20 +2.6, edge20 +6.0, 63 % right, 4/6 days + · follow & GEX>0 9 sig (2 days) edge20 +11.0
   DT v2 initiation 89 sig, fw20 −2.7, edge20 −2.8, 43 % right, 0/6 days +  (S5 = same signal, same numbers)
   S1 middle/more 148, edge20 +2.7, edge30 +4.6, 5/6 days + (t 2.0) · S1 fewer 93, −0.2
   S3 fewer/middle/more all ≤ 0 · S4 middle 21 edge20 +6.2 (5/6) · S6 fewer/middle/more edge20 +2.6/+2.8/+2.8, 4–5/6
   S7 more 40, edge20 +3.6 (4/6) · S7 middle 1 signal.
   24 Nov: S1 middle +4.5 (22 sig), S6 middle +6.8 (9), initiation −2.8 (13), S3 more −5.7 (19).
c) ORDERFLOW
   Extremes (11 lean days): fade 18 · 39 % · −4.1 at 30 min; follow 37 · 54 % · +1.1; with sess filter: fade 15 · 40 %
   · −4.6, follow 19 · 58 % · +1.7. Walk-forward verdict (earlier days only): sess off 15 trades −94.7 pts, sess on 12
   trades −31.1. 24 Nov: one event, FOLLOW the 10:00 high → −45.6 (verdict FOLLOW with sess off, SIT OUT with sess on).
   Unusual (SPX 0DTE, single-leg, drop mid + drop crosses, tab defaults; SPX 30 min later in the flag's direction):
     new positions 54 · 52 % · +4.4 · edge +4.6 · 4/6 days · bursts 50 · 50 % · edge +0.8 (2/6) · paying up 35 · 46 %
     · edge −0.1 · big 35 (same orders as paying up on these days) −0.1. 24 Nov: bursts +7.3, new −6.5.
   ES / SPY options single-leg net delta $ (5-min) vs SPX (3 days): same bar corr ES +0.36 · SPY +0.32; next bar ES 0.00
   · SPY −0.27 (20 Nov −0.48, 23 Nov −0.34, 24 Nov +0.03).
d) SPX BB disconnect z (23 + 24 Nov, 21 episodes |z|>2, 30-min per-sign cooldown): width/straddle ratio reverts in ~15
   min — z>2: width −5.6 % vs straddle −1.9 % (ratio −3.7 pts); z<−2: width −10.0 % vs straddle −15.7 % (+5.7). Gone by
   30 / 60 min (|diff| ≤ 2). All-minute drift −9 % width / −8 % straddle per 15 min (theta). 2 days only.
e) NEW IDEAS (pre-registered 16:55 ET in research/daily/2026-11-24/prereg.txt before testing)
   N1 Lean opens only 10:00–14:59: A +198 → −54 (better 2/11 days), D −60 → −197 (5/11), E −333 → −331 (4/11). FAIL.
   N2 'new positions' flags agreeing with session lean: 29 flags edge +6.0 (3/6 days) vs disagreeing 25 flags +3.0
      (3/6). No clear difference. Not a rule.
   N3 Prior-close VIX < 20 (5 d) vs ≥ 20 (6 d): A +168 / +30 · B −68 / −73 · D +115 / −175 · E −74 / −259. Every lean
      rule did worse with VIX ≥ 20 (all the recent days); descriptive only, regime and calendar are confounded.
Verdict: nothing has 15 days; nothing to APPROVE. Keep counting: DT v2 follow (+6 edge, 4/6 d), S1 middle (5/6 d),
S6, unusual "new positions" (4/6 d), BB disconnect 15-min reversion. Consistently negative: DT initiation / S5 (0/6 d)
and extremes FADE.

## §21 · 25 Nov — Terrain: EVERY coded setting scored against Dan's 24 Nov charts (12:47 and 14:04 ET)
Method: Dan's two gamma panels (user screenshots) digitized to a signed intensity on price × time (median-filtered to
remove candles / lines; calibration checked visually). Our field rebuilt from the 24 Nov 14:00 copy (full tape) at the
same moments. 3,200 settings per picture = 4 sign sources (naive · signed all-prints · signed single-leg · opening seed)
× 5 expiry sets (0DTE · 0+1DTE · 0DTE+book .35 · 0DTE+book 1 · 0+1DTE+book .35) × 4 weightings × volume weight
.05/.25/1 × 2 field modes × 4 colour scales (Dan ±250 · Percentile 95 · Percentile 99 · StdDev) × power .4 / 1.
Scores: sign agreement where Dan's colour is clear (|v| > .15), whole field and right of "now"; Spearman rank of the
shading (shape, pockets / dark band). Scripts: research/terrain/.
• The app's CURRENT settings (signed single-leg · book .35 · OI+Vol · vw .05 · Dan ±250): one flat colour — the Dan
  ±250 cap saturates every cell (shape undefined). 180 of 3,200 settings are fully saturated (Dan ±250 92, StdDev 88).
• BEST on both pictures: naive sign · 0DTE + long-dated book .35 (or 1.0) · "Vol else OI (legacy)" · volume weight .25 ·
  Aggregate · Percentile 95 (or 99): sign agreement 95 % / 92 % (86 % right of now), shape rho .81 / .77 — reproduces
  the green pocket appearing top-right and growing toward spot by 14:04 (picture: research/terrain render).
• Sign source: naive beats every signed version (best rho .77 vs .64–.67). Per-strike field mode is worse (.57).
  Colour scale doesn't change the sign; it decides whether pockets / blobs are visible — Dan ±250 and StdDev often
  flatten the whole picture, Percentile 95/99 keep them.
• Two pictures on ONE day: a fit, not proof. Score the same settings on the next screenshots before changing defaults.
Raw-data tests (pre-registered research/terrain/prereg.txt), 32 checkpoints every 30 min on 5 days with snapshots:
  H1 γ at spot → next-60-min range: rho +.28 (p .12), within-day +.09 → no. (Best setting is red at spot 31/32 times.)
  H2 magnet to the nearest zero boundary within 60 min: price moved TOWARD it only 29 % (n 14; control 33 %, n 9) →
     no magnet; if anything away — too few cases to call. Keep counting.

## §22 — 25 Nov: Terrain shape vs Dan 10:22 · max/min lines as reversal points (H3) · order flow by type · unusual flags no-repaint

**Terrain vs Dan's 10:22 gamma chart (today, 12:00 copy, 400 settings, research/terrain/sweep1125.py).** Dan: field red
everywhere (−γ), local-MIN (cyan) line at spot: 6991 at 10:45 → 6981 at 12:00–12:37 → 6998 at 13:53 → 7017 at 15:08 →
7001 at 15:45; zero blobs at ~7085–7110 from ~13:00 and ~6960–6990 late.
- Current default (naive · 0DTE+book .35 · Vol-else-OI vw .25 · Aggregate · P95): sign 100 % but shape rho 0.10, min
  line at 6947–6955 (≈ 36 pts below his), on only 33 % of columns. Yesterday's best does NOT hold today.
- Best shape: signed single-leg · 0DTE+book .35 · OI (opening book) · Aggregate — rho 0.42, sign 100 %, min line within
  ~10 pts on 58 % of columns. Best line match (Aggregate): opening-book sign · 0DTE+book .35 · OI+Volume vw .05 — line
  within 6 pts on 100 % of columns but rho 0.21. Per-strike fields put the min line on the 7000 strike (6–7 pts) but
  shape rho ≤ 0.30. Note: in the naive field the book weight does nothing (naive ignores dsign) → book .35 = book 1.
- Verdict: the best setting moves day to day (24 Nov naive, 25 Nov signed single-leg / opening book) → no default change;
  tracked daily by shape AND line location.
- Pockets overlay (red core + cavity) covered the whole field on a one-sided day → v0.44.0 turns it off by default.

**H3 max/min lines as reversal points (pre-registered 10:40, research/mm/prereg.txt).** In-sample 12–24 Nov: gamma lines
sit 55–73 pts from spot (median), 11 touches in 6 days, 4 after dedupe — too few; Delta Change: 8 lines, 0 touches;
Charm: 19 MIN touches, 8 after dedupe, 1 reversal vs 45 % for flat levels (3 days). Out of sample 25 Nov (to 12:00):
gamma 0 touches (lines ~72 pts away), delta none, charm 1 touch → reversal. No verdict; scored daily.

**Order flow by type (6 days, research/unusual/uo*.py; single-leg 0DTE, orders = same contract/side/second; SPX 10/20/30
min in the order's direction vs all orders that day in that direction; day bootstrap).** Biggest orders (1 in 10,000 for
the half-hour, prior days' cut-off): −3.3 pts @20, 0/5 days. PM bought calls −3.2 (1/6); PM sold calls +2.7 (5/6, 63 %);
AM bought puts −2.3 (2/5); AM sold puts +2.1 (3/5); AM bought calls +1.0 (noise; zero's 56–58 % not seen: 42 %).
"Paying up" at-or-through = 78–85 % of all orders (no filter). SPX prints are all exchange C → no cross-exchange sweeps
(SPY tape needed). ~40 comparisons on 6 days → expect 1–2 lucky ones. Pre-registered for out-of-sample scoring from 25
Nov: H4 fade biggest orders, H5 PM sold calls follow, H6 AM bought puts fade (20 min).
CAVEAT: with the app's exact v0.44.0 definition (single-leg, crosses dropped, implied delta) big orders on the 3
scorable days were +0.3 / +20.5 / +0.5 — the "contrarian" reading is not robust to definition.

**Unusual flags repainted (user 11:40).** Top-N of the day so far: running top-10 puts 65–78 % of flags in the first
half hour (51/77, 59/112, 93/119, 52/78) — causal but blind later; whole-day top-N repaints. Fix (v0.44.0, APPROVE
12:03): flags vs previous sessions' same-half-hour cut-offs (1 in N), baseline files per market/day, track record per
flag, no-repaint test. 1 in 10,000 → 10–43 flags/day spread 10:00–15:00 (walk-forward on 18/23/24 Nov).

## §23 · 25 Nov — daily research run #2 (scheduled; scoring only, nothing in the app changed)
Data: lean files 5–25 Nov on trishula-state (12 valid days; 25 Nov to 14:33). Day zips 12, 16, 18, 20, 23 (14:00), 24, 25
(14:00). Scripts + pre-registration: research/daily/2026-11-25/ (prereg.txt written 16:50 ET before any new test ran).
App code scored = origin/main v0.44.0. Cost 0.5 pt per round trip. "Random" = same-day drift × direction.
**25 Nov data problem:** no 15:30 and no close copy. The app stopped between 14:34 (last lean save, 304 RTH min) and
14:49 (next save never came) and did not come back. 14:00 status looked healthy: v0.43.0, started 08:42, uptime 318 min,
1.32 M prints, rss 1,488 MB (peak 1,668), 14 memory thins, 14 errors, book subscribed. The cause isn't recorded anywhere
we can read. Memory is the likeliest suspect (it was still rising, and 24 Nov restarted at ~1.8 GB), but that's a guess.
Use the 14:00 zip for 25 Nov. SPX closed 7182.78 (Yahoo), inside the 6970–7199 range already set by 14:33.
state/calls/ still does not exist, so the option-priced call log can't be scored. state/bb_history.json keeps only the
last 2 sessions (23 Nov is already gone), so the SPX BB research needs a daily archive copy.

a) LEAN (single-leg 0DTE; 12 days; null = 200 time-shifted-flow runs; 25 Nov marked at 14:33 ≈ the close)
   rule  total   days up  trades  all-prints  null p50/p95   pctile  halves (5–16 / 17–25)   25 Nov
   A    +367.4    6/12      21      −10.0     −131 / +379     94 %    +247 / +120              +169.0 (1 trade: long 11:54 7015)
   B    −213.7    6/12     127     +169.2     −162 / +335     45 %     −40 / −174               −72.7
   D     +37.5    7/12      82     +164.2     −396 / +60      93 %     +91 / −54                +97.6
   E    −312.3    6/12      98     −102.4      −50 / +381     16 %     −47 / −265               +20.7
   A is now positive in both halves, and all-prints is worse. It still fails on day count (12 < 15) and on the null test
   (94th percentile, needs > 95th). Two days carry it: 5 Nov +204 and 25 Nov +169, which is 1 trade each. Without its best day
   A is +163. Not passed, but A is the only rule close to the bar.
   E neighbourhood (12-day totals | days up), X rows × cooldown 5/10/15/20:
     X 0.05: −77|5 +80|7 +45|6 +328|7 · 0.075: +48|7 +407|6 +222|8 +321|6 · 0.10: +175|7 +254|7 +426|9 +407|9
     X 0.125 (cool 5/7/10/12/15): −72 −59 +73 +45 +97 · 0.15: −206 −373 −312 −255 −153 · 0.175/0.20: all ≤ −290
   → E (X .15, cool 10) sits in a valley. The only positive area is a broad one at X 0.075–0.10 × cooldown 10–20 (6–9 of
   12 days up), so it's a plateau, not a spike, but it's in-sample. Not refitted. Pre-registered as F1 = E with X 0.10 and
   cooldown 15, scored forward from 26 Nov. Rolling-window lean variants almost never trade (0–15 trades in 12 days).
   M1 two-sided bars ("money" state = sign of 15-bar Σ(buyers − sellers); flip = new state, ≥10 min apart, 09:45–15:29):
     159 flips · 51 % right · edge vs drift +0.45 / −0.07 / +0.01 pts at 10/20/30 min · 6/12 days + at 20 → NO EDGE (FAIL).
     Random times with the same up/down mix: −0.13 / 0.00 / +0.03.
   M2 opening 5-min money vs gap → SPX 09:35–10:35: sign of the money was right on 11/12 days (+36 pts/day avg). It was right
     with the gap 7/8 and against the gap 4/4. Post-hoc check: 3/10/15-min windows give 58/58/50 % and the SPX first-5-min move
     alone gives 67 %. So the 5-min/60-min version is a SPIKE, not a plateau. It is kept as pre-registered (F2) and scored
     forward only.
b) DT tab (7 zip days, recomputed offline; edge20 = fw20 − random; signals overlap so t is optimistic)
   DT v2 follow 24 sig · fw20 +2.5 · edge20 +6.0 · 59 % · 5/7 days + · follow & GEX>0 9 sig (2 d) edge20 +11.0
   DT v2 initiation 94 · edge20 −2.4 · 1/7 days + (S5 identical) → consistently negative
   S1 middle/more 166 · edge20 +3.7 · edge30 +5.4 · 6/7 days + (t 2.6) · S1 fewer 105 +1.5 (4/7)
   S4 middle 25 · +6.2 · 6/7 · S6 fewer 77 +2.4 (6/7) · S6 middle/more +1.4 (4/7) · S7 more 40 +3.6 (4/6) · S3 all ≤ 0.
   25 Nov: S1 middle +11.3 (18 sig), follow +5.9 (4), initiation +4.9 (5; first positive day), S3 more −18.7, S6 middle −13.4.
c) ORDERFLOW
   Extremes (12 lean days): fade 19 · 37 % · −5.0 @30 · follow 41 · 56 % · +2.5 (sess on: 23 · 61 % · +4.2, 4/9 days).
     Walk-forward verdict (earlier days only): sess off 15 trades −94.7, sess on 12 trades −31.1. 25 Nov verdict SIT OUT
     (both); the 4 follow events would have made +63 (sess on).
   Unusual flags, v0.44.0 code (seed + state baselines, cuts from PREVIOUS sessions only; big / pay / burst exist from
   20 Nov, the 4th session). SPX 20 min later × flag direction minus all single-leg orders that day in that direction:
     new positions 7 days · 378 flags · +2.2 pooled · 7/7 days + (drop mid ON: 299 · +2.5 · 7/7) ← steadiest result so far
     big orders    4 days · 56 · +7.0 · 2/4 days (drop crosses on: 3/4; drop mid on: 47 · +9.1 · 3/4)
     paying up     3 days · 31 · +9.6 · 2/3 (drop mid on 3/3)
     bursts        4 days · ~240 · −0.6 · 1/4 → no
     drop crosses barely changes anything. Drop mid helps big/new a little (fewer flags, higher edge).
     25 Nov (default settings): big 40 · +5.1 (app's own stored score +4.1) · new 25 · +3.8 (app +3.2) · pay 4 · +22.5 · burst 3 · +0.8.
   Pre-registered 25 Nov, OUT OF SAMPLE day 1 (25 Nov) — order definitions as research/unusual/uo.py, 20 min:
     H4 fade biggest orders: in-sample +2.4 (5/5 d) → OOS −10.4 (12 orders) ✗
     H5 PM sold calls ≥20 follow: in-sample +2.4 (6/6) → OOS −3.0 (1,570 orders) ✗
     H6 AM bought puts ≥20 fade: in-sample +2.8 (4/5) → OOS −5.0 ✗
     AM bought calls ≥20 follow: in-sample +0.5 (2/5) → OOS −3.6 ✗
     All four failed on day 1. Note H4 (FADE big) and the app's big flag (FOLLOW, +5.1 today) contradict each other. The
     sign of "big orders" depends on the definition (as §22 warned).
   Random-entry cost baseline (1DTE, 1 strike ITM, bought at the ask, sold at the bid 30 min later, random side and time,
     910 entries / 7 days): −0.50 pts per contract (median −1.10), 45 % winners, entry spread 0.37. The call log must beat
     −0.5/trade. Not scorable today (no state/calls).
   N5 SPY "sweep" proxy (the SPY tape has no exchange field: ≥3 prints, ≥2 prices, ≥50 lots in one second): 4 days,
     edge −1.6 pooled, 0/4 days + → FAIL. A true multi-exchange sweep test needs the exchange code on x_spy_prints.
   ES / SPY single-leg net delta $ (5-min) vs SPX, 4 days: same-bar corr ES +0.33 · SPY +0.42 (25 Nov +0.71); next bar
     ES 0.00 · SPY −0.19 (25 Nov +0.02). Same-bar only, no lead.
d) SPX BB disconnect z (only 24 + 25 Nov are left in the file; 19 episodes): z>2 width −4.7 % vs straddle −4.3 % at 15 min;
   z<−2 −10.7 % vs −11.1 %. The 15-min reversion seen on 23–24 Nov is gone. On 25 Nov it ran the wrong way (z>2: width −3.5
   vs straddle −6.8). No edge.
e) TERRAIN
   (i) No VolSignals/Dan screenshots reach this scheduled run (they are chat attachments), so the shape score was skipped
       today. Last scores: 24 Nov best = naive, 25 Nov 10:22 best = signed single-leg / opening book. Still no stable winner.
   (ii) H1 γ at spot vs next-60-min range (34 checkpoints, 6 days with a 15:00 cut-off): current default rho +0.39 (p .02),
       but within-day rho +0.08. The pooled correlation is day-level, and the setting is red 31/34 times, so H1 is NO.
       H2 magnet to the nearest zero boundary: 38 % toward (n 16; control 25 %, n 8) → no magnet, if anything away.
       H3 max/min lines (app defaults, 7 days incl. 25 Nov out of sample): Gamma 8 resolved touches (A MIN 4: 50 % vs null
       38 %; B MAX 25 Nov 4: 75 % vs 68 %) · Delta Change 0 resolved touches · Charm B MIN 9: 22 % reversal vs null 39 %
       (1/4 days) → no edge, Charm lines if anything break. Too few touches for a verdict on Gamma.
f) NEW IDEAS (pre-registered 16:50 ET): M1 FAIL · M2 11/12 but a spike (forward only) · N4 morning lean (09:30–11:59 Σ)
   → 12:00–15:30 direction 9/12 days (75 %), descriptive · N5 FAIL · N6 first-hour break: follow when the lean agrees /
   fade when it disagrees = +17 pts on 11 events vs ALWAYS follow +125. Fading the "disagreeing" breaks lost −55, so the lean
   filter hurts → FAIL.
Verdict: nothing has 15 days, so nothing to APPROVE. Closest to the bar: lean A (12 days, both halves +, 94th pct), unusual
"new positions" (7/7 days +), S1 middle (6/7), S4 middle (6/7), DT v2 follow (5/7). Consistently negative: DT initiation /
S5 (1/7), extremes FADE, Charm lines as reversals, SPY sweep proxy. Forward-only candidates: F1 (E at X .10 / cool 15), F2 (M2).

## §24 · 26 Nov (Thanksgiving) — daily research run #3 (scheduled; scoring only, nothing in the app changed)
**No session today.** US cash markets were closed for Thanksgiving, so there's no data-2026-11-26 release and no new lean file.
25 Nov is still only on the 14:00 copy (no 15:30 or close copy was ever shipped; see §23). The cumulative numbers in §23
therefore stand. All of them were re-run today from scratch on origin/main v0.44.0 with the same scripts
(research/daily/2026-11-26/) and reproduced exactly: lean A/B/D/E, E grid, extremes, unusual v44, H4–H6, DT/Signals, M1, M2, N4–N6.
The forward-only candidates (F1, F2, and H4–H6 out of sample) get no new day. Their next scoring is Fri 27 Nov (half day, 13:00 close).
**New today: the SPX BB history is recoverable.** state/bb_history.json only keeps a few expiries, but the app commits it
every minute, so the trishula-state git history has every version (8,750 commits since 16 Nov 12:14). bbarch.py rebuilds
the longest series and straddle per expiry. Archive = research/daily/2026-11-26/bb_archive.json: expiries 16–25 Nov plus
27/30 Nov overnight. RTH coverage: 17, 18, 19, 23, 24, 25 Nov full; 20 Nov to 15:11; 16 Nov series without straddle quotes.
Future runs should append to this archive instead of relying on the live file. Side note: the BB writer committed
~1,400–2,000 times a day, including overnight and into Thanksgiving morning (last commit 05:17 ET). That's a lot of churn on the
state branch, but it is harmless for research.
Data check (Yahoo ^GSPC): the lean-file SPX closes match: 20 Nov 6918 (Yahoo 6910.39), 23 Nov open 7227.41 = +317 gap.
That gap is real.
d) SPX BB disconnect z, now on 7 sessions (17–25 Nov, 65 episodes, |z|>2 with a 30-min cooldown per sign; x = width %chg minus
   straddle %chg, e = x minus that day's all-minute baseline):
     z>+2 (width rich vs straddle): e15 −2.2 (2/7 days +) · e30 −0.1 (3/7) · e60 −3.9 (1/7) → width under-performs at 60 min 6/7 days
     z<−2 (width cheap):            e15 +4.0 (5/7) · e30 +1.4 (4/7) · e60 +3.8 (7/7 days +)
   So there's reversion at 60 min on both sides, 7/7 and 6/7 days. Caveat: the width is the distance between the 0.05-bid
   strikes (5-pt steps), a noisy, discrete ratio, so some reversion after a 2-sigma print is mechanical. It isn't directly
   tradable as measured. Descriptive; needs 15 sessions. 30 min shows nothing (±1).
f) NEW IDEAS (pre-registered 16:52 ET in research/daily/2026-11-26/prereg.txt, before running; new3.py):
   N7 last-hour flow (0DTE single-leg 15:00–15:29) → SPX 15:30–15:59: 8 days, right 3/8, −5.6 pts/day after cost
      (edge vs drift −4.2) → FAIL.
   N8 short ATM 0DTE straddle at the app's own quote, held to the close (−0.5): 6 days. 10:00 entry −5.8/day (4/6 +; one −143
      day, 19 Nov) · 12:00 −6.5 (3/6) · 14:00 +11.3/day (4/6, +68 total). Read: no variance premium in the morning quotes in this
      fast tape (19/20/25 Nov had big trend days). The 14:00 entry was positive, but that's 6 days and a fat-tailed P&L.
      Descriptive.
   N9 opening gap fade (|gap| ≥ 5, 09:35 → 10:30): 6 days (consecutive sessions only), fade right 3/6, −98.5 total; following
      the gap +92.5 instead, but that's almost all 23 Nov (+97 after the +317 gap) → FAIL as a fade. No claim for follow (1 day carries it).
Verdict: unchanged. Nothing has 15 days, so nothing to APPROVE. Closest: lean A (12 days, 94th pct), unusual "new positions"
(7/7 days + at 20 min), S1 middle / S4 middle (6/7), DT v2 follow (5/7), BB-z 60-min reversion (7/7 / 6/7, descriptive).
Still missing: state/calls/ (the option-priced call log can't be scored), no VolSignals/Dan screenshots reach the
scheduled run (Terrain shape not scored), no exchange code on x_spy_prints (no true sweep test).

## §25 · 27 Nov (half day, 13:00 close) — daily research run #4 (scheduled; scoring only, nothing in the app changed)
**Data problem: the app recorded nothing today.** No data-2026-11-27 release (no 12:00 / close copy), no state/lean/2026-11-27.json,
no unusual/2026-11-27_*.json, and no trishula-state commit at all after 26 Nov 05:17 ET (the BB writer, which commits every
minute while the app runs, stopped then). So the app has been down or asleep since Thanksgiving morning and missed the whole
Friday session. There is no status.json to read for today, so the cause can't be confirmed. Likeliest guess: nobody opened it
over the holiday and the host put it to sleep; it was not a memory restart (no zip at all). **Open it before Monday 09:30.**
The market did trade: Yahoo ^GSPC open 7262.61 (+79.8 gap over 25 Nov's 7182.78), low 7211.46 (10:05), close 7297.49 (+1.6 %).
Consequence: F1, F2 and the out-of-sample H4–H6 get no day 2. Every cumulative number in §23 (lean, DT/Signals, extremes,
unusual, H4–H6) and §24 (SPX BB) stands unchanged. lean2.py was re-run on origin/main v0.44.0 as a sanity check and
reproduced the §23 E grid exactly. Scripts, pre-registration and outputs: research/daily/2026-11-27/ (prereg.txt written
16:49 ET before N10–N12 / TG were run). All of today's work is IN-SAMPLE on the 7 zip days / 12 lean days.

Price-only proxies for today (Yahoo 5-min bars, not the app's feed, so they're not added to any cumulative):
  N9 gap fade (09:35 → 10:30): +79.8 gap, short 7247.6 → 7245.2 = +2.0 after cost (fade right, barely). The 09:30–10:05 drop to
  7211 was the fade; the rest of the day followed the gap.
  N11 ORB30 (below): break up at 10:45 (5-min close 7271.8 > OR high 7271.4) → 11:45 7278.2 = +6.0 after cost.

e) TERRAIN — TG, full coded grid on raw data (pre-registered). Gamma field, 400 configs = sign source (naive / signed all /
   single-leg / opening) × expiry set (0DTE, 0+1DTE, 0DTE+book.35, 0DTE+book1, 0+1DTE+book.35) × 4 weightings × volume weight
   (.05/.25/1 where volume enters) × Aggregate / Per-strike. Colour scale, power and pockets are monotone display transforms, so
   they can't move the field's sign or the zero boundary and are not separate configs here. Hourly checkpoints 10:00–15:00.
   **Coverage is the bottleneck:** chain snapshots exist only from 15:30 on 20 Nov and from 14:00 on 24 Nov (restarts), and 12 Nov
   has no book.parquet. So it's 15–18 checkpoints per config on 4–6 days.
   H1' (within-day rho, field at spot vs next-60-min range; prediction < 0): rho runs −0.38 … +0.44 across configs (median +0.06).
     The best is signed all · 0DTE+book1 · Aggregate at −0.38, but the max-null (same 400 configs, outcome shuffled within day,
     200×) puts the 5th percentile of the best config at −0.63. So the best config is well inside noise → **NO**.
   H2' (move toward the nearest zero boundary): only 0–5 checkpoints per config have a boundary within ±60 pts at all, so the
     100 % rates are 1–2 events. The max-null 95th pct is also 100 % → **no information**.
   Descriptive: Aggregate mode reads red (−γ) at spot 80 % of the time vs Per-strike 40 %. Naive is red 73 %, signed / opening 22–40 %.
     The sign at spot depends more on the setting than on the market. The current default (naive · 0DTE+book.35 · Vol-else-OI .25 ·
     Aggregate) has rho +0.19, i.e. the wrong way.
   (i) Shape vs Dan: no screenshots reach the scheduled run → skipped. H3 (max/min lines): no new day.
   Verdict: there is still no Terrain setting with evidence on raw data. A fair test needs full-day chain snapshots on ≥15 days.

f) NEW IDEAS (pre-registered 16:49 ET)
   N10 robustness of unusual "new positions" (v0.44.0 defaults, walk-forward cut-offs, edge vs that day's same-direction orders):
       h10 n 376 · +0.47 pooled · 4/7 days + │ h20 n 374 · +2.37 · 7/7 │ h30 n 361 · +2.23 · 6/7
       h20 AM (<12:00) 175 · +3.49 · 5/6 days │ PM 199 · +1.40 · 6/6
       leave-one-day-out pooled edge at 20: +2.21 … +2.63 (no single day carries it)
       Per day h20: 12 Nov +0.5 · 16 +3.3 · 18 +1.0 · 20 +2.3 · 23 +2.9 · 24 +2.9 · 25 +3.8
       → **PASS** on the pre-registered robustness rule (in-sample). Caveats: flags overlap in time (the t-stats would be
       optimistic, so none are quoted); it's 7 days, not 15; the 10-min edge is small, so the effect builds over 20–30 min.
       It's an SPX-point edge, not an option P&L: through options it still has to beat the −0.5/contract random-entry cost.
   N11 ORB30 price-only yardstick (first 1-min close outside the 09:30–09:59 range, 10:00–12:59, hold 60 min): 12 lean days,
       traded 12/12, right 58 %, +5.6/day, +67 total, but edge vs drift −1.4 and 7/12 days + → no edge. That's the bar: a flow
       rule that can't beat ≈ +5.6/day raw / −1.4 vs drift isn't adding anything over price.
   N12 0DTE GEX sign (naive, app's T.gamma_exposure_minis) → lag-1 autocorr of 5-min SPX returns next 30 min: +GEX 11 windows
       (2 days) +0.10 · −GEX 25 windows (5 days) +0.09. Only 12 Nov had both regimes. The regime is nearly constant within a day
       → **no difference, untestable on this data** (FAIL as stated).

Verdict: nothing has 15 days, so nothing to APPROVE. The leading candidate is now firmer: unusual **new positions** passed its
pre-registered robustness test (h20/h30 +, AM and PM +, every leave-one-day-out +). Next to it: lean A (12 days, 94th pct),
S1 middle / S4 middle (6/7), DT v2 follow (5/7). Missed day: 27 Nov. Next forward scoring is Mon 30 Nov, if the app is running.

## §26 · 30 Nov — daily research run #5 (scheduled; scoring only, nothing in the app changed)
**Data: 15:30 copy only. The recorder died again between 15:31 and 15:46 ET.** Shipped: 12:00, 14:00, 15:30 (56.7 MB). There's no
close copy, and no unusual/2026-11-30_*.json baseline (it's written after the close). The last lean save was at 15:31 (362 RTH min).
The standalone SPX BB writer kept committing until after 16:45, so only the TRISHULA recorder stopped. 15:30 status: v0.44.0,
started ~06:39 ET (uptime 531 min), 1.52 M prints, **rss 1,517 MB, peak 1,899 MB, mem_thins 153 (11 at 14:00)**, 40 errors,
auto_recovered 0. This is the same pattern as 25 Nov (died 14:34–14:49 at ~1.3 M prints, peak 1,668) and 24 Nov (restart at
~1.8 GB). The memory thinning ran ~14× more often between 14:00 and 15:30 and then the process vanished. I read it as a
memory ceiling at roughly 1.3–1.5 M prints / ~1.9 GB peak. That's still an inference: no crash record is readable from here.
Effect on research: every day with > ~1.3 M prints loses its last 30–90 min (25 Nov, 30 Nov), and the unusual baseline for
that day is never written, so tomorrow's cut-offs use one session fewer. **Suggested fix to test (needs APPROVE; no code was
touched):** make the 15:30 ship also write unusual/<day>_<mkt>.json, and/or ship a 15:00 copy, until the memory ceiling is fixed.
Market (Yahoo ^GSPC): open 7328.27 (+30.8 gap over 27 Nov's 7297.49), low 7304.94, high 7372.70, close 7344.73.
Scripts, pre-registration and outputs: research/daily/2026-11-30/ (prereg.txt written 16:51 ET, before N13–N15 were run).
App code scored = origin/main v0.44.0. Cost 0.5 pt per round trip. Days now: lean 13 (5 Nov – 30 Nov), zips 8.
state/calls/ still doesn't exist, so the option-priced call log can't be scored (4th run in a row).

a) LEAN (single-leg 0DTE, 13 days, null = 200 time-shifted-flow runs; 30 Nov to 15:31)
   rule  total   days up  trades  all-prints  null p50/p95  pctile   30 Nov
   A    +335.6    6/13      23      −41.9     −57 / +406     91 %    −31.9 (2 trades)
   B    −177.0    7/13     133     +199.9    −218 / +174     55 %    +36.7
   D     +34.1    7/13      89     +138.2    −343 / +18      96 %     −3.5
   E    −343.7    6/13     107     −113.4     −91 / +378     18 %    −31.4 (9 trades)
   A slipped from the 94th to the 91st percentile, and its 13-day total is still carried by 5 Nov and 25 Nov (1 trade each).
   D is now above its null's 95th percentile, but that's because the null is very negative (89 trades × cost). The rule
   itself is +34 over 13 days with 7/13 up, so it isn't worth trading.
   E neighbourhood (13-day totals), X × cooldown 5/7/10/12/15:
     X .10: +49 −2 +183 +9 +377 · .125: −138 −111 +11 −26 +30 · .15: −243 −385 −344 −303 −193 · .175: ≤ −408 · .20: ≤ −271
   The ridge is still X 0.10 (it was +426 at cool 15 on 12 days). The default E (X .15 / cool 10) is still in the valley.
   **F1 (E at X .10 / cool 15), forward day 1: −49.7** (4 trades, all losers: long 09:35, short 12:30, long 12:53, short 14:46).
   Rolling-window lean variants still barely trade (0–17 trades in 13 days, all ≤ 0).
   M1 money-state flips: 172 flips · edge vs drift +0.31 / −0.27 / +0.01 at 10/20/30 · 6/13 days + → still NO EDGE.
   **F2 (M2, forward day 1): right.** Money −1 against a +30.8 gap; SPX 09:35→10:35 −24.0. Cumulative 12/13 (92 %), including
   in-sample. It's 1/1 out of sample; it needs many more forward days.
   N4 morning lean → afternoon: 10/13 (77 %). 30 Nov: AM +2,869 → PM +18.4, right. Descriptive.
b) DT tab (8 zip days, recomputed offline; edge20 = fw20 − same-day random; signals overlap, so t is optimistic)
   DT v2 follow 24 sig · edge20 +6.0 · 5/7 days + (no follow signal fired on 30 Nov) · follow & GEX>0 still 9 sig on 2 days
   DT v2 initiation 109 · edge20 −2.5 · 1/8 days + (30 Nov −3.6, 15 sig) → consistently negative, now 8 days
   S1 middle/more 187 · edge20 +3.8 · edge30 +5.2 · **7/8 days +** (30 Nov +4.1, 21 sig) · S1 fewer +1.7 (5/8)
   S4 middle 25 · +6.2 · 6/7 (no S4 middle today) · S6 fewer 83 · +2.8 · 7/8 · S6 middle +2.2 (5/8) · S7 more 53 · +4.8 · 5/7
   S3 and S5 are ≤ 0 everywhere (S5 = initiation, 1/8).
c) ORDERFLOW
   Extremes: fade 19 · 37 % · −5.0 @30 (2/7 days +); follow 46 · 54 % · +2.0 (sess on: 28 · 57 % · +2.9, 4/10 days).
     Walk-forward verdict: 30 Nov sess-on said FOLLOW: 5 events, −14.4. Cumulative WF: sess off 15 trades −94.7, sess on 17 −45.5.
   Unusual flags, v0.44.0 code (cut-offs from PREVIOUS sessions only), SPX 20 min, edge vs same-day same-direction orders:
     new positions  8 days · 419 flags · +2.10 pooled · 7/8 days + (drop mid ON: 334 · +2.34 · **8/8 days +**)
                    30 Nov: 45 flags · −0.16 (first negative day; drop mid ON +1.0)
     big orders     5 days · 152 · +2.54 · 4/5 (drop mid on 134 · +3.45 · 4/5). 30 Nov: 98 flags, +0.2. The previous high was
                    40 (25 Nov). The likely reason is that the cut-offs fell back on thin baselines (25 Nov's 14:00-only session), but
                    I haven't checked that.
     paying up      4 days · 38 · +7.3 · 2/4 (30 Nov 7 · −3.2) · bursts 5 days · −0.6 · 2/5 → no
   N10 robustness re-run with day 8: h10 +0.33 (4/8) · h20 +2.10 (7/8) · h30 +1.87 (6/8) · AM +2.77 (5/7) · PM +1.38 (6/7) ·
     leave-one-day-out +1.91 … +2.37. Still passes, but today was flat.
   Pre-registered 25 Nov, OUT OF SAMPLE, now 2 days (25 + 30 Nov), 20 min, + = the rule made money:
     H4 fade biggest orders     in-sample +2.39 (5/5) → OOS −5.78 (84 orders, 0/2 days) ✗✗
     H5 PM sold calls follow    in-sample +2.39 (6/6) → OOS −1.41 (3,841, 1/2: 30 Nov +) ✗
     H6 AM bought puts fade     in-sample +2.79 (4/5) → OOS −1.44 (1,850, 1/2: 30 Nov +) ✗
     AM bought calls follow     in-sample +0.45 (2/5) → OOS −2.27 (2,783, 0/2) ✗✗
     None holds out of sample. H4 is the clearest failure.
   Random-entry cost baseline (1DTE 1-ITM, ask in / bid out 30 min later), 8 days · 1,060 entries: −0.58 pts/contract
     (median −1.05), win 44 %, spread 0.35. 30 Nov −1.06. That's the bar the call log has to beat.
   N5 SPY sweep proxy: 5 days · −1.40 pooled · 0/5 → FAIL confirmed. The SPY tape still has no exchange field, so a true
     multi-exchange sweep test is impossible.
   ES / SPY net delta $ (5-min) vs SPX: same-bar corr ES +0.21 · SPY +0.44 (30 Nov: ES −0.26, SPY +0.56); next bar ES −0.01 ·
     SPY −0.22. Same-bar only; if anything SPY flow mean-reverts next bar.
d) SPX BB disconnect z: the archive is extended to 30 Nov (bb_archive.json, now 17–25 + 30 Nov RTH, 8 sessions, 81 episodes)
   z<−2 (width cheap): e15 +4.5 (6/8 days +) · e30 +1.9 (5/8) · **e60 +3.5 (8/8 days +)**
   z>+2 (width rich):  e15 −1.6 (3/8) · e30 +0.1 (4/8) · e60 −3.2 (2/8 +, i.e. reverts 6/8)
   30 Nov: 13 episodes, e60 −side +2.0 (held), +side +0.7 (didn't). The 60-min reversion on the cheap side has now held 8/8
   sessions. The same caveat stands: the width is a discrete 5-pt-step ratio, so part of it is mechanical. Descriptive only;
   it needs 15 sessions and a tradable version (the straddle itself, not the width).
e) TERRAIN
   (i) No VolSignals/Dan screenshots reach this scheduled run (they're chat attachments), so the shape score is skipped again.
   (ii) H3 max/min lines (app defaults, now 8 days incl. 30 Nov):
        Gamma: no new resolved touch on 30 Nov, so it's still 8 (A MIN 4: 50 % vs null 38 %; B MAX 4: 75 % vs 68 %) → too few
        Delta Change: 0 resolved touches (8 days) → the lines never get touched
        Charm B MIN: 15 touches · 47 % reversal vs null 53 % · 2/5 days (30 Nov: 6 touches, 83 % vs 75 %) → no edge
   TG (the same 400-config Gamma grid as §25, re-run with 30 Nov). 30 Nov is the first day with chain snapshots all day, so
       there are now 20–23 checkpoints per config on 5–7 days (18 before). H1' within-day rho, field at spot vs next-60-min range:
       min −0.27, median +0.03, max +0.53. The best is opening · 0DTE+book.35 · Vol-else-OI .25 · Aggregate at −0.27. §25's best
       (signed all · 0DTE+book1 · Aggregate, −0.38) weakened to −0.25. Max-null 5th percentile −0.53 → **NO**, and the best
       setting doesn't stay the best from run to run.
       Current default (naive · 0DTE+book.35 · Vol-else-OI .25 · Aggregate): rho +0.03, toward-zero 56 % (n 9), red at spot 85 %.
       H2' toward the nearest zero: per-config n is still 1–10, and the max-null 95th pct is 100 % → no information.
       By sign source (median rho): naive +0.06 · opening −0.08 · signed all +0.20 · single-leg +0.17. Aggregate −0.07 vs
       Per-strike +0.21. "Opening + Aggregate" is the only family that leans the predicted way, and it's inside noise.
f) NEW IDEAS (pre-registered 16:51 ET in prereg.txt before running; n13.py, n14.py, n15.py)
   N13 clusters of new-position flags (3 same-direction in 10 min, 20-min re-entry lock): 44 clusters · +1.75 pooled · 6/8 days +,
     vs single flags +2.10 on the same days → **FAIL** (clustering doesn't add; per day −4.6 … +10.1, noisier).
   N14 SPX vs SPY 0DTE flow divergence → follow SPY: 49 events · −1.35 pts · edge −1.22 · right 41 % · 2/4 days (SPY tape only
     exists for 23/24/25/30 Nov with usable overlap) → **FAIL**. The mirror (follow SPX flow) is +1.2, but on 2/4 days, so no lead.
   N15 0DTE max-OI pin, 14:00 → 15:30: only 4 days usable (20/24 Nov have no 14:00 snapshot; 23/25 Nov have no SPX at 15:30).
     Pin 1/4 · mean shrink −2.5 pts; mirror strike 1/4 · −11.2 → **FAIL** (no pin; 30 Nov K 7300 with 15.8k OI, SPX stayed ~50 above).
Verdict: nothing has 15 days, so nothing to APPROVE. Standing after day 8: unusual **new positions** (7/8 days +, 8/8 with
drop mid ON; 30 Nov was flat), S1 middle (7/8), S6 fewer (7/8), SPX BB cheap-width 60-min reversion (8/8, descriptive),
lean A (13 days, 91st pct, slipping). Failed or negative: DT initiation / S5 (1/8), extremes fade, H4–H6 out of sample, N13–N15,
SPY sweep proxy, M1. Forward-only: F1 −49.7 (day 1), F2 right (day 1).

## §27 · 1 Dec — daily research run #6 (scheduled; scoring only, nothing in the app changed)
**Data: full close copy (first since 24 Nov).** v0.44.1 survived the close: 1.91 M prints, ships 12:00 / 14:00 / 15:30 / 15:50 /
close / close#2 (55.0 MB). Memory: rss 1,567 MB (peak 2,021), mem_thins 315, **container peak 2,674 MB of the 3,072 cap (87 %) at
14:55** with 1.58 M prints. It held, but it sits right at the 85 % fold line, so the margin is thin. Book: "skipped: memory 1,537 MB".
No SPY tape today (SPY options off in v0.44.1), so SPY-based tests (N5 sweeps, N14) stay frozen at 5 / 4 days.
Unusual baselines: state/unusual/ now also has 30 Nov (note: written from the 15:30 copy) and 1 Dec (SPX, ES).
**Data problem found (affects the app's "new positions" flag today):** the recorder started at 01:38 ET and its replay pulled
the 1 Dec contracts' prints from **30 Nov's whole session** (src "replay", 75.8 k prints / 234 k contracts 09:30–16:15 30 Nov,
plus 30 Nov evening). The first chain OI at 01:40 was also stale (pre-30 Nov; median 177 vs 408 after ~07:00). "New positions"
counts the whole tape's cumulative volume against prior-close OI, so most 1 Dec contracts "crossed" on 30 Nov and **only 2 flags
fired in 1 Dec RTH** (30 Nov: 45). The prior-close OI already contains 30 Nov's volume, so that volume is double-counted.
Suggested fix to test (needs APPROVE; no code touched): in UN._prep count cumulative volume only from the current session
(prints after the previous day's 16:15 ET), and use OI as of the latest snapshot ≤ 09:30.
Market (spx1m): open 7368.47 (+23.7 gap over 7344.73), low 7350.23, high 7417.36, close 7405.35.
Scripts / prereg / outputs: research/daily/2026-12-01/ (prereg.txt written ~17:16 ET before N16–N19 ran). App code = v0.44.1.
Days: lean 14 (5 Nov – 1 Dec), zips 9. state/calls/ still doesn't exist → option-priced call log unscorable (5th run).

a) LEAN (single-leg 0DTE, 14 days, null = 200 time-shifted-flow runs)
   rule  total   days up  trades  all-prints  null p50/p95  pctile   1 Dec
   A    +325.2    6/14      24      −45.5    −134 / +408     94 %    −10.3 (1 trade)
   B    −271.9    7/14     151      +90.9    −235 / +193     45 %    −94.9 (18)
   D      −4.9    7/14      98      +39.9    −328 / +40      92 %    −39.0 (9)
   E    −359.9    6/14     117     −149.4    −114 / +276     18 %    −16.2 (10)
   A is still carried by 5 Nov and 25 Nov. D's "92 %" is again only because its null is very negative.
   E neighbourhood (14-day totals), X × cooldown 5/7/10/12/15:
     X .10: +45 −54 +153 −57 +298 · .125: −141 −108 +21 −58 −2 · .15: −270 −414 −360 −309 −199 · .175: ≤ −445 · .20: ≤ −307
   Default E (X .15 / cool 10) stays in the valley. The X .10 row is spiky (alternating signs across cooldowns) → not a plateau.
   **F1 (E at X .10 / cool 15), forward day 2: −78.3** (6 trades; 09:34–10:37 whipsaw lost 76). Forward total −128.0, 0/2 → failing.
   M1 money-state flips: 195 flips · edge vs drift +0.24 / −0.25 / −0.14 at 10/20/30 · 6/14 days + → NO EDGE (unchanged).
   **F2 (M2), forward day 2: wrong.** Money −1 against a +23.7 gap; SPX 09:35→10:35 +12.4. Forward 1/2; cumulative 12/14 (86 %).
   N4 morning lean → afternoon: 11/14 (79 %); 1 Dec AM +2,008 → PM +13.1, right. Descriptive.
   N6 first-hour break + lean: rule +5.3 over 14 events (50 %) → nothing.
b) DT tab (9 zip days, recomputed offline; edge20 = fw20 − same-day random)
   DT v2 follow 28 sig · edge20 +5.6 · 6/8 days + (1 Dec 4 sig, +2.6) · **follow & GEX>0 13 sig · +8.9 · 3/3 days** (1 Dec all 4 GEX>0)
   DT v2 initiation 124 · edge20 −2.6 · **1/9 days +** (1 Dec −3.1, 15 sig) → consistently negative, now 9 days
   S1 middle/more 214 · edge20 +3.6 · edge30 +4.8 · **8/9 days +** (1 Dec +2.4, 27 sig) · S1 fewer +1.7 (6/9)
   S4 middle 29 · +5.7 · 7/8 · S6 fewer 88 · +3.1 · **8/9** (1 Dec +6.8) · S6 middle +2.7 (6/9) · S7 more 58 · +4.4 · 6/8
   S3 and S5 ≤ 0 (S5 = initiation, 1/9).
c) ORDERFLOW
   Extremes: fade 19 · 37 % · −5.0 @30 (2/7 days +); follow 50 · 50 % · +0.5 (sess on 32 · 50 % · +0.6, 4/11).
     Walk-forward: 1 Dec sess-off said FOLLOW: 4 events, **−64.0** (10:14 low follow −42). Cumulative WF: sess off 19 trades −158.7,
     sess on 17 −45.4. Both negative → the fade/follow verdict has no value so far.
   Unusual flags, v0.44 code (cut-offs from PREVIOUS sessions only), SPX 20 min, edge vs same-day same-direction orders:
     new positions AS CODED: 9 days · 425 · +1.95 · 8/9 (drop mid ON 335 · +2.36 · 9/9) — but 1 Dec has only 2 flags (data problem).
     **N16 corrected** (session-only cumulative volume, 09:30 OI): 9 days · 483 · +1.67 · 7/9 (drop mid ON 381 · **+2.18 · 8/9**).
       **1 Dec corrected: 25 flags · −6.4 (drop mid ON 20 · −5.05, hit 30 %) → the first clearly negative day.**
       Earlier days move a little too (12 Nov 44→52, 18 Nov 58→75, 24 Nov 84→90), so the as-coded OI choice mattered before.
     big orders 6 days · 309 · +1.20 · 3/6 (drop mid ON 262 · +1.36 · 4/6). 1 Dec: 146 flags · −0.3. Rate check: with
       1/10,000 the expected count is ~53 on 527 k orders; it fired 187 (146 scoreable at 20 min; 41 came after 15:30) → 3.5× the design rate (30 Nov 1.9×).
       The cut-offs are in $ delta-notional from earlier, smaller sessions; the rate drift is real, not a bug I can see.
     paying up 5 days · 44 · +6.2 · 2/5 (1 Dec 6 · −0.9) · bursts 6 days · −0.5 · 3/6 → no.
   Pre-registered 25 Nov, OUT OF SAMPLE now 3 days (25, 30 Nov, 1 Dec), 20 min, + = the rule made money:
     H4 fade biggest orders     in +2.39 (5/5) → OOS −3.64 (190, 1/3) ✗
     H5 PM sold calls follow    in +2.39 (6/6) → OOS −0.44 (6,628, 2/3) ✗
     H6 AM bought puts fade     in +2.79 (4/5) → OOS −0.49 (3,699, 2/3) ✗ (30 min: +0.70, 2/3)
     AM bought calls follow     in +0.45 (2/5) → OOS −2.07 (5,064, 0/3) ✗✗
   Random-entry cost baseline (1DTE 1-ITM, ask in / bid out 30 min): 9 days · 1,210 · **−0.50 pts/contract** (median −0.80),
     win 45 %, spread 0.33. 1 Dec +0.05.
   ES 5-min net delta $ vs SPX: same-bar +0.21 cumulative (1 Dec +0.23); next bar +0.05 (1 Dec +0.35, the first notable +).
d) SPX BB disconnect z (archive rebuilt from trishula-state history, now 17 Nov – 1 Dec, 9 sessions, 87 episodes)
   z<−2 (width cheap): e15 +3.8 (6/9) · e30 +0.8 (5/9) · e60 +2.0 (8/9) → **the 60-min streak broke: 1 Dec −14.9** (5 episodes)
   z>+2 (width rich):  e15 −0.9 (4/9) · e30 +0.4 (5/9) · e60 −2.1 (3/9 +)
   **N17 tradable version FAILS** (straddle at ask in / bid out, vs every-5-min control): buy on z<−2 n 8 · −2.25 · 2/4 days;
   sell on z>+2 n 14 · −1.20 · 2/5. The width effect does not survive as a straddle trade.
e) TERRAIN
   (i) No VolSignals/Dan screenshots reach this scheduled run (chat attachments) → shape score skipped again.
   (ii) H3 max/min lines (app defaults, 9 days):
        Gamma: A MIN 4 touches 50 % vs null 38 % (1/2 days) · B MAX 5 · 80 % vs 74 % (1 Dec 1 touch, reversed) → still too few
        Delta Change: 0 resolved touches in 9 days
        Charm B MIN 17 · 41 % vs null 55 % · 2/6 days (1 Dec 2 touches, 0 %) → no edge, drifting negative
   TG (400-config Gamma grid, now 26–29 checkpoints/config on 6–8 days): H1' rho min −0.30 · median −0.10 · max +0.34.
       Best: signed all · 0+1DTE+book.35 · Volume (today's flow) · Aggregate at −0.30. Max-null 5th pct −0.44 → **NO**.
       The best config has changed on every run (25 Nov signed-all/book1, 30 Nov opening/book.35, now signed-all/Volume).
       Current default (naive · 0DTE+book.35 · Vol-else-OI .25 · Aggregate): rho −0.12 (was +0.03) · toward-zero 60 % (n 15) · red 69 %.
       H2' toward-zero: max-null 95th pct 100 % → no information. By family: Aggregate −0.14 vs Per-strike +0.06; naive −0.10,
       opening −0.13, signed all +0.19, single-leg +0.04. The weak "Aggregate predicts range" lean persists but is inside noise.
f) NEW IDEAS (pre-registered ~17:16 ET in prereg.txt before running)
   N16 data correction (above): decides which 1 Dec new-positions number counts → the corrected one (−6.4).
   N17 BB straddle trade → **FAIL** (above).
   N18 S1/middle + same-direction S6 within ±5 min: 67 events · edge20 +1.30 · 6/9 days vs S1/middle alone +3.58 (S1 without S6
     +4.68) → **FAIL**; confluence makes it worse.
   N19 0DTE net flow 14:30–14:59 → SPX 15:00→15:50 (follow): 9 days · hit 33 % · −4.48 pts → **FAIL** (fade +4.48 on 9 days is a
     lead only; 5 of 14 lean days lack a 15:50 print).
Verdict: nothing has 15 days, so nothing to APPROVE as a default. Standing after day 9: S1 middle (8/9), S6 fewer (8/9), DT follow
(+5.6, 6/8; GEX>0 3/3 but only 13 signals), new positions with drop mid ON (corrected 8/9, but 1 Dec −5). Weakening: SPX BB cheap
side (8/9 after a −14.9 day; not tradable as a straddle), lean A (carried by 2 days). Failed: DT initiation / S5 (1/9), extremes
fade/follow WF, H4–H6 + AM calls OOS, F1, M1, N13–N15, N17–N19. Forward: F1 0/2, F2 1/2.
Requests that need APPROVE: (1) new-positions cumulative volume = current session only + 09:30 OI (fixes today's 2-flag day);
(2) an earlier/stronger memory margin (container hit 87 % of cap at 14:55).

## §28 · 2 Dec — session work: Volland + SkewBot methods replayed, memory, today's out-of-sample day
**Shipped today** (all after APPROVE): TRISHULA v0.45.0 (VS3D ▸ Volland (exp.): dealer charm/vanna/gamma by strike from the
classified 0DTE tape, paradigm BofA / Sidial / GEX / Anti-GEX, line in the sand, causal screen alerts with track record) and
v0.46.0 (VS3D ▸ SkewBot (exp.); NinjaTrader feed off by default; Volland steps incremental; unusual pass ≤ once a minute;
print store in float32/int32/int8 = 282 → 151 MB on a full day) — pushed 16:18 ET after the close copy. SPX BB v0.49.0 →
v0.51.2 pushed in RTH (user OK): decay pane → grey √(time left) on the main chart, width line white, VIX-family pane
(VIX1D / VIX9D / VIX / VVIX / skew = VIX − VOLI) as z since the open + % since open / vs yesterday.
tastytrade streams live (Colab 2 Dec 14:46): VIX, VIX1D, VIX9D, VIX3M, VIX6M, VIX1Y, VVIX, RVX, VXD, VOLI (Nations VolDex,
ATM-only 30-day). SKEW trade only (no candles). VXN not available.

**Volland method replay (10 saved days 12 Nov – 2 Dec midday, our tape, rules in core/volland_alerts.py; BREAK's stability
rule was added after the first replay → in-sample):** BIAS 13 · −14.2 pts @30 · BREAK 7 · −9.4 (6 stops) · FADE 4 · +12.8
(4/4) · DEALER O'CLOCK +0.4 · OUT OF BOUNDS −10.1. Pre-registered for forward scoring: H7 fade BIAS · H8 fade BREAK · H9 FADE.
**SkewBot method replay** (trade-implied IV per print, quoted wings per snapshot; rules pre-registered 2 Dec 14:00 in
research/volland/prereg.txt; first 3 days = baseline, 6 scored): F2 ENTRY (quote-flex spike while trade flex says long/short)
25 · −5.8 @30 · −15.0 @60 · 32 % right · negative on all 6 days · F1 26 · −0.9 · A2 4 · +10.7 · A1 0 · tilt longs −0.4 (58 %),
shorts −4.7 (43 %) per 5-min checkpoint. Pre-registered (forward from 3 Dec): H10 fade F2 · H11 F1 as specified.
(Correction: an earlier chat message gave tilt as longs +0.4 / shorts +0.6 — wrong; the numbers here are the right ones.)

**2 Dec full day (close copy 16:11 ET; NOT counted for H7–H11 — the baselines/replay already used 2 Dec to 12:00):**
SPX open 7399.6 · high 7427.4 · low 7381.8 · close 7402.5. Recorder up all day (uptime 754 min, 1.72 M prints, 198 thins,
40 errors, container peak 2,600 MB = 85 % at 13:11, rss peak 2,251). Last full day on the old (float64) store.
Volland: paradigm Sidial 49 of 66 steps (stand aside) · BIAS long 10:50 +12.0 @30 (H7 fade would lose) · BREAK long 13:20
stopped, −8.0 @30 (H8 fade would win) · DEALER O'CLOCK sell +1.8. SkewBot: F2 ENTRY short 11:25 −8.7 @30 (H10 fade would win)
· F1 6 alerts, 5 shorts, avg −7.7 @30 · A2 1 · −8.7 · tilt longs 9 checkpoints −2.7, shorts 30 · +1.4 (57 %).
SPX BB: straddle fell to ~27 % of its 09:30 value by 14:20 vs the √-time line at ~50 % (IV crushed); the 0.05-bid width
tracked the √-time line (~55 %) → the edges priced off time, the ATM straddle off IV. VIX1D −16 % vs yesterday (overnight)
but up since the open; skew (VIX − VOLI) +0.3 pts since the open while VIX fell — wing buying, not urgent (VVIX −3.9 %).
NEW IDEA (user, 2 Dec 14:26 — research before any build): straddle decaying faster than the edges / √-time → sell the ATM
straddle, buy the wings (short fly). Testable on the saved days (straddle + width history in bb_archive).

## §29 · 2 Dec — daily research run #7 (scheduled; scoring only, nothing in the app changed)
**Data: full close copy** (release data-2026-12-02, trishula_day_20261202_close.zip, 49.5 MB, shipped 16:11 ET; ships 12:00 /
14:00 / 15:30 / 15:50 / close / close#2 all ok). Recorded by v0.44.1 (v0.45/0.46 went live after the close). 1.72 M prints,
uptime 754 min, 40 errors, mem_thins 198, rss 1,561 MB (peak 2,251), **container peak 2,600 MB of 3,072 (85 %) at 13:11** with
1.10 M prints → survived, but at the same ~85 % line as 1 Dec. state/unusual/ has 2026-12-02_SPX/_ES (written after the close).
**Data problem (same as 1 Dec, smaller):** the recorder started ~03:34 ET; the 2 Dec 0DTE tape again contains 1 Dec's session
(src "replay", 18.9 k prints / 47.5 k contracts, vs 234 k on 1 Dec) and the first chain OI (03:37) is stale (median 184 vs 439
from 09:25). As coded, "new positions" fired 24 flags today (1 Dec: 2); the session-corrected count (N16) is 32.
state/calls/ still doesn't exist → option-priced call log unscorable (7th run). No SPY tape (off since v0.44.1).
Market (spx1m): open 7390.68 (gap −14.7 vs 7405.35), high 7427.4, low 7381.8, close 7402.5. Narrow day (range 45.6;
opening straddle 28.5, the smallest on record here).
Scripts / prereg / outputs: research/daily/2026-12-02/ (prereg.txt written 16:55 ET before N20–N22 ran). App code = v0.46.0.
Days: lean 15 (5 Nov – 2 Dec; 6 Nov has no RTH minutes), zips 10.

a) LEAN (single-leg 0DTE, **15 days**, null = 200 time-shifted-flow runs)
   rule  total   days up  trades  all-prints  null p50/p95  pctile   2 Dec
   A    +305.4    6/15      25      −57.4    −141 / +326     93 %    −19.8 (1 trade)
   B    −322.7    7/15     164      +11.3    −197 / +322     37 %    −50.8
   D     −32.3    7/15     107      −16.2    −388 / +55      90 %    −27.3
   E    −384.2    6/15     129     −193.0    −120 / +357     16 %    −24.4
   All four lost today. A is still carried by 5 Nov (+204) and 25 Nov (+169); without them it is −68. Not a default candidate.
   E neighbourhood (15-day totals), X × cooldown 5/7/10/12/15:
     X .10: +68 −56 +138 −140 +253 · .125: −90 −70 +40 −40 +16 · .15: −269 −448 −384 −326 −196 · .175: ≤ −460 · .20: ≤ −306
   Default E (X .15 / cool 10) is in the valley; the X .10 row alternates sign across cooldowns → spike, not a plateau.
   **F1 (E at X .10 / cool 15), forward day 3: −45.1** (6 trades). Forward total −173.1, **0/3 → F1 fails**; stop tracking.
   Rolling-window lean (win 10–30): 0–19 trades in 15 days, all ≤ 0.
   M1 money-state flips: 213 flips · edge vs drift +0.32 / +0.06 / +0.15 at 10/20/30 · 7/15 days + → NO EDGE (15 days).
   **F2 (M2), forward day 3: right** (money −1 with a −14.7 gap; SPX 09:35→10:35 −4.5). Forward 2/3; 15-day total 13/15 (87 %),
     +451 pts summed (money-sign × 09:35→10:35 move), but the 5-min/60-min cell was picked from a 12-cell grid on the first 12 days.
   N4 morning lean → afternoon: 12/15 (80 %), descriptive. N6 first-hour break + lean: +5.3 over 14 (unchanged, 2 Dec no break).
   N11 ORB30: no break today; 14 trades · 50 % · edge vs drift −4.3 → nothing.
b) DT tab (10 zip days, recomputed offline; edge20 = fw20 − same-day random)
   DT v2 follow 29 sig · edge20 +5.5 · 7/9 days + (2 Dec 1 sig, +2.8) · **follow & GEX>0 14 sig · +8.4 · 4/4 days**
   DT v2 initiation 138 · −2.4 · **1/10 days +** (2 Dec −0.9, 14 sig) → consistently negative
   S1 middle/more 238 · +3.1 · edge30 +4.4 · **8/10** (2 Dec −1.6, 24 sig — 2nd negative day) · S1 fewer +1.5 (6/10)
   S4 middle 30 · +5.6 · 8/9 · **S6 fewer 93 · +3.2 · edge30 +6.2 · 9/10** (2 Dec +6.1) · S6 middle +2.6 (7/10) · S6 more +2.7 (7/10)
   S7 more 71 · +3.8 · 7/9 · S3 ≤ 0 · S5 = initiation (1/10).
   N18 (confluence S1+S6) re-run with day 10: 76 · +1.0 · 6/10 vs S1 alone +3.1 → still fails.
c) ORDERFLOW
   Extremes: no event fired on 2 Dec; walk-forward verdict SIT OUT both ways. Cumulative WF: sess off 19 trades −158.7,
     sess on 17 −45.4 (unchanged) → no value.
   Unusual flags, v0.44 code (cut-offs from PREVIOUS sessions only), SPX 20 min, edge vs same-day same-direction orders:
     new positions AS CODED: 10 days · 449 · +1.95 · 9/10 (drop mid ON 354 · **+2.41 · 10/10**) — 2 Dec 24 flags · +1.97 (dm ON 19 · +3.25)
     **N16 corrected** (session-only volume, 09:30 OI): 10 days · 515 · +1.84 · 8/10 (drop mid ON 411 · **+2.35 · 9/10**);
       2 Dec corrected: 32 flags · +4.43 (drop mid ON 30 · +4.57, hit 60 %).
     N10 robustness (as coded, dm off): h20 +2.10 (9/10) · h30 +1.86 (7/10) · AM +2.73 (7/9) · PM +1.34 (6/9) · leave-one-out
       +1.91 … +2.35 → still passes. N13 clusters 48 · +1.98 · 7/9 vs singles +2.10 → still no gain.
     big orders 7 days · 487 · +0.13 pooled · 3/7 (2 Dec 173 flags · −1.9) → no. paying up 6 days · 59 · +4.75 · 3/6 (2 Dec 15 · +0.6).
       bursts 7 days · −0.36 · 4/7 → no.
   Pre-registered 25 Nov, OUT OF SAMPLE now 4 days (25, 30 Nov, 1, 2 Dec), 20 min, + = the rule made money:
     H4 fade biggest orders     in +2.39 (5/5) → OOS −2.52 (310, 2/4; 2 Dec +) ✗
     H5 PM sold calls follow    in +2.39 (6/6) → OOS −0.16 (9,737, 3/4; 2 Dec +) ✗ (flat)
     H6 AM bought puts fade     in +2.79 (4/5) → OOS −0.09 (5,659, 3/4; 2 Dec +) ✗ (30 min: +0.85, 3/4 — lead only)
     AM bought calls follow     in +0.45 (2/5) → OOS −2.04 (7,527, 0/4) ✗✗
   Random-entry cost baseline (1DTE 1-ITM, ask in / bid out 30 min): 10 days · 1,358 · **−0.51 pts/contract** (median −0.90),
     win 44 %, spread 0.32. 2 Dec −0.63.
   ES 5-min net delta $ vs SPX: same-bar +0.16 cumulative (2 Dec −0.16); next bar +0.02 (2 Dec −0.14; 1 Dec's +0.35 didn't repeat).
d) SPX BB disconnect z (archive rebuilt from trishula-state history: 17 Nov – 2 Dec, 10 sessions, 99 episodes)
   z<−2 (width cheap): e15 +3.2 (6/10) · e30 +1.5 (6/10) · e60 +1.6 (8/10; 2 Dec −1.5, 6 episodes) → second negative day in a row
   z>+2 (width rich):  e15 −0.7 (5/10) · e30 +0.7 (6/10) · e60 −2.0 (3/10 +)
   N17 straddle trade re-run: buy on z<−2 n 11 · edge −1.85 · 2/5 days; sell on z>+2 n 18 · −0.97 · 2/6 → still FAILS.
   2 Dec: straddle 28.5 at the open, the edges priced off time, the ATM straddle off IV (see §28) → N20 below.
e) TERRAIN
   (i) No VolSignals/Dan screenshots reach this scheduled run (chat attachments) → shape score skipped; sign-source tally unchanged
       (24 Nov naive, 25 Nov signed/opening, 2 Dec opening book Total / single-leg 0DTE — the last from the session, §28 context).
   (ii) H3 max/min lines (app defaults, 10 days):
        Gamma: no new resolved touch on 2 Dec → A MIN 4 · 50 % vs null 38 %; B MAX 5 · 80 % vs 74 % → too few
        Delta Change: 0 resolved touches in 10 days → the lines are never reached
        **Charm B MIN 21 touches · 33 % reversal vs null 53 % · 2/7 days** (2 Dec 4 touches, 0 %) → the min line is, if anything,
        a level price goes THROUGH; consistently below null now (CI −45 % … 0 %). Not an edge as a reversal level.
   TG (400-config Gamma grid): 400-config Gamma grid, now 32–35 checkpoints/config on 7–9 days: H1' rho min −0.34 · median −0.08 ·
       max +0.25. Best: signed all · 0+1DTE+book.35 · Volume (today's flow) · Aggregate at −0.34 — the same family as 1 Dec (first
       run where the best didn't change), but that config is never red at spot and has no zero boundary nearby, and the max-null
       5th pct is −0.48 → **NO**. Current default (naive · 0DTE+book.35 · Vol-else-OI .25 · Aggregate): rho −0.18 (was −0.12) ·
       toward-zero 57 % (n 21) · red 62 %. H2' toward-zero: max-null 95th pct 100 % → no information. By family: Aggregate −0.18 vs
       Per-strike −0.02; naive −0.12, opening −0.11, single-leg −0.04, signed all +0.13. "Aggregate predicts a wider next hour
       where γ is red" keeps leaning the right way for the 3rd run, still inside noise.
f) VOLLAND (v0.45.0 alerts, replayed exactly as tabs/volland.alerts_panel: VA.states → VA.alerts → VA.grade, 0DTE, full tape)
   Reproduction: my replay matches the seed track on every day except 24 Nov (the seed used a fuller 24 Nov copy; the released
   24 Nov close copy has chain snapshots only from 14:13) and 2 Dec (the seed used the 12:00 copy). Seed rows kept for 12 Nov – 1 Dec.
   **2 Dec full day:** paradigm Sidial 49 of 66 steps · BIAS long 10:50 +12.0 @30 · BREAK long 13:20 −8.0 (stop) · DEALER O'CLOCK
   sell 13:30 +1.8. Track (10 days) per kind: BIAS 12 alerts · 8 graded · −15.2 pts @30 · 25 % right · BREAK 8 · −9.2 · 7 stops /
   0 targets · DEALER O'CLOCK 10 · +0.5 · 50 % · FADE 4 · +12.8 · 4/4 · OUT OF BOUNDS 2 · −10.1.
   Updated core/data/volland_alerts_track.json written on this research branch (main's copy has 2 Dec from the midday copy:
   BIAS 2 · +5.2; the full day is BIAS 1 · +12.0, BREAK 1 · −8.0, DEALER O'CLOCK 1 · +1.8) → refreshing main's copy needs APPROVE.
   H7/H8/H9 (fade BIAS / fade BREAK / FADE; pre-registration is in research/skewbot/prereg.txt — there is no
   research/volland/prereg.txt): first scored day is 3 Dec → nothing scored today. (2 Dec, in-sample: H7 would have lost 12.0,
   H8 won 8.0, no FADE.)
   S2 paradigm at 10:30 → rest of day: only 5 days have a 10:30 step (23 Nov mixed, 25 Nov mixed, 30 Nov Sidial, 1 Dec Anti-GEX
   → SPX +34 (wrong), 2 Dec Sidial range 39.6). Too few to say anything; keep counting.
g) SKEWBOT-style surface (research only; quote 25Δ tilt vs ATM, walk-forward half-hour averages from ≥3 previous days with quote
   chains → 5 scored days 24 Nov – 2 Dec)
   BULL (both under) 63 checkpoints · +4.8 @30 vs day drift +4.0 · 2/3 days · BEAR 64 · −13.8 @30 · 36 % right · RANGE 6 ·
   range60 +4.7 vs same day · WHIPPY 1. 2 Dec: BULL 10 · −4.3, BEAR 5 · +2.3 (both wrong). → no edge (BULL ≈ drift, BEAR wrong-way).
   Flex rules re-run with the 2 Dec close copy (days 4+ scored): F1 26 · −3.5 @30 · 23 % right · F2 20 · −5.5 @30, −17.1 @60 · 35 %
   (negative on all 5 days with an F2) · A2 5 · +8.5. 2 Dec: F1 5 · −7.8, F2 2 · −3.7, A2 1 · −8.7. H10/H11 start 3 Dec.
h) NEW IDEAS (pre-registered 16:55 ET in prereg.txt before running; n20.py, n21n22.py)
   **N20 (user's 2 Dec idea) short ATM iron fly when the straddle decays faster than √time** (q < r − 0.10, wings ± opening
   straddle, sell at bid / buy wings at ask, settle at the 16:00 close): only **2 days** have chain snapshots from 09:30 AND an SPX
   close (1, 2 Dec; earlier zips start their chains at 13:15 / 14:13 / 15:37, 30 Nov ends 15:30). Signal 1 Dec 10:30 −8.5 (control
   +12.1), 2 Dec 11:50 +12.2 (control +4.4) → edge −6.4, 1/2 → **no verdict (n = 2)**. Note: "fast" was true at 81 % of all
   checkpoints — straddles decay faster than √time on most days, so the trigger as written is close to "always". The short fly
   itself (every checkpoint) made +12.1 and +4.4 on the two days. Keep collecting; it's free to re-run each day.
   **N21 opening 30-min money → 10:00–12:00 (follow): FAIL** — 15 days · hit 47 % · −7.3 pts (fade +7.3 is a lead only; the 5-min
     M2 window works, the 30-min one does not).
   **N22 fade the gap 10:00→12:00 (|gap| ≥ 10): FAIL** — 13 days · hit 15 % · −22.0 pts; SPX touched the previous close by noon on
     only 31 % of gap days. The mirror (follow the gap from 10:00 to 12:00, +22.0, 11/13) is a lead only — pre-register before use.
Verdict: lean has 15 days but nothing there is worth a default (A carried by 2 days; E default in the valley; F1 failed).
Standing (10 zip days): unusual new positions (drop mid ON 10/10 as coded, 9/10 corrected), S6 fewer (9/10), S1 middle (8/10,
two misses in three days), DT follow & GEX>0 (4/4, 14 signals), S4 middle (8/9), SPX BB cheap side 60 min (8/10, not tradable).
Failed: F1 (0/3 forward), DT initiation / S5 (1/10), extremes WF, H4–H6 + AM calls OOS, N13, N17–N19, N21, N22, Charm min lines
as reversals, SkewBot tilt. Forward: F2 2/3.
Requests that need APPROVE (repeated): (1) new-positions cumulative volume = current session only + 09:30 OI (2 Dec again had
1 Dec's tape in it); (2) memory margin (85 % of the cap again, 13:11); (3) refresh main's core/data/volland_alerts_track.json with
the full-day 2 Dec rows from this branch.

## §30 · 3 Dec — daily research run #8 (scheduled; scoring only, nothing in the app changed)
**Data: full close copy** (release data-2026-12-03, trishula_day_20261203_close.zip, 59.4 MB, shipped 16:11 ET; ships 12:00 /
14:00 / 15:30 / 15:50 / close / close#2 all ok). **First full day recorded by v0.46.0** (compact store). The recorder ran straight
through from the 2 Dec evening deploy (uptime 1,432 min, no restart); one auto-recovery re-seed 13:21–13:23 ET with **no gap** in
the tape (every 10-min bucket 09:30–16:00 populated). 2.03 M prints, 40 errors, **mem_thins 35** (2 Dec: 198), rss 1,433 MB
(peak 1,836; 2 Dec peak 2,251), **container peak 2,649 MB of 3,072 (86 %)** — before 13:59 (mem_log only keeps 13:59 on; its
max is 2,370) → the compact store cut rss by ~400 MB but the container peak is still at the same ~85 % line.
state/unusual/ has 2026-12-03_SPX/_ES. state/calls/ still doesn't exist → option-priced call log unscorable (8th run).
**Data problem (same as 1–2 Dec, now structural):** the 3 Dec 0DTE tape again contains the previous session — 68.5 k replay
prints / 228 k contracts from 2 Dec 09:30–16:15 plus 25 k live prints from 2 Dec evening (the recorder never restarted, so
this is not a restart artifact: the 1DTE contracts become 0DTE overnight and keep yesterday's prints). Chain OI stayed at
the stale pre-2 Dec value (median 166.5) until ~08:55, then 408.5. As coded, "new positions" fired **2 flags** in RTH; the
session-corrected count (N16) is 12. This will happen on every day the recorder runs overnight.
**12 Nov zip is no longer a release asset** (the release list starts at 16 Nov) → every zip-based tally below now runs on
10 days (16 Nov – 3 Dec) instead of 11; numbers that moved only because 12 Nov dropped out are marked "(−12 Nov)".
Market (Yahoo ^GSPC): open 7356.76 (**gap −44.5** vs 7401.26), low 7345.47, high 7421.78, close 7405.98 — gap fully filled,
closed above the previous close. Opening straddle 49.2. Volland paradigm Sidial 52 of 66 steps.
Scripts / prereg / outputs: research/daily/2026-12-03/ (prereg.txt written 17:03 ET before N23–N25 ran). App code = v0.46.0.
Days: lean 16 (5 Nov – 3 Dec), zips 10.

a) LEAN (single-leg 0DTE, **16 days**, null = 200 time-shifted-flow runs)
   rule  total   days up  trades  all-prints  null p50/p95  pctile   3 Dec
   A    +299.6    6/16      26     −105.7    −103 / +355     88 %    −5.8 (1 trade)
   B    −331.6    7/16     172      +28.1    −252 / +296     36 %    −8.9 (8)
   D     −71.9    7/16     115      −67.1    −423 / +23      90 %    −39.7 (8)
   E    −456.0    6/16     141     −223.7     −88 / +310     11 %    −71.8 (12)
   All four lost again (third day running). A is still carried by 5 Nov (+204) and 25 Nov (+169); without them −74.
   E neighbourhood (16-day totals), X × cooldown 5/7/10/12/15:
     X .10: −19 −146 +104 −182 +181 · .125: −167 −180 −75 −110 −78 · .15: −352 −532 −456 −405 −259 · .175: ≤ −463 · .20: ≤ −355
   The user's E (X .15 / cool 10) is in the valley and slid to the 11th pctile of its null. No plateau anywhere: the X .10 row
   still alternates sign across cooldowns. Rolling-window lean (win 10–30): 0–21 trades in 16 days, all ≤ 0.
   M1 money-state flips: 228 flips · edge vs drift +0.13 / −0.22 / −0.15 at 10/20/30 · 7/16 days + → NO EDGE (16 days).
   **F2 (M2), forward day 4: right** (money +1 against a −44.5 gap; SPX 09:35→10:35 +29.3). Forward **3/4**; 16-day total
     14/16 (88 %; agree-with-gap 89 % n 9, against-gap 86 % n 7). Reminder: the 5-min/60-min cell was picked from a 12-cell
     grid on the first 12 days; only the forward 3/4 is clean evidence.
   N4 morning lean → afternoon: 12/16 (75 %; 3 Dec AM +1,906 → PM −9.7, wrong). Descriptive.
   N6 first-hour break + lean: +11.4 over 15 (53 %; 3 Dec +6.1). N11 ORB30: 15 trades · 53 % · edge vs drift −3.1 → nothing.
b) DT tab (10 zip days (−12 Nov), recomputed offline; edge20 = fw20 − same-day random)
   DT v2 follow 30 sig · edge20 +3.0 · 6/9 days + · **3 Dec 6 sig · −4.9** (all GEX>0) → follow & GEX>0 16 sig · +3.7 · 3/4
     days (with 12 Nov's §29 rows 4/5). First losing day for the GEX>0 subset; edge halved (+8.4 → +3.7).
   DT v2 initiation 130 · −2.3 · **1/10 days +** (3 Dec −0.5, 9 sig) → consistently negative.
   S1 middle/more 238 · +2.65 · edge30 +3.6 · **7/10** (3 Dec −0.1, 26 sig — third non-positive day in four) · S1 fewer +1.9 (6/10;
     3 Dec +4.7).
   **S6 fewer 93 · +3.8 · edge30 +6.4 · 10/10 on these days** (3 Dec 5 sig · +2.8; with 12 Nov from §29 = 10/11 days)
     S6 more 76 · +3.8 · 8/10 · S6 middle 71 · +3.6 · 7/10. S4 middle 31 · +3.2 · 7/9 (3 Dec −4.9). S7 more 66 · +1.7 · 6/9.
   S3 ≈ 0 · S5 = initiation (1/10). N18 confluence S1+S6: 78 · +0.8 · 5/10 vs S1 alone +2.65 → still fails.
c) ORDERFLOW
   Extremes: 6 events on 3 Dec (follow sess-on 4: +23.2 pts; fade 2: +1.8) but the walk-forward verdict was SIT OUT both ways
     → no trade. Cumulative WF unchanged: sess off 19 trades −158.7, sess on 17 −45.4 → no value.
   Unusual flags, v0.44 code (cut-offs from PREVIOUS sessions only), SPX 20 min, edge vs same-day same-direction orders
     (pooled / day-avg / days +):
     new positions AS CODED: 10 days · 403 · +2.20 / +0.95 · 8/10 (drop mid ON 323 · +2.43 / +1.95 · 9/10) — 3 Dec only 2 flags
       (−11.1; data problem above).
     **N16 corrected** (session-only volume, 09:30 OI): 10 days · 472 · +1.54 / +1.15 · 7/10 (drop mid ON 384 · **+1.97 / +1.61 ·
       8/10**); **3 Dec corrected: 12 flags · −0.8 (drop mid ON 11 · −1.4, hit 45 %)** → second negative corrected day in three.
     N10 robustness (as coded, dm off, h20): AM +2.90 (7/9) · PM +1.33 (5/8) · leave-one-out +2.02 … +2.50 → still passes, but
       the as-coded number is now carried by the days BEFORE the recorder started running overnight (1 and 3 Dec have 2 flags).
     N13 clusters 44 · +2.53 · 7/8 vs singles +2.20 → no gain worth a setting.
     big orders 8 days · 647 · −0.15 pooled · 4/8 (3 Dec 176 flags · −0.7) → no. paying up 7 days · 65 · +4.08 · 3/7 (3 Dec 6 ·
       −2.5). bursts 8 days · −0.11 · 5/8 → no.
   Pre-registered 25 Nov, OUT OF SAMPLE now 5 days (25, 30 Nov, 1, 2, 3 Dec), 20 min, + = the rule made money (in-sample now
   4–5 days, −12 Nov):
     H4 fade biggest orders     in +2.50 (4/4) → OOS −0.03 (495, 3/5) ✗ (flat)
     H5 PM sold calls follow    in +2.62 (5/5) → OOS **+0.52** (12,961, **4/5**; 3 Dec +) — turned positive; 30 min −0.01 (2/5)
     H6 AM bought puts fade     in +1.12 (3/4) → OOS **+0.56** (7,201, **4/5**; 3 Dec +) — 30 min **+1.94 (4/5)**
     AM bought calls follow     in −0.75 (1/4) → OOS −1.21 (9,709, 1/5) ✗✗
     H5/H6 are now positive out of sample on 4/5 days, but the edges are a fraction of an SPX point per order — far below the
     option round-trip cost (next line). Keep counting; nothing to trade on its own.
   Random-entry cost baseline (1DTE 1-ITM, ask in / bid out 30 min): 10 days (−12 Nov) · 1,347 · **−1.11 pts/contract** (median
     −1.20), win 41 %, spread 0.30. 3 Dec −0.43. (The random times are drawn from one RNG across days, so dropping 12 Nov also
     re-drew the other days' times: 1 Dec now −0.19 vs +0.05 in §27. The cost is ~0.5–1.1 pts per contract either way.)
   ES 5-min net delta $ vs SPX: same-bar +0.14 cumulative (3 Dec +0.03); next bar +0.04 (3 Dec +0.17).
d) SPX BB disconnect z (archive rebuilt from trishula-state history: 17 Nov – 3 Dec, 11 sessions, 109 episodes)
   z<−2 (width cheap): e15 +3.1 (7/11) · e30 +0.6 (6/11) · e60 +0.9 (8/11; **3 Dec −9.5**, 5 episodes) → **third negative day in a
     row** (1 Dec −14.9, 2 Dec −1.5, 3 Dec −9.5); the pooled 60-min edge has fallen from +2.0 to +0.9.
   z>+2 (width rich):  e15 −0.0 (6/11) · e30 +1.0 (7/11) · e60 −1.6 (4/11 +)
   N17 straddle trade re-run: buy on z<−2 n 14 · edge −1.91 · 2/6 days; sell on z>+2 n 22 · −0.45 · 3/7 → still FAILS.
e) TERRAIN
   (i) No VolSignals/Dan screenshots reach this scheduled run (chat attachments) → shape score skipped; sign-source tally unchanged
       (24 Nov naive, 25 Nov signed/opening, 2 Dec opening book Total / single-leg 0DTE).
   (ii) H3 max/min lines (app defaults, 10 days (−12 Nov)):
        Gamma: A MIN 3 touches · 33 % vs null 18 % (1 day) · B MAX 5 · 80 % vs 74 % (2 days) → no new touches on 3 Dec, too few
        Delta Change: 1 resolved touch in 10 days (1 Dec A MAX, reversed, null also 100 %) → lines practically never reached
        Charm B MIN 26 touches · 42 % reversal vs null 58 % · 3/8 days (3 Dec 5 touches · 80 % vs null 76 %, first good day)
          → still below null overall (CI −38 % … +1 %). Not a reversal level.
   TG (400-config Gamma grid, now 38–39 checkpoints/config on 8–9 days (−12 Nov)): H1' rho min −0.33 · median −0.07 · max +0.26.
       Best: signed all · 0+1DTE+book.35 · Volume (today's flow) · Aggregate at −0.33 — same family for the 3rd run, but it is
       never red at spot and has no zero boundary nearby (toward = n/a), and the max-null 5th pct is −0.43 → **NO**.
       Current default (naive · 0DTE+book.35 · Vol-else-OI .25 · Aggregate): rho −0.15 (was −0.18) · toward-zero 62 % (n 26) ·
       red 61 %. H2' toward-zero: max-null 95th pct 100 % → no information. By family: Aggregate −0.15 vs Per-strike +0.02;
       naive −0.09, opening −0.07, single-leg −0.04, signed all +0.10. "Aggregate predicts a wider next hour where γ is red"
       leans the right way for the 4th run in a row, still inside the max-null → no setting change suggested.
f) VOLLAND (v0.45.0 alerts, replayed exactly as tabs/volland.alerts_panel: VA.states → VA.alerts → VA.grade, 0DTE, full tape)
   **3 Dec:** paradigm Sidial 52 of 66 steps (mixed 12, Anti-GEX 2) · **BIAS short 11:00 at 7386.8 → −6.8 @15 · −17.6 @30 ·
   −24.4 @60** (wrong; target 7374.9 never hit) · ASIDE 11:10 · DEALER O'CLOCK sell 13:30 +7.4 @30. No BREAK, no FADE, no
   OUT OF BOUNDS.
   Track (all days in the replay): BIAS 13 alerts · 9 graded · −128.0 pts · **avg −14.2 @30 · 22 % right** · BREAK 8 · −9.2 ·
   7 stops / 0 targets · DEALER O'CLOCK 10 · +0.6 · 50 % · FADE 5 · +4.9 · 80 % · OUT OF BOUNDS 2 · −10.1.
   Updated core/data/volland_alerts_track.json written on this research branch (adds the two 3 Dec rows: BIAS 1 · −17.6,
   DEALER O'CLOCK 1 · +7.4; 12 Nov – 2 Dec rows unchanged) → refreshing main's copy needs APPROVE (main still has 2 Dec from
   the midday copy).
   **Pre-registered 2 Dec, first OOS day:** H7 fade BIAS: 1 trade · **+17.6 @30** ✓ · H8 fade BREAK: no event · H9 FADE: no event.
   S2 paradigm at 10:30 → rest of day: 3 Dec Sidial, range 59.2 (Sidial days: 71.8, 63.7, 39.6, 59.2 → mean 58.6). GEX/Anti-GEX
   direction 0/2. BofA 1 day (42.2). Still too few for "BofA small vs Sidial large".
g) SKEWBOT-style surface (research only; quote 25Δ tilt vs ATM, walk-forward half-hour averages from ≥3 previous days; with
   12 Nov gone the baseline days are 16/18/20 Nov → scored 24 Nov – 3 Dec, 6 days)
   BULL (both under) 84 checkpoints · +6.5 @30 vs day drift +3.8 · 75 % right · 3/4 days · BEAR 64 · −13.8 @30 · 36 % right ·
   RANGE 8 · range60 +1.5 vs same day · WHIPPY 3 · +7.0. **3 Dec: BULL 21 · +11.5 @30** (right, on a gap-fill day), RANGE 2,
   WHIPPY 2. BULL edge over drift is +2.7 on 6 days; BEAR is still the wrong way → no edge yet.
   Flex rules (H10/H11 first OOS day = 3 Dec): F2 1 alert · −4.9 @30 → **H10 fade F2 +4.9** ✓ · F1 4 alerts · **H11 +0.5 @30**
   · A2 1 · −10.4 · A1 0. Cumulative (days 4+): F1 30 · −2.8 @30 · 30 % right · F2 19 · −5.0 @30, −16.9 @60 · 32 % (negative on
   every day with an F2, 6 of 6) · A2 6 · +5.4.
h) NEW IDEAS (pre-registered 17:03 ET in prereg.txt before running; n23.py, n24n25.py) + N20/N21/N22 re-runs
   **N20 (user's short fly when straddle decays faster than √time)** day 3: signal 3 Dec 10:30 −4.6 (control +8.9) → 3 days ·
     edge −8.75 · 1/3 → failing (the trigger is true at 87 % of checkpoints, i.e. nearly "always"). The plain short fly
     (every checkpoint) made +12.1 / +4.4 / +8.9 on 1–3 Dec → **N23** pre-registered forward-only (below).
   **N23 short ATM iron fly at a fixed 10:30** (N20 costing): FORWARD ONLY from 4 Dec (1–3 Dec seen: −8.5, +8.4, −4.6 at 10:30
     — the fixed-time entry is worse than the all-checkpoint average). Verdict after ≥ 10 forward days.
   **N24 opening 5-min money → 15:50 (follow): PASSES the written rule** — 16 days · hit 75 % · **+44.6 pts** mean (always-long
     −7.1). BUT: it is the same signal as M2 at a longer horizon (not independent), and it was right on the first 11 days and
     **1/5 since 25 Nov** (25 Nov −170.5, 30 Nov −16.3, 1 Dec −40.0, 2 Dec −18.2, 3 Dec +41.9). The 10:35→15:50 part alone:
     +14.5, 56 %. Treat as a forward candidate (F3), not a result.
   **N25 money divergence at new session extremes (fade 30 min): FAIL** — 22 events on 11 days · pts30 −6.0 · hit 41 % · edge
     pooled +2.74 but only 6/11 days > 0 (needs 60 %). The comparison (follow a new extreme without divergence) 22 · +4.2 ·
     edge −0.9 · 5/11. 3 Dec: 2 fades, −9.8 / +4.8.
   N21 (opening 30-min money → 10:00–12:00) re-run: 16 days · 50 % · −4.6 → still FAIL.
   N22 (fade the gap 10:00→12:00) re-run: 14 days · 21 % · −17.9 → still FAIL; 3 Dec was the exception (gap −44.5, +35.3 fade).
     The mirror lead from §29 (follow the gap 10:00→12:00) lost 35.3 today → 10/14; not pre-registered, so not counted.
   N19 (0DTE flow 14:30–14:59 → 15:00–15:50) re-run: 11 days · 27 % · −4.45 → still FAIL.
Verdict: lean has 16 days and nothing there earns a default (A carried by 2 days; E in the valley at its 11th null pctile).
Standing (10 zip days): S6 fewer (10/10 here, 10/11 with 12 Nov), unusual new positions (as coded dm ON 9/10, corrected
8/10 — 2 of the last 3 corrected days negative), S1 middle (7/10, weakening), DT follow & GEX>0 (3/4, first loss), SPX BB cheap
side 60 min (8/11 but three losing days in a row). Forward: F2 3/4, H7 1/1, H10 1/1, H11 +0.5, H5/H6 4/5 OOS (tiny edges).
Failed: F1, DT initiation / S5 (1/10), extremes WF, H4 + AM calls OOS, N13, N17–N19, N21, N22, N25, Charm min lines, SkewBot F2
(follow), N20 trigger.
Nothing has reached the bar for a default change (≥ 15 days AND forward-tested): the only ≥ 15-day items are lean (no) and M2
(14/16, but only 4 forward days).
Requests that need APPROVE (repeated): (1) new-positions cumulative volume = current session only + 09:30 OI — 3 Dec shows it is
structural (no restart; the recorder simply ran overnight) and as coded the flag is nearly silent (2 flags) on such days;
(2) memory margin (86 % of the cap again despite the compact store); (3) refresh main's core/data/volland_alerts_track.json
with the full-day 2 Dec + 3 Dec rows from this branch.

## §31 · 4 Dec — daily research run #9 (scheduled; scoring only, nothing in the app changed)
**Data: THIN close copy.** Release data-2026-12-04 holds only trishula_day_20261204_close.zip (6.6 MB vs 59 MB on 3 Dec); the
12:00 / 14:00 / 15:30 / 15:50 copies shipped ok but were deleted after the close, as designed. Cause = the two deploys during
RTH: lean saves run every 15 min from 09:30 to **15:32 and then stop** (v0.47.0, committed 15:03 ET); the state-branch commit
clock changes at 15:51 (new container; it shipped the 15:50 copy at 15:54); v0.47.1 (committed 15:56) restarted it again and the
close container **started 15:58** (uptime 13.4 min at 16:11, rss 963 / peak 1,171 MB, container 1,855 / peak 2,058 of 3,072
MB = 67 %, mem_thins 1, errors 1 → memory was NOT the cause). What the close copy has: the vendor replay (217,507 prints =
220 k RTH prints vs 1.79 M on 3 Dec, **~12 %**, denser toward the close; 92 % of replayed prints have no delta), full 1-min
backfill (180 contracts) and 5-min candles (471 legs) for the whole day, ES prints 09:30–16:00, SPX 1-min, but **chain
snapshots only from 15:58** and the book (OI) at 15:59.
**The lean file is intact**: live 09:30–15:32 (same per-hour sums in the 15:32 and the final version), replay after 15:32.
Consequences: everything that needs the intraday chain is NOT scorable for 4 Dec (Terrain H1/H2/H3/TG, Volland replay,
SkewBot, N17, N23); print-based order-flow numbers for 4 Dec (H4–H6, unusual, extremes, Signals' bid/ask split) run on a 12 %
sample and are marked "thin". DT v2 runs on the full backfill candles (offline counts = the app's own dt2_scorecard: 4 follow,
13 initiation) → usable.
**Second data problem: the release history is being pruned** — 16 Nov is gone today (12 Nov went yesterday); 10 releases are
left (18 Nov – 4 Dec). Every zip-based tally is stuck at ~10 days and can never reach the 15-day bar unless the zips are kept
somewhere (needs a decision — see the end). Changes caused only by 16 Nov dropping out are marked "(−16 Nov)".
**Third: state/unusual/2026-12-04_SPX.json was written by the restarted container from the replay** (2,723 single-leg orders
in the first half-hour vs 61,396 on 3 Dec; cross median 41.7 vs 19). UN.cuts pools by count so its weight is small, but it
takes one of the 10 history slots for the next 10 sessions.
state/calls/ still does not exist (9th run). Market (Yahoo ^GSPC): open 7351.69 (**gap −54.3** vs 7405.98), high 7372.14
(09:34), low 7269.20 (15:25), close 7297.07 (**−108.9, −1.47 %**) — trend-down day, gap never filled.
Scripts / prereg / outputs: research/daily/2026-12-04/ (prereg.txt written 16:53 ET before N26–N28 ran; N29 addendum 17:10 ET,
forward only). App code = v0.47.1. Days: lean 17 (5 Nov – 4 Dec), zips 10 (18 Nov – 4 Dec, 4 Dec thin).
Since §30: the user APPROVED (4 Dec) all three standing requests — new positions session-only volume + 09:30 OI (v0.47.0),
memory guard 65 / 78 %, Volland track refresh. The track on main now equals research/2026-12-03's copy.

a) LEAN (single-leg 0DTE, **17 days**, null = 200 time-shifted-flow runs)
   rule  total   days up  trades  all-prints  null p50/p95  pctile   4 Dec
   A    +321.7    7/17      28     −138.5    −149 / +378     92 %   **+22.1** (2 trades)
   B    −278.9    8/17     180      +50.5    −263 / +235     46 %   **+52.7** (8)
   D    −111.7    7/17     121     −109.0    −404 / −4       88 %    −39.8 (6)
   E    −465.4    6/17     149     −215.2    −160 / +265     10 %     −9.4 (8)
   A now passes 4 of the 5 locked tests (≥15 days ✓, total > 0 ✓, both halves > 0 ✓ (5–18 Nov +211, 20 Nov – 4 Dec +111),
   all prints worse ✓) and fails only the null: 92nd pctile vs 95 needed. Still 2 trades/day and carried by 5 Nov (+204) and
   25 Nov (+169); without them −51. **Not an APPROVE** — but it is the closest any lean rule has been.
   E neighbourhood (17-day totals), X × cooldown 5/7/10/12/15:
     X .10: −50 −192 +17 −174 +139 · .125: −192 −198 −139 −123 −91 · .15: −386 −528 −465 −421 −257 · .175: ≤ −474 · .20: ≤ −331
   E (X .15 / cool 10) is in the valley, 10th pctile of its null. No plateau anywhere (X .10 still flips sign with cooldown).
   Rolling-window lean (win 10–30): 0–22 trades in 17 days, all ≤ 0.
   M1 money-state flips: 242 flips · edge vs drift −0.07 / −0.46 / −0.40 at 10/20/30 · 7/17 days + → **NO EDGE** (17 days).
   **F2 (M2), forward day 5: WRONG** (money +1 against a −54.3 gap; SPX 09:35→10:35 −55.9). Forward **3/5**; 17-day 14/17
     (82 %; agree-with-gap 89 % n 9, against-gap 75 % n 8 — the against-gap side has now lost 2 of its last 3).
   **F3 (N24, opening money → 15:50), forward day 1: WRONG** (−70.7). 17-day hit 71 %, mean +37.8, but 1/6 since 25 Nov.
   N4 morning lean → afternoon: 12/17 (71 %; 4 Dec AM +1,518 → PM −52.0, wrong — second wrong day in a row).
   N6 first-hour break + lean: +12.5 over 16 (56 %; 4 Dec +1.1). N11 ORB30: 16 trades · 56 % · edge vs drift −3.2 → nothing.
b) DT tab (10 zip days (−16 Nov), recomputed offline; edge20 = fw20 − same-day random; 4 Dec Signals on thin prints)
   DT v2 follow 31 sig · edge20 +1.0 · 6/9 days + · **4 Dec 4 sig · +0.1, all GEX<0** → follow & GEX>0 16 sig · +3.7 · 3/4 days
     (no GEX>0 day today; unchanged).
   DT v2 initiation 126 · −2.3 · **2/10 days +** (4 Dec 0.0, 13 sig) → consistently negative (also as S5).
   S1 middle/more 238 · +2.2 · edge30 +3.3 · **6/10** (4 Dec −2.7, 26 sig — 4th non-positive day in five) · S1 fewer +1.1 (5/10).
   **S6 fewer 91 · +3.4 · edge30 +6.1 · 10/10 on these days** (4 Dec 7 sig · +4.3, thin) → with 12 Nov (−) and 16 Nov (+) from
     earlier runs: **11 of 12 days**. S6 more 76 · +2.5 · 7/10 · S6 middle 70 · +2.4 · 6/10. S7 more 61 · +2.6 · 7/9 (4 Dec
     +7.0). S4 middle 32 · +1.3 · 7/9. S3 ≈ 0.
c) ORDERFLOW
   Extremes: 5 events on 4 Dec (all "follow the low", raw −11.3) but the walk-forward verdict was SIT OUT both ways → no trade.
     Cumulative WF unchanged: sess off 19 trades −158.7, sess on 17 −45.4 → no value.
   Unusual flags, **app code v0.47.1 (= the N16 fix now in the app)**, walk-forward cut-offs, SPX 20 min, edge vs same-day
     same-direction orders (pooled / day-avg / days +), 10 days 18 Nov – 4 Dec:
     new positions, drop mid OFF (default): 458 · +1.18 / +0.83 · 7/10 · drop mid ON 368 · **+1.83 / +1.51 · 8/10**
       4 Dec (thin): 40 flags · +0.76 (dm ON 31 · +2.18, hit 58 %). With the first-snapshot OI instead of 09:30 OI (uv44):
       dm ON 339 · +2.64 / +2.33 · 9/10 — the OI choice moves the number more than a day does.
     big orders 9 days · 648 · −0.16 pooled · 4/9 → no. paying up 7 days · 65 · +4.08 · 3/7. bursts 9 days · −0.01 · 6/9 → no.
   Pre-registered 25 Nov, OUT OF SAMPLE now 6 days (25, 30 Nov, 1, 2, 3, 4 Dec; 4 Dec thin), 20 min, + = the rule made money
   (in-sample now 3–4 days (−16 Nov)):
     H4 fade biggest orders     OOS −1.26 (575, 3/6) ✗ · 30 min −2.26 (2/6) ✗✗
     H5 PM sold calls follow    OOS +0.28 (13,136, 4/6) — 4 Dec negative; 30 min −0.24 (2/6)
     H6 AM bought puts fade     OOS −0.08 (7,260, 4/6) — 4 Dec negative; 30 min +0.99 (4/6)
     AM bought calls follow     OOS −1.76 (9,894, 1/6) ✗✗
     None of these survives 6 OOS days at a size that matters (cost below).
   **Random-entry cost baseline — methodology fix.** The old estimator (random call OR put) moves with the random draw: re-run
     today it gave −0.14 pts/contract (yesterday −1.11 on nearly the same days); over 20 seeds its mean ranges −1.04 … −0.30
     (sd 0.24). New estimator (cost2.py): at each sampled minute buy BOTH the 1-ITM call and put (the SPX move cancels), per-
     day seed so adding a day doesn't re-draw the others → **−0.53 pts per contract (median −0.75)** on the 9 full days, spread
     0.31; only 20 Nov (a vol-expansion day) was positive. Use −0.5 to −0.75 as the hurdle any flow rule has to beat per contract.
   ES 5-min net delta $ vs SPX: same-bar +0.16 cumulative (4 Dec +0.25); next bar +0.03 (4 Dec −0.06) → nothing predictive.
d) SPX BB disconnect z (archive rebuilt from trishula-state history: 17 Nov – 4 Dec, 12 sessions; 4 Dec 12 episodes)
   z<−2 (width cheap): e15 +3.0 (8/12) · e30 +1.2 (7/12) · e60 **+1.6 (9/12; 4 Dec +7.8)** — the three-day losing run ended.
   z>+2 (width rich):  e15 −0.1 (6/12) · e30 +0.8 (7/12) · e60 −1.8 (4/12 +).
   N17 straddle trade: 4 Dec not scorable (no chain) → unchanged: buy on z<−2 −1.91 (2/6), sell on z>+2 −0.45 (3/7) → FAILS.
e) TERRAIN
   (i) No VolSignals/Dan screenshots reach this scheduled run → shape score skipped; sign-source tally unchanged (24 Nov naive,
       25 Nov signed/opening, 2 Dec opening book Total / single-leg 0DTE).
   (ii) 4 Dec has no intraday chain → H1/H2/TG not run (TG cumulative = §30). H3 re-run on the 10 zips (−16 Nov):
        Gamma: A MAX 1 · B MAX 5 · 80 % vs null 74 % (2 days); A/B MIN lost its only day (16 Nov) → too few to judge.
        Delta Change: 0 resolved touches. Charm B MIN 26 · 42 % vs null 58 % · 3/8 days → not a reversal level.
f) VOLLAND (v0.45.0 alerts replayed via VA.states → VA.alerts → VA.grade)
   **4 Dec: not replayable** — VA.states needs the 0DTE chain, which starts at 15:58 → 0 steps. No 4 Dec rows; the track file is
   unchanged and **main's copy (refreshed in v0.47.0) is current → nothing to APPROVE**. H7/H8/H9 day 2: no events.
   Paradigm-at-10:30 (S2) unchanged: GEX/Anti-GEX direction 0/1; Sidial range 58.6 (4 days) vs BofA 42.2 (1 day).
g) SKEWBOT-style surface: 4 Dec no chain → no checkpoints. Cumulative re-run (−16 Nov: baseline now 18/20/23 Nov, scored 25 Nov
   – 3 Dec, 5 days): BULL 85 · +6.6 @30 vs drift +4.9 (edge +1.7) · 3/4 days · BEAR 62 · −14.8 @30 · 34 % right (wrong way) ·
   RANGE 7 · +0.6 · WHIPPY 3 · +7.0. Flex: F2 negative on 6/6 days with an F2 (−7.4 @30) → H10 (fade F2) still the only live
   lead; F1 −3.2 @30. Still no edge.
h) NEW IDEAS (pre-registered 16:53 ET in prereg.txt before running; n26n28.py)
   **N26 1DTE first-hour money → 10:30–15:50: FAIL** — 17 days · hit **29 %** · mean +15.5 (carried by 5 Nov / 20 Nov / 25 Nov
     big days) · always-long −3.6. The 0DTE money over the same hour: 53 %, +19.1. The 1DTE sign agrees with 0DTE only 53 % of
     the time. Its fade would be right 71 % but loses on average (−15.5) — not a lead.
   **N27 gap confirmed at 10:30 → 15:50: FAIL** — 11 gap days (≥0.4 %) · hit 55 % · mean −9.6 (confirmed 7 · −12.9;
     unconfirmed 4 · −3.7). 4 Dec was a confirmed gap-down that paid +17.7, but 25 Nov (−173) dominates.
   **N28 extreme money minutes (99th pct, walk-forward), follow 15 min: FAIL** — 46 signals on 10 days · hit 33 % · edge pooled
     **−2.73** · 2/10 days > 0. 4 Dec: 10 signals, 9 of them buying into a falling market, edge −6.4. At the 95th pct: +0.45,
     8/14 (noise). The FADE side is +2.73 pooled, 8/10 days — found in-sample, so registered as **N29, forward only from 7 Dec**
     (addendum in prereg.txt).
   Re-runs: N21 50 % → FAIL · N22 fade the gap 10:00→12:00 15 days · 27 % · −16.7 → FAIL (4 Dec +0.3) · N19 12 days · 33 % ·
     −3.8 → FAIL · N25 fade divergence 24 · edge +2.47 · 6/12 days → FAIL (needs 60 %) · N23: forward day 1 NOT scorable (no
     10:30 chain).
Verdict: Lean A is one test short (92nd vs 95th null pctile) on 17 days — keep counting, no default change. Standing on zip
days: **S6 fewer 11/12 days** (the best-holding item; it needs 3 more days for the 15-day bar), unusual new positions as coded
in v0.47 (dm ON 8/10), S7 more 7/9, SPX BB cheap side 60 min (9/12). Forward: F2 3/5, F3 0/1, H7 1/1, H10 1/1, H5/H6 4/6 OOS
(tiny). Failed today: N26, N27, N28 (follow), M1 (17 days), H4 OOS, AM calls OOS. Nothing has reached "≥ 15 days AND forward-
tested".
Decisions for the user (each needs APPROVE): (1) **keep the day zips** — the releases are being pruned to ~10, so zip-based
tests can never reach 15 days (options: stop deleting old data-* releases, or let the research run copy each close zip to a
separate archive release); (2) **no deploys between 09:25 and 16:15 ET** (or force a ship before a deploy) — today's two
afternoon deploys cost the full tape, the chain and the 15:30/15:50 copies; (3) drop or mark the thin state/unusual/2026-12-04
baselines (SPX/ES) so they don't sit in the next 10 sessions' cut-offs.

## §32 · 7 Dec — daily research run #10 (scheduled; scoring only, nothing in the app changed)
**Data: THIN close copy again (2nd day running), this time with NO deploy.** Release data-2026-12-07 holds only
trishula_day_20261207_close.zip (5.6 MB). The intraday copies shipped fine — 12:00 (32.8 MB), 14:00 (47.1), 15:30 (45.4),
**15:50 (48.0 MB, ok at 15:50:42)** — and were deleted after the close, as designed. Then the recorder **went silent right
after the 15:50 ship**: the state branch has no commit at all (not even the 1-min SPX BB history) from 15:50:42 to 16:13;
the close container **started 16:12:23** (status.json: uptime 1.4 min, rss 872 / peak 1,113 MB, container 1,759 / peak 2,008
of 3,072 MB, mem_thins 1, errors 1, mem_log only from 16:12). No commit on main since v0.47.1 (4 Dec) → not a deploy. The
old container's memory is not in the copy, so the cause can't be proven; the timing (dies within a minute of the 15:50 zip +
upload, and on 4 Dec the container also changed at 15:51) points at the 15:50 ship itself — e.g. the zip/upload pushing a
~2.3–2.6 GB container (3 Dec close: 2,274 / peak 2,649) over the 3,072 MB cap. **Then the restarted container shipped a 5.6 MB
close and deleted the 48 MB 15:50 copy** — the delete-after-close logic does not check that the close is at least as full as
the copy it deletes. What the close copy has: replay prints only (209,749 — of which 37,364 SPX 0DTE RTH ≈ 7 % of a full day),
1-min backfill (182 contracts) and 5-min candles for the day, SPX 1-min, ES prints 09:30–16:00 (26,169, but only 3,722 in the
first hour vs 5–7 k on full days → partly thin too), **chain snapshots only 16:12–16:13**, book "waiting" (no OI).
**The lean file is intact**: live 09:30–15:49 (per-hour sums 09–14 h identical in the 15:49 commit and the final file),
replay 15:50–15:59. Not scorable today (intraday chain needed): Terrain H1/H2/H3/TG, Volland replay (VA.states → 0 steps),
SkewBot, N17, N23, H10/H11. Print-based numbers for 7 Dec (H4–H6, unusual, extremes, Signals' bid/ask split) are on a thin
sample and marked "thin". DT v2 runs on backfill candles → usable.
**Release pruning continues**: 18 Nov is gone today (12 Nov, 16 Nov earlier); 10 releases left (20 Nov – 7 Dec), 2 of them thin.
Changes caused only by 18 Nov dropping out are marked "(−18 Nov)". state/calls/ still does not exist (10th run).
Market (Yahoo ^GSPC): open 7259.10 (**gap −38.0** vs 7297.07), high 7265.63, low 7200.67, close 7222.54 (**−74.5, −1.02 %**) —
second trend-down day; gap never filled. BB history is written live (to 15:47 today) — but its rolling window had already
dropped the RTH part of the 7 Dec straddle series from the longest sampled copy; bbmerge.py now unions the archive with the
live file per timestamp (fix for the archive, research only).
Scripts / prereg / outputs: research/daily/2026-12-07/ (prereg.txt written 17:00 ET before N30–N32 ran). App code = v0.47.1.
Days: lean 18 (5 Nov – 7 Dec), zips 10 (20 Nov – 7 Dec; 4 + 7 Dec thin).

a) LEAN (single-leg 0DTE, **18 days**, null = 200 time-shifted-flow runs)
   rule  total   days up  trades  all-prints  null p50/p95  pctile   7 Dec
   A    +309.0    7/18      31     −146.4    −114 / +322     94 %    −12.7 (3 trades)
   B    −328.2    8/18     190      +27.1    −239 / +215     38 %    −49.3 (10)
   D    −181.3    7/18     133     −166.1    −458 / +3       80 %    −69.6 (12)
   E    −508.3    6/18     160     −241.7    −187 / +260     12 %    −42.9 (11)
   A: ≥15 days ✓, total > 0 ✓, both halves > 0 ✓ (5–20 Nov +211, 23 Nov – 7 Dec +98), all prints worse ✓, null 94th pctile ✗
   (95 needed; was 92). Without 5 Nov (+204) and 25 Nov (+169): −64. Still one test short, still two days carry it → **no APPROVE**.
   E neighbourhood (18-day totals), X × cooldown 5/7/10/12/15:
     X .10: −62 −197 +19 −174 +102 · .125: −188 −189 −142 −108 −108 · .15: −466 −616 −508 −464 −306 · .175: ≤ −524 · .20: ≤ −391
   → E sits in the valley; X .10 still flips sign with the cooldown = spike, no plateau. Rolling-window lean: ≤ 25 trades, all ≤ 0.
   M1 money-state flips: 252 flips · edge vs drift +0.10 / −0.21 / −0.21 at 10/20/30 · 8/18 days + (7 Dec +4.8) → **NO EDGE**.
   **F2 (M2), forward day 6: RIGHT** (money −1 with a −38.0 gap; 09:35→10:35 −3.1, tiny). Forward **4/6**; 18-day 15/18 (83 %;
     agree-with-gap 90 % n 10, against-gap 75 % n 8).
   **F3 (N24, opening money → 15:50), forward day 2: RIGHT** (+36.2). Forward 1/2; 18-day hit 72 %, mean +37.7.
   N4 morning lean → afternoon: 12/18 (67 %) — 7 Dec wrong (AM +2,364 → PM −14.6), **third wrong day in a row**.
   N6: +12.9 over 17 (59 %; 7 Dec +0.4). N11 ORB30: edge vs drift −2.9 → nothing.
b) DT tab (10 zip days (−18 Nov), recomputed offline; edge20 = fw20 − same-day random; 7 Dec Signals on thin prints)
   DT v2 follow 31 sig · edge20 +3.0 · 7/9 days + (**7 Dec 1 sig · +17.2**, GEX<0) · follow & GEX>0 16 · +3.7 · 3/4 (no GEX>0 day).
   DT v2 initiation 128 · −1.6 · **3/10 days +** (7 Dec 17 sig · +1.0) → still negative overall (also as S5).
   S1 middle/more 242 · +2.4 · edge30 +3.0 · 7/10 (7 Dec +1.1) · S1 fewer +1.4 (6/10).
   **S6 fewer 83 · +2.7 · edge30 +5.4 · 9/10** — **7 Dec negative at 20 min** (4 sig · −3.5; edge30 +1.1; thin prints) → with
     12 Nov (−), 16 Nov (+), 18 Nov (+) from earlier runs: **11 of 13 days**. S6 more 74 · +2.4 · 7/10 · S6 middle 68 · +2.3 · 6/10.
   S7 more 71 · +2.4 · 7/9 (7 Dec +1.9). S4 middle 32 · +3.2 · 8/9 (7 Dec 1 sig +17.2). S3 ≈ 0 (7 Dec −).
c) ORDERFLOW
   Extremes: 5 events on 7 Dec (all "follow the low", raw −35.7), WF verdict SIT OUT both ways → no trade. WF cumulative
     unchanged: sess off 19 trades −158.7, sess on 17 −45.4 → no value.
   Unusual flags, app code v0.47.1 (n16.py), walk-forward cut-offs, SPX 20 min, edge vs same-day same-direction orders
     (pooled / day-avg / days +), 10 days 20 Nov – 7 Dec:
     new positions, drop mid OFF (default) 417 · +1.23 / +0.87 · 7/10 · **drop mid ON 335 · +1.89 / +1.52 · 8/10** (7 Dec thin:
     dm ON 29 · +1.34, hit 66 %; dm OFF 34 · +1.38). big 653 · −0.18 · 4/10 → no. burst −0.04 · 6/10 → no. pay 7 days · +4.1 · 3/7.
   Pre-registered 25 Nov, OUT OF SAMPLE now 7 days (25, 30 Nov, 1, 2, 3, 4, 7 Dec; 4 + 7 Dec thin), 20 min:
     H4 fade biggest orders  OOS −0.55 (651, 4/7) ✗ · H5 PM sold calls follow +0.20 (13,262, 4/7; 7 Dec −) · H6 AM bought puts
     fade −0.20 (7,357, 4/7; 7 Dec −) · AM bought calls follow −1.67 (1/7) ✗✗. None beats the cost hurdle below.
   Cost baseline (cost2.py, call+put pair, per-day seed): **−0.51 pts/contract (median −0.70)** on the 8 full days; 7 Dec −0.68.
   Old single-leg estimator: −0.81 (20-seed sd 0.18). Hurdle stays −0.5 … −0.75 per contract.
   ES 5-min net delta $ vs SPX: same-bar +0.14, next bar +0.04 (7 Dec +0.03 / +0.10) → not predictive.
d) SPX BB disconnect z (archive 17 Nov – 7 Dec, 13 sessions; 7 Dec 11 episodes, 4 cheap / 7 rich)
   z<−2 (cheap): e15 +2.7 (8/13) · e30 +1.0 (7/13) · e60 +1.4 (**9/13**; 7 Dec −2.5).
   z>+2 (rich):  e15 −0.3 (6/13) · e30 +0.2 (7/13) · e60 −1.9 (4/13 +; 7 Dec −3.3).
   N17 straddle trade: 7 Dec not scorable (no chain) → unchanged, FAILS.
e) TERRAIN — no VolSignals/Dan screenshots reach this run (sign-source tally unchanged: 24 Nov naive, 25 Nov signed/opening,
   2 Dec opening book Total / single-leg 0DTE). 7 Dec has no intraday chain → H1/H2/H3/TG not run; cumulative = §30/§31.
f) VOLLAND — **7 Dec not replayable** (chain from 16:12 → VA.states 0 steps). No rows; track file unchanged and equal to main's
   copy (checked: no diff) → **nothing to APPROVE**. H7/H8/H9 day 3: not scorable. Paradigm-at-10:30: not scorable.
g) SKEWBOT-style surface: 7 Dec no chain → no checkpoints; cumulative unchanged (no edge; H10 still the only live lead).
h) NEW IDEAS (pre-registered 17:00 ET in prereg.txt before running; n30n32.py)
   **N30 afternoon money (13:00–14:59) → 15:00–15:50: FAIL** — 13 full-length days · hit 54 % · mean −1.21 (always-long +1.02).
   **N31 morning price/money divergence → money side 11:00–13:00: FAIL** — 9 divergence days · hit **22 %** · mean +2.8 (one day,
     25 Nov +112, makes the mean positive). Control: on the 8 days price and money AGREE, following price 11–13 h was right 75 %,
     +14.3 — found in-sample, so registered as **N33, forward only from 8 Dec** (below), not counted.
   **N32 ES options first-hour delta $ → 10:30–15:50: FAIL** — 9 days (7 Dec skipped: 3,722 ES prints in the hour) · hit 56 % ·
     mean +1.1. The SPX 0DTE money over the same hour on the same days: 67 %, +39.5 (sign agreement 89 %) — ES adds nothing.
   **N29 (fade extreme money minutes, forward from 7 Dec) day 1: +3.1** (5 signals; the follow side −3.1). Forward 1/1 day.
   Re-runs: N28 follow 51 sig · −2.76 · 2/11 → FAIL · N26 hit 33 % → FAIL · N27 12 gap days · 58 % · −6.5 → FAIL (7 Dec +27.7) ·
     N22 fade the gap 25 % · −16.9 → FAIL · N19 31 % → FAIL · N25 fade divergence 25 · +2.35 · 6/13 → FAIL.
   ADDENDUM N33 (written 17:20 ET after N31 ran — FORWARD ONLY, first scored day 8 Dec): at 11:00, if sign(P) == sign(M) with
     N31's exact P and M, follow sign(P) from the 11:00 close to the 13:00 close; no |P| floor. PASS after >= 10 forward days if
     hit >= 65 % AND mean > +3.
Verdict: nothing new holds. Lean A 94th pctile (one test short, two days carry it). S6 fewer slipped to 11/13 days (7 Dec −, on
thin prints) — still the best-holding item but now 2 losing days; it needs 2 more zip days for 15 and the zips are being pruned.
Unusual new positions dm ON 8/10, BB cheap side 60 min 9/13. Forward: F2 4/6, F3 1/2, N29 1/1, H7 1/1, H10 1/1. Failed today:
N30, N31, N32. Nothing has reached "≥ 15 days AND forward-tested" → no default change proposed.
Decisions for the user (each needs APPROVE; (1)–(2) repeat §31 and got more urgent):
(1) **Never delete an intraday copy unless the close copy is at least as large** (or keep the 15:50 copy always) — today the
    restarted container's 5.6 MB close replaced the 48 MB 15:50 copy. A one-line size check in the ship/cleanup step.
(2) **Find why the recorder dies at ~15:50** (2 days running; today without a deploy) — candidates: memory spike in the 15:50
    zip/upload (mem guard 65/78 % may not cover the zip buffer), or the ship blocking the event loop until a health check kills
    it. Suggest: log rss/container_mb right before and after each ship to state/, and stream the zip to disk instead of memory.
(3) **Keep the day zips** — releases are pruned to 10; zip-based tests can never reach 15 days (stop deleting old data-* releases,
    or copy each close zip into one archive release).
(4) Drop / mark the thin state/unusual baselines for 4 Dec and 7 Dec (SPX/ES) so they don't sit in the next 10 sessions' cut-offs.

## §33 · 8 Dec — daily research run #11 (scheduled; scoring only, nothing in the app changed)
**Data: FULL close copy — the first full day since 3 Dec.** v0.48.0 (approved 8 Dec) was deployed at 07:02 ET, before the
open; the recorder then ran **without a restart 07:02–16:11** (status.json: uptime 548 min, rss 1,142 / peak 1,253 MB,
container 2,008 / **peak 2,118 of 3,072 MB** (69 %), prints 1,824,657, chain snapshots 07:04–16:11 (181), ES prints 32,413,
book with OI). **The 15:50 ship went through** (ship_log: container 2,001 → 2,022 MB before/after; 12:00 1,665, 14:00 1,919,
15:30 1,950, close 1,980 / 1,996) — the memory logging added in v0.48.0 works, and the margin at every ship was ≥ 1,050 MB.
Release data-2026-12-08 holds trishula_day_20261208_close.zip (47.8 MB); the 15:50 copy (46.2 MB) was smaller than the close
and was deleted — exactly the v0.48.0 rule. **Pruning has stopped**: 20 Nov is still a release (11 releases now).
status.json also shows mem_thins 10 and errors 10 (counts only; no error text in the copy) — worth a look in the app's
diagnostics panel, not a data problem for research. state/calls/ still does not exist (11th run). state/unusual/2026-12-04 and
2026-12-07 (SPX + ES) now carry "thin": true; 8 Dec's baseline is normal.
Market (Yahoo ^GSPC + spx1m): open 7235.29 (**gap +12.75** vs 7222.54), **high 7270.10 at 09:52**, gap filled before 11:00,
**low 7204.89 at 11:06**, close 7257.08 (**+34.5, +0.48 %**) — up-spike, a 65-pt slide into late morning, afternoon grind up.
**No SPX BB item was read or scored (user, 8 Dec)** — bb_history / the BB archive / N17 / N20 / N23 are out of this run.
Scripts / prereg / outputs: research/daily/2026-12-08/ (prereg.txt written 16:50 ET before N34–N36, addendum N37 16:55 ET).
App code scored = origin/main v0.48.0. Days: lean 19 (5 Nov – 8 Dec), zips 11 (20 Nov – 8 Dec; 4 + 7 Dec thin).

a) LEAN (single-leg 0DTE, **19 days**, null = 200 time-shifted-flow runs)
   rule  total   days up  trades  all-prints  null p50/p95  pctile   8 Dec
   A    +352.9    8/19      32     −118.6    −124 / +353     95 %    **+43.9** (1 trade)
   B    −328.9    8/19     197      +49.9    −248 / +229     37 %     −0.7 (7)
   D    −228.8    7/19     141     −152.3    −436 / −48      77 %    −47.5 (8)
   E    −569.5    6/19     168     −275.6    −228 / +208      6 %    −61.2 (8)
   A: ≥15 days ✓, total > 0 ✓, both halves > 0 ✓ (5–20 Nov +211, 23 Nov – 8 Dec +142), all prints worse ✓, null: **95th
   pctile — exactly on the line** (352.9 vs p95 353.2), was 94. Without 5 Nov (+204) and 25 Nov (+169): −20. 8 of 19 days up,
   ~2 trades/day. It passes the written tests by a hair and still fails the concentration check → **no APPROVE yet**; if it
   stays ≥ 95 % for the next 5 forward days with ≥ 3 of them up, it is worth one.
   E neighbourhood (19-day totals), X × cooldown 5/7/10/12/15:
     X .10: −41 −213 −4 −235 +60 · .125: −147 −171 −136 −105 −113 · .15: −507 −658 −570 −499 −352 · .175: ≤ −525 · .20: ≤ −392
   → E (−570) sits in the valley again; X .10 still flips sign with the cooldown = spike, no plateau. Rolling-window lean ≤ 26
   trades, all near 0. Nothing to change.
   M1 money-state flips: 263 flips · edge vs drift −0.01 / −0.49 / −0.56 at 10/20/30 · 8/19 days + (8 Dec −6.8 @20, 11 flips)
     → **NO EDGE** (random times +0.03).
   **F2 (M2), forward day 7: WRONG** (money +1 with a +12.8 gap; 09:35→10:35 −12.9 — the gap filled). Forward **4/7**; 19-day
     15/19 (79 %; agree-with-gap 82 % n 11, against 75 % n 8).
   **F3 (N24, opening money → 15:50), forward day 3: RIGHT** (+10.7). Forward **2/3**; 19-day hit 74 %, mean +36.3.
   N4 morning lean → afternoon: 13/19 (68 %) — 8 Dec right (AM +4,725 → PM +24.1) after three wrong days.
   N6 first-hour break + lean: +28.1 over 18 (61 %; 8 Dec +15.2). ORB30 (N11) nothing.
b) DT tab (11 zip days, recomputed offline; edge20 = fw20 − same-day random)
   DT v2 follow 33 sig · edge20 +2.9 · edge30 +3.8 · 8/10 days + (**8 Dec 2 sig · +1.3**, GEX>0 share 0.56) · follow & GEX>0
     18 · +3.4 · **4/5** days.
   DT v2 initiation 143 · −1.6 · **3/11 days +** (8 Dec 15 sig · −1.3) → negative (also as S5: 3/11).
   S1 middle/more 269 · +2.2 · edge30 +2.7 · **8/11** (8 Dec +0.7) · S1 fewer +1.3 (7/11).
   **S6 fewer 88 · +2.9 · edge30 +5.4 · 10/11** (8 Dec 5 sig · **+6.0**) → with 12 Nov (−), 16 Nov (+), 18 Nov (+) from earlier
     runs: **12 of 14 days**. S6 more 84 · +2.4 · 8/11 · S6 middle 78 · +2.3 · 7/11.
   S7 more 78 · +2.5 · 8/10 (8 Dec +3.2). S4 middle 34 · +3.1 · 9/10 (8 Dec 2 sig +1.3). S3 ≈ 0.
c) ORDERFLOW
   Extremes: 3 events on 8 Dec (all "follow the low", raw −3.7), WF verdict SIT OUT both ways → no trade. WF cumulative
     unchanged: sess off 19 trades −158.7, sess on 17 −45.4 → no value.
   Unusual flags, app code **v0.48.0** (n16.py now leaves the thin 4 + 7 Dec baselines out of the cut-offs, as the app does),
     walk-forward cut-offs, SPX 20 min, edge vs same-day same-direction orders (pooled / day-avg / days +), 11 days:
     new positions, drop mid OFF (default) 450 · +0.85 / +0.36 · 7/11 · **drop mid ON 354 · +1.66 / +1.16 · 8/11**
     (8 Dec: dm ON 19 · **−2.39**, hit 47 %; dm OFF 25 · −4.11). big 724 · +0.02 · 4/11 → no (8 Dec +2.0). burst ≈ 0 · no.
     pay 8 days · +4.4 pooled · 4/8 (8 Dec 5 · +8.1). The thin-baseline exclusion changed big/burst slightly, not "new".
   Pre-registered 25 Nov, OUT OF SAMPLE now 8 days (25, 30 Nov, 1, 2, 3, 4, 7, 8 Dec; 4 + 7 Dec thin), 20 min:
     H4 fade biggest orders OOS −0.56 (702, 4/8) ✗ · H5 PM sold calls follow **−0.12** (16,293, 4/8; 8 Dec −) · H6 AM bought
     puts fade **−0.51** (9,426, 4/8; 8 Dec −) · AM bought calls follow −1.66 (1/8) ✗✗. **All four are now ≤ 0 out of sample**
     and none beats the cost hurdle → H4–H6 are dead; I'll stop reporting them daily unless you want them kept.
   Cost baseline (cost2.py, call+put pair, per-day seed): **−0.45 pts/contract (median −0.70)** on the 9 full days; 8 Dec −0.04
     (median −0.55). Old single-leg estimator over 20 seeds −0.63 (sd 0.17); single-leg 11-day −0.68. Hurdle −0.5 … −0.7.
   ES 5-min net delta $ vs SPX: same-bar +0.13, next bar +0.04 (8 Dec +0.05 / +0.08) → not predictive.
   Option-priced call log: state/calls/ still absent → nothing to score.
d) TERRAIN
   (i) No VolSignals/Dan screenshots reach this scheduled run → shape score skipped; sign-source tally unchanged (24 Nov naive,
       25 Nov signed/opening, 2 Dec opening book Total / single-leg 0DTE).
   (ii) H3 max/min lines (app defaults: naive, 0DTE+book .35, Vol-else-OI .25), re-run on the 9 zip days with a chain
       (20 Nov – 3 Dec + 8 Dec; 12/16/18 Nov zips are gone, so the totals differ from §30):
        Gamma: A MAX 2 touches (100 % vs null 100 %) · B MAX 6 · 83 % vs 79 % (1/3 days) → too few, no information.
        Delta Change: **0 resolved touches** on 9 days → the lines are practically never reached (as before).
        Charm B MIN 24 touches · 50 % reversal vs null 60 % · 4/8 days (8 Dec 2 touches · 100 % vs 58 %) → still below null
          (CI −36 % … +10 %). Not a reversal level.
   TG (400-config Gamma grid, H1' field at spot vs next-60-min range, H2' toward the nearest zero line; hourly
       checkpoints 10–15 h; re-run on the zips that have a chain: 23 Nov – 3 Dec + 8 Dec, 7–8 days, 37–38 checkpoints/config;
       20 Nov gives no rows): H1' rho min −0.38 · median −0.04 · max +0.23. Best = signed all · 0DTE+book (.35 or 1) · Volume ·
       Aggregate at −0.38 (same family as §30/§31, still never red at spot, no zero line nearby) vs max-null 5th pct −0.41 → **NO**.
       **Current default (naive · 0DTE+book.35 · Vol-else-OI .25 · Aggregate): rho −0.27** (was −0.15) · toward-zero 63 % (n 27)
       · red 51 %. For this one pre-specified config a within-day shuffle gives **p = 0.014**; per day 4 of 7 negative (8 Dec −0.66,
       30 Nov −0.80, 1 Dec −0.66, 2 Dec −0.60; 23 Nov, 25 Nov, 3 Dec positive). By family: Aggregate −0.22 vs Per-strike +0.03;
       naive −0.09, single-leg −0.04, opening +0.06, signed all +0.09. H2' toward-zero: max-null 95th pct 100 % → no information.
       Reading: "where the default Gamma field at spot is low/red, the next hour is wider" now holds for the default on its own
       (5th run leaning this way), but on 7 days → keep the default, nothing to change; the sign-source tally from the raw data
       still favours naive.
e) VOLLAND (v0.45.0 alerts, replayed exactly as tabs/volland.alerts_panel: VA.states → VA.alerts → VA.grade, 0DTE, full tape)
   **8 Dec** (66 steps: Sidial 23, Anti-GEX 20, mixed 14, GEX 5, BofA 4; open 7235.29, opening straddle 43.75):
     BIAS short 10:35 at 7233.4 → **+26.8 @30** (right) · BIAS long 11:25 at 7213.4 → **+18.2** (right) · BIAS short 12:10 at
     7233.9 → −2.2 · BIAS short 13:25 at 7244.6 → −3.6 (neither) · DEALER O'CLOCK buy 13:30 → +2.7 · **BREAK short 14:35 at 7243.4
     → −17.1, stop** · RANGE 11:45, ASIDE 12:45 / 14:20. No FADE, no OUT OF BOUNDS.
   Track (all rows, 12 Nov – 8 Dec; 4 + 7 Dec not replayable): BIAS 17 alerts · 13 graded · −99.6 · **avg −7.7 @30 · 31 % right**
     (was −14.2 / 22 %) · BREAK 9 · −90.7 · 8 stops / 0 targets · DEALER O'CLOCK 12 · +15.2 · 58 % · FADE 4 · +51.1 · 4/4 ·
     OUT OF BOUNDS 2 · −10.1.
   **Updated core/data/volland_alerts_track.json written on this research branch** (adds the three 8 Dec rows: BIAS 4 · +39.2 ·
     2 wins, BREAK 1 · −17.1 · stop, DEALER O'CLOCK 1 · +2.7; everything else unchanged; note updated). Main's copy still ends at
     3 Dec → **refreshing main's copy needs APPROVE** (data file only, no code).
   **Pre-registered 2 Dec (OOS from 3 Dec; 4 + 7 Dec not scorable):** H7 fade BIAS: 8 Dec 4 trades · **−39.2** (2/4 right) →
     OOS **5 trades · −21.6 · 3/5 right** (3 Dec +17.6). H8 fade BREAK: first event · **+17.1** ✓ → 1/1. H9 FADE: no event yet.
   S2 paradigm at 10:30 → rest of day: 8 Dec **Anti-GEX** (held only 30 % of steps) → short call, rest of day **+18.8 → wrong**.
     GEX/Anti-GEX direction now **0/3** OOS-style days. Range: Anti-GEX 59.8 today; Sidial days mean 58.6 (n 4); BofA 1 day 42.2
     → still too few for "BofA small vs Sidial large".
f) SKEWBOT-style surface (quote 25Δ tilt vs ATM, walk-forward half-hour averages from ≥ 3 previous days)
   With 18 Nov gone and 20 / 24 Nov carrying very few quote snapshots, the baseline days are now 20–25 Nov and the scored days
   30 Nov – 3 Dec + 8 Dec (5 days; earlier runs scored 24 Nov – 3 Dec on a different baseline, so totals moved):
   BULL (both under) 111 checkpoints · +4.6 @30 (+9.0 @60) vs day drift +2.5 · 69 % right · 3/5 days · BEAR 15 · +2.6 · 2/2
   days · RANGE 6 · range60 +0.2 vs same day · WHIPPY 2 · +11.4. **8 Dec: BULL all day (21) · −2.8 @30** (wrong at the
   checkpoints despite an up day — the V low came while BULL was on). Edge over drift ≈ +2 → no edge yet.
   Flex rules (days 4+): F1 34 · −4.4 @30 · 29 % right · F2 13 · −4.6 @30, −9.4 @60 · 31 % (negative on all 4 days with an F2) ·
   A2 7 · +4.0 · 29 % · A1 0. **8 Dec: F1 7 alerts · −4.3 @30 → H11 −4.3** (H11 OOS: 3 Dec +0.5 as logged in §30, 8 Dec −4.3 →
   mean −2.6 over 11 alerts) · **F2 no alert → H10 no event** (H10 OOS stays 1/1, +4.9).
g) NEW IDEAS (pre-registered 16:50 ET in prereg.txt before running; n34n36.py)
   **N34 gap filled by 11:00 → follow the fill 11:00–15:50: TOO FEW / failing** — 5 filled-gap days (|gap| ≥ 10) · hit 40 % ·
     mean −44.0 (8 Dec −47.1: filled, then went the gap's way). Control (unfilled gap → follow the gap): 9 days · 67 % · +6.8 —
     seen in-sample, not registered.
   **N35 first-hour gross 0DTE money → rest-of-day range: FAIL, badly** — 9 walk-forward days · hit **11 %** · the plain
     first-hour SPX range (control) **9/9 = 100 %**. Gross money is *negatively* correlated with the afternoon range
     (−0.46 over 14 days; first-hour range +0.59). Volatility clusters; the money count adds nothing (likely a trend in how much
     flow is recorded, not information).
   **N36 intraday momentum (sign of prev close → 10:00) → 15:30–close: FAIL — in the opposite direction**: 14 days · hit **7 %**
     · mean −8.3. The **fade was right 13 of 14 days** (+8.3/day; always long +1.0); 15:00–close the same way (fade 79 %, +11.1).
     That is in-sample, so it was registered at 16:55 ET as **N37** with two checks fixed before looking:
     **N37(a) on unseen history** (Yahoo ^GSPC 5-min, the 17 full sessions 13 Oct – 4 Nov that this project never used):
       **13/17 = 76 % right · mean +5.5 pts** (always long +0.25) → by the written rule (≥ 20 days) **TOO FEW**, but it held on
       data it was not fitted to. (b) forward on the lean file from 9 Dec, verdict after ≥ 10 days.
     Reading: on these 31 sessions the last half hour has given back part of the morning's move (prev close → 10:00) — the
     opposite of the published "intraday momentum" effect. It fits the 0DTE-heavy tape (dealer re-hedging into the close), but
     it is 31 days, mostly a falling-then-rebounding market. Nothing to trade until (b) has ≥ 10 days.
   Forward items: **N33 day 1: WRONG** (8 Dec P −25.3 and M −1,842 agree → short 11:00–13:00, SPX +37.0 → −37.0) → 0/1.
     **N29 day 2: −3.1** (4 signals; the follow side +3.1) → forward 2 days · 9 signals · pooled +0.3 · 1/2 days.
   Re-runs: N28 follow 55 sig · −2.74 · 3/12 → FAIL · N26 hit 32 % → FAIL · N27 12 gap days · 58 % · −6.5 → FAIL · N25 fade
     divergence 26 · −6.1 pts30 · edge +1.5 · 6/14 → FAIL (8 Dec −19.6).
Verdict: nothing new holds a default change. Closest: **S6 fewer 12/14 days** (8 Dec +6.0) — one more good zip day makes it
15, then it is worth an APPROVE discussion (it is a display tier, so "approve" = make "fewer" the S6 default); **Lean A at the
95th pctile** but carried by two days; unusual new positions dm ON 8/11 (8 Dec −). Forward: F2 4/7, F3 2/3, N29 1/2, N33 0/1,
H7 3/5 trades (−21.6), H8 1/1, H10 1/1, H11 −2.6. Dead: H4, H5, H6, AM calls (all ≤ 0 OOS), F1/F2/A1/A2 flex, DT initiation,
extremes WF, Charm / Delta Change lines, N34, N35, N36 (follow side). New forward: N37 (fade the morning into the close).
Decisions for the user (each needs APPROVE):
(1) **Refresh main's core/data/volland_alerts_track.json** from this branch (adds 8 Dec; main ends at 3 Dec). Data only.
(2) **state/calls/** has never been written (11 runs) — the option-priced call log can't be scored; either wire it up or drop
    it from this run.
(3) Optional: drop H4–H6 + AM calls from the daily report (dead out of sample, 8 days).
v0.48.0 check: deploy pre-market, no restart, 15:50 ship fine with logged memory, fuller-copy rule and no-pruning both working.

## §34 · 9 Dec — daily research run #12 (scheduled; scoring only, nothing in the app changed)
**Data: FULL close copy, second full day in a row.** v0.49.0 (Volland + SkewBot as written, APPROVE 9 Dec) was running all
session: status.json version 0.49.0, uptime 591 min at 16:11 (started ≈ 06:20 ET, **no restart**), rss 1,254 / peak 1,319 MB,
container 2,001 / **peak 2,065 of 3,072 MB** (67 %), prints 1,608,763, ES prints 26,957, SPY 0 (not recorded since v0.44.1).
mem_thins 8, errors 8 (counts only). ship_log: 12:00 19.9 MB (container 1,653 → 1,680) · 14:00 28.2 MB (1,868 → 1,870) ·
15:30 44.1 MB (1,988 → 1,999) · 15:50 43.2 MB (1,968 → 1,954) · close 45.8 MB · close#2 45.6 MB (2,001 → 1,959) — every ship
OK, margin ≥ 1,070 MB. Release data-2026-12-09 holds only trishula_day_20261209_close.zip (45.6 MB): the 15:30 / 15:50 copies
were smaller and deleted (v0.48.0 rule) → the close is the fullest copy. 12 releases now (20 Nov – 9 Dec, none pruned).
**state/skewbot/2026-12-09.json was written** (thin: false, 12 half-hour buckets, b 1–12 = 10:00–15:59 as SB.START/END
define) and it matches my offline SB.day_profile replay of the zip **exactly** (max |diff| 0 on all 7 keys) — the daily
SkewBot profile works. state/unusual/2026-12-09_SPX / _ES written (not thin).
(My replay crashed on the 20 Nov / 4 Dec zips — no step has a quote snapshot ≤ 10 min old, so stt has no q_atm — I checked
the tab: it guards with `if "q_atm" in stt`, so the app is fine; the guard is now in sb_written.py too.)
Market (spx1m / Yahoo ^GSPC): prev close 7257.08 · open 7239.39 (**gap −17.7**) · **high 7287.51 at 10:11** · slow slide,
then a plunge to the **low 7157.31 at 15:21** (−130 from the high) · **+100 in the last 38 minutes** · close 7258.07 (**+1.0**).
A 130-pt range day that ended flat; the whole day's range was made by the afternoon flush and the close squeeze.
**No SPX BB item was read or scored (user, 8 Dec).** H4/H5/H6/AM-calls and the call log are dropped (user APPROVE 9 Dec).
Scripts / prereg / outputs: research/daily/2026-12-09/ (prereg.txt written 16:52 ET before N38–N40 were coded; va_guide.py and
sb_written.py are new — the replays of the v0.49.0 rules). App code scored = origin/main v0.49.0. Days: lean 20 (5 Nov – 9 Dec),
zips 12 (20 Nov – 9 Dec; 4 + 7 Dec thin).

a) LEAN (single-leg 0DTE, **20 days**, null = 200 time-shifted-flow runs)
   rule  total   days up  trades  all-prints  null p50/p95  pctile   9 Dec
   A    +332.6    8/20      33     −138.9    −193 / +333     95 %    **−20.3** (1 trade)
   B    −386.8    8/20     210      +46.7    −236 / +241     34 %    −57.9 (13)
   D     −73.7    8/20     147     −289.0    −444 / +16      90 %   **+155.1** (6)
   E    −523.7    7/20     176     −263.2    −161 / +323     11 %    +45.9 (8)
   **Rule A forward check (set 8 Dec: ≥ 95th pctile for 5 forward days with ≥ 3 of them up) — day 1 of 5: DOWN (−20.3)**, still
   at the 95th pctile (332.6 vs p95 332.5 — again exactly on the line). Halves 5–20 Nov +211 · 23 Nov – 9 Dec +122. Without
   5 Nov and 25 Nov: −40. Forward tally 0 up / 1 down → needs 3 of the next 4 up.
   D had its best day (+155) on the afternoon flush, but D is −74 over 20 days (90th pctile) — one day, nothing to change.
   E neighbourhood (20-day totals), X × cooldown 5/7/10/12/15:
     X .10: +99 −125 +27 −281 −22 · .125: −226 −267 −281 −236 −244 · .15: −448 −599 −524 −438 −411 · .175: ≤ −417 · .20: ≤ −282
   → E (−524) in the valley; X .10 flips sign with the cooldown = spike, no plateau. Rolling-window lean ≤ 27 trades, ≈ 0.
   M1 money-state flips: 276 flips · edge vs drift +0.29 / −0.26 / −0.32 at 10/20/30 · 9/20 days + (9 Dec +4.4 @20, 13 flips)
     → **NO EDGE** (random times ≈ 0).
   **F2 (M2), forward day 8: RIGHT** (money +1 against a −17.7 gap; 09:35→10:35 +2.4). Forward **5/8**; 20-day 16/20 (80 %;
     agree-with-gap 82 % n 11, against 78 % n 9).
   **F3 (N24, opening money → 15:50), forward day 4: WRONG** (−25.5). Forward **2/4**; 20-day hit 70 %, mean +33.2.
   N4 morning lean → afternoon: 14/20 (70 %) — 9 Dec right (AM −2,964 → PM −56.9). N6 first-hour break + lean: +60.4 over 19
   (63 %; 9 Dec +32.3). M1/ORB nothing.
   **N37(b) forward day 1: WRONG, badly** — prev close → 10:00 = +25.4 → fade = short 15:30 (7181.8) → close (7257.5) = **−75.6**.
     The close squeeze is exactly the kind of day the fade can't survive; forward 0/1 (verdict after ≥ 10 days).
   **N33 forward day 2: no signal** (11:00 price +24.9 vs money < 0 — they disagreed) → still 0/1.
   **N29 forward day 3: no signal** (no 99th-pct money minute today) → still 2 days · 9 signals · pooled +0.3 · 1/2 days.
b) DT tab (12 zip days, recomputed offline; edge20 = fw20 − same-day random)
   DT v2 follow 36 sig · edge20 +3.5 · edge30 +5.4 · **9/11** days + (**9 Dec 3 sig · +13.0**, GEX>0 share 0.0) · follow & GEX>0
     18 · +3.4 · 4/5 (no GEX>0 follow today).
   DT v2 initiation 159 · −1.5 · **3/12 days +** (9 Dec 16 sig · −0.5) → negative (also as S5: 3/12).
   S1 middle/more 294 · +1.8 · edge30 +3.0 · 8/12 (9 Dec −3.3) · S1 fewer +1.7 · 8/12 (9 Dec +6.0).
   **S6 fewer 98 · +2.8 · edge30 +6.8 · t20 1.4 · 11/12 zip days** (9 Dec 10 sig · +1.3; +20.6 @30). With 12 Nov (−), 16 Nov (+),
     18 Nov (+) from earlier runs (zips gone): **13 of 15 days** — the 15-day mark is reached. S6 middle 86 · +2.2 · 8/12 ·
     S6 more 92 · +2.2 · 9/12. **Verdict: worth an APPROVE to make "fewer" the S6 default.** Why: on the same days it is never
     worse than middle/more on pooled edge, it is clearly better on consistency (13/15 vs 8–9/12), and it is a display tier —
     it shows a subset of the same S6 signals, it changes no rule. Caveat stated plainly: per-signal t20 is 1.4 (not significant
     on its own); the case is day consistency, not size.
   S7 more 82 · +2.5 · 9/11 (9 Dec +3.5). S4 middle 37 · +3.7 · 10/11 (9 Dec 3 sig · +13.0 — same signals as DT follow). S3 ≈ 0.
c) ORDERFLOW
   Extremes: 3 events on 9 Dec (follow the high 10:11 −19.0; follow the low 14:05 +25.2, 15:20 −58.9 — the 15:20 low was the
     day's low), WF verdict SIT OUT both ways → no trade. WF cumulative unchanged: sess off 19 trades −158.7, sess on 17 −45.4.
   Unusual flags, app code **v0.49.0** (core/unusual.py unchanged since v0.48.0; n16.py; thin 4 + 7 Dec baselines left out of the
     cut-offs as the app does; new positions = this session's volume vs 09:30 OI), walk-forward cut-offs, SPX 20 min, edge vs
     same-day same-direction orders (pooled / day-avg / days +), 12 days:
     new positions, drop mid OFF: crosses ON 492 · +0.59 / +0.18 · 7/12, crosses OFF 501 · +0.46 / +0.08 · 7/12 ·
     **drop mid ON 393 · +1.33 / +0.93 · 8/12** (crosses on/off identical with dm ON) (9 Dec: dm ON 39 · **−1.65**, hit 44 %;
     dm OFF 50–51 · −2.4 … −3.0).
     big 739 · −0.03 · 4/12 → no (9 Dec −2.5). burst 367 · −0.08 · 8/12 (9 Dec +1.9) → no. pay 8 days · +4.4 · 4/8 (no pay today).
     The dm ON lead was 8/11 yesterday and is 8/12 today — not getting stronger.
   Cost baseline (cost2.py, call+put pair, per-day seed): **−0.43 pts/contract (median −0.70)** on the 10 full days; 9 Dec −0.23
     (median −0.23). Old single-leg estimator over 20 seeds −0.56 (sd 0.16). Hurdle −0.4 … −0.7 per contract.
   ES 5-min net delta $ vs SPX: same-bar +0.15, next bar +0.03 (9 Dec +0.27 / −0.05) → not predictive.
d) TERRAIN
   (i) No VolSignals/Dan screenshots reach this scheduled run → shape score skipped; sign-source tally unchanged (24 Nov naive,
       25 Nov signed/opening, 2 Dec opening book Total / single-leg 0DTE).
   (ii) TG (400-config Gamma grid = every coded setting: sign source naive / signed all / single-leg / opening book × expiry sets
       0DTE, 0+1DTE, 0DTE+book .35 / 1, 0+1DTE+book .35 × 4 weightings × volume weight .05 / .25 / 1 × Aggregate / Per-strike;
       Percentile 95, pockets OFF; hourly checkpoints 10–15 h; 9 zips with a chain, 43–44 checkpoints/config; ~60 min to run):
       H1' (field at spot vs next-60-min range, within-day) rho min −0.19 · median −0.02 · max +0.26. Best = naive · 0DTE (any
       weighting) · Aggregate at −0.19 vs max-null 5th pct −0.35 → **NO** for best-of-grid (the §30–§33 best "signed all · book"
       family fell to ≈ 0 with 9 Dec added).
       **Current default (naive · 0DTE+book.35 · Vol-else-OI .25 · Aggregate): rho −0.15** (was −0.27) · toward-zero 64 % (n 28)
       · red 58 %. Within-day shuffle for this one pre-specified config (2,000 perms): **p = 0.012** (was 0.014). Per day **5 of 8
       negative** — **9 Dec −0.49** (field at spot red at all 6 checkpoints, the widest day since 25 Nov), 8 Dec −0.66, 2 Dec −0.60,
       1 Dec −0.66, 30 Nov −0.80; 23 Nov +1.00 (4 pts), 25 Nov +0.40, 3 Dec +0.49.
       By family (median over configs): naive −0.07 · single-leg −0.02 · opening +0.13 · signed all +0.17; Aggregate −0.07 vs
       Per-strike +0.10. H2' toward-zero: max-null 95th pct 100 % → no information.
       Reading: 6th run in a row where the default's "low/red field at spot → wider next hour" leans the right way with a small
       shuffle p, but the pooled rho shrank today while the per-day count grew; on 8 days it is a lead to keep tracking, not a
       reason to change anything. Raw-data sign-source tally: naive still best (as 24 Nov).
   (iii) H3 max/min lines (app defaults; research/mm/prereg.txt), 10 zip days with a chain:
       Gamma: A MAX 2 touches · B MAX 6 · 83 % vs null 79 % · A/B MIN 4 (all 9 Dec) · 75 % vs 88 % → too few, no information.
       Delta Change: **0 resolved touches** again → the lines are not reached.
       Charm B MIN 27 touches · 48 % reversal vs null 59 % · 4/9 days (9 Dec 3 · 33 % vs 56 %) · CI −33 % … +7 % → still below null,
       not a reversal level ("most unstable" fits better than "reversal" — but that is a reading, not a test).
e) VOLLAND AS WRITTEN (v0.49.0 MAIN track: VA.states → VA.alerts_guide → VA.grade_guide, replayed exactly as the tab with rules
   = "guide (as written)", 0DTE, full tape; va_guide.py). **9 Dec is the first out-of-sample day** (the seed was built 9 Dec
   09:22 ET). Replay check: my replay reproduces the seed rows for 20, 23, 25, 30 Nov, 1 + 8 Dec to the cent; **24 Nov differs**
   (seed: no directional paradigm; mine: GEX buy at 14:15 → STOP) — the seed was probably built from a different 24 Nov copy;
   I left the seed rows as they are.
   **9 Dec** (66 steps from 10:30; guide paradigm BofA 55 · Anti-GEX 4 · Sidial 4 · GEX 3; open 7239.39, opening straddle 62.45):
     PARADIGM 10:30 = **BofA** (info: futures neutral, fade large moves; no trade, as written) — it held 83 % of the steps.
     BREAK short 12:00 at 7238.7 → −4.2 @30 · BREAK long 14:40 at 7217.2 → +2.5 · BREAK short 15:00 at 7212.6 → +30.8 ·
     BREAK long 15:45 at 7224.4 → (no 30 min left; +33.7 @15). **10 pts within 5 min: 0 of 4.**
     FADE short 15:10 at 7219.7 (tested the upper line, closed back inside) → **+23.7 @30** but −38.4 @60 (the close squeeze).
     DEALER O'CLOCK 13:30 buy at 7243.8 (charm − at spot) → **−26.7 @30, −59.5 @60** — straight into the flush.
     No OUT OF BOUNDS (the 15:21 low was −82 from the open; 1.5 × straddle = 93.7).
   **Track (seed 12 Nov – 8 Dec + 9 Dec; directional rows graded at 30 min):**
     kind            alerts  days  graded   pts30   right   notes
     PARADIGM            14    14       6   +111.4   6/6    only GEX / Anti-GEX days trade (BofA / Sidial = info)
     FADE                 6     2       5    +69.8   5/5    BofA days only (16 Nov, 9 Dec)
     BREAK               10     3       7     −4.4   3/7    **hit10 (10 pts in 5 min) 0 / 10**
     DEALER O'CLOCK      14    14      14    −22.2   7/14
     OUT OF BOUNDS        2     2       1    +28.8   1/1
     PARADIGM trade to its own exit (replayable days, exit at the stop / target level, else 15:59): 20 Nov Anti-GEX TARGET +11.6 ·
     23 Nov Anti-GEX STOP −1.0 · 24 Nov GEX STOP −6.4 · 30 Nov GEX → close +39.2 · 1 Dec GEX → close +34.2 · 8 Dec Anti-GEX
     TARGET +5.0 → **+82.6 over 6 trades, 4/6** (in-sample: these days were seen before v0.49.0 was written).
   **Guide paradigm at 10:30 → rest of day:** direction (GEX up / Anti-GEX down) **4/6**, mean +16.2 pts signed (24 Nov −0.2,
     8 Dec +18.8 wrong). Range by paradigm: BofA 25 Nov 207, 9 Dec 116 (mean 161) · Sidial 2 + 3 Dec 40 / 59 (49) · GEX 3 days 52 ·
     Anti-GEX 3 days 57. The guide reads BofA as the range-bound, fade-the-move paradigm and Sidial as the volatile one — **on these
     2 + 2 days it is the other way round**. Far too few days to say more; reported, not judged.
     (20/23/24 Nov "10:30" reads are late — 15:40 / 13:20 / 14:15 — because those copies start late; the guide sets the paradigm
     "at around 10:30", it does not say what to do when the first read comes late. I used the app's behaviour: first read sets it.)
   Reading: the guide's BREAK claim ("10–15 pts in ~5 min") has **never** happened on these days (0/10); FADE on BofA days is
   5/5 but 2 days; DEALER O'CLOCK is a coin flip. One OOS day — nothing to judge.
   **core/data/volland_guide_track.json on this branch = seed + 9 Dec rows** (BREAK 4 · +29.1 · hit10 0, DEALER O'CLOCK 1 · −26.7,
   FADE 1 · +23.7, PARADIGM 1 info). Main's copy ends 8 Dec → **refreshing main needs APPROVE** (data only).
   Secondary — old tuned version (VA.alerts, v0.45): 9 Dec BREAK ×3 · +31.1 (1 target / 2 stops) · DEALER O'CLOCK −26.7 · FADE
     +23.7 · BIAS 15:45 (ungraded) · RANGE 10:45. Tuned track through 9 Dec: BIAS 18 · −7.7 avg · 31 % · BREAK 12 · −5.0 · 1 target /
     10 stops · DEALER O'CLOCK 13 · −0.9 · FADE 5 · +15.0 · 5/5 · OOB 2 · −10.1. core/data/volland_alerts_track.json on this branch
     has 9 Dec appended too (secondary; refresh on main optional).
     H7 (fade BIAS): no graded BIAS today → still 5 trades · −21.6 · 3/5. **H8 (fade BREAK): 9 Dec 3 events · −31.1** (fades: +4.2,
     −32.8, −2.5) → OOS 4 events · −14.0 · 2/4. **H9 (FADE): first event · +23.7 ✓** → 1/1.
     Tuned paradigm at 10:30 → rest of day: 9 Dec "mixed" (no call); GEX/Anti-GEX direction 0/2 on the tuned read.
f) SKEWBOT AS WRITTEN (v0.49.0 MAIN track: SB.txn_minutes / quote_rows / states → SB.tilt_state_written, SB.alerts_written,
   SB.atm_state_written; averages = SB.base_window(profiles before the day, 15); sb_written.py). **PROVISIONAL: 13 sessions
   before 9 Dec (seed 12 Nov – 8 Dec), fewer than 15** — the app shows the provisional banner. 9 Dec = first OOS day. Replay
   check: identical to the seed track rows for 1 – 8 Dec; 23 – 25 Nov differ a little (seed built from other copies) — seed kept.
   **9 Dec** (67 steps): **whippy 35** (10:30–15:05) · bullish 18 · range-bound 9 (10:00–11:10) · bearish 4.
     bullish → +2.5 @30 signed (8/18 right) · bearish → +7.9 signed (SPX fell 7.9 on average, 3/4 right) · whippy: next-hour range
     49.7 vs day mean 43.0 (wider, as the playbook's "local price ranges") ·
     range-bound: 32.4 (narrower, as "constrained").
     **ENTRY long 10:15 at 7281.2** (quote put-flex peak 10:10 while transaction put flex was above its average) — bought 6 pts under
     the day's high: **−26.9 @15, −17.7 @30, −19.7 @60**.
     ATM state: dumping (+1, "reversion bid") 26 steps → SPX −3.9 @30; rising (−1, "momentum") 38 steps → −4.5 @30.
   **Track (seed + 9 Dec, 10 days; tilt = every 5-min step):**
     rule               n   pts30 avg   right   days
     tilt bullish     206     +3.5      63 %     9      (direction long)
     tilt bearish     139     −5.5      45 %     8      (direction short — SPX on average ROSE after "bearish")
     tilt range-bound 129     |9.2|      —      10      (|30-min move|)
     tilt whippy       57    |15.3|      —       8
     ENTRY long        14     −3.6      40 %     6
     ENTRY short       31    −15.4      31 %     7
   On the replayable days (7, walk-forward) against same-day drift: bullish edge +2.1 (4/7 days +), bearish +0.4 (5/7) → the
   direction calls add ≈ nothing beyond the day's drift. **Range calls look like the playbook says:** next-hour range after
   range-bound −4.0 pts vs the same day (narrower on 6/7 days), after whippy +5.8 (wider on 4/7). Checked against time of day
   too (expected range = same half-hour average across days × the day's level): range-bound **−6.0** (narrower 5/7 days),
   whippy **+8.8** (wider 5/7), bullish +0.6, bearish +0.1 — the range reading survives the hour control; 7 days, provisional
   averages, so it's a lead, not a result. (The playbook doesn't say what to trade on it; I am only checking its description.)
   ENTRY short is the one clearly bad piece (31 · −15.4 @30); ENTRY long −3.6. ATM "dumping" +4.7 @30 vs "rising" +2.1 over all
   days (long right 59 % both) — the docs give no direction for "rising", so no verdict.
   **core/data/skewbot_written_track.json on this branch = seed + 9 Dec rows.** Main's copy ends 8 Dec → refresh needs APPROVE.
   Secondary — old tuned (v0.46 rules, research sk_flex / sk_tilt; 3-day-minimum walk-forward): BULL 137 · +3.6 @30 · 66 % ·
     3/6 days · BEAR 24 · +0.7 · WHIPPY 24 · range60 +13.9 vs same day. Flex: F1 36 · −6.4 @30 · 28 % · F2 13 · −4.6 · A2 9 ·
     −4.9. 9 Dec: F1 2 · −39.3, A2 2 · −36.1, no F2 → **H10 (fade F2) no event** (OOS 1/1, +4.9) · **H11 (F1) −39.3** → OOS mean
     ≈ −8.2 over 13 alerts.
g) NEW IDEAS (pre-registered 16:52 ET in prereg.txt before n38n40.py was written; lean file, 20 days; 5 days end before 15:59
   and are skipped for the close-based rules: 5, 17, 23, 25, 30 Nov)
   **N38 late-day extreme reversal (15:30 within 15 % of the day's range of the low → long to the close; within 15 % of the
     high → short): TOO FEW** — 6 trades · hit 83 % · mean +8.5 (control always-long 15:30→close: 15 days · +6.0 · 60 %). Passes
     the hit / mean bars but not the ≥ 8 trades bar. 9 Dec did NOT trigger (x = 0.19 at 15:30: the low came at 15:21, the bounce
     had started) — and would have made +75. Kept as a **forward candidate from 10 Dec** (same rule, no change); note it overlaps
     with the always-long close drift (+6.0), so it has to beat that, not zero.
   **N39 last-hour single-leg money (14:30–15:29) → 15:30–close, follow: FAIL** — 15 days · hit 33 % · mean +0.1 (9 Dec +75.6
     carried it to zero; without it −5.3). The fade (not registered) is right 67 % but mean −0.1 → nothing either way.
   **N40 lunchtime continuation (sign 10:00→12:00 → 12:00–14:00): FAIL** — 19 days · hit 47 % · mean −6.8 (always long +2.6).
     25 Nov (−145) dominates the mean; without it +0.9 and 50 % — no continuation, no reversal.
   Re-runs: N28 follow extreme money minutes q99 55 sig · −2.33 edge · 3/12 → FAIL (no q99 minute on 9 Dec) · N25 fade divergence
     28 · edge +2.85 · 7/15 days → FAIL (9 Dec +20.3) · N24 in-sample 70 % (see F3).
   (Yahoo history check for N38 not done: the workspace can't reach Yahoo, and the 5-min history is too large to pull through
   the chart tool for this run. If N38 gets ≥ 8 trades forward I'll pull it then.)
Verdict: nothing in the app changes. **One item reached its bar: S6 "fewer" — 13 of 15 days, worth an APPROVE to make it the
S6 default** (display tier). Volland as written and SkewBot as written each have 1 OOS day — far from any verdict; their tracks on
this branch carry 9 Dec. Lean A forward check day 1 down (0/1). Forward: F2 5/8, F3 2/4, N29 1/2 (no signal), N33 0/1 (no
signal), N37(b) 0/1 (−75.6), H7 3/5, H8 2/4 (−14.0), H9 1/1, H10 1/1, H11 ≈ −8.2/alert. New forward: N38 (late-day extreme
reversal, 6 in-sample trades). Failed today: N39, N40. Leads still alive: SkewBot range-bound/whippy range reading (7 days,
provisional), Terrain default H1 (p 0.012, 5/8 days), unusual new positions dm ON (8/12), DT follow (9/11).
Decisions for the user (each needs APPROVE):
(1) **Make "fewer" the S6 default** (display tier only; 13/15 days).
(2) **Refresh main's core/data/volland_guide_track.json and skewbot_written_track.json** from this branch (adds 9 Dec; data only).
    Optional: volland_alerts_track.json (tuned, secondary) also carries 9 Dec here.
v0.49.0 check: no restart, all six ships OK with logged memory (peak 67 % of the cap), skewbot/<day>.json written and identical to
the offline replay, Volland/SkewBot "as written" replays reproduce the seeds.

## §35 · 10 Dec — daily research run #13 (scheduled; scoring only, nothing in the app changed)
**Data: NOTHING WAS RECORDED FOR 10 DEC.** At 16:50–17:30 ET: no release data-2026-12-10 (gh api → 404), no
state/lean/2026-12-10.json, **no ship_log entry at all for 10 Dec** (the last entries are 9 Dec close / close#2 OK; not even a
FAILED 12:00 / 14:00 / 15:30 / 15:50 / close attempt), no state/unusual/2026-12-10_*.json, and **state/skewbot/2026-12-10.json
was NOT written**. The app process itself was up: the SPX BB writer (core/bb.py — I looked only at commit times, not the file,
per the 8 Dec instruction) committed once a minute from 9 Dec 16:00 to 10 Dec 16:49 ET without a break except **one 3-minute
gap 10:46 → 10:49 ET** (possibly a restart). So the process lived but the recorder produced no RTH minutes all day:
core/lean.maybe_save returns silently when the live day has no rows, and core/ship logs every attempt it makes — no log entry
means the shipper never reached a send (it needs a recorder day). Most likely cause: the market-data feed never delivered
(login / token / subscription) or the recorder thread was not started; status.json lives only in the zips, so I cannot see
rss / container / prints / mem_log / started for today. main is unchanged since v0.49.0 (9 Dec 09:22 +0100), so no deploy
caused it. **To check in the app: the status panel (feed connected? prints today?) and the Streamlit logs around 09:30 and
10:46 ET.** No main change was made (research only).
Market (Yahoo ^GSPC, the only source for today): prev close 7258.07 · open 7206.08 (**gap −52.0**) · high 7266.13 at ~09:40 ·
then a one-way slide · low 7038.67 in the last 5 minutes · close **7046.57 (−211.5, −2.9 %)**, range 227.5 — the biggest down
day in the sample since 20 Nov, and the recorder missed it.
**No SPX BB item was read or scored (user, 8 Dec).** H4/H5/H6/AM-calls and the call log stay dropped (user APPROVE 9 Dec).
Scripts / prereg / outputs: research/daily/2026-12-10/ (prereg.txt written before n41n43.py; fwd_price.py = Yahoo bars typed in
from the chart tool — the workspace can't reach Yahoo). Days unchanged: lean 20 (5 Nov – 9 Dec), zips 12 (20 Nov – 9 Dec).

What could NOT be scored today (no tape, no money, no chain): Lean A/B/D/E and their null, M1, F2, F3, N29, N33, DT v2 / S1–S7,
extremes, unusual flags, cost baseline, ES flow, Terrain (H1/H2/H3), Volland as written, SkewBot as written, H7–H11.
**All cumulative figures stay exactly as in §34** (nothing to add, nothing re-fitted). Consequences:
- **Rule A forward check** (set 8 Dec: ≥ 95th pctile for 5 forward days, ≥ 3 up): 10 Dec is a missing day, not a down day — the
  check stays at day 1 of 5 (0 up / 1 down) and needs 4 more recorded days.
- **S6 "fewer"**: unchanged at 13 of 15 days — the APPROVE question from §34 still stands as written.
- **Volland guide track / SkewBot written track**: no 10 Dec rows (none exist). The branch copies still end 9 Dec; main's end
  8 Dec → the §34 refresh request (APPROVE) is unchanged.
- **SkewBot averages**: SB.base_window uses the saved profiles, so a missing day simply isn't in the window. 14 sessions are saved
  (12 Nov – 9 Dec) → 11 Dec will still be **provisional** (needs 15); it becomes non-provisional on the second recorded day from now.
- Unusual cut-offs: no 10 Dec baseline → the app's walk-forward cut-offs for 11 Dec use the same 10 non-thin days as 10 Dec did.

a) LEAN — price-only forward items, scored from Yahoo 1-min bars (bar labelled by start minute, as the lean scripts):
   **N37(b) forward day 2: WRONG** — prev close → 10:00 = −31.9 → fade = LONG 15:30 (7066.82) → close (7045.79) = **−21.0**.
     Forward **0/2, −96.6** (verdict after ≥ 10 days). Two trend days in a row where the morning move kept going (9 Dec the squeeze,
     10 Dec the slide).
   **N38 forward day 1: WRONG** — 15:30 sat 6.6 % of the day's range above the low (x 0.066 ≤ 0.15) → LONG → **−21.0**
     (control always-long 15:30→close also −21.0). Forward 0/1. On a one-way day the "near the low at 15:30" rule buys the trend.
   N33 / N29 / F2 / F3 / Rule A: need money → not scored (see above).
b)–f) Not scored (no zip): DT tab, OrderFlow, Terrain, Volland as written, SkewBot as written — see the list above. No
   VolSignals / Dan screenshots reach this scheduled run, so Terrain (i) would have been skipped anyway; sign-source tally
   unchanged (24 Nov naive, 25 Nov signed/opening, 2 Dec opening book Total / single-leg 0DTE).
g) NEW IDEAS (pre-registered in prereg.txt before n41n43.py was written; lean file, 20 days; 10 Dec is NOT in any verdict
   because I saw the day before registering — its value is listed separately, labelled "seen")
   **N41 quiet first hour → wide rest of day (compression → expansion): TOO FEW, and pointing the other way** — walk-forward
     (≥ 5 earlier days) leaves 10 scoreable days; 4 quiet days (2, 3, 7, 8 Dec: first-hour range 33–46 vs median ~63) and **0 of 4**
     had a wide rest of day; the 6 non-quiet days were wide 5/6 (83 %). That is ordinary volatility clustering (quiet stays quiet,
     wide stays wide), the opposite of the registered idea. 10 Dec (seen): first hour 120 → not quiet; rest of day wide.
   **N42 closing 30-min single-leg money → next open (follow): FAIL** — 12 consecutive-session pairs · hit 67 % · **mean −19.6**
     (control always-long −3.2). Two huge gaps against the money (20 → 23 Nov −309, 24 → 25 Nov −142 — both checked against Yahoo
     daily bars, they are real gaps) sink the mean; the fade (not registered) is the mirror (+19.6 but 33 % hit) → nothing either
     way. 9 → 10 Dec (seen): money +3,758 into the 9 Dec close squeeze, gap −52.0 → follow −52.0.
   **N43 14:00 beyond the morning (09:30–11:59) range → follow to 15:50: TOO FEW** — 5 trades · hit 40 % · mean −1.2 (control
     always-long 14:00 → 15:50 −6.0 over 15 days). 10 Dec (seen): 14:00 7076.4 below the morning low 7104.6 → short → +11.9.
     Not a forward candidate (fails hit and mean on what there is).
Verdict: nothing in the app changes, and **today adds no data to any track**. The one finding is operational: **the recorder
recorded nothing on 10 Dec** although the app was up (BB writer committing every minute; 3-min gap 10:46 ET) — a −2.9 % trend day
is lost for every study. Forward tallies: N37(b) 0/2 (−96.6), N38 0/1 (−21.0); all money-based forward items paused at their
§34 values. New today: N41 too few (and the wrong way), N42 fail, N43 too few — none goes forward.
Decisions for the user (each needs APPROVE; unchanged from §34):
(1) **Make "fewer" the S6 default** (display tier only; 13/15 days).
(2) **Refresh main's core/data/volland_guide_track.json and skewbot_written_track.json** from the research branch (adds 9 Dec).
Ask (no APPROVE needed, it's a check): why the recorder had no prints on 10 Dec — feed status / logs in the app.

## §36 · 11 Dec — daily research run #14 (scheduled; scoring only, nothing in the app changed)
**Data: a HALF-RECORDED day. The TRISHULA app (recorder) only started at 12:34 ET.** status.json (close copy): v0.49.0, uptime
217.8 min at 16:11 → started ≈ 12:33 ET; seed replay started 12:34:22, done 12:35:39 (replay_n 175,562 prints, 1-min backfill
182 contracts / 56,553 rows); rss 1,135 / peak 1,371 MB, container 1,899 / **peak 2,127 of 3,072 MB** (69 %), prints 1,041,612,
ES 33,290, mem_thins 1, errors 1, token_refreshes 0, auto_recovered 0, flush_error none. mem_log starts 12:34 (prints 0) → 12:39
(187,732). ship_log 11 Dec: **no 12:00 entry** (the app wasn't running) · 14:00 12.1 MB (container 1,753 → 1,786) · 15:30 22.6 MB
(2,186 → 2,028) · 15:50 25.8 MB · close 27.8 MB · close#2 27.9 MB (1,900 → 1,925) — every ship that was attempted OK, margin
≥ 886 MB. Release data-2026-12-11 holds only the close zip (27.9 MB, the fullest). state/lean/2026-12-11.json: 390 RTH minutes
(first saved 12:39 ET with 190 — the morning came from the replay). state/unusual/2026-12-11_SPX / _ES written.
**state/skewbot/2026-12-11.json was written but marked thin: true** (recorder started after 09:35, core/skewbot.py:373) — its
41 values match my offline SB.day_profile replay exactly (max |diff| 0), and SB.days leaves thin days out, so the SkewBot window
stays at 14 sessions → **still provisional on the next recorded day too**.
What the half day means for the data: morning (09:30–12:33) prints are the replay only — **AM SPX option size 443 k vs 1.21 M
(9 Dec) / 2.03 M (8 Dec), 0DTE AM size 326 k vs 1.13 M / 1.92 M (≈ 17–29 %)**; afternoon full (PM size 1.97 M vs 2.24 / 2.03 M).
**Chain snapshots and quotes start 12:34** → everything that needs the chain (Terrain, Volland, SkewBot, DT GEX gate) only exists
from 12:35. Morning money (Lean, F2, F3, N29/N33, M1, unusual morning flags) is computed from the thin replay → today's values for
those are scored but flagged "replay morning"; nobody could have traded them live (the app wasn't on screen before 12:34).
**Correction to §35 (10 Dec):** I wrote there that "the app process itself was up" because the SPX BB writer committed every
minute. That was wrong: since v0.36.0 the BB writer is a **separate Streamlit app (trishula/spxbb.py)** — its commits say
nothing about TRISHULA. The cause now looks simple: app.py starts the recorder inside `get_recorder()` (st.cache_resource), which
only runs when someone loads the page. After a Streamlit Cloud restart/sleep the recorder stays off until the first visit. On
11 Dec it started at 12:34 ET (18:34 MEZ — consistent with the user opening the app; he posted the screenshot at 14:48 ET); on
10 Dec probably nobody opened it during RTH. (Commit times only: the BB app's own stream had a gap 04:19 → 07:17 ET on 11 Dec;
I did not read bb_history.json.) **Ask: open TRISHULA before 09:30 ET each day, or approve a small keep-alive (e.g. a scheduled
GitHub Action that loads the app URL at ~09:00 ET) — this needs APPROVE and is not done.**
Market (spx1m): prev close 7046.57 · open 7039.16 (gap −7.4) · **low 7029.13 at 10:00** · **high 7124.74 at 11:33** (+95.6) ·
plateau 7095–7110 until 13:45 · slide to 7065 · close **7065.27 (+18.7)**. Range 95.6.
**No SPX BB item was read or scored (user, 8 Dec).** H4/H5/H6/AM-calls and the call log stay dropped (user APPROVE 9 Dec).
Scripts / prereg / outputs: research/daily/2026-12-11/ (prereg.txt written 17:03 ET before n44n46.py; research/terrain/
sweep1211.py = today's screenshot sweep). App code scored = origin/main v0.49.0 (unchanged since 9 Dec). Days: lean 21
(5 Nov – 11 Dec, no 10 Dec), zips 13 (20 Nov – 11 Dec; 4 + 7 Dec thin, 11 Dec half).

a) LEAN (single-leg 0DTE, **21 days**, null = 200 time-shifted-flow runs)
   rule  total   days up  trades  all-prints  null p50/p95  pctile   11 Dec
   A    +371.2    9/21      38     −163.6    −150 / +353     96 %    **+38.6** (5 trades; +35.3 of it from the 11:45 short held to the close)
   B    −489.7    8/21     226      +38.9    −219 / +278     24 %    −102.9 (16)
   D    −171.1    8/21     155     −326.5    −438 / +37      80 %    −97.4 (8)
   E    −488.7    8/21     185     −235.4    −202 / +335     12 %    +35.0 (9)
   **Rule A forward check (set 8 Dec: ≥ 95th pctile for 5 forward days, ≥ 3 up): day 2 of 5 = UP (+38.6)**, now at the 96th
   pctile (371 vs p95 353). Tally **1 up / 1 down** (10 Dec missing, not counted). Caveat stated plainly: the deciding 11:45 short
   came from replayed morning money (≈ 20–30 % of normal prints) — the live app could not have shown it. I count it, flagged.
   E neighbourhood (21-day totals), X × cooldown 5/7/10/12/15:
     X .10: +17 −109 +54 −248 +24 · .125: −281 … −203 · .15: −503 −567 −489 −406 −452 · .175: ≤ −397 · .20: ≤ −262
   → E (−489) still in the valley; X .10 flips sign with the cooldown = spike, no plateau. Rolling-window lean ≤ 32 trades, ≤ 0.
   M1 money-state flips: 297 · edge vs drift +0.36 / −0.22 / −0.15 at 10/20/30 · 10/21 days + (11 Dec +0.3 @20, 19 flips) → **NO EDGE**.
   **F2 (M2) forward day 9: WRONG** (money −1 against a −7.4 gap; 09:35 → 10:35 +16.2; replay morning). Forward **5/9**;
     21-day 16/21 (76 %; agree-with-gap 75 % n 12, against 78 % n 9).
   **F3 (N24) forward day 5: WRONG** (−7.3; replay morning). Forward **2/5**; 21-day hit 67 %, mean +31.3.
   N4 morning lean → afternoon: 15/21 (71 %) — 11 Dec right (AM −260 → PM −32.6). N6 first-hour break + lean: +44.1 over 20
     (60 %; 11 Dec −16.3: break up 10:30, lean disagreed).
   **N37(b) forward day 3: WRONG** — prev close → 10:00 = −13.6 → LONG 15:30 (7067.85) → close = **−2.6**. Forward **0/3, −99.2**
     (9 Dec −75.6, 10 Dec −21.0 Yahoo, 11 Dec −2.6). Verdict after ≥ 10 forward days.
   **N38 forward day 2: no signal** (15:30 at x = 0.40 of the day's range) → still 0/1.
   **N33 forward day 3: no signal** (11:00 price +52.9 vs open, money before 11:00 < 0 — disagree) → still 0/1.
   **N29 forward day 4: −3.2 edge (1 signal, 15:31, follow +3.2)** → forward 3 signal days · 10 signals · pooled ≈ −0.05 · 1/3 days.
b) DT tab (13 zip days, recomputed offline; edge20 = fw20 − same-day random; 11 Dec cards built on the replay morning)
   DT v2 follow 37 sig · edge20 +2.8 · edge30 +4.5 · **9/12** days + (**11 Dec 1 sig · −20.1**, GEX>0 share 0) · follow & GEX>0 18 ·
     +3.4 · 4/5 (none today).
   DT v2 initiation 172 · −1.0 · 4/13 days + (11 Dec 13 · +4.1) → still negative.
   S1 middle/more 318 · +1.5 · edge30 +2.8 · 8/13 (11 Dec −1.1) · S1 fewer +1.6 · 8/13 (11 Dec −1.7).
   **S6 fewer 106 · +2.1 · edge30 +5.8 · 11/13 zip days** (11 Dec 8 sig · **−6.5**). With 12/16/18 Nov (zips gone): **13 of 16
     days**. S6 middle 93 · +1.8 · 8/13 · S6 more 99 · +1.9 · 9/13. Verdict unchanged: **still worth the APPROVE asked in §34**
     (display tier; fewer is never worse on pooled edge and clearly more consistent, 13/16 vs 8–9/13; t20 1.15, not significant on
     its own — the case is consistency).
   S7 more 90 · +2.8 · 10/12 (11 Dec +5.8). S4 middle 38 · +3.0 · 10/12 (11 Dec 1 sig −20.1 = the DT follow signal). S3 ≈ 0.
c) ORDERFLOW
   Extremes: 5 events on 11 Dec (fade the 10:00 low +43.2 — the day's low; fade highs 10:30 −15.8, 11:11 −18.2; follow highs
     10:54 +20.2, 11:26 −7.7); WF verdict SIT OUT both ways → no trade. WF cumulative unchanged: sess off 19 −158.7, on 17 −45.4.
   Unusual flags, app code v0.49.0 (n16.py; thin 4 + 7 Dec baselines out of the cut-offs as the app does; new positions = this
     session's volume vs 09:30 OI), walk-forward cut-offs, SPX 20 min, edge vs same-day same-direction orders, 13 days:
     new positions dm OFF: crosses ON 574 · +0.59 / +0.19 · 8/13, OFF 564 · +0.70 / +0.28 · 8/13 ·
     **drop mid ON 450 · +1.38 / +0.98 · 9/13** (crosses on/off identical) — 11 Dec dm ON 57 flags · **+1.68**, hit 54 %.
     big 760 · −0.08 · 4/13 (11 Dec −2.0) → no. burst 423 · −0.34 · 8/13 (11 Dec −2.0) → no. pay 8 days · +4.4 · 4/8 (none today).
     The dm ON lead is back to 9/13 (it was 8/12). Morning flags today come from the replay (fewer prints → different volume).
   Cost baseline (cost2.py, call+put pair): **−0.50 pts/contract (median −0.70)** over the full days; **11 Dec −1.17** (median
     −1.15, the worst since 23 Nov; half of today's random entries fall in the replay morning where quotes are reconstructed — treat
     as noisy). Hurdle −0.5 … −0.7 per contract.
   ES 5-min net delta $ vs SPX: same-bar +0.14, next bar +0.03 (11 Dec +0.07 / +0.04) → not predictive.
d) TERRAIN
   (i) **First screenshot reaching a scheduled run: Dan VS3D 14:44 ET (branch research-screens, screens/2026-12-11/)** — Gamma
       0DTE + Charm Total Position, plus our Terrain at the same minute with the user's on-screen settings (single-leg (tape) ·
       Gamma · Aggregate · Vol else OI (legacy) · vw .25 · book OFF · Power .40 · pockets OFF). Earlier dates on the branch: none.
       Method (research/terrain/sweep1211.py): his two panels digitized to a signed intensity (green +, red −; 70 prices
       7021–7159 × 84 times 09:30–16:00; axes calibrated on his price/time labels, +6 px time shift fitted on the 11:33 high);
       our field rebuilt from the 11 Dec zip at the 14:43:32 snapshot (spot 7088.94; expiries in the chain 11 + 14 Dec, the rest
       from book.parquet) for **all 400 coded settings × both his views**. His lines read off the PNG: Gamma MAX (magenta)
       7105 flat 14:49–16:00, MIN (cyan) 7072 → 7079; Gamma zero boundaries at 14:44: 7048 / 7086 / 7124; Charm MIN (cyan)
       7122 → 7114 (15:17–16:00), Charm zero boundaries 7044 / 7074 / 7100.
       **Gamma 0DTE** (400 settings): whole-panel shape rho min −0.73 · median −0.24 · max +0.41; sign agreement median 43 %.
         The whole-panel number is dominated by two things we never reproduce: his **red cap above ~7124** (we are green there in
         every setting — sign agreement above 7120: 2 %) and his past columns (VS3D draws the past differently).
         **Near spot it's a different story** (band 7030–7120, projection 14:44–16:00):
           setting                                           rho    sign   zero boundaries now    MAX / MIN line error
           **user on screen: single-leg · 0DTE · VeO .25 · Agg**   **+0.77**  **81 %**  7046 / 7080 (his 7048 / 7086)  **2.3 / 3.5 pts** (100 % covered)
           current default: naive · 0DTE+book.35 · VeO .25 · Agg   +0.61   61 %   7100 only (misses his lower pocket)  19.4 / 9.6 pts
           best whole-panel rho: signed all · 0DTE · OI (opening book) · Agg: rho +0.41, but **no zero boundary and no MIN line** —
           a smooth field that happens to rank-correlate; worse on every structural measure.
         Ranked on the lines + boundary (configs covering both lines, 221 of 400): single-leg wins (median line error 9.5 pts,
         sign 60 %), opening 9.7, signed all 18.6, **naive 28.9**. Lowest line error = single-leg Per-strike ladders (3.1 pts) but they
         have 8–10 zero crossings (noisy); the user's single-leg 0DTE Aggregate is the cleanest match (5.7 pts, 2 crossings ±2/±6).
         → **Today's sign-source winner: single-leg (0DTE)** — and specifically the user's on-screen setting.
       **Charm Total Position** (400 settings, with his green = our + (dealers SELL); the source doesn't say which way his colours
         run — if reversed, the best rho is +0.46, naive): rho min −0.46 · median +0.42 · max **+0.60 (single-leg or opening sign ·
         OI (opening book) weighting · any expiry set)**; sign agreement up to 88 % (0+1DTE+book.35); zero-boundary error 9–14 pts;
         his MIN line 7114–7122 vs our nearest local min 25 pts away (no setting gets it closer than ~12: user's setting 11.7).
         User's on-screen charm (single-leg · 0DTE · VeO .25): rho +0.32, zero error 4 pts (best boundary match), sign 56 %.
         Current default (naive · 0DTE+book.35): rho −0.06, zero error 52 pts (flip 7152 vs his 7100) — naive is last by far on
         charm (median rho −0.06 vs signed all +0.49, opening +0.43, single-leg +0.33).
       Sign-source tally (by day): 24 Nov naive · 25 Nov signed/opening · 2 Dec opening book Total / single-leg 0DTE · **11 Dec
       single-leg (Gamma 0DTE, lines + boundary) and single-leg/opening with OI weighting (Charm Total)**. Naive has not won a
       screenshot since 24 Nov and lost both views today.
   (ii) TG (400-config Gamma grid = every coded setting: sign source naive / signed all / single-leg / opening book × expiry sets
       0DTE, 0+1DTE, 0DTE+book .35 / 1, 0+1DTE+book .35 × 4 weightings × volume weight .05 / .25 / 1 × Aggregate / Per-strike;
       Percentile 95, pockets OFF; hourly checkpoints 10–15 h; 10 zips with a chain, 46–47 checkpoints/config; 11 Dec has only the
       13 / 14 / 15 h checkpoints; ~95 min to run):
       H1' (field at spot vs next-60-min range, within-day) rho min −0.21 · median −0.03 · max +0.28. Best = naive · 0+1DTE · OI+Vol
       .25 · Aggregate at −0.21 vs max-null 5th pct −0.39 → **NO** for best-of-grid.
       **Current default (naive · 0DTE+book.35 · VeO .25 · Aggregate): rho −0.17** (was −0.15) · toward-zero 65 % (n 31) · red 57 %.
       Within-day shuffle for this one pre-specified config (2,000 perms): **p = 0.010** (was 0.012). Per day **5 of 9 negative** —
       **11 Dec +0.50** (3 checkpoints, wrong way), 9 Dec −0.49, 8 Dec −0.66, 2 Dec −0.60, 1 Dec −0.66, 30 Nov −0.80; 23 Nov +1.00,
       25 Nov +0.40, 3 Dec +0.49.
       By family (median over configs): naive −0.09 · single-leg −0.03 · opening +0.11 · signed all +0.19; Aggregate −0.08 vs
       Per-strike +0.08. H2' toward-zero: max-null 95th pct 100 % → no information.
       Reading: 7th run in a row with the default's "red/low field at spot → wider next hour" leaning the right way at a small
       shuffle p, but the per-day split is 5 of 9 — a lead, not a reason to change anything. Note the tension with (i): on the raw
       range test the NAIVE sign source is the best family, while on Dan's picture naive is the worst — the two tests measure
       different things (realised range vs matching his chart), so neither settles the default's sign source alone.
   (iii) H3 max/min lines (app defaults; research/mm/prereg.txt), zip days with a chain:
       Gamma: A/B MAX 2 / 6 touches · 100 % / 83 % vs null 100 % / 79 % · A/B MIN 5 (4 on 9 Dec, 1 on 11 Dec) · 80 % vs 91 % → too few.
       Delta Change: **0 resolved touches** again.
       Charm B MIN 28 touches · 46 % reversal vs null 58 % · 4/10 days · CI −33 % … +6 % → still below null; not a reversal level.
e) VOLLAND AS WRITTEN (v0.49.0 MAIN track: VA.states → VA.alerts_guide → VA.grade_guide, rules "guide (as written)", 0DTE, replay
   exactly as the tab; va_guide.py). **11 Dec = 2nd out-of-sample day, but only from 12:35** (41 steps; no chain before 12:34).
   Two app artefacts of the late start, reported, not fixed: the "10:30" paradigm is the first read at **12:35**, and the
   **opening straddle is taken from the first snapshot near the opening strike (7040, then 60 pts ITM) → 66.05** instead of the
   09:30 value — so the OUT OF BOUNDS line (1.5 × straddle ≈ 99 pts from the open) was too wide today. The guide doesn't say what to
   do when the first read is late; I used the app's behaviour.
   **11 Dec** (guide paradigm Sidial 24 · Anti-GEX 11 · BofA 6 steps):
     PARADIGM 12:35 = **BofA** (info: fade large moves, no trade; held only 15 % of the steps — Sidial took over from ~13:30).
     **FADE ×7** (BofA rule): short 12:55 +1.9 · long 13:35 −11.9 · short 13:40 +16.7 · short 13:45 +17.7 · short 14:30 +10.6 ·
       short 15:40 +11.9 (to the close) · short 15:45 +14.5 @15 (no 30 min) → **graded 6: 5/6 right, +46.9 @30**.
     **BREAK ×4**: long 13:10 −0.5 · short 13:15 −3.8 · long 14:35 −19.4 · long 15:35 −8.2 → **0/4, −31.9; 10 pts in 5 min 0/4**.
     DEALER O'CLOCK 13:30 buy at 7108.2 → −8.4 @30, −16.0 @60. No OUT OF BOUNDS.
   **Track (seed 12 Nov – 8 Dec + 9 + 11 Dec; directional rows graded at 30 min):**
     kind            alerts  days  graded   pts30   right   notes
     PARADIGM            15    15       6   +111.4   6/6    only GEX / Anti-GEX days trade (none since 8 Dec)
     FADE                13     3      11   +116.7  10/11   BofA days only (16 Nov, 9 Dec, 11 Dec)
     BREAK               14     4      11    −36.3   3/11   **hit10 (10 pts in 5 min) 0 / 14**
     DEALER O'CLOCK      15    15      15    −30.7   7/15
     OUT OF BOUNDS        2     2       1    +28.8   1/1
     PARADIGM trade to its own exit: no trade on 9 or 11 Dec (BofA) → unchanged +82.6 over 6 trades, 4/6 (all in-sample days).
   Guide paradigm at "10:30" → rest of day: 11 Dec BofA (read 12:35) → move −33.9, range 49.4 (afternoon only). Direction for
     GEX/Anti-GEX unchanged 4/6. BofA days now 25 Nov 207, 9 Dec 116, 11 Dec 49 (afternoon only).
   Reading: two OOS days; FADE on BofA days 5/6 today (10/11 overall, 3 days) is the only piece behaving as the guide says; BREAK
   still has never once moved 10 pts in 5 minutes (0/14). Far too few days for a verdict.
   **core/data/volland_guide_track.json on this branch = seed + 9 Dec + 11 Dec rows.** Main's copy ends 8 Dec → refresh needs APPROVE.
   Secondary — old tuned version (VA.alerts): 11 Dec only DEALER O'CLOCK −8.4 (+ ASIDE 13:30); paradigm read Anti-GEX at 12:35
     (direction right, −33.9). Tuned track through 11 Dec: BIAS 18 · −7.7 avg · 31 % · BREAK 12 · −5.0 · DEALER O'CLOCK 14 · −1.4 ·
     FADE 5 · +15.0 · 5/5 · OOB 2 · −10.1 (volland_alerts_track.json on this branch has 11 Dec appended).
     H7 / H8 / H9: no tuned BIAS / BREAK / FADE today → unchanged (H7 3/5 · H8 OOS 2/4, −14.0 · H9 1/1).
f) SKEWBOT AS WRITTEN (v0.49.0 MAIN track; sb_written.py; averages = SB.base_window(profiles before the day, 15)). **PROVISIONAL:
   14 sessions before 11 Dec** (and still 14 for the next day: 11 Dec's own profile is thin). States exist only from 12:35
   (quotes start 12:34; 31 empty steps 10:00–12:30).
   **11 Dec** (36 graded steps): bullish 20 (12:35–12:40, 14:00–15:30) → **−4.1 @30 signed, 6/20 right** (bought the afternoon
     slide) · range-bound 14 (12:45–13:55, 14:35) → |30-min move| 8.6, next-hour range −8.2 vs the day (narrower, as written) · bearish 2
     → +4.1 (1/2). **No ENTRY alerts.** ATM: dumping 12 steps → −1.7 @30; rising 1 → −2.4.
   **Track (seed + 9 + 11 Dec, 11 days; tilt = every 5-min step):**
     rule               n   pts30 avg   right   days
     tilt bullish     226     +2.8      60 %    10
     tilt bearish     141     −5.4      45 %     9      (SPX on average ROSE after "bearish")
     tilt range-bound 143    |9.2|       —      11
     tilt whippy       57    |15.3|      —       8
     ENTRY long        14     −3.6      40 %     6
     ENTRY short       31    −15.4      31 %     7
   Walk-forward replay vs same-day drift: bullish +2.7 @30 vs drift +1.6 (5/8 days +), bearish −5.9 vs drift −6.4 (5/8) → the
   direction calls still add ≈ nothing beyond the day's drift. **Range reading as the playbook describes it holds again:** next-hour
   range after range-bound **−4.5 pts vs the same day (narrower on 7/8 days); with the time-of-day control −5.7 (6/8)**; after whippy
   +5.8 / **+8.7 hour-controlled (wider on 6/7)**; bullish +0.4, bearish +0.3 hour-controlled. 8 days, provisional averages → lead.
   ENTRY short stays the one clearly bad piece (−15.4 @30). ATM dumping +4.3 @30 vs rising +2.1 (long right 58–59 % both) → no verdict.
   **core/data/skewbot_written_track.json on this branch = seed + 9 + 11 Dec.** Main ends 8 Dec → refresh needs APPROVE.
   Secondary — old tuned (v0.46 rules): BULL 142 · +3.6 @30 · 66 % · 4/7 days (11 Dec 5 · +4.0) · BEAR 24 · +0.7 · RANGE −5.4 ·
     WHIPPY +13.9 range60. Flex: F1 38 · −6.3 @30 · 26 % · F2 13 · −4.6 · A2 9 · −4.9. 11 Dec F1 2 · −4.8, no F2/A2 →
     **H10 no event** (OOS 1/1) · **H11 (F1) −4.8** → OOS mean ≈ −7.7 over 15 alerts.
g) NEW IDEAS (pre-registered 17:03 ET in prereg.txt before n44n46.py was written; 11 Dec seen → kept out of every verdict)
   **N44 afternoon TWAP stretch fade (14:00 |z| ≥ .25 vs the 09:30–13:59 TWAP, scaled by the morning range → fade to 15:50):
     TOO FEW** — 4 trades · hit 75 % · mean +4.3 (control always-long −6.0 over 15 days). 11 Dec (seen): z inside ±.25, no trade.
   **N45 range clustering (yesterday's range above the running median → today wide): TOO FEW and the wrong way** — 10 predictions ·
     hit 40 % (base rate "wide" 30 %). Only 11 lean days reach 15:55 (half-days and early-ending copies drop out). 11 Dec (seen):
     right (prev 130 wide → 95.6 wide).
   **N46 charm-flip magnet (default Terrain charm flip at 14:00, trade toward it to 15:50): TOO FEW** — 5 trades · hit 80 % · mean
     **+0.25** (control always-long +4.6 on the same 5 days) → no edge even before the count. 11 Dec (seen): flip 7151 vs spot 7106
     → long → **−32.1**.
   None goes forward as a candidate.
Verdict: nothing in the app changes. Today was half-recorded (app started 12:34 ET); all chain-based items are afternoon-only.
Held / moved: **S6 "fewer" 13/16 days — the §34 APPROVE request still stands.** Terrain screenshot: the user's on-screen setting
(single-leg · 0DTE · Aggregate) reproduced Dan's near-spot Gamma structure (lines within 2–4 pts, boundaries within 2–6 pts, sign 81 %)
far better than the default (naive + book), whose naive sign source lost both of Dan's views today. That is ONE screenshot (plus the
mixed 24/25 Nov, 2 Dec ones) — not 15 days; it is a lead for the default's sign source, not an APPROVE yet.
Forward tallies: Lean A 1 up / 1 down (needs 3 more days) · F2 5/9 · F3 2/5 · N29 1/3 days (pooled ≈ 0) · N33 0/1 · N37(b) 0/3
(−99.2) · N38 0/1 · H7 3/5 · H8 2/4 · H9 1/1 · H10 1/1 · H11 ≈ −7.7/alert. Failed / too few today: N44, N45, N46.
Leads still alive: SkewBot range-bound/whippy range reading (8 days, provisional), unusual new positions dm ON (9/13), DT follow
(9/12), Volland FADE on BofA days (10/11, 3 days), Terrain default H1 (p 0.010, 5/9 days).
Decisions for the user (each needs APPROVE):
(1) **Make "fewer" the S6 default** (display tier only; 13/16 days). Unchanged from §34/§35.
(2) **Refresh main's core/data/volland_guide_track.json and skewbot_written_track.json** from this branch (adds 9 + 11 Dec; data
    only). Optional: volland_alerts_track.json (tuned, secondary).
(3) **Keep-alive for the recorder** (no code change made): the recorder only starts when the TRISHULA page is loaded; 10 Dec was
    lost and 11 Dec half-lost. Either open the app before 09:30 ET daily, or approve a small scheduled pinger of the app URL.

## §37 · 14 Dec — daily research run #15 (scheduled; scoring only, nothing in the app changed)
**Data: FULL close copy — the recorder was up before the open.** status.json (close copy): v0.49.0, uptime 686.8 min at 16:11 →
started ≈ 04:45 ET (no restart in RTH); one re-seed 13:18:54–13:20:30 (replay 2,459 prints, 1-min backfill 182 contracts) with
**no gap** in the tape (every RTH minute has prints; chain snapshots every 5 min straight through 13:15 / 13:20 / 13:25).
prints 1,886,947, ES 39,781, chain snapshots 04:45–16:11 (293), book subscribed with OI (1,557 of 1,638 legs), token_refreshes 2,
auto_recovered 0, flush_error none. **Memory was higher than on 8–11 Dec:** rss 1,358 / peak 1,809 MB, container 2,042 / **peak
2,493 of 3,072 MB (81 %)** (8–11 Dec: 67–69 %); mem_log's own max is 2,408 MB at 13:19 — during the re-seed; **mem_thins 44,
errors 40** (8–11 Dec: 1–10). ship_log 14 Dec: 12:00 30.3 MB (container 1,677 → 1,697) · 14:00 39.1 MB (1,948 → 2,026) · **15:30
48.1 MB (2,309 → 2,059)** · 15:50 50.1 MB (1,993 → 1,995) · close 52.6 MB (2,000 → 2,054) · close#2 52.3 MB (2,042 → 2,150) — all
OK; the smallest margin was 763 MB before the 15:30 ship. Release data-2026-12-14 holds only the close zip (52.3 MB, the fullest).
state/lean/2026-12-14.json 390 RTH min · state/unusual/2026-12-14_SPX / _ES written (not thin) · **state/skewbot/2026-12-14.json
written, thin: false** (7 keys). This is the busiest tape so far (0DTE SPX 1.80 M prints; 11:00–12:00 alone 0.83 M contracts).
The recorder starting at 04:45 means the §36 keep-alive problem did not bite today (the app was loaded overnight).
Market (spx1m / Yahoo ^GSPC): prev close 7066.17 · open 7081.46 (**gap +15.3**) · **high 7126.60 at 09:48** · slide to 7002.8 at
12:30 · bounce to 7040.7 (14:00) · second leg down · **close 6984.49 = the day's low at 15:59 (−81.7, −1.16 %)**. Range 142.7.
**No SPX BB item was read or scored (user, 8 Dec).** H4/H5/H6/AM-calls and the call log stay dropped (user APPROVE 9 Dec).
Screenshots: branch research-screens has **no Dan / VolSignals screenshot for 14 Dec** (and none unscored from earlier dates). It
has one **AGTrader** overnight post (screens/2026-12-14/) that an interactive session already scored at 12:00–13:00 ET
(results.md: his clock = Central; his flow bars not reproduced by 132 tape variants; pre-registered R-AG1 overnight flow fade
**FAIL** — 16 sessions, 11 signals, −6.2 pts @30, 27 % right; Tetris G not changed). Not re-scored here.
Scripts / prereg / outputs: research/daily/2026-12-14/ (prereg.txt written 16:54 ET before n47n49.py was coded). App code scored =
origin/main v0.49.0 (unchanged since 9 Dec). Days: lean 22 (5 Nov – 14 Dec, no 10 Dec), zips 14 (20 Nov – 14 Dec; 4 + 7 Dec
thin, 11 Dec half).

a) LEAN (single-leg 0DTE, **22 days**, null = 200 time-shifted-flow runs)
   rule  total   days up  trades  all-prints  null p50/p95  pctile   14 Dec
   A    +215.2    9/22      41     −298.7    −225 / +382     88 %    **−156.0** (3 trades: long 11:15 −84.6 · short 13:01 −21.8 ·
                                                                        long 13:31 → close −49.6 — every flip on the wrong side)
   B    −536.1    8/22     239      +18.8    −340 / +193     28 %    −46.3 (13)
   D    −175.6    8/22     160     −340.7    −525 / +64      84 %    −4.5 (5)
   E    −446.9    9/22     192     −263.6    −202 / +380     18 %    **+41.8** (7; the 11:29 short +59.8 carried it)
   **Rule A forward check (set 8 Dec: ≥ 95th pctile for 5 forward days, ≥ 3 up): day 3 of 5 = DOWN (−156.0, its worst day ever).
   A fell to the 88th pctile → the "stays ≥ 95th" condition is broken → the forward check FAILS; no APPROVE for Rule A.** Tally
   1 up / 2 down. A's 22-day total is now +215 and without 5 Nov (+204) and 25 Nov (+169) it is −158.
   E neighbourhood (22-day totals), X × cooldown 5/7/10/12/15:
     X .10: −7 −98 −26 −337 −14 · .125: −324 −271 −267 −286 −340 · .15: −468 −532 −447 −391 −436 · .175: ≤ −493 · .20: ≤ −290
   → E (−447) in the valley; no positive cell left anywhere in the grid (X .10 row all ≤ 0 now) → no plateau, nothing to test.
   Rolling-window lean (win 10–30): ≤ 35 trades, all ≤ +36.
   M1 money-state flips: 312 · edge vs drift +0.33 / −0.10 / −0.16 at 10/20/30 · 11/22 days + (14 Dec +2.3 @20, 15 flips) → **NO EDGE**.
   **F2 (M2) forward day 10: RIGHT** (money +1 with a +15.3 gap; 09:35 → 10:35 +10.3). Forward **6/10**; 22-day 17/22 (77 %;
     agree-with-gap 77 % n 13, against 78 % n 9). 6/10 forward is not distinguishable from a coin; keep counting.
   **F3 (N24) forward day 6: WRONG** (money +1 → 15:50 −88.8). Forward **2/6**; 22-day hit 64 %, mean +25.8 (the 10:35 → 15:50
     part alone: +7.0, 55 %). F3 is failing forward.
   N4 morning lean → afternoon: 16/22 (73 %) — 14 Dec right (AM −11.5, barely negative → PM −37.0). N6 first-hour break + lean:
     +66.5 over 21 (62 %; 14 Dec +22.4: break down 11:33, lean agreed).
   **N37(b) forward day 4: RIGHT** — prev close → 10:00 = +35.75 → SHORT 15:30 (7014.5) → close (6984.5) = **+30.0**. Forward
     **1/4, −69.2** (9 Dec −75.6, 10 Dec −21.0 Yahoo, 11 Dec −2.6, 14 Dec +30.0). Verdict after ≥ 10 forward days.
   **N38 forward day 3: WRONG** — 15:30 at x = 0.09 of the day's range (near the low) → LONG → **−30.0** (the close was the low).
     Forward **0/2** (10 Dec −21.0, 14 Dec −30.0). Twice now it bought a one-way down close.
   **N33 forward day 4: WRONG** — 11:00 price +6.3 vs open and money before 11:00 +2,124 agree → long 11:00 → 13:00 = **−71.9**.
     Forward **0/2, −108.9**.
   **N29 forward day 5: −8.0 edge** (3 signals: fade 11:34 sell-money minute −29.3, fade 14:53 / 15:29 buy-money minutes +3.5 /
     +6.0; pooled edge on the fade side −8.0) → forward 4 signal days · 13 signals · pooled ≈ −1.9 · **1/4 days**. Failing.
b) DT tab (14 zip days, recomputed offline; edge20 = fw20 − same-day random)
   DT v2 follow 39 sig · edge20 +2.2 · edge30 +3.9 · **9/13** days + (**14 Dec 2 sig · −15.2**, GEX>0 share 0) · follow & GEX>0 18 ·
     +3.4 · 4/5 (none today). Second losing day in a row for follow (11 Dec −20.1).
   DT v2 initiation 193 · −0.9 · 5/14 days + (14 Dec 21 · +0.03) → still negative.
   S1 middle/more 345 · +1.3 · edge30 +2.5 · 8/14 (14 Dec −1.1) · S1 fewer 211 · +1.2 · 8/14 (14 Dec −2.6).
   **S6 fewer 116 · edge20 +1.8 · edge30 +5.3 · t20 1.0 · 11/14 zip days** (14 Dec 10 sig · **−2.2**, second losing day running).
     With 12/16/18 Nov (zips gone): **13 of 17 days**. S6 middle 101 · +1.0 · 8/14 (14 Dec −8.7) · S6 more 107 · +1.1 · 9/14 (−10.1).
     Fewer lost less than middle/more again today. Verdict unchanged: **still worth the §34 APPROVE** — the case is consistency
     and "never worse than the other tiers", not size (t20 1.0; the pooled edge has shrunk from +3.8 on 3 Dec to +1.8).
   S7 more 101 · +2.5 · 10/13 (14 Dec −0.5). S4 middle 40 · +2.4 · 10/13 (14 Dec 2 sig −15.2 = the DT follow signals). S3 ≈ 0.
   N18 confluence S1+S6: 102 · −0.75 · 6/14 → still fails.
c) ORDERFLOW
   Extremes: 4 events on 14 Dec (all "follow the low": 11:32 +27.5, 11:47 +28.8, 12:16 +3.5, 15:58 n/a); WF verdict SIT OUT both
     ways → no trade (it would have made +59.8). WF cumulative unchanged: sess off 19 −158.7, on 17 −45.4.
   Unusual flags, app code v0.49.0 (n16.py; thin 4 + 7 Dec baselines out of the cut-offs as the app does; new positions = this
     session's volume vs 09:30 OI), walk-forward cut-offs, SPX 20 min, edge vs same-day same-direction orders, 14 days
     (day-avg / pooled / days +):
     new positions dm OFF: crosses ON 604 · +0.28 / +0.63 · 9/14, OFF 594 · +0.36 / +0.74 · 9/14 ·
     **drop mid ON 473 · +0.70 / +1.16 · 9/14** (crosses on/off identical) — 14 Dec dm ON 23 flags · **−2.99**, hit 48 % (dm OFF
     30 · +1.48). The dm ON lead slipped (9/13 → 9/14; pooled +1.38 → +1.16).
     big 815 · +0.28 / +0.36 · 6/14 (14 Dec 81 · **+4.50**, its best day) → still no. burst 445 · −0.31 · 8/14 → no.
     pay 9 days · +3.28 / +3.85 · 4/9 (14 Dec 5 · −3.4).
   Cost baseline (cost2.py, call+put pair): **−0.50 pts/contract (median −0.70)** over the full days; 14 Dec −0.45 (median −0.65).
     Hurdle −0.5 … −0.7 per contract.
   ES 5-min net delta $ vs SPX: same-bar +0.13, next bar +0.05 (14 Dec −0.06 / +0.20) → not predictive.
d) TERRAIN
   (i) **No Dan / VolSignals screenshot today** (only the AG post, scored elsewhere — see the header). Sign-source tally unchanged:
       24 Nov naive · 25 Nov signed/opening · 2 Dec opening book Total / single-leg 0DTE · 11 Dec single-leg (Gamma 0DTE) and
       single-leg/opening with OI weighting (Charm Total).
   (ii) TG — 400-config Gamma grid = every coded setting (sign source naive / signed all / single-leg / opening book × expiry
       sets 0DTE, 0+1DTE, 0DTE+book .35 / 1, 0+1DTE+book .35 × 4 weightings × volume weight .05 / .25 / 1 × Aggregate / Per-strike;
       Percentile 95, pockets OFF; hourly checkpoints 10–15 h; 11 zips with a chain, 52–53 checkpoints/config; ~80 min to run).
       H1' (field at spot vs next-60-min range, within-day) rho min −0.18 · median −0.04 · max +0.20. Best = naive · 0DTE / 0+1DTE ·
       any volume weighting · Aggregate at −0.18 (a block of naive-Aggregate configs tie) vs max-null 5th pct −0.32 → **NO** for
       best-of-grid.
       **Current default (naive · 0DTE+book.35 · VeO .25 · Aggregate): rho −0.16** (was −0.17) · toward-zero 65 % (n 31) · red 62 %.
       Within-day shuffle for this one pre-specified config (2,000 perms): **p = 0.013** (was 0.010). Per day **5 of 10 negative** —
       **14 Dec +0.09** (red at spot at all 6 checkpoints; the next-hour range didn't rank with it), 11 Dec +0.50, 9 Dec −0.49, 8 Dec
       −0.66, 3 Dec +0.49, 2 Dec −0.60, 1 Dec −0.66, 30 Nov −0.80, 25 Nov +0.40, 23 Nov +1.00.
       By family (median over configs): naive −0.09 · single-leg −0.05 · opening +0.10 · signed all +0.13; Aggregate −0.05 vs
       Per-strike +0.04. H2' toward-zero: max-null 95th pct 100 % → no information.
       Reading: 8th run with the default leaning the predicted way at a small shuffle p, but now only 5 of 10 days agree and the
       pooled rho is flat — a lead that isn't growing. Raw-data sign-source tally: naive still the best family (as 24 Nov / §36).
   (iii) H3 max/min lines (app defaults; research/mm/prereg.txt), zip days with a chain:
       Gamma: A/B MAX 2 / 6 touches · 100 % / 83 % vs null 100 % / 79 % (no new) · **A/B MIN 11 touches (6 on 14 Dec) · 73 % reversal
       vs null 68 %** (14 Dec 67 % vs 49 %, the first day the MIN line beat its null clearly) · CI −13 % … +18 % · 1/3 days → too few.
       Delta Change: **0 resolved touches** again (12 days).
       Charm B MIN 31 touches · 48 % reversal vs null 59 % · 4/11 days (14 Dec 3 · 67 % vs 73 %) · CI −30 % … +5 % → still below null.
e) VOLLAND AS WRITTEN (v0.49.0 MAIN track: VA.states → VA.alerts_guide → VA.grade_guide, rules "guide (as written)", 0DTE, replay
   exactly as the tab; va_guide.py). **14 Dec = 3rd out-of-sample day and the first full one** (66 steps from 10:30; open 7081.46,
   opening straddle 51.15 → OUT OF BOUNDS line 1.5 × 51.15 = 76.7 from the open).
   Guide paradigm Sidial 38 · Anti-GEX 15 · GEX 13 steps.
     PARADIGM 10:30 = **Sidial** (info: stand aside, no trade) — it held 58 % of the steps.
     **OUT OF BOUNDS 12:30 short at 7002.8** (SPX 78.7 below the open) → −18.4 @15 · **−13.1 @30** · −29.9 @60 — the alert is
       graded in the direction the app gives it (dir −1) and SPX bounced 38 pts after it; right only on the close.
     **DEALER O'CLOCK 13:30 buy at 7032.7** → +12.1 @15 · **+8.0 @30** · −6.2 @60.
     No FADE / BREAK (they only exist on BofA days), no STOP / TARGET.
   **Track (seed 12 Nov – 8 Dec + 9, 11, 14 Dec; directional rows graded at 30 min):**
     kind            alerts  days  graded   pts30   right   notes
     PARADIGM            16    16       6   +111.4   6/6    only GEX / Anti-GEX days trade (none since 8 Dec)
     FADE                13     3      11   +116.7  10/11   BofA days only (16 Nov, 9 Dec, 11 Dec)
     BREAK               14     4      11    −36.3   3/11   **hit10 (10 pts in 5 min) 0 / 14**
     DEALER O'CLOCK      16    16      16    −22.6   8/16   coin flip
     OUT OF BOUNDS        3     3       2    +15.7   1/2
     PARADIGM trade to its own exit: none today (Sidial) → unchanged +82.6 over 6 trades, 4/6 (all in-sample days).
   Guide paradigm at 10:30 → rest of day: 14 Dec **Sidial → move −127.1, range 130.4** (the guide reads Sidial as the volatile
     paradigm — today it was). Range by paradigm now: Sidial 2 + 3 + 14 Dec 40 / 59 / 130 (mean 76) · BofA 25 Nov 207, 9 Dec 116,
     11 Dec 49 (afternoon only) · GEX 52 · Anti-GEX 57. Direction for GEX/Anti-GEX unchanged 4/6. Still far too few days.
   **core/data/volland_guide_track.json on this branch = seed + 9 + 11 + 14 Dec rows.** Main's copy ends 8 Dec → refresh needs APPROVE.
   Secondary — old tuned version (VA.alerts): 14 Dec BIAS short 10:45 at 7102.3 → **+5.9 @30** (+40.7 @60) · BIAS long 13:35 at 7039.8
     → −4.1 · OUT OF BOUNDS 12:30 −13.1 · DEALER O'CLOCK +8.0 · RANGE 11:40 · ASIDE 13:05; tuned paradigm Anti-GEX at 10:30 →
     direction right (−127.1). Tuned track through 14 Dec: BIAS 20 · 15 graded · −97.8 (avg −6.5 · 33 %) · BREAK 12 · −59.7 · DEALER
     O'CLOCK 15 · −11.9 · FADE 5 · +74.8 · 5/5 · OOB 3 · 2 graded · −23.2 (volland_alerts_track.json on this branch has 14 Dec too).
     **H7 (fade BIAS) day: 2 trades · −1.8** (fade lost 5.9, won 4.1) → OOS 7 trades · −23.4 · 4/7 · H8 / H9: no event (H8 2/4,
     −14.0 · H9 1/1).
f) SKEWBOT AS WRITTEN (v0.49.0 MAIN track; sb_written.py; averages = SB.base_window(profiles before the day, 15)). **PROVISIONAL:
   14 sessions before 14 Dec** (11 Dec's profile is thin and left out). 14 Dec's own profile is full → **the next recorded day is
   the first with 15 sessions (not provisional).**
   **14 Dec** (67 steps 10:00–15:30): **bullish 40** · whippy 17 · range-bound 9 · bearish 1.
     bullish → **−5.9 @30 signed, 13/40 right** (the tilt read "bullish" through most of a 143-pt-range down day) · bearish 1 → +46.0
     (right) · range-bound 9 → |30-min move| 22.5, next-hour range **+9.7 vs the day** (wider — against the playbook) · whippy 17 →
     |30-min move| 10.5, next-hour range **−8.3 vs the day** (narrower — against the playbook).
     **ENTRY ×9**: long 10:30 −23.8 · long 10:40 −6.8 · short 10:50 −4.7 (+53.5 @60) · long 11:55 −21.2 · short 12:10 +17.6 · long
     12:20 −1.2 · short 12:40 +3.1 · short 13:00 −16.8 · short 13:15 −21.7 → **long 0/4, −53.0 @30; short 2/5, −22.5 @30**.
     ATM: dumping 40 steps → −10.0 @30 · rising 18 → −10.0 (no difference).
   **Track (seed + 9 + 11 + 14 Dec, 12 days; tilt = every 5-min step):**
     rule               n   pts30 avg   right   days
     tilt bullish     266     +1.5      56 %    11
     tilt bearish     142     −5.0      45 %    10      (SPX on average ROSE after "bearish")
     tilt range-bound 152    |10.0|      —      12
     tilt whippy       74    |14.2|      —       9
     ENTRY long        18     −6.3      29 %     7
     ENTRY short       36    −13.8      32 %     8
   Walk-forward replay vs same-day drift (all replayed days): bullish +1.2 @30 vs drift −0.4 (5/9 days +), bearish −5.6 vs drift −6.3
   (6/9) → direction calls add ≈ nothing beyond the day's drift. **Range reading — weakened today:** on the days with ≥ 7 sessions
   of averages (8 days, 30 Nov – 14 Dec) next-hour range after range-bound **−1.8 vs the same day (narrower on 6/8 days)**; with a
   day + half-hour fixed-effect control −1.5 (5/8); after whippy **+3.4 (wider 4/6)**, +4.4 FE (3/6). (§36 had −4.5 (7/8) / +5.8
   (6/7) — the hour-control there was computed differently; today both states went the wrong way.) A lead that is fading.
   ENTRY long and short both clearly negative now (−6.3 / −13.8 @30). ATM dumping +2.0 @30 vs rising +0.4 over all days (long right
   53–54 %) → no verdict.
   **core/data/skewbot_written_track.json on this branch = seed + 9 + 11 + 14 Dec.** Main ends 8 Dec → refresh needs APPROVE.
   Secondary — old tuned (v0.46 rules): BULL 175 · +2.0 @30 · 61 % · 4/8 days (14 Dec 33 · −5.2) · BEAR 25 · +1.1 · RANGE −2.0 ·
     WHIPPY +11.8 range60. Flex: F1 46 · −6.6 @30 · 26 % · F2 18 · +0.5 · A2 12 · +0.3 · A1 1 · −33.9. 14 Dec F1 8 · −8.1, **F2 5 ·
     +13.6**, A2 3 · +16.1, A1 1 · −33.9 → **H10 (fade F2) −13.6 → OOS 1/2 days** · **H11 (F1) −8.1** → OOS mean ≈ −7.8 over 23 alerts.
g) NEW IDEAS (pre-registered 16:54 ET in prereg.txt before n47n49.py was written; 14 Dec seen only as a Yahoo daily bar → kept
   out of every verdict and listed as "seen")
   **N47 opening ATM-IV drift (09:31 → 10:00) → rest-of-day range: TOO FEW** — only 6 zip days have 0DTE chain snapshots in both
     windows and reach 15:55 (20 Nov, 24 Nov, 4, 7, 11 Dec have no chain then; 23 / 25 / 30 Nov copies end early) → walk-forward
     leaves **1 prediction** (9 Dec, right). ATM IV fell 09:31 → 10:00 on every one of the 6 days (−0.8 … −5.6 vol pts). 14 Dec
     (seen): dIV −5.6 (largest drop) → "narrow" → wrong (rest-of-day range 135). No information yet.
   **N48 lunch compression → wide afternoon: TOO FEW and ≈ coin** — 11 predictions · hit 55 % (base rate "wide" 45 %). 14 Dec (seen):
     lunch/morning 0.54 → "narrow" → wrong (afternoon range 64.5 vs median 41).
   **N49 0DTE volume magnet (strike with the most 09:30–12:59 0DTE volume; trade toward it 13:00 → 15:50): TOO FEW** — 4 full-morning
     trades · hit 75 % · mean +5.2 (control always-long −3.2 on 6 days); 2 more days had K* within 5 pts (no trade); 3 thin-morning
     days reported and excluded (4, 7, 11 Dec: +5.6 / +13.1 / +41.0). 24 Nov's K* was 6950 (260 pts away, thin 213 k contracts) —
     the rule as written trades it. 14 Dec (seen): K* 7100, 84 pts above spot → long → −7.9. Not enough to carry forward; re-run
     when more full days exist.
   None goes forward as a candidate.
Verdict: nothing in the app changes. Full day, recorder up from 04:45 ET.
**Rule A forward check FAILED** (day 3 −156.0, dropped to the 88th pctile) → Rule A is off the APPROVE list.
S6 "fewer" 13/17 days — two losing days running, but still the most consistent S6 tier and never worse than middle/more on pooled
edge → the §34 APPROVE request stands, with the caveat that its edge has roughly halved since 3 Dec.
Forward tallies: F2 6/10 · F3 2/6 · N29 1/4 days (pooled −1.9) · N33 0/2 · N37(b) 1/4 (−69.2) · N38 0/2 · H7 4/7 (−23.4) · H8 2/4 ·
H9 1/1 · H10 1/2 · H11 ≈ −7.8/alert. Failed / too few today: N47, N48, N49 (all too few).
Leads still alive: unusual new positions dm ON (9/14, slipping), DT follow (9/13, two losing days), Volland FADE on BofA days (10/11,
3 days), Terrain default H1 (p 0.013, 5/10 days — not growing), SkewBot range reading (fading).
Decisions for the user (each needs APPROVE):
(1) **Make "fewer" the S6 default** (display tier only; 13/17 days). Unchanged from §34–§36.
(2) **Refresh main's core/data/volland_guide_track.json and skewbot_written_track.json** from this branch (adds 9 + 11 + 14 Dec;
    data only). Optional: volland_alerts_track.json (tuned, secondary).
(3) Memory check (no APPROVE, information): container peak 81 % of the cap today (2,493 MB) with mem_thins 44 / errors 40 on the
    busiest tape so far — up from 67–69 % on 8–11 Dec. The 65 / 78 % guard held; worth watching on the next 2 M-print day.

## §38 · 15 Dec — daily research run #16 (scheduled; scoring only, nothing in the app changed)
**Data: FULL close copy, recorder up from 03:27 ET — but memory hit a new high.** status.json (close copy): **v0.51.0**, uptime 764.1 min
at 16:11 → started ≈ 03:27 ET, no restart. One **re-seed 15:39:02–15:41:05** (replay 6,019 prints, 1-min backfill 170/182 contracts,
sweep 16:07 116 contracts, 0 new) — **no gap** in the tape (every RTH minute has prints; chain snapshots 03:28–16:11, 478, max gap 5.2 min).
prints 1,915,376 (0DTE contracts 3.93 M), ES 38,071, token_refreshes 4, auto_recovered 0, flush_error none.
**Memory: rss 1,640 / peak 2,237 MB, container 1,889 / peak 2,702 of 3,072 MB (88 %)** — 14 Dec 81 %, 8–11 Dec 67–69 %. mem_log: container
2,191 → **2,730 MB at 15:39** (the re-seed, ≈ 340 MB below the cap) and 2,623 at 16:06 (the close ship); **mem_thins 368** (14 Dec 44),
errors 40; **book: "skipped: memory 1,574 MB"** (the long-dated book refresh was skipped by the guard; book.parquet still holds 1,493
legs with OI, so the Terrain book sets were scored). ship_log 15 Dec: 12:00 33.8 MB (1,879 → 1,894) · 14:00 39.3 MB (1,955 → 2,018) ·
15:30 48.7 MB (2,377 → 2,053) · 15:50 51.5 MB (2,229 → 2,216) · close 54.3 MB (2,317 → 2,277) · close#2 54.4 MB (2,023 → 1,860) — all OK.
Release data-2026-12-15 holds only the close zip (54.4 MB, the fullest). state/lean/2026-12-15.json 390 RTH min · state/unusual/
2026-12-15_SPX / _ES written (not thin) · **state/skewbot/2026-12-15.json written, thin: false.**
Market (spx1m / Yahoo ^GSPC): prev close 6984.58 · open 7019.08 (**gap +34.5**) · **high 7025.1 at 09:30** · 6943 by 10:30 · chop
6925–6970 to 15:00 · last-half-hour leg down · **close 6893.8 = the day's low at 15:59 (−90.8, −1.31 %)**. Range 131.7. Second day running
that closed on its low.
**No SPX BB item was read or scored (user, 8 Dec).** H4/H5/H6/AM-calls and the call log stay dropped (user APPROVE 9 Dec).
Screenshots: branch research-screens has **no Dan / VolSignals screenshot for 15 Dec** and none unscored from earlier dates (folders
2026-12-11 scored in §36; 2026-12-14 = AG post, scored in its own session).
Shipped on main since §37 (user APPROVE 15 Dec): v0.50.0 Tetris on AG's global scale · **v0.50.1 S6 always at its "fewer" tier** (§34–§37
request) · v0.51.0 **SkewBot "as taught" (videos) is the tab's default** · data commit bdd0234 = the three track files through 14 Dec (§37
request). App code scored = origin/main v0.51.0. Scripts / prereg / outputs: research/daily/2026-12-15/ (prereg.txt written 16:53 ET
before n50n52.py was coded; new: sb_taught.py; tg.py takes TG_DAYS / TG_OUT so the grid runs as two parallel halves — same rows).
Days: lean 23 (5 Nov – 15 Dec, no 10 Dec), zips 15 (20 Nov – 15 Dec; 4 + 7 Dec thin, 11 Dec half).

a) LEAN (single-leg 0DTE, **23 days**, null = 200 time-shifted-flow runs)
   rule  total   days up  trades  all-prints  null p50/p95  pctile   15 Dec
   A    +269.9   10/23      42     −363.0    −170 / +458     88 %    **+54.7** (1 trade)
   B    −515.8    9/23     252      −41.6    −316 / +345     26 %    +20.2 (13)
   D    −203.5    8/23     171     −446.5    −446 / +25      78 %    −27.8 (11)
   E    −433.8   10/23     197     −269.1    −154 / +416     18 %    +13.1 (5)
   Rule A forward check (set 8 Dec) already **FAILED on 14 Dec** (fell below the 95th pctile). Counted on for information: day 4 = UP →
     2 up / 2 down; A stays at the 88th pctile. Not on the APPROVE list.
   E neighbourhood (23-day totals), X × cooldown 5/7/10/12/15:
     X .10: +23 −107 −30 −397 −32 · .125: −254 −237 −291 −370 −367 · .15: −423 −533 −434 −364 −378 · .175: ≤ −414 · .20: −604 −423 −331 −239 −348
   → one positive cell (X .10 / cool 5, +23) surrounded by losses = a spike, not a plateau; E (−434) in the valley. Nothing to test.
   Rolling-window lean (win 10–30): ≤ 37 trades, all ≤ +36.
   M1 money-state flips: 325 · edge vs drift +0.40 / +0.09 / +0.05 at 10/20/30 · 12/23 days + at 20 (15 Dec +4.5 @20, 13 flips) → **NO EDGE**.
   **F2 (M2) forward day 11: RIGHT** (money −1 against a +34.5 gap; 09:35 → 10:35 −53.9). Forward **7/11**; 23-day 18/23 (78 %; agree-
     with-gap 77 % n 13, against 80 % n 10). Still not distinguishable from a coin on 11 forward days (p ≈ 0.27); keep counting.
   **F3 (N24) forward day 7: RIGHT** (money −1 → 15:50 +98.2). Forward **3/7**; 23-day hit 65 %, mean +29.0 (10:35 → 15:50 part +8.6, 57 %).
   N4 morning lean → afternoon: 17/23 (74 %) — 15 Dec right (AM −1,595 → PM −22.6). N6 first-hour break + lean: +46.5 over 22 (59 %;
     15 Dec −20.0: break down 10:57, lean agreed, SPX bounced 20).
   **N37(b) forward day 5: RIGHT** — prev close → 10:00 = +7.9 → SHORT 15:30 (6936) → close = **+42.2**. Forward **2/5, −27.1** (9 Dec −75.6,
     10 Dec −21.0 Yahoo, 11 Dec −2.6, 14 Dec +30.0, 15 Dec +42.2). Verdict after ≥ 10 forward days.
   **N38 forward day 4: WRONG** — 15:30 at x = 0.14 → LONG → **−42.2**. Forward **0/3, −93.2** (all three times it bought into a close that kept falling).
   **N33 forward day 5: RIGHT** — 11:00 price −73.5 vs open and money −3,091 agree → short 11:00 → 13:00 = **+1.5**. Forward **1/3, −107.4**.
   **N29 forward day 6: +2.0 edge** (1 signal: fade the 13:41 sell-money minute) → forward 5 signal days · 14 signals · pooled ≈ −1.6 · **2/5 days**.
   Other money rules re-run (all still FAIL): N26 hit 26 % · N27 13 · −2.3 · N28 q99 60 · edge −1.7 · 5/15 days · N39 18 · −3.8 (fade side
     +3.8, not registered) · N40 22 · −4.1.
b) DT tab (15 zip days, recomputed offline; edge20 = fw20 − same-day random)
   DT v2 follow 41 sig · edge20 +1.6 · edge30 +3.2 · **9/14** days + (**15 Dec 2 sig · −19.4**, GEX>0 share 0) — third losing day running
     (11 Dec −20.1, 14 Dec −15.2). follow & GEX>0 18 · +3.4 · 4/5 (no GEX>0 day since 8 Dec).
   DT v2 initiation 213 · −1.0 · 5/15 days + (15 Dec 20 · −1.7) → still negative.
   S1 middle/more 373 · +1.4 · edge30 +2.7 · 9/15 (15 Dec 28 · **+1.7**) · S1 fewer 232 · +0.9 · 8/15 (15 Dec 21 · −2.2).
   **S6 (now always "fewer", v0.50.1): 126 · edge20 +1.5 · edge30 +4.9 · t20 0.9 · 11/15 zip days** (15 Dec 10 sig · **−2.2** — third losing
     day running) → with 12/16/18 Nov (zips gone) **13 of 18 days**. Pooled edge20 +3.8 (3 Dec) → +1.8 (14 Dec) → +1.5 today. Note: with the
     v0.51.0 code the S6 middle/more tiers replay identical to fewer (the tier is forced), so the tier comparison can no longer be made from
     main's code — fewer vs middle/more is frozen at §37 (fewer never worse on pooled edge). First live day of the new default: a loss.
   S7 more 107 · +2.0 · 10/14 (15 Dec 6 · −6.2). S4 middle 42 · +1.8 · 10/14 (15 Dec 2 sig −19.4 = the DT follow signals). S3 ≈ 0.
     S5 middle 213 · −1.0 · 5/15.
   N18 confluence S1+S6: 82 · −1.1 · 6/15 → still fails (S1 without S6 +2.1).
c) ORDERFLOW
   Extremes: 9 events on 15 Dec (all "follow the low": 10:00 +28.2, 10:15 −4.2, 10:57 −19.5, 12:15 +7.1, 12:32 −9.1, 12:53 −15.2, 13:41 −13.2,
     13:56 −25.4, 15:50 n/a) → follow would have lost **−51.2**; the WF verdict was SIT OUT both ways → no trade. WF cumulative unchanged:
     sess off 19 −158.7, on 17 −45.4.
   Unusual flags, app code v0.51.0 (n16.py; thin 4 + 7 Dec baselines out of the cut-offs; new positions = this session's volume vs 09:30
     OI), walk-forward cut-offs, SPX 20 min, edge vs same-day same-direction orders, 15 days (day-avg / pooled / days +):
     new positions dm OFF: crosses ON 641 · +0.35 / +0.68 · 10/15, OFF 630 · +0.46 / +0.80 · 10/15 ·
     **drop mid ON 503 · +0.86 / +1.28 · 10/15** (crosses on/off identical; @30 min +1.35 / +1.75 · 10/15) — 15 Dec dm ON 30 flags · **+3.09**,
     hit 63 % (dm OFF 37 · +1.41). Back to 10/15 after slipping on 14 Dec.
     big 922 · −0.21 / +0.22 · 5/15 (15 Dec 75 · −1.34) → no. burst 468 · +0.22 / −0.33 · 9/15 (15 Dec 8 · +3.88) → no. pay 10 days ·
     +3.11 / +3.82 · 5/10 (15 Dec 1 · +1.6).
     Tab-default view (of.py, 30 min): new 480 · edge +1.37 · 9/15 days (15 Dec 30 · +7.07, 67 % right).
   Cost baseline (cost2.py, call+put pair): **−0.50 pts/contract (median −0.70)** over the full days; 15 Dec −0.53 (median −0.55).
   ES 5-min net delta $ vs SPX: same-bar +0.13, next bar +0.04 (15 Dec +0.24 / −0.05) → not predictive.
d) TERRAIN
   (i) **No Dan / VolSignals screenshot today.** Sign-source tally from screenshots unchanged: 24 Nov naive · 25 Nov signed/opening · 2 Dec
       opening book Total / single-leg 0DTE · 11 Dec single-leg (Gamma 0DTE) and single-leg/opening with OI weighting (Charm Total).
   (ii) TG — 400-config Gamma grid = every coded setting (sign source naive / signed all / single-leg / opening book × expiry sets 0DTE,
       0+1DTE, 0DTE+book .35 / 1, 0+1DTE+book .35 × 4 weightings × volume weight .05 / .25 / 1 × Aggregate / Per-strike; Percentile 95,
       pockets OFF; hourly checkpoints 10–15 h; 12 zips with a chain, 58–59 checkpoints/config; two parallel halves, ~70 min).
       H1' (field at spot vs next-60-min range, within-day) rho min −0.16 · median −0.04 · max +0.22. Best = naive · 0DTE / 0+1DTE · any
       volume weighting · Aggregate at −0.16 vs max-null 5th pct −0.32 → **NO** for best-of-grid.
       **Current default (naive · 0DTE+book.35 · VeO .25 · Aggregate): rho −0.14** (was −0.16) · toward-zero 62 % (n 32) · red 66 %.
       Within-day shuffle for this one pre-specified config (2,000 perms): **p = 0.011** (was 0.013). Per day **6 of 11 negative** —
       **15 Dec −0.20** (red at spot at all 6 checkpoints), 14 Dec +0.09, 11 Dec +0.50, 9 Dec −0.49, 8 Dec −0.66, 3 Dec +0.49, 2 Dec −0.60,
       1 Dec −0.66, 30 Nov −0.80, 25 Nov +0.40, 23 Nov +1.00.
       By family (median over configs, all days): naive −0.10 · single-leg −0.05 · signed all +0.03 · opening +0.14; Aggregate −0.05 vs
       Per-strike +0.02. **15 Dec alone (6 checkpoints): signed all / single-leg −0.37 ≈ naive −0.29, opening +0.31** (opening book wrong
       again). H2' toward-zero: max-null 95th pct 100 % → no information.
       Reading: 9th run with the default leaning the predicted way at a small shuffle p; 6/11 days agree; pooled rho −0.14 — a lead that is
       neither growing nor dying. Raw-data sign-source tally: naive still the best family overall.
   (iii) H3 max/min lines (app defaults; research/mm/prereg.txt), 13 zip days with a chain:
       Gamma: A/B MAX 2 / 6 touches · 100 % / 83 % vs null 100 % / 79 % (no new) · A/B MIN 12 touches · **67 % reversal vs null 64 %**
       (15 Dec 1 touch · broke, null 20 %) · CI −15 % … +16 % · 1/4 days → too few, no edge.
       Delta Change: **0 resolved touches** again (13 days).
       Charm B MIN 36 touches · **56 % reversal vs null 61 %** · 5/12 days (**15 Dec 5 touches · 100 % vs 74 %**, its best day) · CI −26 % … +10 %
       → still below null overall. Charm A MIN 2 touches.
e) VOLLAND AS WRITTEN (v0.49.0 MAIN track, unchanged in v0.51.0: VA.states → VA.alerts_guide → VA.grade_guide, "guide (as written)",
   0DTE, replay exactly as the tab; va_guide.py). **15 Dec = 4th out-of-sample day** (66 steps from 10:30; open 7019.08, opening straddle
   53.05 → OUT OF BOUNDS line 1.5 × 53.05 = 79.6 from the open).
   Guide paradigm by step: BofA 25 · GEX 24 · Anti-GEX 13 · Sidial 4.
     PARADIGM 10:30 = **Sidial** (stand aside, no trade) — set once for the day per p.28, although Sidial held only 6 % of the steps after
       it (BofA/GEX most of the day). Because the day's paradigm is Sidial, **no FADE / BREAK** fire (BofA-day alerts only). The guide is
       explicit that the paradigm is set at 10:30, so nothing here is ambiguous; it just means the BofA hours were not traded.
     **OUT OF BOUNDS 12:35 short at 6931.8** (87 below the open) → −4.3 @15 · **−21.4 @30** · +2.1 @60 (SPX bounced 20 after it again).
     **DEALER O'CLOCK 13:30 buy at 6936.5** → −11.1 @15 · **−6.9 @30** · +7.9 @60.
   **Track (seed 12 Nov – 8 Dec + 9, 11, 14, 15 Dec; directional rows graded at 30 min):**
     kind            alerts  days  graded   pts30   right   notes
     PARADIGM            17    17       6   +111.4   6/6    only GEX / Anti-GEX days trade (none since 8 Dec)
     FADE                13     3      11   +116.7  10/11   BofA days only (16 Nov, 9 Dec, 11 Dec)
     BREAK               14     4      11    −36.3   3/11   hit10 (10 pts in 5 min) 0 / 14
     DEALER O'CLOCK      17    17      17    −29.5   8/17   coin flip
     OUT OF BOUNDS        4     4       3     −5.7   1/3    graded in the app's direction (continuation); 2 of 3 bounced
     PARADIGM trade to its own exit: none today (Sidial) → unchanged +82.6 over 6 trades, 4/6 (all in-sample days).
   Guide paradigm at 10:30 → rest of day: 15 Dec **Sidial → move −70.5, range 83.5** (Sidial = the volatile paradigm in the guide; 2nd day
     running it was). Range by paradigm: Sidial 2 + 3 + 14 + 15 Dec 40 / 59 / 130 / 84 (mean 78) · BofA 25 Nov 207, 9 Dec 116, 11 Dec 49
     (afternoon only) · GEX 52 · Anti-GEX 57. Direction for GEX/Anti-GEX unchanged 4/6. Still far too few days.
   **core/data/volland_guide_track.json on this branch = main's copy (through 14 Dec) + 15 Dec rows.** Refreshing main needs APPROVE.
   Secondary — old tuned version (VA.alerts): 15 Dec paradigm "mixed" most of the day (33/66 steps) · ASIDE 10:35 · BIAS long 11:45 at 6949.5
     → **−8.9 @30** · OUT OF BOUNDS −21.4 · DEALER O'CLOCK −6.9 · BREAK short 13:35 → +1.5 (stopped) · RANGE 14:50 · FADE long 15:35 / 15:45
     → −39.1 (one graded). Tuned track through 15 Dec: BIAS 21 · 16 graded · −106.8 (avg −6.7 · 31 %) · BREAK 13 · −58.2 · DEALER O'CLOCK
     16 · −18.8 · FADE 7 · 6 graded · +35.6 · 5/6 · OOB 4 · 3 graded · −44.6 (volland_alerts_track.json on this branch has 15 Dec too).
     **H7 (fade BIAS) +8.9** → OOS 8 trades · −14.5 · 5/8 · **H8 (fade BREAK) −1.5** → 2/5, −15.5 · **H9 (FADE) −39.1** → 1/2.
f) SKEWBOT AS WRITTEN (v0.49.0 MAIN track per the standing instruction; sb_written.py; averages = SB.base_window(profiles before the day,
   15)). **15 Dec = the first NON-provisional day: 15 full sessions before it.** (Since v0.51.0 the tab's default is "as taught" — scored
   below as its own line.)
   **15 Dec** (67 steps 10:00–15:30): **bullish 31** · bearish 23 · whippy 7 · range-bound 6.
     bullish → **−3.6 @30 avg, 11/31 right (−111.5)** — "bullish" through a 132-pt down day again (14 Dec 13/40) · **bearish → +7.2 @30,
     16/23 right (+165.6)** · range-bound 6 → |30-min move| 10.8, next-hour range **+5.9 vs the day** (wider — against the playbook) ·
     whippy 7 → |30-min move| 11.9, next-hour range **−1.6 vs the day** (narrower — against the playbook).
     **ENTRY ×5, all short**: 11:55 +19.5 · 12:10 +15.7 · 12:30 −3.5 · 13:40 −3.4 · 13:55 −27.5 → **2/5, +1.0 @30**. No long.
     ATM: dumping 36 steps → −3.6 @30 · rising 30 → −5.6 (no difference).
   **Track (seed + 9 + 11 + 14 + 15 Dec, 13 days; tilt = every 5-min step):**
     rule               n   pts30 avg   right   days
     tilt bullish     297     +1.0      54 %    12
     tilt bearish     165     −3.3      48 %    11      (SPX on average still ROSE after "bearish"; today was the exception)
     tilt range-bound 158    |10.0|      —      13
     tilt whippy       81    |14.0|      —      10
     ENTRY long        18     −6.3      29 %     7      (14 graded)
     ENTRY short       41    −12.0      33 %     9
   Walk-forward replay vs same-day drift (all replayed days): bullish +0.6 @30 vs drift −1.0 (5/10 days +), bearish −3.7 vs drift −4.7
   (7/10) → direction calls add ≈ 1 pt beyond the day's drift, not tradeable after costs. Range reading (days with ≥ 7 sessions of averages,
   9 days): next-hour range after range-bound **−1.4 vs the same day (narrower 6/9)**, after whippy **+2.9 (wider 4/7)** — both still the
   playbook's way but small and fading (§36 −4.5 / +5.8). ENTRY long and short both negative (−6.3 / −12.0 @30). ATM dumping +1.3 @30 vs
   rising −0.7 over all days (long right 51 / 49 %) → no verdict.
   **core/data/skewbot_written_track.json on this branch = main's copy + 15 Dec.** Refresh on main needs APPROVE.
   **SKEWBOT AS TAUGHT (v0.51.0 = the tab's default since this morning; replayed walk-forward, new sb_taught.py).** SB.alerts_taught with
   the same 15-session averages (+ their ±2σ), levels = prior-day H/L/C from the zip's own SPX minutes + put/call wall (OI × γ, first
   snapshots after 09:30). Nothing tuned. **Replay caveat:** the zips keep chain snapshots every 5 min, so bells are read on a 5-min grid;
   the changelog's 14 Dec example (bells 10:28 / 10:58, long 11:01 at the call wall) is off that grid and my replay of 14 Dec does NOT
   reproduce it (bells 10:30 / 13:35 / 15:15, one ENTRY short 13:36 at PDL → +7.4 @30). The live tab must be reading finer quote rows
   than the zip stores — scores below are for the zip-replayable version.
     15 Dec (first live day): BELL ×7 (10:15, 13:10, 13:40, 13:55, 15:33, 15:39, 15:43 — all call quote flex) · **ENTRY long 10:16 at
       6958.7** ("put flex elevated and fading" · location = PDL 6984 — touched at 10:06, already broken by 30 pts at the bell) → +0.9 @15 ·
       **−3.3 @30** · +1.3 @60 · RECROSS long 10:20 −9.1, 10:35 −8.2, 11:05 +5.2 @30. No PROTECT.
     All replayable days (13 Nov–15 Dec, ≥ 3 sessions of averages; 9 days with a bell):
       ENTRY 8 on 5 days · **+1.5 @30 avg · 5/8 right · sum +11.8** (long 6 · −0.7 · 3/6; short 2 · +7.9 · 2/2)
       RECROSS 38 on 10 days · 35 graded · **+4.3 @30 avg · 22/35 (63 %) · sum +149.5** (long 21 · +4.8 · 60 %; short 17 · +3.6 · 67 %)
       BELL 35 · PROTECT 11 (not graded, as the tab).
       fuel vs |30-min move| minus the same-day mean: fuel −1.0 · near −0.1 · scalp +0.8 → the "fuel = bigger moves" read is NOT seen.
     **core/data/skewbot_taught_track.json written on this branch** (the tab currently says "not replayed yet"). Adding it to main needs APPROVE.
   Secondary — old tuned (v0.46 rules): BULL 205 · +1.1 @30 · 57 % · 4/9 days (15 Dec 30 · −3.6) · BEAR 39 · +3.3 · 64 % (15 Dec 14 · +7.2) ·
     RANGE −1.8 · WHIPPY +9.0 range60. Flex: F1 52 · −5.8 @30 · 31 % · F2 19 · +0.3 · A2 13 · −0.7 · A1 1 · −33.9. 15 Dec F1 6 · +0.3, F2 1 ·
     −3.4, A2 1 · −13.2 → **H10 (fade F2) +3.4 → OOS 2/3 days** · **H11 (F1) +0.3** → OOS mean ≈ −6.1 over 29 alerts.
g) NEW IDEAS (pre-registered 16:53 ET in prereg.txt before n50n52.py was written; 15 Dec seen → kept out of every verdict, listed as "seen")
   **N50 late-day continuation (15:00 x ≤ 0.15 → short / ≥ 0.85 → long, to 15:55): TOO FEW** — 5 trades · hit 20 % · mean +8.9 (all from
     20 Nov's +74.1; the other four lost) · control always-long −4.2 (17 days). 15 Dec (seen): x = mid-range → no trade.
   **N51 opening gap fade (|gap| ≥ 10, 09:31 → 10:30 against the gap): FAIL** — 19 trades · hit 58 % · mean **−4.2** (with-gap mirror +4.2;
     all-days |move| 30.9). 23 Nov (+317 gap) −59.3 and 9 Nov −74.9 dominate; without those two it would be +3.2, 11/17 — but dropping
     the two worst days after seeing them is post-hoc, so the registered verdict stays FAIL (not carried forward). 15 Dec (seen):
     +34.5 gap → short → +56.4 (right).
   **N52 largest 0DTE put-buy minute → long 30 min: FAIL** — 8 days · pts +3.1 · hit 50 % · **edge +4.1 but positive on only 50 % of days**
     (carried by 1 Dec +36.8 and 30 Nov +14.8; 14 Dec −19.7). Mirror (largest call-buy minute → short): edge −5.7, 38 % — the call side
     points the other way, so this is not a symmetric "fade the biggest buyer" effect. 15 Dec (seen): put buyer 10:12 → long → edge +11.3.
   None goes forward as a candidate.
Verdict: nothing in the app changes. Full day, recorder up from 03:27 ET, but the container peaked at 88 % of its cap during a 15:39 re-seed.
Forward tallies: F2 7/11 · F3 3/7 · N29 2/5 days (pooled −1.6) · N33 1/3 · N37(b) 2/5 (−27.1) · N38 0/3 · H7 5/8 (−14.5) · H8 2/5 · H9 1/2 ·
H10 2/3 · H11 ≈ −6.1/alert. Failed / too few today: N50 (too few), N51, N52.
Leads still alive: unusual new positions dm ON (10/15, back up), Terrain default H1 (p 0.011, 6/11 days — flat), S6 fewer (13/18, three
losing days running, now the app default), DT follow (9/14, three losing days), Volland FADE on BofA days (10/11, 3 days), SkewBot-as-taught
RECROSS (63 % over 35, mostly pre-live days — needs forward days), SkewBot written range reading (small, fading).
Decisions for the user (each needs APPROVE):
(1) **Refresh main's core/data/volland_guide_track.json, volland_alerts_track.json and skewbot_written_track.json** from this branch (adds
    15 Dec; data only) **and add core/data/skewbot_taught_track.json** (first as-taught track: 9 replayable days + 15 Dec live; the tab's
    track table for "as taught" would then show it instead of "not replayed yet" — if the tab reads that file, which is a code question).
(2) **Memory** (information, any fix needs APPROVE): container peak 2,702 MB = 88 % of the cap (14 Dec 81 %, 8–11 Dec 67–69 %), from a
    re-seed at 15:39 that took the container to 2,730 MB; mem_thins 368; the guard skipped the book refresh. Two days running a mid/late
    session re-seed has been the peak. One more step of this size would reach the 3,072 MB cap in the last half hour — worth looking at
    why the recorder re-seeds intraday (13:18 on 14 Dec, 15:39 today) before the next busy day.

## §39 · 16 Dec — daily research run #17 (scheduled; scoring only, nothing in the app changed)
**Data: FULL close copy, recorder up from 08:13 ET; memory back to normal.** status.json (close copy): **v0.52.0** (token refresh only at
08:45 / 16:20 ET → token_refreshes 0 today), uptime 477.1 min at 16:10:50 → started ≈ 08:13 ET. One **reconnect 09:37:38** ("ExceptionGroup:
unhandled errors in a TaskGroup", session 83.2 min, container 1,505 MB) → re-seed 09:37:42–09:38:59 (replay 1,791 prints, 1-min backfill
177/182, sweep 16:06 116 contracts, 0 new) — **no gap**: all 390 RTH minutes have prints (min 1,610 / minute; 09:30–09:37 live 36,430 +
replay 2,166), chain snapshots 08:14–16:11, 264, max gap 5.1 min. prints 1,854,010, ES 40,246, errors 40, auto_recovered 0, flush_error none.
**Memory: rss 1,025 / peak 1,506 MB, container 1,746 / peak 2,226 of 3,072 MB (72 %)** — 15 Dec 88 %, 14 Dec 81 %. mem_thins **1** (15 Dec
368). The peak is before 12:52 (mem_log starts 12:52, max there 1,796 at 15:52), i.e. around the 09:37 re-seed / 09:39 book subscribe.
Book subscribed 09:39, 18 expiries, 1,404 legs, 1,344 with OI (**not** skipped today). ship_log 16 Dec: 12:00 24.4 MB (1,647 → 1,686) ·
14:00 38.1 (1,745 → 1,731) · 15:30 48.1 (1,773 → 1,771) · 15:50 51.0 (1,768 → 1,791) · close 16:05 53.4 (1,786 → 1,808) · **close#2 16:11
49.6 MB** (1,746 → 1,771) — all OK. The release holds only the close zip = the 16:11 copy (49.6 MB, smaller in MB than the 16:05 one; the
tape in it is complete, so nothing is visibly missing — noted only in case the "keep the fuller copy" test compares something else).
state/lean/2026-12-16.json written · state/unusual/2026-12-16_SPX / _ES written (not thin) · **state/skewbot/2026-12-16.json written, thin: false.**
Market (spx1m / Yahoo ^GSPC): prev close 6893.46 · open 6929.51 (**gap +36.1**) · sold off to **6885.9 at 11:11** (−43.6 from the open, just
below the prev close) · rally to **6993.8 at 13:51** · held 6970–6990 · **close 6974.08 (+80.6, +1.17 %)**. Range 107.9. First up day after
two closes on the low.
**No SPX BB item was read or scored (user, 8 Dec).** H4/H5/H6/AM-calls and the call log stay dropped (user APPROVE 9 Dec).
Screenshots: branch research-screens has **no Dan / VolSignals screenshot for 16 Dec** and none unscored (folders 2026-12-11, 2026-12-14 only).
Shipped on main since §38: v0.52.0 token refresh only 08:45 / 16:20 ET (no RTH re-seeds), trim after seed, reconnect log (+ SPX BB
v0.52.x, not looked at). App code scored = origin/main v0.52.0. Scripts / prereg / outputs: research/daily/2026-12-16/ (prereg.txt written
17:04 ET before n53n55.py was coded; tg.py ran as three parallel thirds — one third was OOM-killed and re-run, same rows).
Days: lean 24 (5 Nov – 16 Dec, no 10 Dec), zips 16 (20 Nov – 16 Dec; 4 + 7 Dec thin, 11 Dec half).

a) LEAN (single-leg 0DTE, **24 days**, null = 200 time-shifted-flow runs)
   rule  total   days up  trades  all-prints  null p50/p95  pctile   16 Dec
   A    +250.9   10/24      44     −382.2    −173 / +369     90 %    −19.0 (2 trades)
   B    −522.2    9/24     263     −115.8    −279 / +259     26 %     −6.4 (11)
   D    −292.2    8/24     182     −629.9    −451 / +58      72 %    −88.8 (11)
   E    −479.7   10/24     208     −410.5    −122 / +388     18 %    −46.0 (11)
   Rule A forward check (set 8 Dec) FAILED on 14 Dec; for information only: today DOWN → 2 up / 3 down. A at the 90th pctile. Not on the APPROVE list.
   E neighbourhood (24-day totals), X × cooldown 5/7/10/12/15:
     X .10: +92 −46 −102 −467 −111 · .125: −228 −240 −383 −458 −398 · .15: −434 −579 −480 −312 −377 · .175: ≤ −382 · .20: −614 −433 −341 −238 −359
   → still one positive cell (X .10 / cool 5, +92) with losing neighbours = a spike, not a plateau. E (−480) in the valley. Nothing to test.
   Rolling-window lean (win 10–30): ≤ 40 trades, all ≤ +36 → nothing.
   M1 money-state flips: 336 · edge vs drift +0.37 / +0.14 / +0.02 at 10/20/30 · 13/24 days + at 20 (16 Dec 11 flips, +1.7 @20) → **NO EDGE**.
   **F2 (M2) forward day 12: WRONG** (money +1 with a +36.1 gap; 09:35 → 10:35 −15.3). Forward **7/12**; 24-day 18/24 (75 %; agree-with-gap
     71 % n 14, against 80 % n 10). Coin-like on the forward days (p ≈ 0.39). Keep counting.
   **F3 (N24) forward day 8: RIGHT** (money +1 → 15:50 +52.0). Forward **4/8**; 24-day hit 67 %, mean +29.9 (10:35 → 15:50 part +11.1, 58 %).
   N4 morning lean → afternoon: 17/24 (71 %) — 16 Dec wrong (AM −590 → PM +54.0). N6 first-hour break + lean: +22.0 over 24 (54 %;
     16 Dec two signals −1.5 / −23.0).
   **N37(b) forward day 6: RIGHT** — prev close → 10:00 = +8.1 → SHORT 15:30 (6982.8) → close = **+12.9**. Forward **3/6, −14.1** (9 Dec −75.6,
     10 Dec −21.0 Yahoo, 11 Dec −2.6, 14 Dec +30.0, 15 Dec +42.2, 16 Dec +12.9). Three right in a row; verdict after ≥ 10 forward days.
   **N38 forward day 5: RIGHT** — 15:30 at x = 0.90 → SHORT → **+12.9**. Forward **1/4, −80.3**.
   **N33 forward day 6: WRONG** — 11:00 price −23.7 vs open and money −1,494 agree → short 11:00 → 13:00 = **−35.0** (the 11:11 low was the
     turn). Forward **1/4, −142.4**.
   **N29 forward day 7: +3.5 edge** (2 signals: fade 09:52 sell-money minute +19.6, fade 13:46 buy-money minute −12.7) → forward 6 signal
     days · 16 signals · pooled ≈ −1.0 · **3/6 days**.
   Other money rules re-run (all still FAIL): N26 hit 29 % · N27 14 · −6.7 · N28 q99 62 · edge −1.8 · 5/16 days · N39 19 · −4.2 (fade side
     +4.2, not registered) · N40 23 · −1.7.
b) DT tab (16 zip days, recomputed offline; edge20 = fw20 − same-day random)
   DT v2 follow 45 sig · edge20 +1.2 · edge30 +2.9 · **9/15** days + (**16 Dec 4 sig · −2.4**) — fourth losing day running (11 Dec −20.1,
     14 Dec −15.2, 15 Dec −19.4). **follow & GEX>0 20 · +3.2 · 5/6 days** (16 Dec 2 sig · +1.7 — first GEX>0 day since 8 Dec).
   DT v2 initiation 233 · −1.1 · 5/16 days + (16 Dec 20 · −2.4) → still negative.
   S1 middle/more 399 · +1.3 · edge30 +2.7 · 10/16 (16 Dec 26 · **+0.9**) · S1 fewer 252 · +0.8 · 8/16 (16 Dec 20 · −0.5).
   **S6 (always "fewer" since v0.50.1): 138 · edge20 +1.8 · edge30 +4.9 · t20 1.15 · 12/16 zip days** (16 Dec 12 sig · **+4.7**, 58 % — ends
     three losing days) → with 12/16/18 Nov (zips gone) **14 of 19 days**. Pooled edge20 +1.5 → +1.8.
   S7 more 113 · +1.5 · 10/15 (16 Dec 6 · −11.9). S4 middle 46 · +1.4 · 10/15 (16 Dec 4 · −2.4). S3 ≈ 0 (more +0.4). S5 middle 233 · −1.1 · 5/16.
   N18 confluence S1+S6: 93 · −1.0 · 6/16 → still fails (S1 without S6 +2.1).
c) ORDERFLOW
   Extremes: 6 events on 16 Dec (all "follow": 10:18 high −24.6, 11:10 low −22.5, 11:46 −1.0, 12:04 −10.7, 12:44 −6.6, 13:39 +28.9) → follow
     would have lost **−36.5**; WF verdict SIT OUT both ways → no trade. WF cumulative unchanged: sess off 19 −158.7, on 17 −45.4.
   Unusual flags, app code v0.52.0 (n16.py; thin 4 + 7 Dec baselines out of the cut-offs; new positions = this session's volume vs 09:30
     OI), walk-forward cut-offs, SPX 20 min, edge vs same-day same-direction orders, 16 days (day-avg / pooled / days +):
     new positions dm OFF: crosses ON 669 · +0.47 / +0.74 · 11/16, OFF 658 · +0.57 / +0.86 · 11/16 ·
     **drop mid ON (= the tab default) 526 · +0.98 / +1.34 · 11/16** (crosses on/off identical; @30 min +1.50 / +1.85 · 11/16) — 16 Dec dm ON
     23 flags · **+2.76**, hit 65 % (dm OFF 28 · +2.19). 11/16 = 69 % of days, pooled edge creeping up (+1.28 → +1.34).
     big 799 (dm ON) · +0.27 / +0.41 · 6/16 (16 Dec 42 · −1.31) → no. burst 548 · −0.22 / −0.14 · 8/16 (16 Dec 84 · +1.47) → no. pay 11 days ·
     +3.34 / +4.15 · 7/11 (16 Dec 3 · +3.0) — 75 flags in total, too few to lean on.
     Tab-default view (of.py, 30 min): new 503 · edge +1.47 · 10/16 days (16 Dec 23 · +3.62, 57 % right).
   Cost baseline (cost2.py, call+put pair): **−0.43 pts/contract (median −0.70)** over the full days; 16 Dec +0.36 (median −0.55; rally day).
   ES 5-min net delta $ vs SPX: same-bar +0.14, next bar +0.04 (16 Dec +0.17 / +0.08) → not predictive.
d) TERRAIN
   (i) **No Dan / VolSignals screenshot today.** Sign-source tally from screenshots unchanged: 24 Nov naive · 25 Nov signed/opening · 2 Dec
       opening book Total / single-leg 0DTE · 11 Dec single-leg (Gamma 0DTE) and single-leg/opening with OI weighting (Charm Total).
   (ii) TG — 400-config Gamma grid = every coded setting (sign source naive / signed all / single-leg / opening book × expiry sets 0DTE,
       0+1DTE, 0DTE+book .35 / 1, 0+1DTE+book .35 × 4 weightings × volume weight .05 / .25 / 1 × Aggregate / Per-strike; Percentile 95,
       pockets OFF; hourly checkpoints 10–15 h; 13 zips with a chain, 64–65 checkpoints/config).
       H1' (field at spot vs next-60-min range, within-day) rho min −0.21 · median −0.02 · max +0.20. Best = naive · Volume (today's flow) ·
       any book set · Aggregate at −0.21 vs max-null 5th pct −0.29 → **NO** for best-of-grid.
       **Current default (naive · 0DTE+book.35 · VeO .25 · Aggregate): rho −0.18** (was −0.14) · toward-zero 63 % (n 35) · red 66 %.
       Within-day shuffle for this one pre-specified config (2,000 perms): **p = 0.007** (was 0.011). Per day **7 of 12 negative** —
       **16 Dec −0.54** (red at spot 4/6 checkpoints), 15 Dec −0.20, 14 Dec +0.09, 11 Dec +0.50, 9 Dec −0.49, 8 Dec −0.66, 3 Dec +0.49,
       2 Dec −0.60, 1 Dec −0.66, 30 Nov −0.80, 25 Nov +0.40, 23 Nov +1.00.
       By family (median over configs, all days): naive −0.12 · single-leg −0.03 · signed all +0.02 · opening +0.05; Aggregate −0.04 vs
       Per-strike −0.00. **16 Dec alone (6 checkpoints): naive −0.54 = opening −0.54, signed all −0.26, single-leg +0.09** (best single
       config today: opening · 0+1DTE · OI · Per-strike −0.83). H2' toward-zero: max-null 95th pct 100 % → no information.
       Reading: 10th run with the default leaning the predicted way; 7/12 days now agree and the shuffle p has fallen to 0.007. Still
       12 days and one config — the 15-day mark is three days away; this is the closest thing to an APPROVE candidate in Terrain, but it
       is already the default, so nothing to change. Raw-data sign-source tally: naive still the best family overall (today tied with opening).
   (iii) H3 max/min lines (app defaults; research/mm/prereg.txt), 14 zip days with a chain:
       Gamma: A MAX 3 touches · 67 % vs null 71 % · B MAX 7 · 71 % vs 70 % (16 Dec: A and B MAX 1 touch each, both broke)
       · A/B MIN 12 touches · 67 % vs null 64 % (no new) → too few, no edge.
       Delta Change: **0 resolved touches** again (14 days).
       Charm B MIN 39 touches · **59 % reversal vs null 60 %** · 6/13 days (**16 Dec 3 touches · 100 % vs 50 %**, second good day running) · CI
       −21 % … +15 % → still at null overall. Charm A MIN 2 touches.
e) VOLLAND AS WRITTEN (v0.49.0 MAIN track, unchanged since: VA.states → VA.alerts_guide → VA.grade_guide, "guide (as written)", 0DTE,
   replay exactly as the tab; va_guide.py). **16 Dec = 5th out-of-sample day** (66 steps from 10:30; open 6929.51, opening straddle 52.6 →
   OUT OF BOUNDS line 1.5 × 52.6 = 78.9 from the open, not reached: day range 6886–6994).
   Guide paradigm by step: Sidial 27 · GEX 20 · BofA 13 · Anti-GEX 6.
     **PARADIGM 10:30 = Anti-GEX → SELL at 6916.8, TARGET 6906.6 hit at 10:45 → +7.8** (graded @30 +11.0, right). First PARADIGM trade
       since 8 Dec. Anti-GEX held only 9 % of the later steps; Sidial most of the day.
     No FADE / BREAK (not a BofA day). No OUT OF BOUNDS.
     **DEALER O'CLOCK 13:30 buy at 6938.6** → +18.9 @15 · **+41.3 @30** · +40.7 @60 (rode the 13:30–13:51 rally).
   **Track (seed 12 Nov – 8 Dec + 9, 11, 14, 15, 16 Dec; 18 days; directional rows graded at 30 min):**
     kind            alerts  days  graded   pts30   right   notes
     PARADIGM            18    18       7   +122.4   7/7    only GEX / Anti-GEX days trade (16 Dec the first since 8 Dec)
     FADE                13     3      11   +116.7  10/11   BofA days only (16 Nov, 9 Dec, 11 Dec)
     BREAK               14     4      11    −36.3   3/11   hit10 (10 pts in 5 min) 0 / 14
     DEALER O'CLOCK      18    18      18    +11.8   9/18   coin flip (today's +41.3 flipped the sum positive)
     OUT OF BOUNDS        4     4       3     −5.7   1/3    graded in the app's direction (continuation)
     PARADIGM trade to its own exit: 7 trades · **+90.4 · 5/7** (16 Dec +7.8 = first out-of-sample one).
   Guide paradigm at 10:30 → rest of day: 16 Dec **Anti-GEX (sell) → move +53.1 against it, range 107.9** — the target was hit early, but
     the day's direction from the 10:30 paradigm was wrong; GEX/Anti-GEX direction now 4/7. Range by paradigm: Anti-GEX 73 / 40 / 60 / 108
     (mean 70) · Sidial 40 / 59 / 130 / 84 (78) · GEX 42 / 64 / 50 (52) · BofA 207 / 116 / 49. Too few days to read anything into.
   **core/data/volland_guide_track.json on this branch = main's copy (through 14 Dec) + 15 + 16 Dec rows.** Refreshing main needs APPROVE.
   Secondary — old tuned version (VA.alerts): 16 Dec paradigms BofA 25 · Sidial 23 · mixed 14 · Anti-GEX 4 · RANGE 10:40 · **BIAS short 12:50 at
     6947.3 → +13.7 @30** (−36.9 @60) · RANGE 13:20 · DEALER O'CLOCK +41.3 · ASIDE 14:00. Tuned track through 16 Dec: BIAS 22 · 17 graded ·
     −93.1 (avg −5.5 · 6/17) · BREAK 13 · −58.2 · DEALER O'CLOCK 17 · +22.5 · FADE 7 · 6 graded · +35.6 · 5/6 · OOB 4 · 3 graded · −44.6.
     **H7 (fade BIAS) −13.7** → OOS 9 trades · −28.2 · 5/9 · H8 (fade BREAK) no BREAK → 2/5 · H9 (FADE) none → 1/2.
f) SKEWBOT AS WRITTEN (v0.49.0 MAIN track per the standing instruction; sb_written.py; averages = SB.base_window(profiles before the day,
   15)). **16 Dec = 2nd non-provisional day (15 sessions before it).**
   **16 Dec** (67 steps 10:00–15:30): **range-bound 25** · bearish 18 · bullish 17 · whippy 7.
     **bullish → +11.8 @30 avg, 12/17 right (+200.6)** · bearish → +0.1 @30, 11/18 right (+1.8) · range-bound 25 → |30-min move| 14.5 vs the
     day's 13.5, next-hour range **+0.1 vs the day** (no narrowing) · whippy 7 → |30-min move| 19.0, next-hour range **+6.8 vs the day** (wider —
     the playbook's way).
     **ENTRY: long ×7 → 3/7, −1.4 @30 · short ×2 → 2/2, +28.5.**
     ATM: dumping 45 steps → +5.7 @30 · rising 18 → +5.7 (no difference).
   **Track (seed + 9 + 11 + 14 + 15 + 16 Dec, 14 days; tilt = every 5-min step):**
     rule               n   pts30 avg   right   days
     tilt bullish     314     +1.6      54 %    13
     tilt bearish     183     −3.0      50 %    12      (SPX on average still ROSE after "bearish")
     tilt range-bound 183    |10.6|      —      14
     tilt whippy       88    |14.4|      —      11
     ENTRY long        25     −4.3      33 %     8      (21 graded)
     ENTRY short       43    −10.7      37 %    10      (41 graded)
   Walk-forward vs same-day drift (days with ≥ 7 sessions of averages): bullish +2.1 @30 beyond the day's drift (7/10 days +), bearish +3.4
   (8/9 days +) — up from ≈ +1 last run; note this "beyond drift" view and the raw-points view (bearish −3.0, i.e. SPX rose after it) point
   different ways because "bearish" fires mostly on up days. Range reading: next-hour range after range-bound **−1.0 vs the same day
   (narrower 6/10)**, after whippy **+5.9 (wider 5/8)** — the playbook's way, small. ENTRY long and short both still negative (−4.3 / −10.7 @30).
   ATM dumping +1.9 @30 vs rising −0.05 over all days (long right 52 / 50 %) → no verdict.
   **core/data/skewbot_written_track.json on this branch = main's copy + 15 + 16 Dec.** Refresh on main needs APPROVE.
   **SKEWBOT AS TAUGHT (v0.51.0 tab default; sb_taught.py, same caveat: the zip's 5-min chain grid, the live tab may see finer quote rows).**
     16 Dec (2nd live day): **BELL ×13** (put quote flex 10:05, 10:45, 13:10, 13:25, 13:40, 13:50, 14:00, 14:41, 14:45; call 14:05, 14:54, 15:04,
       15:18) · **no ENTRY** · **RECROSS ×3, all right: short 10:15 at 6922.8 → +13.8 @30 · long 11:10 at 6887.7 (one minute before the day's
       low) → +22.5 @30 / +52.2 @60 · short 14:00 at 6979.9 → +0.6.** No PROTECT. Levels: PDH 7025.1 · PDL 6893.3 · PDC 6893.5 · call wall
       7000 · put wall 6900.
     All replayable days (13 Nov–16 Dec, 13 days in the track): ENTRY 8 on 5 days · **+1.5 @30 · 5/8** (unchanged — none today) ·
       **RECROSS 41 · 38 graded · +4.9 @30 avg · 25/38 (66 %) · sum +186.5** (long 22 · +5.6 · 62 %; short 19 · +4.0 · 71 %) — 6 of the 38
       are live days (15–16 Dec: 4/6, +24.9). BELL 48 · PROTECT 11 (not graded). fuel vs |30-min move| minus the same-day mean: fuel −1.0 ·
       near −0.1 · scalp +0.8 → "fuel = bigger moves" still NOT seen.
     **core/data/skewbot_taught_track.json on this branch + 16 Dec.** Adding it to main needs APPROVE (§38 request still open).
   Secondary — old tuned (v0.46 rules): BULL 220 · +1.4 @30 · 56 % · 5/10 days (16 Dec 15 · +5.1) · BEAR 49 · +3.0 · 59 % (16 Dec 10 · +1.9) ·
     RANGE −3.6 · WHIPPY +8.9 range60. Flex: F1 60 · −5.3 @30 · 32 % · F2 23 · +0.2 · A2 15 · −1.1 · A1 1 · −33.9. 16 Dec F1 8 · −2.3, F2 4 ·
     −0.3, A2 2 · −3.5 → **H10 (fade F2) +0.3 → OOS 3/4 days** · **H11 (F1) −2.3** → OOS mean ≈ −5.3 over 37 alerts.
g) NEW IDEAS (pre-registered 17:04 ET in prereg.txt before n53n55.py was written; 16 Dec seen → kept out of every verdict, listed as "seen")
   **N53 morning flush reclaimed → afternoon (≥ 20-pt flush/rip before 11:30 that is back through the open at 12:00 → trade the reclaim to
     15:55): TOO FEW** — 7 trades, all on the SHORT side (rip then back below the open) · hit 43 % · mean +20.7 (carried by 20 Nov +157; the
     others −37, −31, +36, −26, −7, +53) · control always-long 12:00 → 15:55 −17.4 (18 days). The long side never fired. 16 Dec (seen):
     flush 43.6 but 12:00 = 6928.8, 0.7 below the open → no trade (the afternoon then went +41).
   **N54 multi-leg (spread_leg) 0DTE money → follow 30 min: FAIL** — 36 signals on 9 days · hit 36 % · edge pooled **−1.85** · 3/9 days.
     The big spread blocks (≥ 80th pct) were on the wrong side more often than not; the fade would be +1.85 but that is post-hoc (not
     registered). 16 Dec (seen): 4 signals, all wrong (edge −9 … −27). Single-leg stays the right filter for money rules.
   **N55 largest-volume 0DTE strike at 12:00 as a close magnet: TOO FEW** — only 7 days have both a ~12:00 snapshot and a 15:59 bar (1400 /
     1530 copies and the thin/half days drop out); 2 skipped (K* within 5 of spot), 5 scored · nearer K* 40 % · mean d −38.3 → if anything
     the close moved AWAY from the busiest strike (14 + 15 Dec −97 / −83). OI version 7 · 43 % · +6.3. 16 Dec (seen): K* 6900 at S12 6928.8 →
     close 6974 (d −57.6, away).
   None goes forward as a candidate.
Verdict: nothing in the app changes. Full day, recorder up from 08:13 ET, one reconnect at 09:37 with a 77-second re-seed and no gap;
memory peak 72 % (down from 88 %), mem_thins 1 — v0.52.0's "no RTH re-seeds" looks like it did what it was meant to on its first day.
Forward tallies: F2 7/12 · F3 4/8 · N29 3/6 days (pooled −1.0) · N33 1/4 (−142.4) · N37(b) 3/6 (−14.1) · N38 1/4 (−80.3) · H7 5/9 (−28.2) ·
H8 2/5 · H9 1/2 · H10 3/4 · H11 ≈ −5.3/alert. Failed / too few today: N53 (too few), N54 (fail), N55 (too few).
Leads still alive: Terrain default H1 (p 0.007, 7/12 days — strengthening, already the default), unusual new positions dm ON (11/16, the
tab default), S6 fewer (14/19, the app default), Volland FADE on BofA days (10/11, 3 days) and PARADIGM (7/7 graded, 5/7 to exit),
SkewBot-as-taught RECROSS (66 % over 38, 4/6 live), SkewBot written range reading (small), DT follow & GEX>0 (5/6 days, 20 signals).
DT follow overall has now lost four days running (9/15).
Decisions for the user (each needs APPROVE):
(1) **Refresh main's core/data/volland_guide_track.json, volland_alerts_track.json and skewbot_written_track.json** from this branch (adds
    15 + 16 Dec; data only) **and add core/data/skewbot_taught_track.json** (9 replayable days + 15–16 Dec live). Same request as §38, now
    one day longer.
(2) Nothing has newly crossed 15 days with a result that would change a default: the three ≥ 15-day leads (S6 fewer, unusual dm ON,
    and the Terrain default at 12 days) are already the defaults.

## §40 · 17 Dec — daily research run #18 (scheduled; scoring only, nothing in the app changed)
**Data: FULL close copy; recorder up since ≈ 23:34 ET 16 Dec, one pre-open token-refresh reconnect, no RTH gap.** status.json (close copy):
**v0.52.0**, uptime 997.8 min at 16:11:53 → started ≈ 23:34 ET 16 Dec (chain snapshots from 23:34). One reconnect **08:45:12 (token refresh,
session 550.7 min)** → re-seed 08:45:16–08:46:37 (replay 9,064 prints, 1-min backfill 172/182, sweep 16:08 116 contracts, 0 new) — before the
open, so **no RTH re-seed**. All 390 RTH minutes have prints (min 1,575 / minute at 13:13); chain snapshots 269, max gap 5.4 min.
prints 1,748,681 (live 1,714,479 · replay 34,070), ES 50,179 RTH, errors 40, auto_recovered 0, flush_error none.
**Memory: rss 1,400 / peak 1,590 MB, container 2,140 / peak 2,323 of 3,072 MB (76 %)** (16 Dec 72 %, 15 Dec 88 %). **mem_thins 141** (16 Dec 1).
mem_log 09:35–16:10: container climbs steadily 1,573 → 2,308 (15:00 max) with the print count (131 k → 1.74 M). ship_log 17 Dec:
12:00 25.8 MB (1,852 → 1,860) · 14:00 35.8 (2,072 → 2,011) · **15:30 44.8 (2,094 → 2,689 = 88 % of cap right after the copy)** · 15:50 47.5
(2,098 → 2,135) · close 16:05 49.9 (2,125 → 2,130) · close#2 16:11 50.0 (2,170 → 2,149) — all OK; the release keeps only the close zip
(16:11, 50.0 MB, the fullest). The 15:30 post-copy reading (2,689) is above the status "container_peak_mb" 2,323 — the peak counter does not
seem to catch the ship spike; worth knowing if the 78 % guard is meant to see it. Nothing lost today.
state/lean/2026-12-17.json written · state/unusual/2026-12-17_SPX / _ES written (not thin) · **state/skewbot/2026-12-17.json written.**
Market (spx1m / Yahoo ^GSPC): prev close 6974.08 · **open 7055.47 (gap +81.4) = the day's low** · straight up · high 7198.5 · **close
7196.60 (+222.5, +3.19 %)**. Range 143. A one-way trend day — every fade rule was on the wrong side of it; read today's numbers with that in mind.
**No SPX BB item was read or scored (user, 8 Dec).** H4/H5/H6/AM-calls and the call log stay dropped (user APPROVE 9 Dec).
Screenshots: branch research-screens has **no Dan / VolSignals screenshot for 17 Dec** and none unscored (folders 2026-12-11, 2026-12-14 only).
Shipped on main since §39: SPX BB v0.53.x only (not looked at). App code scored = origin/main, TRISHULA v0.52.0. Scripts / prereg / outputs:
research/daily/2026-12-17/ (prereg.txt written 17:14 ET before n56n58.py was coded; tg.py ran as two parallel halves — same rows).
Days: lean 25 (5 Nov – 17 Dec, no 10 Dec), zips 17 (20 Nov – 17 Dec; 4 + 7 Dec thin, 11 Dec half).

a) LEAN (single-leg 0DTE, **25 days**, null = 200 time-shifted-flow runs)
   rule  total   days up  trades  all-prints  null p50/p95  pctile   17 Dec
   A    +374.5   11/25      45     −330.9     −54 / +556     90 %   **+123.6** (1 trade)
   B    −455.9   10/25     271      −97.8    −168 / +396     24 %    +66.3 (8)
   D    −316.1    8/25     190     −641.4    −439 / +119     60 %    −23.9 (8)
   E    −463.3   11/25     216     −385.6    −111 / +440     12 %    +16.5 (8)
   Rule A forward check (set 8 Dec) FAILED on 14 Dec; information only: today UP. A stays at the 90th pctile — not on the APPROVE list.
   E neighbourhood (25-day totals), X × cooldown 5/7/10/12/15:
     X .10: +90 −29 −97 −479 −56 · .125: −241 −243 −378 −470 −343 · .15: −470 −625 −463 −276 −341 · .175: −731 −777 −434 −360 −471 · .20: −604 −416 −324 −221 −335
   → still one positive cell (X .10 / cool 5, +90) with losing neighbours = a spike. E (−463) in the valley. Nothing to test.
   Rolling-window lean (win 10–30): ≤ 41 trades, best +54 on 2 trades → nothing.
   M1 money-state flips: 345 · edge vs drift +0.39 / +0.21 / +0.11 at 10/20/30 · 14/25 days + at 20 (17 Dec 9 flips, +2.6 @20) → **NO EDGE**.
   **F2 (M2) forward day 13: RIGHT** (money +1 with a +81.4 gap; 09:35 → 10:35 +49.4). Forward **8/13**; 25-day 19/25 (76 %; agree-with-gap
     73 % n 15, against 80 % n 10).
   **F3 (N24) forward day 9: RIGHT** (money +1 → 15:50 **+98.5**). Forward **5/9**; 25-day hit 68 %, mean +32.7 (10:35 → 15:50 part +12.6, 60 %).
   N4 morning lean → afternoon: 18/25 (72 %) — 17 Dec right. N6 first-hour break + lean: +38.1 over 25 (56 %; 17 Dec 11:09 long +16.1).
   **N37(b) forward day 7: WRONG** — prev close → 10:00 = +136.9 → SHORT 15:30 → close = **−7.1**. Forward **3/7, −21.2**. Verdict after ≥ 10 forward days.
   **N38 forward day 6: WRONG** — 15:30 at x = 0.97 → SHORT → **−7.1**. Forward **1/5, −87.4**.
   **N33 forward day 7: RIGHT** — 11:00 price +75.2 vs open and money +2,073 agree → long 11:00 → 13:00 = **+46.0**. Forward **2/5, −96.4**.
   **N29 forward day 8: +2.8 edge** (4 q99 minutes 11:12 / 12:05 / 13:00 buy, 14:00 sell; the fade won on the 12:05 one, +17.9) → forward
     7 signal days · 20 signals · pooled ≈ −0.2 · **4/7 days**.
   Other money rules re-run (all still FAIL): N25 fade 35 · edge +2.1 · 8/19 days · N28 q99 66 · −1.8 · 5/17 days · N39 20 · −3.7 · N40 24 · −1.4.
b) DT tab (17 zip days, recomputed offline; edge20 = fw20 − same-day random)
   DT v2 follow 46 sig · edge20 +1.1 · edge30 +2.8 · **9/16** days + (**17 Dec 1 sig · −2.5**) — fifth losing day running. **follow & GEX>0
     21 · +2.9 · 5/7 days** (17 Dec: the one follow signal, GEX>0 all day, −2.5).
   DT v2 initiation 249 · −1.2 · 5/17 days + (17 Dec 16 · −2.6) → still negative.
   S1 middle/more 428 · +1.2 · edge30 +2.6 · 10/17 (17 Dec 29 · −0.1) · S1 fewer 276 · +0.9 · 9/17 (17 Dec 24 · +1.8).
   **S6 (always "fewer" since v0.50.1): 141 · edge20 +1.7 · edge30 +4.8 · t20 1.15 · 13/17 zip days** (17 Dec 3 sig · +0.0) → with 12/16/18 Nov
     (zips gone) **15 of 20 days**. **S6 has now passed 15 zip days: "fewer" is worth keeping as the default — it already is (v0.50.1), so there
     is nothing to APPROVE.**
   S7 more 129 · +1.6 · 11/16 (17 Dec 16 · +1.9). S4 middle 47 · +1.3 · 10/16 (17 Dec 1 · −2.5). S3 ≈ 0 (more +0.2). S5 middle 249 · −1.2 · 5/17.
   N18 confluence S1+S6: 96 · −1.0 · 6/17 → still fails (S1 without S6 +1.9).
c) ORDERFLOW
   Extremes: 12 events on 17 Dec, all new highs ("follow"; +4.6, +12.4, +16.7, +3.7, −7.0, +6.8, +6.0, −4.5, −13.9, +2.6, −17.2) → follow
     +10.2 on the trend day; WF verdict SIT OUT both ways → no trade. WF cumulative unchanged: sess off 19 −158.7, on 17 −45.4.
   Unusual flags, app code v0.52.0 (n16.py; thin 4 + 7 Dec baselines out of the cut-offs; new positions = this session's volume vs 09:30
     OI), walk-forward cut-offs, SPX 20 min, edge vs same-day same-direction orders, 17 days (day-avg / pooled / days +):
     new positions dm OFF: crosses ON 702 · +0.56 / +0.83 · 12/17, OFF 713 · +0.46 / +0.72 · 12/17 ·
     **drop mid ON (= the tab default) 567 · +0.93 / +1.26 · 12/17** (crosses on/off identical; @30 min +1.46 / +1.76 · 12/17) — 17 Dec dm ON
     41 flags · **+0.22**, hit 39 % (most flags were put buying into a rally, so raw −0.9 but the same-direction baseline was worse).
     **unusual new dm ON has now passed 15 days at 12/17 (71 %), pooled +1.26 @20 / +1.76 @30 — it is already the tab default, nothing to APPROVE.**
     big 906 (dm ON) · +0.24 / +0.33 · 6/17 → no. burst 638 · −0.18 / −0.07 · 9/17 → no. pay 75 flags on 11 days · +3.34 / +4.15 · 7/11 → too few.
     Tab-default view (of.py, 30 min): new 530 · edge +1.31 · 10/17 days (17 Dec 27 · −1.82, 33 % right).
   Cost baseline (cost2.py, call+put pair): **−0.37 pts/contract (median −0.65)** over the full days; 17 Dec +0.50 (median −0.15; trend day).
   ES 5-min net delta $ vs SPX: same-bar +0.13, next bar +0.03 (17 Dec −0.04 / −0.23) → not predictive.
d) TERRAIN
   (i) **No Dan / VolSignals screenshot today.** Sign-source tally from screenshots unchanged: 24 Nov naive · 25 Nov signed/opening · 2 Dec
       opening book Total / single-leg 0DTE · 11 Dec single-leg (Gamma 0DTE) and single-leg/opening with OI weighting (Charm Total).
   (ii) TG — 400-config Gamma grid = every coded setting (sign source naive / signed all / single-leg / opening book × expiry sets 0DTE,
       0+1DTE, 0DTE+book .35 / 1, 0+1DTE+book .35 × 4 weightings × volume weight .05 / .25 / 1 × Aggregate / Per-strike; Percentile 95,
       pockets OFF; hourly checkpoints 10–15 h; 14 zips with a chain, 70–71 checkpoints/config).
       H1' (field at spot vs next-60-min range, within-day) rho min −0.21 · median −0.01 · max +0.18. Best = naive · 0+1DTE · any weighting ·
       Aggregate at −0.21 vs max-null 5th pct −0.28 → **NO** for best-of-grid.
       **Current default (naive · 0DTE+book.35 · VeO .25 · Aggregate): rho −0.18** (unchanged) · toward-zero 60 % (n 40) · red 63 %.
       Within-day shuffle for this one pre-specified config (2,000 perms): **p = 0.002** (was 0.007). Per day **8 of 13 negative** —
       **17 Dec −0.49** (red at spot 2/6), 16 Dec −0.54, 15 Dec −0.20, 14 Dec +0.09, 11 Dec +0.50, 9 Dec −0.49, 8 Dec −0.66, 3 Dec +0.49,
       2 Dec −0.60, 1 Dec −0.66, 30 Nov −0.80, 25 Nov +0.40, 23 Nov +1.00.
       By family (median over configs, all days): naive −0.11 · single-leg −0.01 · opening +0.03 · signed all +0.05; Aggregate −0.05 vs
       Per-strike −0.01. **17 Dec alone (6 checkpoints): naive −0.46, opening −0.26, signed all +0.09, single-leg +0.31** (best single config
       today: single-leg · 0+1DTE+book.35 · OI+Volume .05 · Aggregate −0.83; Aggregate −0.49 vs Per-strike +0.09). H2' toward-zero: max-null
       95th pct 100 % → no information.
       Reading: 11th run with the default leaning the predicted way; 8/13 days now agree and the shuffle p is 0.002. 13 days, one config;
       it is already the default → nothing to change. Raw-data sign-source tally: naive best family again today (24 Nov naive, 25 Nov
       signed/opening, 2 Dec opening/single-leg, 16 Dec naive = opening, 17 Dec naive).
   (iii) H3 max/min lines (app defaults; research/mm/prereg.txt), 15 zip days with a chain:
       Gamma: A MAX 4 touches · 75 % vs null 65 % · B MAX 9 · 67 % vs 66 % (17 Dec: A MAX 1 touch held, B MAX 2 touches 1 held)
       · A/B MIN 12 touches · 67 % vs null 64 % (no new) → too few, no edge.
       Delta Change: **0 resolved touches** again (15 days).
       Charm B MIN 40 touches · **60 % reversal vs null 61 %** · 6/14 days (17 Dec 1 touch · held, null also 100 %) · CI −19 % … +14 % → at
       null. Charm A MIN 2 touches.
e) VOLLAND AS WRITTEN (v0.49.0 MAIN track: VA.states → VA.alerts_guide → VA.grade_guide, "guide (as written)", 0DTE, replay exactly as the
   tab; va_guide.py). **17 Dec = 6th out-of-sample day** (66 steps from 10:30; open 7055.47, opening straddle 46.6 → OUT OF BOUNDS line
   1.5 × 46.6 = 69.9 from the open, crossed by 10:30).
   Guide paradigm by step: **GEX 50** · BofA 9 · Sidial 7.
     **PARADIGM 10:30 = GEX → BUY at 7126.3, STOP 7120.9 hit at 10:40 → −2.9** (graded @30 +4.4 = "right"; the day then ran +71.7 from
       10:30 to the close — the exit, not the call, lost). 
     No FADE / BREAK (not a BofA day). **OUT OF BOUNDS 10:30 (up)** → +4.4 @30 · +30.7 @60 in the app's (continuation) direction.
     **DEALER O'CLOCK 13:30 buy at 7184.4** → −6.7 @15 · **−11.9 @30** · −13.2 @60.
   **Track (seed 12 Nov – 8 Dec + 9, 11, 14, 15, 16, 17 Dec; 19 days; directional rows graded at 30 min):**
     kind            alerts  days  graded   pts30   right   notes
     PARADIGM            19    19       8   +126.7   8/8    only GEX / Anti-GEX days trade
     FADE                13     3      11   +116.7  10/11   BofA days only (16 Nov, 9 Dec, 11 Dec)
     BREAK               14     4      11    −36.3   3/11   hit10 (10 pts in 5 min) 0 / 14
     DEALER O'CLOCK      19    19      19     −0.1   9/19   coin flip
     OUT OF BOUNDS        5     5       4     −1.3   2/4    graded in the app's direction (continuation)
     PARADIGM trade to its own exit: 8 trades · **+87.5 · 5/8** (out of sample: 16 Dec +7.8, 17 Dec −2.9). The 30-min grade says 8/8 while
     the stop exit says 5/8 — today is the second PARADIGM trade stopped out early on a day that then went the called way (also 23 Nov; 24 Nov was stopped on a flat day).
     That is an observation, not a rule change: the guide's STOP is as written.
   Guide paradigm at 10:30 → rest of day: 17 Dec **GEX (buy) → +71.7 with it, range 77.9 after 10:30** → GEX/Anti-GEX direction 5/8. Range
     by paradigm: Anti-GEX 73 / 40 / 60 / 108 (mean 70) · Sidial 40 / 59 / 130 / 84 (78) · GEX 42 / 64 / 50 / 78 (58) · BofA 207 / 116 / 49.
   **core/data/volland_guide_track.json on this branch = main's copy (through 14 Dec) + 15 + 16 + 17 Dec rows.** Refreshing main needs APPROVE.
   Secondary — old tuned version (VA.alerts): 17 Dec paradigms mixed 53 · Anti-GEX 11 · BofA 2 · OUT OF BOUNDS 10:30 +4.4 · RANGE 12:45 ·
     DEALER O'CLOCK −11.9 · **BIAS short 15:15 at 7192.0 → +11.2 @30 (target)**. Tuned track through 17 Dec: BIAS 23 · 18 graded · −81.9
     (7/18) · BREAK 13 · −58.2 · DEALER O'CLOCK 18 · +10.6 · FADE 7 · 6 graded · +35.6 · 5/6 · OOB 5 · 4 graded · −40.2.
     **H7 (fade BIAS) −11.2** → OOS 10 trades · −39.4 · 5/10 · H8 (fade BREAK) no BREAK → 2/5 · H9 (FADE) none → 1/2.
f) SKEWBOT AS WRITTEN (v0.49.0 MAIN track; sb_written.py; averages = SB.base_window(profiles before the day, 15)). **17 Dec = 3rd
   non-provisional day.**
   **17 Dec** (67 steps 10:00–15:30): **bearish 26** · range-bound 24 · bullish 10 · whippy 7.
     bullish → +3.9 @30 avg, 6/10 right (+39.5) · **bearish → SPX +0.3 @30 avg (14/26 "right", sum −7.3)** · range-bound 24 → next-hour range
     **30.6 vs the day's 24.1 (wider — against the playbook)** · whippy 7 → next-hour range 22.3 (narrower — against the playbook).
     **ENTRY: long ×11 (put-flex peaks 10:25–13:10) → 8/11 right, +8.6 @30 avg (+94.1)** — the playbook's long entry on a trend-up day.
     ATM: dumping 27 steps → +8.3 @30 · rising 15 → +2.7.
   **Track (seed + 9 + 11 + 14 + 15 + 16 + 17 Dec, 15 days; tilt = every 5-min step):**
     rule               n   pts30 avg   right   days
     tilt bullish     324     +1.6      55 %    14
     tilt bearish     209     −2.7      50 %    13      (SPX on average still ROSE after "bearish")
     tilt range-bound 207    |10.9|      —      15
     tilt whippy       95    |13.8|      —      12
     ENTRY long        36     +0.1      47 %     9      (32 graded; today lifted it from −4.3)
     ENTRY short       43    −10.7      37 %    10      (41 graded)
   Walk-forward vs same-day drift (all replayed days): bullish +1.7 @30 beyond the day's drift (7/12 days +), bearish +1.9 (8/12 days +);
   range reading: next-hour range after range-bound −1.5 vs the same day, after whippy +2.3 — the playbook's way, small, and today went
   against it. ATM dumping +2.4 @30 vs rising +0.2 over all days (long right 54 / 50 %) → small, in the playbook's direction, no verdict.
   **core/data/skewbot_written_track.json on this branch = main's copy + 15 + 16 + 17 Dec.** Refresh on main needs APPROVE.
   **SKEWBOT AS TAUGHT (v0.51.0 tab default; sb_taught.py, same caveat: the zip's 5-min chain grid).**
     17 Dec (3rd live day): **BELL ×13** (put quote flex 10:30–13:15 mostly) · **no ENTRY** · **RECROSS ×1, wrong: short 11:20 at 7148.6 →
       −19.0 @30** (calls "too expensive" in a +3 % rally). No PROTECT. Levels: PDH 6993.8 · PDL 6885.9 · PDC 6973.3 · call wall 7100 ·
       put wall 7000 — price opened above all of them.
     All replayable days (14 days in the track): ENTRY 8 on 5 days · **+1.5 @30 · 5/8** (none today) · **RECROSS 42 · 39 graded · +4.3 @30 ·
       25/39 (64 %) · sum +167.5** (long 22 · +5.6 · 62 %; short 20 · +2.7 · 67 %) — live days (15–17 Dec): 4/7, +5.9. BELL 61 · PROTECT 11
       (not graded). fuel vs |30-min move| minus same-day mean: fuel −1.0 · near −0.0 · scalp +0.8 → "fuel = bigger moves" still NOT seen.
     **core/data/skewbot_taught_track.json on this branch + 17 Dec.** Adding it to main needs APPROVE (§38 request still open).
   Secondary — old tuned (v0.46 rules): BULL 225 · +1.5 @30 · 56 % · 6/11 days (17 Dec 5 · +6.8) · BEAR 67 · −0.1 · 49 % (17 Dec 18 · −8.5) ·
     RANGE −0.6 · WHIPPY +8.3 range60. Flex: F1 66 · −4.6 @30 · 35 % · F2 30 · +1.5 · A2 15 · −1.1 · A1 1 · −33.9. 17 Dec F1 6 · +2.9,
     F2 7 · +5.8 → **H10 (fade F2) −5.8 → OOS 3/5 days** · **H11 (F1) +2.9** → OOS mean ≈ −4.2 over 43 alerts.
g) NEW IDEAS (pre-registered 17:14 ET in prereg.txt before n56n58.py was written; 17 Dec seen → kept out of every verdict, listed as "seen")
   **N56 opening drive (09:30–09:59 never more than 3 pts against the open and ≥ 10 pts with it at 10:00 → hold to 15:55): TOO FEW** —
     4 days (9 Nov +54.4, 12 Nov −14.7, 16 Nov +73.3, 16 Dec −83.6) · hit 50 % · mean +7.4 vs the "first-30-min direction" control −17.3
     (n 15). The control being that negative is itself worth a note: following the first 30 minutes into the close lost on average. 17 Dec
     (seen) would have been +69.7.
   **N57 unusual "new positions" tally by 11:00 (|bull − bear| ≥ 3) → 11:00 → 15:50: FAIL** — 8 days · hit 38 % · mean −2.6. 7 of the 8
     signals were bearish (put-side new positions dominate mornings). Pre-registration flaw: the "always long signed by side" control is the
     same number as the trade, so it carries no information; the verdict rests on hit / mean, which fail. 17 Dec (seen): net −5 → short →
     −45.5. The 20-min flag edge (tab default) is unaffected — this only says the morning tally is not a day-direction call.
   **N58 late trend + money (14:00 in the top / bottom 15 % of the range with same-sign cumulative 0DTE money → hold to 15:55): TOO FEW** —
     5 days · hit 40 % · mean −1.0 vs the price-only version +14.7 (n 8, 50 %) — the money filter removed the winners. 17 Dec (seen) +15.6.
   None goes forward as a candidate.
Verdict: nothing in the app changes. Full day, recorder up overnight, one pre-open token refresh (no RTH re-seed, second day running);
container peak 76 % (status) but 88 % right after the 15:30 copy (ship_log), mem_thins 141 — memory is the one thing to keep an eye on.
A +3.2 % gap-and-go trend day: F2, F3, N33, the guide's GEX paradigm direction and SkewBot's written ENTRY long all called it; the fade rules
(N37(b), N38, H10, Volland tuned BIAS via H7, SkewBot-taught RECROSS) lost.
Forward tallies: F2 8/13 · F3 5/9 · N29 4/7 days (pooled −0.2) · N33 2/5 (−96.4) · N37(b) 3/7 (−21.2) · N38 1/5 (−87.4) · H7 5/10 (−39.4) ·
H8 2/5 · H9 1/2 · H10 3/5 · H11 ≈ −4.2/alert. Failed / too few today: N56 (too few), N57 (fail), N58 (too few).
Leads still alive: Terrain default H1 (p 0.002, 8/13 days — already the default), unusual new positions dm ON (12/17, the tab default),
S6 fewer (15/20, the app default), Volland FADE on BofA days (10/11, 3 days) and PARADIGM (8/8 graded @30, 5/8 to its own exit),
SkewBot-as-taught RECROSS (64 % over 39; live days 4/7), DT follow & GEX>0 (5/7 days, 21 signals). DT follow overall has lost five days
running (9/16).
Decisions for the user (each needs APPROVE):
(1) **Refresh main's core/data/volland_guide_track.json, volland_alerts_track.json and skewbot_written_track.json** from this branch (adds
    15 + 16 + 17 Dec; data only) **and add core/data/skewbot_taught_track.json**. Same request as §38 / §39, one day longer.
(2) The three leads past 15 days (S6 fewer 15/20, unusual new dm ON 12/17, Terrain default 13 days) are all already the defaults — no
    default change is proposed.

## §41 · 18 Dec — daily research run #19 (scheduled; scoring only, nothing in the app changed)
**Data: NOTHING WAS RECORDED FOR 18 DEC (second time, after 10 Dec).** Checked 16:50–17:10 ET: **no release data-2026-12-18 at all**
(gh api → 404; the release is normally created by the 12:00 copy — on 14–17 Dec at ≈ 12:00 ET), **no ship_log entry for 18 Dec** (last
entries 17 Dec close / close#2 OK, 16:11 ET; not even a FAILED attempt), **no state/lean/2026-12-18.json, no state/unusual/2026-12-18_*.json,
and state/skewbot/2026-12-18.json was NOT written.** No TRISHULA commit of any kind on trishula-state since 17 Dec 16:12 ET.
status.json lives only in the zips, so rss / container / prints / mem_log / started for today cannot be seen.
Likely cause (inference from commit times only — bb_history.json was NOT read, per 8 Dec): the separate SPX BB app's once-a-minute commits
have **one gap, 08:17 → 09:40 ET today** (otherwise unbroken 17 Dec 16:00 → 18 Dec 16:48). That looks like a platform restart around
08:17 ET; the BB app came back at 09:40, **the TRISHULA recorder did not** — it only starts when someone loads the TRISHULA page
(§36: get_recorder() inside st.cache_resource). main has no commit since 17 Dec 15:27 ET (SPX BB v0.53.3), so no deploy caused it, and
the 17 Dec close status (uptime since 23:34 16 Dec) shows that deploy did not restart TRISHULA. **This is the same failure as 10 Dec;
the §36 keep-alive request (open TRISHULA before 09:30 ET, or APPROVE a small scheduled page load ≈ 09:00 ET) is still open.**
Market (Yahoo ^GSPC 1-min, the only source today; research/daily/2026-12-18/spx1m_yahoo_20261218.csv): prev close 7196.60 · open 7199.26
(gap +2.7) · **low 7181.06 at 09:34** · ramp to **high 7317.13 at 12:27** · flat 7290–7310 all afternoon · close (15:59 bar) 7302.84,
official ≈ 7301.33 (**+104.7, +1.5 %**), range 136.1. Third-Friday (December quad-witching) session — the recorder missed it, and the
morning trend leg with it. Second strong up day in a row (17 Dec +3.2 %).
**No SPX BB item was read or scored (user, 8 Dec).** H4/H5/H6/AM-calls and the call log stay dropped (user APPROVE 9 Dec).
Screenshots: research-screens still holds only 2026-12-11 and 2026-12-14 (both scored) → **no screenshots**.
App code = origin/main, TRISHULA v0.52.0 (unchanged). Scripts / prereg / outputs: research/daily/2026-12-18/ (prereg.txt written 16:51 ET
and committed before n59n61.py was written; fwd_price.py reads the Yahoo CSV). Days unchanged: lean 25 (5 Nov – 17 Dec), zips 17.

What could NOT be scored today (no tape, no money, no chain): Lean A/B/D/E + null + neighbourhood, M1, F2, F3, N29, N33, DT v2 / S1–S7,
extremes, unusual flags, cost baseline, ES flow, Terrain (H1/H2/H3, screenshot sweep), Volland as written (and tuned, H7–H9),
SkewBot as written / as taught (and tuned, H10/H11). **Every cumulative figure stays exactly as in §40.** Consequences:
- Rule A: forward check already FAILED on 14 Dec; A stays at the 90th pctile (25 days) — not on the APPROVE list.
- S6 "fewer" (15/20) and unusual new dm ON (12/17) — unchanged; both already defaults.
- Terrain default H1: unchanged (rho −0.18, shuffle p 0.002, 8/13 days).
- **Volland guide track / SkewBot written + taught tracks: no 18 Dec rows (none exist)**; the branch copies still end 17 Dec.
- **SkewBot averages:** no 18 Dec profile → SB.base_window's 15-session window is unchanged for the next recorded day (still non-provisional).
- Unusual cut-offs: no 18 Dec baseline → the next day uses the same non-thin days as 17 Dec plus 17 Dec itself.

a) LEAN — price-only forward items (Yahoo 1-min bars):
   **N37(b) forward day 8: WRONG** — prev close → 10:00 = +21.1 → SHORT 15:30 (7297.35) → close (7302.84) = **−5.5**.
     Forward **3/8, −26.7**. Verdict after ≥ 10 forward days (two more recorded or Yahoo-scoreable days).
   **N38 forward day 7: WRONG** — 15:30 at x = 0.855 of the 09:30–15:29 range (≥ 0.85) → SHORT → **−5.5** (control always-long +5.5).
     Forward **1/6, −92.9**. Six of seven forward signals went with the trend into the close; N38 is close to a fail already.
   F2 / F3 / N29 / N33 / Rule A / M1: need money → not scored (F2 8/13, F3 5/9, N29 4/7, N33 2/5 unchanged).
b)–f) Not scored (no zip) — see above.
g) NEW IDEAS (prereg.txt, 16:51 ET; lean files only; 18 Dec seen → never in a verdict, listed as "seen"). Note on the data: the 6 Nov
   lean file has no 6 Nov bars of its own (the v0.24.1 mislabel), so it drops out, as LN.rth_minutes does; 17 Nov is partial (259 RTH min).
   **N59 close-location carry (prev day closed ≥ 0.85 / ≤ 0.15 of its range → follow 09:31 → 10:30): TOO FEW** — 3 trades (prev day
     needed full: < 380 RTH-min days skipped as a range source, a check added in coding, not in the prereg — without it, the same 3):
     23 Nov short −59.8 · 15 Dec short +55.9 · 16 Dec short +5.1 → hit 67 %, mean +0.4 vs control always-long −4.7 (n 25). 18 Dec (seen):
     17 Dec closed at x 0.99 → LONG → +51.7.
   **N60 0DTE / 1DTE money disagreement at 11:00 → follow 1DTE to 15:50: TOO FEW** — 2 days (9 Dec −38.8, 11 Dec −24.9), both wrong.
     The two expiries almost always agree in sign by 11:00 (2 disagreements in 20 days) — the condition is rare, not informative.
   **N61 15-min opening-range breakout → 60 min: FAIL** — 24 days · **hit 50 %** (needs ≥ 55 %) · mean +1.2 (control always-long
     −16.5) · sum +29.9, of which 5 Nov alone is +134.4 (without it −104.5). 18 Dec (seen): first break 09:45 up → +47.9.
   None goes forward as a candidate.
Verdict: nothing in the app changes, and **18 Dec adds no data to any track** — the recorder was not running (no release, no ship_log,
no lean / unusual / skewbot file). Forward tallies: N37(b) 3/8 (−26.7) · N38 1/6 (−92.9); all money/chain-based tallies paused at §40.
New today: N59 too few, N60 too few, N61 fail.
Decisions for the user (each needs APPROVE; unchanged from §40):
(1) Refresh main's core/data/volland_guide_track.json, volland_alerts_track.json and skewbot_written_track.json from the research branch
    (adds 15 + 16 + 17 Dec) and add core/data/skewbot_taught_track.json — data only.
(2) **Recorder keep-alive** (open TRISHULA before 09:30 ET, or a small scheduled page load ≈ 09:00 ET) — two full sessions (10 + 18 Dec)
    are now lost because nobody loaded the page after a restart.

## §42 · 19 Dec — cumulative 0DTE flow, bands and the big-trade flip (user session; Flow view v0.53.0 shipped)
Data: 9 clean sessions (1, 2, 3, 8, 9, 14, 15, 16, 17 Dec), single-leg valid 0DTE SPX prints, bid/ask only. Bullish = calls bought /
puts sold, bearish = calls sold / puts bought. Cumulative line = net premium of prints ≥ $15K since 09:30.
- Day type: the line holding one side after 10:30 = trend day (15 Dec down, 17 Dec up). Range days cross 0 11–23 times after 10:30.
  9 Dec held negative but closed flat; 14 Dec trended down while the line crossed once.
- Fading band extremes (past-days 10–90 %, own 60-min ± 2σ, 30-min bursts): loses — extremes mean continuation (outer band:
  stay with it, ~69 % at 60 min).
- Re-entry through the band (user idea; past-days band and z-score versions, 810 settings tuned on 15/16/17 Dec): only 3 settings fit
  all three days and all lost on the other six (−21 to −79 pts). Re-entry alone mostly marks flow slowing, not price turning.
- Absorption (tier burst z ≥ 2 while SPX moves < ½ its usual 15 min): 10 trades, 70 % at 60 min, +5.3 — two −20 losers; small.
- **Big-trade flip (user idea, the 16 Dec low)**: on ≥ $50K prints, a bearish 5-min burst making the lows, then bullish overtakes
  (z ≥ 1, within 15 min, SPX ≥ 10 pts down in the hour and within 15 of its low; mirror at highs). 10 flips: 6/10 right at 60 min,
  ~0 avg because of 3 longs on 14 Dec (−122). At $15K the pattern is invisible (both sides ~$3M per 5 min).
  16 Dec ≥ $50K, 5 min: 11:04 bull $0.44M / bear $1.16M (6,850–6,865P bought) → 11:10 bull $0.92M / bear $0.69M (6,900P / 6,910P
  sold) = the low 6,888, to the minute.
- **Flip + band**: count the flip only when the line's 30-min z ≤ −1.4 (long) / ≥ +1.4 (short). Kept: 15 Dec 13:42 L (+23.4),
  16 Dec 11:10 L (+52.2), 13:56 S (−2.8), 15:03 S (+19.4); dropped all 14 Dec losers. Line back inside the band 3–9 min after the flip
  (16 Dec 11:19); from the re-entry, 3 of 4 positive at 60 min. Causal check: every flip fires with data cut at its minute, same z.
  Caveat: the −1.4 cut sits between the 14 Dec 11:40 loser (−1.38) and the 3 Dec loser (+1.39) — tuned on these 9 days. LOCKED as
  shipped in v0.53.0 (core/flowview.FLIP); score forward from 21 Dec without re-tuning; ~20 flips needed before trusting the cut.

## §43 · 21 Dec — daily research run #20 (scheduled; scoring only, nothing in the app changed)
**Data: FULL close copy; recorder up from ≈ 08:35 ET (seed 08:37–08:38), no reconnect, no RTH gap.** status.json (close copy, 16:09):
**v0.54.0**, uptime 454.2 min, token_refreshes 0, reconnects none, auto_recovered 0, errors 40, flush_error none. Seed replay 55,081 prints,
1-min backfill 159/182, sweep 16:08 116 contracts (0 new). All 390 RTH minutes have prints (min 891 / minute); chain snapshots 161 from 08:37,
max gap 5.2 min. prints 1,679,935 · ES 40,512 · SPY 0 (not recorded since v0.44.1).
**Memory: rss 1,213 / peak 1,497 MB, container 2,033 / peak 2,306 of 3,072 MB (75 %)**, mem_thins 46 (17 Dec 141). ship_log 21 Dec: 12:00 24.1 MB
(1,661 → 1,685) · 14:00 36.9 (1,933 → 1,959) · 15:30 40.4 (1,964 → 2,087) · 15:50 42.2 (2,020 → 2,023) · close 16:05 43.9 (2,021 → 2,030) ·
close#2 16:11 43.9 (2,033 → 2,014) — all OK, the release keeps only the close zip (the fullest). Highest reading 2,117 MB (69 %) in mem_log.
state/lean/2026-12-21.json (390 RTH min) · unusual/2026-12-21_SPX + _ES (not thin) · **skewbot/2026-12-21.json written** · **flowdays/2026-12-21.json
written** (13,568 prints ≥ $10K, thin false, 390 SPX minutes).
**Not written: state/bb_strad_days.json has no 18 or 21 Dec** — core/bbdecay.archive_finished only runs while the SPX BB tab is open after
16:02 (holds 17 Dec only). For 2i the 21 Dec straddle curve was rebuilt from the zip's chain snapshots (see i).
Market (zip spx1m / Yahoo ^GSPC): prev close (18 Dec, Yahoo) 7301.33 · **open 7345.25 (gap +43.9)** · high 7366.67 (09:32) · low 7316.62 ·
**close 7349.16 (+47.8, +0.66 %)**. Range 50 — a narrow, two-way day after the gap; afternoon 12:00–16:00 range ≈ 36.
**SPX BB: only the 2i reads (user OK 21 Dec); nothing else read or scored (user, 8 Dec).** H4/H5/H6/AM-calls and the call log stay dropped.
Screenshots: **branch research-screens has 3 shots for 21 Dec (08:54, 09:36, 13:30 ET) — scored below (d-i).** 11 + 14 Dec were scored earlier.
App code scored = origin/main v0.54.0. Scripts / outputs: research/daily/2026-12-21/ (out/), research/terrain/sweep1221.py + score1221.py.
Days: lean 26 (5 Nov – 21 Dec, no 10 / 18 Dec), zips 18 (20 Nov – 21 Dec; 4 + 7 Dec thin, 11 Dec half).
Run note: with 2 CPUs the full 400-config Terrain grid over all days would not finish in the run, so TG was split: the pre-specified
default config on all 14 chain days (shuffle p) + the full 400-config grid on 21 Dec only (today's family tally). Max-null over the full
grid was not re-run (it last said NO on 17 Dec).

a) LEAN (single-leg 0DTE, **26 days**, null = 200 time-shifted-flow runs)
   rule  total   days up  trades  all-prints  null p50/p95  pctile   21 Dec
   A    +404.1   12/26      47     −292.7     −24 / +518     88 %   **+29.6** (2 trades)
   B    −454.3   11/26     285     −101.6    −210 / +373     26 %    +1.6 (14)
   D    −249.1    9/26     195     −640.4    −415 / +143     70 %   +67.1 (5)
   E    −417.7   12/26     226     −379.5     −72 / +427     14 %   +45.5 (10)
   Rule A forward check (set 8 Dec) FAILED on 14 Dec; information only: up again today, but A sits at the 88th pctile — not on the APPROVE list.
   E neighbourhood (26-day totals), X × cooldown 5/7/10/12/15:
     X .10: +81 −51 −121 −525 −98 · .125: −247 −264 −401 −515 −388 · .15: −412 −577 −418 −254 −298 · .175: −695 −743 −399 −374 −467 · .20: −562 −366 −278 −219 −334
   → the one positive cell (X .10 / cool 5, +81) still has losing neighbours = a spike. E in the valley. Nothing to test.
   Rolling-window lean (win 10–30): ≤ 43 trades, best +54 on 2 → nothing.
   M1 money-state flips: 359 · edge vs drift +0.37 / +0.21 / +0.14 at 10/20/30 · 15/26 days + at 20 (21 Dec 14 flips) → **NO EDGE**.
   **F2 (M2) forward day 14: WRONG** (money +1 with a +43.9 gap; 09:35 → 10:35 −17.3). Forward **8/14**; 26-day 19/26 (73 %; agree-with-gap
     69 % n 16, against 80 % n 10).
   **F3 (N24) forward day 10: WRONG** (money +1 → 15:50 −16.2). Forward **5/10**; 26-day hit 65 %, mean +30.8 (10:35 → 15:50 part +12.1, 62 %).
   N4 morning lean → afternoon: 18/26 (69 %) — 21 Dec wrong (AM lean −2,639, PM +18.4). N6: +60.7 over 26 (58 %; 21 Dec 12:12 short against
     the lean → rule fades → +22.6).
   **N37(b) forward day 9: WRONG** — prev close → 10:00 = +33.8 → SHORT 15:30 → close = **−5.2**. Forward **3/9, ≈ −31.9** (incl. 18 Dec from Yahoo).
     Verdict after ≥ 10 forward days (next run with data).
   **N38**: no signal (15:30 inside the 15–85 % band). Forward unchanged **1/6, −92.9**.
   **N33 forward day: WRONG** — 11:00 price +8.9 vs open and money +1,752 agree → long 11:00 → 13:00 = **−12.7**. Forward **2/6, −109.1**.
   **N29**: 4 q99 money minutes (10:59 sell, 12:36 / 15:07 / 15:40 buy); N28 (follow) edge +4.6 today → the fade lost. Forward **8 signal days,
     4/8**, pooled ≈ −0.9.
   Other money rules re-run (still FAIL): N25 fade 35 · edge +2.1 · 8/19 days · N28 q99 70 · −1.5 · 6/18 · N39 21 · −3.3 · N40 25 · −1.8 ·
     N26 31 % · N27 56 % (mean −3.0).
b) DT tab (18 zip days, recomputed offline; edge20 = fw20 − same-day random)
   DT v2 follow 54 sig · edge20 +1.0 · edge30 +2.6 · **10/17** days + (**21 Dec 8 sig · +0.5** — first winning day after five losing).
     **follow & GEX>0 29 · +2.3 · 6/8 days** (21 Dec GEX>0 all day: the same 8 signals).
   DT v2 initiation 264 · −1.0 · 6/18 (21 Dec 15 · +2.2) → still negative.
   S1 middle/more 452 · +1.2 · edge30 +2.5 · 10/18 (21 Dec 24 · −0.3) · S1 fewer 292 · +0.7 · 9/18 (21 Dec 16 · −1.1).
   **S6 (always "fewer" since v0.50.1): 143 · edge20 +1.7 · edge30 +4.7 · t20 1.12 · 13/18 zip days** (21 Dec 2 sig · −2.1) → with 12/16/18 Nov
     **15 of 21 days**. Already the default — nothing to APPROVE.
   S7 more 141 · +1.7 · 12/17 (21 Dec 12 · +3.3). S4 middle 55 · +1.2 · 11/17 (21 Dec 8 · +0.5). S3 ≈ 0. S5 middle 264 · −1.0 · 6/18.
   N18 confluence S1+S6: 98 · −1.25 · 6/18 → still fails (S1 without S6 +1.85).
c) ORDERFLOW
   Extremes: 2 events on 21 Dec (10:03 new low "follow" → −20.1; 12:11 new low "fade" → +19.9); WF verdict SIT OUT both ways → no trade.
     WF cumulative unchanged: sess off 19 −158.7, on 17 −45.4. All events: fade 25 / 18, follow 101 / 70 — all negative.
   Unusual flags, app code v0.54.0 (n16.py; thin 4 + 7 Dec baselines out of the cut-offs; new positions = this session's volume vs 09:30 OI),
     walk-forward cut-offs, SPX 20 min, edge vs same-day same-direction orders, 18 days (day-avg / pooled / days +):
     new positions dm OFF: crosses ON 743 · +0.30 / +0.59 · 12/18, OFF 732 · +0.39 / +0.70 · 12/18 ·
     **drop mid ON (= the tab default) 590 · +0.69 / +1.08 · 12/18** (crosses on/off identical; @30 min +1.21 / +1.57 · 12/18) — **21 Dec dm ON
     23 flags · −3.47, hit 43 %** (worst day since 1 Dec; pulled the averages down from +0.93 / +1.26).
     big 947 (dm ON) · +0.22 / +0.31 · 7/18 → no. burst 676 · −0.20 / −0.10 · 9/18 → no. pay 76 flags on 12 days · +3.07 / +4.10 · 8/12 → too few.
     Tab-default view (of.py, 30 min): new 553 · edge +1.12 · 10/18 days (21 Dec 23 · −3.23).
   Cost baseline (cost2.py, call+put pair, 1DTE 1 ITM at the ask → bid 30 min later): **−0.35 pts/contract (median −0.65)**; 21 Dec −0.17.
   ES 5-min net delta $ vs SPX: same-bar +0.14, next bar +0.03 (21 Dec +0.36 / +0.12) → not predictive.
d) TERRAIN
   (i) **Dan / VolSignals screenshots, 21 Dec — 3 shots, both his views each time (Gamma 0DTE + Charm Total Position)** (research/terrain/
       sweep1221.py: his panels digitized to a signed intensity on price × time — 08:54 / 09:36 green(+)/red(−), 13:30 blue(+)/gold(−) per the
       user's 13:37 note "yellow is red"; our field rebuilt at the same minute from the close zip; 1,040 settings per shot = 4 sign sources ×
       5 expiry sets × 4 weightings × vol weight .05 / .10 / .25 / 1 × Aggregate / Per-strike × 2 greeks; scored on the projection only).
       User's on-screen setting (notes.md): single-leg (tape) · 0DTE · OI + Volume · vw .05 (.10 at 13:30) · Aggregate · book OFF · P95.
       Default: naive · 0DTE+book.35 · Vol else OI .25 · Aggregate.
                               share of settings  best (rho)                                         user's setting     default
       shot  panel            with rho < 0                                                          rho / zero err      rho / zero err
       08:54 Gamma 0DTE            77 %          +0.52 signed all · 0+1DTE · OI / OI+Vol · Aggr      −0.54 / 8 pts       −0.50 / 20
       08:54 Charm Total           57 %          +0.74 naive · 0+1DTE+book.35 · VeO .05              +0.24 / 14          +0.73 / 50
       09:36 Gamma 0DTE            81 %          +0.65 single-leg · 0+1DTE · OI · Aggr               −0.22 / 40          −0.73 / 36
       09:36 Charm Total           70 %          +0.83 naive · 0DTE · VeO .05                        −0.29 / 32          +0.82 / 56
       13:30 Gamma 0DTE            93 %          +0.63 naive · 0DTE · OI · Per-strike                −0.32 / 14          −0.43 / 16
       13:30 Charm Total          100 %          −0.05 (nothing positive)                            −0.09 / 8           −0.17 / 10
       **Reading 1 — the inversion the user saw is real and is a sign question, not geometry: 77 / 81 / 93 % of all settings anti-correlate with
       his Gamma 0DTE.** Flipping our sign, the best match is naive · 0+1DTE · VeO .05 (+0.69) at 08:54, naive · 0DTE / 0+1DTE · VeO .05 (+0.79)
       at 09:36 and signed all · 0DTE+book.35 · VeO .25 (+0.94) at 13:30; the default flipped gives +0.50 / +0.73 / +0.43, the user's setting
       flipped +0.54 / +0.22 / +0.32. The zero boundary sits close even when the colours are inverted (user's setting 8 / 40 / 14 pts; best per
       shot 6–9 / 12–13 / 2 pts — opening book at 13:30).
       **Reading 2 — Charm matched without a flip in the morning** (08:54 / 09:36: naive incl. the default +0.73 / +0.82), **but at 13:30 every
       setting is negative** (signed all −0.74 → +0.74 flipped). So the sign relation between his charm and ours changed during the day (or his
       gold/blue palette maps differently for charm than for gamma — the user's note gave one mapping for both; flagged, not assumed).
       Zero line at 13:30: his charm boundary near spot and his 7,321.92 line vs our charm "flip 7321" on the user's screen — **matched to the
       point** (the user's own note); the settings grid puts our charm zero within 6–10 pts of his (opening / signed all 6, default 10).
       His lines: 09:36 cyan MIN (7,376 → 7,396, 13:30–15:30): user's setting covers 97 % of it at a median 35 pts away; default 0 %. 13:30 red
       MAX ~7,335 (15:00–15:30): **user's setting 69 % covered at a median 1.0 pt**; default 100 % at 19 pts. 13:30 blue MIN pair (~7,380–7,391
       and ~7,292–7,306): user's 95 % at 24 pts; default 47 % at 10.5 pts. 08:54: no solid line digitized (only his dashed levels, excluded).
       By sign source (median rho, Gamma; Charm): 08:54 naive −0.54 / +0.73 · opening −0.05 / −0.19 · signed all −0.01 / −0.17 · single-leg
       −0.21 / −0.13; 09:36 naive −0.65 / +0.82 · opening −0.09 / −0.30 · signed all −0.06 / −0.41 · single-leg −0.19 / −0.27; 13:30 naive −0.34 /
       −0.17 · opening −0.52 / −0.33 · signed all −0.57 / −0.73 · single-leg −0.25 / −0.08.
       **Sign-source tally (screenshots):** 24 Nov naive · 25 Nov signed/opening · 2 Dec opening book Total / single-leg 0DTE · 11 Dec single-leg
       (Gamma 0DTE), single-leg/opening OI (Charm Total) · **21 Dec: Gamma — inverted under every source; after a flip naive (AM) and signed all
       (13:30); Charm — naive as-is (AM), signed all flipped (13:30).**
       Settings worth testing (no change without APPROVE): a **"flip gamma sign" check against Dan on the next shots** — if the inversion holds,
       a display toggle (or a convention note in the tab) would let the user read our Gamma panel the way his reads; on 21 Dec naive / Vol else
       OI / vol weight .05 flipped was the closest family in the morning.
   (ii) H1 — Terrain default (naive · 0DTE+book.35 · VeO .25 · Aggregate), field at spot vs next-60-min range, within-day:
       **rho −0.20 · n 76 · 14 days · within-day shuffle p = 0.001** (17 Dec −0.18 / p 0.002). **21 Dec −0.49** (red at spot 2/6). Per day
       **9 of 14 negative** (21 Dec, 17 Dec −0.49, 16 Dec −0.54, 15 Dec −0.20, 14 Dec +0.09, 11 Dec +0.50, 9 Dec −0.49, 8 Dec −0.66, 3 Dec +0.49,
       2 Dec −0.60, 1 Dec −0.66, 30 Nov −0.80, 25 Nov +0.40, 23 Nov +1.00).
       21 Dec full 400-config grid (6 hourly checkpoints): rho min −0.89 · median −0.31 · max +0.94. Family medians **signed all −0.77 · naive
       −0.31 · single-leg −0.26 · opening +0.77**; Aggregate −0.14 vs Per-strike −0.31. User's on-screen setting (single-leg · 0DTE · OI+Vol .05
       · Aggregate) **+0.60** (wrong way today); default −0.49. H2 toward-zero: 6 checkpoints/config → no information.
       Raw-data sign-source tally: 24 Nov naive · 25 Nov signed/opening · 2 Dec opening/single-leg · 16 Dec naive = opening · 17 Dec naive ·
       **21 Dec signed all** (naive second).
       Reading: 12th run with the default leaning the predicted way; 9/14 days, p 0.001. One pre-specified config; already the default.
   (iii) H3 max/min lines (app defaults; research/mm/prereg.txt), 16 zip days with a chain: 
       Gamma: A MAX 6 touches · 83 % vs null 76 % · B MAX 11 · 73 % vs 72 % (21 Dec: 2 MAX touches, both held — null also 100 %) · A/B MIN
       12 · 67 % vs 64 % (no new) → too few, no edge.
       Delta Change: **0 resolved touches** again (16 days).
       Charm B MIN **43 touches · 58 % reversal vs null 58 %** · 7/15 days (21 Dec 4 touches at 7,336–7,341, 10:14–11:18: 1 reversal, 3 breaks)
       · CI −18 % … +15 % → at null. Charm A MIN 2 touches.
e) VOLLAND AS WRITTEN (v0.49.0 MAIN track: VA.states → VA.alerts_guide → VA.grade_guide, "guide (as written)", 0DTE, replay exactly as the
   tab; va_guide.py). **21 Dec = 7th out-of-sample day** (66 steps from 10:30; open 7345.25, opening straddle 36.25 → OUT OF BOUNDS line
   ±54.4 from the open, never reached).
   Guide paradigm by step: **Sidial 42** · GEX 12 · Anti-GEX 12. At 10:30 the paradigm read **GEX**.
     **PARADIGM 10:30 = GEX → BUY at 7338.6, STOP 7330.8 hit at 11:45 → −9.3** (graded @30 **+15.5 = right**; the day then closed +9.9 above
     10:30 — the third PARADIGM trade stopped out on a day that ended the called way: 23 Nov, 17 Dec, 21 Dec).
     No FADE / BREAK (not a BofA day). No OUT OF BOUNDS. **DEALER O'CLOCK 13:30 sell at 7333.6** → −6.3 @15 · **−1.9 @30** · −3.6 @60 (wrong).
   **Track (seed 12 Nov – 8 Dec + 9, 11, 14, 15, 16, 17, 21 Dec; 20 days; directional rows graded at 30 min):**
     kind            alerts  days  graded   pts30   right   notes
     PARADIGM            20    20       9   +142.3   9/9    only GEX / Anti-GEX days trade
     FADE                13     3      11   +116.7  10/11   BofA days only (16 Nov, 9 Dec, 11 Dec)
     BREAK               14     4      11    −36.3   3/11   hit10 0 / 14
     DEALER O'CLOCK      20    20      20     −2.0   9/20   coin flip
     OUT OF BOUNDS        5     5       4     −1.3   2/4    graded in the app's direction
     PARADIGM trade to its own exit: 9 trades · **≈ +78 · 5/9** (out of sample 16 Dec +7.8, 17 Dec −2.9, 21 Dec −9.3). Graded @30: 9/9.
     The gap between "right at 30 min" (9/9) and "won to its own exit" (5/9) is the guide's tight STOP; noted, not changed (as written).
   Guide paradigm at 10:30 → rest of day: 21 Dec **GEX (buy) → +9.9 with it, range 46.1 after 10:30** → GEX/Anti-GEX direction **6/9**.
     Range by paradigm (10:30 → close): GEX 42 / 64 / 50 / 78 / 46 (mean 56) · Anti-GEX 73 / 40 / 60 / 108 (70) · Sidial 40 / 59 / 130 / 84 (78) ·
     BofA 207 / 116 / 49.
   **core/data/volland_guide_track.json on this branch = main's copy (through 14 Dec) + 15 + 16 + 17 + 21 Dec rows.** Refreshing main needs APPROVE.
   Secondary — old tuned version (VA.alerts): 21 Dec paradigms Anti-GEX 36 · Sidial 15 · mixed 13 · **BIAS short ×3: 10:45 +6.6 (target) ·
     12:10 −20.1 · 12:50 +5.7 (target)** · DEALER O'CLOCK −1.9. Tuned track through 21 Dec: BIAS 26 · 21 graded · −89.6 (9/21) · BREAK 13 ·
     −58.2 · DEALER O'CLOCK 19 · +8.7 · FADE 7 · +35.6 · 5/6 · OOB 5 · −40.2.
     **H7 (fade BIAS) +7.8 today** → OOS 13 trades · −31.6 · 6/13 · H8 (fade BREAK) none → 2/5 · H9 (FADE) none → 1/2.
f) SKEWBOT AS WRITTEN (v0.49.0 MAIN track; sb_written.py; averages = SB.base_window(profiles before the day, 15)). **21 Dec = 4th
   non-provisional day.**
   **21 Dec** (67 steps 10:00–15:30): **range-bound 39** · bearish 25 · whippy 2 · bullish 1 — the playbook read a range day, and it was one.
     range-bound → avg |30-min move| 6.4 (day's all-checkpoint |move| lower than the 26-day 12.2) · bearish 25 → **−0.0 @30 avg, 14/25 "right"** ·
     bullish 1 → −13.7 · **ENTRY short ×2 → −36.4 (0/2) · ENTRY long ×1 → −19.8**.
   **Track (seed + 9 + 11 + 14 + 15 + 16 + 17 + 21 Dec, 16 days):**
     rule               n   pts30 avg   right   days
     tilt bullish     325     +1.6      54 %    15
     tilt bearish     234     −2.4      51 %    14      (SPX on average still rose after "bearish")
     tilt range-bound 246    |10.1|      —      16
     tilt whippy       97    |13.8|      —      13
     ENTRY long        37     −0.5      45 %    10      (33 graded)
     ENTRY short       45    −11.1      35 %    11      (43 graded)
   Walk-forward vs same-day drift (13 replayed days): bullish +1.3 @30 (drift −0.35; 7/13 days +), bearish −2.6 (drift −4.4; 8/13);
   next-hour range after range-bound −1.8 vs the same day, after whippy +2.4 — the playbook's way, small. ATM dumping +2.3 @30 vs rising +0.1
   (long right 54 / 49 %) → small, the playbook's direction, no verdict.
   **core/data/skewbot_written_track.json on this branch = main's copy + 15 + 16 + 17 + 21 Dec.** Refresh on main needs APPROVE.
   SKEWBOT AS TAUGHT (v0.51.0 tab default; sb_taught.py). 21 Dec: BELL ×3 (call quote flex 10:20–10:40) · **ENTRY short 10:41 at 7342.7 →
     −12.0 @30** (+8.1 @60) · **RECROSS short ×6 → 3/6, +14.5 sum @30** (11:00 +16.3, 12:45 +5.8, 13:30 −1.9, 14:00 −1.7, 15:20 +1.7, 15:30 −5.8).
     All replayable days: ENTRY 9 · −0.0 @30 · 5/9 · **RECROSS 48 · +3.8 @30 · 62 % · sum +182** (long 22 · +5.6 · 62 %; short 26 · +2.7 · 62 %);
     live days (15–21 Dec) 7/13. fuel vs |30-min move| minus same-day mean: fuel −1.0 · near −0.0 · scalp +0.6 → "fuel = bigger moves" NOT seen.
     **core/data/skewbot_taught_track.json on this branch + 21 Dec.** Adding it to main needs APPROVE.
   Secondary — old tuned (v0.46 rules): BULL 227 · +1.4 @30 · 56 % · 6/12 days (21 Dec 2 · −12.4) · BEAR 77 · −0.4 · 48 % (21 Dec 10 · −2.5) ·
     RANGE +0.5 range60 · WHIPPY +8.3. Flex: F1 69 · −4.7 @30 · 35 % · F2 31 · +0.8 · A2 16 · −0.2 · A1 1. 21 Dec F1 3 · −8.1, F2 1 · −20.9 →
     **H10 (fade F2) +20.9 → OOS 4/6 days** · **H11 (F1) −8.1** → OOS mean ≈ −4.5 over 46 alerts.
g) NEW IDEAS (pre-registered ≈ 17:05 ET in prereg.txt before n62n64.py was written; 21 Dec's open/high/low/close had been seen, none of the
   rules' inputs)
   **N62 quiet / loud open (09:30–09:59 range ≤ 25th / ≥ 75th pct of prior days) → afternoon range below / above the prior median: TOO FEW** —
     3 calls in 26 days (24 Nov loud right, 3 Dec quiet right, 17 Dec loud wrong; 21 Dec Q 40.9 = middle, no call). The early-Nov opens were so
     wide (82–130) that the quartiles never moved down to the December opens (32–65). As written it rarely fires.
   **N63 14:30–15:29 0DTE single-leg money → follow 15:30 → 15:55: FAIL** — 21 days · hit 48 % · mean −2.8 vs always-long −0.5. (21 Dec +4.9.)
   **N64 tier-2 (≥ $50K) net premium 09:30–09:59, |net| ≥ $1M → follow 10:00 → 12:00: TOO FEW, promising** — 6 calls on 10 flow days ·
     **hit 83 % · mean +23.2** vs always-long −3.1 (1 Dec L +9.0, 8 Dec S +8.7, 9 Dec S +43.3, 14 Dec S +49.9, 16 Dec S −27.7, 17 Dec L +56.2;
     21 Dec net −$0.69M → no call). In-sample on 9 days, 1 forward (no call) — **goes forward as a candidate** (needs ≥ 8 calls, ≥ 60 %).
h) FLOW VIEW — forward scoring (LOCKED 19 Dec, §42; core/flowview.py: cum_line 15K / band "30-min z" 1.4 / flips 50K). fv.py.
   **21 Dec = forward day 1: no flip at all** (neither counted nor ignored). In-sample reference (1–17 Dec, same engine): counted 4 · @60 2/4 ·
     +24.3 avg · from back-inside +12.4 (n 3); ignored 7 · −10.5 @60. **Forward table: 0 counted, 0 ignored** (≈ 20 counted needed).
   (a) Trend-day read: 21 Dec the line crossed 0 **4 times after 10:30** and ended −$3.5M → not a "held one side" day → range-day read;
     the day was a range day (10:30 → close +9.9, range 46). In-sample: held one side on 9 / 15 / 17 Dec (−/−/+) → 15 Dec −70.5 and 17 Dec +71.7
     trend days right, 9 Dec (−) closed +3.1 after 10:30 (flat); range days crossed 1–23 times (14 Dec trended down with 1 crossing).
   (b) Absorption (|15-min tier-1 z| ≥ 2 vs session so far, SPX 15-min move < ½ its session median, fade, 60 min): 21 Dec **13:07 long (z −2.67)
     → −2.9**. Forward 1 trade · 0/1 · −2.9. In-sample (same engine, 9 days): 9 · 67 % · +5.7.
   Note: 21 Dec has 13,568 prints ≥ $10K vs 15,720–32,742 on the seed days — a quiet day for big 0DTE prints (recorder ran all day).
i) SPX BB EXCEPTION (user OK 21 Dec) — the two reads only (bb2i.py).
   (1) STRADDLE DECAY VS USUAL → AFTERNOON RANGE. 21 Dec curve **rebuilt from chain snapshots** (140 RTH snapshots, ATM = nearest 5, mid call +
     mid put; 09:30 straddle 36.30 vs the app's 36.25) because bb_strad_days has no 21 Dec. Share left minus the median of all earlier days:
     **10:30 −0.045 · 11:00 −0.059 · 11:30 −0.034 · 12:00 −0.053 (decaying a little faster than usual all morning)** → range check → 16:00 =
     46.1 / 43.5 / 35.7 / 35.7 pts; range ÷ straddle left 1.77 / 1.97 / 1.67 / 1.87. A faster-than-usual decay and a below-average afternoon
     range (other zip days' 10:30 → close range: median ≈ 75) — consistent with the in-sample sign.
     Correlations can only be checked on days with an SPX series here (zip days): before 21 Dec n 12 · r(range) +0.05 / +0.27 / +0.33 / +0.69
     and r(range ÷ left) −0.19 / −0.00 / +0.04 / +0.53 at 10:30 / 11:00 / 11:30 / 12:00; incl. 21 Dec n 13: +0.06 / +0.29 / +0.32 / +0.70 and
     −0.19 / −0.00 / +0.04 / +0.52. **This does not reproduce the stated 18-day baseline (+0.5–0.6 at every check)** — the zip subset only has
     12 of those days; the 12:00 read is the only one that matches. Forward: 1 day — no verdict.
   (2) 10-DELTA SKEW LEAN → DAY DIRECTION. 21 Dec: **84 % of the 38 ten-minute checks bullish** (calls richer than usual), open 7345.25 → close
     **+3.3 (up) → day read right**; sign at 10:30 + (rest +9.9 right) · 11:00 + (rest −5.6 wrong) · 12:00 + (rest +23.6 right). 60-min:
     32 checks · hit 41 % · −1.3 vs always-long +1.3; within-day corr −0.54 (no intraday timing again).
     My walk-forward replication (needs ≥ 3 earlier days, so 10 in-sample days 1–17 Dec): 302 checks · 57 % · +1.6 vs −0.4 always-long · day read
     **5/10** · within-day −0.07 — the 60-min number is close to the stated baseline (60 %), the day read is not (11/13). The difference is
     probably the baseline's median over all days (incl. the day itself / later days) vs earlier days only here; flagged, not re-fitted.
     Forward: **day read 1/1, 60-min 41 % (n 32)**.
Verdict: nothing in the app changes. Full day, recorder up from 08:35 with no reconnect, container peak 75 %, mem_thins 46.
A +0.7 % gap-up range day (range 50): the gap/money rules lost (F2, F3, N33, N37(b)), the Volland GEX paradigm was right at 30 min but stopped,
SkewBot read range-bound most of the day (right), Terrain default H1 held (−0.49).
Forward tallies: F2 8/14 · F3 5/10 · N29 4/8 days (pooled ≈ −0.9) · N33 2/6 (−109.1) · N37(b) 3/9 (≈ −31.9) · N38 1/6 (−92.9) · H7 6/13 (−31.6) ·
H8 2/5 · H9 1/2 · H10 4/6 · H11 ≈ −4.5/alert · Flow view flips 0/0 · absorption 0/1 · N64 candidate (6 in-sample calls).
New today: N62 too few, N63 fail, N64 too few (promising, forward).
Leads still alive: Terrain default H1 (p 0.001, 9/14 days — already the default), unusual new positions dm ON (12/18, the tab default; a bad
21 Dec), S6 fewer (15/21, the app default), Volland FADE on BofA days (10/11, 3 days) and PARADIGM (9/9 graded @30, 5/9 to its own exit),
SkewBot-as-taught RECROSS (62 % over 48), DT follow & GEX>0 (6/8 days, 29 signals).
Decisions for the user (each needs APPROVE):
(1) **Refresh main's core/data/volland_guide_track.json, volland_alerts_track.json and skewbot_written_track.json** from this branch (adds
    15 + 16 + 17 + 21 Dec; data only) **and add core/data/skewbot_taught_track.json**. Same request as §38–§41, one day longer.
(2) **Terrain Gamma sign vs Dan**: on all three 21 Dec shots our Gamma panel is the colour-inverse of his Gamma 0DTE under almost every
    setting (77–93 %); a "flip gamma colours" test (display only) is the one new Terrain setting worth trying — score it on the next shots
    before any change. Also: does Dan's gold/blue charm map the same way as gamma? (21 Dec 13:30 charm is inverted only if it does.)
(3) **bb_strad_days**: 21 Dec (and 18 Dec) were not archived because the SPX BB tab was not open after 16:02 — the 2i decay read needs that
    file to fill itself; an after-close archive call from core/ship.py (like flowview.save_day) would fix it (code change → APPROVE).
(4) Recorder keep-alive (§41) still open — today was fine (page loaded 08:35).

## §44 · 22 Dec — daily research run #21 (scheduled; scoring only, nothing in the app changed)
**Data: HALF DAY — the recorder started at ≈ 11:51 ET (new container 5889ee; 21 Dec was 32d430), not pre-open.** status.json (close copy, 16:09):
**v0.55.0**, uptime 257.7 min, token_refreshes 0, reconnects none, auto_recovered 0, errors 1, flush_error none. Seed 11:53:55 → replay 127,508
prints (09:30–11:53 ≈ 13 % of a normal morning: 09:00–11:59 hourly 19 K / 39 K / 78 K vs 249–301 K per afternoon hour), 1-min backfill 176/182,
sweep 16:06 116 (0 new). **Chain snapshots only from 11:54** (128). prints 1,165,530 · ES 37,386 · SPY 0.
**Memory: rss 880 / peak 1,255 MB, container 1,665 / peak 2,041 of 3,072 MB (66 %)**, mem_thins 1. ship_log 22 Dec: 12:00 4.1 MB (1,483 → 1,493) ·
14:00 18.7 (1,574 → 1,590) · 15:30 27.4 (1,653 → 1,649) · 15:50 30.2 (1,645 → 1,665) · close 16:05 32.4 (1,676 → 1,689) · close#2 16:11 30.2
(1,665 → 1,759) — all OK; the release keeps only the close zip. No ship / lean commit before 11:59 ET; the SPX BB app's commits start 09:51 ET
(the user's BB tab) → same pattern as 11 + 18 Dec: nothing kept the TRISHULA page alive before it was opened (§41 / decision 4).
state/lean/2026-12-22.json (390 min; morning bars from the replay ≈ 3–10 % of normal size) · unusual/2026-12-22_SPX + _ES · **skewbot/2026-12-22.json
written but "thin": true** (excluded from future averages, as the app does) · **flowdays/2026-12-22.json written, "thin": true** (5,748 prints ≥ $10K).
**bb_strad_days: no 22 Dec** (21 Dec now archived — the BB tab was open on 22 Dec 09:53). For 2i the 22 Dec curve was rebuilt (see i).
Market (Yahoo ^GSPC / zip spx1m): prev close 7349.16 · **open 7313.68 (gap −35.5)** · 10:00 ≈ 7318 · **low 7277.36 at 12:30** · high 7322.54 (15:58) ·
**close 7318.07 (−31.1, −0.42 %)** — gap down, slide to 12:30, V back to the open by the close (open → close +4.4; range 45).
**SPX BB: only the 2i reads (user OK 21 Dec).** H4/H5/H6/AM-calls and the call log stay dropped.
**Screenshots: branch research-screens has no 22 Dec folder** (11, 14, 21 Dec already scored) → no screenshots.
App code scored = origin/main **v0.55.0** (adds OrderFlow > Ladder; no change to the scored engines). Scripts / outputs: research/daily/2026-12-22/ (out/).
Days: lean 27 (5 Nov – 22 Dec; no 10 / 18 Dec), zips 19 (20 Nov – 22 Dec; 4 + 7 Dec thin, 11 + 22 Dec half). Everything that reads morning flow on
22 Dec reads a ~13 % replay sample — marked "(replay AM)" below and NOT added to the forward tallies of morning-money rules.

a) LEAN (single-leg 0DTE, **27 days**, null = 200 time-shifted-flow runs)
   rule  total   days up  trades  all-prints  null p50/p95  pctile   22 Dec
   A    +407.3   13/27      51     −299.4     −83 / +461     92 %    +3.2 (4)
   B    −432.6   12/27     296      −89.3    −150 / +352     18 %   +21.7 (11)
   D    −201.7   10/27     198     −650.3    −359 / +172     68 %   +47.3 (3)
   E    −489.7   12/27     234     −430.8     −74 / +459     11 %   −71.9 (8)
   Rule A forward check (set 8 Dec) FAILED on 14 Dec — information only: A at the 92nd pctile, not on the APPROVE list.
   E neighbourhood (27-day totals), X × cooldown 5/7/10/12/15:
     X .10: +41 −84 −139 −546 −150 · .125: −309 −339 −462 −555 −421 · .15: −433 −646 −490 −294 −340 · .175: −682 −777 −425 −401 −518 · .20: −557 −374 −303 −232 −356
   → the one positive cell (X .10 / cool 5) shrank to +41 with losing neighbours = spike. Rolling-window lean: ≤ 46 trades, best +68 on 3 → nothing.
   M1 money-state flips: 371 · edge vs drift +0.30 / +0.18 / +0.18 at 10/20/30 · 15/27 days + at 20 → **NO EDGE**.
   **F2 (M2) 22 Dec (replay AM): money −1, gap −35.5 → 09:35 → 10:35 +0.9 = wrong by a point.** Not counted forward → forward stays **8/14**
     (8/15 if counted). 27-day 19/27 (70 %).
   **F3 (N24) 22 Dec (replay AM): money −1 → 15:50 −8.9 wrong.** Not counted → forward **5/10** (5/11 if counted); 27-day 63 %, mean +29.3.
   N4 morning lean → afternoon 19/27 (70 %; 22 Dec right on a replay lean). N6 +71.2 over 27 (59 %; 22 Dec 11:24 short against the lean → fade → +10.5).
   **N37(b) forward day 10 → VERDICT.** 22 Dec: prev close → 10:00 = −49.5 → LONG 15:30 → close = **+7.3 (right)**. Forward **4/10, ≈ −24.6**
     (8 lean days 4/8 +1.9; 10 Dec −21.0 and 18 Dec ≈ −5.5 from Yahoo). **FAIL** — the 93 % in-sample (14 days) did not hold forward. Retired.
   N38: no signal (unchanged 1/6, −92.9).
   N33 (replay AM): 11:00 price −6.3 vs open, money −14 agree → short 11:00 → 13:00 = +16.8. Not counted → forward **2/6, −109.1** (3/7, −92.3 if counted).
   N29: 5 q99 money minutes (12:03 / 12:29 / 14:15 sell, 13:00 / 13:26 buy) → fade −6.8 (2/5). Forward **4/9 days**.
   Other money rules (still FAIL): N25 fade 36 · edge +2.4 · 9/20 days · N26 33 % · N27 53 % (−2.9) · N28 q99 75 · −1.3 · 7/19 · N39 41 % · N40 50 %.
b) DT tab (19 zip days, recomputed offline; edge20 = fw20 − same-day random; 22 Dec cards on the replay morning, chain from 11:54)
   DT v2 follow 56 sig · edge20 +0.7 · edge30 +2.1 · **10/18** days + (22 Dec 2 sig · −6.5). **follow & GEX>0 29 · +2.3 · 6/8 days** (none on 22 Dec).
   DT v2 initiation 283 · −0.8 · 7/19 (22 Dec 19 · +1.4) → still negative.
   S1 middle/more 476 · +0.9 · edge30 +2.2 · 10/19 (22 Dec 24 · −3.3) · S1 fewer 307 · +0.5 · 9/19.
   **S6 (default "fewer" since v0.50.1): 145 · edge20 +1.9 · edge30 +4.7 · t20 1.27 · 14/19 zip days** (22 Dec 2 sig · +15.0) → with 12/16/18 Nov
     **16 of 22 days**. Already the default.
   S7 more 155 · +1.5 · 12/18 (22 Dec 14 · −0.8). S4 middle 57 · +0.9 · 11/18 (22 Dec 2 · −6.5). S3 ≈ 0. S5 middle 283 · −0.8 · 7/19.
   N18 confluence S1+S6: 99 · −1.1 · 7/19 → still fails.
c) ORDERFLOW
   Extremes: 6 events on 22 Dec (10:04 low fade +16.4, 10:21 high follow −9.0, 11:24 low fade +11.0, 12:03 low follow +3.8, 12:20 low fade +7.4,
     15:57 high) — WF verdict SIT OUT both ways → no trade. WF cumulative unchanged: sess off 19 −158.7, on 17 −45.4.
     All events: fade 28 / 19, follow 103 / 72 — all negative.
   Unusual flags, app code (n16.py; thin baselines out; new positions = session volume vs 09:30 OI), walk-forward, SPX 20 min, edge vs same-day
     same-direction orders, 19 days (day-avg / pooled / days +):
     new positions dm OFF: crosses ON 793 · +0.27 / +0.49 · 12/19, OFF 804 · +0.18 / +0.39 · 12/19 ·
     **drop mid ON (= tab default) 642 · +0.52 / +0.79 · 12/19** (@30 +1.00 / +1.21 · 12/19) — **22 Dec 52 flags · −2.43, hit 46 %** (second bad day
     running: 21 Dec −3.47). big 1,023 · +0.22 · 8/19 · burst 733 · −0.37 · 9/19 · pay 80 on 13 days · +2.62 / +3.76 · 8/13 (22 Dec 4 · −2.7).
     Tab-default view (of.py, 30 min): new 605 · edge +0.80 · 10/19 days (22 Dec 52 · −2.54).
   Cost baseline (cost2.py, call+put pair, 1DTE 1 ITM at the ask → bid 30 min later): **−0.34 pts/contract (median −0.60)**, n 2,345; 22 Dec −0.19.
   ES 5-min net delta $ vs SPX: same-bar +0.12, next bar +0.03 (22 Dec −0.18 / −0.03) → not predictive.
d) TERRAIN
   (i) **No Dan / VolSignals screenshot for 22 Dec** (branch research-screens: 11, 14, 21 Dec only, all scored). The open question from §43
       (our Gamma = colour-inverse of his Gamma 0DTE on 77–93 % of settings; does his gold/blue charm map like gamma?) waits for the next shots.
   (ii) H1 — Terrain default (naive · 0DTE+book.35 · VeO .25 · Aggregate), field at spot vs next-60-min range, within-day:
       **rho −0.23 · n 80 · 15 days · within-day shuffle p < 0.001** (21 Dec −0.20 / p 0.001). **22 Dec −0.80** (4 checkpoints 12–15 h; chain from 11:54).
       Per day **10 of 15 negative** (22 Dec −0.80, 21 Dec −0.49, 17 Dec −0.49, 16 Dec −0.54, 15 Dec −0.20, 14 Dec +0.09, 11 Dec +0.50, 9 Dec −0.49,
       8 Dec −0.66, 3 Dec +0.49, 2 Dec −0.60, 1 Dec −0.66, 30 Nov −0.80, 25 Nov +0.40, 23 Nov +1.00).
       22 Dec full 400-config grid (4 checkpoints — very thin): family medians **naive −0.80** · signed all −0.40 · opening 0.00 · **single-leg +0.60**;
       Per-strike −0.2 vs Aggregate 0.0. User's on-screen setting (single-leg · 0DTE · OI+Vol .05 · Aggregate) **+1.00 (wrong way, 2nd day running)**;
       default −0.80. Raw-data sign-source tally: 24 Nov naive · 25 Nov signed/opening · 2 Dec opening/single-leg · 16 Dec naive = opening · 17 Dec
       naive · 21 Dec signed all · **22 Dec naive**.
       Reading: 13th run with the default leaning the predicted way; 10/15 days. Already the default.
   (iii) H3 max/min lines (app defaults; research/mm/prereg.txt), 17 zip days with a chain:
       Gamma: no new touches on 22 Dec — A MAX 6 · 83 % vs null 76 % · B MAX 11 · 73 % vs 72 % · A/B MIN 12 · 67 % vs 64 % → too few, no edge.
       Charm B MIN **44 touches · 57 % vs null 57 %** · 7/16 days (22 Dec 1 touch, broke) → at null. Delta Change: **0 resolved touches** again (17 days).
e) VOLLAND AS WRITTEN (VA.states → VA.alerts_guide → VA.grade_guide; va_guide.py). **22 Dec = 8th out-of-sample day, but only from 11:55**
   (49 steps; no chain before 11:54). **Caveat: the app's opening straddle is the first chain snapshot → 19.05 at 11:54 instead of ≈ 35.7 at 09:30,
   so the OUT OF BOUNDS line sat at ±28.6 instead of ±53.6 from the open** — on a late start the OOB alert is an artifact (the app does the same).
   Guide paradigm: **Sidial 49 / 49 steps** → no PARADIGM trade. No FADE / BREAK (not BofA).
     OUT OF BOUNDS 12:20 sell 7283.6 → **−7.4 @30** (artifact line, see above) · **DEALER O'CLOCK 13:30 buy 7303.3 → +9.9 @30 (right)**.
   **Track (seed 12 Nov – 8 Dec + 9, 11, 14, 15, 16, 17, 21, 22 Dec; 21 days):**
     kind            alerts  days  graded   pts30   right   notes
     PARADIGM            21    21       9   +142.3   9/9    only GEX / Anti-GEX days trade (none 22 Dec)
     FADE                13     3      11   +116.7  10/11   BofA days only
     BREAK               14     4      11    −36.3   3/11   hit10 0 / 14
     DEALER O'CLOCK      21    21      21     +7.9  10/21   coin flip
     OUT OF BOUNDS        6     6       5     −8.7   2/5
     PARADIGM trade to its own exit unchanged: 9 · ≈ +78 · 5/9 (graded @30 9/9).
   Guide paradigm at 10:30 → rest of day: 22 Dec read Sidial at 11:55 → range 45.2 after (afternoon only); Sidial days 40 / 59 / 130 / 84 / 45.
     GEX/Anti-GEX direction unchanged 6/9.
   **core/data/volland_guide_track.json on this branch = main's copy + 15, 16, 17, 21, 22 Dec rows.** Refreshing main needs APPROVE.
   Secondary — old tuned (VA.alerts): 22 Dec Sidial 40 · mixed 6 · GEX 2 · Anti-GEX 1 · **BIAS long 12:35 at 7280.5 → +12.9 @30** · OOB −7.4 · DEALER
     O'CLOCK +9.9. Tuned track: BIAS 27 · 22 graded · −76.7 (10/22) · BREAK 13 · −58.2 · DEALER O'CLOCK 20 · +18.6 · FADE 6 · +35.6 · 5/6 · OOB 5 · −47.6.
     **H7 (fade BIAS) −12.9 today** → OOS 14 trades · −44.5 · 6/14 · H8 / H9 none (2/5, 1/2).
f) SKEWBOT AS WRITTEN (sb_written.py; averages = SB.base_window(profiles before the day, 15)). 22 Dec = 5th non-provisional day, states only from
   11:55 (23 of 67 steps empty).
   **22 Dec**: range-bound 21 · **bullish 14 → 13/14 right, +8.3 @30 avg** (the 12:30 low → close rally) · bearish 7 → 6/7 right (+5.8 avg, mostly
     11:55–12:30) · whippy 2 · **no ENTRY**.
   **Track (17 days):**
     rule               n   pts30 avg   right   days
     tilt bullish     339     +1.9      56 %    16
     tilt bearish     241     −2.1      52 %    15      (in its direction: SPX on average still rose after "bearish")
     tilt range-bound 267    |9.9|       —      17
     tilt whippy       99    |13.7|      —      14
     ENTRY long        37     −0.5      45 %    10      (33 graded)
     ENTRY short       45    −11.1      35 %    11      (43 graded)
   Walk-forward vs same-day drift (14 replayed days): bullish +1.66 @30 (drift −0.29; 8/14 days +), bearish −2.34 (drift −4.32; 9/14); range-bound
   next-hour range −1.9 vs the same day, whippy +2.4 — the playbook's way, small. ATM dumping +2.3 @30 vs rising +0.1 → small, no verdict.
   **core/data/skewbot_written_track.json on this branch = main's copy + 15, 16, 17, 21, 22 Dec.** Refresh on main needs APPROVE.
   SKEWBOT AS TAUGHT (v0.51.0 tab default; sb_taught.py): 22 Dec **RECROSS ×4 → 3/4, +32.4 sum @30** (12:00 short +16.3, 12:10 long −1.4, 12:30 long
     +10.1, 14:00 short +7.4); no ENTRY / BELL. All days: **RECROSS 52 · +4.4 @30 · 62 % (31/49 graded)** (long 24 · +5.5 · 61 %; short 28 · +3.4 · 65 %);
     live days (15–22 Dec) **10/17**. ENTRY 9 · −0.0 · 5/9. fuel vs |30-min move| minus same-day mean: fuel −1.0 → "fuel = bigger moves" not seen.
     **core/data/skewbot_taught_track.json on this branch + 22 Dec.** Adding it to main needs APPROVE.
   Secondary — old tuned: no S1 states on 22 Dec (no morning chain); BULL 227 · +1.4 · 56 % · BEAR 77 · −0.4. Flex: F1 72 · −4.6 @30 · 35 % (22 Dec 3 ·
     −0.3) · F2 31 · +0.8 (none) → **H10 none (OOS 4/6 days)** · **H11 (F1) −0.3** → OOS ≈ −4.4 per alert over 49.
g) NEW IDEAS (pre-registered ≈ 17:05 ET in prereg.txt before n65n67.py was written; 22 Dec's OHLC from Yahoo had been seen, none of the rules' inputs)
   **N65 big-print call share 10:00–11:59 vs prior median, |Δ| ≥ 0.05 → follow 12:00 → 15:50: NO SIGNAL** — on the 5 scoreable flow days the share
     sat within ±0.025 of its median (0.488–0.518); the ≥ $10K print count is ~50/50 by direction every day. 22 Dec excluded (thin morning). As written
     it never fires → dropped; the premium-weighted version is what N64 / the Flow view already use.
   **N66 midday ATM IV drift (13:00 vs 12:00) above the prior median → afternoon range above the prior median: TOO FEW** — 6 calls · 5/6 right
     (14, 15 above right; 16 below wrong; 17, 21, 22 below/above right). Only 11 zip days have a 12:00 + 13:00 chain and a full afternoon. Goes forward
     as a candidate (needs n ≥ 10, ≥ 65 %).
   **N67 lunch 1-min autocorrelation → follow (trend) / fade (revert) 11:30–13:00 move into 13:00 → 15:00: FAIL** — 25 days · hit 24 % · mean −11.1 vs
     always-long −3.3; both regimes negative (trend −7.5, revert −15.1). The mirror would be +10.6 — post-hoc, not a rule; noted only.
h) FLOW VIEW — forward scoring (LOCKED 19 Dec, §42; cum_line 15K / band "30-min z" 1.4 / flips 50K). fv.py. **22 Dec is a thin flow day** (5,748
   prints; morning from the replay) — scored, flagged.
   22 Dec = forward day 2: **4 flips, none counted** (11:29 L −16.0 @60, 12:00 L −6.2, 12:36 L +22.8, 13:39 S 0.0 — all inside the band).
   **Forward table: counted 0** · ignored 4 · @60 50 % · +0.1 avg. In-sample reference: counted 4 · 2/4 · +24.3; ignored 7 · −10.5. (~20 counted needed.)
   (a) Trend-day read: 22 Dec crossed 0 **7 times after 10:30**, ended −$2.8M → range-day read; 10:30 → close +0.1 (a V day) → right. Forward 2/2
     range reads, no "held one side" day yet.
   (b) Absorption: 22 Dec 10:46 long (z −2.59) −13.9 · 12:00 short (z +2.85) +6.3 · 12:20 short (z +2.64) −10.4. **Forward 4 · 1/4 · −5.2**
     (in-sample 9 · 67 % · +5.7).
i) SPX BB EXCEPTION (user OK 21 Dec) — the two reads only (bb2i.py).
   (1) STRADDLE DECAY VS USUAL → AFTERNOON RANGE. 21 Dec now comes from the app's archive. **22 Dec rebuilt: 09:30–11:54 from the 1-min backfill
     TRADE closes of the ATM call + put (last trade ≤ 5 min old), chain mids after 11:54** — approximate (trades, not mids); 09:30 straddle 35.70.
     Share left minus the median of earlier days: **10:30 −0.055 · 11:00 −0.064 · 11:30 −0.068 · 12:00 −0.140** (faster than usual; the 12:00 jump
     follows the switch from trade closes to chain mids and is probably partly that) → range check → 16:00 = 45.2 at every check (low at 12:30);
     range ÷ left 1.81 / 2.10 / 2.31 / 2.92. Fast decay + a below-average afternoon range again (in-sample sign; 2 of 2 forward days).
     Correlations (zip days with an SPX series, n 14 incl. 21 + 22 Dec): r(range) **+0.08 / +0.29 / +0.33 / +0.70**, r(range ÷ left) −0.19 / −0.01 /
     +0.02 / +0.21 at 10:30 / 11:00 / 11:30 / 12:00 (before 21 Dec n 12: +0.05 / +0.27 / +0.33 / +0.69). Still not the stated 18-day baseline
     (+0.5–0.6 everywhere) except at 12:00. Forward 2 days — no verdict.
   (2) 10-DELTA SKEW LEAN → DAY DIRECTION. 22 Dec (chain from 11:54 → 24 checks, 18 graded at 60 min): **75 % bullish**, open → close +2.2 (zip) → **day
     read right**; sign at 12:00 + → rest +19.0 right (10:30 / 11:00: no chain). 60-min: 18 checks · 61 % · ≈ +4.3.
     **Forward (21 + 22 Dec): day read 2/2 · 60-min 50 checks · 48 % · +0.7 vs always-long +3.2 · within-day corr −0.48.**
     Walk-forward in-sample replication unchanged (302 checks · 57 % · day read 5/10).
Verdict: nothing in the app changes. A half day (recorder from 11:51 ET, chain from 11:54) on a −0.4 % gap-down V day.
Forward tallies: F2 8/14 · F3 5/10 (22 Dec not counted, replay AM) · **N37(b) 4/10, ≈ −24.6 → FAIL, retired** · N38 1/6 · N33 2/6 · N29 4/9 days ·
H7 6/14 (−44.5) · H8 2/5 · H9 1/2 · H10 4/6 · H11 ≈ −4.4/alert · Flow view counted flips 0 · absorption 1/4 · 2i day read 2/2, 2i 60-min 48 % ·
N64 candidate (no call today; 6 in-sample) · N66 candidate (6 calls 5/6).
New today: N65 no signal, N66 too few (forward candidate), N67 fail.
Leads still alive: Terrain default H1 (p < 0.001, 10/15 days — already the default), S6 fewer (16/22, the default), unusual new dm ON (12/19, the tab
default — two bad days running), Volland FADE on BofA days (10/11) and PARADIGM (9/9 graded @30, 5/9 to its own exit), SkewBot-as-taught RECROSS
(62 % over 49), DT follow & GEX>0 (6/8 days).
Decisions for the user (each needs APPROVE):
(1) **Refresh main's core/data/volland_guide_track.json, volland_alerts_track.json and skewbot_written_track.json** from this branch (adds 15, 16,
    17, 21, 22 Dec; data only) **and add core/data/skewbot_taught_track.json**. Same request as §38–§43.
(2) **Recorder keep-alive** (§41, again): 22 Dec started 11:51 ET when the page was opened — 11, 18 and 22 Dec lost the morning; every morning-money
    rule (F2, F3, N33, N64) and the Volland / SkewBot morning loses those days. A pre-open start (scheduled ping) is a code / ops change → APPROVE.
(3) **Volland OUT OF BOUNDS on a late start**: the opening straddle is the first chain snapshot (19.05 at 11:54 vs ≈ 35.7 at 09:30) → the OOB line
    was half as wide. Either take the 09:30 straddle from the 1-min backfill or suppress OOB when the chain starts after 09:35 (code → APPROVE).
(4) **bb_strad_days** still fills only when the SPX BB tab is open after 16:02 (21 Dec was archived on 22 Dec 09:53; 22 Dec has nothing) — the
    after-close archive call from core/ship.py (§43 (3)) stands.
(5) Terrain Gamma sign vs Dan (§43 (2)) — waiting for the next screenshots.

## §45 · 23 Dec — daily research run #22 (scheduled; scoring only, nothing in the app changed)
**Data: NOTHING WAS RECORDED FOR 23 DEC (third time, after 10 + 18 Dec).** Checked 16:49–17:30 ET: **no release data-2026-12-23** (gh api → 404),
**no ship_log entry for 23 Dec** (last: 22 Dec close / close#2 OK, 16:11 ET; not even a FAILED attempt), **no state/lean/2026-12-23.json,
no unusual/2026-12-23_*.json, skewbot/2026-12-23.json NOT written, flowdays/2026-12-23.json NOT written** (ladderdays neither).
The last TRISHULA commit on trishula-state is **22 Dec 16:15 ET** (lean 2026-12-22). status.json lives only in the zips → rss / container /
prints / mem_log / started for today cannot be seen.
What differs from 18 Dec (inference from commit times only — bb_history.json NOT read, per 8 Dec): the SPX BB app's once-a-minute commits
are **unbroken from 22 Dec 16:00 to 23 Dec 16:49 ET (no gap > 3 min)** and the BB tab was used today (settings 12:19 / 12:22 / 16:00,
straddle-days archive 12:34). So there was **no visible platform restart**; the TRISHULA recorder (its own container since 22 Dec, 5889ee)
went quiet after the 22 Dec close and nothing loaded the TRISHULA page today. main has no commit since 21 Dec 14:28 (v0.55.0) → no deploy.
Same failure class as 10 / 18 / 22 Dec (§36 / §41 / §44 decision 2: keep-alive). **Four of the last five sessions are lost or half lost
(18 none, 22 from 11:51, 23 none).**
Market (Yahoo ^GSPC 1-min, the only source; research/daily/2026-12-23/spx1m_yahoo_20261223.csv): prev close (22 Dec) 7318.07 · **open 7316.93
(gap −1.1)** · **low 7301.82 at 09:31** · 10:00 7343.4 · 10:30 7325.3 · 11:00 7320.9 · 12:00 7332.4 · 13:00 7345.6 · 14:00 7361.0 · 15:30 7362.3 ·
**high 7380.31 at 15:59 · close 7378.44 (+60.4, +0.83 %)**, range 78.5 — low at the open, grind up all day, closed at the high.
**SPX BB: only the 2i reads (user OK 21 Dec).** H4/H5/H6/AM-calls and the call log stay dropped.
**Screenshots: branch research-screens has no 22 or 23 Dec folder** (11, 14, 21 Dec scored) → no screenshots.
App code = origin/main v0.55.0 (unchanged). Scripts / outputs: research/daily/2026-12-23/ (prereg.txt committed d68ee0c before n68n70.py was
written; fwd_price.py on the Yahoo CSV; bb2i.py re-run; out/). Days unchanged: lean 27, zips 19, flow days 11 (22 Dec thin).

What could NOT be scored today (no tape, no money, no chain): Lean A/B/D/E + null + neighbourhood, M1, F2, F3, N29, N33, DT v2 / S1–S7,
extremes, unusual flags, cost baseline, ES flow, Terrain (H1/H2/H3; no screenshot), Volland as written (and tuned, H7–H9), SkewBot as written /
as taught (and tuned, H10/H11), Flow view flips / trend read / absorption, 2i(2) skew lean, N64 / N66 candidates. **Every cumulative figure
stays exactly as in §44.** Consequences:
- Rule A: forward check failed 14 Dec; 92nd pctile (27 days) — not on the APPROVE list. S6 "fewer" 16/22 and unusual new dm ON 12/19 — unchanged,
  both already defaults. Terrain default H1 unchanged (rho −0.23, p < 0.001, 10/15 days).
- Volland guide track / SkewBot written + taught tracks: **no 23 Dec rows (none exist)**; branch copies still end 22 Dec.
- SkewBot averages: no 23 Dec profile → SB.base_window unchanged for the next recorded day. Unusual cut-offs: no 23 Dec baseline.
- Flow view forward table unchanged: counted 0 · ignored 4 (2 forward days).

a) LEAN — price-only forward items (Yahoo 1-min):
   **N38 forward day 8: WRONG** — 15:30 at x = 0.958 of the 09:30–15:29 range → SHORT 7362.25 → close 7378.14 = **−15.9** (always-long +15.9).
     Forward **1/7, −108.8**. With ≥ 8 trades and ≥ 65 % needed, 1/7 can no longer pass → **FAIL, retired** (7 of 8 forward signals went with
     the trend into the close).
   N37(b) (retired 22 Dec) would have been SHORT (prev close → 10:00 +25.3) → −15.9 — information only.
   F2 / F3 / N29 / N33 / M1: need money → not scored (F2 8/14, F3 5/10, N29 4/9 days, N33 2/6 unchanged).
b)–h) Not scored (no zip) — see above.
i) SPX BB EXCEPTION — the two reads only (bb2i.py re-run).
   (1) STRADDLE DECAY: **23 Dec cannot be read yet** — state/bb_strad_days.json holds 17, 21, 22 Dec. core/bbdecay.archive_finished saves any
     finished session the BB tracker still holds whenever the BB tab is open, so 23 Dec should appear the next time the tab is opened; the
     next run can score it with this run's Yahoo CSV (SPX range check → 16:00 from the 1-min highs / lows: 10:30 **61.6** · 11:00 **60.9** ·
     11:30 **54.8** · 12:00 **50.3**; all ending at the 15:59 high 7380.31).
     **22 Dec now comes from the app's archive (written 23 Dec 12:34)** instead of my §44 rebuild: 09:30 straddle 35.70 (rebuild 35.70); share
     left minus usual **−0.055 / −0.072 / −0.064 / −0.140** at 10:30 / 11:00 / 11:30 / 12:00 (rebuild −0.055 / −0.064 / −0.068 / −0.140) → the
     rebuild was close, and the large 12:00 deviation is real, not the trade-close → mid splice. Correlations (n 14, incl. 21 + 22 Dec):
     r(range) +0.08 / +0.30 / +0.33 / +0.70 · r(range ÷ left) −0.19 / −0.01 / +0.02 / +0.21 — unchanged reading: only the 12:00 check
     resembles the stated 18-day baseline. Forward 2 days (both fast decay → below-average afternoon range), no verdict.
   (2) 10-DELTA SKEW LEAN: no chain for 23 Dec → not scored. Forward unchanged: day read 2/2 · 60-min 50 checks · 48 % · +0.7 vs always-long +3.2.
g) NEW IDEAS (pre-registered in research/daily/2026-12-23/prereg.txt, committed before n68n70.py was written; 23 Dec in no verdict)
   **N68 0DTE / 1DTE ATM IV at 10:30 (above / below the prior median) → 10:30–16:00 range above / below the prior median: TOO FEW, and
     wrong-way** — 10 qualifying zip days, 6 walk-forward calls · **2/6 (33 %)** vs an always-WIDE caller 83 % (the December ranges kept rising
     past the running median) · rho −0.14 (p 0.79). The ratio sat 0.89–1.29; three of the "NARROW" calls (0DTE IV ≤ 1DTE) were 14 / 16 / 17 Dec,
     wide days. Dropped.
   **N69 gross 0DTE flow climax (minute premium ≥ session 99th pct) at a session extreme (±2 pts) → fade 30 min: TOO FEW** — 8 trades on 7 of 10
     flow days · hit 75 % · mean +3.2 (always-long +1.3) · sum +25.9, but **one trade (1 Dec 10:14 long +42.0) carries it; without it −2.3**.
     Six of eight fired at lows (longs). Not a forward candidate (≈ 1 trade per day; would need ~2 more weeks and the result is one trade).
   **N70 largest single 0DTE print 09:45–11:30 → follow 60 min: FAIL** — 10 days · hit 40 % · mean −6.9 (always-long −6.6, the same windows) →
     even 2 more right days give 6/12 = 50 % < 60 % → cannot pass. The biggest late-morning print (0.3–0.7 M premium) does not mark direction.
     (120 min, not registered: +2.5, 60 %.)
Verdict: nothing in the app changes, and **23 Dec adds no data to any track** — the TRISHULA recorder was not running.
Forward tallies: F2 8/14 · F3 5/10 · **N38 1/7 (−108.8) → FAIL, retired** · N33 2/6 · N29 4/9 days · H7 6/14 · H8 2/5 · H9 1/2 · H10 4/6 ·
H11 ≈ −4.4/alert · Flow view counted flips 0 · absorption 1/4 · 2i day read 2/2 · N64 / N66 candidates (no new calls).
New today: N68 too few (wrong-way), N69 too few (one-trade result), N70 fail.
Leads still alive (unchanged): Terrain default H1 (p < 0.001, 10/15), S6 fewer (16/22, default), unusual new dm ON (12/19, default), Volland
FADE on BofA days (10/11) and PARADIGM (9/9 @30, 5/9 to its exit), SkewBot-as-taught RECROSS (62 % over 49), DT follow & GEX>0 (6/8 days).
Decisions for the user (each needs APPROVE):
(1) **Recorder keep-alive — now the main problem.** 10, 18 and 23 Dec have no data, 11 and 22 Dec only from midday: 5 of the last 13
    sessions. Today there was no platform restart visible in the BB app's commits — the TRISHULA container simply was not loaded. Open the
    TRISHULA page before 09:30 ET, or APPROVE a small scheduled page load ≈ 09:00 ET (ops / code change). 24 Dec is a half day (13:00 close).
(2) Refresh main's core/data/volland_guide_track.json, volland_alerts_track.json and skewbot_written_track.json from research/2026-12-22
    (adds 15, 16, 17, 21, 22 Dec; data only) and add core/data/skewbot_taught_track.json — unchanged request (no 23 Dec rows).
(3) Volland OUT OF BOUNDS on a late start (§44 (3)), bb_strad_days after-close archive from core/ship.py (§43 (3)), Terrain Gamma sign vs Dan
    (§43 (2), waiting for shots) — all still open.

## §46 · 24 Dec — daily research run #23 (scheduled; scoring only, nothing in the app changed)
**Data: FULL recording of the HALF-DAY session (Christmas Eve; SPX cash close 13:00 ET, options to 13:15).** Recorder up pre-open:
container c1ee51, seed 08:18:50 → 08:19:58 (replay 87,800, 1-min backfill 141/182, sweep 16:08 116 / 0 new), **chain snapshots 08:19 → 16:11
(465)**. status.json (close copy 16:10): **v0.55.0**, uptime 473 min, errors 0, token_refreshes 0, auto_recovered 0, flush_error none,
prints 1,052,131 (0DTE 976 K; 09–12 h 189 K / 257 K / 235 K / 293 K — a normal-size morning), ES 6,204, SPY 0, OI 0DTE 235/242.
**Memory: rss 910 / peak 1,128 MB, container 1,659 / peak 1,877 of 3,072 MB (61 %), mem_thins 0.** ship_log 24 Dec: 12:00 21.7 MB (1,493 → 1,520) ·
14:00 29.7 (1,565 → 1,553) · 15:30 29.7 · 15:50 29.7 · close 16:05 29.7 (1,553 → 1,541) · close#2 16:11 29.7 (1,660 → 1,637) — all OK; the release
keeps the close zip only (the intraday copies were not fuller).
State: lean/2026-12-24.json (231 "RTH" minutes = 09:30–13:20; bars after 13:00 are the stale last SPX print 7430.93) · unusual/2026-12-24_SPX + _ES ·
**skewbot/2026-12-24.json written, not thin** · ladderdays/2026-12-24.json · **flowdays/2026-12-24.json NOT WRITTEN** — cause found in the code:
core/flowview.save_day returns False when the SPX series has < 300 finite minutes (`np.isfinite(px).sum() < 300`); a half day has ≈ 210–231, so a
half day can never be saved (data problem → fix needs APPROVE, see decisions). For scoring I rebuilt it offline exactly as FV.today + spx_today +
save_day would (research/daily/2026-12-24/flowday_rebuild.py: 5,491 prints ≥ $10K, 231 SPX minutes; kept in the scratchpad, NOT written to
trishula-state). **bb_strad_days now holds 23 Dec** (archived when the BB tab was opened 24 Dec) → 23 Dec scored in 2i(1) below; 24 Dec not yet.
Market (zip spx1m): prev close 7378.14 · **open 7396.35 (gap +18.2)** · 10:00 7418.5 · 10:30 7430.2 · **high 7436.59 at 11:25** · low 7393.87 (09:30) ·
**close 7430.93 at 13:00 (+52.8, +0.72 %)** — a one-way morning (09:30 → 10:30 +34), then a 7-pt flat range 10:30 → 13:00.
**Half-day handling (every section):** windows that would run past 13:00 read the 13:00 close (the stale print); rules whose window starts after
13:00 or is defined against 15:30 / 15:50 / 16:00 are marked "(half day)" and their 24 Dec value is reported but treated as described per item.
**Screenshots: branch research-screens has no 24 Dec folder** (11, 14, 21 Dec — all scored) → no screenshots.
**SPX BB: only the 2i reads (user OK 21 Dec).** H4/H5/H6/AM-calls and the call log stay dropped.
App code scored = origin/main **v0.55.0** (unchanged since 21 Dec). Scripts / outputs: research/daily/2026-12-24/ (out/). Days: lean 28 (5 Nov –
24 Dec; no 10 / 18 / 23 Dec), zips 20 (20 Nov – 24 Dec; 4 + 7 Dec thin, 11 + 22 Dec half, **24 Dec half session but complete**).

a) LEAN (single-leg 0DTE, **28 days**, null = 200 time-shifted-flow runs; lean2.py)
   rule  total   days up  trades  all-prints  null p50/p95  pctile   24 Dec
   A    +425.9   14/28      52     −280.9     −63 / +507     92 %    +18.6 (1)
   B    −465.1   12/28     304     −102.3    −267 / +381     26 %    −32.5 (8)
   D    −199.4   11/28     203     −657.6    −362 / +184     72 %     +2.3 (5)
   E    −489.2   13/28     239     −430.3     −60 / +501     12 %     +0.5 (5)
   Rule A forward check (set 8 Dec) FAILED 14 Dec — information only: A stays at the 92nd pctile, not on the APPROVE list.
   E neighbourhood (28-day totals), X × cooldown 5/7/10/12/15:
     X .10: +50 −68 −125 −553 −144 · .125: −318 −327 −460 −576 −440 · .15: −420 −626 −489 −294 −345 · .175: −672 −767 −426 −401 −525 · .20: −548 −351 −295 −224 −348
   → still one isolated positive cell (X .10 / cool 5, +50) among losing neighbours = spike, not a plateau. Rolling-window lean ≤ 47 trades, nothing.
   M1 money-state flips: 383 · edge vs drift +0.30 / +0.19 / +0.15 at 10/20/30 · 16/28 days + at 20 (24 Dec 11 flips, +0.6) → **NO EDGE**.
   **F2 (M2) 24 Dec: money +1, gap +18.2 → 09:35 → 10:35 +27.1 → RIGHT.** Forward **9/15**; 28-day 20/28 (71 %; agree-with-gap 67 %, disagree 80 %).
   **F3 (N24) 24 Dec (half day): money +1 → to the 13:00 close +26.2 → right.** Counted (the money window is complete; the exit is the session's
     close instead of 15:50) → forward **6/11**; 28-day 64 %, mean +29.2.
   N4 morning lean → afternoon 20/28 (24 Dec "afternoon" = 13:00–13:20 flat, +0.3 — trivially right, half day). N6 +66.8 over 28 (57 %; 24 Dec 10:34
     long with the lean −4.4).
   **N33 24 Dec: 11:00 price +30.1 vs open, money +5,987 agree → LONG 11:00 → 13:00 = +4.7 (right; the window ends at 13:00 even on a half day).**
     Forward **3/7, −104.4**.
   **N29 24 Dec: 8 q99 money minutes (09:44 … 12:59) → fade 7/8 right, +24.9 sum (follow side per-day edge −3.1)** → forward **5/10 days**.
   N37(b) / N38 retired. Other money rules (still FAIL): N25 fade 36 · edge +2.4 · 9/20 · N27 53 % · N28 q99 83 · −1.6 · 7/20 · N39 / N40 ≈ 50 %.
b) DT tab (20 zip days, recomputed offline; edge20 = fw20 − same-day random; 24 Dec signals after 12:30 score to the 13:00 close)
   DT v2 follow 59 sig · edge20 +0.3 · edge30 +1.7 · **10/19** days + (24 Dec 3 sig · −6.5: 11:30 + 12:28 longs into the flat top).
   **follow & GEX>0 32 · +1.4 · 6/9 days** (24 Dec all 3 were GEX>0 · −6.5 → a third losing day).
   DT v2 initiation 295 · −0.9 · 7/20 (24 Dec 12 · −2.6) → still negative.
   S1 middle/more 489 · +0.95 · edge30 +2.3 · **11/20** (24 Dec 13 · +2.0) · S1 fewer 316 · +0.6 · 10/20.
   **S6 (default "fewer" since v0.50.1): 145 · edge20 +1.9 · edge30 +4.7 · t20 1.27 · 14/19 zip days** — no S6 signal on 24 Dec → unchanged; with
     12/16/18 Nov **16 of 22 days**. Already the default.
   S7 more 161 · +1.4 · 12/19 (24 Dec 6 · −1.2). S4 middle 60 · +0.4 · 11/19 (24 Dec 3 · −6.5). S3 ≈ 0. S5 middle 295 · −0.9 · 7/20.
   N18 confluence S1+S6: 99 · −1.1 · 7/19 → still fails.
c) ORDERFLOW
   Extremes (of.py): 24 Dec 3 events, all highs: 10:02 follow +6.7, 10:34 follow −3.9, 11:24 follow −5.4. WF verdict sess off FADE (0 trades),
     sess on FOLLOW 3 trades **−2.6**. WF cumulative: sess off 19 −158.7, **sess on 20 −48.0**. All events: fade 28 / 19, follow 106 / 75 — all
     negative at 30 min.
   Unusual flags, app code (n16.py; thin baselines out; new positions = session volume vs 09:30 OI), walk-forward, SPX 20 min, edge vs same-day
     same-direction orders, 20 days (day-avg / pooled / days +):
     new dm OFF crosses ON 822 · +0.24 / +0.42 · 13/20 · **drop mid ON (= tab default) 657 · +0.56 / +0.80 · 13/20** (@30 +1.08 / +1.24 · 13/20)
     — **24 Dec 15 flags · +1.19, hit 40 %** (back to a positive day after 21 + 22 Dec). big 1,140 · +0.13 · 8/20 · burst 750 · −0.30 · 10/20 ·
     pay 82 on 14 days · +2.33 / +3.63 · 8/14 (@30 +3.21 / +4.21 · 9/14; 24 Dec 2 · −1.5).
     Tab-default view (of.py, 30 min): new 620 · edge +0.84 · 11/20 days (24 Dec 15 · +2.4).
   Cost baseline (cost2.py, call+put pair, 1DTE 1 ITM at the ask → bid 30 min later): **−0.38 pts/contract (median −0.55)**, n 2,494; 24 Dec −0.91
     (half day: random times after 13:15 meet stale quotes → overstated; not a change in cost).
   ES 5-min net delta $ vs SPX: 24 Dec +0.04 / −0.08 (44 bars) · all days same-bar +0.12, next bar +0.02 → not predictive.
d) TERRAIN
   (i) **No Dan / VolSignals screenshot for 24 Dec** → nothing to score. The §43 Gamma-sign question still waits for the next shots.
   (ii) H1 — Terrain default (naive · 0DTE+book.35 · VeO .25 · Aggregate), field at spot vs next-60-min range, within-day:
       **rho −0.22 · n 83 · 16 days · within-day shuffle p < 0.001.** **24 Dec −0.50** (3 checkpoints 10 / 11 / 12 h; 13 h has no 60-min future).
       Per day **11 of 16 negative**.
       24 Dec full 400-config grid (3 checkpoints — very thin; rho takes only −1 / −0.5 / 0 / +0.5 / +1): family medians **signed all −0.50 ·
       single-leg −0.50** · naive 0.00 · opening 0.00; Per-strike 0.0 vs Aggregate −0.5. User's on-screen setting (single-leg · 0DTE · OI+Vol .05 ·
       Aggregate) **+0.50 (wrong way, 3rd recorded day running)**; default −0.50. Sign-source tally: 24 Nov naive · 25 Nov signed/opening · 2 Dec
       opening/single-leg · 16 Dec naive = opening · 17 Dec naive · 21 Dec signed all · 22 Dec naive · **24 Dec signed all = single-leg (3 pts)**.
       Reading: 14th run with the default leaning the predicted way; 11/16 days. Already the default.
   (iii) H3 max/min lines (app defaults; research/mm/prereg.txt), 18 zip days with a chain:
       Gamma: 24 Dec 1 MAX touch, reversed (null 100 %) → A MAX 7 · 86 % vs null 80 % · B MAX 12 · 75 % vs 74 % · A/B MIN 12 · 67 % vs 64 % → no edge.
       Charm B MIN **47 touches · 57 % vs null 60 %** · 7/17 days (24 Dec 3 touches, 2 reversed vs null 100 %) → at / below null.
       **Delta Change: first resolved touch in 18 days** — 24 Dec 1 MAX touch, reversed (null 33 % / 50 %) → n 1, nothing to say yet.
e) VOLLAND AS WRITTEN (VA.states → VA.alerts_guide → VA.grade_guide; va_guide.py). **24 Dec = 9th out-of-sample day, full morning, half session.**
   Opening straddle 16.95 (a 13:00-expiry straddle — about half a normal day's, so the OOB line is correspondingly tight).
   Guide paradigm: **Sidial 33 · GEX 2 (the 10:30 read = GEX)** → **PARADIGM BUY 10:30 at 7430.2, target 7437.1 → −3.8 @30 (WRONG)**; to its own exit:
     target missed by 0.5 (high 7436.59 at 11:25), held to the 13:00 close **+0.7**. **OUT OF BOUNDS buy 10:30 −3.8 @30.** No DEALER O'CLOCK (13:30 is
     after the close). No FADE / BREAK (not BofA).
   **Track (seed 12 Nov – 8 Dec + 9, 11, 14, 15, 16, 17, 21, 22, 24 Dec; 22 days):**
     kind            alerts  days  graded   pts30   right   notes
     PARADIGM            22    22      10   +138.5   9/10   first graded loss (24 Dec −3.8)
     FADE                13     3      11   +116.7  10/11   BofA days only
     BREAK               14     4      11    −36.3   3/11   hit10 0 / 14
     DEALER O'CLOCK      21    21      21     +7.9  10/21   coin flip (none on 24 Dec)
     OUT OF BOUNDS        7     7       6    −12.5   2/6
     PARADIGM trade to its own exit: 10 · ≈ +79 · 6/10 (24 Dec +0.7).
   Guide paradigm at 10:30 → rest of day: 24 Dec GEX → +0.7, range 15.9 (half day) → GEX / Anti-GEX direction 7/10 (24 Dec right by 0.7 pts).
   **core/data/volland_guide_track.json on this branch = main's copy + 15, 16, 17, 21, 22, 24 Dec rows.** Refreshing main needs APPROVE.
   Secondary — old tuned (VA.alerts): 24 Dec Anti-GEX 29 · Sidial 4 · mixed 2 · **BIAS short 10:35 at 7432.3 → +3.9 @30** · OOB −3.8.
     Tuned track: BIAS 28 · 23 graded · −72.7 (11/23) · BREAK 13 · −58.2 · DEALER O'CLOCK 20 · +18.6 · FADE 7 · +35.6 · 5/6 · OOB 7 · −51.4.
     **H7 (fade BIAS) −3.9 today** → OOS 15 trades · −48.4 · 6/15 · H8 / H9 no event (2/5, 1/2).
f) SKEWBOT AS WRITTEN (sb_written.py; averages = SB.base_window(profiles before the day, 15) — **non-provisional**, 15 sessions). 24 Dec 41 steps.
   **24 Dec: bearish 32 → 12/31 right, −24.6 pts30 sum (WRONG: SPX rose) · range-bound 7 · no bullish, no whippy, no ENTRY.**
   **Track (18 days):**
     rule               n   pts30 avg   right   days
     tilt bullish     339     +1.9      56 %    16
     tilt bearish     273     −2.0      50 %    16      (in its direction: SPX on average rose after "bearish")
     tilt range-bound 274    |9.9|       —      18
     tilt whippy       99    |13.7|      —      14
     ENTRY long        37     −0.5      45 %    10      (33 graded)
     ENTRY short       45    −11.1      35 %    11      (43 graded)
   Walk-forward vs same-day drift (15 replayed days): bullish +1.66 @30 (drift −0.29; 8/14 days +), bearish −2.15 (drift −3.90; 9/15); range-bound
   next-hour range −1.9 vs the same day, whippy +2.4 — the playbook's way, small. ATM dumping +2.3 @30 vs rising +0.1 → small, no verdict.
   **core/data/skewbot_written_track.json on this branch = main's copy + 15, 16, 17, 21, 22, 24 Dec.** Refresh on main needs APPROVE.
   SKEWBOT AS TAUGHT (v0.51.0 tab default; sb_taught.py): 24 Dec **RECROSS short ×4 → 2/3 graded, −0.2 sum @30** (11:10 −8.8, 11:50 +7.0, 12:00 +1.6,
     12:55 ungraded). All days: **RECROSS 56 · +4.1 @30 · 63 % (33/52 graded)** (long 24 · +5.5 · 61 %; short 32 · +3.0 · 66 %); live days (15–24 Dec)
     **10/18** (24 Dec −0.2 → counted −). ENTRY 9 · −0.0 · 5/9. fuel vs |30-min move| minus same-day mean −1.0 → "fuel = bigger moves" not seen.
     **core/data/skewbot_taught_track.json on this branch + 24 Dec.** Adding it to main needs APPROVE.
   Secondary — old tuned: S1 states not scored on 24 Dec (the tilt checkpoints need a 60-min future to 15:00) · BULL 227 · +1.4 · 56 % · BEAR 77 · −0.4.
     Flex: F1 75 · −4.6 @30 · 35 % (24 Dec 3 · −4.5) · F2 31 · +0.8 (none) → **H10 no event (OOS 4/6 days)** · **H11 (F1) −4.5 today** → OOS ≈ −4.4 per alert
     over 52.
g) NEW IDEAS (pre-registered in research/daily/2026-12-24/prereg.txt, committed 485115fc4 before n71n73.py was written)
   **N71 spot/IV co-move (sign dIV = sign dSPX 09:45 → 10:30, |dSPX| ≥ 5) → fade 10:30 → 12:00: FAIL (and degenerate)** — 7 trades · 57 % · −1.06
     = always-long −1.06 exactly: **0DTE ATM IV fell 09:45 → 10:30 on 13 of 14 days** (decay into the day), so "co-move" only ever meant "spot down"
     and the fade = buy every down morning. The opposite (normal co-move = up mornings) followed 5/6 · +10.0 — post-hoc, and the same thing N73
     tests cleanly; not registered.
   **N72 flow magnet (premium-weighted strike of 09:30–11:00 0DTE prints ≥ $10K; |SPX − VWAS| ≥ 5 at 11:00 → toward it to 13:00): FAIL** — 12 trades on
     full-print days · **42 %** · mean +3.9 but carried by 25 Nov (+111.9); always-long same windows +8.7. Thin days (4, 7, 22 Dec) 0/3 as well.
     Morning flow's centre is not a midday magnet.
   **N73 first-hour close location (x ≥ 0.8 long / ≤ 0.2 short, 10:30 → 12:00): FAIL** — 9 trades · **56 %** (< 60 %) · mean +7.7 vs always-long +1.3,
     but +64 of the +70 sum is 20 Nov. Not a rule.
h) FLOW VIEW — forward scoring (LOCKED 19 Dec, §42; cum_line 15K / band "30-min z" 1.4 / flips 50K; fv.py on the offline-rebuilt 24 Dec day,
   absorption entries stop at close − 60 = 12:00 on the half day).
   24 Dec = forward day 3: **1 flip, not counted** (10:23 SHORT inside the band → −5.9 @30, −7.1 @60).
   **Forward table: counted 0** · ignored 5 · @60 40 % · −1.3 avg. In-sample reference: counted 4 · 2/4 · +24.3; ignored 7 · −10.5. (~20 counted needed;
     at 0 counted after 3 days the counted flip is rare — expect weeks.)
   (a) Trend-day read: **24 Dec the cum line stayed above 0 from 10:30 to the close (0 crossings), ended +$6.9M → trend-day-up read**; open → close
     **+32.2 (right)**, but 10:30 → close only **+0.7** (the trend was all before 10:30). Forward: 1 one-side day (right on open → close, flat after
     10:30) · 2 range reads (2/2).
   (b) Absorption: 24 Dec 10:21 long (z −2.20) **+7.5** → **forward 5 · 2/5 · −2.7** (in-sample 9 · 67 % · +5.7).
i) SPX BB EXCEPTION (user OK 21 Dec) — the two reads only (bb2i.py; now reads 23 Dec SPX from the 23 Dec run's Yahoo CSV, and cuts 24 Dec at 13:00).
   (1) STRADDLE DECAY VS USUAL → AFTERNOON RANGE. **23 Dec (app archive) scored now: share left minus usual −0.204 / −0.186 / −0.216 / −0.242** at
     10:30 / 11:00 / 11:30 / 12:00 (by far the fastest decay in the set) → **range check → 16:00 61.6 / 60.9 / 54.8 / 50.3 (large)** → range ÷ left
     2.70 / 3.01 / 3.30 / 3.63. **Against the in-sample sign** (fast decay should mean a small afternoon). **24 Dec (half day, rebuilt from the chain;
     09:30 straddle 17.15 expiring 13:00): +0.001 / −0.039 / −0.094 / −0.085 → range to 13:00 15.9** — a 13:00-expiry decay curve is not comparable
     with the full-day median, so 24 Dec is shown but **left out of the correlations**.
     Correlations (n 15, 23 Nov – 23 Dec, half day out): r(range) **+0.11 / +0.29 / +0.32 / +0.64**, r(range ÷ left) **−0.27 / −0.13 / −0.17 / −0.17**
     (before 21 Dec n 12: +0.05 / +0.27 / +0.33 / +0.69 and −0.19 / −0.00 / +0.04 / +0.53). Forward 3 full days: 21 + 22 Dec agreed (fast decay → small
     afternoon), **23 Dec disagreed strongly**. Still only the 12:00 check resembles the stated baseline (+0.5–0.6); no verdict.
   (2) 10-DELTA SKEW LEAN → DAY DIRECTION. 24 Dec (21 checks 09:30–12:50): **95 % bullish**, open → close +34.8 → **day read right**; sign at 10:30 / 11:00 /
     12:00 all + → rest +0.9 / +4.7 / +0.5 (right, tiny). 60-min: ≈ 15 checks · ≈ 80 % · ≈ +3.3 ≈ always-long (it was long all day).
     **Forward (21, 22, 24 Dec): day read 3/3 · 60-min 65 checks · 55 % · +1.3 vs always-long +3.2 · within-day corr −0.19.**
     Walk-forward in-sample replication unchanged (302 checks · 57 % · day read 5/10). As before: a day-level read, no intraday timing.
Verdict: nothing in the app changes. A full, clean recording of a +0.7 % half-day trend morning.
Forward tallies: **F2 9/15 · F3 6/11** (24 Dec half-day exit) · **N33 3/7 (−104.4)** · **N29 5/10 days** · H7 6/15 (−48.4) · H8 2/5 · H9 1/2 · H10 4/6 ·
H11 ≈ −4.4/alert · Flow view counted flips 0 (ignored 5) · absorption 2/5 · 2i day read 3/3, 2i 60-min 55 % · N64 / N66 candidates (no new calls:
N64 needs 12:00–15:50, N66 needs a 13:00 → 16:00 afternoon — neither exists on a half day).
New today: N71 fail (degenerate), N72 fail, N73 fail.
Leads still alive: Terrain default H1 (p < 0.001, 11/16 days — already the default), S6 fewer (16/22, the default), unusual new dm ON (13/20, the tab
default), Volland FADE on BofA days (10/11) and PARADIGM (9/10 graded @30, 6/10 to its own exit), SkewBot-as-taught RECROSS (63 % over 52),
DT follow & GEX>0 (6/9 days). Nothing new has held ≥ 15 days that is not already a default.
Decisions for the user (each needs APPROVE):
(1) **Flow view half-day save (new, code):** core/flowview.save_day needs ≥ 300 SPX minutes, so 24 Dec (and every half day: 27 Nov, 24 Dec,
    early closes in 2027) is never written to state/flowdays — the Flow view has no saved replay for today. Lower the check to the session's own
    length (e.g. ≥ 150 minutes, or ≥ 90 % of the minutes between 09:30 and the last SPX print). The offline rebuild script is in this folder if the
    day should be back-filled.
(2) Refresh main's core/data/volland_guide_track.json, volland_alerts_track.json and skewbot_written_track.json from this branch (adds 15, 16, 17,
    21, 22, 24 Dec; data only) and add core/data/skewbot_taught_track.json — same standing request.
(3) Recorder keep-alive (§41 / §45): today the recorder was up at 08:18 ET and the day is complete; 23 Dec is still the last lost day. The scheduled
    pre-open page load request stands. Volland OOB on a late start (§44 (3)), bb_strad_days after-close archive (§43 (3); 23 Dec only arrived because
    the BB tab was opened the next day), Terrain Gamma sign vs Dan (§43 (2)) — all still open.

## §47 · 25 Dec — daily research run #24 (scheduled; market holiday — nothing to score, nothing in the app changed)
**No session: Christmas Day, US cash and options markets closed.** Checked: no release data-2026-12-25 (newest data-2026-12-24, scored in §46);
trishula-state has no 25 Dec lean / unusual / skewbot / flowdays / ladderdays file (expected); bb_strad_days.json still ends 23 Dec (24 Dec half
day not archived — §46 already scored it rebuilt from the chain and marked it not comparable); origin/main unchanged at **v0.55.0** (21 Dec).
**Screenshots: branch research-screens still 11, 14, 21 Dec only — all scored** → no screenshots.
All cumulative tables (Lean A/B/D/E, F2/F3, N29/N33/N37, DT v2 + S1–S7, extremes, unusual flags, cost baseline, Terrain H1–H3, Volland as
written, SkewBot as written, Flow view forward, 2i reads) stand exactly as in §46; no track file appended (core/data/volland_guide_track.json and
skewbot_written_track.json unchanged). No new ideas pre-registered or tested today — no new raw data to test them on.
Open items carried from §46 (each still needs the user's APPROVE): flowview.save_day's 300-minute floor drops half days (fix proposal §46);
refreshing main's copies of the two "as written" track files. Next scoreable day: Mon 28 Dec.

## §48 · 28 Dec — daily research run #25 (scheduled; scoring only, nothing in the app changed)
**Data: FULL session, close copy complete.** Release data-2026-12-28 keeps the close zip only (47.8 MB; the 12:00 / 14:00 / 15:30 / 15:50 copies
were smaller, 22.5 → 45.3 MB). status.json (close#2 16:11): **v0.55.0**, container 86e503, uptime 716 min, prints 1,613,986 (0DTE 1.52 M; 09–15 h
164 K / 275 K / 209 K / 145 K / 220 K / 224 K / 301 K), ES 36,149, SPY 0, OI 0DTE 219/242, chain rows 251 K, flush_error none, token_refreshes 0,
auto_recovered 0. **errors 40 / 20 reconnects, all 07:05 → 07:24 ET pre-open** (broker answered with an HTML error page, "TastytradeError: Couldn't
parse response"); the seed then ran 07:25 → 07:26 (replay 52,252, 1-min backfill 145/182, after-close sweep 116 / 0 new) — no RTH gap, nothing lost.
**Memory: rss 1,046 / peak 1,085 MB, container 1,799 / peak 1,839 of 3,072 MB (60 %), mem_thins 0.** ship_log 28 Dec: 12:00 22.5 MB (1,536 → 1,532) ·
14:00 33.5 (1,613 → 1,603) · 15:30 42.7 (1,707 → 1,698) · 15:50 45.3 (1,742 → 1,718) · close 16:05 47.7 (1,749 → 1,729) · close#2 16:11 47.8
(1,799 → 1,768) — all OK.
State: lean/2026-12-28.json · unusual/2026-12-28_SPX + _ES · **skewbot/2026-12-28.json written** · **flowdays/2026-12-28.json written** (9,226 prints
≥ $10K) · ladderdays/2026-12-28.json. **bb_strad_days.json still ends 23 Dec** (24 + 28 Dec not archived — the after-close archive only happens when
the BB tab is opened; §43 (3)) → 2i(1) rebuilt 28 Dec from the chain, as for 24 Dec. 24 Dec is still not in state/flowdays (half-day save floor,
§46 (1)); for scoring it was rebuilt offline again (flowday_rebuild.py, scratchpad only, not written to trishula-state).
Market (zip spx1m): prev close 7430.93 (24 Dec) · **open 7395.00 (gap −35.9)** · **low 7379.10 at 09:45** · 10:00 7387.8 · 10:30 7405.4 · 11:00 7391.9 ·
12:00 7406.8 · 13:00 7402.6 · 14:00 7410.1 · 15:00 7416.2 · **high 7422.55 at 15:23** · **close 7419.2 (−11.7 vs prev, +24.2 open → close)** — gap-down
open, bought from the 09:45 low, then a slow grind up all day (range 43.5, the smallest full day in the set).
**Screenshots: branch research-screens still 11, 14, 21 Dec only — all scored** → no screenshots.
**SPX BB: only the 2i reads (user OK 21 Dec).** H4/H5/H6/AM-calls and the call log stay dropped.
App code scored = origin/main **v0.55.0** (unchanged since 21 Dec). Scripts / outputs: research/daily/2026-12-28/ (out/). Days: lean 29 (5 Nov –
28 Dec), zips 21 (20 Nov – 28 Dec; 4 + 7 Dec thin, 11 + 22 Dec half, 24 Dec half session).

a) LEAN (single-leg 0DTE, **29 days**, null = 200 time-shifted-flow runs; lean2.py)
   rule  total   days up  trades  all-prints  null p50/p95  pctile   28 Dec
   A    +418.0   14/29      57     −271.6     −75 / +492     90 %     −7.9
   B    −470.1   12/29     318     −135.7    −218 / +348     24 %     −5.0
   D    −174.1   12/29     213     −652.7    −357 / +153     72 %    +25.3
   E    −479.0   14/29     247     −424.5     −65 / +472     12 %    +10.2
   Rule A forward check (set 8 Dec) FAILED 14 Dec — information only: A slips to the 90th pctile, not on the APPROVE list.
   E neighbourhood (29-day totals), X × cooldown 5/7/10/12/15:
     X .10: +55 −65 −122 −547 −160 · .125: −317 −328 −462 −576 −456 · .15: −413 −634 −479 −294 −355 · .175: −674 −768 −418 −395 −532 · .20: −544 −339 −285 −225 −346
   → still one isolated positive cell (X .10 / cool 5, +55) among losing neighbours = spike, not a plateau. Rolling-window lean ≤ 51 trades, nothing.
   M1 money-state flips: 395 @20 · edge vs drift +0.29 / +0.20 / +0.16 at 10/20/30 · 17/29 days + at 20 (28 Dec 14 flips, +0.5) → **NO EDGE**.
   **F2 (M2) 28 Dec: money +1 against a gap of −35.9 → 09:35 → 10:35 +3.2 → RIGHT** (a disagree-with-gap day). Forward **10/16**; 29-day 21/29
     (72 %; agree-with-gap 67 % n 18, disagree 82 % n 11).
   **F3 (N24) 28 Dec: money +1 → 10:35 → 15:50 +14.1 → RIGHT.** Forward **7/12**; 29-day 66 %, mean +28.7 (always-long −8.0).
   N4 morning lean → afternoon 21/29 (28 Dec am +4,525 → pm +11.8, right). N6 +69.4 over 29 (59 %; 28 Dec 13:27 long with the lean +2.6).
   **N33 28 Dec: no trade** (11:00 price −3.1 vs the open, money + → disagree). Forward **3/7, −104.4**.
   **N29 28 Dec: 8 q99 money minutes (10:41 … 15:29) → fade 3/8 right, −5.5 sum (follow side per-day edge +0.7)** → forward **5/11 days**.
   **N37(b) 28 Dec: 10:00 −43.2 vs prev close → long 15:30 → close +0.6 (right).** Forward **9 · 56 % · +0.28** — one more day to the ≥ 10-day verdict.
   Other money rules (still FAIL): N25 fade 36 · edge +2.4 · 9/20 · N26 38 % · N27 56 % · N28 q99 91 · −1.3 · 8/21 · N38 / N39 / N40 ≈ 50 %.
b) DT tab (21 zip days, recomputed offline; edge20 = fw20 − same-day random)
   DT v2 follow 63 sig · edge20 +0.2 · edge30 +1.4 · **10/20** days + (28 Dec 4 sig · −1.0).
   **follow & GEX>0 35 · +1.1 · 6/10 days** (28 Dec 3 · −1.2 → a fourth losing day).
   DT v2 initiation 311 · −0.9 · 8/21 (28 Dec 16 · +0.1) → still negative.
   S1 middle/more 513 · +0.87 · edge30 +2.2 · **11/21** (28 Dec 24 · −0.8) · S1 fewer 334 · +0.6 · 11/21 (28 Dec 18 · +0.6).
   **S6 (default "fewer" since v0.50.1): 146 · edge20 +1.9 · edge30 +4.8 · t20 1.31 · 15/20 zip days** — 28 Dec 1 signal · +9.0 @20 · +16.3 @30; with
     12/16/18 Nov **17 of 23 days**. Already the default.
   S7 more 168 · +1.3 · 12/20 (28 Dec 7 · −0.5). S4 middle 64 · +0.3 · 11/20 (28 Dec 4 · −1.0). S3 ≈ 0. S5 middle 311 · −0.9 · 8/21.
   N18 confluence S1+S6: 100 · −1.05 · 8/20 → still fails.
c) ORDERFLOW
   Extremes (of.py): 28 Dec 6 events, all new highs (10:12, 13:27, 13:44, 14:23, 14:38, 15:23) → follow @30 −6.3 / +3.1 / −4.0 / −1.9 / −4.4 / −11.4
     (the grind-up day kept making highs that did not extend 30 min). WF verdict sess off FADE (0 trades), sess on SIT OUT → 0 trades. WF cumulative
     unchanged: sess off 19 −158.7, **sess on 20 −48.0**. All events: fade 28 / 19, follow 112 / 81 — all negative at 30 min.
   Unusual flags, app code (n16.py; thin baselines out; new positions = session volume vs 09:30 OI), walk-forward, SPX 20 min, edge vs same-day
     same-direction orders, 21 days (day-avg / pooled / days +):
     new dm OFF crosses ON 833 · +0.32 / +0.50 · 14/21 · **drop mid ON (= tab default) 672 · +0.48 / +0.76 · 13/21** (@30 +0.95 / +1.17 · 13/21)
     — **28 Dec 15 flags · −1.17, hit 40 %**. big 1,206 · +0.07 · 8/21 · burst 777 · −0.24 · 11/21 (28 Dec 27 · +0.97) · pay 84 on 15 days ·
     +2.36 / +3.61 · 9/15 (@30 +3.45 / +4.27 · 10/15; 28 Dec 2 · +2.8).
     Tab-default view (of.py, 30 min): new 635 · edge +0.78 · 11/21 days (28 Dec 15 · −1.6).
   Cost baseline (cost2.py, call+put pair, 1DTE 1 ITM at the ask → bid 30 min later): **−0.37 pts/contract (median −0.55)**, n 2,640; 28 Dec −0.20.
   ES 5-min net delta $ vs SPX: 28 Dec −0.09 / +0.09 (77 bars) · all days same-bar +0.11, next bar +0.02 → not predictive.
d) TERRAIN
   (i) **No Dan / VolSignals screenshot for 28 Dec** → nothing to score. The §43 Gamma-sign question still waits for the next shots.
   (ii) H1 — Terrain default (naive · 0DTE+book.35 · VeO .25 · Aggregate), field at spot vs next-60-min range, within-day:
       **rho −0.22 · n 89 · 17 days · within-day shuffle p < 0.001.** **28 Dec −0.54** (6 checkpoints 10–15 h). Per day **12 of 17 negative**.
       28 Dec full 400-config grid (6 checkpoints): family medians **naive −0.71** · signed all −0.63 · single-leg −0.37 · **opening +0.49**;
       expiry sets −0.51…−0.54; weightings −0.46…−0.57; Aggregate −0.54 vs Per-strike −0.51; 67 % of configs negative. Best single configs
       **single-leg · 0DTE+book.35 (or 0+1DTE+book.35) · VeO / OI+Vol · .05 · Aggregate −0.94**. User's on-screen setting (single-leg · 0DTE · OI+Vol
       .05 · Aggregate) **+0.54 (wrong way, 4th recorded day running)**; default −0.54. Sign-source tally: 24 Nov naive · 25 Nov signed/opening ·
       2 Dec opening/single-leg · 16 Dec naive = opening · 17 Dec naive · 21 Dec signed all · 22 Dec naive · 24 Dec signed all = single-leg ·
       **28 Dec naive**.
       **Settings-neighbourhood check (post-hoc, prompted by today; tg_user.py — the user's setting and its book.35 twin on every zip day, H1 method):**
         single-leg · 0DTE · OI+Vol · .05 · Aggregate (user):   pooled within-day rho **+0.13** · shuffle p 0.86 · 6/17 days negative
         single-leg · 0DTE · VeO · .05 · Aggregate:              +0.12 · p 0.84 · 6/17
         single-leg · **0DTE+book.35** · OI+Vol · .05 · Aggregate:  **−0.34** · p 0.002 · 12/17
         single-leg · **0DTE+book.35** · VeO · .05 · Aggregate:     −0.27 · p 0.005 · 12/17
         default (naive · 0DTE+book.35 · VeO .25 · Aggregate):     −0.35 · p < 0.001 · 12/17
       → The user's setting has had no H1 read over 17 days; **adding the long-dated book (.35) is what makes the field work** — the sign source
       matters less than the book. Not walk-forward (the comparison is chosen after seeing today), so a suggestion to test, not a result.
   (iii) H3 max/min lines (app defaults; research/mm/prereg.txt), 19 zip days with a chain:
       Gamma: no touch on 28 Dec → A MAX 7 · 86 % vs null 80 % · B MAX 12 · 75 % vs 74 % · A/B MIN 12 · 67 % vs 64 % → no edge.
       Charm B MIN **49 touches · 55 % vs null 60 %** · 7/18 days (28 Dec 2 touches, 0 reversed vs null 71 %; 1 B MAX touch reversed, null 100 %).
       Delta Change: no touch on 28 Dec (n 1 overall).
e) VOLLAND AS WRITTEN (VA.states → VA.alerts_guide → VA.grade_guide; va_guide.py). **28 Dec = 10th out-of-sample day, full session.**
   Opening straddle 33.35. Guide paradigm: **Sidial at every step (66/66)** → the 10:30 PARADIGM read is Sidial = **no direction, no trade** (as the
   guide says). **DEALER O'CLOCK buy 13:30 at 7413.0 → −2.9 @30 (wrong; +5.5 @60).** No OUT OF BOUNDS (range 43.5 stayed inside the straddle
   bounds). No FADE / BREAK (not BofA).
   **Track (seed 12 Nov – 8 Dec + 9, 11, 14, 15, 16, 17, 21, 22, 24, 28 Dec; 23 days):**
     kind            alerts  days  graded   pts30   right   notes
     PARADIGM            23    23      10   +138.5   9/10   28 Dec Sidial (no trade)
     FADE                13     3      11   +116.7  10/11   BofA days only
     BREAK               14     4      11    −36.3   3/11   hit10 0 / 14
     DEALER O'CLOCK      22    22      22     +5.0  10/22   coin flip
     OUT OF BOUNDS        7     7       6    −12.5   2/6
     PARADIGM trade to its own exit: 10 · ≈ +79 · 6/10 (unchanged).
   Guide paradigm at 10:30 → rest of day: 28 Dec Sidial → +13.8, range 35.2 (below the set's median, consistent with "no trend"). Sidial days so far
     2, 3, 14, 15, 22, 28 Dec: rest-of-day ranges 39.6 / 59.3 / 130.4 / 83.5 / 45.2 / 35.2 — not systematically small. GEX / Anti-GEX direction 7/10.
   **core/data/volland_guide_track.json on this branch = main's copy + 15, 16, 17, 21, 22, 24, 28 Dec rows.** Refreshing main needs APPROVE.
   Secondary — old tuned (VA.alerts): 28 Dec Anti-GEX 26 · Sidial 24 · mixed 16 · **BIAS short 10:35 at 7400.9 → +11.2 @30 (target hit)** · DEALER
     O'CLOCK −2.9. **H7 (fade BIAS) −11.2 today** → OOS 16 trades · −59.6 · 6/16 · H8 / H9 no event (2/5, 1/2). volland_alerts_track.json + 28 Dec.
f) SKEWBOT AS WRITTEN (sb_written.py; averages = SB.base_window(profiles before the day, 15) — **non-provisional**, 15 sessions). 28 Dec 67 steps.
   **28 Dec: bearish 25 → 14/25 right, +33.2 pts30 sum (right on balance, on an up day) · whippy 24 (|30-min move| avg 6.0 — a quiet day: wrong
   for "whippy") · range-bound 16 (|move| avg 4.9 — right) · bullish 1 (+2.3) · no ENTRY.**
   **Track (19 days):**
     rule               n   pts30 avg   right   days
     tilt bullish     340     +1.9      56 %    17
     tilt bearish     298     −1.7      51 %    17      (in its direction: SPX on average still rose after "bearish")
     tilt range-bound 290    |9.6|       —      19
     tilt whippy      123    |12.2|      —      15
     ENTRY long        37     −0.5      45 %    10      (33 graded)
     ENTRY short       45    −11.1      35 %    11      (43 graded)
   Walk-forward vs same-day drift (16 replayed days): bullish +1.66 @30 (drift −0.28; 9/15 days +), bearish −1.85 (drift −3.69; 10/16); range-bound
   next-hour range −1.6 vs the same day, whippy +1.6 — the playbook's way, small. ATM dumping +2.2 @30 (394) vs rising +0.1 (209) → small, no verdict.
   **core/data/skewbot_written_track.json on this branch = main's copy + 15, 16, 17, 21, 22, 24, 28 Dec.** Refresh on main needs APPROVE.
   SKEWBOT AS TAUGHT (v0.51.0 tab default; sb_taught.py): 28 Dec **ENTRY short 10:03 → −14.3 @30** (the open low was the day's low) · **RECROSS short ×4
     → 2/4, +4.6 sum @30** (10:35 +11.2, 11:40 −7.2, 12:10 −2.0, 12:30 +2.6). All days: **RECROSS 60 · +3.9 @30 · 63 % (35/56 graded)** (long 24 ·
     +5.5 · 61 %; short 36 · +2.8 · 64 %); ENTRY 10 · −1.5 · 5/10. fuel vs |30-min move| minus same-day mean −1.0 → "fuel = bigger moves" not seen.
     **core/data/skewbot_taught_track.json on this branch + 28 Dec.** Adding it to main needs APPROVE.
   Secondary — old tuned: S1 states 28 Dec BEAR 4 · +0.8 @30 · RANGE 1 · all: BULL 227 · +1.4 · 56 % · BEAR 81 · −0.4. Flex: F1 76 · −4.4 @30 · 36 %
     (28 Dec 1 · +3.9) · F2 31 · +0.8 (none) → **H10 no event (OOS 4/6 days)** · **H11 (F1) +3.9 today** → OOS ≈ −4.2 per alert over 53.
g) NEW IDEAS (pre-registered in research/daily/2026-12-28/prereg.txt, committed d32be45fc before n74n76.py was written)
   **N74 overnight ES range → RTH range: FAIL** — n 19 · rho +0.45 · perm p 0.025 (passes on its own) **but loses to the naive forecast**: on the 17
     days with a previous full session, rho(ONR) +0.34 vs rho(previous day's range) **+0.55**. Overnight range adds nothing over yesterday's range.
     (Caution: the ES 1-min series shows 150–290-pt overnight ranges around 20–25 Nov that look like a contract-roll / bad-print artefact; ranks
     limit the damage, but the test is weaker than its n.)
   **N75 0DTE ATM IV drift vs usual → 11:00–15:00: FAIL** — 7 trades (rel ≥ +0.005 every time: IV fell LESS than usual → short) · 29 % · −17.1 vs
     always-long +17.1. Exactly backwards on this sample; n < 8 anyway.
   **N76 overnight ES direction agrees with the opening half hour → follow 10:00 → 12:00: PASSES its registered bar, barely** — n 9 · **67 %** ·
     +8.8 vs always-long +6.5. But 17 Dec (+56.7) is most of it: without 17 Dec +2.9 (still > always-long +0.3). 28 Dec: ON −23.8, O30 −7.2 → short
     10:00 → 12:00 = **−19.0** (wrong). The disagree days, following O30, were 3/10 · −31.2 (printed only). → **forward candidate N76**, scored from
     29 Dec on; ≥ 10 forward trades before any verdict.
h) FLOW VIEW — forward scoring (LOCKED 19 Dec, §42; cum_line 15K / band "30-min z" 1.4 / flips 50K; fv.py; 24 Dec offline rebuild included).
   28 Dec = forward day 4: **no flip** (the cum line never left the band in a flip-worthy way).
   **Forward table: counted 0** · ignored 5 · @60 40 % · −1.3 avg. In-sample reference: counted 4 · 2/4 · +24.3; ignored 7 · −10.5. (~20 counted
     needed; 0 after 4 days.)
   (a) Trend-day read: **28 Dec the cum line stayed above 0 from 10:30 to the close (0 crossings), ended +$3.5M → trend-day-up read**; open → close
     **+22.5 (right)** and 10:30 → close **+13.8 (right)**. Forward: **2 one-side days, both right on open → close** (24 Dec flat after 10:30, 28 Dec
     right after 10:30 too) · 2 range reads (2/2).
   (b) Absorption: no 15-min burst |z| ≥ 2 on a quiet tape on 28 Dec → **forward 5 · 2/5 · −2.7** (in-sample 9 · 67 % · +5.7).
i) SPX BB EXCEPTION (user OK 21 Dec) — the two reads only (bb2i.py; 28 Dec rebuilt from the chain because bb_strad_days has no 24 / 28 Dec entry).
   (1) STRADDLE DECAY VS USUAL → AFTERNOON RANGE. **28 Dec (09:30 straddle 32.95): share left minus usual −0.183 / −0.138 / −0.165 / −0.131** at
     10:30 / 11:00 / 11:30 / 12:00 (fast decay) → **range check → 16:00 35.2 / 35.2 / 29.1 / 20.9 (small)** → range ÷ left 1.91 / 2.11 / 2.06 / 1.58.
     **With the in-sample sign** (fast decay → small afternoon). Correlations (n 16, 23 Nov – 28 Dec, half day out): r(range) **+0.20 / +0.34 / +0.38 /
     +0.65**, r(range ÷ left) **−0.25 / −0.13 / −0.17 / −0.14**. Forward 4 full days: 21, 22, 28 Dec agreed, 23 Dec disagreed strongly. Still only
     the 12:00 check resembles the stated baseline (+0.5–0.6); no verdict.
   (2) 10-DELTA SKEW LEAN → DAY DIRECTION. 28 Dec (38 checks): **100 % bullish**, open → close +24.2 → **day read right**; sign at 10:30 / 11:00 / 12:00
     all + → rest +13.8 / +27.3 / +12.4 (right). **Forward (21, 22, 24, 28 Dec): day read 4/4 · 60-min 97 checks · 61 % · +2.2 vs always-long +3.5 ·
     within-day corr −0.24.** In-sample replication unchanged (302 checks · 57 % · day read 5/10). As before: a day-level read, no intraday timing —
     and all four forward days were up days with calls rich, so "day read 4/4" has not yet been tested on a down day.
Verdict: nothing in the app changes. A clean, complete recording of a quiet gap-down-then-grind-up day.
Forward tallies: **F2 10/16 · F3 7/12** · **N33 3/7 (−104.4)** · **N29 5/11 days** · **N37(b) 9 · 56 % · +0.28** (verdict at 10) · H7 6/16 (−59.6) · H8 2/5 ·
H9 1/2 · H10 4/6 · H11 ≈ −4.2/alert · Flow view counted flips 0 (ignored 5) · trend-day read 2/2 · absorption 2/5 · 2i day read 4/4, 2i 60-min
61 % · N64 / N66 candidates (no new calls today) · **N76 new forward candidate**.
New today: N74 fail (beaten by yesterday's range), N75 fail, N76 in-sample pass (thin) → forward.
Leads still alive: Terrain default H1 (p < 0.001, 12/17 days — already the default), S6 fewer (17/23, the default), unusual new dm ON (13/21, the tab
default), Volland FADE on BofA days (10/11) and PARADIGM (9/10 graded @30, 6/10 to its own exit), SkewBot-as-taught RECROSS (63 % over 56),
DT follow & GEX>0 (6/10 days). Nothing new has held ≥ 15 days that is not already a default.
New settings worth testing (no APPROVE needed to look; nothing changes in the app):
(a) **Terrain on screen: switch the expiry set from 0DTE to 0DTE+book.35** if you keep single-leg / OI+Vol / .05 — over 17 days that one change
    moves the field-vs-range read from +0.13 (no read) to −0.34 (p 0.002), level with the default. Or simply use the default view.
(b) N76 (ES overnight agrees with the first half hour → follow 10:00 → 12:00) as a watch-only read for the next 2–3 weeks.
Decisions for the user (each needs APPROVE):
(1) Flow view half-day save (§46 (1)): core/flowview.save_day's 300-minute floor drops every half day; 24 Dec still has no saved replay.
(2) Refresh main's core/data/volland_guide_track.json, volland_alerts_track.json and skewbot_written_track.json from this branch (adds 15, 16, 17,
    21, 22, 24, 28 Dec; data only) and add core/data/skewbot_taught_track.json — same standing request.
(3) bb_strad_days after-close archive (§43 (3)): 24 and 28 Dec are missing from state/bb_strad_days.json (only written when the BB tab is opened);
    the 2i(1) read now depends on chain rebuilds. Recorder pre-open broker errors today (20 reconnects 07:05–07:24, recovered by itself, no data lost)
    — worth a look only if it repeats. Volland OOB on a late start (§44 (3)), Terrain Gamma sign vs Dan (§43 (2)) — still open.

## §49 · 29 Dec — daily research run #26 (scheduled; scoring only, nothing in the app changed)
**Data: NOTHING WAS RECORDED FOR 29 DEC (fourth time, after 10, 18 and 23 Dec).** Checked 16:49–17:05 ET: **no release data-2026-12-29**
(gh api → 404; not even a 12:00 copy), **ship_log ends 28 Dec close#2 16:11 (OK)** — no 29 Dec attempt, not even a FAILED one; **no state/lean,
unusual, skewbot/2026-12-29.json (NOT written), flowdays/2026-12-29.json (NOT written), ladderdays** — trishula-state has no file dated 29 Dec.
Last TRISHULA commit: 28 Dec 16:15 ET (lean 2026-12-28). status.json lives only in the zips → rss / container / prints / mem_log / started for today
cannot be seen; the 28 Dec close copy was healthy (container 1,799 / 3,072 MB, mem_thins 0), so memory is not the suspect.
What happened (inference from commit times only — bb_history.json NOT read, per 8 Dec): the SPX BB app's once-a-minute commits **stop at 04:18 ET
and restart at 08:47 ET (269-min gap)** — the same overnight pattern as 22 Dec (05:18 → 09:51, when TRISHULA came back only at 11:53 after a
container restart). The BB tab was used today (settings 11:06 / 11:07 / 11:17, straddle-days archive 13:36, settings 16:00). So the platform
restarted / slept around 04:18–08:47 ET and **the TRISHULA recorder (own container since 22 Dec) was never loaded again**. main unchanged since
21 Dec (v0.55.0) → no deploy. Same failure class as 10 / 18 / 22 / 23 Dec (§36 / §41 / §44 / §45 decision 1: keep-alive). **6 of the last 15
sessions are lost or half lost (10, 18, 23, 29 none; 11, 22 from midday).**
Market (Yahoo ^GSPC 1-min, the only source; research/daily/2026-12-29/spx1m_yahoo_20261229.csv, ES=F 1-min es1m_yahoo_20261229.csv): prev close
7418.97 · **open 7406.85 (gap −12.1)** · **high 7418.03 at 09:33** · 10:00 7412.2 · 10:30 7404.1 · 11:00 7395.4 · 12:00 7394.6 · 13:00 7390.2 ·
**low 7376.74 at 13:44** · 14:00 7387.2 · 15:00 7388.5 · 15:30 7394.3 · **close 7393.38 (−25.6, −0.34 %; open → close −13.5)**, range 41.3 —
small gap down, filled at 09:33, then a slow slide to 13:44 and a partial recovery into the close. ES overnight (18:00 → 09:29) range 21.0, −10.0.
**Screenshots: branch research-screens still 11, 14, 21 Dec only (all scored)** → no screenshots.
**SPX BB: only the 2i reads (user OK 21 Dec).** H4/H5/H6/AM-calls and the call log stay dropped.
App code = origin/main v0.55.0 (unchanged). Scripts / outputs: research/daily/2026-12-29/ (prereg.txt committed 1ca118204 before n77n79.py
was written; bb2i_archive28.py; out/). Days unchanged: lean 29, zips 21, flow days 12 + 24 Dec offline rebuild.

What could NOT be scored today (no tape, no money, no chain): Lean A/B/D/E + null + neighbourhood, M1, F2, F3, N29, N33, DT v2 / S1–S7,
extremes, unusual flags, cost baseline, ES flow, Terrain (H1/H2/H3; no screenshot), Volland as written (and tuned, H7–H9), SkewBot as written /
as taught (and tuned, H10/H11), Flow view flips / trend read / absorption, 2i(1) for 29 Dec (no straddle), 2i(2) skew lean, N64 / N66.
**Every cumulative figure in those areas stays exactly as in §48.** Consequences:
- Rule A: forward check failed 14 Dec; 90th pctile (29 days) — not on the APPROVE list. S6 "fewer" 15/20 zip days (17/23 incl. Nov) and unusual
  new dm ON 13/21 — unchanged, both already defaults. Terrain default H1 unchanged (rho −0.22, p < 0.001, 12/17 days).
- Volland guide track / SkewBot written + taught tracks: **no 29 Dec rows (none exist)**; branch copies still end 28 Dec (research/2026-12-28,
  carried onto this branch unchanged).
- SkewBot averages: no 29 Dec profile → SB.base_window unchanged for the next recorded day. Unusual cut-offs: no 29 Dec baseline.
- Flow view forward table unchanged: counted 0 · ignored 5 (4 forward days). ~20 counted flips still far away.

a) LEAN — price-only forward items (Yahoo 1-min):
   **N76 forward day 1 (ES overnight agrees with the first half hour → follow 10:00 → 12:00): NO TRADE** — ON = ES 09:29 7469.00 − ES 18:00
     7479.00 = **−10.0**, O30 = 10:00 7412.2 − open 7406.85 = **+5.4** → disagree. (Printed only: following O30 on this disagree day would have been
     long 10:00 → 12:00 = **−17.7**; the disagree-day O30-follow was 3/10 · −31.2 in-sample — the 4th straight loser for that side.)
     ES source today = Yahoo ES=F 1-min instead of the zip's ES (no zip); only the difference 18:00 → 09:29 enters, so the contract basis does not.
     Forward 0 trades.
   **N37(b): retired 22 Dec (§44, forward 4/10, ≈ −24.6 → FAIL)** — information only: 10:00 −6.7 vs prev close → long 15:30 7394.30 → close 7393.38
     = −0.9 (wrong). Note on §48: its line "N37(b) forward 9 · 56 % · +0.28 — verdict at 10" counted only the lean-file days (n38n40.py) and
     was a slip — the §44 verdict (10 forward days incl. 10 + 18 Dec from Yahoo) stands; N37(b) stays retired.
   F2 / F3 / N29 / N33 / M1: need money → not scored (F2 10/16, F3 7/12, N29 5/11 days, N33 3/7 unchanged).
b)–h) Not scored (no zip) — see above.
i) SPX BB EXCEPTION — the two reads only.
   (1) STRADDLE DECAY: **29 Dec cannot be read** (no chain; bb_strad_days holds finished sessions only — it should appear after the next time the BB
     tab archives, and the next run can score it with this run's Yahoo CSV: SPX range check → 16:00 **30.3 · 24.0 · 24.0 · 20.6** at 10:30 / 11:00 /
     11:30 / 12:00). **New today: 28 Dec is now in state/bb_strad_days.json** (app archive, written 29 Dec 13:36 ET) and replaces my §48 chain
     rebuild (bb2i_archive28.py): **09:30 straddle 35.90 (rebuild 32.95)**; share left minus usual **−0.223 / −0.189 / −0.203 / −0.179** (rebuild
     −0.183 / −0.138 / −0.165 / −0.131) → same sign, faster decay than the rebuild said, still a small afternoon (35.1 / 35.1 / 29.1 / 20.9) → with the
     in-sample sign. Correlations (n 16, half day out): **r(range) +0.23 / +0.36 / +0.39 / +0.67 · r(range ÷ left) −0.23 / −0.13 / −0.16 / −0.12**
     (§48: +0.20 / +0.34 / +0.38 / +0.65 · −0.25 / −0.13 / −0.17 / −0.14) — unchanged reading: only the 12:00 check resembles the stated 18-day
     baseline (+0.5–0.6); range ÷ left has turned slightly negative. 24 Dec (half day) is still not in the archive. Forward 4 full days, no verdict.
     Caution: the 09:30 straddle of the chain rebuild was 8 % below the app's own — rebuilt days (24 Dec) are approximate.
   (2) 10-DELTA SKEW LEAN: no chain for 29 Dec → not scored. Forward unchanged: day read 4/4 (all up days) · 60-min 97 checks · 61 % · +2.2 vs
     always-long +3.5. **29 Dec was a down day (open → close −13.5)** — exactly the day that could have tested the read, and it was not recorded.
g) NEW IDEAS (pre-registered in research/daily/2026-12-29/prereg.txt, committed 1ca118204 before the 5-min history was downloaded or n77n79.py
   written). Price-only (no zip today), on history this project has not used for them: Yahoo 5-min ^GSPC + ES=F, 2 Nov – 28 Dec, 38 full sessions
   (27 Nov + 24 Dec half days out); 29 Dec printed separately, not in a verdict.
   **N77 first touch of the previous day's high / low → fade 30 min: FAIL** — n 19 on 17 days (below the 20 needed) · hit 58 % · **mean −2.25** ·
     sum −42.8 (the break side +2.25; always-long on the same windows −13.0). Asymmetric: shorts at PDH 7 · 86 % · +14.6, longs at PDL 12 · 42 % ·
     −12.1 (the November / December sell-offs ran through the prior lows) — post-hoc, not a rule. 29 Dec: long at PDL 13:35 → +5.7.
   **N78 ES overnight high / low as RTH reversal levels → fade 30 min: FAIL** — n 36 on 33 days · **hit 44 % · mean −5.07** · sum −182.5 (always-long
     same windows −6.5). Shorts at ONH 20 · 45 % · +1.3, longs at ONL 16 · 44 % · −13.0. Breaking the overnight low tended to continue. (ES=F
     continuous: basis −9 … +75 across the December roll; the basis is fixed per day from the same contract, so the levels are consistent within a
     day.) 29 Dec: long at ONL 10:10 → +1.8.
   **N79 open outside the previous day's range → trend day (|open→close| / range above the running median): FAIL** — 26 called days · hit 54 %
     (outside 62 % n 13, inside 46 % n 13) · mean Y outside 0.49 vs inside 0.50 · perm p 0.52. An open outside yesterday's range did not make
     a trend day in this sample. 29 Dec: inside, Y 0.33 (below the 0.53 median) — consistent, not counted.
Verdict: nothing in the app changes, and **29 Dec adds no data to any track** — the TRISHULA recorder was not running.
Forward tallies (unchanged unless noted): F2 10/16 · F3 7/12 · N33 3/7 (−104.4) · N29 5/11 days · N37(b) retired (4/10) · H7 6/16 (−59.6) ·
H8 2/5 · H9 1/2 · H10 4/6 · H11 ≈ −4.2/alert · Flow view counted flips 0 (ignored 5) · trend-day read 2/2 · absorption 2/5 · 2i day read 4/4,
2i 60-min 61 % · N64 / N66 candidates (no new calls) · **N76 forward 0 trades (day 1 no trade)**.
New today: N77 fail (too few, negative), N78 fail, N79 fail.
Leads still alive (unchanged): Terrain default H1 (p < 0.001, 12/17 — already the default), S6 fewer (the default), unusual new dm ON (the tab
default), Volland FADE on BofA days (10/11) and PARADIGM (9/10 graded @30, 6/10 to its own exit), SkewBot-as-taught RECROSS (63 % over 56),
DT follow & GEX>0 (6/10 days). Nothing new has held ≥ 15 days that is not already a default.
New settings worth testing (unchanged from §48; nothing changes in the app): (a) Terrain on screen with expiry set 0DTE+book.35 if you keep
single-leg / OI+Vol / .05; (b) N76 as a watch-only read.
Decisions for the user (each needs APPROVE):
(1) **Recorder keep-alive — again the main problem.** 29 Dec lost completely after an overnight platform gap (04:18–08:47 ET) that the SPX BB app
    survived and TRISHULA did not. Open the TRISHULA page before 09:30 ET, or APPROVE a small scheduled page load ≈ 09:00 ET (ops / code change).
    30 Dec and 31 Dec are full sessions; 1 Jan closed.
(2) Refresh main's core/data/volland_guide_track.json, volland_alerts_track.json and skewbot_written_track.json from research/2026-12-28 (= this
    branch; adds 15, 16, 17, 21, 22, 24, 28 Dec; data only) and add core/data/skewbot_taught_track.json — standing request, no 29 Dec rows.
(3) Flow view half-day save (§46 (1)), bb_strad_days after-close archive (§43 (3); 24 Dec still missing, 28 Dec arrived only when the BB tab was
    opened today), Volland OOB on a late start (§44 (3)), Terrain Gamma sign vs Dan (§43 (2), waiting for shots) — all still open.

## §50 · 30 Dec — daily research run #27 (scheduled; scoring only, nothing in the app changed)
**Data: NOTHING WAS RECORDED FOR 30 DEC — the second full session in a row (29 + 30 Dec), fifth lost day since 10 Dec.** Checked 16:49–17:10 ET:
**no release data-2026-12-30** (gh api → 404; no intraday copy either) and still none for 29 Dec; **ship_log still ends 28 Dec close#2 16:11 (OK)**
— no 29 or 30 Dec attempt, not even a FAILED one; trishula-state has **no lean / unusual / skewbot/2026-12-30.json (NOT written) /
flowdays/2026-12-30.json (NOT written) / ladderdays** file dated 29 or 30 Dec. Last TRISHULA commit is still 28 Dec 16:15 ET (lean 2026-12-28).
status.json lives only in the zips → rss / container / prints / mem_log / started cannot be seen (the 28 Dec close copy was healthy).
New today: **the SPX BB app's once-a-minute commits ran without a single gap > 10 min from 29 Dec 16:00 to 30 Dec 16:49** (1,499 commits;
bb_history.json NOT read, per 8 Dec — commit times only), and the BB tab was used (settings 11:19 → 15:47, straddle-days archive 11:35).
So there was **no platform outage today: the TRISHULA recorder simply has not been loaded since the 29 Dec 04:18–08:47 ET gap.** It does not
come back by itself. main unchanged (v0.55.0, 2f43711) → no deploy. **31 Dec (full session) will be lost too unless the TRISHULA page is
opened before 09:30 ET.** 7 of the last 16 sessions are now lost or half lost (10, 18, 23, 29, 30 none; 11, 22 from midday).
Market (Yahoo ^GSPC 1-min, research/daily/2026-12-30/spx1m_yahoo_20261230.csv): prev close 7393.40 · **open 7397.32 (gap +3.9)** · **high 7401.70
at 09:48** · 10:00 7391.1 · 10:30 7382.9 · 11:00 7368.1 · 11:30 7350.6 · 12:00 7349.5 · 13:00 7336.6 · 14:00 7321.2 · **low 7300.64 at 14:42** ·
15:00 7310.3 · 15:30 7321.8 · **close 7331.52 (−61.9, −0.84 %; open → close −65.8)**, range 101.1 — a one-way trend day down from 09:48 to
14:42, then a +31 bounce into the close. The largest down day since the recorder lost its feed, and the first clear trend day that 2i(2)'s day
read, the Flow view trend read and the Volland / SkewBot tracks could have been tested on — none of it was recorded.
**Yahoo served no ES=F intraday bars today** (1-min and 5-min both empty; daily meta only: ES prev 7455 → 7388.25) → N76 cannot be read.
**Screenshots: branch research-screens still 11, 14, 21 Dec only (all scored)** → no screenshots.
**SPX BB: only the 2i reads (user OK 21 Dec).** H4/H5/H6/AM-calls and the call log stay dropped.
App code = origin/main v0.55.0 (unchanged). Scripts / outputs: research/daily/2026-12-30/ (prereg.txt committed 9585c5d6b before the hourly
history was downloaded or n80n82.py written; bb2i_archive29.py; n81_posthoc.py; out/). Days unchanged: lean 29, zips 21, flow days 12 + 24 Dec.

What could NOT be scored today (no tape, no money, no chain): Lean A/B/D/E + null + neighbourhood, M1, F2, F3, N29, N33, DT v2 / S1–S7,
extremes, unusual flags, cost baseline, ES flow, Terrain (H1/H2/H3; no screenshot), Volland as written (and tuned, H7–H9), SkewBot as written /
as taught (and tuned, H10/H11), Flow view flips / trend read / absorption, 2i(2) skew lean, N64 / N66 — and N76 (no ES bars).
**Every cumulative figure in those areas stays exactly as in §48.** Consequences:
- Rule A: forward check failed 14 Dec; 90th pctile (29 days) — not on the APPROVE list. S6 "fewer" 15/20 zip days (17/23 incl. Nov) and unusual
  new dm ON 13/21 — unchanged, both already defaults. Terrain default H1 unchanged (rho −0.22, p < 0.001, 12/17 days).
- Volland guide track / SkewBot written + taught tracks: **no 29 or 30 Dec rows (none exist)**; branch copies still end 28 Dec.
- SkewBot averages: no new profiles → SB.base_window unchanged. Unusual cut-offs: no new baseline.
- Flow view forward table unchanged: counted 0 · ignored 5 (4 forward days). ~20 counted flips still far away.

a) LEAN — price-only items: **N76 day 2: cannot be read** (no ES 1-min/5-min from Yahoo today; O30 = 10:00 7391.1 − open 7397.32 = −6.2).
   Forward still 0 trades. Information only (both retired): N37(b) 10:00 −2.3 vs prev close → long 15:30 → close = +9.7 (right);
   N38 x 0.21 at 15:30 → no trade. F2 / F3 / N29 / N33 / M1 need money → not scored (F2 10/16, F3 7/12, N29 5/11 days, N33 3/7 unchanged).
b)–h) Not scored (no zip) — see above.
i) SPX BB EXCEPTION — the two reads only.
   (1) STRADDLE DECAY: **29 Dec is now in state/bb_strad_days.json** (app archive, written 30 Dec 11:35 ET; 390 minutes) and is scored with the
     29 Dec Yahoo range (bb2i_archive29.py; 28 Dec from the archive as in §49): **09:30 straddle 26.35**; share left 0.588 / 0.577 / 0.516 / 0.444
     vs usual 0.738 / 0.644 / 0.593 / 0.531 → **dev −0.150 / −0.067 / −0.077 / −0.087** (faster decay than usual at every check) · straddle left
     15.50 / 15.20 / 13.60 / 11.70 · range check → 16:00 **30.3 / 24.0 / 24.0 / 20.6** (all below the earlier days' median) → **with the in-sample
     sign at all four checks**. Correlations (n 17, half day out): **r(range) +0.28 / +0.35 / +0.39 / +0.66 · r(range ÷ left) −0.23 / −0.12 / −0.15 /
     −0.11** (§49: +0.23 / +0.36 / +0.39 / +0.67 · −0.23 / −0.13 / −0.16 / −0.12). Forward 5 full days: sign agree 5/5 at 10:30 and 11:00,
     4/5 at 11:30 and 12:00. Same reading: only the 12:00 check matches the 18-day baseline (+0.5–0.6); range ÷ left stays slightly negative.
     **30 Dec cannot be read yet** (not archived; next run): SPX range check → 16:00 **83.3 · 68.6 · 52.8 · 50.8** at 10:30 / 11:00 / 11:30 / 12:00
     (from spx1m_yahoo_20261230.csv) — a wide afternoon; if the archive shows SLOWER-than-usual decay for 30 Dec that is one more agree.
     24 Dec (half day) still not in the archive.
   (2) 10-DELTA SKEW LEAN: no chain for 29 or 30 Dec → not scored. Forward unchanged: day read 4/4 (all up days) · 60-min 97 checks · 61 % ·
     +2.2 vs always-long +3.5. **Both missing days were down days (−13.5 and −65.8 open → close)** — the read is still untested on a down day.
g) NEW IDEAS (pre-registered in research/daily/2026-12-30/prereg.txt, committed 9585c5d6b before the hourly history was downloaded or
   n80n82.py written). Price-only. Purpose: give three ideas that ended TOO FEW / FAIL on 5–25 recorded days a decisive test on ~20× more
   history this project has not used: Yahoo ^GSPC 60-min bars, 3 Jan 2025 – 29 Dec 2026, **492 full sessions** (6 half days dropped; 30 Dec
   printed separately). Times are hourly bar closes (10:30, 14:30, 15:30), so each rule is a coarser cousin of the minute rule, not a re-run.
   **N80 close-location carry (prev day CL ≥ 0.85 → long, ≤ 0.15 → short, open → 10:30): FAIL** — n 153 · hit 48 % · **mean −0.79** (always-long
     same windows +0.49). Both sides negative (long 95 · −0.24, short 58 · −1.69). Confirms N59's "too few" was not a hidden edge.
     30 Dec: CL 0.40 → no trade.
   **N81 14:30 beyond the 09:30–12:30 range → follow to the close: FAIL** — n 183 · hit 44 % · **mean −1.60** (always-long +0.23); up-breaks −1.17,
     down-breaks −2.21. The afternoon break of the morning range tended to give some back into the close. 30 Dec: 14:30 7304.7 < morning low
     7343.8 → short → **−26.8** (the 14:42 low was the turn).
   **N82 intraday momentum (sign prev close → 10:30 → follow 15:30 → close): FAIL** — n 491 · hit 49 % · **mean −0.32** · sign-flip p 0.68
     (2025 −0.04, 2026 −0.60). The published SPY effect is not visible in SPX at this resolution in 2025–26; N36's "the other way" was mostly
     noise. 30 Dec: first hour −9.3 → short 15:30 → close = **−9.4**.
   POST-HOC only (n81_posthoc.py, NOT pre-registered, NOT a finding): fading the N81 break → n 183 · 56 % · +1.60 · **t 1.10** (2025 +2.37,
   2026 +0.47); fading N82 when the first hour is bigger than its running median → n 253 · 56 % · +1.80 · **t 1.91** (2025 +0.64, 2026 +2.62).
   Both weak and fitted after the fact; I would pre-register them only as price-only forward watch items (N83 / N84) if you want them tracked —
   they need no recorder.
Verdict: nothing in the app changes, and **30 Dec adds no data to any track** — the TRISHULA recorder is still not running.
Forward tallies (unchanged unless noted): F2 10/16 · F3 7/12 · N33 3/7 (−104.4) · N29 5/11 days · H7 6/16 (−59.6) · H8 2/5 · H9 1/2 · H10 4/6 ·
H11 ≈ −4.2/alert · Flow view counted flips 0 (ignored 5) · trend-day read 2/2 · absorption 2/5 · 2i day read 4/4, 2i 60-min 61 % ·
**2i(1) forward sign agree 5/5 (10:30, 11:00), 4/5 (11:30, 12:00)** · N64 / N66 candidates (no new calls) · N76 forward 0 trades (day 2 unreadable).
New today: N80 fail, N81 fail, N82 fail (each on 150–490 sessions).
Leads still alive (unchanged): Terrain default H1 (p < 0.001, 12/17 — already the default), S6 fewer (the default), unusual new dm ON (the tab
default), Volland FADE on BofA days (10/11) and PARADIGM (9/10 graded @30, 6/10 to its own exit), SkewBot-as-taught RECROSS (63 % over 56),
DT follow & GEX>0 (6/10 days). Nothing new has held ≥ 15 days that is not already a default.
New settings worth testing (unchanged from §48; nothing changes in the app): (a) Terrain on screen with expiry set 0DTE+book.35 if you keep
single-leg / OI+Vol / .05; (b) N76 as a watch-only read.
Decisions for the user (each needs APPROVE):
(1) **Recorder keep-alive — URGENT.** The recorder has been down since the 29 Dec 04:18 ET platform gap and did not come back on 30 Dec although
    the platform was up all day. **Open the TRISHULA page before 09:30 ET on 31 Dec** (full session; 1 Jan closed), or APPROVE a small scheduled
    page load ≈ 09:00 ET (ops / code change) so this stops depending on someone opening the page.
(2) Refresh main's core/data/volland_guide_track.json, volland_alerts_track.json and skewbot_written_track.json from research/2026-12-28 (= this
    branch; adds 15, 16, 17, 21, 22, 24, 28 Dec; data only) and add core/data/skewbot_taught_track.json — standing request, no new rows.
(3) Flow view half-day save (§46 (1)), bb_strad_days after-close archive (§43 (3); 24 Dec still missing; 29 Dec arrived only when the BB tab was
    opened on 30 Dec), Volland OOB on a late start (§44 (3)), Terrain Gamma sign vs Dan (§43 (2), waiting for shots) — all still open.
(4) Optional: track N83 (fade the 14:30 break of the morning range → close) and N84 (fade 15:30 → close after a bigger-than-usual first hour)
    as price-only forward watch items — say yes and the next run pre-registers them exactly as in n81_posthoc.py.

## §51 · 31 Dec — daily research run #28 (scheduled; scoring only, nothing in the app changed)
**Data: HALF DAY — the recorder came back at 13:33 ET after being down since the 29 Dec 04:18 ET platform gap (29 + 30 Dec lost).**
Release data-2026-12-31 keeps the close zip only (22.4 MB). status.json (close#2 16:11): **v0.55.0**, new container 239450 (28 Dec was 86e503),
uptime 158.5 min, seed 13:33:15 → replay 173,703 prints, 1-min backfill 179/182, after-close sweep 116 / 0 new; **chain snapshots only from
13:33** (156); prints 802,218 (09–12 h 18 K / 29 K / 28 K / 36 K vs 164 K / 275 K / 209 K / 145 K on 28 Dec → the morning is an ≈ 10–25 % replay
sample; 13–15 h 145 K / 196 K / 337 K live); ES 38 K; OI 0DTE 242/242; errors 0, reconnects none, token_refreshes 0, flush_error none.
**Memory: rss 957 / peak 990 MB, container 1,665 / peak 1,711 of 3,072 MB (54 %), mem_thins 0** — memory is not the cause.
ship_log 31 Dec: 14:00 7.6 MB (1,530 → 1,543) · 15:30 17.2 · 15:50 19.9 · close 16:05 22.2 · close#2 16:11 22.4 (1,666 → 1,719) — all OK; no 12:00
copy (not running). **The SPX BB tab was in use from 09:46 ET (settings commits 09:46, 12:09; straddle-days archive 09:55) and the TRISHULA
recorder still only started at 13:33** → confirms that opening the BB page does not wake TRISHULA's own container (since 22 Dec).
State: lean/2026-12-31.json (390 min; morning bars from the replay) · unusual/2026-12-31_SPX + _ES (**thin**, excluded from cut-offs) ·
**skewbot/2026-12-31.json written, "thin": true** (excluded from future averages) · **flowdays/2026-12-31.json written, "thin": true** (7,698 prints
≥ $10K) · **ladderdays/2026-12-31.json NOT written** — core/ladder.save_day needs ≥ 40 five-minute frames and only ≈ 29 exist from 13:34
(same class as the Flow view half-day floor, §46 (1)). **bb_strad_days: 30 Dec archived (31 Dec 09:55 ET); 31 Dec not yet.**
**Bonus: the 31 Dec zip's spx1m and es1m also hold the full 28, 29 and 30 Dec sessions (recorder backfill)** → used below for the price-only
reads of 29 / 30 Dec (2i(1) 30 Dec range, N76). Still no options, flow or chain for 29–30 Dec.
Market (zip spx1m; Yahoo close 7265.61): prev close 7331.44 · **open 7314.37 (gap −17.1)** · **high 7322.60 at 09:30** · 10:00 7299.8 · 10:30 7279.9 ·
11:00 7262.9 · 11:30 7243.9 · 12:00 7245.7 · **low 7217.92 at 12:54** · 13:00 7233.4 · 14:00 7238.8 · 15:00 7252.1 · 15:30 7262.5 · **close 7266.9
(−65.8, −0.90 %; open → close −47.4)**, range 104.7 — a one-way slide from the open to 12:54, then +49 back into the close. **Third down day in a
row (29 Dec −25.6, 30 Dec −61.9, 31 Dec −65.8)** — and the recorder saw only the bounce.
**Screenshots: branch research-screens still 11, 14, 21 Dec only (all scored)** → no screenshots.
**SPX BB: only the 2i reads (user OK 21 Dec).** H4/H5/H6/AM-calls and the call log stay dropped.
App code scored = origin/main **v0.55.0** (2f43711, unchanged since 21 Dec). Scripts / outputs: research/daily/2026-12-31/ (prereg.txt committed
8a3225a2f and pushed before ladder_test.py existed; n87_posthoc.py; n76_fwd.py; out/). Days: lean 30 (5 Nov – 31 Dec), zips 22 (20 Nov – 31 Dec;
4 + 7 Dec thin, 11 + 22 + **31 Dec half**, 24 Dec half session). As for 22 Dec, everything that reads MORNING money on 31 Dec reads a replay
sample — marked "(replay AM)" and NOT added to the forward tallies of morning-money rules.

a) LEAN (single-leg 0DTE, **30 days**, null = 200 time-shifted-flow runs; lean2.py)
   rule  total   days up  trades  all-prints  null p50/p95  pctile   31 Dec (replay AM)
   A    +439.1   15/30      63     −262.6    −131 / +473     94 %    +21.1 (6)
   B    −541.1   12/30     331     −261.7    −191 / +405     22 %    −71.0 (13)
   D    −205.3   12/30     219     −621.8    −441 / +115     76 %    −31.2 (6)
   E    −473.8   15/30     256     −387.9     −64 / +463     14 %     +5.1 (9)
   Rule A forward check (set 8 Dec) FAILED 14 Dec — information only: A back up to the 94th pctile, still not on the APPROVE list (the check
   was "≥ 95th for 5 forward days with ≥ 3 up"; it is not re-opened by one day).
   E neighbourhood (30-day totals), X × cooldown 5/7/10/12/15:
     X .10: +64 −113 −138 −560 −155 · .125: −325 −382 −466 −589 −488 · .15: −411 −685 −474 −307 −380 · .175: −642 −784 −396 −386 −538 · .20: −541 −378 −266 −206 −342
   → still one isolated positive cell (X .10 / cool 5, +64) among losing neighbours = spike, not a plateau. Rolling-window lean ≤ 59 trades, nothing.
   M1 money-state flips: 411 @20 · edge vs drift +0.27 / +0.16 / +0.16 at 10/20/30 · 17/30 days + at 20 (31 Dec 16 flips, −0.9) → **NO EDGE**.
   F2 (M2) 31 Dec (replay AM): money +1 against a gap of −17.1 → 09:35 → 10:35 −29.8 → wrong. **Not counted: forward stays 10/16** (would be 10/17).
   F3 (N24) 31 Dec (replay AM): money +1 → 10:35 → 15:50 −54.0 → wrong. **Not counted: forward stays 7/12** (would be 7/13).
   N4 morning lean → afternoon 21/30 (31 Dec am −159 → pm +16.8, wrong; replay AM). N6 +85.6 over 30 (60 %; 31 Dec 10:32 short with the lean +16.2).
   N33 31 Dec (replay AM): 11:00 −51.4 vs the open, money − → agree → fade long → close +29.5 (right). **Not counted: forward stays 3/7, −104.4**
     (would be 4/8, −74.9).
   **N29 31 Dec: 2 q99 money minutes (13:50, 15:12 — live part of the day) → fade 0/2, per-day edge −6.8 → forward 5/12 days.**
   **N76 (ES overnight agrees with the first half hour → follow 10:00 → 12:00) — now readable for 30 + 31 Dec from the 31 Dec zip's ES / SPX
     backfill (n76_fwd.py):** 29 Dec re-read: ON −9.75, O30 +5.4 → no trade (as §49). **30 Dec: ON +4.0, O30 −6.2 → disagree, no trade**
     (O30-follow would have been +41.6). **31 Dec: ON −20.5, O30 −14.6 → agree → SHORT 10:00 7299.75 → 12:00 7245.72 = +54.0 (right).**
     **Forward 1 trade · 1/1 · +54.0** (≥ 10 forward trades before any verdict).
   N37(b) retired (§44) — information only: 10:00 −31.7 vs prev close → long 15:30 → close +4.5 (right).
   Other money rules (still FAIL): N25 fade 36 · edge +2.4 · 9/20 (31 Dec 3 new lows without divergence, follow +14.4 / +12.7 / +14.5) · N28 q99 93 ·
   −1.1 · 9/22 · N32 ES first hour 19 · 58 % · −5.5.
b) DT tab (22 zip days, recomputed offline; edge20 = fw20 − same-day random; 31 Dec signals before 13:33 come from the replay tape)
   DT v2 follow 66 sig · edge20 +0.2 · edge30 +1.5 · **11/21** days + (31 Dec 3 sig · +1.4).
   **follow & GEX>0 35 · +1.1 · 6/10 days** (31 Dec GEX>0 share 0 → none).
   DT v2 initiation 327 · −0.7 · 9/22 (31 Dec 16 · +2.8) → still negative.
   S1 middle/more 543 · +0.83 · edge30 +2.0 · **12/22** (31 Dec 30 · +0.1) · S1 fewer 358 · +0.6 · 12/22 (31 Dec 24 · +1.5).
   **S6 (default "fewer" since v0.50.1): 151 · edge20 +2.0 · edge30 +4.8 · t20 1.43 · 16/21 zip days** — 31 Dec 5 signals · +5.3 @20 · +4.5 @30;
     with 12/16/18 Nov **18 of 24 days**. Already the default.
   S7 more 186 · +1.3 · 13/21 (31 Dec 18 · +0.9). S4 middle 67 · +0.4 · 12/21 (31 Dec 3 · +1.4). S3 ≈ 0. S5 middle 327 · −0.7 · 9/22.
   N18 confluence S1+S6: 104 · −1.13 · 8/21 (31 Dec −2.9) → still fails.
c) ORDERFLOW
   Extremes (of.py): 31 Dec 7 events, all new lows — follow 10:23 +18.5, 10:39 +9.6, 12:16 +9.4, 12:36 −1.5, 12:54 −12.5 (the day's low);
     fade 11:05 −15.2, 11:24 −8.4 (lean from the replay AM). WF verdict sess off FADE → 2 trades −23.6; sess on SIT OUT → 0.
     **WF cumulative: sess off 21 −182.3 (was 19 −158.7), sess on 20 −48.0.** All events: fade 30 / 19, follow 117 / 86 — all negative at 30 min.
   Unusual flags, app code (n16.py; thin baselines out — 31 Dec's own baseline is thin; new positions = session volume vs 09:30 OI), walk-forward,
     SPX 20 min, edge vs same-day same-direction orders, 22 days (day-avg / pooled / days +):
     new dm OFF crosses ON 891 · +0.32 / +0.49 · 15/22 · **drop mid ON (= tab default) 717 · +0.48 / +0.75 · 14/22** (@30 +0.96 / +1.18 · 14/22)
     — **31 Dec 45 flags · +0.60, hit 53 %**. big 1,213 · +0.24 / +0.07 · 9/22 (31 Dec 7 · +3.8) · burst 806 · −0.30 · 11/22 (31 Dec 29 · −1.5) ·
     pay 86 on 16 days · +2.70 / +3.71 · 10/16 (@30 +3.62 / +4.31 · 11/16; 31 Dec 2 · +7.8).
     Tab-default view (of.py, 30 min): new 679 · edge +0.74 · 12/22 days (31 Dec 44 · +0.1).
   Cost baseline (cost2.py, call+put pair, 1DTE 1 ITM at the ask → bid 30 min later): **−0.36 pts/contract (median −0.55)**, n 2,775; 31 Dec −0.22
     (135, afternoon only).
   ES 5-min net delta $ vs SPX: 31 Dec +0.12 / −0.01 (77 bars) · all days same-bar +0.11, next bar +0.02 → not predictive.
d) TERRAIN
   (i) **No Dan / VolSignals screenshot for 31 Dec** → nothing to score. The §43 Gamma-sign question still waits for the next shots.
   (ii) H1 — Terrain default (naive · 0DTE+book.35 · VeO .25 · Aggregate), field at spot vs next-60-min range, within-day:
       **rho −0.22 · n 91 · 18 days · within-day shuffle p < 0.001** (unchanged). **31 Dec: only 2 checkpoints (14:00, 15:00; chain from 13:33) →
       no read**; the full 400-config grid for 31 Dec is ±1 everywhere on 2 points (tg_today_fam.txt) → **no sign-source winner today**.
       User-setting check (tg_user.py, every zip day): user's single-leg · 0DTE · OI+Vol · .05 · Aggregate **+0.13 · p 0.87 · 7/18 days negative**;
       the same with **0DTE+book.35 −0.34 · p 0.002 · 13/18** (VeO twin −0.27 · p 0.011). Same picture as §48: the long-dated book is what makes it work.
   (iii) H3 max/min lines (app defaults; research/mm/prereg.txt), 20 zip days with a chain (h3score.txt):
       Gamma: no touch on 31 Dec → unchanged (A MAX 7 · 86 % vs 80 % · B MAX 12 · 75 % vs 74 % · MIN 12 · 67 % vs 64 % → no edge).
       Charm B MIN **50 touches · 54 % vs null 61 %** · 7/19 days (31 Dec 1 touch, not reversed). Delta Change: no touch (n 1 overall).
e) VOLLAND AS WRITTEN (VA.states → VA.alerts_guide → VA.grade_guide; va_guide.py). **31 Dec = late start: first state 13:35 (m 815)**, so the
   guide's 10:30 alerts fire at the first step. Guide paradigm (29 steps) Anti-GEX 14 · GEX 9 · BofA 3 · Sidial 3. "Opening" straddle 74.0 — taken
   from the first snapshot at 13:33, not 09:30 (the §44 (3) late-start problem; the 09:30 straddle was ≈ 34) → OUT OF BOUNDS bounds are wrong on
   such days. **PARADIGM sell 13:35 (Anti-GEX) at 7241.8 → +0.7 @30 (right), to its own exit (close) −25.1.** **DEALER O'CLOCK buy 13:35** (also
   fired at the first step) **−0.7 @30**. No OOB, no FADE / BREAK (not BofA at 10:30).
   **Track (seed 12 Nov – 8 Dec + 9, 11, 14, 15, 16, 17, 21, 22, 24, 28, 31 Dec; 24 days):**
     kind            alerts  days  graded   pts30   right   notes
     PARADIGM            24    24      11   +139.2  10/11   31 Dec late start (13:35) +0.7; without it 9/10
     FADE                13     3      11   +116.7  10/11   BofA days only
     BREAK               14     4      11    −36.3   3/11   hit10 0 / 14
     DEALER O'CLOCK      23    23      23     +4.3  10/23   coin flip
     OUT OF BOUNDS        7     7       6    −12.5   2/6
     PARADIGM trade to its own exit: 11 · ≈ +54 · 6/11 (31 Dec −25.1; on-time 10:30 trades unchanged 10 · ≈ +79 · 6/10).
   Guide paradigm → rest of day: 31 Dec Anti-GEX at 13:35 → +25.1 (against; late start, not a 10:30 read → GEX / Anti-GEX direction stays 7/10).
   **core/data/volland_guide_track.json on this branch = main's copy + 15, 16, 17, 21, 22, 24, 28, 31 Dec rows.** Refreshing main needs APPROVE.
   Secondary — old tuned (VA.alerts): 31 Dec mixed 12 · BofA 9 · Anti-GEX 8 · **BIAS short 13:45 at 7236.7 → −4.9 @30 · BIAS short 15:40 → −3.4** ·
     FADE long 14:00 +1.0, 14:05 +2.2, FADE short 14:50 −20.5 · DEALER O'CLOCK −0.7. **H7 (fade BIAS) +4.9 / +3.4 today → OOS 18 trades · −51.3 ·
     8/18** · H8 no event (2/5) · **H9 (FADE) 2/3 today → 3/5**. volland_alerts_track.json + 31 Dec (late-start day, flagged here).
f) SKEWBOT AS WRITTEN (sb_written.py; averages = SB.base_window(profiles before the day, 15) — **non-provisional**, 15 sessions). 31 Dec 67 steps,
   **43 empty (no chain before 13:33)**: **bearish 6 → 2/6 right, −23.0 pts30 sum (wrong — the afternoon bounced)** · **whippy 18 (|30-min move| avg
   5.9 — a calm afternoon: wrong for "whippy")** · no ENTRY.
   **Track (20 days):**
     rule               n   pts30 avg   right   days
     tilt bullish     340     +1.9      56 %    17
     tilt bearish     304     −1.7      50 %    18      (in its direction: SPX on average still rose after "bearish")
     tilt range-bound 290    |9.6|       —      19
     tilt whippy      141    |11.4|      —      16
     ENTRY long        37     −0.5      45 %    10      (33 graded)
     ENTRY short       45    −11.1      35 %    11      (43 graded)
   Walk-forward vs same-day drift (17 replayed days): bullish +1.66 @30 (drift −0.28; 9/15 days +), bearish −1.89 (drift −3.56; 10/17); range-bound
   next-hour range −1.6 vs the same day, whippy +0.9 — the playbook's way, small. ATM dumping +2.3 @30 (398) vs rising +0.2 (213) → small, no verdict.
   **core/data/skewbot_written_track.json on this branch = main's copy + 15, 16, 17, 21, 22, 24, 28, 31 Dec.** Refresh on main needs APPROVE.
   SKEWBOT AS TAUGHT (sb_taught.py): **31 Dec no marks** — the put / call walls come from the 09:30–09:40 chain, which did not exist today.
     Track unchanged: **RECROSS 60 · +3.9 @30 · 63 % (35/56)**; ENTRY 10 · −1.5 · 5/10. skewbot_taught_track.json: no 31 Dec rows.
   Secondary — old tuned: S1 states 31 Dec BEAR 2 · −0.2 @30 · all: BULL 227 · +1.4 · 56 % · BEAR 83 · −0.4. Flex: F1 78 · −4.4 @30 · 35 %
     (31 Dec 2 · −2.8) · F2 31 · +0.8 (none) → **H10 no event (OOS 4/6 days)** · **H11 (F1) −2.8 today** → OOS ≈ −4.1 per alert over 55.
g) NEW IDEAS (pre-registered in research/daily/2026-12-31/prereg.txt, committed 8a3225a2f and pushed before ladder_test.py was written).
   Subject: the v0.55.0 OrderFlow > Ladder engine (core/ladder.py), never scored before. Frames = the app's own saved replays (seed
   ladder_days.parquet 12 days + state ladderdays 22, 24, 28 Dec) and, for zip days without one, LD.frame rebuilt from the zip chain (24 Nov,
   11, 21, 31 Dec); levels = LD.build (the app's hysteresis); naive sign registered. 19 days.
   **N85 King magnet (|King − S| ≥ 5 at 11:00 … 15:00 → toward the King, 60 min): FAIL** — n 60 · hit 57 % · **mean −1.52** · sum −91.3 vs
     always-long same windows +4.82 · sign-flip p 0.65 · 8/18 days. Toward a King above +3.7 (27), toward a King below −5.8 (33): mostly the
     market's drift, not a magnet. (single-leg / all-prints frames, printed only: +4.95 / +3.44 vs always-long +5.93 / +3.91 — also below drift.)
     31 Dec 14:00 King 11 above → +13.3.
   **N86 first touch of Ceiling / Floor → fade 30 min: FAIL** — n 31 · hit 45 % · **mean −2.34** (Ceiling shorts −4.0 n 17, Floor longs −0.4 n 14).
     31 Dec 14:54 Ceiling 7250 touched → short → −11.4.
   **N87 net gamma at spot (gamma_at < 0) → bigger next-60-min range: PASSES** — 168 checks · 19 days · y (next-hour range ÷ that day's median)
     **negative γ 1.19 (n 59) vs positive γ 1.06 (n 109) · diff +0.14 · within-day shuffle p 0.007**.
     POST-HOC robustness (n87_posthoc.py, not registered): dividing also by the time-of-day median → diff +0.18, p < 0.001 (not a time-of-day
     artefact); on the 8 days that had both signs the effect is positive on **8 of 8**; leave-one-day-out diff +0.08 … +0.16. Weak spots: 11 of the
     19 days sat on one side all day (no within-day contrast), and the single-leg sign (15 saved days) shows nothing (−0.05, p 0.93) — so this is a
     naive-sign result, the tab default. 31 Dec: 3 checks, all negative γ (14:30 / 15:00 / 15:30 → ranges 15 / 29 / 23).
     → **forward candidate N87**: the Ladder's colour at spot as a "next hour wider / narrower" read; scored forward from the next recorded day,
     ≥ 10 forward days with both signs before any verdict. Nothing changes in the app.
h) FLOW VIEW — forward scoring (LOCKED 19 Dec, §42; cum_line 15K / band "30-min z" 1.4 / flips 50K; fv.py; 24 Dec offline rebuild included).
   31 Dec = forward day 5 (thin, saved day from 13:33 + replay): **one flip, 13:49 short at 7234.6, ignored (inside the band) → −8.1 @30, −7.5 @60.**
   **Forward table: counted 0** · ignored 6 · @60 33 % · −2.4 avg. In-sample reference: counted 4 · 2/4 · +24.3; ignored 7 · −10.5. (~20 counted
     needed; 0 after 5 days — the counted kind has not fired once since 17 Dec.)
   (a) Trend-day read: **31 Dec cum line crossed 0 seven times after 10:30 (ended +$4.1M) → range read; but open → close −49.2** (the trend was all
     before 12:54) → wrong, on a thin day. Forward: **one-side days 2/2** (24, 28 Dec) · **range reads 2/3** (21, 22 Dec right; 31 Dec wrong — both
     22 and 31 Dec thin).
   (b) Absorption: 31 Dec 4 bursts on a quiet tape — 11:41 short +19.4, 12:55 long +14.7 (both from the replay flow), 13:26 short −13.1, 13:46
     short −3.1 → **forward 9 · 4/9 · +0.5** (in-sample 9 · 67 % · +5.7). Fading the burst has not carried forward.
i) SPX BB EXCEPTION (user OK 21 Dec) — the two reads only (bb2i.py; 29 + 30 Dec SPX from the 31 Dec zip backfill; 23 Dec from the saved Yahoo CSV).
   (1) STRADDLE DECAY VS USUAL → AFTERNOON RANGE.
     **30 Dec (app archive, 09:30 straddle 24.65; 16.90 left at 10:30): share left minus usual −0.053 / +0.170 / +0.177 / +0.179** at 10:30 / 11:00 / 11:30 /
     12:00 → range check → 16:00 **83.3 / 68.6 / 52.8 / 50.8 (wide)** → **with the in-sample sign at 11:00, 11:30, 12:00; against at 10:30** (the
     straddle decayed fast in the first hour, then re-priced as the slide began).
     **31 Dec — PROVISIONAL rebuild** (not archived yet; chain only from 13:33, so 09:30 → 13:33 straddle from the 1-min backfill TRADE closes, as
     for 22 Dec): 09:30 straddle 34.40, dev **+0.269 / +0.259 / +0.298 / +0.253** (slow decay — the selloff kept the straddle rich) → range 66.3 /
     49.9 / 49.9 / 49.9 → with the sign at 10:30, 11:30, 12:00; against at 11:00 (49.9 just below the earlier days' median). The next run
     replaces it with the app's archive.
     Correlations (n 19 = 23 Nov – 31 Dec, 24 Dec half day out, 31 Dec provisional): **r(range) +0.22 / +0.23 / +0.23 / +0.55 · r(range ÷ left)
     −0.15 / −0.00 / −0.09 / +0.02** (§50, n 17: +0.28 / +0.35 / +0.39 / +0.66). The 30 Dec 10:30 miss pulled the early checks down; **only the
     12:00 check still resembles the stated 18-day baseline (+0.5–0.6)**; range ÷ left ≈ 0.
     Forward sign agree, archive days only (21, 22, 23, 28, 29, 30 Dec): **10:30 5/6 · 11:00 6/6 · 11:30 5/6 · 12:00 5/6** (with the provisional
     31 Dec: 6/7 at every check).
   (2) 10-DELTA SKEW LEAN → DAY DIRECTION: **31 Dec not scored** — the chain starts at 13:33 (fewer than the 15 ten-minute checks the read needs,
     and no morning). Forward unchanged: day read 4/4 (all up days) · 60-min 97 checks · 61 % · +2.2 vs always-long +3.5. **The three missing or
     unreadable days (29, 30, 31 Dec) were all down days** — the read is still untested on a down day.
Verdict: nothing in the app changes. A half-recorded day (from 13:33) at the end of a three-day slide; the morning reads are replay samples.
Forward tallies: F2 10/16 · F3 7/12 · N33 3/7 (−104.4) · **N29 5/12 days** · H7 **8/18 (−51.3)** · H8 2/5 · **H9 3/5** · H10 4/6 · H11 ≈ −4.1/alert ·
Flow view counted flips 0 (ignored 6) · trend-day read: one-side 2/2, range **2/3** · absorption **4/9** · 2i day read 4/4, 2i 60-min 61 % ·
**2i(1) forward sign agree 5/6 · 6/6 · 5/6 · 5/6 (archive days)** · N64 / N66 candidates (no new calls) · **N76 forward 1 trade · 1/1 · +54.0** ·
**N87 new forward candidate**.
New today: N85 fail, N86 fail, **N87 in-sample pass (p 0.007, 8/8 mixed days) → forward**.
Leads still alive: Terrain default H1 (p < 0.001 — already the default), S6 fewer (16/21 zip days, 18/24 with Nov — the default), unusual new dm ON
(14/22, the tab default), Volland FADE on BofA days (10/11) and PARADIGM (9/10 on-time graded @30, 6/10 to its own exit), SkewBot-as-taught
RECROSS (63 % over 56), DT follow & GEX>0 (6/10 days), N76 (1/1 forward), N87 (new). **Nothing new has held ≥ 15 days that is not already a default.**
New settings worth testing (nothing changes in the app):
(a) Terrain on screen with expiry set **0DTE+book.35** if you keep single-leg / OI+Vol / .05 (18 days: +0.13 → −0.34, p 0.002) — unchanged advice.
(b) **Ladder (OrderFlow > Ladder), naive sign: read the colour at spot as "next hour wider (negative γ) / narrower (positive γ)"** — N87, watch-only;
    do NOT read the King as a magnet or the Ceiling / Floor as fade levels (N85 / N86 failed).
(c) N76 as a watch-only read (ES overnight and the first half hour agree → follow to 12:00).
Decisions for the user (each needs APPROVE):
(1) **Recorder keep-alive — still the main problem.** 29 + 30 Dec lost and 31 Dec half lost; the recorder came back only at 13:33 although the SPX
    BB tab was open from 09:46. **8 of the last 17 sessions are lost or half lost (10, 18, 23, 29, 30 none; 11, 22, 31 from midday).** APPROVE a small
    scheduled page load of the TRISHULA page ≈ 09:00 ET (ops / code change), or open the TRISHULA page (not just the BB tab) before 09:30 ET.
    Next session: Fri 2 Jan 2027 (1 Jan closed).
(2) Refresh main's core/data/volland_guide_track.json, volland_alerts_track.json and skewbot_written_track.json from this branch (adds 15, 16, 17,
    21, 22, 24, 28, 31 Dec; data only) and add core/data/skewbot_taught_track.json — standing request.
(3) Half-day saves: **ladderdays needs ≥ 40 frames and flowdays a 300-minute floor (§46 (1))** — both drop or thin a late-start day; a lower floor
    for a day the recorder joined late would keep the afternoon. bb_strad_days after-close archive (§43 (3)), Volland OOB / opening straddle on a
    late start (§44 (3); 31 Dec used the 13:33 straddle 74 as "opening"), Terrain Gamma sign vs Dan (§43 (2), waiting for shots) — all still open.
(4) Optional (from §50): track N83 / N84 as price-only forward watch items — still waiting for a yes.

## §52 · 1 Jan 2027 — daily research run #29 (scheduled; market holiday — nothing to score, nothing in the app changed)
**No session: New Year's Day, US cash and options markets closed.** Checked: no release data-2027-01-01 (newest data-2026-12-31, scored in §51);
trishula-state has no 1 Jan lean / unusual / skewbot / flowdays file (expected); origin/main unchanged at **v0.55.0** (21 Dec).
**Screenshots: branch research-screens still 11, 14, 21 Dec only — all scored** → no screenshots.
All cumulative tables (Lean A/B/D/E, F2/F3, N29/N33/N37, DT v2 + S1–S7, extremes, unusual flags, cost baseline, Terrain H1–H3, Volland as
written, SkewBot as written, Flow view forward, 2i reads) stand exactly as in §51; no track file appended. No new ideas pre-registered or tested
today: there is no new raw data to test them on.
Open items carried from §51 (each still needs the user's APPROVE): (1) recorder keep-alive: 8 of the last 17 sessions lost or half lost; open the
TRISHULA page before 09:30 ET on Fri 2 Jan; (2) refresh main's Volland / SkewBot track files from the research branch; (3) half-day save floors
(flowdays 300 min, ladderdays 40 frames); (4) N83 / N84 price-only watch, still waiting for a yes. Next scoreable day: Fri 2 Jan 2027.
