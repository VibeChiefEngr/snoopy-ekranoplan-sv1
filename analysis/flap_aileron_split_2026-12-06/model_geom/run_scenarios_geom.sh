#!/bin/bash
# Re-fly the five 180-degree turn scenarios with the GEOMETRY-DERIVED physics (snoopy_physics_geom.py).  NOT RUN yet (SITL mini busy / the owner's hold).
# Usage (on the SITL mini):  SPLIT=S337 DEST=~/snoopy/turn_scen_geom bash run_scenarios_geom.sh [--legacy]   (--legacy = original coefficients, sanity re-run)
# It builds DEST = copy of the turn_scenarios tree with model/snoopy_physics.py := snoopy_physics_geom.py (+ data/, servo_model.py, servo_consts.json), then queues the 5 scenarios.
# The original tree and its logs are untouched.  Results: DEST/logs/tsc*/physics.csv -> compare with run/turn_metrics.py.
SRC=${SRC:-$HOME/snoopy/turn_scen}; DEST=${DEST:-$HOME/snoopy/turn_scen_geom}; HERE="$(cd "$(dirname "$0")" && pwd)"; SPLIT=${SPLIT:-S274}; EXTRA="$*"
mkdir -p "$DEST" && tar -C "$SRC" --exclude=./logs --exclude=./videos --exclude=./videos_ver2 --exclude=./video --exclude=./supercut --exclude=./stills_ver2 --exclude=./audio -cf - . | tar -C "$DEST" -xf -
cp "$HERE/snoopy_physics_geom.py" "$DEST/model/snoopy_physics.py"; cp -r "$HERE/data" "$HERE/servo_model.py" "$HERE/servo_consts.json" "$DEST/model/"
# pass the split / flags to the physics via a wrapper arg file read by fly_sitl.py's Popen line: simplest = bake defaults into the copy
sed -i "s/default='S274'/default='$SPLIT'/" "$DEST/model/snoopy_physics.py"
[ -n "$EXTRA" ] && sed -i "s/^A = ap.parse_args()/A = ap.parse_args(sys.argv[1:] + '$EXTRA'.split())/" "$DEST/model/snoopy_physics.py"
mkdir -p "$DEST/logs"; cd "$DEST" && bash run/run_scenarios.sh
