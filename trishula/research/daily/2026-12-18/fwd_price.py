"""18 Dec price-only items from Yahoo ^GSPC 1-min bars (spx1m_yahoo_20261218.csv, fetched with the Yahoo chart tool this run;
bar labelled by its start minute ET, close(t) = close of bar t, as the lean scripts). No lean file / zip exists for 18 Dec."""
import csv
B = {r['et']: {k: float(r[k]) for k in ('open', 'high', 'low', 'close')} for r in csv.DictReader(open('spx1m_yahoo_20261218.csv'))}
c = lambda t: B[t]['close']
prev_close = 7196.60                     # 17 Dec official close (Yahoo previousClose; lean 17 Dec close 7196.60)
pre = [v for t, v in B.items() if t < '15:30']
hi, lo = max(v['high'] for v in B.values()), min(v['low'] for v in B.values())
c_close = c('15:59')
print(f"open {B['09:30']['open']:.2f} (gap {B['09:30']['open'] - prev_close:+.1f}) · high {hi:.2f} · low {lo:.2f} · range {hi - lo:.1f} · close(15:59 bar) {c_close:.2f} ({c_close - prev_close:+.1f})")
for t in ('09:31', '10:00', '10:30', '11:00', '12:00', '13:00', '14:00', '15:00', '15:30', '15:50'): print(t, c(t))
print('high at', max(B, key=lambda t: B[t]['high']), '· low at', min(B, key=lambda t: B[t]['low']))
m = c('10:00') - prev_close; side = -1 if m > 0 else 1
print(f"N37(b): prev close->10:00 {m:+.1f} -> {'LONG' if side > 0 else 'SHORT'} 15:30 {c('15:30'):.2f} -> close {c_close:.2f}: {side * (c_close - c('15:30')):+.1f}")
h2, l2 = max(v['high'] for v in pre), min(v['low'] for v in pre); x = (c('15:30') - l2) / (h2 - l2)
s38 = 1 if x <= .15 else (-1 if x >= .85 else 0)
print(f"N38: x = {x:.3f} -> {s38:+d} : {s38 * (c_close - c('15:30')):+.1f} (control always long {c_close - c('15:30'):+.1f})")
print(f"N59 (seen): 17 Dec x = (7196.60-7055.47)/(7198.5-7055.47) = {(7196.60-7055.47)/(7198.5-7055.47):.2f} -> LONG 09:31->10:30 = {c('10:30') - c('09:31') - .5:+.1f}")
orh = max(B[t]['high'] for t in B if t <= '09:44'); orl = min(B[t]['low'] for t in B if t <= '09:44')
for t in sorted(B):
    if '09:45' <= t <= '11:59' and (c(t) > orh or c(t) < orl):
        s = 1 if c(t) > orh else -1; h, mi = int(t[:2]), int(t[3:]) + 60; tx = f"{h + mi // 60:02d}:{mi % 60:02d}"
        print(f"N61 (seen): OR {orl:.2f}-{orh:.2f}, first break {t} side {s:+d} -> 60 min {s * (c(tx) - c(t)) - .5:+.1f}"); break
