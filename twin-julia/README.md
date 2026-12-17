# Orlyonok 1:30 ekranoplan, Julia digital-twin seed (longitudinal 3-DOF)

A plain ModelingToolkit (MTK v11) model of the A-90 Orlyonok RC model in ground effect, built as acausal
components so it ports straight to Dyad. It includes trim, linear stability, closed-loop
ArduPilot-style height hold, step/gust/wave responses, and digital-twin hooks (log replay, residuals, parameter refit).

The ground-effect aerodynamics come from the Python VLM in `../analysis/ge-vlm/`.

## How to run

```bash
# one-off: Julia + packages (already done on this box)
curl -fsSL https://install.julialang.org | sh -s -- -y        # juliaup, Julia 1.13.4
cd twin-julia && julia --project=. -e 'using Pkg; Pkg.instantiate(); Pkg.precompile()'

# regenerate the GE tables from the Python VLM results (only if the VLM changes)
python3 scripts/export_ge_tables.py          # -> data/ge_tables.csv

# everything: trims, eigenvalues, gain tuning, responses, replay+refit, plots, results.txt
GKSwstype=100 julia --project=. scripts/run_all.jl     # ~2 min with precompiled packages (first-ever run ~6 min, mostly compilation)
```

**Dev loop without recompiling:** `julia --project=. scripts/daemon.jl &` keeps a warm session. Each file you
drop in `scratch/cmd_N.jl` runs once, with output in `scratch/cmd_N.out`, and `sys` and `plane` stay in scope.
(In VS Code or the REPL, `include("scripts/run_all.jl")` once, then re-`include` `src/experiments.jl` or parts of it.)

## Files

| path | what |
|---|---|
| `src/OrlyonokTwin.jl` | components: `BodyPort` connector, `RigidBody`, `Gravity`, `GEAero`, `Thrust`, `Elevator`, `HeightHold`, assembly `Orlyonok`, `build_model()` |
| `src/analysis.jl` | `trim`, `irodov_from_tables`, `make_problem`, `eigs_at`/`modes_table`, `tune_gains`, `make_log`, **`replay`**, `cost` |
| `src/experiments.jl` | the study run by `run_all.jl` (writes `results.txt` and `plots/`) |
| `data/ge_tables.csv` | CL, CDi, Cm_LE vs (h/MAC, alpha) for W = wing alone, WT = wing + T-tail, WEPT = wing + float endplates (gap 25 mm) + tail |
| `data/synthetic_flight*.csv` | example logs in the replay format (A: calm air, height step; B: plus an unlogged gust) |
| `results.txt` | all numbers below |
| `PROGRESS.md` | build notes |

## Model

**Axes and units:** SI throughout (m, s, rad, N, kg). Body x points forward and **z points up** (not the
aerospace z-down), and θ is nose-up positive. Elevator is **trailing-edge-down positive**, so CL_δe > 0 and Cm_δe < 0.
Height `h` is wing trailing-edge clearance; `hbar = h/MAC` with MAC = 0.327 m. X positions are fractions of MAC aft of the MAC leading edge.

**Connector `BodyPort`:** potentials (x, z, θ), flows (Fx, Fz, My). This is the same shape as a planar-mechanics frame,
so swapping in a Dyad or Multibody planar body later is mechanical work. Each force component attaches to the body port.

| component | content |
|---|---|
| `RigidBody` | m = 3 kg, **Iyy = 0.39 kg m² (estimate:** assumed pitch radius of gyration k_y = 0.36 m for a long fuselage plus T-tail; *measure it with a bifilar pendulum*). u̇ = Fx/m + q w, ẇ = Fz/m − q u, Iyy q̇ = My |
| `Gravity` | m g |
| `GEAero` | VLM table lookup, bilinear in (log h̄, α), blended as free-air + `kge`·(GE − free-air). `kge` is the GE-strength fudge factor (1 = VLM) and is a refit parameter. Drag CD = **Cx0 (0.037)** + CDi(h̄, α). Damping Cmq = −16.8 (tail volume estimate). Elevator CLδe = 0.60, Cmδe = −1.47 /rad. h_TE = z_cg − 0.1875 sin θ. Inputs: 1−cos vertical gust; sinusoidal waves seen by the aero (optional) and/or by the rangefinder; optional **EDF-assist** (power-augmented ram) lift = K·T/h̄ (crude, off by default) |
| `Thrust` | T = Tmax·throttle with Tmax = 12 N (estimate) and a 0.15 s first-order lag |
| `Elevator` | servo with a 0.04 s first-order lag, ±20° |
| `HeightHold` | ArduPilot-style cascade: height PID → pitch demand (trim ± 8°) → pitch PI-D → elevator; airspeed PI → throttle; **height target − 14 mm per m/s above V_ref** (the GE feed-forward from the VLM binding); `openloop = 1` switches the elevator and throttle to the logged values for replay |

