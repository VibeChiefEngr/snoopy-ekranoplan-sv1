#!/bin/bash
# Rebuild everything (about 4-5 min). Run from cad/.
set -e
cd "$(dirname "$0")"
PY=venv/bin/python
$PY src/laser_test.py > logs/laser_test.log
$PY src/preview_svgs.py laser/test renders/laser_test_preview.png "Orlyonok 1:30 laser test sheets - red=cut, black=engrave (1:1 mm)" >> logs/laser_test.log
$PY src/ribsets.py fit300 > logs/ribsets.log
$PY src/ribsets.py wide400 > logs/ribsets_wide.log
$PY src/preview_ribsets.py > logs/preview_ribsets.log
$PY src/airframe.py > logs/airframe.log 2>&1
$PY src/fix_stl.py > logs/fix_stl.log 2>&1
$PY src/render.py > logs/render.log 2>&1
$PY src/mass.py > logs/mass.log
$PY src/verify.py > logs/verify.log 2>&1
echo ALL_DONE
