#!/bin/bash
cd ~/snoopy/popup_turn
while ! grep -q QUEUE_DONE logs/queue_it5.out 2>/dev/null; do sleep 10; done
run/queue.sh "skid2_rud ACRO_YAW_RATE=60 SGT_SKID=1 --scenario skid --tend 30" "skid2_rud_edf ACRO_YAW_RATE=60 SGT_SKID=1 SGT_EDF_YAW=3 --scenario skid --tend 30" "skid2_rudfail ACRO_YAW_RATE=60 SGT_SKID=1 --scenario skid --tend 30 --rudfail" "skid2_rudfail_edf ACRO_YAW_RATE=60 SGT_SKID=1 SGT_EDF_YAW=3 --scenario skid --tend 30 --rudfail" "it6_b45 ACRO_YAW_RATE=60" "it6_edf ACRO_YAW_RATE=60 SGT_EDF_BST=100" "it6_b30 ACRO_YAW_RATE=60 SGT_BANK=30" > logs/queue_skid2_it6.out 2>&1