**Assumptions:**
- The aero is quasi-steady: tables are indexed by α = θ − flight-path angle. Pitch and incidence are not separated beyond that, and there is no unsteady wake, which matters at the 2.5 Hz wave encounter.
- The hull and floats only matter through the WEPT tables. Water contact, spray and hydrodynamics are not modelled, so the model is valid only while airborne.
- Table points outside α 2–8° are quadratic extrapolations, flagged `extrap` in the CSV.
- Free air is stored as h̄ = 3.

## Results (V = 15 m/s, h_TE = 50 mm)

**Trim** (Newton solve in plain Julia, cross-checked against the MTK RHS, residual ~2e-15):

| config | θ = α | elevator | X_cg | thrust | CL | L/D |
|---|---|---|---|---|---|---|
| wing + T-tail (WT, used for everything below) | 6.02° | −2.49° | 0.45 MAC | 2.45 N (throttle 0.20) | 0.625 | 12.0 |
| wing + floats + tail (WEPT) | 4.89° | −1.58° | 0.45 | 2.17 N | 0.627 | 13.5 |
| wing alone (W, CG chosen to trim) | 6.62° | 0 | 0.262 | 2.42 N | 0.625 | 12.1 |

**Verification against the Python VLM / Irodov criterion** (from the tables at h̄ = 0.153):
- SSM = X_θ − X_h is **+0.338** for WT (Python +0.332), **−0.105** for W (Python −0.079), and **+0.299** for WEPT (Python +0.309).
- Wing alone has an open-loop divergent root of +3.09 1/s (doubling time 0.22 s). It stays divergent for every CG from 0.15 to 0.45 MAC (max Re +2.8 to +3.7), so no CG position fixes it, as Irodov predicts. In the open-loop sim it reaches the water at 4.8 s.
- Wing + tail is statically stable (plot 1).

**Open-loop modes, WT:**
- **GE pitch-heave mode: 0.82 Hz, ζ = 0.002, almost undamped.** It is mostly heave plus pitch at nearly constant α. The aerodynamic damping in the model comes only from Cmq and lift-curve heave damping, which is why it is so small. This is the main thing to check in flight test.
- Speed mode τ = 9.6 s.
- Short period 1.87 Hz, ζ = 0.53.
- Thrust lag 0.15 s, servo 0.04 s.

**Closed loop** (tuned by grid search over the gains plus eigenvalues; tuned gains Kp_h 1.0, Ki_h 0.3, Kd_h 0.1, Kp_θ 0.2, Ki_θ 0.3, Kd_θ 1.2, Kp_v 0.25, Ki_v 0.15):
- Least-damped mode: pitch-heave at 1.08 Hz, ζ = 0.29. Strong pitch-rate damping (Kd_θ) is what tames it.
- Slowest pole τ = 2.5 s.
- **Height step 50 → 70 mm:** 90 % rise 4.1 s, 7 % overshoot, 2 % settling 7.0 s.
- **1 m/s 1−cos up-gust (0.4 s):** h ranges 16–125 mm, peak pitch deviation 0.75°, back within 2 mm by 4.2 s after the gust. At 1.5 m/s the minimum clearance is 2 mm, so it nearly touches.
- **Waves ±10 mm, 6 m (2.5 Hz encounter), sensor sees the waves:** the true height stays at 49.9–50.2 mm, so the loop is too slow to chase the rangefinder. That is good. When the aero also sees the waves, local clearance is 38–63 mm.

**Digital twin (replay + refit):**
- Synthetic flight A uses truth kge = 0.80 and Cx0 = 0.045, plus sensor noise (2 mm, 0.3°, 0.2 m/s).
- Open-loop replay on the logged elevator and throttle with the nominal parameters drifts badly: RMS h 52 mm, V 0.59 m/s.
- Nelder-Mead refit (117 iterations, 2.5 s) recovers **kge = 0.8007 (+0.1 %) and Cx0 = 0.04501 (+0.02 %)**. The replay residuals then drop to the sensor-noise level (2.05 mm, 0.29°, 0.19 m/s).
- Flight B adds an unlogged 1 m/s gust. The refit twin's height residual jumps from 1.9 mm RMS to 71 mm at the gust, which shows the twin works as an anomaly or disturbance detector.
- *Lesson learned while building this:* the first refit included the gust in the fitted flight. That biased the result (kge 0.93, +16 %) because the twin can't explain an unmeasured disturbance. Fit on calm segments, or add a disturbance-estimation state.

