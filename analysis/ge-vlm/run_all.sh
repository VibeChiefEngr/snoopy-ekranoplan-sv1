#!/usr/bin/env bash
# Full pipeline. The sweep takes ~75 min on 5 cores (run it backgrounded):
#   nohup ./run_all.sh > results/run_all.log 2>&1 &
set -e
cd "$(dirname "$0")"
mkdir -p results plots
python3 validate.py            # free-air + ground checks  -> results/validation.json (~1 min)
python3 plot_geometry.py       # plots/5_geometry_3d.png
NPROC=${NPROC:-5} python3 run_sweep.py   # -> results/sweep.json, book_figs.json (~75 min)
python3 drag_buildup.py        # prints C_x0 build-up
python3 postprocess.py         # -> results/summary_table.csv, plots 1-4
python3 make_summary_pdf.py    # -> summary.pdf
