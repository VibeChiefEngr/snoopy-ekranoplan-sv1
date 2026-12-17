# twin-julia progress
- [x] Julia 1.13.4 via juliaup; env with MTK 11.47, SciCompDSL, OrdinaryDiffEq, DataInterpolations, CSV/DataFrames, Plots, Optimization(+OptimJL), MTKStdlib, SymbolicIndexingInterface
- [x] scripts/export_ge_tables.py -> data/ge_tables.csv (W, WT, WEPT)
- [x] src/OrlyonokTwin.jl (components), src/analysis.jl (trim, eigs, tuning, replay, refit)
- [x] trim works (WT 6.0 deg, elev -2.5 deg, L/D 12.0); open-loop eigs: WT stable, W divergent (+3.09 1/s)
- [ ] run_all.jl full pass (gain grid search, sims, replay/refit, plots)  <- in progress 01:01
- [ ] README
- 01:25 controller: first-guess gains unstable (2 Hz). Found lightly damped GE pitch-heave mode (0.82 Hz, zeta 0.002 open loop); needs strong pitch-rate damping (Kd_th~1.2). Grid region updated. Running experiments in warm daemon (scripts/daemon.jl, scratch/).
- 01:33 first full pass in daemon OK up to refit; fixed NelderMead bounds (penalty), gust 1.0 m/s, wing-alone plot truncation. rerun cmd_06.
- refit demo: gust was unlogged disturbance -> refit biased; now flight A (calm) for refit, flight B (gust) for anomaly demo. cmd_09
- plot 2: gust no longer clipped, throttle in its own panel (cmd_10)
- 01:32 cold verify run started: verify_run.log
- 01:33 README written; smoke.jl removed (stale)
- 01:34 cold verify run (scripts/run_all.jl) completed OK, ALL DONE, results match daemon. README updated. daemon stopped. DONE.

## Phase 3: electrical + COTS sizing (Dec 03 07:32)
- started; plan: geometry dims -> hinge moments (py) -> part research -> src/electrical.jl + scripts/run_electrical.jl
- 07:38 control_surfaces.py -> data/control_surfaces.csv (thin-airfoil Ch, checked Cl_delta vs closed form 4.152). daemon (scratch_elec/) warming
- 07:40 src/electrical.jl written (battery Thevenin, APC-table prop + DC motor, EDF fan laws, servo DC model, hinge moments, bus sim); data/parts.csv BOM
- 07:43 src/electrical_experiments.jl + scripts/run_electrical.jl written; first run cmd_02
- 07:45 cmd_02 OK end-to-end. Fix: twin Tmax from electrical model (two-way coupling), battery trade scaled from sim. cmd_03
- 07:48 plots 6/7/8 fixes (mass bar per part, log torque axis, delivered thrust). cmd_04
- 07:50 README phase-3 section written; tail run -> 16 AWG (R +32 mOhm); cmd_06 rerun
- 07:53 cmd_06 OK; README numbers updated
- 07:53 daemon stopped; cold verify: run_electrical.jl -> verify_electrical.log, then run_all.jl -> verify_run2.log
- 08:00 VERIFIED: cold run_electrical.jl EXIT 0 (matches daemon); run_all.jl EXIT 0 (unchanged results); electrical_summary.pdf (7 pages); BOM URLs 200 (xfly-model.eu blocks curl, verified via web fetch). Phase 3 DONE.

## Phase 4: cameras, perception, airspeed, links (Dec 03 08:19)
- started; plan: research parts -> parts.csv sets (base/rec/perc) -> electrical.jl avionics by set -> rerun -> README + PDF + mermaid
- 08:19 researched: RunCam Thumb2 (n/a, 27g, 700mA), Caddx Peanut (n/a-290, 27g, 1A), DJI O4 Lite (n/a 8.2g, ~1.2A@5V), ARK Pi6X (n/a-785, 41g/53g w CM4)
- $(date +%H:%M) researched (all prices list, 2026-12-03): OAK-D Lite n/a/2.5-5W; Pi5 4GB n/a/~46g/~5-8W; Pi Zero 2W n/a/~1.75W; Pi Cam3 n/a; Pi GS cam n/a; Pi AI cam n/a; Pi6X n/a-785 (41g, 53g w CM4; 2 CSI; replaces ARK FPV+PAB); NRA24 radar n/a-269 (0.5-200 m); US-D1 n/a; Holybro DLVR DroneCAN airspeed n/a/100mA; Matek ASPD-4525 n/a-53/~3mA; Radiomaster Pocket ELRS n/a; Boxer n/a
- SCOPE UPDATE from the owner (t185-187, parent steer): vision-first (NO lidar; keep sonar/radar only as safety floor) + wave/wind adaptive cruise height (averaged + predicted), h_cmd=max(h_floor,h_min_GE+k_w*Hs+k_g*gust). Plan: src/adaptive_height.jl + scripts/run_adaptive.jl, test on gust-over-waves + sea states, plots 9/10; then BOM sets, power rerun, README, PDF, mermaid.
- 08:25 SCOPE REDUCED (the owner: ponds/bays, crawl-walk-run): adaptive height = minimal off-by-default hook + one calm vs light-chop demo; no sea-state study; rough water -> README 'run' phase. Focus calm-water: glassy-water sensing, gusts, cameras, airspeed, links.
- 08:48 PHASE 4 DONE (crawl/walk/run, calm water): lidar+ARK Flow removed (core BOM n/a); tiers crawl/walk/run in data/parts.csv; tier power in data/tier_power.csv (cruise 69.6/73.8/85.5/97.9 W; 30.1/28.4/24.4/21.2 min); adaptive-height hook src/adaptive_height.jl + scripts/run_adaptive.jl (off by default; results_adaptive.txt, plot 9); diagram plot 10 + docs/control_links.mmd; phase4_summary.pdf; README Phase 4. Radar dropped (NRA24 0.5 m min range, 95 g, 12 V); sonar goes on fin top.