Plots (`plots/`):
1. `1_open_loop_stability.png`: wing alone diverges, wing + tail is stable (the Irodov check).
2. `2_closed_loop_step_gust_wave.png`: height step, gust, and waves with height, pitch, elevator, airspeed and throttle. **Best overview.**
3. `3_wave_surface.png`: rangefinder vs true height vs local clearance over waves.
4. `4_replay_refit.png`: log vs nominal twin vs refit twin, plus the gust residual. **Best digital-twin plot.**

## Replay your own flight log

Provide a CSV with columns `time,h_rangefinder,pitch,airspeed,throttle,elevator`:
- time in s
- h_rangefinder in m (TE clearance)
- pitch in rad
- airspeed in m/s
- throttle 0–1
- elevator in rad, TE-down positive, **servo command**

```julia
include("scripts/run_all.jl")        # or the daemon
using CSV, DataFrames
log = CSV.read("myflight.csv", DataFrame)
sol, res, prob = replay(sys, trWT, log; pars = [sys.aero.kge => 1.0, sys.aero.Cx0 => 0.037])
cost(res)          # ≈ 3 × number of rows means "explained down to sensor noise"
```

Then reuse the `obj`/Nelder-Mead block in `src/experiments.jl` to refit any parameters, e.g. Iyy, Cmq, CLδe/Cmδe, Tmax, kge, Cx0.

From ArduPilot DataFlash:
- rangefinder: `RFND.Dist`
- pitch: `ATT.Pitch` (deg → rad)
- airspeed: `ARSP.Airspeed`
- throttle: `RCOU` throttle channel, normalised
- elevator: `RCOU` elevator PWM → rad, from a bench calibration

`pymavlink`'s `mavlogdump.py --format csv` gets you most of the way. Trim the time to an airborne, in-GE segment.

## Porting to Dyad

The structure is deliberately 1:1 with Dyad:
- Each `@mtkmodel` (SciCompDSL syntax: `@parameters`, `@variables`, `@components`, `@equations`, `connect`) becomes a Dyad `component`, with `parameter`, `variable` and `relations`.
- `BodyPort` becomes a Dyad `connector` with potentials x, z, θ and flows Fx, Fz, My. Better still, replace `RigidBody` + `BodyPort` with the planar frame and body from Dyad's Multibody library, which has the same variable set.
- The registered functions (`ge_lookup`, `gust_w`, `replay_in`) become Dyad external Julia functions, or interpolation/table blocks (MTKStdlib `Blocks.Interpolation`, i.e. DataInterpolations under the hood). The CSV tables move unchanged.
- `HeightHold` can be rebuilt from the Dyad/MTKStdlib `Blocks` (`LimPID`, `Limiter`, `FirstOrder`). It is written as equations here to keep the ArduPilot structure visible.
- Analysis (trim, linearisation, refit) maps to Dyad analyses (`TransientAnalysis`, linearisation) or stays in Julia scripts calling the generated model.

**ModelingToolkitStandardLibrary check:** ver2.29's `Mechanical` has translational, rotational and a minimal `MultiBody2D.Link` only. There is no planar rigid body with a free 3-DOF joint and external force ports, so it doesn't fit this model. The proper library is the Dyad vendor's **Multibody.jl**, which is what Dyad uses. I didn't install it here; it's worth trying in Dyad once the planar model is ported. The MTKStdlib `Blocks` are fine for the controller.

## Next steps: live twin and embedding

- **Live MAVLink:** stream ATTITUDE, RANGEFINDER/DISTANCE_SENSOR, VFR_HUD and SERVO_OUTPUT_RAW over a telemetry radio. Either use `pymavlink` in Python and feed the same arrays, or use the Julia `MAVLink.jl`. Run `replay` on a sliding 5–10 s window with warm-started refits of kge, Cx0 and pitch damping. Residual spikes flag gusts, spray hits, or model error. The model RHS is cheap: a 12 s replay solve takes ~16 ms on this box (refit solves average ~16-20 ms), so real-time on a laptop or the GPU rig is easy. For many parallel what-if or ensemble runs, the GPU rig can take `EnsembleProblem` with `DiffEqGPU`.
- **On-board / C:** compile the model RHS plus a fixed-step integrator into a C-callable library with `juliac` (Julia ≥ 1.12, `--trim`) or PackageCompiler `create_library`, or embed via `libjulia` (`jl_init`, `jl_eval_string`). Alternatively, export the generated equations with `Symbolics.build_function(...; target = Symbolics.CTarget())` into plain C for a companion computer or an ArduPilot Lua/C++ path.
- **Feeding AI-in-the-loop and gain adaptation:** the refit twin plus `eigs_at` gives on-line damping of the pitch-heave mode, so gains (Kd_θ, Kp_h, Kff) can be scheduled from measured kge, speed, or wave state before the autopilot gets them.

