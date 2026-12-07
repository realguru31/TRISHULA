# Merge the sampled archive (bbarch.py) with the live bb_history: union of rows per day keyed by timestamp (fixes the 7 Dec
# straddle series, whose longest sampled copy ended 05:34 because the rolling window had dropped the RTH part).
import json,sys
A=json.load(open(sys.argv[1])); L=json.load(open(sys.argv[2]))
for part in ('series','strad'):
    for k,v in L.get(part,{}).items():
        rows={r[0]:r for r in A[part].get(k,[])}; rows.update({r[0]:r for r in v}); A[part][k]=[rows[t] for t in sorted(rows)]
json.dump(A,open(sys.argv[3],'w'))
