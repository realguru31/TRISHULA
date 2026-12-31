#!/bin/bash
# sequential queue of the daily scoring scripts; outputs in out/
export TRS=/tmp/claude-0/-home-claude-trishula/d15aef0f-9547-5560-b56a-2a4758d12985/scratchpad
S=$TRS
for job in "money.py ." "n24n25.py ." "n26n28.py ." "n30n32.py ." "n34n36.py ." "n38n40.py ." "n62n64.py ." "n65n67.py ." "dt.py ." "dtsum.py $S" "n18.py $S" "of.py ." "n16.py ." "cost2.py ." "va_guide.py . $S/out/va_guide.json" "va_replay.py . $S/out/va_replay.json" "sb_written.py . $S/out/sb_written.json" "sb_taught.py . $S/out/sb_taught.json" "sk_tilt.py ." "fv.py $S"; do
  f=${job%% *}; echo "[$(date +%T)] start $job" >> out/_queue.log
  timeout 3000 python3 $job > out/${f%.py}.txt 2>&1; echo "[$(date +%T)] done $f rc=$?" >> out/_queue.log
done