## Limitations and problems

- Iyy, Tmax, Cmq and the elevator derivatives are estimates. Iyy and Cmq set the pitch-heave damping, so measure or identify them first.
- The very lightly damped open-loop GE pitch-heave mode (ζ ≈ 0.002) is probably under-damped in the model, because it has no unsteady or wake damping and no hull/water damping. Treat it as a flight-test identification target.
- The model is longitudinal only: no roll, yaw, or turns in GE.
- The refit demo is self-consistent (the synthetic data comes from the same model structure), so it proves the pipeline, not the physics.
- Cold start costs ~6 min of compilation. Use the daemon or REPL, and juliac/sysimages later.

---

# Phase 3: electrical system, servo demand and COTS sizing

`julia --project=. scripts/run_electrical.jl` (~2–3 min). It is separate from `run_all.jl` and doesn't touch its outputs.
Results go to `results_electrical.txt`, `data/{bom,power_budget,servo_sizing,mission_electrical}.csv`, plots 5–8 and `electrical_summary.pdf`.

| file | what |
|---|---|
| `scripts/control_surfaces.py` | control-surface geometry from `ge-vlm/geometry.py` plus 2-D thin-airfoil (Glauert) hinge coefficients, giving `data/control_surfaces.csv` (check: Cl_δ = 4.152 matches the closed form) |
| `src/electrical.jl` | models: LiPo Thevenin pack, power bus, tail motor + APC prop (APC PER3 data in `data/apc/`), bow EDF fan laws, hobby-servo DC-motor model, hinge moments, avionics loads, `simulate_bus` |
| `src/electrical_experiments.jl` | mission build, coupled run, power/servo/mass budgets, plots |
| `data/parts.csv` → `data/bom.csv` | BOM with part, qty, unit/total mass, price, URL, notes (URLs checked 2026-12-03) |

## Architecture (chosen parts)

| function | part | qty | each | notes |
|---|---|---|---|---|
| flight controller | **ARK FPV** (ArduPilot, H743, 9 PWM, CAN, 3–12S) | 1 | n/a | 7.5 g, 0.5 A @ 5 V |
| ESC | **ARK 4IN1 ESC** (ARK32, bidirectional DShot, current sensor) | 1 | n/a | 50 A cont / 75 A burst per motor. Ch1–2 drive the bow EDFs, ch3 the tail motor (16 AWG 3-phase run, 1.2 m), ch4 is spare |
| battery monitor + 5 V | **ARK 12S PAB Power Module** (INA238, 5.2 V 6 A) | 1 | n/a | powers radio, rangefinders, GPS and CANnode, offloading the FC's 2 A rail. Its Molex CLIK-Mate output needs an adapter to the FC I2C |
| tail I/O | **ARK CANnode** (DroneCAN → 8 PWM) | 1 | n/a | elevator L/R and rudder at the fin. The FC has 9 outputs but there are 12 actuators |
| GPS / compass | **ARK SAM GPS MINI** (M10) | 1 | n/a | ground speed for wind estimation, RTL |
| height safety floor | **MaxBotix MB7040** I2CXL-MaxSonar-WR (IP67) | 1 | n/a | 20–765 cm, ≤40 Hz, 3.4 mA. Mounted on the fin top (see Phase 4) |
| telemetry | Holybro SiK Radio V3 100 mW (pair) | 1 | n/a | 100 mA TX |
| RC receiver | RadioMaster RP1 Ver.2 ELRS | 1 | n/a | |
| servo supply | **Holybro UBEC 12A**, set to 7.2 V | 1 | n/a | 12 A cont / 24 A burst |
| elevator (2 halves) | **Savox SV-1250MGP** HV mini | 2 | n/a | 7.5 kgf·cm, 0.097 s/60° at 7.2 V, stall 1.94 A |
| rudder, flaps ×2, ailerons ×2, outlets ×2 | **KST X10 Mini V8** 10 mm HV | 7 | n/a | 6.6 kgf·cm, 0.123 s/60° at 7.2 V |
| bow EDF-assist engines | **XFly Galaxy 50 mm 12-blade EDF**, 4S 4600 KV | 2 | n/a | 900 gf / 40 A / 592 W each |
| cruise engine | **SunnySky X2216 V3 880 KV** + **APC 9x6E** | 1 | n/a + n/a | |
| battery | **CNHL 4S 3300 mAh 40C** | 1 | n/a | 369 g, 48.8 Wh |

