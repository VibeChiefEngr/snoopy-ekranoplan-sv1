#!/bin/bash
# queue.sh "RUN1 [P=V ..]" "RUN2 [P=V ..]" ...   -- run SITL flights one after another (one SITL at a time: fixed ports)
cd "$(dirname "$0")/.."
for spec in "$@"; do
  set -- $spec; name=$1; shift
  rm -rf logs/$name; run/run_all.sh $name "$@" > logs/$name.out 2>&1
done
echo QUEUE_DONE
