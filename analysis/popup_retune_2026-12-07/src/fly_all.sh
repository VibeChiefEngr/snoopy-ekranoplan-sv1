#!/bin/bash
# wait for the it7 reference flight, then fly A, B, C sequentially on the compute node
D=<repo>/analysis/popup_retune_2026-12-07
while pgrep -f "fly_sitl.sh it7" >/dev/null; do sleep 10; done
for n in A B C; do bash $D/src/fly_sitl.sh $n file:$D/out/sets_$n.txt > $D/sitl/fly_$n.log 2>&1 || echo "$n FAILED $(date +%H:%M)" >> $D/sitl/progress.txt; done
echo "ALL DONE $(date +%H:%M)" >> $D/sitl/progress.txt
