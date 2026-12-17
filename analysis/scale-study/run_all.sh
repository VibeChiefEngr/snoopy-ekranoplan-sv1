#!/usr/bin/env bash
# Project Snoopy scale study: regenerate everything (~3 min). Needs numpy/matplotlib; plots use cad/venv (shapely).
set -e; cd "$(dirname "$0")"
# one-off (needs trimesh/shapely, ~20 s): ../../cad/venv/bin/python src/hull_hydro_prep.py
python3 src/study.py > results/run.log
python3 src/options.py > results/options.log
../../cad/venv/bin/python src/plots.py
python3 src/make_pdf.py
