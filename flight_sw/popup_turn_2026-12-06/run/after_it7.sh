#!/bin/bash
cd ~/snoopy/popup_turn
while ! grep -q QUEUE_DONE logs/queue_it7.out 2>/dev/null; do sleep 10; done
cp lua/snoopy_popup.lua lua/snoopy_popup_it7.lua; cp lua/snoopy_popup_skid3.lua lua/snoopy_popup.lua
S="ACRO_YAW_RATE=60 SGT_SKID=1 --scenario skid --tend 30"
run/queue.sh "skid3_rud $S" "skid3_rud_edf $S SGT_EDF_YAW=3" "skid3_rudfail $S --rudfail" "skid3_rudfail_edf $S SGT_EDF_YAW=3 --rudfail" > logs/queue_skid3.out 2>&1
