"""10 Dec price-only forward items from Yahoo ^GSPC 1-min / 5-min bars (fetched through the Yahoo chart tool in this run;
the workspace cannot reach Yahoo directly, so the bar values are typed in here). Bar = labelled by its start minute (ET),
close(t) = close of the bar labelled t, as in the lean-file scripts."""
prev_close = 7258.07                 # 9 Dec close (Yahoo; lean file 7258.07)
open_ = 7206.08                      # 09:30 bar open
c1000, c1400, c1530, c1550 = 7226.20, 7076.41, 7066.82, 7064.51
c_close = 7045.79                    # close of the 15:59 bar (5-min 15:55 bar close); official 7046.57
hi_pre1530, lo_pre1530 = 7266.13, 7052.82     # 09:30..15:29 (5-min bars; low in the 15:25 bar)
hi_am, lo_am = 7266.13, 7104.60      # 09:30..11:59
r1_hi, r1_lo = 7266.13, 7146.03      # 09:30..10:29
# N37(b): fade prev close -> 10:00 into 15:30 -> close
m = c1000 - prev_close; side = -1 if m > 0 else 1
print(f"N37(b): prev close->10:00 {m:+.1f} -> {'LONG' if side > 0 else 'SHORT'} 15:30 {c1530} -> close {c_close}: {side * (c_close - c1530):+.1f}")
x = (c1530 - lo_pre1530) / (hi_pre1530 - lo_pre1530)
s38 = 1 if x <= .15 else (-1 if x >= .85 else 0)
print(f"N38: x = {x:.3f} -> {['no trade', 'LONG', 'SHORT'][s38 if s38 >= 0 else 2]} : {s38 * (c_close - c1530):+.1f}  (control always long {c_close - c1530:+.1f})")
s43 = 1 if c1400 > hi_am else (-1 if c1400 < lo_am else 0)
print(f"N43 (seen, not counted): 14:00 {c1400} vs AM range {lo_am}-{hi_am} -> side {s43}: {s43 * (c1550 - c1400):+.1f}")
print(f"N41 (seen, not counted): R1 = {r1_hi - r1_lo:.1f} (quiet only if < 0.75 x median ~ 60 -> not quiet)")
print(f"gap {open_ - prev_close:+.1f} · day {c_close - prev_close:+.1f} · range {7266.13 - 7038.67:.1f}")
