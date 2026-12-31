"""N76 forward (prereg 28 Dec): ES overnight (18:00 prev -> 09:29) agrees in sign with SPX 09:30 open -> 10:00 -> follow 10:00 -> 12:00.
31 Dec run: ES 1-min and SPX 1-min from the 31 Dec zip, which also holds 28-30 Dec (recorder backfill) -> 29, 30 (re-read) and 31 Dec.
usage: python3 -I n76_fwd.py <zip dir>"""
import sys, pandas as pd, numpy as np
Z = sys.argv[1]; ET = 'America/New_York'
def load(f):
    d = pd.read_parquet(f'{Z}/{f}'); d.index = pd.to_datetime(d.ts_ms, unit='ms', utc=True).dt.tz_convert(ET).dt.tz_localize(None); return d.sort_index()
ES, SP = load('es1m.parquet'), load('spx1m.parquet')
def at(s, t): x = s[s.index <= pd.Timestamp(t)]; return float(x.close.iloc[-1])
for prev, day in (('2026-12-28', '2026-12-29'), ('2026-12-29', '2026-12-30'), ('2026-12-30', '2026-12-31')):
    e18 = float(ES[ES.index >= pd.Timestamp(prev + ' 18:00')].close.iloc[0]); e929 = at(ES, day + ' 09:29')
    on = e929 - e18; op = float(SP.loc[pd.Timestamp(day + ' 09:30')].open); c10 = at(SP, day + ' 10:00'); c12 = at(SP, day + ' 12:00')
    o30 = c10 - op; agree = np.sign(on) == np.sign(o30)
    print(f"{day}: ES 18:00 {e18:.2f} -> 09:29 {e929:.2f} ON {on:+.2f} | SPX open {op:.2f} 10:00 {c10:.2f} O30 {o30:+.2f} | "
          + (f"AGREE -> {'long' if o30 > 0 else 'short'} 10:00->12:00 = {np.sign(o30) * (c12 - c10):+.2f}" if agree else f"disagree -> no trade (O30-follow would be {np.sign(o30) * (c12 - c10):+.2f})"))
