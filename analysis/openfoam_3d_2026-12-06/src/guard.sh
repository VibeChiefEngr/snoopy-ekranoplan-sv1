#!/bin/bash
# Pause OpenFOAM (SIGSTOP) whenever FEA (ccx/gmsh/fea_ccx) runs; resume after 5 min with no FEA.
L=~/snoopy/of3d/queue.log; paused=0; idle=0
while true; do
  if pgrep -f 'ccx|gmsh|fea_ccx' >/dev/null; then
    idle=0
    if [ $paused = 0 ]; then pkill -STOP -f 'simpleFoam|snappyHexMesh|potentialFoam|checkMesh'; paused=1; echo "[$(date '+%F %T')] FEA running -> OpenFOAM paused" >> $L; fi
    pkill -STOP -f 'simpleFoam|snappyHexMesh|potentialFoam|checkMesh' 2>/dev/null
  else
    idle=$((idle+30))
    if [ $paused = 1 ] && [ $idle -ge 300 ]; then pkill -CONT -f 'simpleFoam|snappyHexMesh|potentialFoam|checkMesh'; paused=0; echo "[$(date '+%F %T')] FEA idle 5 min -> OpenFOAM resumed" >> $L; fi
  fi
  [ -f ~/snoopy/of3d/STOP_GUARD ] && break
  sleep 30
done