Core BOM is **≈ n/a** (was n/a before the lidar was dropped for the vision-first build), of which ARK boards are n/a. Electrical mass is **1.20 kg**. Cameras, airspeed and perception are separate add-on tiers (Phase 4).

PWM allocation:
- **FC:** M1–M3 DShot through the 4IN1 (EDF L, EDF R, tail motor), plus aileron L, aileron R, flap L, flap R, and the outlets on a Y-lead (they move together).
- **CANnode:** elevator L, elevator R, rudder.
- Confirm the exact output count against ARK's ArduPilot pinout before wiring.

**Height over water:** superseded by the vision-first decision, see Phase 4. The phase-3 lidar (TFmini-S) and the ARK Flow option were removed from the BOM.

## Model and coupling

```
flight twin (MTK, tuned height hold) ──thrust demand, elevator δ & rate, α, q, V──▶ electrical model
       ▲                                                                              │
       └──── Thrust.Tmax = full-throttle tail thrust at 15 m/s on the loaded bus ◀────┘   + headroom check every sample
```

- **Battery:** 4S LiPo Thevenin model: OCV(SOC) is a typical LiPo curve; R0 = 22 mΩ (pack + connectors); one RC pair, 12 mΩ / 1700 F (τ = 20 s). Temperature is ignored. Constant-power loads are solved algebraically for V_bus each step, integrated with Heun at 10 ms.
- **Tail propulsion:**
  - APC 9x6E C_T(J) and C_P(J) from APC's PER3 file (8000 rpm block).
  - DC motor model: Kv 880, R 89 mΩ + 32 mΩ for the 16 AWG tail run, I0 0.5 A. ESC efficiency 95%.
  - The model comes within 4–8% of SunnySky's published 9x6E point at 11 V terminal voltage (867 gf / 12.5 A vs 900 gf / 13.6 A), which suggests that table point was measured on 3S.
- **EDFs:** fan laws from the datasheet point: thrust ∝ (u·V_bus)², power ∝ (u·V_bus)³, with momentum ram drag.
- **Servos:** DC-motor torque–speed line from the datasheet stall torque and no-load speed. Supply current = idle + duty × motor current, with motor current interpolated between no-load and stall current. The KST stall current isn't published, so it is estimated (1.35 A) from the Savox's measured line efficiency (0.57).
- **Hinge moments:**
  - H = (Ch_α·α + Ch_δ·δ)·q·S_f·c_f. Thin-airfoil Ch_δ ≈ −0.95/rad and Ch_α ≈ −0.35/rad (after the 3-D factor).
  - No aerodynamic balance; 1:1 horn/arm linkage.
  - Thin-airfoil theory over-predicts real hinge moments by about 1.3–2×, so this is conservative *before* the 2× safety factor.
  - Elevator incidence = α + i_t (−2°) + q·l_t/V, with downwash ignored.
  - Flaps during EDF-assist also carry the cushion pressure: 1.5 × W/S × (1 − (V/15)²) on the underside.
  - Each outlet carries jet thrust × 10 mm pivot offset + 20% friction.

**Mission** (10.5 min):
1. Arm, 10 s.
2. **EDF-assist takeoff, 15 s.** This is prescribed, because the twin has no hydrodynamics. Both EDFs and the tail motor run at full power, flaps 30° and outlets 30°, while V ramps 0 → 15 m/s.
3. Cruise, 5 × 60 s: twin with ±10 mm × 6 m waves seen by both the sensor and the aero, plus a 1 m/s gust.
4. **Figure-8s, 3 × 40 s, longitudinal approximation:** Cx0 × 1.35 for sideslip, control and bank drag; 10° rudder and 6° aileron reversing every 20 s; 0.7 m/s gust.
5. Low & fast, 40 s: twin with V_ref 18 m/s and h 40 mm.
6. Cruise, 2 × 60 s.
7. Landing, 20 s: tail motor off, 15 → 3 m/s, EDF-assist-cushioned touchdown with EDFs at 40% and flaps 30°.

## Results (see `results_electrical.txt`)

