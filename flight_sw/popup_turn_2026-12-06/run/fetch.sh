#!/bin/bash
# fetch.sh RUN [HOST]  -- copy one run's light logs (no BIN) from the mini to logs/RUN
H=${2:-the compute node}; cd "$(dirname "$0")/.."; mkdir -p logs/$1
timeout 60 ssh -F <workspace>/bot-ssh/config $H "cd ~/snoopy/popup_turn/logs && tar czf - $1/physics.csv $1/telem.csv $1/run.parm $1/physics.out $1.out" | tar xzf - -C logs
