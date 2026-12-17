#!/bin/bash
# run one case in its own folder (on the mini).  usage: ./run_case.sh [mesh|solve|all]
set -u; cd "$(dirname "$0")"
OF=~/Applications/OpenFOAM-v2606.app/Contents/Resources/etc/openfoam
NP=$(python3 -c "import json;print(json.load(open('case.json'))['nproc'])")
STAGE=${1:-all}
run() { echo "[$(date '+%H:%M:%S')] $*" >> log.stages; $OF -c "$*" ; }
if [ "$STAGE" = mesh ] || [ "$STAGE" = all ]; then
  run "blockMesh > log.blockMesh 2>&1"
  run "surfaceFeatureExtract > log.sfe 2>&1"
  run "decomposePar -force > log.decomposePar0 2>&1"
  run "mpirun --oversubscribe -np $NP snappyHexMesh -parallel -overwrite > log.snappy 2>&1" || exit 2
  for d in processor*; do rm -rf $d/0; cp -r 0.orig $d/0; done
  run "mpirun --oversubscribe -np $NP checkMesh -parallel -constant > log.checkMesh 2>&1"
fi
if [ "$STAGE" = solve ] || [ "$STAGE" = all ]; then
  run "mpirun --oversubscribe -np $NP potentialFoam -parallel -writephi > log.potentialFoam 2>&1"
  run "mpirun --oversubscribe -np $NP simpleFoam -parallel > log.simpleFoam 2>&1"
fi
echo "[$(date '+%H:%M:%S')] done" >> log.stages
