#!/bin/bash
# terrain queue: H1 default all days, today's full grid, user setting all days, H3 all zip days
export TRS=/tmp/claude-0/-home-claude-trishula/d15aef0f-9547-5560-b56a-2a4758d12985/scratchpad; S=$TRS; W=$S/work
L=out/_queue2.log
echo "[$(date +%T)] tg default" >> $L; TG_DEFONLY=1 TG_OUT=tg_def.pkl python3 tg.py . > out/tg_def_run.txt 2>&1; python3 tg_default.py $W/tg_def.pkl > out/tg_default.txt 2>&1
echo "[$(date +%T)] tg today grid" >> $L; TG_DAYS=2026-12-31 TG_OUT=tg_today.pkl python3 tg.py . > out/tg_today_run.txt 2>&1; python3 tg_today_fam.py $W/tg_today.pkl > out/tg_today_fam.txt 2>&1
echo "[$(date +%T)] tg user" >> $L; TG_OUT=tg_user.pkl python3 tg_user.py . > out/tg_user_run.txt 2>&1; python3 tg_user_score.py $W/tg_user.pkl > out/tg_user_score.txt 2>&1
ARGS=$(python3 -c "
import sys; sys.path.insert(0,'.'); import os; os.environ['TRS']='$S'
from common import ZIPS; print(' '.join(f'{d}={z}' for d,z in ZIPS.items()))")
cd $W
for G in Gamma "Delta Change" Charm; do echo "[$(date +%T)] h3 $G" >> /home/claude/trishula/trishula/research/daily/2026-12-31/$L; GREEK="$G" python3 /home/claude/trishula/trishula/research/daily/2026-12-31/h3.py $ARGS > /home/claude/trishula/trishula/research/daily/2026-12-31/out/h3_${G// /_}_run.txt 2>&1; done
echo "[$(date +%T)] done" >> /home/claude/trishula/trishula/research/daily/2026-12-31/$L
