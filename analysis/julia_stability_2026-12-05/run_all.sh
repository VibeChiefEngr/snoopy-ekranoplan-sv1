#!/usr/bin/env bash
# Re-runs the whole check on the Mac mini (Julia 1.13, env ~/snoopy/julia) and pulls outputs/ back. ~2 min.
set -euo pipefail
cd "$(dirname "$0")"
for s in validate mass_run run_static run_trim run_cgband run_sens run_time; do
  echo "=== $s ==="; ./run_remote.sh src/$s.jl | tee outputs/log_$s.txt | tail -3
done
