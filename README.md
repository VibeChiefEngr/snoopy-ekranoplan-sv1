# snoopy-ekranoplan

SV1 public snapshot (single commit, no history) of the Snoopy 1:40 ground-effect craft project, 2026-12-16.

Built with AI assistance (Grok Bot); see commit trailers.

## Contents

CAD (`cad/`), electrical (`electrical/`), analysis studies (`analysis/`), the design pipeline (`pipeline/`), flight software (`flight_sw/`), the Julia twin (`twin-julia/`), laser/build guides, and the SV1 flight-controls regression suite (`regression/`).

## SV1 flight-controls regression (`regression/`)

Aerospace-style V-model verification cycle for the SV1 airframe: T0 IBIT, T1 static/height stability, T2 takeoff + hump + EDF ramp-off, T3-T5 height hold / pop-up turns / gusts and waves, T6 failure cases, T7 sensor-in-the-loop, T8 Dyad power/servo/battery twin, T10 adaptive cruise height, plus the standard figure-8 mission. Modular ISM -> Mode Manager -> FACS -> PFCS -> OSM architecture on a multi-rate scheduler.

    cd regression
    julia --startup-file=no run_regression.jl --out runs/<id>        # scorecard.json + REGRESSION_REPORT.md + traces
    JULIA=julia LUA=lua5.4 bash tools/autocode_sil.sh               # ArduPilot param + Lua autocode (twice, byte-identical check) + Lua SIL parity

Julia 1.13 stdlib only; Lua 5.4 for the SIL harness. Units are SI inside (m, s, kg, N, rad); reports use mm, deg, A, V where noted. Baseline at this snapshot: 134 gates, 117 PASS / 17 INFO, 0 WARN / 0 FAIL; Lua SIL 28/28 PASS. With the pitot/airspeed-loss safe return enabled (2026-12-16): 146 gates, 129 PASS / 17 INFO, 0 WARN / 0 FAIL (new T9 pitot-loss safe-return test, 12 gates, all PASS); Lua SIL 30/30 PASS (adds the 2 pitot-lost checks on the SV1 param file).

## Publishing check

Every push is scanned for terms that must not be published (`scripts/opsec_scan.py`, pre-push hook in `.githooks/`, CI in `.github/workflows/opsec.yml`). The term list is kept outside this repository. Enable the hook once per clone:

    git config core.hooksPath .githooks
