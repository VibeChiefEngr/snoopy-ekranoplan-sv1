#!/bin/bash
# Overnight queue (mini): wait until no FEA (ccx/gmsh) and no other OpenFOAM job for 5 min, then run the cases in order.
cd ~/snoopy/of3d
CASES=${CASES:-"h020_a15 h020_a40 free_a15 free_a40 h030_a15 h050_a15 h030_a40 h050_a40"}
L=queue.log; echo "[$(date '+%F %T')] queue start: $CASES" >> $L
idle=0
while [ $idle -lt 300 ]; do
  if pgrep -f 'ccx|gmsh' >/dev/null || pgrep -f 'simpleFoam|snappyHexMesh|potentialFoam' >/dev/null; then
    [ $idle -gt 0 ] && echo "[$(date '+%F %T')] busy again, reset idle timer" >> $L; idle=0
  else idle=$((idle+60)); fi
  sleep 60
done
echo "[$(date '+%F %T')] mini idle >= 5 min; starting solver queue" >> $L
for c in $CASES; do
  [ -f STOP ] && { echo "[$(date '+%F %T')] STOP file found" >> $L; break; }
  [ -f cases/$c/DONE ] && continue
  echo "[$(date '+%F %T')] $c start" >> $L
  cases/$c/run_case.sh all
  ncell=$(grep -a "Snapped mesh" cases/$c/log.snappy | tail -1)
  echo "[$(date '+%F %T')] $c finished ($ncell)" >> $L; touch cases/$c/DONE
done
echo "[$(date '+%F %T')] queue end" >> $L
