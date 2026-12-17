#!/bin/bash
# usage: fly_sitl.sh TAG GAINSPEC   (GAINSPEC = it7 | file:/abs/sets.txt). Flies tsc1_lazy, tsc5_pop45, tsc2_g5 on the compute node (hosts.sitl) and copies logs.
set -e
cd <repo>/pipeline
export SNOOPY_QUEUE_WAIT_S=7200 SNOOPY_SITL_GAINS="$2" SNOOPY_SITL_RUNS="tsc1_lazy:75,tsc5_pop45:40,tsc2_g5:90"
python3 - <<'PY'
import json; d=json.load(open('work/derivatives.json'))['stab']; assert abs(d['Cn_b']-0.104)<1e-9 and abs(d['CY_b']+0.737)<1e-9, d; print('laterals ok')
PY
D=<repo>/analysis/popup_retune_2026-12-07/sitl/$1
.venv/bin/python lib/stages.py sitl_turns > /tmp/pr_$1_sitl.log 2>&1
rm -rf "$D"; mkdir -p "$D"; cp work/sitl_turns.json "$D"/; echo "$2" > "$D/gains_source.txt"
for r in tsc1_lazy tsc5_pop45 tsc2_g5; do mkdir -p "$D/$r"; cp work/remote/sitl_turns/logs/$r/{physics.csv,telem.csv,run.parm,physics.out} "$D/$r/" 2>/dev/null || true; done
echo "$1 done $(date +%H:%M)" >> <repo>/analysis/popup_retune_2026-12-07/sitl/progress.txt
