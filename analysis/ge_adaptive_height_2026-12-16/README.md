# SV1 adaptive cruise height + speed-height mixing (public-safe summary)

Date 2026-12-16 (America/New_York). Simulation-only study in the flight-controls regression suite; no CAD, CFD or plant-model change. Flight code: ported to the ArduPilot Lua script on 2026-12-16 (flight_sw/ge_adaptive_height_2026-12-16/, Julia reference + Lua module + parity tests).

## What it does
- Nominal cruise height stays 110 mm. A height-reference manager lowers the cruise command toward 85 mm only when all of these hold for 3 s: straight cruise at the nominal command, the mission planner allows it (not during capture or the approach to landing), bank <= 3 deg, airspeed 13.0-15.5 m/s, height and airspeed sensors healthy and agreeing, estimated wave crest <= 15 mm, 3 x gust RMS <= 0.6 m/s.
- The command never goes below max(85 mm, floor), floor = float depth + live wave crest + closed-loop heave of a 0.5 m/s gust + 3-sigma height error + 25 mm clearance (calm floor 79.5 mm for SV1).
- It climbs back at 0.30 m/s as soon as any condition degrades (hysteresis on every threshold, 8 s re-entry lockout), and jumps back to 110 mm at once on a sensor fault (20 s lockout).
- Speed-height mixing: a commanded speed change gets the exact trim elevator schedule and a slew-limited speed command, while gust deviations keep the existing gust alleviation. This roughly halves the height excursion of a +/-10 % speed step.
- Smoothing filters (2026-12-16 evening, FILTERS_SV1.md): an S-curve shapes the height reference on normal entry and climb-back; a median-3 filter cleans ToF spray and outliers; the wave and gust estimates use a fast-attack / slow-decay envelope. Exits are no slower (wave-onset exit 0.52 s, faults 0.50 / 0.10 / 0.20 s), damping is unchanged (0.60 at 85 mm / 0.72 at 110 mm), all gates PASS (117 PASS, 17 INFO).
- All parameters are config-driven; setting the enable flag to 0 restores the old behaviour.

## Files
- REQUIREMENTS_SV1.md: GEA-REQ-001..013, derivations, feasibility (generated from the regression run)
- ICD_SV1.md: new signals and log columns
- VNV_TRACE_SV1.md: requirement -> test gate -> result, key metrics, before/after gate counts
- float_study_sv1.md / .json: paper study of float depth / tip gap at 110 vs 85 mm (recommendation: keep current floats, use the low cruise)
- FILTERS_SV1.md: smoothing filters, constants with derivations, phase-lag check, before/after results
- regression_export_before/, regression_export_after/, regression_export_filters/ (run 20261216-202512, with filters): OPSEC-scanned SV1 scorecards (exit 0, no banned terms)
- figs/sv1_adaptive_height_seastate.png: height command vs actual height vs wave over a calm / 25 mm / calm / 8 mm sea (gitignored per repo convention, on disk only)
- figs/sv1_filters_before_after_seastate.png: height reference and measured height through the sea-state change, before vs after the filters (gitignored, on disk only)
