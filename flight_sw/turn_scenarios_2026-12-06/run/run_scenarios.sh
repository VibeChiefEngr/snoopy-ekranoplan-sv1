#!/bin/bash
# the five requested 180-degree turn scenarios (+ two comparison runs); run on the SITL mini from ~/snoopy/turn_scen
cd "$(dirname "$0")/.."
G="--scenario turn1"
run/queue.sh \
 "tsc1_lazy SGG_ON=1 SGG_H=0.085 SGG_BANK=2.6 SGG_MARG=0 $G --tend 150" \
 "tsc2_g5 SGG_ON=1 SGG_H=0.14 SGG_BANK=5 $G --tend 90" \
 "tsc3_g10r SGG_ON=1 SGG_H=0.18 SGG_BANK=10 SGG_RSK=3 $G --tend 60" \
 "tsc3b_g10 SGG_ON=1 SGG_H=0.18 SGG_BANK=10 SGG_RSK=0 $G --tend 60" \
 "tsc4_g20 SGG_ON=1 SGG_H=0.27 SGG_BANK=20 $G --tend 45" \
 "tsc5_pop45 SGG_ON=0 SGG_RUDFIX=0 $G --tend 40" \
 "tsc5b_pop45rf SGG_ON=0 SGG_RUDFIX=1 $G --tend 40"
