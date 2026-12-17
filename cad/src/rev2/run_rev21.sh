#!/bin/sh
# rev 2.1 rebuild: battery bag + cradle, relocated hatch, tailplane incidence
cd "$(dirname "$0")/../.."
for s in airframe2 fix_stl2 params2 mass2 inertia2 render2 likeness section_bay section_batt verify2; do
  echo "== $s $(date +%T)"; venv/bin/python src/rev2/$s.py > logs/rev2/$s.log 2>&1 || echo "FAILED $s"
done
echo ALL_DONE $(date +%T)