- **Cruise power ≈ 70 W** at the battery: tail motor 64 W, avionics 5.8 W, servos 0.6 W. Figure-8s take 87 W and low & fast 105 W. At cruise the tail system draws 7 A at 6900 rpm with propeller efficiency 0.71.
- **EDF-assist takeoff:**
  - ≈ 1.22 kW and a peak of 101 A (31C). The bus sags to 13.8 V (3.45 V/cell).
  - Static thrust is 30.3 N (EDFs 17.1 N + tail 13.2 N), so T/W ≈ 1.03, against an estimated hump drag of W/5 ≈ 5.9 N.
  - That leaves plenty of margin: the EDFs could run at about 60–70% for EDF-assist. The book's Table 8.1 trade-off (K_PAR·h vs T_r) will set this once the flap gap is chosen.
- **Endurance:** **≈ 30 min of cruise to 20% SOC** with the 3300 mAh pack. The mission above uses 17.7 Wh (100 → 65%). The 2200 pack gives about 20 min, the 5000 about 45 min (+171 g).
- **Thrust headroom:**
  - The tail motor delivers 9.95 N at 15 m/s and ≥ 8.9 N at 18 m/s on a sagged bus, about 4× the cruise demand. Motor current stays ≤ 22 A against its 32 A/30 s rating.
  - The flight twin had assumed Tmax = 12 N. It now takes 9.95 N from this model, and the low & fast acceleration just fits (available/demand ≈ 1.0).
- **Servos** (design load = 2 × max of mission and max-deflection cases at 20 m/s, |α| 8°):

| surface | servo | design | available at 7.2 V | margin over the 2× load |
|---|---|---|---|---|
| elevator (each) | Savox SV-1250MGP | 2.5 kgf·cm | 7.5 | 3.0× |
| rudder | KST X10 Mini | 4.0 | 6.6 | 1.7× |
| flap (each, EDF-assist cushion) | KST X10 Mini | 4.7 | 6.6 | 1.4× |
| aileron (each) | KST X10 Mini | 1.9 | 6.6 | 3.4× |
| bow outlet (each) | KST X10 Mini | 2.2 | 6.6 | 3.1× |

- **Servo rates:**
  - The twin's elevator needs at most 30°/s, during the gust; its RMS is 2.9°/s, and it moves faster than 10°/s only 0.7% of the time. Available at load is ≥ 500°/s.
  - **Bandwidth isn't the limiter.** The closed-loop least-damped mode (1.08 Hz) goes from ζ 0.30 with a servo τ of 0.02 s to ζ 0.25 at 0.15 s. Hobby digital servos are about 0.02–0.03 s.
- **BEC:** mission peak 0.27 A, RMS 0.09 A at 7.2 V. Even with all 9 servos stalled at once (13.4 A), the load is within the UBEC's 24 A burst rating.
- **Mass:** electrical 1.20 kg (battery 369 g, wiring ~220 g, servos 220 g, propulsion 260 g) + airframe *estimate* 1.34 kg = **2.54 kg**. That leaves ~0.46 kg against the 3 kg target, for CG ballast, a bigger pack, or structure.
- **Flight finding:** with ±10 mm waves under the aero *and* a 1 m/s gust, local clearance drops to **~5 mm**. Gusts over waves are the design case for the height loop (raise h_cmd in chop).

**Assumptions and limits:**
- Control-surface spans, chord ratios and fin size are estimates from A-90 drawings (`control_surfaces.py`).
- Takeoff and landing are prescribed; there is no hull or water model.
- Turns are a longitudinal drag proxy.
- The battery is a generic LiPo curve with no temperature effect.
- The KST stall current and some avionics currents (CANnode, RP1, ESC logic) are estimates.
- Airframe masses are estimates.
- Prices are list prices on 2026-12-03 and exclude shipping and tax.
- Long 3-phase runs to the tail motor (16 AWG, 1.2 m: ~0.7 V or ~4% drop at full power, 0.2 V in cruise; included in the model) are acceptable, but twist the leads.


# Phase 4: cameras, vision, airspeed, control links (calm ponds and bays)

**Scope: crawl, walk, run.** The owner will fly over ponds and bays with almost no waves, so this phase is built for calm water. Rough water is deferred.

| phase | what | status |
|---|---|---|
| **crawl** | base + tail camera + pitot airspeed + ELRS handheld. Manual, map-mission and text-command flying. Gust robustness from airspeed + GPS wind estimate | BOM tier `crawl` |
| **walk** | + bow camera + Raspberry Pi 5 with a forward Pi camera for shoreline/obstacle/wind-patch vision | BOM tier `walk` |
| **run** (later) | rough water: wave estimation from video, adaptive cruise height on by default, stereo/NN camera, live FPV | BOM tier `run` (listed, not sized) |

