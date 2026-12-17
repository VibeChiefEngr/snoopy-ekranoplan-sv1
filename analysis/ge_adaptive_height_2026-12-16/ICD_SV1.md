# Adaptive cruise height + speed-height mixing: interface control (SV1, public-safe)

Producer -> consumer, rate, units. All new signals; no existing signal changed. Config keys live in config/control_tuned.toml.

| signal | type / units | producer (rate) | consumer | notes |
|---|---|---|---|---|
| IsmBus.wave_amp_est | Float64, m | ISM estimator (each ToF sample, 50 Hz) | FACS height-reference manager | crest = KPK sqrt(max(var_innov - sigma_n^2, 0)), accepted ToF samples only |
| IsmBus.wave_sig | Float64, m | ISM (50 Hz) | log | raw innovation sigma |
| IsmBus.gust_u_rms | Float64, m/s | ISM (each pitot sample, 100 Hz) | manager | RMS of v_fast high-passed at 2 s, noise removed |
| IsmBus.tof_rej_rate | Float64, 1/s | ISM (50 Hz) | manager | RM innovation-gate reject rate, 2 s filter |
| IsmBus.n_tof_reseed | Int | ISM | manager | count of RM re-seeds (N rejects); any increment = ToF/inertial disagreement fault |
| FlightDirectorCmd.low_ok | Bool | planner / mission FD (20 Hz) | manager | false during capture and inside HRM_APPROACH_DIST of the landing cut; scripted-profile tests set false |
| FacsOut.v_ref | Float64, m/s | FACS airspeed hold (20 Hz) | PFCS gust alleviation (100 Hz) | slew-limited airspeed command; NaN outside straight IGE cruise or with a degraded pitot (legacy schedule) |
| FacsState.hrm (HrmState) | struct | FACS manager (20 Hz) | FACS height hold | on, dh (m), floor (m), reason code, timers, counters |
| height command to height hold | Float64, m | manager: FD h_cmd - dh | facs_height_hold! | dh rate limits: down 0.020 m/s, up 0.30 m/s; fault -> dh = 0 at once |
| log columns | trace CSV | scheduler (50 Hz) | tests, figures | h_cmd_fd, hrm_dh, hrm_floor, hrm_on, hrm_reason, wave_est, gust_u_est, water_cg (truth), tof_rej_rate, thr_cmd, wave_sig |

Manager reason codes: 0 all OK, 1 not eligible (mode / command not nominal), 2 planner inhibit, 3 turn or bank, 4 airspeed band, 5 sensor health, 6 waves, 7 gusts, 8 floor not worth it, 9 dwell / lockout.

| IsmBus.gust_sig | Float64, m/s | ISM (100 Hz) | log | raw high-passed airspeed sigma |
| HrmState.dhd | Float64, m/s | manager (20 Hz) | log (hrm_dhd) | S-curve rate state of the offset |

Flight code (2026-12-16): ported to the autocoded ArduPilot Lua (tools/snoopy_gea.lua.in spliced into snoopy_fc.lua by tools/autocode_arkfpv.jl; standalone generated/snoopy_gea_<veh>.lua). New params SNP_HRM (enable, default = HRM_ENABLE), SNP_LOWOK (planner permission), SNP_GEAE (script-side estimators). SIL parity (tools/test_lua_sil.lua, 1e-9 tol) covers the manager, S-curve, mixing and de_ff on the T10 scenarios and the estimators sample-by-sample. The script-side estimator path runs at the 20 Hz script rate on the EKF-propagated ToF innovation: an approximation of the 50 Hz ISM observer, smoke-tested only (hardware TODO, same as the observer itself).

