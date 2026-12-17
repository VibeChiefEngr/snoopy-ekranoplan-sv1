#!/bin/bash
cd ~/snoopy/popup_turn
while ! grep -q QUEUE_DONE logs/queue_skid2_it6.out 2>/dev/null; do sleep 10; done
run/queue.sh "it7_b45 ACRO_YAW_RATE=60 SGT_H_CRUISE=0.085" "it7_b30 ACRO_YAW_RATE=60 SGT_H_CRUISE=0.085 SGT_BANK=30" "it7_edf ACRO_YAW_RATE=60 SGT_H_CRUISE=0.085 SGT_EDF_BST=100" > logs/queue_it7.out 2>&1