Run: `julia --project=. scripts/run_electrical.jl` (all tiers, writes `data/tier_power.csv`), `julia --project=. scripts/run_adaptive.jl` (demo), `python3 scripts/make_diagram.py`, `python3 scripts/make_phase4_pdf.py`.

## Height sensing without lidar (calm water)

- **Vision-first, as requested.** Lidar is out of the BOM. The forward camera does shoreline, obstacles, birds/boats, and the wind-ripple patches ("cat's paws") that arrive a few seconds before a gust.
- **The honest limit.** A camera cannot measure 50 mm of height over glassy water: there is no texture, only mirror reflections. Vision cannot supply the height number. It supplies *what is ahead*.
- **Height reference = sonar on the fin top + twin.** The MB7040 sonar is blind below 20 cm, so it cannot sit on the hull. It goes on top of the T-tail fin about 0.4 m above the water (the tail plane is 11 m / 30 = 0.37 m above the wing TE plane in `geometry.py`) and reports fin-top-to-water distance. Ultrasound reflects well off flat water; 1 cm resolution is a floor/drift reference, not a 5 mm height-hold sensor. Pitch-correct it with the IMU and set `RNGFND1_POS_*` for the offset. The height-hold law itself is custom (companion or Lua), since stock ArduPilot Plane height control is not ground-effect aware.
- **Speed-to-height feedforward** from the twin: about +14 mm of height per +1 m/s, so airspeed is a height-hold input, not only a safety item.
- **Barometer: use only for slow drift.** The cushion and the ground-effect pressure field corrupt static pressure near the hull.
- **Radar altimeter dropped.** The NRA24 (listing: 95 g, 12 V, 2 W, 0.5 m minimum range as researched) cannot see inside 0.5 m and the fin top is about 0.4 m, so it is not useful here. Revisit on a mast in the run phase.
- **Honest gap:** nothing cheap measures 50 mm directly. The first flight tests should fly higher (60-70 mm) with the sonar logged, then use the logs to refit the twin's height estimate (replay/refit already exists).

## Recording cameras, perception, airspeed

| tier | part | g | $ | 5 V draw | why |
|---|---|---|---|---|---|
| crawl | RunCam Thumb 2 (tail) | 27 | 119.99 | 0.7 A max | 4K record, no battery, UART/PWM record trigger from the FC, 155° class view |
| crawl | Matek ASPD-4525 + pitot | 3.5 | 36.58 | 5 mA | I2C airspeed; mount on a boom outside the EDF-assist cushion flow, ahead of the wing LE |
| crawl (ground) | RadioMaster Pocket ELRS | - | 71.50 | - | handheld with ELRS for the RP1 |
| walk | RunCam Thumb 2 (bow) | 27 | 119.99 | 0.7 A | forward record |
| walk | Raspberry Pi 5 4GB | 46 | 110.00 | ~1.2 A modelled (5 A rail rating) | vision + MAVLink bridge + safety monitor |
| walk | Pi Camera Module 3 | 3 | 25.00 | ~0.1 A | forward vision; Wide 120° variant exists; global-shutter camera if rolling shutter smears |
| walk | cabling, SD cards, mounts | 25 | 30.00 | - | estimate |
| run | OAK-D Lite, DJI O4 Air Unit Lite (needs goggles), Holybro DroneCAN DLVR airspeed | 108 | 481 | +2.1 A | later |

Recording-only is just the **crawl** camera. The **walk** tier adds perception.

## Power and mass by tier (3300 mAh, same mission sim)

| tier | adds | extra 5 V | avionics | cruise (battery side) | cruise endurance to 20 % SOC (3300 / 5000 mAh) | total mass |
|---|---|---|---|---|---|---|
| base | - | - | 5.0 W | 69.6 W | 30.1 / 45.6 min | 2.54 kg |
| crawl | 30 g, n/a | 0.71 A | 9.1 W | 73.8 W | 28.4 / 43.0 min | 2.57 kg |
| walk | +101 g, +n/a | 2.70 A | 20.9 W | 85.5 W | 24.4 / 37.0 min | 2.67 kg |
| run | +108 g, +n/a | 4.80 A | 33.2 W | 97.9 W | 21.2 / 32.1 min | 2.78 kg |

