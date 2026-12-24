import json, sys, pandas as pd
track, rows, day = sys.argv[1:4]
t = json.load(open(track)); r = json.load(open(rows)); r = r['rows'] if isinstance(r, dict) else r
have = {x['day'] for x in t['rows']}
new = [x for x in r if x['day'] == day]
if day in have: print('already has', day)
else: t['rows'] += new; json.dump(t, open(track, 'w'), separators=(',', ':')); print('appended', len(new), 'rows for', day)
T = pd.DataFrame(t['rows']); g = T.groupby('rule' if 'rule' in T else 'kind')
cols = [c for c in ('n', 'n30', 'pts30', 'win30', 'target', 'stop', 'hit10') if c in T]
S = g[cols].sum(); S['days'] = g.day.nunique(); print(S.round(1).to_string()); print('days in track', T.day.nunique(), T.day.min(), T.day.max())
