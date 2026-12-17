#!/usr/bin/env bash
# Run on build host B (or build host A): deterministic autocode twice (byte-identical check) + Lua SIL parity harness. Writes generated/SIL_REPORT.txt
set -euo pipefail
cd "$(dirname "$0")/.."
JL=${JULIA:-~/.juliaup/bin/julia}
LUA=${LUA:-$(command -v lua5.4 || command -v lua || echo ~/tools/lua-5.4/bin/lua)}
"$JL" --startup-file=no tools/autocode_arkfpv.jl
cp generated/MANIFEST.txt /tmp/snp_manifest_1.txt
"$JL" --startup-file=no tools/autocode_arkfpv.jl > /dev/null
if cmp -s generated/MANIFEST.txt /tmp/snp_manifest_1.txt; then DET="PASS (two runs byte-identical)"; else DET="FAIL (outputs differ between runs)"; fi
{
  echo "# Lua SIL parity report (tools/test_lua_sil.lua), host $(hostname -s)"
  echo "# interpreter: $LUA ($("$LUA" -v 2>&1))"
  echo "# autocoder determinism: $DET"
  echo "# ArduPilot SITL on this host: $( (command -v sim_vehicle.py || ls -d ~/ardupilot 2>/dev/null) || echo 'not installed')"
  "$LUA" tools/test_lua_sil.lua generated
} | tee generated/SIL_REPORT.txt
