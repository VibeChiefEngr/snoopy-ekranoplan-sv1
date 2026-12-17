#!/bin/bash
D=<repo>/analysis/popup_retune_2026-12-07
while pgrep -f "src/fly_all.sh" >/dev/null; do sleep 15; done
bash $D/src/fly_sitl.sh it7 it7 > $D/sitl/fly_it7.log 2>&1 || echo "it7 FAILED $(date +%H:%M)" >> $D/sitl/progress.txt
echo "IT7 DONE $(date +%H:%M)" >> $D/sitl/progress.txt
