#!/bin/bash
# usage: run_all.sh RUNNAME [PARAM=VAL ...]  (runs one SITL flight on the mini)
cd "$(dirname "$0")/.."
source ~/snoopy/sitl/venv/bin/activate
exec python run/fly_sitl.py "$@"