## Rev 2.1 re-run (Dec 03 10:40)
- Updated: m 3.161 kg, Iyy 0.49 (inertia2.py), X_cg 0.520, d_te 0.1645, Cx0 0.043 (incl. wand 0.2 N), Cmq -23.2, CLde 0.744, Cmde -1.88 (rev 2 tail), NEW thrust-line moment (dz 0.301 m, nacelle above CG), contra Himax CR2816-1100 model (2 rotors, APC 8x6E data, rear inflow V+v_i, 20 A/rotor cap) in electrical.jl, control_surfaces.csv from shared_params (rudder 198 mm), ge_tables.csv from analysis/ge-vlm/results_rev2 (wing-alone from rev 1 sweep), parts.csv (Himax, props, wiring 250 g), AIRFRAME = CAD 1821 g.
- run_all.jl DONE (results.txt). run_electrical.jl started 10:21 (nohup, run_electrical_rev2.log; slow because the contra model solves two rotors per bisection step).
- 11:25 run_electrical rev2.1: first run (no flush) killed after 56 min of silence; re-started with flushing esay (run_electrical_rev2b.log). Stages done: contra check, coupling (14.28 N full throttle on 4S, 20 A/rotor cap), flight segments A/B/C. Mission bus + 45-min endurance sims run ~60-90 min (single thread, two-rotor contra bisection ~190 us/call; old single motor run used a warm daemon, 3 min).
- 11:30 run_electrical still running (pid 593731, started ~11:17). Mission (630 s) is done, written to run_electrical_rev2b.log. Waiting on endurance (takeoff + 45 cruise segments to 20% SOC) + tiers + mass/servo plots.
  - Cruise tail 73.7 W, total 79.3 W battery-side (was 69.6 W) because Cx0 0.043 + mass 3.161 kg (thrust 2.80 N vs 2.43 N).
  - Mission energy 19.81 Wh of 48.8 Wh; SOC 100% -> 60%; peak 112 A (33.9C) at EDF-assist takeoff; min Vbus 13.40 V.
  - Thrust headroom min Tavail/Tdemand = 1.1 (demand max 12.52 N, available >= 13.13 N).
  - Takeoff static 35.6 N (EDF 16.6 + tail 19.1) at 14.34 V, T/W 1.15 (hump W/5 = 6.2 N).
- run_all.jl already DONE (results.txt). Trim / Irodov / gust:
  - TRIM WT 15 m/s h_TE 50 mm: theta 6.59 deg, elevator -5.03 deg, X_cg 0.520 MAC, T 2.83 N, CL 0.658, CD 0.0602, L/D 10.9.
  - IRODOV WT h=0.153 MAC alpha 6.6: X_theta 1.001, X_h 0.518, SSM +0.483 MAC.
  - HEIGHT STEP 50->70 mm: 90% rise 4.88 s, overshoot 8%, 2% settling 7.00 s.
  - GUST 1-cos 1.0 m/s up, 0.4 s: max h 123.8 mm, min h 18.5 mm (dip of 31.5 mm from 50 mm), peak pitch 0.62 deg, back within 2 mm by t=6.96 s.
- VLM (analysis_rev2.py, plots_rev2/): allowable CG 0.39-0.76 MAC (801-921 mm); design 843.6 mm = 0.520 MAC is in range, 0.335 MAC (110 mm) ahead of X_theta min 0.855 (x 953 mm). Side view: analysis/ge-vlm/plots_rev2/side_view_cg_np.png. No ballast.
- 11:41 ENDURANCE (pid 593731 still running, now on perception-tier re-sims): takeoff + cruise waves/gusts, 79.3 W avg: 25.8 min of cruise to 20% SOC on the 3300 mAh pack (was 30.1 min at 69.6 W). Loaded bus reaches 3.5 V/cell after 31.2 min. 5000 mAh scaled ~39.1 min; 2200 mAh ~17.2 min. Tiers next (~4x the same bus sim).
- 11:50 Reporting with official endurance 25.8 min (3300 mAh). Perception-tier bus re-sims still running in pid 593731; tier minutes below are scaled from 79.3 W cruise + the avionics deltas (crawl ~24.5, walk ~21.5, run ~19.0 min). 5000 mAh scaled 39.1 min, 2200 17.2 min. Official TIER lines will land in run_electrical_rev2b.log / results_electrical.txt when the process finishes. Plots from run_all already at twin-julia/plots/1-4 (rev 2.1); electrical plots 5-8 still the 08:39 rev-1 set until this run exits.
