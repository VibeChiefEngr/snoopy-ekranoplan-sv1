#!/bin/bash
# pull small result files (no fields) from the mini
B=<repo>/analysis/openfoam_3d_2026-12-06; mkdir -p $B/raw
rsync -az --exclude='processor*/' --exclude='constant/' --exclude='0.orig/' --exclude='system/' --include='*/' --include='case.json' --include='log.*' --include='DONE' --include='postProcessing/***' --exclude='*' \
  the compute node:snoopy/of3d/cases/ $B/raw/ 2>/dev/null
rsync -az the compute node:snoopy/of3d/queue.log $B/raw/ 2>/dev/null; true
