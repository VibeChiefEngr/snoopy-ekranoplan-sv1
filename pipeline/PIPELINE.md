# Snoopy CI/CD pipeline (PIPELINE.md)

Every time the CAD or the CG changes, this pipeline re-derives mass / CG / inertia, re-runs the analysis chain in three tiers, gates each tier, and writes a one-page report with a diff against the previous run and the v6.6 baseline.
Project root `<repo>/`, pipeline in `pipeline/`. Metric units everywhere.

## 1. Design in one paragraph

* **Tool: [doit](https://pydoit.org)** (Python task runner). It decides what to rerun from the **MD5 content** of every `file_dep` (CAD sources, mass CSV, overrides, physics model, Lua, params ...) and of every upstream stage output (`work/<stage>.json`), not from mtimes. Stages write *deterministic* JSON (no timestamps), so a downstream stage reruns only when an upstream **value** really changed (move the battery and the CG ends up the same -> aero is reused). Alternatives rejected: Make/Snakemake compare mtimes / input sets (Snakemake needs `--rerun-triggers`; heavier DSL), GitHub Actions has no access to the minis. doit gives content hashing + a plain DAG in pure Python with SSH actions as plain commands.
* **Single source of truth: `work/params.json`** (stage `params`: item-level mass CSV + `inputs/overrides.json` + `geom40.py` CAD geometry -> mass, CG, inertia, surface areas/spans/hinge lines). Everything downstream reads it. Reproduces the stored CAD roll-up to 0.1 g / 0.01 mm / 0.04 % Iyy.
* **Physical system models, not lumped guesses:** actuator (ES08MA II servo: lag, delay, rate, stall torque vs hinge load) and propulsion (motor/ESC/prop thrust lag) come from the **Dyad models of record** once Prompt A outputs exist; until then an **INTERIM** python model (`inputs/actuators_interim.json`) is used and every report/gate says `interim` (warn gate `actuator_model_of_record`).
* **Boxes:** the box only coordinates and runs FAST + the cheap python MEDIUM stages (seconds). Anything that needs real compute (Julia on a mini, SITL, sweeps) goes to **the compute node/the compute node over SSH** (`<workspace>/bot-ssh/config`), **one job per mini, queued behind any Blender render**, user-level files only (no admin rights anywhere).

## 2. Tiers

| tier | where | duration | contents | runs only if |
|---|---|---|---|---|
| **FAST** `make fast` | box | seconds | CAD roll-up -> params.json; aero derivatives; **actuator/propulsion model**; **servo torque/rate gate**; static margin + NP; trim @85 mm and h/c 0.2/0.3/0.5; control-surface trim margins; derivative sanity; float/water clearance; OpenFOAM + CAD-export staleness; Dyad parameter block | always (fail-fast) |
| **MEDIUM** `make medium` | box (python) + mini (Julia) | minutes | linear stability modes vs h/c; quick standalone turns (reduced-order, **not** 6-DOF); Julia EDF-assist takeoff cases; **Julia controls tuning** (see section 6) | FAST gate passed (or `--override`) |
| **HEAVY** `make heavy` | minis | tens of min - hours | 5 SITL/Lua turn scenarios flown **with the tuned gains**; gust/turbulence sweep (placeholder); OpenFOAM rerun check (advisory); optional renders (never started by CI); CAD rebuild (advisory) | MEDIUM gate passed (or `--override`) |

Each tier writes its own short report as it finishes: `runs/<id>/report_<tier>.md|pdf`, `summary_<tier>.png`, and a 5-line note in `pipeline/outbox/<id>_<tier>.txt` (the bot relays that to the owner). `make all` = fast -> medium -> heavy.

## 3. Running it

```
cd <repo>/pipeline
make fast | medium | heavy | all      # tiers (each includes the earlier ones; unchanged stages are reused)
make plan                             # DRY RUN: which stages would rerun and why, nothing executed
make status                           # doit's up-to-date view
make override-medium                  # bypass a failed FAST gate for this run (recorded in the report)
make force-fast                       # forget all hashes, rerun everything
./.venv/bin/python run.py medium --override | --force | --dry-run
SNOOPY_JULIA_ON=box JULIA=~/.juliaup/bin/julia make medium   # validation only: run the Julia stages on the box instead of a mini
SNOOPY_NO_REMOTE=1 make heavy         # never touch the minis (heavy stages report DEFERRED)
```
`what-if` studies: edit `inputs/overrides.json` (move/replace items, change the ballast target); commit it -> the chain reruns. See `inputs/README.md`.

### Automatic trigger
`pipeline/watch.py --once` fingerprints the content of every doit input **plus** git HEAD. A change (debounced 60 s) starts FAST -> MEDIUM -> HEAVY. A tier that finds both minis busy exits 75 = **DEFERRED**; the watcher retries every >= 9 min and resumes the *same* run folder. It never commits, pushes or sends anything.
* `./watch.sh start|stop|status|once` = background poller on the box (no cron/systemd here; restart after a box replacement).
* Recommended: a bot routine calling `watch.py --once` every ~15 min, and/or a git post-commit hook `pipeline/watch.py --once &` (not installed; `.git/hooks` is local, add it if you want instant start).

### Queue rules for the minis (`lib/remote.py`)
* A mini counts as free only after **3 clear `pgrep` probes 10 s apart** (Blender spawns per chunk) for: Blender, ffmpeg, coord_render, finisher, anim_scene, compose2, arduplane, snoopy_physics, julia takeoff/controls_tuning, OpenFOAM solvers. `ssh` failure = busy.
* One pipeline job per mini: `mkdir ~/snoopy/pipeline/locks/job.lock` (stale locks of dead pids are cleared).
* Payload tar over ssh -> `~/snoopy/pipeline/jobs/<run>/<stage>/`, `nice -n 10 timeout ...`, results fetched from `out/`, job dir + lock removed. Renders are never started or interrupted.

## 4. Results

`pipeline/runs/<YYYYmmdd-HHMMSS>_<gitsha>/` : `report_<tier>.md/.pdf`, `summary_<tier>.png`, `fig_stability_trim.png`, `fig_turn_widths.png`, `fig_loops.png`, `gates_<tier>.json`, `metrics.json`, `actuators.json`, `tuned.parm`, `tuned_sets.txt`, `loops_bode.csv`, `overrides.json`, `run.json`. `runs/latest` -> newest. `runs/index.md` = one row per run/tier (mass, CG, SM, liftoff, turn width, min float gap, report link). Every report has the diff vs previous run and vs `baselines/v6.6/metrics.json` for: mass, CG, Iyy, static margin/NP, trim, aileron authority, float gap, SP/Dutch damping, liftoff speed, takeoff run, turn widths, min float gap, servo SF, loop margins.
Results folders, `work/`, `state/` are git-ignored (regenerable).

## 5. Gates (`gates.json`)
`fail` blocks the next tier; `warn` is reported only; a failing gate with `known_open` is shown as **OPEN** (orange, does not block, **never loosened**). Gates are data: edit `gates.json`, no code change.

### FAST
| id | metric | limit | sev | meaning |
|---|---|---|---|---|
| `mass_band` | `mass_kg` | between 1.5..2.0 | fail | all-up mass sane (design 1.78 kg; v6.6 7x5) |
| `mass_target` | `mass_kg` | <= 1.85 | warn | AUW <= 1.85 kg (heavier eats takeoff margin) |
| `cg_band` | `cg_pct_mac` | between 43.0..47.0 | fail | CG within 43-47 % MAC (target 45) |
| `cg_lateral` | `cg_y_mm` | abs<= 3.0 | fail | lateral CG offset <= 3 mm |
| `ballast_max` | `ballast_g` | <= 60.0 | fail | nose ballast needed to reach target CG fits the 60 g pod |
| `ballast_warn` | `ballast_g` | <= 50.0 | warn | ballast creeping up: dead weight |
| `mass_stale` | `mass_csv_stale` | == False | warn | CAD sources changed but the item-level mass CSV was not re-exported (CG/mass may be stale) |
| `sm_85` | `static_margin_85mm` | >= 0.08 | fail | static margin (stick fixed, GE incl.) >= 8 % MAC at 85 mm |
| `sm_85_hi` | `static_margin_85mm` | <= 0.55 | warn | static margin <= 55 % (over-stable = trim/maneuver authority loss) |
| `sm_hc02` | `static_margin_hc0.2` | >= 0.08 | fail | static margin at h/c 0.2 |
| `sm_hc03` | `static_margin_hc0.3` | >= 0.08 | fail | static margin at h/c 0.3 |
| `sm_hc05` | `static_margin_hc0.5` | >= 0.08 | fail | static margin at h/c 0.5 |
| `trim_de` | `trim_de_frac_of_travel_85mm` | <= 0.6 | fail | trim elevator <= 60 % of travel at 85 mm / 12.5 m/s |
| `trim_de_warn` | `trim_de_frac_of_travel_85mm` | <= 0.4 | warn | trim elevator <= 40 % of travel (keeps manoeuvre authority) |
| `trim_stall` | `trim_alpha_to_stall_deg_85mm` | >= 3.0 | fail | trim alpha >= 3 deg below stall |
| `trim_thrust` | `trim_thrust_margin_85mm` | >= 1.5 | fail | max thrust / cruise drag >= 1.5 |
| `nose_up_auth` | `nose_up_alpha_margin_vs_trim_deg` | >= 2.0 | warn | full-up elevator adds >= 2 deg alpha over trim |
| `ail_auth` | `aileron_authority_ratio` | >= 1.0 | fail | roll power / roll power needed for the 45 deg pop-up at <= 50 % travel |
| `ail_auth_warn` | `aileron_authority_ratio` | >= 1.5 | warn | aileron authority margin >= 1.5 |
| `cn_beta_positive` | `cn_beta_85mm` | >= 0.02 | fail | directional (weathercock) stability Cn_beta >= 0.02 at 85 mm (of-record: OpenFOAM sideslip 2026-12-06, inputs/laterals_cfd.json; VLM raw is cn_beta_vlm_85mm) |
| `aero_what_if_off` | `aero_what_if_active` | == False | warn | no what-if derivative override active (results are CAD/VLM-derived only) |
| `cg_aft_limit` | `cg_pct_mac` | <= 54.0 | fail | CG <= 54 % MAC (Dyad v4: height-pitch mode goes unstable at CG 54-55 % MAC and h/c <= 0.35) |
| `cg_aft_warn` | `cg_pct_mac` | <= 50.0 | warn | CG <= 50 % MAC (keep margin to the Dyad v4 aft stability limit) |
| `takeoff_nose_down` | `takeoff_moment_over_hullfit_limit` | <= 1.0 | fail (known open) | full-throttle static nose-down moment (T_static x thrust line above CG) <= the largest moment for which the Dyad v4 hydrostatics keep a floating equilibrium inside the hull-fit range |
| `rud_xwind` | `rudder_crosswind_beta_deg` | >= 5.0 | warn | rudder can hold >= 5 deg sideslip |
| `deriv_sanity` | `sanity_fails` | == 0 | fail | derivative signs / magnitudes / geometry cross-checks |
| `cl_da_strip` | `cl_da_model_over_strip` | between 0.7..1.4 | warn | sim roll power vs strip theory from the CAD aileron geometry (flags a resize the stub ignores) |
| `float_gap_level` | `float_gap_level_85mm_mm` | >= 30.0 | fail | float-to-water gap at level cruise (85 mm) >= 30 mm |
| `bank_limit_lazy` | `max_bank_for_30mm_gap_85mm_deg` | >= 2.6 | warn | can bank >= 2.6 deg at 85 mm and keep 30 mm gap (lazy turn) |
| `sim_consts` | `sim_const_mismatch` | == 0 | warn | sim model S/MAC/b still match the CAD wing |
| `openfoam_stale` | `openfoam_rerun_needed` | == False | warn | OpenFOAM tables are stale (aero geometry changed since they were run) |
| `dyad_stale` | `dyad_prompts_stale` | == 0 | warn | Dyad prompts quote the current mass / Iyy |
| `actuator_model_of_record` | `actuator_source` | == dyad | warn | servo numbers come from the Dyad model of record (warn while the INTERIM servo model is used; propulsion is checked separately) |
| `propulsion_model_of_record` | `propulsion_source` | == dyad | warn | motor / EDF lags come from the Dyad propulsion model (s1_electrical step response) |
| `servo_bw_min` | `servo_bw_hz` | >= 2.0 | fail | servo small-signal bandwidth >= 2 Hz |
| `servo_rate_min` | `servo_rate_dps` | >= 300 | fail | servo slew rate >= 300 deg/s of horn travel |
| `motor_lag_max` | `contra_lag_s` | <= 0.3 | warn | contra-rotating motor + prop thrust lag <= 0.3 s |
| `servo_sf_16` | `servo_SF_min_16` | >= 3.0 | fail (known open) | ES08MA II (4.8 V stall) torque SF >= 3 on every channel at 16 m/s, thin-airfoil Ch |
| `servo_sf_13` | `servo_SF_min_13` | >= 3.0 | fail (known open) | same at 13 m/s cruise |
| `servo_sf_flap13` | `servo_SF_flap_13` | >= 3.0 | fail | flap servo torque SF >= 3 at 13 m/s (flaps retracted above 13 m/s [ASSUMED]) |
| `servo_rate` | `servo_rate_margin_min_16` | >= 1.5 | warn | surface rate at full hinge load >= 1.5 x demanded rate at 16 m/s |
| `servo_reach_ail` | `servo_reach_pct_aileron_16` | >= 100.0 | fail | aileron reaches full commanded throw at 16 m/s (servo does not stall first) |
| `servo_reach_elev` | `servo_reach_pct_elevator_16` | >= 100.0 | warn | elevator reaches full throw at 16 m/s |

### MEDIUM
| id | metric | limit | sev | meaning |
|---|---|---|---|---|
| `sp_zeta` | `worst_sp_zeta` | >= 0.3 | fail | short-period damping ratio >= 0.3 at all h/c |
| `dutch_zeta` | `worst_dutch_zeta` | >= 0.1 | fail | Dutch-roll damping >= 0.1 |
| `lat_stable` | `n_unstable_lat_modes` | == 0 | fail | no unstable lateral mode (open loop) |
| `height_mode` | `height_mode_zeta_min_hc>=0.3` | >= 0.0 | warn | open-loop GE height mode damped for h/c >= 0.3 |
| `long_stable` | `n_unstable_long_modes` | == 0 | warn | open-loop longitudinal modes stable at all h/c (h/c 0.2 height mode is expected to need the height hold) |
| `to_lift` | `to_all_lift` | == True | fail | all Julia takeoff cases lift off |
| `to_nose` | `to_any_nose_in` | == False | fail | no nose-in (porpoise) in any takeoff case |
| `to_vlift` | `to_Vlift_max_mps` | <= 13.5 | fail | liftoff speed <= 13.5 m/s in every case (target; stall in GE ~ 12 m/s) |
| `to_dist` | `to_dist_max_m` | <= 35.0 | fail | takeoff run <= 35 m |
| `qt_gap` | `qt_min_gap_mm` | >= 30.0 | fail | quick-turn float gap >= 30 mm at the nominal bank/height |
| `qt_ail` | `qt_max_ail_frac` | <= 0.6 | fail | aileron <= 60 % of travel in the turn roll-in |
| `qt_thrust` | `qt_min_thrust_margin` | >= 1.3 | fail | thrust margin >= 1.3 in the loaded turns |
| `qt_cl` | `qt_max_CL_over_CLmax` | <= 0.9 | fail | turn CL <= 90 % CLmax |
| `qt_w5` | `qt_tsc4_width_over_ref` | between 0.65..1.35 | warn | quick 20 deg turn width within 35 % of the SITL reference (regression proxy) |
| `qt_w2` | `qt_tsc2_width_over_ref` | between 0.65..1.35 | warn | quick 5 deg turn width within 35 % of the SITL reference |
| `tune_ok` | `tune_ok` | == True | fail | Julia tuner found loop gains meeting its design rules for every loop |
| `tune_pm_min` | `tune_pm_min_deg` | >= 45.0 | fail | phase margin >= 45 deg on every loop (design 55), all four h/c plants |
| `tune_gm_min` | `tune_gm_min_db` | >= 6.0 | fail | gain margin >= 6 dB on every loop (design 9), all four h/c plants |
| `tune_bw_outer` | `tune_bw_ratio_outer_max` | <= 0.5 | fail | outer-loop (attitude/height/speed) closed-loop bandwidth <= 0.5 x actuator bandwidth ("well under" the servo/motor) |
| `tune_bw_rate_warn` | `tune_bw_ratio_rate_max` | <= 0.5 | warn | innermost rate-loop crossover <= 0.5 x servo bandwidth (the short period sits at ~0.45 x servo bw with a 4 Hz servo) |
| `tune_bw_rate_fail` | `tune_bw_ratio_rate_max` | <= 0.7 | fail | innermost rate-loop crossover <= 0.7 x servo bandwidth |
| `tune_timedomain` | `tune_timedomain_stable` | == True | fail | time-domain roll/height/speed step stable on all plants WITH servo rate limit, travel and 50 Hz sampling |
| `tune_rate_sat` | `tune_rate_sat_frac_max` | <= 0.02 | warn | servo rate-limited < 2 % of the time in the step tests |
| `tune_deflection` | `tune_peak_deflection_max` | <= 0.8 | warn | peak surface deflection <= 80 % of travel in the step tests |
| `servo_vs_sp` | `servo_bw_over_sp_wn` | >= 3.0 | warn | servo bandwidth >= 3x short-period natural frequency (otherwise the servo, not the airframe, limits the pitch loop) |
| `dyad_hp_wn_nominal` | `dx_hp_wn_diff_pct` | abs<= 25.0 | warn | height-pitch mode frequency within 25 % of Dyad v4 at the v3 nominal point (10 m/s, h 0.05 m) |
| `dyad_hp_wn_all` | `dx_hp_wn_absdiff_pct_max` | <= 25.0 | warn | height-pitch mode frequency within 25 % of Dyad v4 at all six v3 points (V 10/12, h 0.05/0.073/0.12) |
| `dyad_hp_stable` | `dx_all_stable_ours` | == True | warn | open-loop longitudinal modes stable at every Dyad v4 check point (Dyad: stable everywhere in E1) |
| `dyad_np_diff` | `dx_np_diff_pct_mac` | abs<= 10.0 | warn | neutral point within 10 % MAC of Dyad v4 at the nominal point (x_NP 72 % MAC) |
| `dyad_cg_onset` | `dx_cg_onset_margin_vs_limit` | <= 2.0 | warn | our height-pitch instability onset is not LATER than Dyad v4 (54 % MAC at h/c <= 0.35): the model must not be more optimistic about aft CG |
| `tune_hp_zeta` | `tune_hp_zeta_min` | >= 0.3 | fail | closed-loop height-pitch mode damping >= 0.3 on every 12.5 m/s plant (h/c 0.2-0.5 and the 85 mm cruise); the tuner explicitly searches pitch-rate P / K_TH / height gains for it |
| `tune_hp_zeta_v10` | `tune_hp_zeta_v10` | >= 0.3 | fail (known open) | closed-loop height-pitch damping >= 0.3 at the Dyad v4 point (10 m/s, h/c 0.2, h 0.05 m; open loop zeta 0.02-0.03 at ~4.8 rad/s) |

### HEAVY
| id | metric | limit | sev | meaning |
|---|---|---|---|---|
| `sitl_done` | `sitl_all_completed` | == True | fail | all 5 SITL turns complete the 180 deg |
| `sitl_gap_fail` | `sitl_min_float_gap_mm` | >= 25.0 | fail | SITL min float gap >= 25 mm (hard) |
| `sitl_gap` | `sitl_min_float_gap_mm` | >= 30.0 | warn | SITL min float gap >= 30 mm (design margin) |
| `sitl_w4` | `sitl_tsc4_width_over_ref` | between 0.8..1.25 | warn | 20 deg turn width within 25 % of the 2026-12-06 SITL reference |
| `sitl_w5` | `sitl_tsc5_width_over_ref` | between 0.8..1.25 | warn | 45 deg pop-up width within 25 % of the reference |

**Known open gate (2026-12-06):** `servo_sf_13` / `servo_sf_16` fail on the **elevator only** (ES08MA II torque SF 2.9 @13 m/s, 1.9 @16 m/s; needs a stronger servo or longer horn). It is reported in every FAST report as KNOWN-OPEN until the design changes. All other channels pass SF >= 3.

## 6. Physical models + Julia controls tuning

**Actuator / propulsion models (stage `actuators`, FAST).** Output `work/actuators.json`: servo -3 dB bandwidth, lag, PWM/frame delay, rate limit, stall torque, per-surface hinge moment from CAD areas (`H = q S_f c_f (Ch_d d + Ch_a a)`), motor/EDF thrust lag, `source: dyad | interim`.
*Dyad ingestion contract* - the stage looks for `**/outputs/sA_airframe_servos/` (also `dyad/outputs/...`) and takes, in this order:
1. `actuators_for_pipeline.json` - same schema as `inputs/actuators_interim.json` (`servo.*`, `surfaces.*`, `propulsion.*`, `hinge_load_case`); any key present overrides the interim value;
2. `servo_bode.csv` (`freq_hz,mag_db,phase_deg`, surface deflection / command) -> -3 dB bandwidth and lag;
3. `propulsion_step.csv` (`t_s,thrust_frac`) -> thrust lag (63 % time).
When any of these exist `source = dyad` and the warn gate clears. *Ask Prompt A/B to emit these three files* (FMU export would replace 1-3; not available yet). Tested with a synthetic Bode (3.18 Hz) -> picked up.
*Propulsion from Dyad (live since 2026-12-06).* `lib/dyad_sync.py` (run.py pre-step; read-only scp from the compute node, skipped with `SNOOPY_NO_REMOTE=1`, best effort) mirrors `SnoopySystems/outputs/{s1_electrical,sA_airframe_servos,v4}` (list in `pipeline.json: dyad`) to `analysis/dyad_ingest_2026-12-06/outputs/`, converts `c_step_response_timeseries.csv` (contra, worst SOC) to `propulsion_step.csv` (`t_s,thrust_frac`; 63 % time 0.058 s matches the Dyad summary) and writes `propulsion_step_edf.csv` (EDF 0.238 s) and `propulsion_dyad.json` (chirp BW ~3.9 Hz contra, 1.09 Hz EDF). `actuators` reads, in order: the real path `SnoopySystems/outputs/sA_airframe_servos/` (on the compute node and the mirror) then the mirror; the motor lag is then `source = dyad` (`propulsion_source` metric, gate `propulsion_model_of_record`) **Prompt A2 (Dyad servo model of record) is ingested as of 2026-12-06 evening**: `sync_dirs` pulls `sA_airframe_servos` too; `actuators_for_pipeline.json` is deep-merged over the interim values (keys present win: lag, deadband, linkage efficiency, per-channel `bw_hz` / `torque_sf_16`, `surfaces_S337` kept verbatim), and `servo_bode.csv` (elevator, 13 m/s, alpha 0) is fitted as a first-order lag + pure delay (`actuators.bode_fit`: tau 16.2 ms + delay 22.5 ms, rms phase error 0.6 deg over 0.1-12 Hz; the Dyad Bode already contains the 50 Hz hold and 5 ms latency, so the tuner's servo delay = fit minus half a frame = 12.5 ms to avoid double counting the hold that the controller-frame delay already carries). `actuator_source = dyad`; Dyad torque SF (elevator 2.75 @13 / 1.81 @16 m/s) agrees with the python `servo_gate` numbers (2.89 / 1.91). The track-and-hold used for the 50 Hz hold in Dyad is irrelevant for the linear tuner. Per-case Bode files are named `servo_bode_<ch>_<split>_<speed>ms_a<alpha>deg.csv`; the tuner uses the representative elevator file.
The separate FAST stage `servo_gate` (split-study add-on: `lib/servo_gate.py`, `servo_model.py`, `servo_consts.json`) gates ES08MA II torque SF >= 3 and rate/reach per channel at 13 and 16 m/s from the CAD roll-up surface areas.

**Julia controls tuning (stage `controls_tuning`, MEDIUM, runs on a mini; ~10 s after first-time package install).**
`lib/plant.py` exports the linearised plant at the **85 mm GE cruise** plus h/c 0.2/0.3/0.5 (state space, `work/plant.toml`) from derivatives + params + actuators; `julia/controls_tuning.jl` (ControlSystemsBase for `ss`/`freqresp`; loops shaped in the frequency domain) tunes, in the structure actually flown (Lua `snoopy_popup.lua` + ArduPlane rate PIDs, 50 Hz, one frame of delay per cascade level):
* roll: `RLL_RATE_FF/P/I/D` + `SGT_K_PHI` (`RLL2SRV_TCONST = 1/K`); pitch: `PTCH_RATE_FF/P/I/D` + `SGT_K_TH`; GE height hold: `SGT_K_H`, `SGT_K_GAM_GE`, `SGT_I_GAM` (around the tuned pitch loops); speed: `SGT_K_V`, `SGT_I_V` through the motor lag.
* Design rules: PM >= 55 deg, GM >= 9 dB (gates 45 / 6), outer-loop closed-loop bandwidth <= 0.40 x servo (motor) bandwidth (gate 0.5), innermost rate loop <= 0.55 x servo bw (gate warn 0.5 / fail 0.7: with a 4 Hz servo the short period sits at 0.45 x servo bw - a real finding, see `servo_vs_sp` warn), cascade separation 3:1.
* Then **time-domain validation on all four h/c plants** with servo rate limit, travel clamp, 50 Hz sampling: roll step, 15 mm height step, 1 m/s speed step (also run with the *baseline* gains for the before/after table).
* Units: ArduPlane rate PIDs run in rad/s with output in notional-rad where 45 deg = full servo (AP_FW_Controller.cpp), so `gain_AP = gain_normalised * pi/4`. SCALING_SPEED (13) ~ cruise EAS (12.5) so scaler ~ 1.
* Artifacts: `work/tuned.parm` (ArduPilot + Lua lines), `tuned_sets.txt` (one-line `K=V` list), `loops_bode.csv`; results in `controls_tuning.json` and the report (table of PM/GM/bw per loop, before/after step tests, Bode figure).
* **HEAVY SITL flies the tuned gains** (appended to each scenario's env: `RLL_RATE_*`/`PTCH_RATE_*` go into `run.parm`, `SGT_*` are set over MAVLink by `fly_sitl.py`) when `controls_tuning` passed (`tuning.use_in_sitl` in `pipeline.json`); the SITL stage records `sitl_gains = tuned|baseline`.
* Julia deps: `julia/Project.toml` + `Manifest.toml` (ControlSystemsBase only). First run on a mini does `Pkg.instantiate()` into the user depot (~1-2 min, needs internet, no admin) - validated from an empty depot on the box. ModelingToolkit is not needed for this linear tuning (it is available on the compute node for the Dyad/FMU route).
* **Height-pitch damping (Dyad v4).** The GE height-pitch mode is lightly damped open loop (Dyad zeta 0.03 at ~5 rad/s, 10 m/s, h 0.05 m). `plant.py` adds the Dyad point as plant `v10_hc0p2` (10 m/s, h/c 0.2); the tuner estimates the closed-loop damping of that mode by a matrix-pencil fit of the linear regulation response (`hp_zeta`), searches the height gains with `zeta >= 0.3` as a hard requirement on every 12.5 m/s plant (gate `tune_hp_zeta`, fail), and runs a damping pass: pitch-rate P (acts like extra Mq) up to the gate margins (PM >= 45 / GM >= 6.5 dB) and a rate-loop bandwidth cap of 0.65 x servo bandwidth, K_TH softer if that helps. Physics: pitch-rate feedback damps the mode, a stiff attitude loop (4-5 rad/s, same as the mode) does not. With the Dyad servo (-3 dB 9.4 Hz) the 10 m/s point reaches zeta ~0.18-0.2 (baseline SITL gains 0.06-0.09; the limit is now the 50 Hz controller frame + servo delay, not servo bandwidth; a 100 Hz frame gave ~0.28 in a sensitivity run): gate `tune_hp_zeta_v10`, KNOWN OPEN, not loosened. Height loop crossover is only ~0.1 rad/s (15 mm step needs ~20 s): a remaining gap. The 10 m/s plant is exempt from the 25 s height-step convergence test (damping + boundedness only).
* **Out-of-GE (pop-up).** Dyad v4: phugoid unstable at h/c >= 0.85 at every CG (ground effect faded, Irodov margin 0.01-0.08 MAC). The 45 deg pop-up climbs to ~0.8-1 m (h/c 3-4), so pitch/speed hold must stay active above h/c 0.85. Our free-air model has the classical phugoid (no GE gradient above 0.5) and cannot confirm it (`dx_oge_*` metrics): HEAVY pop-up scenarios must run with pitch/speed hold on; this is a note, not a gate.
* **Dyad v4 cross-check (stage `dyad_xcheck`, MEDIUM).** `medium.py dyad_xcheck` rebuilds our linear model at the Dyad v3 case (1.534 kg, CG 47.6 %; v6.6 is 1.776 kg, 45 %) and compares the height-pitch mode (wn, zeta), max Re(lambda), neutral point / static margin, and the CG onset of height-pitch instability with `E1_eigen_check.csv`/`E2_sweep.csv`/`summary.md` (% differences in the report; warn gates `dyad_*`, not loosened). Current mismatch: wn -4 % at the nominal point (4.71 vs 4.91 rad/s) but up to 69 % at h/c 0.3-0.5 (ours unstable, Dyad stable); our NP is +11.5 % MAC aft of Dyad (83.9 vs 72.4); our instability onset is 48 % MAC (h/c 0.2) and 40 % (h/c 0.3) vs Dyad 54 %. Causes: OpenFOAM tables with finite-difference ground-effect gradients over coarse h/c steps (0.2/0.3/0.5) and no downwash lag / hull hydrostatics vs Dyad's lifting line + K_ge fit; mass/CG differ between v4 and v6.6. Treat our open-loop height mode as pessimistic, Dyad's as the reference for aft-CG limits: **gate `cg_aft_limit` (CG <= 54 % MAC fail) and `cg_aft_warn` (50 %)** come from Dyad.
* **Takeoff check (FAST).** v6.6 thrust line is 232.5 mm above the CG (Dyad v4: 224 mm). `takeoff_nose_down_moment_Nm` = static thrust x thrust-line height (9.3 N x 0.2325 m = 2.16 N m) vs the hull-fit limit 1.22 N m (Dyad E4, worst case) -> ratio 1.77; hydrostatic pitch stiffness 14.2 (Dyad) / 16.6 (CAD) N m/rad -> 8.7 / 7.5 deg nose-down at full throttle: gate `takeoff_nose_down` KNOWN OPEN. Dyad v4 has no planing / EDF-assist model (wing aero off below 0.02 m), so it cannot say whether the boat lifts off; the Julia EDF-assist takeoff model (stage `julia_takeoff`: planing lift, water-drag moment, EDF jets / EDF-assist, slipstream, z_T = 0.229 m from params) covers exactly that and does not nose in; a `dyadspec_s100_de-25` case replays the Dyad spec.
* **Control linkage arms are inputs** (`params.json: linkage`): defaults `inputs/linkage_default.json` (v6.6: elevator/rudder servo arm 12 mm / horn 13 mm, flap 13/13), overridden by the v6.7 design-of-record file `inputs/linkage.json` (optional; schema `{"elevator": {"arm_mm": 7.5, "horn_mm": 13.0, "kinematics": "parallel_arm"}, ...}`, also accepted: `arm_servo_m`/`arm_horn_m`; `kinematics` = `linear` surface = servo*arm/horn, or `parallel_arm` surface = asin(arm*sin(servo)/horn)), then by a `linkage` block in the mass JSON (`paths.mass_json_ref`, also `v67.linkage`) and then by `inputs/overrides.json {"linkage": {...}}` (v6.7 example: `inputs/linkage_v67.json` = elevator servo arm 7.5 mm, flap servo arm 8 mm). The merged block is stored in `work/params.json` (`linkage`), so the servo gate, the actuator stage and the SITL physics copy (`snoopy_physics_geom.py` calls `SM.set_linkage(params['linkage'])`; the `model/` copy of servo_model.py never needs to find linkage.json on the mini) all see the same arms and kinematics. `servo_model.set_linkage()` turns them into surface-deg-per-servo-deg (`R_ELEV`, `R_RUD`, `R_FLAP`) used by the servo gate, the actuator stage (surface rate limit, deadband in surface degrees, torque margin) and the SITL physics (via `SNOOPY_PARAMS`). With the v6.7 pair the python gate gives elevator SF 3.06 @16 m/s / 4.63 @13 (v6.6: 1.91 / 2.89), surface rate limit 297 deg/s (elevator) and the gates `servo_sf_*` pass. A Dyad `actuators_for_pipeline.json` without `chord_frac` (or `surfaces_per_servo`) no longer crashes the actuator stage: Dyad keys are deep-merged over the interim block and missing chord fractions default to the servo_consts value (0.3).
* **Lateral derivatives of record** are the OpenFOAM sideslip values in `inputs/laterals_cfd.json` (as-built tail, 13 m/s, h_w 85 mm, alpha 3, one-sided +5 deg, 2026-12-07): Cn_b +0.104 (band 0.08–0.13), Cl_b −0.097, CY_b −0.737 [OpenFOAM]. They replace the VLM laterals (and the old Cn_b = 0.05 what-if) in the geom backend, the servo/trim/tuner plants and SITL (`params.json: laterals_cfd`; VLM kept as `*_vlm`). `inputs/overrides.json {"aero_what_if": {"Cn_b"|"CY_b"|"Cl_b": ...}}` can still override any of them for a labelled sensitivity run. The `cn_beta_positive` gate now reads the of-record Cn_b (the OpenFOAM number), so it closes; raw VLM remains in `cn_beta_vlm_85mm`.
* **SITL gain source:** `SNOOPY_SITL_GAINS=dyad|julia|it7` (or `pipeline.json tuning.sitl_source`). `it7` is the baseline SITL parm + lua defaults (K_TH=3, K_H=1.5, K_PHI=3), file `inputs/gains_it7.txt`. Pop-up re-entry metrics: `sitl_<k>_reentry_min_float_gap_mm`, `_reentry_touch`, `_peak_h_mm`.
* **SITL host:** the ArduPilot SITL build exists only on the hosts in `pipeline.json hosts.sitl` (the compute node); the sitl job aborts with rc 3 (`NO_ARDUPILOT_SITL_BUILD_ON_THIS_HOST`) instead of silently producing no logs if started elsewhere. Dyad headless results: if `analysis/dyad_v6p4_headless_2026-12-06/tuned_gains.json` exists, the `dyad_block` stage compares it with the Julia gains (metrics `dyad_tuned_*`, never applied automatically); `analysis/dyad_prompt_v6p4_final_2026-12-06.txt` is in the stale-prompt watch.
* **Quick SITL validation of tuned gains:** `SNOOPY_SITL_RUNS="tsc1_lazy:75,tsc2_g5:60" python run.py heavy --override` flies only those scenarios truncated at the given sim time (hold + the start of one turn) on one free mini with the tuned gains; metrics `sitl_<k>_aborted`, `_t_end_s`, `_max_roll_deg`, `_h_dev_mm_max`, `_V_min_flying`, `_min_float_gap_mm`.
* Julia on the minis: the compute node has a user-level Julia 1.13.4 under `pipeline/tools/julia` (job.sh falls back to it); the compute node has the project dirs but no binary.
* Stage outputs are deleted before a stage runs, a failed tier is marked ERROR in the report and `gate_medium` is never evaluated on stale data.
* Caveats: when `actuator_source` is `interim` (no sA_airframe_servos found) gains are valid only for the 40 ms / 500 deg/s ES08MA II python model (a report note says so); with Dyad A2 ingested they are valid for the Dyad servo (lag 16 ms + delay) and the representative elevator Bode; linear models, not 6-DOF; yaw loop not tuned; deadband not modelled in the tuner.

**SITL physics (HEAVY).** `pipeline.json: heavy_physics.model`
* `geom` (default): the split study's `snoopy_physics_geom.py` (VLM/CAD-derived control derivatives, ES08MA II servo+linkage+hinge-load model, `--split S274|S310|S337|...`), staged as `model/snoopy_physics.py` of the scenario tree exactly like `run_scenarios_geom.sh` (original tree untouched). Its mass/CG are constants inside the file: `sitl_geom_mass` (warn) flags drift vs the CAD roll-up; until it reads `SNOOPY_PARAMS` (contract below), CG/mass changes are *not* propagated into SITL in this mode.
* `patched`: original `snoopy_physics.py` with the CAD roll-up (mass, inertia, ZCG, derivative lines, CG term in Cm, contact points) and the actuator model (lag + rate limit) patched in by `lib/physpatch.py` (every substitution must match exactly once or the stage stops).
Switch with `heavy_physics.model` / `heavy_physics.split`.

## 7. Adding a stage
1. Write `lib/<stage>.py` (or a function in `stages.py` / `fast.py` / `medium.py`): read upstream stages with `need('params')`, finish with `stage_out('<stage>', payload, metrics={flat name: number|bool|str}, notes=[...])`. Keep it deterministic (timestamps go to `.meta.json` automatically).
2. In `dodo.py` add `def task_<stage>()` using `stage(name, script, file_deps, doc, tier, where)`: list *every* input file (`W('params')` for upstream stages, source files, scripts) so hash change detection works; set `t['task_dep'] = ['gate_fast']` (medium) or `['gate_medium']` (heavy); add the name to `FAST` / the tier group task / the tier's gate task.
3. Add it to `STAGES[tier]` in `lib/report.py` (+ optional `KEY` row for the diff table).
4. Add gates to `gates.json` (`id, tier, metric, op (>=,<=,==,between,abs<=), value, severity, desc`; `known_open` text to mark a known failing design gate).
5. For remote stages use `remote_stage(...)` in `stages.py` (payload dir + `job.sh` + fetch `out/`); it handles queueing, locking, DEFERRED (exit 75).
6. `make plan` should show the new stage; run the tier; check the report.

## 8. Aero interface and the physics contract
* `derivatives` backend (`pipeline.json: aero.backend`): **`geom` (default since 2026-12-06)** = the split study's `snoopy_physics_geom.py` (OpenFOAM h/c tables + VLM-derived control / damping / stability derivatives for the flap/aileron split, nonlinear GE roll spring), fed with mass / CG / inertia / areas / surface areas from `work/params.json` via the `SNOOPY_PARAMS` env contract (unset = old standalone constants, so the original scripts still run). CG correction: `Cm += CL dxc`, `Cm_de *= arm ratio`, `Cm_q *= arm ratio^2`, `Cn_dr`/`Cn_r` likewise for the fin. `stub` is kept for comparison (`SNOOPY_AERO_BACKEND=stub`; frozen run in `baselines/stub_2026-12-06/`).
* **Split** (`S274` as-built | `S310` | `S337` | `S370` | `S400` | `FLAPERON`): `inputs/overrides.json {"split": "S337"}` or env `SNOOPY_SPLIT`; a what-if that changes surface areas / derivatives, not the CAD. The same params.json and split are exported to the HEAVY SITL physics (`sitl_split` metric), so FAST/MEDIUM/HEAVY use one aero model; the old `sitl_geom_mass` gate is gone.
* **What-if derivative override** `inputs/overrides.json {"aero_what_if": {"Cn_b": 0.05}}`: replaces the VLM weathercock derivative (VLM has no hull/float side area: Cn_b = -0.007 as built, which puts a RHP zero in aileron->roll-rate and makes the roll loops untunable). Labelled everywhere (`aero_what_if_active`, warn gate `aero_what_if_off`); the raw VLM value stays in `cn_beta_85mm` and the `cn_beta_positive` gate (KNOWN OPEN until an OpenFOAM sideslip run settles it).
* Interface (`work/derivatives.json`): `tables{h/c: CL0 CLa Cm0 Cma CD0 k ...}`, `by_hc` (per-h/c control/damping/stability/flap derivatives; consumers use `pcommon.view(D, key)`), `ge_roll_per_CL`, `ge_yaw_per_CL`, `thrust_max_N{V}`, `limits`, `ref`, `what_if`, `split`, `tags`.
* Interim actuator = ES08MA II model (`servo_model.py`: 25/s lag = 40 ms, 5 ms latency, deadband, linkage, hinge-load rate/torque). **Superseded by Dyad automatically** when `sA_airframe_servos/` exists (see 6).

## 9. Staleness guards
* `python run.py stamp-cad` records the CAD source hashes at the time the item-level mass CSV was exported; if sources change and the stamp does not, FAST warns `mass_csv_stale` (re-export CAD on a mini, then stamp). The CAD rebuild itself (cadquery on a mini) is advisory/not wired.
* `python run.py stamp-openfoam` records `aero_geometry_hash`; a changed aero geometry flags `openfoam_stale` (the h/c tables are then stale: rerun OpenFOAM on a mini).
* Dyad prompt parameter drift (mass/Iyy in prompts B/C vs roll-up) -> warn `dyad_stale`; `work/dyad_param_block.md` is the current parameter block.

## 10. Git
Repo root = project root; tracks sources only (`bootstrap_repo.py` is idempotent). Baseline tag **`baseline-v6.6`**; frozen baseline metrics in `baselines/v6.6/metrics.json` (first pipeline run + SITL numbers from `flight_sw/.../turn_metrics.json`). No remote configured (propose a private GitHub repo or a bare repo on a mini; not created without the owner's go-ahead).

## 11. First full run once the minis are free
1. `python lib/remote.py probe` - both minis must say `free`.
2. `make fast` (box, seconds) - expect PASS with KNOWN-OPEN cn_beta_positive, takeoff_nose_down and elevator servo SF (actuator source is dyad when sA_airframe_servos has synced).
3. `make medium` - ships `controls_tuning` and `julia_takeoff` to one free mini (first run installs ControlSystemsBase, ~1-2 min), box does linmodes/quickturn. Expect gates PASS with warns (rate-loop bw 0.5-0.55 of servo bw, servo/SP ratio 2.25, open-loop GE height mode).
4. `make heavy` - `sitl_turns` (5 scenarios, real-time lockstep: tens of minutes to ~1 h in total) on ONE mini with the tuned gains, geom physics; the other mini stays free for renders. Compare `sitl_*_width_over_ref` (0.8-1.25 gate) and `sitl_min_float_gap_mm`.
5. Read `runs/latest/report_*.md`; then `python run.py baseline` only if the owner wants the new numbers frozen as a baseline.
