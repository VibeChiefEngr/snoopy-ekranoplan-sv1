#!/usr/bin/env bash
# usage: ./run_remote.sh <script.jl> [julia args]   (syncs this folder to ~/snoopy/height_reconcile, runs on the compute node, pulls outputs back)
set -euo pipefail
cd "$(dirname "$0")"
SSHC=(ssh); ssh -o BatchMode=yes -o ConnectTimeout=5 the compute node true >/dev/null 2>&1 || SSHC=(ssh -F <workspace>/bot-ssh/config)
rsync -a --exclude outputs --exclude '*.png' -e "${SSHC[*]}" ./ the compute node:snoopy/height_reconcile/
script="$1"; shift
<workspace>/tools/remote/snoopy_remote.sh run --no-sync "cd ~/snoopy/height_reconcile && mkdir -p outputs && export PATH=\$HOME/.juliaup/bin:\$PATH && julia -t 6 --project=\$HOME/snoopy/julia $script $*"
rsync -a -e "${SSHC[*]}" the compute node:snoopy/height_reconcile/outputs/ ./outputs/