The walk tier costs about 6 minutes of cruise, mostly the Pi 5. A 5000 mAh pack (+171 g) restores it (2.84 kg, still under 3 kg). The Pi 5's draw is modelled at 6 W, not its peak rating. Measure it.

## Control links

![links](plots/10_control_links.png)

(Mermaid source: `docs/control_links.mmd`.)

- **Manual:** RadioMaster Pocket ELRS to the RP1 receiver into the FC. Suggested switches (check ArduPilot's current mode list): one 3-position for MANUAL/FBWA, AUTO, RTL; one for arm; one to pause the companion's commands. Failsafe = RTL.
- **Telemetry and missions:** Holybro SiK 915 MHz pair to QGroundControl or Mission Planner. Map missions upload over it.
- **Text/voice commands:** the LLM runs on the ground laptop (or your GPU rig), not on the aircraft, to save mass and power. It outputs a mission or a MAVLink command through a checker (geofence polygon, min/max height, speed, battery floor) and uploads through QGC/pymavlink over SiK. Nothing the LLM says reaches the aircraft unchecked.
- **Onboard companion (walk):** Pi 5 talks MAVLink with the FC (MAVSDK or pymavlink over UART) and runs the vision and a safety monitor. It can only request limited changes: raise the height, slow down, loiter, RTL. ArduPilot's geofence and failsafes always win.
- **Open question for the owner:** live FPV for manual flying needs goggles plus a video link (DJI O4 or Walksnail, run tier). The recording-only crawl build flies manual by line of sight.

## Adaptive cruise height (minimal, OFF by default)

`src/adaptive_height.jl` is a hook, not a study. `HeightScheduler(enabled=false)` leaves `h_cmd0` at 50 mm. Enabled: `h_cmd = clamp(max(30 mm, 50 mm + k_w*Hs_pred + k_g*gust), ..., 100 mm)`, rate-limited, with hysteresis and a 10 s dwell before lowering. `Hs` comes from the forward camera's surface elevation (exp.-weighted variance, camera noise removed, trend-predicted 8 s ahead), gust from a decaying peak-hold of the twin residual. Defaults `k_w = 1.0`, `k_g = 15 mm per m/s` are first guesses, not tuned.

Demo (`scripts/run_adaptive.jl`, plot `9_adaptive_height_demo.png`, numbers in `results_adaptive.txt`): calm pond vs light chop + gusty, 1 m/s gust at t = 10 s, fixed 50 mm vs scheduled.

| case | height | min clearance | mean height | mean L/D |
|---|---|---|---|---|
| calm pond (1.5 mm waves), fixed 50 mm | 50 | 15.1 mm | 50.0 | 12.01 |
| calm pond, scheduled | 50 → 56 after the gust | 15.1 mm | 54.2 | 11.84 (−1.4 %) |
| light chop (6 mm waves, Hs ≈ 17 mm) + gusty (0.8 m/s carried over), fixed 50 mm | 50 | **9.9 mm** | 50.0 | 12.02 |
| light chop + gusty, scheduled | 50 → 71 | **34.7 mm** | 68.5 | 11.39 (−5.2 %) |

Read this honestly:
- On a calm pond the hook does almost nothing, which is the point. A single 1 m/s gust still dips to 15 mm (below the 20 mm floor) because the first gust cannot be predicted. The hook only helps against the *next* one. A manual "gusty day: fly 60-65 mm" setting does the same job for crawl flights.
- In light chop it holds ≥ 35 mm for a 5 % L/D cost. The scheduled height tracks the estimated Hs (16.5 mm vs 17 mm true).
- The gust level for the chop case started at 0.8 m/s (carried over from earlier legs), not learned during the run.

**Not done on purpose:** the sea-state sweep, k tuning, wave-period/prediction validation, and a real camera Hs estimator. That is the **run** phase for rough water.

## Phase 4 limits

- URLs: all Phase 4 URLs returned 200 on 2026-12-03 (curl one at a time; Raspberry Pi pages checked with WebFetch because raspberrypi.com refuses curl). A burst of curl requests gets 403 from several shops (rate limit), so re-check singly.

- Part prices come from 2026-12 lookups; the Pi 5 price is RAM-driven and volatile. Pi/Luxonis/RadioMaster/NRA24 numbers (mass, current) are from vendor pages or my notes; the Pi 5's real draw, the Thumb 2's record-trigger wiring and the sonar's fin-top reading are untested.
- The gust estimator in the demo uses the true gust plus noise as a stand-in for the twin residual. Real use needs the log-replay residual.
- ArduPilot parameter names above (`RNGFND1_POS_*`) and mode lists should be checked against the current docs before wiring.
