import sys, json, glob, os
S = os.environ.get('TRS', '/tmp/claude-0/-home-claude-trishula/d15aef0f-9547-5560-b56a-2a4758d12985/scratchpad')
sys.path.insert(0, S + '/app/trishula')          # app code at origin/main (v0.55.0)
import numpy as np, pandas as pd
from core import lean as LN
def days():
    out = []
    for f in sorted(glob.glob(S + '/state/state/lean/*.json')):
        d = LN.trim(json.load(open(f)))
        if LN.rth_minutes(d) > 0: out.append(d)
    return out
E = dict(bar=1, flow="0DTE", src="bar", win=20, mode="band", X=0.15, conf=True, cool=10, skip=0, hold=True)
ZIPS = {
        '2026-11-20': 'z_20261120_close', '2026-11-23': 'z_20261123_1400', '2026-11-24': 'z_20261124_close',
        '2026-11-25': 'z_20261125_1400', '2026-11-30': 'z_20261130_1530', '2026-12-01': 'z_20261201_close',
        '2026-12-02': 'z_20261202_close', '2026-12-03': 'z_20261203_close',
        '2026-12-04': 'z_20261204_close', '2026-12-07': 'z_20261207_close',
        '2026-12-08': 'z_20261208_close', '2026-12-09': 'z_20261209_close',
        '2026-12-11': 'z_20261211_close', '2026-12-14': 'z_20261214_close', '2026-12-15': 'z_20261215_close', '2026-12-16': 'z_20261216_close', '2026-12-17': 'z_20261217_close', '2026-12-21': 'z_20261221_close', '2026-12-22': 'z_20261222_close', '2026-12-24': 'z_20261224_close', '2026-12-28': 'z_20261228_close', '2026-12-31': 'z_20261231_close'}   # 11 Dec = app started 12:34 ET: morning prints from replay (~25 % of normal), chain/quotes from 12:34 only. 4 Dec AND 7 Dec = thin close copy (restart 15:58, replay ~12 % of prints, chain from 15:58). 22 Dec = app started 11:53 ET (container restart, cause unknown): morning prints from replay (~13 % of normal 09:30-11:53), chain/quotes from 11:54 only. 31 Dec = recorder first loaded 13:33 ET after the 29-30 Dec outage: morning prints from replay, chain/quotes from 13:34 only
